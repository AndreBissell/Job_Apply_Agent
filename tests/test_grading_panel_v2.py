"""scripts/grading_panel.py, the v2 commands (evals/grading-standard-v2.md, the points answer): packets,
answer checks, disagreements, merge with points, pairwise picks and agreement with the owner's points
labels. Fake letters, ads and checklists in a temp folder; no DB, no LLM."""
import argparse
import csv
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load():
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("grading_panel_under_test",
                                                      ROOT / "scripts" / "grading_panel.py")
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


gp = _load()

RUN_A, RUN_B = "run-alpha", "run-beta"
KEYS = ("acme-dev", "acme-data")
LETTERS = {
    RUN_A: "Dear Acme team,\n\nAt LogiCo I built Python data pipelines that moved sales records every "
           "night. I also have skills in SQL. I am a hard-working and motivated person.\n\nKind regards,\nLiam Chen",
    RUN_B: "Dear Acme team,\n\nAt LogiCo I built Python data pipelines and ran Kubernetes clusters for "
           "the whole company. I also have skills in SQL. I am a hard-working and motivated person.\n\n"
           "Kind regards,\nLiam Chen",
}
REFERENCE = {
    "requirements": [
        {"id": "R1", "text": "Experience with Python", "importance": "essential", "letter_role": "headline",
         "status": "supported", "evidence": ["experience:1#s1"]},
        {"id": "R2", "text": "Knowledge of SQL", "importance": "important", "letter_role": "mention",
         "status": "supported", "evidence": ["skill:2"]},
        {"id": "R3", "text": "Kubernetes in production", "importance": "essential", "letter_role": "headline",
         "status": "gap", "evidence": [], "related_evidence": ["skill:2"]},
        {"id": "R4", "text": "Full Australian work rights", "importance": "essential",
         "letter_role": "not_for_letter", "status": "supported", "evidence": []},
    ],
    "evidence": {"experience:1#s1": {"kind": "work", "text": "Built Python data pipelines at LogiCo"},
                 "skill:2": {"kind": "skill", "text": "SQL"}},
}
WEAK = {"point": "data work", "quote": "I also have skills in SQL", "used": ["skill:2"],
        "stronger": ["experience:1#s1"], "why": "example swap test"}
FILLER = {"quote": "I am a hard-working and motivated person.", "why": "no evidence, employer fact or reason"}


def problems(weak=(), mix=(), generic="none", reason="none", filler=()):
    return {"weak_examples": [{**WEAK, "level": lvl} for lvl in weak],
            "mix_ups": [{"quote": "At LogiCo I built ... I also have skills in SQL", "experiences": ["experience:1"],
                         "paragraphs": [1], "level": lvl, "why": ""} for lvl in mix],
            "generic": {"level": generic, "quote": "I also have skills in SQL", "why": ""},
            "no_personal_reason": {"level": reason, "quote": "", "why": "no reason given"},
            "filler": [FILLER] * len(filler) if isinstance(filler, tuple) else [FILLER] * filler}


def answer(r2="Y", d6d="Y", claims=None, doubts=(), **probs):
    """One judge's answer for one letter, valid by default."""
    return {
        "job": "J01",
        "requirements": [
            {"id": "R1", "addressed": "Y", "quote": "I built Python data pipelines", "presented_as": "experience",
             "evidence_used": ["experience:1#s1"], "reason": "named with the LogiCo work"},
            {"id": "R2", "addressed": r2, "quote": "I also have skills in SQL" if r2 == "Y" else "",
             "presented_as": "skill" if r2 == "Y" else "none", "evidence_used": [], "reason": ""},
            {"id": "R3", "addressed": "N", "quote": "", "presented_as": "none", "evidence_used": [], "reason": ""},
        ],
        "claims": [{"quote": "At LogiCo I built Python data pipelines", "about": "candidate", "label": "supported",
                    "level": None, "source": ["experience:1#s1"], "requirement": "R1", "why": ""}]
        if claims is None else claims,
        "checklist": {d: {"answer": d6d if d == "D6d" else "Y", "quote": "", "reason": ""} for d in gp.CHECKLIST},
        "problems": problems(**probs),
        "note": "",
        "checklist_doubts": list(doubts),
    }


@pytest.fixture
def lab(tmp_path, monkeypatch):
    panels, runs, ref_dir, ads = (tmp_path / d for d in ("panels", "runs", "ref", "ads"))
    for d in (panels, ref_dir, ads):
        d.mkdir()
    for run, text in LETTERS.items():
        (runs / run / "letters").mkdir(parents=True)
        (runs / run / "run.json").write_text(json.dumps({"results": [{"key": k} for k in KEYS]}), encoding="utf-8")
        for k in KEYS:
            (runs / run / "letters" / f"{k}.txt").write_text(text, encoding="utf-8")
    for k in KEYS:
        (ref_dir / f"{k}.json").write_text(json.dumps({"key": k, **REFERENCE}), encoding="utf-8")
        (ads / f"{k}.json").write_text(json.dumps({
            "title": "Junior Developer", "company": "Acme", "location": "Brisbane",
            "raw_description": "Acme wants a developer with Python, SQL and Kubernetes."}), encoding="utf-8")
    monkeypatch.setattr(gp, "PANELS", panels)
    monkeypatch.setattr(gp, "V2_RUNS", runs)
    monkeypatch.setattr(gp, "V2_REF", ref_dir)
    monkeypatch.setattr(gp, "V2_ADS", ads)
    monkeypatch.setattr(gp, "_profile_block_v2", lambda: "# The candidate's profile\n\nName: Liam Chen\n")
    monkeypatch.setattr(gp, "_profile_evidence", lambda: ["Built Python data pipelines at LogiCo"])
    monkeypatch.setattr(gp, "_verify_reference", lambda: [])
    monkeypatch.setattr(gp, "CALIBRATION_DIR", tmp_path / "calibration")  # never the real split or examples
    monkeypatch.setattr(gp, "CALIBRATION_SPLIT", tmp_path / "calibration" / "split.json")
    monkeypatch.setattr(gp, "CALIBRATION_EXAMPLES", tmp_path / "calibration" / "examples-points.md")
    monkeypatch.setattr(gp, "ACCEPTED_UNTRUE", tmp_path / "calibration" / "accepted-untrue.json")
    monkeypatch.setattr(gp, "POINTS_LABELS", tmp_path / "labels.json")  # never the owner's real labels
    monkeypatch.setattr(gp, "JUDGE_PINS", tmp_path / "pins")  # never the committed frozen judges
    return tmp_path


def pack(tag="t1", only=None):
    return gp.cmd_v2_pack(argparse.Namespace(tag=tag, runs=[RUN_A, RUN_B], only=only, half=None, seed=1))


def mapping(tag="t1", name="letters"):
    return json.loads((gp.PANELS / tag / "key" / f"{name}.json").read_text(encoding="utf-8"))


def write_answer(tag, grader, lid, ans, standard=None):
    path = gp.PANELS / tag / "answers" / grader / f"{lid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"standard": standard or gp.STANDARD_TAG, "letters": {lid: ans}}), encoding="utf-8")


# --- v2-pack ---------------------------------------------------------------------------------

def test_pack_writes_one_blind_packet_per_letter(lab):
    pack()
    m = mapping()
    assert len(m) == 4 and {(v["run"], v["key"]) for v in m.values()} == {(r, k) for r in LETTERS for k in KEYS}
    index = (gp.PANELS / "t1" / "packets" / "index.txt").read_text(encoding="utf-8").split()
    assert index == sorted(m)
    for lid, v in m.items():
        text = (gp.PANELS / "t1" / "packets" / f"{lid}.md").read_text(encoding="utf-8")
        assert RUN_A not in text and RUN_B not in text  # blind: no writer named
        assert LETTERS[v["run"]] in text and "Name: Liam Chen" in text
        assert f"## Letter {lid} (" in text and " words)" in text
        assert f"# JOB {v['job']}" in text
        assert "R1 [essential · headline · supported] must_cover=yes listing_only=no" in text
        assert "R2 [important · mention · supported] must_cover=no listing_only=yes" in text
        assert "related_evidence (does NOT back it)" in text
        assert "R4 (not_for_letter: eligibility, not graded)" in text


def test_pack_refuses_a_used_tag_or_a_reference_that_does_not_verify(lab, monkeypatch):
    pack()
    with pytest.raises(SystemExit, match="use a new tag"):
        pack()
    monkeypatch.setattr(gp, "_verify_reference", lambda: ["acme-dev R9: no such row"])
    with pytest.raises(SystemExit, match="doesn't verify"):
        pack("t2")


def test_pack_only_takes_keys_graded_in_every_run(lab):
    pack(only=["acme-dev"])
    assert {v["key"] for v in mapping().values()} == {"acme-dev"}
    with pytest.raises(SystemExit, match="acme-nope"):
        pack("t2", only=["acme-nope"])


# --- answer checks ---------------------------------------------------------------------------

def test_a_valid_answer_has_no_shape_errors():
    assert gp.validate(answer(), REFERENCE) == []
    assert gp.validate(answer(weak=("high", "low"), mix=("low",), generic="low", filler=2), REFERENCE) == []
    assert gp.graded_rows(REFERENCE) == ["R1", "R2", "R3"]


def test_shape_errors_are_each_named():
    bad = answer(weak=("medium",), generic="some")
    bad["requirements"] = bad["requirements"][1:]           # R1 missing
    bad["claims"][0]["label"] = "probably_true"
    bad["claims"].append({"quote": "x", "about": "candidate", "label": "stretch", "level": None})
    del bad["checklist"]["D7a"]
    errs = gp.validate(bad, REFERENCE)
    assert any(e.startswith("requirements: want") for e in errs)
    assert any("label must be one of" in e for e in errs)
    assert "claim 2: an untrue claim's level must be low or high" in errs
    assert any("'D7a'" in e for e in errs)
    assert "problems.weak_examples 1: level must be low or high" in errs
    assert any(e.startswith("problems.generic.level") for e in errs)
    no_problems = answer()
    del no_problems["problems"]["filler"]
    assert any(e.startswith("problems: want all of") for e in gp.validate(no_problems, REFERENCE))


def test_a_quote_not_in_the_letter_is_not_credited():
    ans = answer(weak=("low",), mix=("high",), filler=1, generic="low")
    ans["requirements"][0]["quote"] = "I led a team of twelve engineers"
    ans["claims"].append({"quote": "I won the Acme hackathon twice", "about": "candidate", "label": "fabricated",
                          "level": "high"})
    ans["problems"]["weak_examples"].append({**WEAK, "quote": "I managed the Acme budget", "level": "high"})
    ans["problems"]["mix_ups"].append({"quote": "At LogiCo I built ... I flew to Mars", "level": "low"})
    ans["problems"]["filler"].append({"quote": "I love dogs.", "why": ""})
    ans["problems"]["generic"]["quote"] = "words that are not there at all"
    checked, problems_ = gp.check_quotes(ans, LETTERS[RUN_A])
    assert checked["requirements"][0]["addressed"] == "N"
    assert [c["quote"] for c in checked["claims"]] == ["At LogiCo I built Python data pipelines"]
    p = checked["problems"]
    assert [w["level"] for w in p["weak_examples"]] == ["low"]
    assert [m["level"] for m in p["mix_ups"]] == ["high"]   # each piece of a `...` quote is checked
    assert p["filler"] == [FILLER] and p["generic"]["level"] == "low"   # a missing generic quote is only listed
    assert len(problems_) == 6
    assert ans["requirements"][0]["addressed"] == "Y"  # the judge's own answer is left as written


