"""Tests for the SHOULD ADDRESS tier (docs/missed-req-optimise-plan.md, E3, step 5).

The tier sits behind LETTER_SHOULD_ADDRESS (default 0 = today's behaviour). Covered here:
* guardrails: ``should_address`` on and off, ``may_use`` without its rows, ``must_cover``
  and ``grading_panel._flags`` pinned on fixed fake data, ``uncovered_count`` /
  ``should_uncovered_count``, ``best_draft``'s order;
* switch off = today: the writer context (golden string), and sha256 pins of the writer
  rules, the checker prompt, the reviser's task block and the agent's tool descriptions,
  all taken from the code as it was before the tier (commit 2e0fe58);
* check_requirements with 0, 1 and 2 should-address misses: pass, warning, fail;
* the writer, the reviser and the registry text with the switch on;
* scripts/letter_lab.py's should-address ids per draft;
* both engines, end to end on the stub LLM, with the switch off and on.

No paid call: a fake ``complete_json`` or LLM_PROVIDER=stub. Fake people and employers only.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sqlite3
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.llm import client as llm_client
from app.llm.letter import agent, guardrails, registry, switches, workflow
from app.llm.letter.outcome import leave_out_gaps
from app.llm.letter.runner import execute_tool, start_run
from app.llm.letter.state import Check, Claim, JobInfo, LetterState, Requirement, UserDecision
from app.llm.letter.tools import check_requirements as cr
from app.llm.letter.tools import generate as gen
from app.llm.letter.tools import revise as rev
from app.models import Experience, JobListing, Match, Profile, Qualification, Skill
from tests.test_letter_draft_tools import GOOD_CLAIMS, GOOD_LETTER, _judged
from tests.test_letter_side_engines import Orch

ROOT = Path(__file__).resolve().parent.parent
SWITCH = guardrails.SHOULD_SWITCH
AD = (
    "We build logistics software. You will own production systems and build REST APIs. "
    "Australian work rights required."
)


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------
@pytest.fixture()
def db():
    eng = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(eng, "connect")
    def _fk_on(conn, _):
        if isinstance(conn, sqlite3.Connection):
            conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(eng)
    with sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)() as session:
        session.add(Profile(id=1, name="Bob", email="b@x.com", password_hash="x",
                            visa_status="Australian citizen", summary="Grad developer."))
        session.flush()
        session.add_all([
            Experience(id=12, user_id=1, experience_type="job", title="Developer", organization="Acme",
                       description="Built REST APIs for 3 teams. Deployed services to AWS."),
            Skill(id=7, user_id=1, name="SQL"),
            Qualification(id=4, user_id=1, qualification_type="degree", title="BIT", institution="UQ"),
            JobListing(id=5, source="seek", source_job_id="1", url="u", title="Engineer",
                       company="LogiCo", raw_description=AD),
        ])
        session.flush()
        session.add(Match(id=9, user_id=1, job_id=5, score=80))
        session.commit()
        yield session
    Base.metadata.drop_all(eng)


@pytest.fixture()
def sw(monkeypatch):
    """Every letter switch unset (today's defaults); set one with sw.setenv."""
    for name in switches.SWITCHES:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


@pytest.fixture()
def on(sw):
    sw.setenv(SWITCH, "1")
    return sw


def _req(rid, text, importance="essential", role="headline", status="supported", evidence=(), decision=None,
         note=None):
    return Requirement(id=rid, text=text, importance=importance, letter_role=role, status=status,
                       evidence=list(evidence), user_decision=decision, note=note, theme=f"theme-{rid}")


def _requirements() -> list[Requirement]:
    return [
        _req("R1", "Build REST APIs", evidence=["experience:12#s1"]),  # must
        _req("R2", "SQL databases", role="mention", status="partial",
             evidence=["skill:7", "experience:12#s2"]),  # must (essential mention)
        _req("R3", "Cloud deployment", "important", "mention", evidence=["experience:12#s2"]),  # SHOULD
        _req("R4", "Kubernetes in production", "important", "headline", "gap"),  # do not claim
        _req("R5", "Degree in IT", "essential", "headline", evidence=["qualification:4"],
             decision=UserDecision(choice="leave_out")),  # left out
        _req("R6", "Version control", "important", "implied", evidence=["experience:12"]),  # may (implied)
        _req("R7", "Valid driver licence", "essential", "not_for_letter", "gap"),  # eligibility
        _req("R8", "Exposure to logistics", "nice_to_have", "mention", evidence=["profile:summary"]),  # may
        _req("R9", "Python scripting", "important", "mention", evidence=["skill:7"]),  # may (listing only)
        _req("R10", "Agile teamwork", "important", "mention", "partial", evidence=["experience:12#s1"],
             note="worked across 3 teams"),  # SHOULD (partial)
        _req("R11", "Monitoring", "important", "mention", evidence=["experience:12#s2"],
             decision=UserDecision(choice="leave_out")),  # left out: do not claim
    ]


def _fresh(db) -> tuple[LetterState, object]:
    state = LetterState(
        profile_id=1,
        job=JobInfo(job_id=5, title="Engineer", company="LogiCo", tone="technical", keywords=["logistics"],
                    company_facts=["They build logistics software"]),
        requirements=_requirements(),
    )
    return state, start_run(db, 9, "workflow", state)


def _bare(requirements=None) -> LetterState:
    return LetterState(profile_id=1, job=JobInfo(job_id=5, title="E"),
                       requirements=requirements if requirements is not None else _requirements())


def _ids(reqs) -> list[str]:
    return [r.id for r in reqs]


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_script(name: str):
    """Import scripts/<name>.py by path, undoing its DATABASE_URL/APP_ENV and sys.path edits."""
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location(f"{name}_should_test", ROOT / "scripts" / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        for k, v in saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        sys.path[:] = saved_path
    return mod


# ---------------------------------------------------------------------------
# guardrails: the tier
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("value", [None, "", "0"])
def test_should_address_is_empty_while_the_switch_is_off(sw, value):
    if value is not None:
        sw.setenv(SWITCH, value)
    assert guardrails.should_address(_bare()) == []
    assert not guardrails.should_address_on()


def test_should_address_is_backed_important_mentions_not_listed_not_left_out_not_must(on):
    # R3 supported, R10 partial; not R9 (listing only), R11 (left out), R6 (implied),
    # R8 (nice to have), R2 (essential: must cover), R4 (gap)
    assert _ids(guardrails.should_address(_bare())) == ["R3", "R10"]


def test_may_use_leaves_out_the_should_address_rows_only_while_on(sw):
    assert _ids(guardrails.may_use(_bare())) == ["R3", "R6", "R8", "R9", "R10"]
    sw.setenv(SWITCH, "1")
    assert _ids(guardrails.may_use(_bare())) == ["R6", "R8", "R9"]


@pytest.mark.parametrize("value", ["0", "1"])
def test_must_cover_and_do_not_claim_are_the_same_with_the_switch_on_or_off(sw, value):
    sw.setenv(SWITCH, value)
    assert _ids(guardrails.must_cover(_bare())) == ["R1", "R2"]
    assert _ids(guardrails.do_not_claim(_bare())) == ["R4", "R5", "R11"]
    assert _ids(guardrails.eligibility(_bare())) == ["R7"]


def test_an_unknown_switch_value_raises(sw):
    sw.setenv(SWITCH, "yes")
    with pytest.raises(switches.SwitchError, match=SWITCH):
        guardrails.should_address(_bare())


@pytest.mark.parametrize("value", ["0", "1"])
def test_grading_panel_flags_are_pinned_whatever_the_switch(sw, value):
    """The judge's high/low miss level reads must_cover on the answer key (plan Constraints)."""
    sw.setenv(SWITCH, value)
    gp = _load_script("grading_panel")
    ref = {"requirements": [r.model_dump(mode="json") for r in _requirements()]}
    assert gp._flags(ref) == {
        "R1": (True, False), "R2": (True, False), "R3": (False, False), "R4": (False, False),
        "R5": (False, False), "R6": (False, False), "R7": (False, False), "R8": (False, False),
        "R9": (False, True), "R10": (False, False), "R11": (False, False),
    }


# ---------------------------------------------------------------------------
# guardrails: counting misses, and the best draft
# ---------------------------------------------------------------------------
MUST_LINE = "R1 not addressed: 'Build REST APIs'"
SHOULD_3 = "R3 should be addressed: 'Cloud deployment'"
SHOULD_10 = "R10 should be addressed: 'Agile teamwork' (missing: no team named)"


def _draft_with(state, requirements: Check | None, claims=True, style=True):
    d = state.add_draft(f"draft {len(state.drafts) + 1}", [])
    state.record_check("claims", Check(passed=claims, issues=[] if claims else ["claims broke"]))
    if requirements is not None:
        state.record_check("requirements", requirements)
    state.record_check("style", Check(passed=style, issues=[] if style else ["style broke"]))
    return d


def test_uncovered_count_counts_only_must_cover_lines_and_should_count_the_rest(on):
    state = _bare()
    d = _draft_with(state, Check(passed=False, issues=[MUST_LINE, SHOULD_3, SHOULD_10]))
    assert guardrails.uncovered_count(state, d) == 1
    assert guardrails.should_uncovered_count(state, d) == 2
    warn = _draft_with(state, Check(passed=True, warnings=[SHOULD_3]))
    assert guardrails.uncovered_count(state, warn) == 0
    assert guardrails.should_uncovered_count(state, warn) == 1


def test_unchecked_drafts_count_worse_than_missing_everything(on):
    state = _bare()
    d = _draft_with(state, None)
    assert guardrails.uncovered_count(state, d) == len(guardrails.must_cover(state)) + 1 == 3
    assert guardrails.should_uncovered_count(state, d) == len(guardrails.should_address(state)) + 1 == 3


def test_should_uncovered_count_is_zero_while_off_and_old_issue_lines_still_count_as_must(sw):
    state = _bare()
    d = _draft_with(state, Check(passed=False, issues=["R1 missing", "R2 not addressed: 'SQL databases'"]))
    assert guardrails.uncovered_count(state, d) == 2  # every non-should line counts, as before the tier
    assert guardrails.should_uncovered_count(state, d) == 0
    assert guardrails.should_uncovered_count(state, _draft_with(state, None)) == 0


def test_best_draft_prefers_fewer_should_misses_after_must_cover(on):
    state = _bare()
    _draft_with(state, Check(passed=True))  # v1: covers everything
    _draft_with(state, Check(passed=False, issues=[SHOULD_3, SHOULD_10]))  # v2: misses two should rows
    assert guardrails.best_draft(state).version == 1
    _draft_with(state, Check(passed=False, issues=[MUST_LINE]))  # v3: misses a must row, no should row
    assert guardrails.best_draft(state).version == 1
    state2 = _bare()
    _draft_with(state2, Check(passed=False, issues=[MUST_LINE]))  # v1: one must miss
    _draft_with(state2, Check(passed=False, issues=[SHOULD_3, SHOULD_10]))  # v2: two should misses only
    assert guardrails.best_draft(state2).version == 2  # must-cover outranks should-address


def test_best_draft_order_claims_then_must_then_should_then_style(on):
    state = _bare()
    _draft_with(state, Check(passed=True), style=False)  # v1: no misses, style failed
    _draft_with(state, Check(passed=True, warnings=[SHOULD_3]))  # v2: one should miss, style passed
    assert guardrails.best_draft(state).version == 1  # should misses rank before style
    _draft_with(state, Check(passed=True), claims=False)  # v3: claims failed
    assert guardrails.best_draft(state).version == 1


def test_best_draft_with_the_switch_off_ignores_should_lines(sw):
    state = _bare()
    _draft_with(state, Check(passed=True))
    _draft_with(state, Check(passed=True, warnings=[SHOULD_3]))
    assert guardrails.best_draft(state).version == 2  # a tie, so the later draft, as before the tier


# ---------------------------------------------------------------------------
# switch off = today (goldens from the code before the tier, commit 2e0fe58)
# ---------------------------------------------------------------------------
GOLDEN_CONTEXT = """\
=== CANDIDATE ===
Name (sign off with this): Bob
Profile (cite pointers from the square brackets):
[profile:summary] Grad developer.
[qualification:4] BIT, UQ
[experience:12] Developer at Acme
    [experience:12#s1] Built REST APIs for 3 teams.
    [experience:12#s2] Deployed services to AWS.
Skills the user lists (a bare listing is weak evidence on its own):
[skill:7] SQL

=== JOB AD ===
Title: Engineer
Company: LogiCo
Location: not stated  |  Work type: not stated

We build logistics software. You will own production systems and build REST APIs. Australian work rights required.

=== ANALYSIS OF THE AD ===
Tone: technical
Keywords worth echoing: logistics
Facts about the employer from the ad:
- They build logistics software

=== LETTER PLAN ===
MUST ADDRESS (with this evidence):
- R1 [essential, theme: theme-R1] Build REST APIs
    evidence [experience:12#s1] Built REST APIs for 3 teams.
- R2 [essential, theme: theme-R2] SQL databases  (PARTIAL: frame honestly as related experience)
    evidence [skill:7] SQL
    evidence [experience:12#s2] Deployed services to AWS.
MAY USE if it fits naturally:
- R3 [important, theme: theme-R3] Cloud deployment
    evidence [experience:12#s2] Deployed services to AWS.
- R6 [important, theme: theme-R6] Version control
    evidence [experience:12] Developer at Acme: Built REST APIs for 3 teams. Deployed services to AWS.
- R8 [nice_to_have, theme: theme-R8] Exposure to logistics
    evidence [profile:summary] Grad developer.
- R9 [important, theme: theme-R9] Python scripting  (LISTED SKILL ONLY: at most 'skills in / knowledge of'; never claim experience with it)
    evidence [skill:7] SQL
- R10 [important, theme: theme-R10] Agile teamwork  (PARTIAL: frame honestly as related experience)
    note: worked across 3 teams
    evidence [experience:12#s1] Built REST APIs for 3 teams.
DO NOT CLAIM (the profile does not show these; do not mention or write around them):
- R4 [important, theme: theme-R4] Kubernetes in production
- R5 [essential, theme: theme-R5] Degree in IT
- R11 [important, theme: theme-R11] Monitoring
NEVER IN THE LETTER (eligibility, shown to the candidate separately):
- R7 Valid driver licence"""

# sha256 of each text as the code before the tier produced it for the same fake state.
GOLDEN_RULES_SHA = "4d374d0cb1c9e6e2581f8d758d5d6c1d5722a5be559e2a0194c500ad182d233b"
GOLDEN_CHECKER_SHA = "a6f49ba233d532dc5e55b2526a7d031a576a155f6b0d232ca10ec51214b1910d"
GOLDEN_TASK_BLOCK_SHA = "eb3565d7c0ac122b95a7f3fc4c7e35ec36f6e0b40608c7a8b9dae7173fb12bbd"
GOLDEN_DESCRIPTIONS_SHA = "a2ac39a5b0253e54a0dd2b4ae4eba578f4343bc88a41c1a740f5b05c83797ea0"


def _failed_checks_on_draft_1(state):
    state.add_draft("Dear Hiring Manager,\n\nI built REST APIs.\n\nSincerely,\nBob", [])
    state.record_check("claims", Check(passed=False, issues=["'x' overstated"]))
    state.record_check("requirements", Check(passed=False, issues=[MUST_LINE]))
    state.record_check("style", Check(passed=True, warnings=["flat rhythm"]))


def _descriptions() -> str:
    reg = registry.build_registry(leave_out_gaps)
    return json.dumps({n: t.spec.description for n, t in reg.items()}, sort_keys=True)


def test_switch_off_writer_context_is_todays_golden(db, sw):
    state, ctx = _fresh(db)
    assert gen.writer_context(state, ctx) == GOLDEN_CONTEXT


def test_switch_off_prompts_task_block_and_descriptions_are_todays(db, sw):
    assert gen.writer_rules() is gen._WRITER_RULES and _sha(gen._WRITER_RULES) == GOLDEN_RULES_SHA
    assert _sha(cr._SYSTEM_PROMPT) == GOLDEN_CHECKER_SHA
    assert _sha(_descriptions()) == GOLDEN_DESCRIPTIONS_SHA
    state, ctx = _fresh(db)
    _failed_checks_on_draft_1(state)
    assert _sha(rev._task_block(state)) == GOLDEN_TASK_BLOCK_SHA


# ---------------------------------------------------------------------------
# switch on: writer, reviser, registry
# ---------------------------------------------------------------------------
def test_switch_on_writer_context_has_the_should_block_between_must_and_may(db, on):
    state, ctx = _fresh(db)
    text = gen.writer_context(state, ctx)
    must, should, may = (text.index(h) for h in (
        "MUST ADDRESS (with this evidence):", "SHOULD ADDRESS (with this evidence):", "MAY USE if it fits"))
    assert must < should < may
    block = text[should:may]
    assert "- R3 [important, theme: theme-R3] Cloud deployment\n    evidence [experience:12#s2]" in block
    assert "- R10 [important, theme: theme-R10] Agile teamwork  (PARTIAL" in block
    assert "R3 " not in text[may:] and "R10 " not in text[may:]
    assert "- R9 " in text[may:]  # listing-only stays MAY USE (D2)


def test_switch_on_writer_context_omits_an_empty_should_block(db, on):
    state, ctx = _fresh(db)
    state.requirements = [r for r in state.requirements if r.id not in ("R3", "R10")]
    assert "SHOULD ADDRESS" not in gen.writer_context(state, ctx)


def test_switch_on_writer_rules_add_the_should_rule_after_the_must_may_paragraph(db, on):
    rules = gen.writer_rules()
    assert rules != gen._WRITER_RULES and rules.count(gen._SHOULD_RULE) == 1
    assert rules.index("Use the MAY USE items only where they fit naturally.") < rules.index(gen._SHOULD_RULE) \
        < rules.index("Name every MUST ADDRESS ask.")
    assert rules.replace("\n\n" + gen._SHOULD_RULE, "") == gen._WRITER_RULES
    state, ctx = _fresh(db)
    assert gen._SHOULD_RULE in gen.writer_system_prompt(ctx)
    assert "never drop a MUST ADDRESS requirement for one" in gen._SHOULD_RULE


def test_switch_on_reviser_task_block_names_the_tier(db, on):
    state, ctx = _fresh(db)
    _failed_checks_on_draft_1(state)
    block = rev._task_block(state)
    assert "[requirements: a MUST ADDRESS or SHOULD ADDRESS requirement the letter misses" in block
    assert "addresses a MUST ADDRESS or SHOULD ADDRESS requirement in the LETTER PLAN" in block
    assert "every MUST ADDRESS or SHOULD ADDRESS requirement in the LETTER PLAN must still be addressed" in block


def test_switch_on_reviser_gets_a_single_should_miss_as_an_easy_fix(db, on):
    state, ctx = _fresh(db)
    state.add_draft("Dear Hiring Manager,\n\nI built REST APIs.\n\nSincerely,\nBob", [])
    state.record_check("claims", Check(passed=False, issues=["'x' overstated"]))
    state.record_check("requirements", Check(passed=True, warnings=[SHOULD_3]))
    state.record_check("style", Check(passed=True))
    block = rev._task_block(state)
    assert f"FIX ONLY IF IT IS EASY AND CHANGES NOTHING ELSE:\n- (requirements) {SHOULD_3}" in block


def test_switch_on_check_requirements_description_says_two_misses_fail(on):
    desc = json.loads(_descriptions())["check_requirements"]
    assert "2 or more missing should-address items" in desc and "exactly 1 is a warning" in desc
    assert desc != registry._DESCRIPTIONS["check_requirements"]


# ---------------------------------------------------------------------------
# check_requirements: 0, 1, 2 should-address misses
# ---------------------------------------------------------------------------
LETTER = (
    "Dear Hiring Manager,\n\nAt Acme I built REST APIs for three teams. "
    "I also worked with SQL databases and deployed services to AWS.\n\nSincerely,\nBob"
)


@pytest.fixture()
def fake(monkeypatch):
    calls: list[dict] = []
    box: dict = {}

    def fake_complete(system, user, schema=None, **kw):
        calls.append({"system": system, "user": user, "kw": kw})
        return box["response"]

    monkeypatch.setattr(cr, "complete_json", fake_complete)
    box["calls"] = calls
    return box


def _items(*addressed: str, missing: dict | None = None) -> dict:
    quotes = {"R1": "built REST APIs for three teams", "R2": "worked with SQL databases",
              "R3": "deployed services to AWS", "R10": "REST APIs for three teams"}
    out = []
    for rid in ("R1", "R2", "R3", "R10"):
        ok = rid in addressed
        out.append({"id": rid, "addressed": ok, "quote": quotes[rid] if ok else "",
                    "missing": "" if ok else (missing or {}).get(rid, "")})
    return {"items": out}


def _check(db, fake, response):
    fake["response"] = response
    state, ctx = _fresh(db)
    state.add_draft(LETTER, [])
    res = execute_tool(ctx, state, "check_requirements", cr.check_requirements)
    assert res.ok, res.error
    return state, res.summary


def test_checker_asks_about_must_should_and_may_rows_in_one_call(db, fake, on):
    state, s = _check(db, fake, _items("R1", "R2", "R3", "R10"))
    assert len(fake["calls"]) == 1
    user = fake["calls"][0]["user"]
    for line in ("R1: Build REST APIs", "R2 (PARTIAL): SQL databases", "R3: Cloud deployment",
                 "R10 (PARTIAL): Agile teamwork", "R6: Version control", "R9: Python scripting"):
        assert line in user
    assert "R4" not in user and "R11" not in user


def test_checker_zero_should_misses_passes(db, fake, on):
    state, s = _check(db, fake, _items("R1", "R2", "R3", "R10"))
    check = state.latest_draft.checks["requirements"]
    assert s["passed"] and check.passed and check.issues == [] and check.warnings == []
    assert (s["should_address"], s["should_uncovered"]) == (2, [])


def test_checker_one_should_miss_is_a_warning_and_passes(db, fake, on):
    state, s = _check(db, fake, _items("R1", "R2", "R3", missing={"R10": "no team named"}))
    check = state.latest_draft.checks["requirements"]
    assert s["passed"] and check.passed and check.issues == []
    assert check.warnings == [SHOULD_10]
    assert s["should_uncovered"] == ["R10"] and s["uncovered"] == []


def test_checker_two_should_misses_fail_with_their_own_prefix(db, fake, on):
    state, s = _check(db, fake, _items("R1", "R2", missing={"R10": "no team named"}))
    check = state.latest_draft.checks["requirements"]
    assert not s["passed"] and not check.passed
    assert check.issues == [SHOULD_3, SHOULD_10] and check.warnings == []
    assert s["uncovered"] == [] and s["should_uncovered"] == ["R3", "R10"]
    assert guardrails.uncovered_count(state, state.latest_draft) == 0
    assert guardrails.should_uncovered_count(state, state.latest_draft) == 2


def test_checker_must_and_should_misses_together(db, fake, on):
    state, s = _check(db, fake, _items("R2", "R10"))
    check = state.latest_draft.checks["requirements"]
    assert check.issues == [MUST_LINE] and check.warnings == [SHOULD_3]
    assert not s["passed"] and s["uncovered"] == ["R1"] and s["should_uncovered"] == ["R3"]


def test_checker_with_the_switch_off_never_blocks_on_important_mentions(db, fake, sw):
    state, s = _check(db, fake, _items("R1", "R2"))
    check = state.latest_draft.checks["requirements"]
    assert s["passed"] and check.issues == [] and check.warnings == []
    assert "should_address" not in s and "should_uncovered" not in s  # the agent sees today's result
    assert s["optional_covered"] == []


def test_a_should_line_never_matches_the_must_cover_patterns(sw):
    lab = _load_script("letter_lab")
    line = cr.should_line(_req("R3", "Cloud deployment"), None)
    assert line == SHOULD_3
    assert not lab._UNCOVERED_RE.match(line) and guardrails.SHOULD_ISSUE_RE.match(line)
    assert not guardrails.SHOULD_ISSUE_RE.match(cr.issue_line(_req("R1", "Build REST APIs"), None))


def test_letter_lab_reads_should_ids_from_issues_and_warnings(sw):
    lab = _load_script("letter_lab")
    draft = {"checks": {"requirements": {"passed": False, "issues": [MUST_LINE, SHOULD_3],
                                         "warnings": [SHOULD_10]}}}
    assert lab._should_ids(draft) == {"R3", "R10"}
    assert lab._uncovered_ids(draft) == {"R1"}
    assert lab._should_ids({"checks": {}}) is None
    assert lab._should_ids({"checks": {"requirements": {"passed": True, "issues": []}}}) == set()


# ---------------------------------------------------------------------------
# both engines, end to end on the stub LLM
# ---------------------------------------------------------------------------
ANALYSIS = {
    "requirements": [
        {"n": 1, "text": "Build REST APIs", "importance": "essential", "letter_role": "headline",
         "theme": "APIs", "implied_by": [], "skill": "REST"},
        {"n": 2, "text": "Cloud deployment", "importance": "important", "letter_role": "mention",
         "theme": "Cloud", "implied_by": [], "skill": "AWS"},
        {"n": 3, "text": "Code review", "importance": "important", "letter_role": "mention",
         "theme": "Quality", "implied_by": [], "skill": ""},
        {"n": 4, "text": "Exposure to logistics", "importance": "nice_to_have", "letter_role": "mention",
         "theme": "Domain", "implied_by": [], "skill": ""},
    ],
    "tone": "technical", "keywords": ["logistics"], "screening_questions": [],
    "application_instructions": [], "company_facts": ["They build logistics software"],
}
MATCHES = {"matches": [
    {"id": "R1", "status": "supported", "evidence": ["experience:12#s1"], "note": ""},
    {"id": "R2", "status": "supported", "evidence": ["experience:12#s2"], "note": ""},
    {"id": "R3", "status": "partial", "evidence": ["experience:12#s1"], "note": "worked with 3 teams"},
    {"id": "R4", "status": "supported", "evidence": ["profile:summary"], "note": ""},
]}


def _coverage(*addressed: str) -> dict:
    quotes = {"R1": "I built REST APIs for three teams", "R2": "deployed services to AWS",
              "R3": "keep an interface steady while several groups depend on it",
              "R4": "logistics software"}
    return {"items": [{"id": rid, "addressed": rid in addressed, "quote": quotes[rid] if rid in addressed else "",
                       "missing": ""} for rid in ("R1", "R2", "R3", "R4")]}


@pytest.fixture()
def stub(sw, tmp_path):
    def install(coverage: dict):
        responses = tmp_path / "responses.json"
        letter = {"letter": GOOD_LETTER, "claims": GOOD_CLAIMS}
        responses.write_text(json.dumps({
            "analyze_job": ANALYSIS, "match_profile": MATCHES,
            "generate_letter": letter, "revise_letter": letter,
            "check_claims": _judged({"declared": 1}, {"declared": 2, "support": ["experience:12#s2"]},
                                    {"declared": 3, "support": ["skill:7"]}),
            "check_requirements": coverage,
        }))
        sw.setattr(llm_client, "LLM_PROVIDER", "stub")
        sw.setenv("LLM_STUB_RESPONSES", str(responses))
        sw.setenv("LLM_STUB_LOG", str(tmp_path / "log.jsonl"))
        return tmp_path / "log.jsonl"
    return install


def _run(engine: str, db, monkeypatch):
    if engine == "workflow":
        return workflow.run_workflow(db, 5, 1)
    Orch(autopilot=True).install(monkeypatch)
    return agent.run_agent(db, 5, 1)


def _tasks(log: Path) -> list[str]:
    return [json.loads(line)["task"] for line in log.read_text().splitlines()]


@pytest.mark.parametrize("engine", ["workflow", "agent"])
def test_engine_switch_off_ends_clean_on_draft_one(db, stub, sw, engine):
    log = stub(_coverage("R1"))  # the important mentions are missed: optional while off
    res = _run(engine, db, sw)
    assert res.status == "done" and res.clean, res
    assert len(res.state.drafts) == 1
    assert guardrails.should_address(res.state) == []
    assert _tasks(log).count("generate_letter") == 1 and "revise_letter" not in _tasks(log)
    gen_call = [json.loads(line) for line in log.read_text().splitlines() if json.loads(line)["task"] ==
                "generate_letter"][0]
    assert "SHOULD ADDRESS" not in gen_call["user_content"]


@pytest.mark.parametrize("engine", ["workflow", "agent"])
def test_engine_switch_on_one_should_miss_is_a_warning_and_ends_clean(db, stub, sw, engine):
    sw.setenv(SWITCH, "1")
    log = stub(_coverage("R1", "R2"))
    res = _run(engine, db, sw)
    assert res.status == "done" and res.clean, res
    assert _ids(guardrails.should_address(res.state)) == ["R2", "R3"]
    check = res.state.latest_draft.checks["requirements"]
    assert check.passed and check.warnings == ["R3 should be addressed: 'Code review'"]
    gen_call = [json.loads(line) for line in log.read_text().splitlines() if json.loads(line)["task"] ==
                "generate_letter"][0]
    assert "SHOULD ADDRESS (with this evidence):\n- R2 [important, theme: Cloud] Cloud deployment" in \
        gen_call["user_content"]


@pytest.mark.parametrize("engine", ["workflow", "agent"])
@pytest.mark.parametrize("values", [
    {"LETTER_MATCH_VARIANT": "explain", "LETTER_CHECK_VARIANT": "strict", "LETTER_CHECK_TIER": "mid",
     "LETTER_SHOULD_ADDRESS": "1"},
    {"LETTER_MATCH_VARIANT": "second_look", "LETTER_CHECK_VARIANT": "control", "LETTER_CHECK_TIER": "small",
     "LETTER_SHOULD_ADDRESS": "1"},
])
def test_engine_runs_with_every_switch_away_from_its_default(db, stub, sw, engine, values):
    """Both engines with the E1, E8 and E3 switches all on together (the step 6 bundle's shape)."""
    for name, value in values.items():
        sw.setenv(name, value)
    log = stub(_coverage("R1", "R2", "R3"))
    res = _run(engine, db, sw)
    assert res.status == "done" and res.clean, res
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert [c["tier"] for c in calls if c["task"] == "check_requirements"] == [values["LETTER_CHECK_TIER"]]
    assert "match_second_look" not in [c["task"] for c in calls]  # no row was a gap to look at again


@pytest.mark.parametrize("engine", ["workflow", "agent"])
def test_engine_switch_on_two_should_misses_revise_then_stop_flagged(db, stub, sw, engine):
    sw.setenv(SWITCH, "1")
    log = stub(_coverage("R1"))  # the stub never fixes them, so the run uses every draft
    res = _run(engine, db, sw)
    assert not res.clean
    assert len(res.state.drafts) == res.state.budget.max_drafts
    assert _tasks(log).count("revise_letter") == res.state.budget.max_drafts - 1
    assert any("R2 should be addressed" in i for i in res.open_issues)
    assert any("R3 should be addressed" in i for i in res.open_issues)
    revise_call = [json.loads(line) for line in log.read_text().splitlines()
                   if json.loads(line)["task"] == "revise_letter"][0]
    assert "a MUST ADDRESS or SHOULD ADDRESS requirement the letter misses" in revise_call["user_content"]


# ---------------------------------------------------------------------------
# LETTER_SHOULD_ADDRESS=supported: the tier narrowed to supported rows (step 6 retry)
# ---------------------------------------------------------------------------
def test_supported_value_keeps_only_supported_rows_in_the_tier(sw):
    sw.setenv(SWITCH, "supported")
    assert guardrails.should_address_on()
    assert _ids(guardrails.should_address(_bare())) == ["R3"]  # R10 is partial: back to MAY USE
    assert _ids(guardrails.may_use(_bare())) == ["R6", "R8", "R9", "R10"]
    assert _ids(guardrails.must_cover(_bare())) == ["R1", "R2"]


def test_supported_value_writer_and_checker(db, fake, sw):
    sw.setenv(SWITCH, "supported")
    state, ctx = _fresh(db)
    text = gen.writer_context(state, ctx)
    should, may = text.index("SHOULD ADDRESS (with this evidence):"), text.index("MAY USE if it fits")
    assert "- R3 " in text[should:may] and "- R10 " in text[may:]
    assert gen._SHOULD_RULE in gen.writer_rules()
    state, s = _check(db, fake, _items("R1", "R2"))  # R3 and R10 missed; only R3 is in the tier
    check = state.latest_draft.checks["requirements"]
    assert s["passed"] and check.warnings == [SHOULD_3] and s["should_uncovered"] == ["R3"]
    assert s["should_address"] == 1


@pytest.mark.parametrize("engine", ["workflow", "agent"])
def test_engine_supported_value_end_to_end(db, stub, sw, engine):
    sw.setenv(SWITCH, "supported")
    stub(_coverage("R1"))  # R2 (supported) is the only tier row: one miss is a warning
    res = _run(engine, db, sw)
    assert res.status == "done" and res.clean, res
    assert _ids(guardrails.should_address(res.state)) == ["R2"]
    assert res.state.latest_draft.checks["requirements"].warnings == ["R2 should be addressed: 'Cloud deployment'"]


def test_letter_lab_labels_each_tier_value(sw):
    lab = _load_script("letter_lab")
    assert lab._tier_label("0") == "off"
    assert lab._tier_label("1") == "on (supported + partial rows)"
    assert lab._tier_label("supported") == "on (supported rows only)"
