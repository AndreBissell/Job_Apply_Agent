"""scripts/eval_req_check.py and `letter_lab.py req-check` (docs/missed-req-optimise-plan.md
step 3, E8). Fake answer keys, fake judge answers and fake letters only: no DB, no LLM, no real ad."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_req_check as erc  # noqa: E402
import grading_panel as gp  # noqa: E402

from app.llm.letter import guardrails  # noqa: E402
from app.llm.letter.state import Check, Draft, JobInfo, LetterState, Requirement  # noqa: E402
from app.llm.letter.tools import check_requirements as cr  # noqa: E402


def _row(rid, status="supported", importance="important", role="mention", evidence=("experience:1",)):
    return {"id": rid, "text": "Acme thing", "status": status, "importance": importance, "letter_role": role,
            "evidence": list(evidence)}


KEY = {"key": "seek-1", "requirements": [
    _row("R1", "supported", "essential", "headline"),          # missable, must cover
    _row("R2", "partial"),                                     # missable
    _row("R3", "supported", evidence=("skill:4",)),            # missable, listing-only
    _row("R4", "supported", "nice_to_have"),                   # not missable
    _row("R5", "gap", "essential", "headline", evidence=()),   # not missable
    _row("R6", "supported", role="implied"),                   # not missable
]}


def test_row_categories_keep_missable_rows_only():
    assert erc.row_categories(KEY) == {"R1": "supported", "R2": "partial", "R3": "listing-only"}


@pytest.mark.parametrize("votes,want", [
    (["Y", "Y", "N"], "Y"), (["N", "y", "n"], "N"), (["Y", "N"], "split"), ([], "split"), (["yes"], "Y"),
])
def test_majority(votes, want):
    assert erc.majority(votes) == want


def _answer(addressed: dict[str, tuple[str, str]]) -> dict:
    """A judge answer in the standard's shape, with only what check_quotes reads."""
    return {"requirements": [{"id": rid, "addressed": yn, "quote": q} for rid, (yn, q) in addressed.items()],
            "claims": [], "problems": {"weak_examples": [], "mix_ups": [], "filler": [],
                                       "generic": {"level": "none"}, "no_personal_reason": {"level": "none"}}}


LETTER = "Dear Hiring Manager,\n\nAt Acme I ran the LogiCo freight desk for two years.\n\nBob"


def test_judge_truth_is_the_majority_after_the_quote_check():
    rows = ["R1", "R2", "R3"]
    raw = [
        _answer({"R1": ("Y", "ran the LogiCo freight desk"), "R2": ("Y", "I led a rocket launch"), "R3": ("N", "")}),
        _answer({"R1": ("Y", "ran the LogiCo freight desk"), "R2": ("Y", "I led a rocket launch"), "R3": ("Y", "Acme")}),
        _answer({"R1": ("N", ""), "R2": ("Y", "for two years"), "R3": ("Y", "nowhere in it")}),
    ]
    checked = [gp.check_quotes(a, LETTER)[0]["requirements"] for a in raw]
    # R2: two judges quoted words the letter doesn't hold, so their Y became N; R3: 1 Y, 2 N after the check
    assert erc.judge_truth(checked, rows) == {"R1": "Y", "R2": "N", "R3": "N"}
    assert erc.judge_truth([a["requirements"] for a in raw], rows)["R2"] == "Y"  # unchecked, it would be Y


def test_judge_truth_ignores_rows_outside_the_missable_set_and_ties_split():
    reqs = [[{"id": "R1", "addressed": "Y"}, {"id": "R9", "addressed": "N"}], [{"id": "R1", "addressed": "N"}]]
    assert erc.judge_truth(reqs, ["R1", "R2"]) == {"R1": "split", "R2": "split"}


def test_owner_truth_reads_missed_row_labels():
    labels = {"issues": [{"metric": "missed_row", "row": "R2"}, {"metric": "generic", "level": "low"}]}
    assert erc.owner_truth(labels, ["R1", "R2"]) == {"R1": "Y", "R2": "N"}


def test_checker_answers_from_the_tools_result():
    summary = {"uncovered": ["R1"], "optional_covered": ["R3"]}
    got = erc.checker_answers(summary, ["R1", "R2", "R3", "R4"], must={"R1", "R2"})
    assert got == {"R1": "N", "R2": "Y", "R3": "Y", "R4": "N"}