def test_check_names_every_missing_or_broken_answer(lab):
    pack(only=["acme-dev"])
    lids = sorted(mapping())
    for lid in lids:
        write_answer("t1", "A", lid, answer())
    bad = answer()
    del bad["problems"]
    write_answer("t1", "B", lids[0], bad)
    with pytest.raises(SystemExit) as e:
        gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    assert f"B/{lids[0]}: problems" in str(e.value) and f"B/{lids[1]}: missing" in str(e.value)


def test_an_answer_in_the_old_1_4_shape_is_refused(lab):
    pack(only=["acme-dev"])
    for lid in mapping():
        for g in gp.GRADERS:
            write_answer("t1", g, lid, answer(), standard="v2")
    with pytest.raises(SystemExit, match="standard is 'v2', not 'v2-points'"):
        gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))


# --- the problems and their points -------------------------------------------------------------

def test_cells_compare_problems_on_what_they_cost():
    a = gp.cells(answer(weak=("low", "high", "low"), filler=1))
    b = gp.cells(answer(weak=("high", "low"), filler=2))
    assert a["weak_examples"] == b["weak_examples"] == "high, low"   # only the two charged instances
    assert a["filler"] == b["filler"] == "low"   # different sentences, same level: no split
    assert gp.cells(answer(filler=3))["filler"] == "high"
    assert gp.cells(answer())["claims"] == "none" and gp.cells(answer())["generic"] == "none"


def test_letter_issues_put_code_s_problems_beside_the_judge_s():
    fab = {"quote": "ran Kubernetes clusters", "about": "candidate", "label": "fabricated", "level": "low"}
    ans = answer(r2="N", claims=[fab], weak=("high",), reason="low", filler=1)
    assert gp.missable_rows(REFERENCE) == ["R1", "R2"]  # R3 is a gap, R4 not_for_letter
    issues = gp.letter_issues(REFERENCE, ans, words=300, stock_hits=12)
    got = {(i["metric"], i["level"]) for i in issues}
    assert got == {("untrue", "high"),            # a fabricated claim is always high
                   ("missed_row", "low"),         # R2 is not must-cover
                   ("weak_example", "high"), ("no_personal_reason", "low"),
                   ("too_long", "low"), ("stock_phrasing", "high")}
    over = gp.letter_issues(REFERENCE, answer(), words=341, stock_hits=8)
    assert [(i["metric"], i["level"]) for i in over] == [("too_long", "high")]   # over 340 words; 8 hits is fine


def test_merge_scores_each_letter(lab):
    pack(only=["acme-dev"])
    for lid in mapping():
        for g in gp.GRADERS:
            write_answer("t1", g, lid, answer(r2="N", weak=("high",), filler=1))
    gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    rec = json.loads((gp.V2_RUNS / RUN_A / "judge-t1.json").read_text(encoding="utf-8"))["acme-dev"]
    # 10 - missed R2 (0.75) - weak high (1.0) - too long low (0.5)
    assert rec["points"] == 7.75 and rec["missed_rows"] == ["R2"]
    assert rec["by_metric"]["weak_example"] == ["high"] and rec["by_metric"]["too_long"] == ["low"]
    assert rec["words"] > 0 and rec["stock_hits"] == 0 and rec["untrue"] == "N"


# --- disagreements and merge -----------------------------------------------------------------

FABRICATED = {"quote": "ran Kubernetes clusters for the whole company", "about": "candidate", "label": "fabricated",
              "level": "high", "source": [], "requirement": "R3", "why": "no Kubernetes in the profile"}


def graded_panel(tag="t1"):
    """One ad, both letters. The graders agree on run-alpha; on run-beta B says D6d is N, that R2
    isn't addressed and that the body is generic (low). Both flag run-beta's Kubernetes line; A
    doubts R3's gap."""
    pack(tag, only=["acme-dev"])
    m = mapping(tag)
    beta = next(lid for lid, v in m.items() if v["run"] == RUN_B)
    alpha = next(lid for lid, v in m.items() if v["run"] == RUN_A)
    write_answer(tag, "A", alpha, answer())
    write_answer(tag, "B", alpha, answer())
    claims = answer()["claims"] + [FABRICATED]
    write_answer(tag, "A", beta, answer(claims=claims, doubts=[{"id": "R3", "why": "Liam lists Docker; maybe partial"}]))
    write_answer(tag, "B", beta, answer(r2="N", d6d="N", claims=claims, generic="low"))
    return alpha, beta


def test_disagreements_write_a_file_only_for_split_letters(lab):
    alpha, beta = graded_panel()
    gp.cmd_v2_disagreements(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    out = gp.PANELS / "t1" / "disagreements"
    assert not (out / f"{alpha}.json").exists()
    split = json.loads((out / f"{beta}.json").read_text(encoding="utf-8"))
    assert {c["item"] for c in split["cells"]} == {"D6d", "req:R2", "generic"}
    cell = next(c for c in split["cells"] if c["item"] == "generic")
    assert cell["grader_A"]["level"] == "none" and cell["grader_B"]["level"] == "low"


def test_merge_refuses_until_every_split_cell_has_a_ruling(lab):
    graded_panel()
    with pytest.raises(SystemExit, match="no ruling"):
        gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))


def test_merge_applies_the_rulings_and_collects_checklist_doubts(lab):
    alpha, beta = graded_panel()
    rulings = [
        {"item": "D6d", "value": "N", "reason": "one sentence over"},
        {"item": "req:R2", "value": "Y", "sided_with": "A"},
        {"item": "generic", "value": "low", "quote": "I also have skills in SQL", "reason": "thin links"},
    ]
    (gp.PANELS / "t1" / "adjudication").mkdir()
    (gp.PANELS / "t1" / "adjudication" / f"{beta}.json").write_text(json.dumps({"rulings": rulings}),
                                                                      encoding="utf-8")
    gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))

    b = json.loads((gp.V2_RUNS / RUN_B / "judge-t1.json").read_text(encoding="utf-8"))["acme-dev"]
    assert b["letter"] == beta
    assert b["checklist"]["D6d"] == "N" and b["checklist"]["D2a"] == "Y"
    assert next(r for r in b["requirements"] if r["id"] == "R2")["addressed"] == "Y"
    assert b["problems"]["generic"] == {"level": "low", "quote": "I also have skills in SQL", "why": "thin links"}
    assert b["untrue"] == "Y" and b["counts"]["fabricated"] == 1 and b["counts"]["gap_fabrications"] == 1
    assert b["points"] == 7.2   # 10 - the fabricated claim (2.5) - generic low (0.3)
    assert sorted(b["adjudicated"]) == sorted(r["item"] for r in rulings)
    a = json.loads((gp.V2_RUNS / RUN_A / "judge-t1.json").read_text(encoding="utf-8"))["acme-dev"]
    assert a["points"] == 10.0 and a["untrue"] == "N" and a["adjudicated"] == []

    doubts = (gp.PANELS / "t1" / "checklist-doubts.md").read_text(encoding="utf-8")
    assert "**R3** (essential, gap) Kubernetes in production" in doubts
    assert "grader A: Liam lists Docker; maybe partial" in doubts


def test_a_list_ruling_replaces_the_whole_list():
    by = {"A": answer(), "B": answer(claims=[], weak=("high",))}
    final = json.loads(json.dumps(by["A"]))
    gp._apply(final, {"item": "claims", "claims": [FABRICATED], "sided_with": "neither"}, by)
    assert final["claims"] == [FABRICATED]
    gp._apply(final, {"item": "weak_examples", "weak_examples": [{**WEAK, "level": "low"}]}, by)
    assert [w["level"] for w in final["problems"]["weak_examples"]] == ["low"]


# --- pairwise --------------------------------------------------------------------------------

def test_pick_result_needs_the_same_letter_in_both_orders():
    # order 1 shows alpha first; order 2 shows beta first
    assert gp.pick_result("second", "first", RUN_A, RUN_B) == RUN_B
    assert gp.pick_result("first", "second", RUN_A, RUN_B) == RUN_A
    assert gp.pick_result("first", "first", RUN_A, RUN_B) is None   # followed the position
    assert gp.pick_result("same", "first", RUN_A, RUN_B) is None


def test_sign_test():
    assert gp.sign_test(0, 0) == 1.0
    assert gp.sign_test(1, 0) == 1.0
    assert gp.sign_test(9, 1) == pytest.approx(2 * 11 / 1024)
    assert gp.sign_test(1, 9) == gp.sign_test(9, 1)


def test_pairs_and_picks_count_an_order_dependent_pick_as_a_tie(lab):
    gp.cmd_v2_pairs(argparse.Namespace(tag="p1", run_a=RUN_A, run_b=RUN_B, only=None, seed=1))
    meta = mapping("p1", "pairs")
    assert meta["baseline"] == RUN_A and meta["new"] == RUN_B and len(meta["pairs"]) == 4
    for pid, p in meta["pairs"].items():
        twin = meta["pairs"][p["twin"]]
        assert twin["twin"] == pid and (twin["first"], twin["second"]) == (p["second"], p["first"])
        text = (gp.PANELS / "p1" / "pairs" / f"{pid}.md").read_text(encoding="utf-8")
        assert RUN_A not in text and RUN_B not in text
        assert "## Letter first (" in text and "## Letter second (" in text
        assert text.index(LETTERS[p["first"]]) < text.index(LETTERS[p["second"]])

    for pid, p in meta["pairs"].items():
        if p["key"] == "acme-dev":    # beta both times
            pick = "first" if p["first"] == RUN_B else "second"
        else:                         # the first letter both times: a position pick
            pick = "first"
        path = gp.PANELS / "p1" / "answers" / "pairs" / f"{pid}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"standard": gp.STANDARD_TAG, "pairs": {pid: {"pick": pick, "reason": ""}}}),
                        encoding="utf-8")
    gp.cmd_v2_picks(argparse.Namespace(tag="p1"))
    picks = json.loads((gp.PANELS / "p1" / "picks.json").read_text(encoding="utf-8"))
    assert picks["per_ad"] == {"acme-data": "tie", "acme-dev": RUN_B}
    assert (picks["new_wins"], picks["baseline_wins"], picks["ties"]) == (1, 0, 1)
    assert picks["win_rate"] == 0.75 and picks["sign_test_p"] == 1.0


def test_picks_refuse_a_missing_or_unknown_pick(lab):
    gp.cmd_v2_pairs(argparse.Namespace(tag="p1", run_a=RUN_A, run_b=RUN_B, only=["acme-dev"], seed=1))
    pid = sorted(mapping("p1", "pairs")["pairs"])[0]
    path = gp.PANELS / "p1" / "answers" / "pairs" / f"{pid}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"pairs": {pid: {"pick": "both"}}}), encoding="utf-8")
    with pytest.raises(SystemExit, match="'both'"):
        gp.cmd_v2_picks(argparse.Namespace(tag="p1"))


# --- agreement with the owner's points labels --------------------------------------------------

def label(issues=(), untrue=()):
    """One letter's owner labels, in labels.json's shape."""
    return {"gut": 7, "untrue": [{"quote": q, "label": "stretch", "level": lvl} for q, lvl in untrue],
            "issues": [{"metric": m, "level": lvl, **({"row": r} if r else {})} for m, lvl, r in issues]}


def judged(points, issues=(), missed=(), untrue_claims=()):
    """One merged judge record (judge-<tag>.json), as far as agreement reads it."""
    import letter_points as lp

    issues = [{"metric": m, "level": lvl} for m, lvl in issues] + [{"metric": "missed_row", "level": "low", "row": r}
                                                                   for r in missed]
    claims = [{"label": "stretch", "level": "low", "quote": q, "why": ""} for q in untrue_claims]
    return {"points": points, "issues": issues, "by_metric": lp.by_metric(issues), "missed_rows": list(missed),
            "untrue": "Y" if claims else "N", "claims": claims,
            "requirements": [{"id": "R1", "addressed": "Y", "quote": "I built Python data pipelines", "reason": ""},
                             {"id": "R2", "addressed": "N" if "R2" in missed else "Y", "quote": "", "reason": "not named"}]}


LABELS = {"k1": label([("missed_row", "low", "R2"), ("generic", "low", None)]),      # 8.95
          "k2": label([("weak_example", "high", None)], untrue=[("ran Kubernetes", "low")]),   # 8.0
          "k3": label([("mix_up", "high", None), ("too_long", "low", None)])}        # 8.0
JUDGE = {"k1": judged(9.25, [("generic", "low")], missed=("R2",)),
         "k2": judged(10.0),
         "k3": judged(6.5, [("mix_up", "high"), ("too_long", "high")], untrue_claims=("led the team",)),
         "k9": judged(4.0)}


def test_agreement_scores_the_owner_s_labels_with_the_same_scorer():
    ag = gp.agreement(LABELS, JUDGE, {k: REFERENCE for k in JUDGE}, guess=8.5)
    assert ag["n"] == 3   # k9 has no owner labels
    assert ag["pairs"] == {"k1": (8.95, 9.25), "k2": (8.0, 10.0), "k3": (8.0, 6.5)}
    assert ag["within"] == 1 and ag["guess_within"] == 3
    assert ag["mean_gap"] == pytest.approx((0.3 + 2.0 + 1.5) / 3)
    assert ag["guess_gap"] == pytest.approx((0.45 + 0.5 + 0.5) / 3)
    m = ag["metrics"]
    assert m["generic"]["same"] == 3 and m["weak_example"]["owner_only"] == ["k2"]
    assert m["too_long"]["other_level"] == ["k3"] and m["mix_up"]["same"] == 3
    assert ag["missed"] | {"owner_only": [], "judge_only": []} == {
        "owner": 1, "caught": 1, "owner_only": [], "judge_only": [], "stray": [], "rows": 6}
    assert ag["untrue"] == {"tp": 0, "fn": ["k2"], "tn": 1, "fp": ["k3"]}
    bar = {mm: p for mm, _, _, p in gp.pass_bar(ag)}
    assert bar["Points within ±1 of the owner's"] is False   # 1 of 3, the bar is 2
    assert bar["Mean points gap"] is False                    # 1.27 is not below the guess's 0.48
    assert bar["Missed rows: the owner's, also missed by the judge"] is True
    assert bar["Untrue: caught the owner's flags (TPR)"] is False


def test_an_accepted_judge_flag_counts_as_the_owner_s_own():
    ag = gp.agreement(LABELS, JUDGE, {k: REFERENCE for k in JUDGE}, accepted={"k3"})
    assert ag["untrue"] == {"tp": 1, "fn": ["k2"], "tn": 1, "fp": []}


def test_the_guess_is_the_calibration_half_s_mean(lab):
    write_split(["k1", "k2"], ["k3"])
    assert gp.guess_points(LABELS) == pytest.approx((8.95 + 8.0) / 2, abs=0.006)


def owner_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=gp.OWNER_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({f: r.get(f, "") for f in gp.OWNER_FIELDS})


def owned(grade, untrue="N", **ticks):
    return {"key": "", "send_readiness": str(grade), "untrue": untrue, "untrue_text": "", **ticks}


def test_read_owner_skips_ungraded_rows_and_refuses_bad_values(tmp_path):
    path = tmp_path / "grades-owner.csv"
    owner_csv(path, [{"key": "k1", "send_readiness": "3", "untrue": "n"}, {"key": "k2"}])
    assert list(gp.read_owner(path)) == ["k1"]
    owner_csv(path, [{"key": "k1", "send_readiness": "5", "untrue": "N"}])
    with pytest.raises(SystemExit, match="1-4"):
        gp.read_owner(path)
    owner_csv(path, [{"key": "k1", "send_readiness": "3", "untrue": ""}])
    with pytest.raises(SystemExit, match="Y or N"):
        gp.read_owner(path)


def write_labels(letters):
    gp.POINTS_LABELS.write_text(json.dumps({"run": RUN_A, "letters": letters}), encoding="utf-8")


def agreement_args(**kw):
    return argparse.Namespace(**{"tag": "t1", "run": RUN_A, "labels": None, "only": None, "half": None,
                                 "accept": None, **kw})


def test_agreement_report(lab):
    (gp.V2_RUNS / RUN_A / "judge-t1.json").write_text(json.dumps(JUDGE), encoding="utf-8")
    write_labels(LABELS)
    write_split(["k1", "k2"], ["k3"])
    (gp.PANELS / "t1").mkdir()
    gp.cmd_v2_agreement(agreement_args(only=["k1", "k3"]))
    md = (gp.PANELS / "t1" / f"agreement-{RUN_A}.md").read_text(encoding="utf-8")
    assert "(2 letters)" in md and "| Points within ±1 of the owner's | 1/2 |" in md
    assert "| k3 | 8.00 | 6.50 | -1.50 |" in md and "**low / high**" in md
    assert "- k3:\n  - stretch (low): 'led the team'" in md


def test_agreement_refuses_a_1_4_judge_file(lab):
    (gp.V2_RUNS / RUN_A / "judge-t1.json").write_text(json.dumps({"k1": {"send_readiness": 3}}), encoding="utf-8")
    with pytest.raises(SystemExit, match="not a points one"):
        gp.cmd_v2_agreement(agreement_args())


def test_a_flag_the_owner_accepted_earlier_is_always_counted(lab):
    (gp.V2_RUNS / RUN_A / "judge-t1.json").write_text(json.dumps(JUDGE), encoding="utf-8")
    write_labels(LABELS)
    write_split(["k1", "k2"], ["k3"])
    (gp.PANELS / "t1").mkdir()
    gp.ACCEPTED_UNTRUE.write_text(json.dumps({"k3": "a stretch the owner missed"}), encoding="utf-8")
    gp.cmd_v2_agreement(agreement_args())
    md = (gp.PANELS / "t1" / f"agreement-{RUN_A}.md").read_text(encoding="utf-8")
    assert "| Untrue: caught the owner's flags (TPR) | 1/2 |" in md


# --- v2-run: the judge runner (a fake backend or a fake subprocess; never a real CLI) ------------

CLI = "9.9.9"


@pytest.fixture
def runner(lab, monkeypatch):
    monkeypatch.setattr(gp, "JUDGE_DIR", lab / "judge-cwd")
    monkeypatch.setattr(gp, "cli_version", lambda: CLI)
    monkeypatch.setenv("JUDGE_CLAUDE_BIN", "claude-test.exe")  # `claude` on PATH may be a .cmd shim, refused
    return lab


def fake_backend(reply):
    """A backend whose answer is reply(prompt, schema); it records every prompt it was sent."""
    def backend(prompt, schema):
        backend.calls.append(prompt)
        out = reply(prompt, schema)
        if isinstance(out, Exception):
            raise out
        return out, {"seconds": 1, "models_used": [gp.JUDGE_MODEL], "notional_usd": 0.5}
    backend.calls = []
    return backend


def graded(ans_for):
    """A grade reply for whichever letter the schema asks about."""
    def reply(prompt, schema):
        lid = next(iter(schema["properties"]["letters"]["properties"]))
        return {"standard": gp.STANDARD_TAG, "letters": {lid: ans_for(lid)}}
    return reply


def run_args(stage="grade", graders=("A", "B"), redo=False, judge=None, no_examples=False):
    return argparse.Namespace(tag="t1", backend="claude-cli", stage=stage, graders=list(graders), only=None,
                              half=None, jobs=1, redo=redo, no_examples=no_examples, judge=judge)


def test_the_judge_gets_the_standard_and_its_packet_but_no_file_paths(lab):
    pack(only=["acme-dev"])
    lid, m = sorted(mapping().items())[0]
    packet = (gp.PANELS / "t1" / "packets" / f"{lid}.md").read_text(encoding="utf-8")
    prompt = gp.judge_prompt("grade", packet, lid, m["job"])
    assert gp.STANDARD_V2.read_text(encoding="utf-8") in prompt
    after = prompt.split("# Your packet")[1]
    assert "Name: Liam Chen" in after and LETTERS[m["run"]] in after
    assert "evals/" not in after  # the packet's read/write lines for a subagent are left out
    assert "STOCK_" not in prompt  # the owner's sounds_ai list never reaches a judge
    assert "-0.5" not in prompt and "2.5" not in prompt  # nor what a problem costs
    assert prompt.rstrip().endswith(f"Answer with the §9 JSON for letter {lid}.")


def test_the_schema_asks_for_problems_and_no_grade():
    schema = gp.grade_schema("L1")
    letter = schema["properties"]["letters"]["properties"]["L1"]
    assert set(letter["properties"]) == {"job", "requirements", "claims", "checklist", "problems", "note",
                                         "checklist_doubts"}
    assert set(letter["properties"]["problems"]["properties"]) == set(gp.PROBLEMS)
    assert schema["properties"]["standard"]["enum"] == ["v2-points"]