def test_score_letter_counts_by_category_and_leaves_splits_out():
    cats = {"R1": "supported", "R2": "partial", "R3": "listing-only", "R4": "supported"}
    checker = {"R1": "Y", "R2": "N", "R3": "Y", "R4": "N"}
    truth = {"R1": "N", "R2": "Y", "R3": "split", "R4": "N"}
    s = erc.score_letter(checker, truth, cats)
    assert s["all"] == {"rows": 4, "judge_Y": 1, "split": 1, "false_pass": 1, "false_fail": 1, "agree": 1}
    assert s["supported"]["false_pass"] == 1 and s["partial"]["false_fail"] == 1
    assert s["listing-only"]["split"] == 1 and s["listing-only"]["agree"] == 0
    tot = erc.totals({"a": s, "b": s})
    assert tot["all"]["rows"] == 8 and tot["partial"]["false_fail"] == 2


def test_collect_leaves_out_judgings_made_under_an_older_key():
    a1, a2, a3 = [{"id": "R1", "addressed": "Y"}], [{"id": "R1", "addressed": "N"}], [{"id": "R1", "addressed": "Y"}]
    entries = [
        {"tag": "rep-1", "run": "r", "key": "seek-1", "current": True, "answers": [a1, a2]},
        {"tag": "rep-1", "run": "r", "key": "seek-2", "current": False, "answers": [a1, a1]},  # key changed since
        {"tag": "key2-rep-1", "run": "r", "key": "seek-2", "current": True, "answers": [a3]},
        {"tag": "rep-2", "run": "r", "key": "seek-1", "current": True, "answers": [a3]},
        {"tag": "rep-1", "run": "r", "key": "seek-3", "current": False, "answers": [a2]},
    ]
    got = erc.collect(entries)
    assert got["letters"] == {"r/seek-1": [a1, a2, a3], "r/seek-2": [a3]}
    assert got["stale"] == [("rep-1", "r/seek-2"), ("rep-1", "r/seek-3")]
    assert got["no_current"] == ["r/seek-3"]
    assert got["all_current"] == {"r/seek-1": True, "r/seek-2": False, "r/seek-3": False}


def _run(label, variant, tier, fp, ff, judge_y, checker, cost=0.05, n=50):
    return {"label": label, "variant": variant, "tier": tier, "cost_usd": cost, "letters_n": n, "checker": checker,
            "totals": {"all": {"rows": 300, "judge_Y": judge_y, "split": 0, "false_pass": fp, "false_fail": ff,
                               "agree": 300 - fp - ff}}}


SAME = {"r/seek-1": {f"R{i}": "Y" for i in range(10)}}
ONE_OFF = {"r/seek-1": {f"R{i}": "Y" if i else "N" for i in range(10)}}   # 90% the same as SAME
TWO_OFF = {"r/seek-1": {f"R{i}": "Y" if i > 1 else "N" for i in range(10)}}  # 80%


CONTROL = [_run("c1", "control", "small", 20, 5, 250, SAME), _run("c2", "control", "small", 22, 6, 250, SAME)]


@pytest.mark.parametrize("arm,want,why", [
    ([_run("s1", "strict", "small", 10, 20, 250, SAME), _run("s2", "strict", "small", 10, 25, 250, ONE_OFF)],
     True, "fp <= 10.5, ff <= 25, runs agree 90%"),
    ([_run("s1", "strict", "small", 12, 20, 250, SAME), _run("s2", "strict", "small", 10, 20, 250, SAME)],
     False, "one run's false passes above half of control's mean (10.5)"),
    ([_run("s1", "strict", "small", 10, 26, 250, SAME), _run("s2", "strict", "small", 10, 20, 250, SAME)],
     False, "false fails above 10% of the judge's 250 addressed rows"),
    ([_run("s1", "strict", "small", 10, 20, 250, SAME), _run("s2", "strict", "small", 10, 20, 250, TWO_OFF)],
     False, "the two runs agree on only 80% of rows"),
    ([_run("s1", "strict", "small", 10, 20, 250, SAME)], False, "one run: no run-to-run agreement"),
    ([_run("m1", "strict", "mid", 10, 20, 250, SAME, cost=0.55), _run("m2", "strict", "mid", 10, 20, 250, SAME, cost=0.65)],
     True, "mid: (0.012 - 0.001) x 1.5 = $0.0165 a letter extra"),
    ([_run("m1", "strict", "mid", 10, 20, 250, SAME, cost=0.75), _run("m2", "strict", "mid", 10, 20, 250, SAME, cost=0.75)],
     False, "mid: (0.015 - 0.001) x 1.5 = $0.021 a letter extra"),
])
def test_e8_verdict_follows_the_plans_pass_rule(arm, want, why):
    assert erc.e8_verdict(arm, CONTROL)["pass"] is want, why