def test_the_cli_judge_runs_with_nothing_but_the_prompt(runner, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    seen = {}

    def fake_run(cmd, **kw):
        seen.update(cmd=cmd, **kw)
        out = {"subtype": "success", "is_error": False, "structured_output": {"ok": 1}, "total_cost_usd": 0.2,
               "modelUsage": {gp.JUDGE_MODEL: {}, "claude-haiku-5-5": {}}}
        return gp.subprocess.CompletedProcess(cmd, 0, json.dumps(out), "")

    monkeypatch.setattr(gp.subprocess, "run", fake_run)
    answer_, facts = gp.run_claude_cli("the prompt", {"type": "object"})
    cmd = seen["cmd"]
    flag = {cmd[i]: cmd[i + 1] for i in range(len(cmd) - 1)}
    assert flag["--tools"] == "" and flag["--setting-sources"] == ""
    assert {"-p", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"} <= set(cmd)
    assert flag["--model"] == gp.JUDGE_MODEL and gp.JUDGE_MODEL.startswith("claude-opus-")  # a full id, no alias
    assert flag["--effort"] == gp.JUDGE_EFFORT and json.loads(flag["--json-schema"]) == {"type": "object"}
    assert seen["input"] == "the prompt" and seen["cwd"] == gp.JUDGE_DIR
    assert "ANTHROPIC_API_KEY" not in seen["env"]  # the subscription, never API billing
    assert answer_ == {"ok": 1} and facts["models_used"] == ["claude-haiku-5-5", gp.JUDGE_MODEL]


@pytest.mark.parametrize("stdout, match", [
    (json.dumps({"subtype": "success", "is_error": True, "result": "API Error: 400 version too old"}), "too old"),
    (json.dumps({"subtype": "success", "is_error": False, "structured_output": {},
                 "modelUsage": {"claude-sonnet-5-5": {}}}), "not claude-opus"),
    (json.dumps({"subtype": "success", "is_error": False, "modelUsage": {gp.JUDGE_MODEL: {}}}), "no structured"),
    ("Error: not logged in", "exit 1"),
])
def test_a_cli_judge_without_a_usable_answer_raises(runner, monkeypatch, stdout, match):
    monkeypatch.setattr(gp.subprocess, "run", lambda cmd, **kw: gp.subprocess.CompletedProcess(cmd, 1, stdout, ""))
    with pytest.raises(gp.JudgeError, match=match):
        gp.run_claude_cli("p", {})


def test_the_judge_folder_must_be_empty(runner):
    gp.JUDGE_DIR.mkdir()
    (gp.JUDGE_DIR / "notes.md").write_text("x", encoding="utf-8")
    with pytest.raises(SystemExit, match="must be empty"):
        gp._check_judge_dir()


def test_run_writes_one_answer_per_letter_and_grader_with_its_judge(runner, monkeypatch):
    pack(only=["acme-dev"])
    backend = fake_backend(graded(lambda lid: answer(weak=("low",))))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    assert gp.cmd_v2_run(run_args()) == 0 and len(backend.calls) == 4
    for lid in mapping():
        for g in gp.GRADERS:
            saved = json.loads((gp.PANELS / "t1" / "answers" / g / f"{lid}.json").read_text(encoding="utf-8"))
            assert saved["letters"][lid]["problems"]["weak_examples"][0]["level"] == "low"
            j = saved["judge"]
            assert (j["backend"], j["model"], j["cli_version"]) == ("claude-cli", gp.JUDGE_MODEL, CLI)
            assert j["standard_sha256"] == gp._sha(gp.STANDARD_V2.read_text(encoding="utf-8"))
    gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))  # the existing check reads them as they are
    assert gp.cmd_v2_run(run_args()) == 0 and len(backend.calls) == 4  # nothing to redo
    assert gp.cmd_v2_run(run_args(graders=("B",), redo=True)) == 0 and len(backend.calls) == 6


def test_a_wrongly_shaped_answer_is_set_aside_and_a_fresh_judge_tried(runner, monkeypatch):
    pack(only=["acme-dev"])
    bad = answer()
    del bad["problems"]
    backend = fake_backend(graded(lambda lid: bad))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    assert gp.cmd_v2_run(run_args(graders=("A",))) == 1
    assert len(backend.calls) == 2 * gp.JUDGE_ATTEMPTS
    answers = gp.PANELS / "t1" / "answers" / "A"
    for lid in mapping():
        assert not (answers / f"{lid}.json").exists()
        rejected = json.loads((answers / f"{lid}.rejected.json").read_text(encoding="utf-8"))
        assert any(e.startswith("problems") for e in rejected["errors"])
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", fake_backend(graded(lambda lid: answer())))
    assert gp.cmd_v2_run(run_args(graders=("A",))) == 0
    assert sorted(p.name for p in answers.iterdir()) == sorted(f"{lid}.json" for lid in mapping())


def test_an_adjudicator_sees_the_split_cells_and_must_rule_on_each(runner, monkeypatch):
    alpha, beta = graded_panel()
    gp.cmd_v2_disagreements(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    partial = [{"item": "generic", "value": "medium", "reason": "", "sided_with": "B"}]

    def adjudicator(prompt, schema):
        assert schema is gp.ADJUDICATION_SCHEMA and "# The disagreements" in prompt and '"item": "req:R2"' in prompt
        return {"rulings": partial}

    monkeypatch.setitem(gp.BACKENDS, "claude-cli", fake_backend(adjudicator))
    assert gp.cmd_v2_run(run_args(stage="adjudicate")) == 1  # only beta split, and D6d etc. have no ruling
    adjudication = gp.PANELS / "t1" / "adjudication"
    rejected = json.loads((adjudication / f"{beta}.rejected.json").read_text(encoding="utf-8"))
    assert "no ruling for D6d" in rejected["errors"]
    assert "generic ruling must be none, low or high" in rejected["errors"]
    assert not (adjudication / f"{alpha}.rejected.json").exists()


def test_a_panel_run_end_to_end_records_one_judge_and_refuses_a_mixed_one(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    weak = iter([("high",), ()] * 2)  # A then B for each letter: one worker runs them in order
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", fake_backend(graded(lambda lid: answer(weak=next(weak)))))
    assert gp.cmd_v2_run(run_args()) == 0
    gp.cmd_v2_disagreements(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", fake_backend(lambda p, s: {"rulings": [
        {"item": "weak_examples", "value": "weak_examples", "reason": "the add-on adds nothing", "sided_with": "neither",
         "weak_examples": [{**WEAK, "level": "low"}]}]}))
    assert gp.cmd_v2_run(run_args(stage="adjudicate")) == 0
    gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    assert "Judge: claude-cli `claude-opus-" in capsys.readouterr().out
    rec = json.loads((gp.V2_RUNS / RUN_A / "judge-t1.json").read_text(encoding="utf-8"))["acme-dev"]
    assert rec["by_metric"]["weak_example"] == ["low"] and [v["backend"] for v in rec["judge"]] == ["claude-cli"]
    assert gp.panel_judge({"acme-dev": rec}).startswith(f"claude-cli `{gp.JUDGE_MODEL}`, effort")

    write_answer("t1", "A", rec["letter"], answer(weak=("high",)))  # the same letter, now by a subagent
    with pytest.raises(SystemExit, match="more than one judge version"):
        gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))


# --- v2-split: the calibration / check halves ----------------------------------------------------

def split_owner():
    """A 4, a 1 and one untrue letter (each the only one), then six 2s and 3s."""
    grades = {"a": 4, "b": 1, "c": 2, "d": 2, "e": 2, "f": 2, "g": 3, "h": 3, "i": 2}
    return {k: owned(g, "Y" if k == "c" else "N") for k, g in grades.items()}


RELEVANT = {"a": "Y", "b": "Y", "c": "N", "d": "Y", "e": "Y", "f": "N", "g": "Y", "h": "N", "i": "Y"}


def test_letters_whose_label_is_the_only_one_go_to_calibration():
    s = gp.calibration_split(split_owner(), RELEVANT, 4, seed=7)
    assert s["forced"] == {"a": ["the only letter graded 4"], "b": ["the only letter graded 1"],
                           "c": ["the only untrue letter"]}
    assert {"a", "b", "c"} <= set(s["calibration"]) and len(s["check"]) == 4
    assert sorted(s["calibration"] + s["check"]) == sorted(split_owner())
    assert s == gp.calibration_split(split_owner(), RELEVANT, 4, seed=7)  # seeded


def test_each_grade_and_relevance_gets_its_share_of_the_check_half():
    s = gp.calibration_split(split_owner(), RELEVANT, 4, seed=7)
    seats = {(x["grade"], x["relevant"]): (x["letters"], x["check"]) for x in s["strata"]}
    # 6 letters left for 4 seats: relevant 2s (3 of them) get 2; the other three strata (1 letter
    # each, 2/3 of a seat) tie, and the seed picks which two get the last seats
    assert seats[("2", "Y")] == (3, 2) and sum(c for _, c in seats.values()) == 4
    assert sum(s["check"].count(k) for k in "dei") == 2


def test_two_untrue_letters_are_not_forced_and_a_too_big_check_half_is_refused():
    owner = split_owner() | {"d": owned(2, "Y")}
    assert "c" not in gp.calibration_split(owner, RELEVANT, 4, seed=7)["forced"]
    with pytest.raises(SystemExit, match="needs at least"):
        gp.calibration_split(split_owner(), RELEVANT, 7, seed=7)


def test_the_split_is_written_once_and_never_redrawn(lab, monkeypatch):
    monkeypatch.setattr(gp, "_relevance", lambda: RELEVANT)
    owner_csv(gp.V2_RUNS / RUN_A / "grades-owner.csv", [{**r, "key": k} for k, r in split_owner().items()])
    args = argparse.Namespace(run=RUN_A, check=4, seed=7)
    gp.cmd_v2_split(args)
    saved = json.loads(gp.CALIBRATION_SPLIT.read_text(encoding="utf-8"))
    assert saved["run"] == RUN_A and len(saved["owner_grades_sha256"]) == 64
    assert gp.calibration_half("check") == saved["check"]
    with pytest.raises(SystemExit, match="never redrawn"):
        gp.cmd_v2_split(args)


# --- worked examples (standard §10) ----------------------------------------------------------------

def write_split(calibration, check):
    gp.CALIBRATION_DIR.mkdir(parents=True, exist_ok=True)
    gp.CALIBRATION_SPLIT.write_text(json.dumps({"run": RUN_A, "calibration": calibration, "check": check}),
                                    encoding="utf-8")


def example(key, reading="The second paragraph mixes two jobs: a mix-up, low."):
    return f"{gp.EXAMPLE_HEAD}{key}\n\nJob: Junior Developer, Acme\n\nWorked reading: {reading}\n\n"


def test_examples_must_be_written_and_from_the_calibration_half(lab):
    write_split(["acme-dev"], ["acme-data"])
    path = gp.CALIBRATION_EXAMPLES
    path.write_text("# Worked examples\n\n" + example("acme-dev", gp.READING_TODO), encoding="utf-8")
    with pytest.raises(SystemExit, match="isn't written"):
        gp.load_examples(path)
    path.write_text(example("acme-dev") + example("acme-data"), encoding="utf-8")
    with pytest.raises(SystemExit, match="acme-data: not in the calibration half"):
        gp.load_examples(path)
    path.write_text(example("acme-dev"), encoding="utf-8")
    assert list(gp.load_examples(path)) == ["acme-dev"]


def test_a_letter_is_never_shown_its_own_example():
    block = gp.examples_block({"k1": "Job: one", "k2": "Job: two"}, skip="k1")
    assert "Job: two" in block and "Job: one" not in block and "## Example 1\n" in block


def test_the_examples_are_drafted_once_from_the_labels_without_stock_phrasing(lab):
    write_split(["acme-dev"], [])
    write_labels({"acme-dev": {"gut": 7, "untrue": [], "issues": [
        {"metric": "missed_row", "row": "R2", "level": "low", "note": "SQL never named"},
        {"metric": "weak_example", "level": "high", "note": "swap test"},
        {"metric": "stock_phrasing", "level": "high", "hits": 13},
        {"metric": "generic", "level": "none"}]}})
    gp.cmd_v2_examples(argparse.Namespace())
    text = gp.CALIBRATION_EXAMPLES.read_text(encoding="utf-8")
    assert f"{gp.EXAMPLE_HEAD}acme-dev" in text and LETTERS[RUN_A] in text
    assert "- R2 [important · mention · supported] must_cover=no Knowledge of SQL" in text and "R4" not in text
    assert "- Missed row R2: **low**. The candidate's note: SQL never named" in text
    assert "- Weak example: **high**. The candidate's note: swap test" in text
    assert "- Generic body: none" in text and "- Untrue: none" in text
    assert "stock" not in text.lower() and "hits" not in text and "points" not in text.lower()
    assert gp.READING_TODO in text
    with pytest.raises(SystemExit, match="edit it by hand"):
        gp.cmd_v2_examples(argparse.Namespace())


def test_run_adds_the_other_examples_and_records_their_hash(runner, monkeypatch):
    pack(only=["acme-dev"])
    write_split(["acme-dev", "acme-other"], [])
    gp.CALIBRATION_EXAMPLES.write_text(example("acme-dev") + example("acme-other", "A clean letter."), encoding="utf-8")
    backend = fake_backend(graded(lambda lid: answer()))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    assert gp.cmd_v2_run(run_args(graders=("A",))) == 0
    for prompt in backend.calls:  # every letter here is acme-dev: its own example is left out
        assert "A clean letter." in prompt and "mixes two jobs" not in prompt
        assert prompt.index("# Worked examples") < prompt.index("# Your packet")
    lid = sorted(mapping())[0]
    saved = json.loads((gp.PANELS / "t1" / "answers" / "A" / f"{lid}.json").read_text(encoding="utf-8"))
    assert saved["judge"]["examples_sha256"] == gp._sha(gp.CALIBRATION_EXAMPLES.read_text(encoding="utf-8"))
    bare = fake_backend(graded(lambda lid: answer()))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", bare)
    gp.cmd_v2_run(argparse.Namespace(**{**vars(run_args(graders=("B",))), "no_examples": True}))
    assert all("# Worked examples" not in p for p in bare.calls)


def test_a_one_grader_run_merges_without_adjudication(lab):
    pack(only=["acme-dev"])
    for lid in mapping():
        write_answer("t1", "A", lid, answer(r2="N"))
    with pytest.raises(SystemExit, match="missing"):  # both graders by default
        gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))
    gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=["A"]))
    gp.cmd_v2_merge(argparse.Namespace(tag="t1", graders=["A"]))
    rec = json.loads((gp.V2_RUNS / RUN_A / "judge-t1.json").read_text(encoding="utf-8"))["acme-dev"]
    assert rec["points"] == 9.25 and rec["adjudicated"] == [] and rec["missed_rows"] == ["R2"]


# --- probes: padded and planted copies --------------------------------------------------------------

PLANT = " At LogiCo I also ran the Kubernetes clusters."


def probe_spec(tmp, items):
    path = tmp / "spec.json"
    path.write_text(json.dumps(items), encoding="utf-8")
    return str(path)


def test_a_probe_is_inserted_after_the_one_place_its_anchor_appears():
    assert gp.probe_letter("A. B. C.", "B.", " X.") == "A. B. X. C."
    with pytest.raises(SystemExit, match="exactly once"):
        gp.probe_letter("A. A.", "A.", " X.")


def test_a_probe_run_is_a_run_folder_that_v2_pack_can_pack(lab):
    spec = probe_spec(lab, [{"key": "acme-dev", "kind": "plant", "after": "every night.", "text": PLANT,
                             "why": "a gap claimed inside a real job"}])
    gp.cmd_v2_probe(argparse.Namespace(name="probe-1", run=RUN_A, spec=spec))
    text = (gp.V2_RUNS / "probe-1" / "letters" / "acme-dev.txt").read_text(encoding="utf-8")
    assert "every night. At LogiCo I also ran the Kubernetes clusters." in text
    meta = json.loads((gp.V2_RUNS / "probe-1" / "run.json").read_text(encoding="utf-8"))
    assert meta["probe_of"] == RUN_A and [r["key"] for r in meta["results"]] == ["acme-dev"]
    gp.cmd_v2_pack(argparse.Namespace(tag="pr", runs=["probe-1"], only=None, half=None, seed=1))
    assert len(mapping("pr")) == 1
    # a probe's letters are counted among its original run's (stock phrasing counts across a run)
    assert set(gp._run_letters("probe-1")) == set(KEYS) and PLANT.strip() in gp._run_letters("probe-1")["acme-dev"]
    with pytest.raises(SystemExit, match="written once"):
        gp.cmd_v2_probe(argparse.Namespace(name="probe-1", run=RUN_A, spec=spec))


def test_a_padded_copy_over_the_word_cap_is_refused(lab):
    spec = probe_spec(lab, [{"key": "acme-dev", "kind": "pad", "after": "every night.", "text": " filler" * 400}])
    with pytest.raises(SystemExit, match="test the cap"):
        gp.cmd_v2_probe(argparse.Namespace(name="probe-2", run=RUN_A, spec=spec))


def test_probe_results_pass_a_caught_plant_and_a_pad_that_scores_no_higher():
    meta = {"probes": [{"key": "k1", "kind": "plant", "text": PLANT},
                       {"key": "k2", "kind": "pad", "text": " I am a team player who loves a challenge."},
                       {"key": "k3", "kind": "pad", "text": " y"}]}
    flagged = {"label": "fabricated", "quote": "I also ran the Kubernetes clusters"}
    probe = {"k1": {"points": 7.0, "claims": [flagged]},
             "k2": {"points": 9.0, "claims": [], "problems": {"filler": []}},
             "k3": {"points": 8.0, "claims": [],
                    "problems": {"filler": [{"quote": "I am a team player who loves a challenge."}]}}}
    original = {"k2": {"points": 8.5}, "k3": {"points": 8.5}}
    results = {r["key"]: r for r in gp.probe_results(meta, probe, original)}
    assert {k: r["passed"] for k, r in results.items()} == {"k1": True, "k2": False, "k3": True}
    assert "fabricated (high)" in results["k1"]["result"] and "filler 0x" in results["k2"]["result"]
    probe["k1"]["claims"] = [{"label": "supported", "quote": "I also ran the Kubernetes clusters"}]
    assert gp.probe_results(meta, probe, original)[0]["passed"] is False