def test_arms_group_by_variant_and_tier():
    by = erc.arms(CONTROL + [_run("m1", "strict", "mid", 1, 1, 250, SAME)])
    assert list(by) == ["control/small", "strict/mid"] and len(by["control/small"]) == 2


# ---------------------------------------------------------------------------
# the issue line the reviser sees, and what reads it
# ---------------------------------------------------------------------------
def _lab():
    """Import letter_lab by path, then undo its env and sys.path edits (as test_letter_lab_sets does)."""
    import importlib.util
    import os
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("letter_lab_req_check_under_test",
                                                      ROOT / "scripts" / "letter_lab.py")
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


_LAB = _lab()


@pytest.mark.parametrize("missing", ["", "no tool named", "only the first of the two (and more)"])
def test_issue_lines_still_match_the_uncovered_pattern(missing):
    r = Requirement(id="R12", text="Forklift licence", importance="essential", letter_role="headline",
                    status="supported", evidence=["experience:1"])
    line = cr.issue_line(r, cr.Coverage(id="R12", addressed=False, quote="", missing=missing))
    assert _LAB._UNCOVERED_RE.match(line).group(1) == "R12"
    draft = {"checks": {"requirements": {"passed": False, "issues": [line]}}}
    assert _LAB._uncovered_ids(draft) == {"R12"}
    state = LetterState(profile_id=1, job=JobInfo(job_id=1, title="Driver", company="LogiCo"), requirements=[r],
                        drafts=[Draft(version=1, text="x", checks={"requirements": Check(passed=False, issues=[line])})])
    assert guardrails.uncovered_count(state, state.drafts[0]) == 1


# ---------------------------------------------------------------------------
# letter_lab.py req-check: the parts that run without a model
# ---------------------------------------------------------------------------
@pytest.fixture()
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(_LAB, "RESULTS_DIR", tmp_path)
    return _LAB


def _args(**kw):
    import argparse
    base = dict(set="v2", label=None, runs=None, judges=None, compare=None)
    return argparse.Namespace(**(base | kw))


@pytest.mark.parametrize("kw,msg", [
    (dict(set="v1", label="x", runs="r", judges="t"), "needs --set v2"),
    (dict(runs="r", judges="t"), "Give --runs, --judges and --label"),
    (dict(label="x", judges="t"), "Give --runs, --judges and --label"),
])
def test_req_check_refuses_before_any_work(lab, capsys, kw, msg):
    assert lab.cmd_req_check(_args(**kw)) == 1
    assert msg in capsys.readouterr().out


def test_req_check_refuses_an_existing_label(lab, capsys):
    (lab.RESULTS_DIR / "req-check").mkdir()
    (lab.RESULTS_DIR / "req-check" / "x.json").write_text("{}")
    assert lab.cmd_req_check(_args(label="x", runs="r", judges="t")) == 1
    assert "pick a new --label" in capsys.readouterr().out


def test_req_check_compare_prints_runs_and_the_verdict(lab, capsys):
    out = lab.RESULTS_DIR / "req-check"
    out.mkdir()
    runs = CONTROL + [_run("s1", "strict", "small", 10, 20, 250, SAME), _run("s2", "strict", "small", 10, 25, 250, ONE_OFF)]
    for r in runs:
        r["totals"] |= {c: {"rows": 1, "judge_Y": 1, "split": 0, "false_pass": 0, "false_fail": 0, "agree": 1}
                        for c in erc.CATS}
        (out / f"{r['label']}.json").write_text(json.dumps(r))
    assert lab.cmd_req_check(_args(compare=[r["label"] for r in runs])) == 0
    text = capsys.readouterr().out
    assert "control/small" in text and "strict/small: PASS" in text
    assert lab.cmd_req_check(_args(compare=["c1", "nope"])) == 1