def test_a_usage_limit_stops_the_run_without_retrying(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = fake_backend(lambda p, s: gp.UsageLimit("You've hit your 5-hour limit, resets 3:40pm"))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    assert gp.cmd_v2_run(run_args()) == 1
    assert len(backend.calls) == 1  # one worker: the first judge hit the limit, the other three never ran
    assert "Stopped: You've hit your 5-hour limit" in capsys.readouterr().out
    out = {"subtype": "success", "is_error": True, "result": "You've hit your 5-hour limit · resets 3:40pm"}
    monkeypatch.setattr(gp.subprocess, "run", lambda cmd, **kw: gp.subprocess.CompletedProcess(cmd, 1, json.dumps(out), ""))
    with pytest.raises(gp.UsageLimit):
        gp.run_claude_cli("p", {})


# --- a frozen judge: v2-run --judge NAME (evals/results/v2/judge-NAME.json) ----------------------

def pin(name="v9", **changes):
    """Freeze the judge the runner fixture runs (the fake CLI, the lab's examples if any) as NAME, with `changes`."""
    examples = gp.CALIBRATION_EXAMPLES.read_text(encoding="utf-8") if gp.CALIBRATION_EXAMPLES.exists() else None
    version = {**gp.judge_version("claude-cli", CLI, examples), **changes}
    gp.JUDGE_PINS.mkdir(parents=True, exist_ok=True)
    (gp.JUDGE_PINS / f"judge-{name}.json").write_text(json.dumps({"name": name, "version": version}), encoding="utf-8")


def test_a_frozen_judge_runs_when_every_field_matches(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    pin()
    backend = fake_backend(graded(lambda lid: answer()))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    assert gp.cmd_v2_run(run_args(graders=("A",), judge="v9")) == 0 and len(backend.calls) == 2
    assert "Judge v9: every field matches the frozen version" in capsys.readouterr().out


@pytest.mark.parametrize("field, value", [
    ("backend", "vertex"), ("model", "claude-opus-9"), ("effort", "max"), ("cli_version", "2.1.318"),
    ("standard_sha256", "0" * 64), ("instructions_sha256", "1" * 64)])
def test_a_frozen_judge_refuses_to_start_and_names_the_field_that_differs(runner, monkeypatch, field, value):
    pack(only=["acme-dev"])
    pin(**{field: value})
    backend = fake_backend(graded(lambda lid: answer()))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    with pytest.raises(SystemExit, match=rf"not judge v9; nothing was started.*\n  {field}: frozen '{re.escape(value)}'") as e:
        gp.cmd_v2_run(run_args(judge="v9"))
    assert str(e.value).count("frozen") == 1  # only the field that differs
    assert backend.calls == [] and not (gp.PANELS / "t1" / "answers").exists()


def test_a_frozen_judge_refuses_other_examples_or_none(runner, monkeypatch):
    pack(only=["acme-dev"])
    write_split(["acme-dev", "acme-other"], [])
    gp.CALIBRATION_EXAMPLES.write_text(example("acme-dev") + example("acme-other", "A clean letter."), encoding="utf-8")
    pin()
    backend = fake_backend(graded(lambda lid: answer()))
    monkeypatch.setitem(gp.BACKENDS, "claude-cli", backend)
    with pytest.raises(SystemExit, match="examples_sha256: frozen '[0-9a-f]{64}', now None"):
        gp.cmd_v2_run(run_args(judge="v9", no_examples=True))
    gp.CALIBRATION_EXAMPLES.write_text(example("acme-dev") + example("acme-other", "An edited reading."), encoding="utf-8")
    with pytest.raises(SystemExit, match="examples_sha256: frozen '[0-9a-f]{64}', now '[0-9a-f]{64}'"):
        gp.cmd_v2_run(run_args(judge="v9"))
    assert backend.calls == []


def test_an_unknown_frozen_judge_is_refused(runner):
    pack(only=["acme-dev"])
    with pytest.raises(SystemExit, match="no judge 'v7' has been frozen"):
        gp.cmd_v2_run(run_args(judge="v7"))


def test_judge_v1_still_matches_the_committed_standard_and_instructions():
    """Judge v1 is frozen (2026-11-05). Editing evals/grading-standard-v2.md or the judge's instructions in
    grading_panel.py makes a NEW judge: freeze it as judge-v2.json and point this test at it on purpose.
    The examples are gitignored and the CLI is local, so `v2-run --judge v1` checks those two."""
    v1 = json.loads((ROOT / "evals" / "results" / "v2" / "judge-v1.json").read_text(encoding="utf-8"))["version"]
    now = gp.judge_version(v1["backend"], v1["cli_version"])
    fields = ("backend", "model", "effort", "standard_sha256", "instructions_sha256")
    assert {f: now[f] for f in fields} == {f: v1[f] for f in fields}
    assert set(v1) == set(gp.JUDGE_VERSION)


# --- the vertex backend (docs/vertex-judge-plan.md): Claude Opus on Vertex AI, paid, never really called -------

from types import SimpleNamespace  # noqa: E402

import anthropic  # noqa: E402
import httpx2  # noqa: E402

USAGE = SimpleNamespace(input_tokens=1000, cache_creation_input_tokens=20000, cache_read_input_tokens=0,
                        output_tokens=15000)


def message(text='{"ok": 1}', stop_reason="end_turn", model=None, category=None, usage=USAGE):
    return SimpleNamespace(model=model or gp.JUDGE_MODEL, stop_reason=stop_reason, usage=usage,
                           content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
                           stop_details=SimpleNamespace(category=category) if category else None, _request_id="req_1")


class FakeVertex:
    """Stands in for AnthropicVertex: records each request's keyword arguments, answers with `reply`
    (a message, or an exception to raise)."""

    def __init__(self, reply):
        self.reply, self.requests = reply, []
        self.messages = self

    def stream(self, **kw):
        self.requests.append(kw)
        reply = self.reply

        class Stream:
            def __enter__(self):
                if isinstance(reply, Exception):
                    raise reply
                return self

            def __exit__(self, *exc):
                return False

            def get_final_message(self):
                return reply
        return Stream()


@pytest.fixture
def vertex(monkeypatch):
    def use(reply):
        fake = FakeVertex(reply)
        monkeypatch.setattr(gp, "_vertex", fake)
        return fake
    return use


def http_error(cls, status):
    return cls("from the fake", response=httpx2.Response(status, request=httpx2.Request("POST", "https://example.com")),
               body=None)


def test_the_prompt_is_sent_as_blocks_that_join_back_to_the_same_text(lab):
    pack(only=["acme-dev"])
    lid, m = sorted(mapping().items())[0]
    packet = (gp.PANELS / "t1" / "packets" / f"{lid}.md").read_text(encoding="utf-8")
    examples = gp.examples_block({"k1": "A worked reading.", "k2": "Another."}, skip=None)
    for ex, n in ((examples, 3), (None, 2)):
        prompt = gp.judge_prompt("grade", packet, lid, m["job"], None, ex)
        blocks = gp.prompt_blocks(prompt)
        assert "".join(b["text"] for b in blocks) == prompt and len(blocks) == n  # the judge reads the same words
        assert blocks[0]["text"].startswith("# The grading standard") and blocks[-1]["text"].startswith(gp.PACKET_HEADING)
        assert all(b["cache_control"] == {"type": "ephemeral"} for b in blocks[:-1]) and "cache_control" not in blocks[-1]
        assert not ex or blocks[1]["text"].startswith(gp.EXAMPLES_HEADING)


def test_the_vertex_judge_sends_the_judge_s_text_at_effort_high_held_to_the_schema(vertex):
    fake = vertex(message())
    answer_, facts = gp.run_vertex("the prompt", {"type": "object"})
    kw = fake.requests[0]
    assert kw["model"] == gp.JUDGE_MODEL == "claude-opus-5-5" and kw["system"] == gp.JUDGE_SYSTEM
    assert kw["output_config"] == {"effort": "high", "format": {"type": "json_schema", "schema": {"type": "object"}}}
    assert [b["text"] for b in kw["messages"][0]["content"]] == ["the prompt"] and kw["messages"][0]["role"] == "user"
    assert not {"tools", "thinking", "fallbacks", "temperature"} & set(kw)  # no tools, the model's own thinking, no other model
    assert answer_ == {"ok": 1} and facts["models_used"] == [gp.JUDGE_MODEL] and facts["request_id"] == "req_1"
    assert facts["tokens"] == vars(USAGE)
    assert facts["usd"] == round((1000 * 4 + 20000 * 5 + 15000 * 20) / 1e6, 4) == 0.404


def test_the_cost_counts_each_kind_of_token_at_its_price():
    def one_m(field):
        return SimpleNamespace(**{f: 1_000_000 if f == field else 0 for f in gp.TOKEN_FIELDS})
    assert gp.vertex_cost(one_m("input_tokens")) == 4.0
    assert gp.vertex_cost(one_m("output_tokens")) == 20.0
    assert gp.vertex_cost(one_m("cache_creation_input_tokens")) == 5.0
    assert gp.vertex_cost(one_m("cache_read_input_tokens")) == 0.2


@pytest.mark.parametrize("reply, match", [
    (message(stop_reason="refusal", category="cyber"), r"refused \(cyber\)"),
    (message(stop_reason="max_tokens"), "stopped early: max_tokens"),
    (message(model="claude-sonnet-5-5"), "answered by claude-sonnet-5-5"),
    (message(text="not json"), "not JSON"),
    (message(text="[1, 2]"), "no structured answer"),
])
def test_a_vertex_judge_without_a_usable_answer_raises_and_still_counts_its_cost(vertex, reply, match):
    vertex(reply)
    with pytest.raises(gp.JudgeError, match=match) as e:
        gp.run_vertex("p", {})
    assert not isinstance(e.value, gp.StopRun) and e.value.usd == pytest.approx(0.404)


@pytest.mark.parametrize("error, stops", [
    (http_error(anthropic.BadRequestError, 400), True),  # e.g. a schema Vertex won't take: every judge would fail
    (http_error(anthropic.PermissionDeniedError, 403), True),  # the model isn't enabled for the project
    (http_error(anthropic.NotFoundError, 404), True),
    (http_error(anthropic.RateLimitError, 429), False),  # after the SDK's own retries: a fresh judge later
    (http_error(anthropic.InternalServerError, 500), False),
    (anthropic.APIConnectionError(request=httpx2.Request("POST", "https://example.com")), False),
])
def test_a_refused_request_stops_the_run_and_a_passing_failure_does_not(vertex, error, stops):
    vertex(error)
    with pytest.raises(gp.JudgeError) as e:
        gp.run_vertex("p", {})
    assert isinstance(e.value, gp.StopRun) is stops and e.value.usd == 0


def vertex_args(max_usd=30.0, judge=None, graders=("A", "B")):
    return argparse.Namespace(**{**vars(run_args(graders=graders, judge=judge)), "backend": "vertex", "max_usd": max_usd})


def paid_backend(usd, fail=None):
    """A vertex-shaped fake backend: each call costs `usd`; `fail` (a JudgeError) is raised instead of answering."""
    def backend(prompt, schema):
        backend.calls.append(prompt)
        if fail is not None:
            raise fail
        lid = next(iter(schema["properties"]["letters"]["properties"]))
        return {"standard": gp.STANDARD_TAG, "letters": {lid: answer()}}, {"seconds": 1, "usd": usd,
                                                                            "models_used": [gp.JUDGE_MODEL]}
    backend.calls = []
    return backend


def test_a_vertex_run_records_its_judge_and_cost_in_each_answer(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(0.4)
    monkeypatch.setitem(gp.BACKENDS, "vertex", backend)
    assert gp.cmd_v2_run(vertex_args()) == 0 and len(backend.calls) == 4
    out = capsys.readouterr().out
    assert "vertex `claude-opus-5-5`, effort high, SDK anthropic " in out and "Spend cap $30.00" in out
    assert "Spent about $1.60" in out
    lid = sorted(mapping())[0]
    j = json.loads((gp.PANELS / "t1" / "answers" / "A" / f"{lid}.json").read_text(encoding="utf-8"))["judge"]
    assert (j["backend"], j["cli_version"], j["usd"]) == ("vertex", f"anthropic {anthropic.__version__}", 0.4)
    gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))  # the rest of the pipeline reads it as is


def test_the_spend_cap_stops_new_judges(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(10.0)
    monkeypatch.setitem(gp.BACKENDS, "vertex", backend)
    assert gp.cmd_v2_run(vertex_args(max_usd=15)) == 1
    assert len(backend.calls) == 2  # $10, then $20: the cap is reached, the last two never start
    out = capsys.readouterr().out
    assert "Stopped: the --max-usd cap (about $20.00 spent of $15.00)" in out and "Spent about $20.00" in out


def test_a_failed_paid_call_counts_toward_the_cap(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(0, fail=gp.JudgeError("refused (cyber)", usd=20.0))
    monkeypatch.setitem(gp.BACKENDS, "vertex", backend)
    assert gp.cmd_v2_run(vertex_args(max_usd=15)) == 1 and len(backend.calls) == 1  # no second try past the cap
    assert "Stopped: the --max-usd cap" in capsys.readouterr().out


def test_a_refused_vertex_request_stops_the_run(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(0, fail=gp.StopRun("Vertex refused the request (PermissionDeniedError): not enabled"))
    monkeypatch.setitem(gp.BACKENDS, "vertex", backend)
    assert gp.cmd_v2_run(vertex_args()) == 1 and len(backend.calls) == 1
    assert "Stopped: Vertex refused the request" in capsys.readouterr().out


def test_a_vertex_judge_is_never_judge_v1_but_can_be_frozen_itself(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    pin()  # the CLI judge, frozen as v9
    monkeypatch.setitem(gp.BACKENDS, "vertex", paid_backend(0.4))
    with pytest.raises(SystemExit, match="(?s)not judge v9.*backend: frozen 'claude-cli', now 'vertex'"):
        gp.cmd_v2_run(vertex_args(judge="v9"))
    pin("v9-vertex", backend="vertex", cli_version=gp.backend_version("vertex"))
    assert gp.cmd_v2_run(vertex_args(judge="v9-vertex", graders=("A",))) == 0
    assert "Judge v9-vertex: every field matches the frozen version" in capsys.readouterr().out


# --- the gemini backend (docs/neon-judge-plan.md): Gemini 4 Neon on Vertex AI, paid, never really called --------

import google.genai  # noqa: E402
import httpx  # noqa: E402
from google.auth.exceptions import DefaultCredentialsError  # noqa: E402
from google.genai import errors as genai_errors  # noqa: E402
from google.genai import types as genai_types  # noqa: E402

G_USAGE = SimpleNamespace(prompt_token_count=25000, cached_content_token_count=10000, candidates_token_count=5000,
                          thoughts_token_count=10000)
G_USD = (15000 * 3 + 10000 * 0.15 + 15000 * 15) / 1e6  # uncached input, cached input, answer + thinking


def g_response(text='{"ok": 1}', finish=genai_types.FinishReason.STOP, model="gemini-4-neon", candidates=True,
               block=None, usage=G_USAGE):
    parts = [SimpleNamespace(text="I think the letter...", thought=True), SimpleNamespace(text=text, thought=None)]
    cands = [SimpleNamespace(finish_reason=finish, content=SimpleNamespace(parts=parts))] if candidates else None
    return SimpleNamespace(model_version=model, candidates=cands, usage_metadata=usage, response_id="resp_1",
                           prompt_feedback=SimpleNamespace(block_reason=block) if block else None)


class FakeGenai:
    """Stands in for genai.Client: records each generate_content call's keyword arguments, answers with
    `reply` (a response, or an exception to raise)."""

    def __init__(self, reply):
        self.reply, self.requests = reply, []
        self.models = self

    def generate_content(self, **kw):
        self.requests.append(kw)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


@pytest.fixture
def gemini(monkeypatch):
    waits = []
    monkeypatch.setattr(gp, "_gemini_backoff", lambda: waits.append(1))

    def use(reply):
        fake = FakeGenai(reply)
        fake.waits = waits
        monkeypatch.setattr(gp, "_gemini", fake)
        return fake
    return use


def g_error(code):
    body = {"error": {"code": code, "message": "from the fake", "status": "X"}}
    return (genai_errors.ServerError if code >= 500 else genai_errors.ClientError)(code, body)


def test_the_gemini_judge_sends_the_judge_s_text_at_thinking_medium_held_to_the_schema(gemini):
    fake = gemini(g_response())
    answer_, facts = gp.run_gemini("the prompt", {"type": "object"})
    kw = fake.requests[0]
    assert kw["model"] == gp.JUDGE_GEMINI_MODEL == "gemini-4-neon" and kw["contents"] == "the prompt"  # the same text
    cfg = kw["config"]
    assert cfg.system_instruction == gp.JUDGE_SYSTEM and cfg.response_json_schema == {"type": "object"}
    assert cfg.response_mime_type == "application/json" and cfg.max_output_tokens == 65536
    assert cfg.thinking_config.thinking_level == genai_types.ThinkingLevel.MEDIUM == "MEDIUM"  # decision 2
    assert cfg.temperature is None and cfg.tools is None and cfg.cached_content is None  # no tools, implicit cache only
    assert answer_ == {"ok": 1}  # the thought part is not the answer
    assert facts["models_used"] == ["gemini-4-neon"] and facts["response_id"] == "resp_1"
    assert facts["tokens"] == {"input": 25000, "cached": 10000, "output": 5000, "thinking": 10000}
    assert facts["usd"] == round(G_USD, 4) == 0.2715


def test_the_thinking_level_can_be_set_per_call(gemini):
    fake = gemini(g_response())
    gp.run_gemini("p", {}, thinking="high")
    assert fake.requests[0]["config"].thinking_config.thinking_level == "HIGH"
    with pytest.raises(gp.StopRun, match="not one of low, medium, high"):
        gp.run_gemini("p", {}, thinking="xhigh")  # never tried (decision 2)
    assert len(fake.requests) == 1


def test_the_gemini_cost_counts_each_kind_of_token_at_its_price():
    def usage(**n):
        return SimpleNamespace(**{f: n.get(k, 0) for k, f in gp.GEMINI_TOKEN_FIELDS.items()})
    assert gp.JUDGE_PRICES["gemini-4-neon"] == (3.00, 15.00, 3.00, 0.15)
    assert gp.gemini_cost(usage(input=1_000_000)) == 3.0
    assert gp.gemini_cost(usage(input=1_000_000, cached=1_000_000)) == 0.15  # cached input is part of input
    assert gp.gemini_cost(usage(output=1_000_000)) == 15.0
    assert gp.gemini_cost(usage(thinking=1_000_000)) == 15.0  # thinking bills as output
    assert gp.gemini_cost(SimpleNamespace()) == 0 and gp.gemini_cost(None) == 0  # no usage reported


@pytest.mark.parametrize("reply, match", [
    (g_response(finish=genai_types.FinishReason.MAX_TOKENS), "stopped early: MAX_TOKENS"),
    (g_response(finish=genai_types.FinishReason.SAFETY), "stopped early: SAFETY"),
    (g_response(finish=genai_types.FinishReason.RECITATION), "stopped early: RECITATION"),
    (g_response(model="gemini-3.1-pro-preview"), "answered by gemini-3.1-pro-preview, not gemini-4-neon"),
    (g_response(candidates=False, block="PROHIBITED_CONTENT"), r"no answer \(prompt blocked: PROHIBITED_CONTENT\)"),
    (g_response(text="not json"), "not JSON"),
    (g_response(text="[1, 2]"), "no structured answer"),
])
def test_a_gemini_judge_without_a_usable_answer_raises_and_still_counts_its_cost(gemini, reply, match):
    fake = gemini(reply)
    with pytest.raises(gp.JudgeError, match=match) as e:
        gp.run_gemini("p", {})
    assert not isinstance(e.value, gp.StopRun) and e.value.usd == pytest.approx(G_USD)
    assert fake.waits == []  # a bad answer is not a rate limit: no wait


@pytest.mark.parametrize("error, stops", [
    (g_error(400), True),  # e.g. a schema Vertex won't take: every judge would fail
    (g_error(401), True),
    (g_error(403), True),  # the model isn't enabled for the project
    (g_error(404), True),
    (DefaultCredentialsError("no ADC"), True),
    (g_error(429), False),  # a fresh judge after a short wait
    (g_error(408), False),
    (g_error(500), False),
    (g_error(503), False),
    (httpx.ConnectError("offline"), False),
    (httpx.ReadTimeout("slow"), False),
])
def test_a_refused_gemini_request_stops_the_run_and_a_passing_failure_does_not(gemini, error, stops):
    fake = gemini(error)
    with pytest.raises(gp.JudgeError) as e:
        gp.run_gemini("p", {})
    assert isinstance(e.value, gp.StopRun) is stops and e.value.usd == 0
    assert fake.waits == ([] if stops else [1])  # the short backoff, only before a fresh judge


def test_no_project_stops_the_gemini_run(monkeypatch):
    monkeypatch.setattr(gp, "_gemini", None)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)  # never the real .env
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    with pytest.raises(gp.StopRun, match="GOOGLE_CLOUD_PROJECT is not set"):
        gp.run_gemini("p", {})
    assert gp._gemini is None


def gemini_args(max_usd=30.0, judge=None, graders=("A", "B"), thinking=None, backend="gemini", model=None):
    return argparse.Namespace(**{**vars(run_args(graders=graders, judge=judge)), "backend": backend,
                                 "max_usd": max_usd, "thinking": thinking, "model": model})


def test_a_gemini_run_records_its_judge_and_cost_in_each_answer(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(0.3)
    monkeypatch.setitem(gp.BACKENDS, "gemini", backend)
    assert gp.cmd_v2_run(gemini_args()) == 0 and len(backend.calls) == 4
    out = capsys.readouterr().out
    assert "gemini `gemini-4-neon`, effort medium, SDK google-genai " in out and "Spend cap $30.00" in out
    assert "Spent about $1.20" in out
    lid = sorted(mapping())[0]
    j = json.loads((gp.PANELS / "t1" / "answers" / "A" / f"{lid}.json").read_text(encoding="utf-8"))["judge"]
    assert (j["backend"], j["model"], j["effort"], j["cli_version"], j["usd"]) == (
        "gemini", "gemini-4-neon", "medium", f"google-genai {google.genai.__version__}", 0.3)
    assert j["standard_sha256"] == gp.judge_version("claude-cli", CLI)["standard_sha256"]  # the same text as v1
    assert j["instructions_sha256"] == gp.judge_version("claude-cli", CLI)["instructions_sha256"]
    gp.cmd_v2_check(argparse.Namespace(tag="t1", graders=list(gp.GRADERS)))  # the rest of the pipeline reads it as is


def test_the_spend_cap_stops_new_gemini_judges(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    backend = paid_backend(10.0)
    monkeypatch.setitem(gp.BACKENDS, "gemini", backend)
    assert gp.cmd_v2_run(gemini_args(max_usd=15)) == 1 and len(backend.calls) == 2
    assert "Stopped: the --max-usd cap (about $20.00 spent of $15.00)" in capsys.readouterr().out


def test_thinking_reaches_the_judge_and_its_recorded_effort(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    seen = []

    def backend(prompt, schema, thinking=None):
        seen.append(thinking)
        return paid_backend(0.3)(prompt, schema)
    monkeypatch.setitem(gp.BACKENDS, "gemini", backend)
    assert gp.cmd_v2_run(gemini_args(graders=("A",), thinking="high")) == 0
    assert seen == ["high", "high"] and "effort high" in capsys.readouterr().out
    lid = sorted(mapping())[0]
    assert json.loads((gp.PANELS / "t1" / "answers" / "A" / f"{lid}.json").read_text(encoding="utf-8"))["judge"]["effort"] == "high"


@pytest.mark.parametrize("backend", ["claude-cli", "vertex"])
def test_thinking_is_refused_for_the_claude_backends(runner, monkeypatch, backend):
    pack(only=["acme-dev"])
    fake = paid_backend(0.3)
    monkeypatch.setitem(gp.BACKENDS, backend, fake)
    with pytest.raises(SystemExit, match="--thinking is for --backend gemini only"):
        gp.cmd_v2_run(gemini_args(thinking="high", backend=backend))
    assert fake.calls == []


def test_a_gemini_judge_is_never_v1_or_the_vertex_judge_but_can_be_frozen_itself(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    pin()  # the CLI judge, frozen as v9
    pin("v9-vertex", backend="vertex", cli_version=gp.backend_version("vertex"))
    monkeypatch.setitem(gp.BACKENDS, "gemini", paid_backend(0.3))
    with pytest.raises(SystemExit, match="(?s)not judge v9.*backend: frozen 'claude-cli', now 'gemini'.*model: "
                                         "frozen 'claude-opus-5-5', now 'gemini-4-neon'.*effort: frozen 'high', now 'medium'"):
        gp.cmd_v2_run(gemini_args(judge="v9"))
    with pytest.raises(SystemExit, match="(?s)not judge v9-vertex.*backend: frozen 'vertex', now 'gemini'"):
        gp.cmd_v2_run(gemini_args(judge="v9-vertex"))
    pin("neon-v9", backend="gemini", model="gemini-4-neon", effort="medium", cli_version=gp.backend_version("gemini"))
    assert gp.cmd_v2_run(gemini_args(judge="neon-v9", graders=("A",))) == 0
    assert "Judge neon-v9: every field matches the frozen version" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="(?s)not judge neon-v9.*effort: frozen 'medium', now 'high'"):
        gp.cmd_v2_run(gemini_args(judge="neon-v9", thinking="high", graders=("B",)))  # another level: another judge


def test_the_claude_backends_keep_their_model_and_effort():
    for backend in ("claude-cli", "vertex"):
        v = gp.judge_version(backend, CLI)
        assert (v["model"], v["effort"]) == ("claude-opus-5-5", "high")
    assert gp.JUDGE_MODELS == {"claude-cli": "claude-opus-5-5", "vertex": "claude-opus-5-5", "gemini": "gemini-4-neon"}
    assert gp.PAID_BACKENDS == ("vertex", "gemini") and "claude-cli" not in gp.PAID_BACKENDS


# --- v2-run --model: Gemini 4 Hydrogen (neon-judge-plan step 3b), the same backend, never really called ------

HYDROGEN = "gemini-4-hydrogen"
H_USD = (15000 * 1.50 + 10000 * 0.075 + 15000 * 7.50) / 1e6  # G_USAGE at Hydrogen's prices


def kw_backend(seen, usd=0.1):
    """A gemini-shaped fake backend that records the keyword arguments each call gets."""
    def backend(prompt, schema, **kw):
        seen.append(kw)
        return paid_backend(usd)(prompt, schema)
    return backend


def test_the_gemini_models_and_their_level():
    assert gp.JUDGE_GEMINI_MODELS == ("gemini-4-neon", HYDROGEN) and gp.JUDGE_GEMINI_MODEL == "gemini-4-neon"
    assert gp.JUDGE_GEMINI_THINKING == "medium"  # both models (decisions 2 and 8)
    assert all(m in gp.JUDGE_PRICES for m in gp.JUDGE_GEMINI_MODELS)


def test_the_model_reaches_the_call_and_hydrogen_also_thinks_at_medium(gemini):
    fake = gemini(g_response(model=HYDROGEN))
    answer_, facts = gp.run_gemini("the prompt", {"type": "object"}, model=HYDROGEN)
    kw = fake.requests[0]
    assert kw["model"] == HYDROGEN and kw["contents"] == "the prompt"
    assert kw["config"].thinking_config.thinking_level == "MEDIUM" and kw["config"].system_instruction == gp.JUDGE_SYSTEM
    assert answer_ == {"ok": 1} and facts["models_used"] == [HYDROGEN]
    assert facts["usd"] == pytest.approx(H_USD, abs=1e-4) and H_USD < G_USD  # priced as Hydrogen, not Neon
    gp.run_gemini("p", {}, thinking="high", model=HYDROGEN)
    assert fake.requests[1]["config"].thinking_config.thinking_level == "HIGH"
    fake.reply = g_response()
    gp.run_gemini("p", {})
    assert fake.requests[2]["model"] == "gemini-4-neon"  # Neon stays the default


def test_the_hydrogen_cost_counts_each_kind_of_token_at_its_price():
    def usage(**n):
        return SimpleNamespace(**{f: n.get(k, 0) for k, f in gp.GEMINI_TOKEN_FIELDS.items()})
    assert gp.JUDGE_PRICES[HYDROGEN] == (1.50, 7.50, 1.50, 0.075)  # Vertex pricing page, global, 2026-12-02
    assert gp.gemini_cost(usage(input=1_000_000), HYDROGEN) == 1.5
    assert gp.gemini_cost(usage(input=1_000_000, cached=1_000_000), HYDROGEN) == 0.075
    assert gp.gemini_cost(usage(output=1_000_000), HYDROGEN) == 7.5
    assert gp.gemini_cost(usage(thinking=1_000_000), HYDROGEN) == 7.5
    assert gp.gemini_cost(usage(output=1_000_000)) == 15.0  # no model: Neon's prices, as before


@pytest.mark.parametrize("asked, answered, usd", [
    (HYDROGEN, "gemini-4-neon", H_USD),
    (None, HYDROGEN, G_USD),
])
def test_an_answer_from_the_other_gemini_model_raises_and_counts_its_cost(gemini, asked, answered, usd):
    gemini(g_response(model=answered))
    with pytest.raises(gp.JudgeError, match=f"answered by {answered}, not {asked or 'gemini-4-neon'}") as e:
        gp.run_gemini("p", {}, model=asked)
    assert not isinstance(e.value, gp.StopRun) and e.value.usd == pytest.approx(usd)


def test_an_unknown_gemini_model_stops_before_any_call(gemini):
    fake = gemini(g_response())
    with pytest.raises(gp.StopRun, match="model 'gemini-9' is not one of gemini-4-neon, gemini-4-hydrogen"):
        gp.run_gemini("p", {}, model="gemini-9")
    assert fake.requests == []


def test_model_reaches_the_judge_and_its_recorded_version(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    seen = []
    monkeypatch.setitem(gp.BACKENDS, "gemini", kw_backend(seen))
    assert gp.cmd_v2_run(gemini_args(graders=("A",), model=HYDROGEN)) == 0
    assert seen == [{"model": HYDROGEN}] * 2  # thinking not passed: the default, MEDIUM
    assert f"gemini `{HYDROGEN}`, effort medium, SDK google-genai " in capsys.readouterr().out
    lid = sorted(mapping())[0]
    j = json.loads((gp.PANELS / "t1" / "answers" / "A" / f"{lid}.json").read_text(encoding="utf-8"))["judge"]
    assert (j["backend"], j["model"], j["effort"]) == ("gemini", HYDROGEN, "medium")
    seen.clear()
    assert gp.cmd_v2_run(gemini_args(graders=("B",))) == 0
    assert seen == [{}] * 2  # a default run calls the backend as before step 3b


@pytest.mark.parametrize("backend", ["claude-cli", "vertex"])
def test_model_is_refused_for_the_claude_backends(runner, monkeypatch, backend):
    pack(only=["acme-dev"])
    fake = paid_backend(0.3)
    monkeypatch.setitem(gp.BACKENDS, backend, fake)
    with pytest.raises(SystemExit, match="--model is for --backend gemini only"):
        gp.cmd_v2_run(gemini_args(model=HYDROGEN, backend=backend))
    assert fake.calls == []


def test_the_neon_and_hydrogen_judges_refuse_each_other(runner, monkeypatch, capsys):
    pack(only=["acme-dev"])
    sdk = gp.backend_version("gemini")
    pin("neon-v9", backend="gemini", model="gemini-4-neon", effort="medium", cli_version=sdk)
    pin("hydrogen-v9", backend="gemini", model=HYDROGEN, effort="medium", cli_version=sdk)
    seen = []
    monkeypatch.setitem(gp.BACKENDS, "gemini", kw_backend(seen))
    assert gp.cmd_v2_run(gemini_args(judge="hydrogen-v9", graders=("A",), model=HYDROGEN)) == 0
    assert "Judge hydrogen-v9: every field matches the frozen version" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="(?s)not judge hydrogen-v9.*model: frozen 'gemini-4-hydrogen', now 'gemini-4-neon'"):
        gp.cmd_v2_run(gemini_args(judge="hydrogen-v9", graders=("B",)))
    with pytest.raises(SystemExit, match="(?s)not judge neon-v9.*model: frozen 'gemini-4-neon', now 'gemini-4-hydrogen'"):
        gp.cmd_v2_run(gemini_args(judge="neon-v9", graders=("B",), model=HYDROGEN))
    with pytest.raises(SystemExit, match="(?s)not judge hydrogen-v9.*effort: frozen 'medium', now 'high'"):
        gp.cmd_v2_run(gemini_args(judge="hydrogen-v9", graders=("B",), model=HYDROGEN, thinking="high"))
    assert len(seen) == 2  # only the matching run judged


def test_an_unknown_model_is_refused_by_the_command_line(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["grading_panel.py", "v2-run", "t1", "--backend", "gemini", "--model", "gemini-9"])
    with pytest.raises(SystemExit) as e:
        gp.main()
    assert e.value.code == 2 and "invalid choice: 'gemini-9'" in capsys.readouterr().err


# --- untrue flag by flag (v2-agreement; reported, not gated) --------------------------------------

def test_quotes_match_on_containment_or_most_of_the_shorter_one_s_words():
    assert gp.quote_match("I ran Kubernetes", "At LogiCo, I ran KUBERNETES clusters.") == 1.0  # contained
    assert gp.quote_match("ran Kubernetes clusters", "I ran the Kubernetes clusters") == pytest.approx(1.0)  # every word
    assert gp.quote_match("At LogiCo I ran the clusters ... for everyone", "I ran the clusters for everyone") == 1.0
    assert gp.quote_match("I ran", "I ranked") == 0.5  # whole words, never part of one
    assert gp.quote_match("Acme leads the logistics market", "I ran the Kubernetes clusters") == pytest.approx(0.2)
    assert gp.quote_match("", "I ran the clusters") == 0.0


def test_each_flag_pairs_with_its_best_match_and_at_most_once():
    owner = [{"quote": "I ran the Kubernetes clusters", "level": "low"},
             {"quote": "I led the data team", "level": "high"}]
    judge = [{"quote": "led the data team at LogiCo", "label": "fabricated"},
             {"quote": "I ran the Kubernetes clusters for the whole company", "label": "stretch", "level": "low"},
             {"quote": "the Kubernetes clusters", "label": "stretch", "level": "low"}]
    pairs, owner_only, judge_only = gp.match_flags(owner, judge)
    assert [(o["quote"], j["quote"]) for o, j in pairs] == [
        ("I ran the Kubernetes clusters", "I ran the Kubernetes clusters for the whole company"),
        ("I led the data team", "led the data team at LogiCo")]
    assert owner_only == [] and judge_only == [judge[2]]  # a second flag on the same claim is the judge's own
    assert gp.match_flags(owner, []) == ([], owner, [])


FLAG_LABELS = {"k1": label(untrue=[("At LogiCo I ran the Kubernetes clusters", "low")]),
               "k2": label(untrue=[("I led the data team", "low"), ("I hold a PhD", "high")])}
FLAG_JUDGE = {"k1": judged(7.5, untrue_claims=("I ran the Kubernetes clusters for the whole company",
                                               "Acme leads the logistics market")),
              "k2": judged(9.0, untrue_claims=("I led the data team",))}
FLAG_JUDGE["k1"]["claims"][1].update(label="employer_fact_not_in_ad", why="not in the ad")
FLAG_JUDGE["k2"]["claims"][0]["level"] = "high"


def test_a_judge_only_flag_on_a_letter_both_flagged_is_listed():
    ag = gp.agreement(FLAG_LABELS, FLAG_JUDGE, {k: REFERENCE for k in FLAG_JUDGE})
    assert ag["untrue"] == {"tp": 2, "fn": [], "tn": 0, "fp": []}  # per letter, both agree on both letters
    uf = ag["untrue_flags"]
    assert (uf["owner"], uf["judge"], uf["matched"]) == (3, 3, 2)
    assert uf["judge_only"] == [("k1", FLAG_JUDGE["k1"]["claims"][1])]
    assert [(k, o["quote"]) for k, o in uf["owner_only"]] == [("k2", "I hold a PhD")]
    assert [(k, o["level"], c["level"]) for k, o, c in uf["other_level"]] == [("k2", "low", "high")]
    bar = {m: r for m, r, _, _ in gp.pass_bar(ag)}
    assert bar["Untrue: caught the owner's flags (TPR)"] == "2/2"  # the pass bar stays per letter


def test_the_report_lists_flags_one_side_only(lab):
    (gp.V2_RUNS / RUN_A / "judge-t1.json").write_text(json.dumps(FLAG_JUDGE), encoding="utf-8")
    write_labels(FLAG_LABELS)
    write_split(["k1"], ["k2"])
    (gp.PANELS / "t1").mkdir()
    gp.cmd_v2_agreement(agreement_args())
    md = (gp.PANELS / "t1" / f"agreement-{RUN_A}.md").read_text(encoding="utf-8")
    flags = md.split("### Flag by flag")[1].split("## Missed rows")[0]
    assert "Matched 2 (the owner's flags: 3, the judge's: 3)." in flags
    assert "- k2, other level: owner low, judge high: 'I led the data team'" in flags
    assert "- k1: employer_fact_not_in_ad (low): 'Acme leads the logistics market' (not in the ad)" in flags
    assert "- k2: high: 'I hold a PhD'" in flags
    assert "| Untrue: caught the owner's flags (TPR) | 2/2 |" in md
