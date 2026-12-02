"""scripts/eval_noise.py: the judge noise report (docs/judge-noise-plan.md step 1). Fixtures only: a fake
candidate (Liam Chen), fake ads (Acme), hand-built records and a fake panel in a temp folder. No real
run, no DB, no LLM and no judge."""
import argparse
import importlib.util
import json
import math
import os
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_noise as en  # noqa: E402
import letter_points as lp  # noqa: E402

# Planted in every text field of the fake panel; it must never reach a record or the report.
MARKER = "ZZSECRETZZ"
SHA_X, SHA_Y = "a" * 64, "b" * 64


# --- hand-built records ----------------------------------------------------------------------

def _ans(points, cells=None, issues=None):
    return {"points": float(points), "cells": cells or {}, "issues": issues or [], "cost": {}}


def rec(judging, key, a, b=None, panel=None, *, packet=SHA_X, relevant=True, split=(), cells=None,
        row_cost=None, doubts=(), issues=None):
    """One record. a / b / panel: points (b None = an A-only judging). cells: {who: {cell: code}}.
    issues: {who: [issue]}; a missed-row issue sets that answer's req cell to N."""
    cells, issues = cells or {}, issues or {}
    answers = {"A": _ans(a, cells.get("A"), issues.get("A"))}
    if b is not None:
        answers["B"] = _ans(b, cells.get("B"), issues.get("B"))
    answers["panel"] = _ans(a if panel is None else panel, cells.get("panel"), issues.get("panel"))
    pcells = ["claims", "generic"] + [f"req:{r}" for r in (row_cost or {})]
    for who, x in answers.items():
        x["cost"] = en.cell_costs(x["issues"], pcells)
    r = {"judging": judging, "tag": f"t-{judging}", "key": key, "relevant": relevant,
         "shape": "AB" if b is not None else "A", "packet": packet, "stored": answers["panel"]["points"],
         "points_cells": pcells, "row_cost": dict(row_cost or {}), "split": sorted(split), "answers": answers,
         "doubts": list(doubts)}
    en.check_record(r)
    return r


def test_same_input_groups_never_pool_an_a_only_judging_or_a_changed_packet():
    recs = [rec("j1", "acme", 7, 7), rec("j2", "acme", 8), rec("j3", "acme", 9, 9),
            rec("j4", "acme", 6, 6, packet=SHA_Y), rec("j5", "acme", 6, 6, packet=SHA_Y), rec("j6", "logico", 5, 5)]
    assert en.groups(recs) == {"acme": [["j1", "j3"], ["j4", "j5"]], "logico": []}
    assert en.current_group(recs, "acme") == ["j4", "j5"]


def test_pooled_sd_on_hand_worked_numbers():
    # acme: 7, 8 -> ss 0.5, df 1; logico: 9, 9, 6 -> mean 8, ss 1 + 1 + 4 = 6, df 2. sqrt(6.5 / 3)
    recs = [rec("j1", "acme", 7, 7), rec("j2", "acme", 8, 8),
            rec("j1", "logico", 9, 9), rec("j2", "logico", 9, 9), rec("j3", "logico", 6, 6)]
    sd, df = en.pooled(en.index(recs), en.groups(recs), lambda r: en.value(r, "panel"), ["acme", "logico"])
    assert df == 3 and sd == pytest.approx(math.sqrt(6.5 / 3))


def test_the_ci_matches_the_chi_square_quantiles():
    # df 54: chi2 0.95 = 72.153, 0.05 = 38.116 -> sqrt(54 / q)
    lo, hi = en.chi_ci(1.0, 54)
    assert lo == pytest.approx(math.sqrt(54 / 72.153), abs=1e-3)
    assert hi == pytest.approx(math.sqrt(54 / 38.116), abs=1e-3)
    assert en.chi_ci(None, 0) == (None, None)


def test_estimators_and_the_a_b_mean_needs_both_graders():
    full, single = rec("j1", "acme", 8, 6, panel=6.5), rec("j2", "acme", 9)
    assert [en.value(full, e) for e in en.ESTIMATORS] == [6.5, 8, 6, 7]
    assert en.value(single, "ab") is None and en.value(single, "B") is None and en.value(single, "panel") == 9


def test_the_self_estimate_comes_from_one_judging_s_a_b_gaps():
    recs = [rec("j1", "acme", 8, 7), rec("j1", "logico", 6, 6), rec("j2", "acme", 9)]
    est = en.self_estimates(recs)
    assert est["j1"] == (pytest.approx(math.sqrt((0.25 + 0) / 2)), 2)
    assert "j2" not in est  # an A-only judging has no A - B gap


def test_one_grader_draws_pool_every_answer_to_the_same_packet():
    recs = [rec("j1", "acme", 8, 6), rec("j2", "acme", 7)]  # 8, 6, 7 -> SD 1, df 2
    assert en.grader_draws_sd(recs) == (pytest.approx(1.0), 2)


def test_resampling_is_seeded_and_zero_with_no_noise():
    recs = [rec(j, k, 7, 7) for j in ("j1", "j2", "j3") for k in ("acme", "logico")]
    I, G = en.index(recs), en.groups(recs)
    assert en.resample_null(I, G, ["acme", "logico"], "panel", 1, 1, random.Random(1), reps=200) == (0.0, 0.0)
    noisy = [rec(j, k, v, v) for k, vals in (("acme", (6, 7, 9)), ("logico", (8, 8, 5)))
             for j, v in zip(("j1", "j2", "j3"), vals)]
    I, G = en.index(noisy), en.groups(noisy)
    one = en.resample_null(I, G, ["acme", "logico"], "panel", 1, 1, random.Random(5), reps=500)
    assert one == en.resample_null(I, G, ["acme", "logico"], "panel", 1, 1, random.Random(5), reps=500)
    assert one[0] > 0
    assert en.resample_null(I, G, ["acme", "logico"], "panel", 2, 2, random.Random(5), reps=10) is None


def test_a_flip_names_its_source_and_its_share():
    rows = {"R5": 1.5}
    missed = [{"metric": "missed_row", "level": "high", "row": "R5"}]
    yes, no = {"req:R5": "Y"}, {"req:R5": "N"}
    recs = [
        # split, adjudicator says Y
        rec("j1", "acme", 10, 8.5, 10, row_cost=rows, split=["req:R5"],
            cells={"A": yes, "B": no, "panel": yes}, issues={"B": missed}),
        # split, adjudicator says N
        rec("j2", "acme", 10, 8.5, 8.5, row_cost=rows, split=["req:R5"],
            cells={"A": yes, "B": no, "panel": no}, issues={"B": missed, "panel": missed}),
    ]
    (f,) = en.flips(en.index(recs), en.groups(recs))
    assert f["cell"] == "req:R5" and f["lost"] == [0.0, 1.5] and f["share"] == 1.0
    assert f["codes"] == ["Y|N→Y*", "Y|N→N*"] and f["source"].startswith("split in every judging")
    agreed = [rec("j1", "acme", 10, 10, row_cost=rows, cells={"A": yes, "B": yes, "panel": yes}),
              rec("j2", "acme", 8.5, 8.5, row_cost=rows, cells={"A": no, "B": no, "panel": no},
                  issues={"A": missed, "B": missed, "panel": missed})]
    (f,) = en.flips(en.index(agreed), en.groups(agreed))
    assert f["source"].startswith("graders agree")


def test_predictability_counts_split_and_agreed_cells_in_both_orders():
    rows = {"R5": 1.5}
    recs = [rec("j1", "acme", 10, 8.5, row_cost=rows, split=["req:R5"],
                cells={"A": {"req:R5": "Y"}, "B": {"req:R5": "N"}, "panel": {"req:R5": "Y", "claims": "none"}}),
            rec("j2", "acme", 10, 10, row_cost=rows,
                cells={"A": {"req:R5": "Y"}, "B": {"req:R5": "Y"}, "panel": {"req:R5": "N", "claims": "none"}})]
    p = en.predictability(en.index(recs), en.groups(recs))
    # 3 points cells (claims, generic, req:R5) x 2 orders; req:R5 differs, split in j1 only
    assert p[True] == {"differs": 1, "n": 1}
    assert p[False] == {"differs": 1, "n": 5}


def test_rows_the_graders_split_on_and_ruling_on_a_coin_flip():
    rows = {"R5": 1.5, "R6": 0.75}
    missed = [{"metric": "missed_row", "level": "high", "row": "R5"}]
    yes = {"req:R5": "Y", "req:R6": "Y"}
    no = {"req:R5": "N", "req:R6": "Y"}
    recs = [rec("j1", "acme", 10, 8.5, row_cost=rows, cells={"A": yes, "B": no}, issues={"B": missed}),
            rec("j2", "acme", 8.5, 10, row_cost=rows, cells={"A": no, "B": yes}, issues={"A": missed})]
    ra = en.row_agreement(recs)
    assert ra["rows"] == 2 and ra["unanimous"] == 1
    assert ra["mixed"] == [{"key": "acme", "row": "R5", "yes": 2, "n": 4, "cost": 1.5, "coin_flip": True}]
    assert en.held(recs[0], "B", {("acme", "R5")}) == 10.0
    I, G = en.index(recs), en.groups(recs)
    assert en.held_sd(I, G, ["acme"], ["acme"], {("acme", "R5")})["all"] == 0.0


def test_per_metric_noise_and_totals():
    one = [{"metric": "untrue", "level": "low"}]
    recs = [rec("j1", "acme", 9, 10, issues={"A": one}), rec("j2", "acme", 10, 10)]
    m = en.per_metric(recs, en.index(recs), en.groups(recs), ["acme"], ["acme"])["untrue"]
    # A/B mean lost: 0.5 and 0 -> SD sqrt(0.125)
    assert m["sd"] == pytest.approx(math.sqrt(0.125)) and m["totals"] == {"j1": 0.5, "j2": 0.0}
    assert m["t_all"] == pytest.approx(2 * math.sqrt(0.125) * math.sqrt(2))


def test_the_doubt_tally_uses_the_current_answer_key():
    rows = {"R4": 1.5}
    missed = [{"metric": "missed_row", "level": "high", "row": "R4"}]
    recs = [rec("j1", "acme", 8.5, 8.5, row_cost=rows, doubts=["R4", "R4", "R9"], issues={"panel": missed}),
            rec("j2", "acme", 8.5, 8.5, packet=SHA_Y, row_cost=rows, doubts=["R4", "other"],
                issues={"A": missed, "B": missed, "panel": missed})]
    d = en.doubt_tally(recs)  # only j2: its packet is the last one
    assert d == [{"key": "acme", "row": "R4", "doubts": 1, "answers": 2, "missable": True, "grader_missed": 2,
                  "panel_missed": 1, "judgings": 1}]


def test_the_threshold_formula_and_the_design_table():
    # D1 judge only: Var = 2 sj^2; T = 2 sqrt(Var / n)
    t, eff = en.threshold(17, 0.0, 0.305, [1], [1])
    assert t == pytest.approx(2 * math.sqrt(2 * 0.305 ** 2 / 17)) and eff == pytest.approx(t * en.EFFECT_80 / 2)
    # D2's control: b (k = 3) and arm A (k = 1) averaged
    assert en.side_var([3, 1], 0.5, 0.3) == pytest.approx((0.25 + 0.09 / 3 + 0.25 + 0.09) / 4)
    table = en.design_table(0.305, 17, 10)
    assert [r["sigma_w"] for r in table] == list(en.SIGMA_W)
    assert table[0]["D1"]["all"][0] == pytest.approx(t)
    assert table[0]["D3"]["all"][0] == pytest.approx(2 * math.sqrt(0.305 ** 2 / 17))


def test_sign_flip_p_is_small_for_a_clear_effect_and_large_for_none():
    assert en.sign_flip_p([1.0] * 12, random.Random(2), reps=2000) < 0.01
    assert en.sign_flip_p([1.0, -1.0] * 6, random.Random(2), reps=2000) > 0.4


def test_a_record_with_text_in_it_is_refused():
    good = rec("j1", "acme", 8, 8)
    for path, bad in ((("answers", "A", "cells"), {"generic": f"low {MARKER} quote"}),
                      (("doubts",), [f"{MARKER} the row is wrong"]),
                      (("key",), f"Acme Pty Ltd {MARKER}")):
        r = json.loads(json.dumps(good))
        target = r
        for p in path[:-1]:
            target = target[p]
        target[path[-1]] = bad
        with pytest.raises(en.NoiseError):
            en.check_record(r)
    r = json.loads(json.dumps(good))
    r["note"] = MARKER
    with pytest.raises(en.NoiseError, match="allowlist"):
        en.check_record(r)
    r = json.loads(json.dumps(good))
    r["answers"]["A"]["issues"] = [{"metric": "untrue", "level": "low", "quote": MARKER}]
    with pytest.raises(en.NoiseError):
        en.check_record(r)


def test_row_ids_sort_by_number_then_suffix():
    assert sorted(["R10", "R2", "R1b", "R1"], key=en.row_order) == ["R1", "R1b", "R2", "R10"]


def _cp(cid, run, tags):
    return {"id": cid, "kind": "letters", "settings": {"run": run, "judge_tags": tags}}


def test_judgings_come_from_the_run_s_single_judging_checkpoints():
    cps = [_cp("c0", "r1", [["t0"]]), _cp("c1", "r1", [["ta", "tb"]]), _cp("c2", "r2", [["t9"]]),
           _cp("c3", "r1", [["t0"], ["ta", "tb"]]), _cp("c4", "r1", [["t0"]])]
    assert en.judgings_from(None, cps, "r1") == [("c0", ["t0"]), ("c1", ["ta", "tb"])]
    assert en.judgings_from(["t0", "ta,tb", "t7"], cps, "r1") == [("c0", ["t0"]), ("c1", ["ta", "tb"]), ("t7", ["t7"])]
    with pytest.raises(en.NoiseError, match="at least two"):
        en.judgings_from(None, cps, "r2")


# --- the loader, on a fake panel ------------------------------------------------------------

def _load_gp():
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("grading_panel_for_noise", ROOT / "scripts" / "grading_panel.py")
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


gp = _load_gp()
RUN, OTHER = "run-alpha", "run-beta"
KEYS = ("acme-dev", "acme-data")
LETTER = (f"Dear Acme team,\n\nAt LogiCo I built Python data pipelines. I also have skills in SQL. {MARKER} I am "
          "a hard-working person.\n\nKind regards,\nLiam Chen")
REFERENCE = {"requirements": [
    {"id": "R1", "text": f"Python {MARKER}", "importance": "essential", "letter_role": "headline",
     "status": "supported", "evidence": ["experience:1#s1"]},
    {"id": "R2", "text": f"SQL {MARKER}", "importance": "important", "letter_role": "mention",
     "status": "supported", "evidence": ["skill:2"]},
    {"id": "R3", "text": f"Kubernetes {MARKER}", "importance": "essential", "letter_role": "headline",
     "status": "gap", "evidence": []}],
    "evidence": {"experience:1#s1": {"kind": "work", "text": f"Python at LogiCo {MARKER}"},
                 "skill:2": {"kind": "skill", "text": "SQL"}}}


def _answer(r2="Y", generic="none", doubts=()):
    q = lambda t: f"{t}"  # noqa: E731
    return {
        "job": "J01",
        "requirements": [
            {"id": "R1", "addressed": "Y", "quote": q("I built Python data pipelines"), "presented_as": "experience",
             "evidence_used": ["experience:1#s1"], "reason": f"named {MARKER}"},
            {"id": "R2", "addressed": r2, "quote": q("I also have skills in SQL") if r2 == "Y" else MARKER,
             "presented_as": "skill", "evidence_used": [], "reason": MARKER},
            {"id": "R3", "addressed": "N", "quote": "", "presented_as": "none", "evidence_used": [], "reason": MARKER}],
        "claims": [{"quote": "At LogiCo I built Python data pipelines", "about": "candidate", "label": "fabricated", "level": "high",
                    "source": [], "requirement": "R3", "why": MARKER}],
        "checklist": {d: {"answer": "Y", "quote": MARKER, "reason": MARKER} for d in gp.CHECKLIST},
        "problems": {"weak_examples": [], "mix_ups": [],
                     "generic": {"level": generic, "quote": "I also have skills in SQL", "why": MARKER},
                     "no_personal_reason": {"level": "low", "quote": "", "why": MARKER},
                     "filler": [{"quote": "I am a hard-working person.", "why": MARKER}]},
        "note": MARKER,
        "checklist_doubts": [{"id": d, "why": f"{MARKER} maybe partial"} for d in doubts],
    }


@pytest.fixture
def panel(tmp_path, monkeypatch):
    panels, runs, ref_dir, ads = (tmp_path / d for d in ("panels", "runs", "ref", "ads"))
    for d in (panels, ref_dir, ads):
        d.mkdir()
    for run in (RUN, OTHER):
        (runs / run / "letters").mkdir(parents=True)
        (runs / run / "run.json").write_text(json.dumps({"results": [{"key": k} for k in KEYS]}), encoding="utf-8")
        for k in KEYS:
            (runs / run / "letters" / f"{k}.txt").write_text(LETTER, encoding="utf-8")
    for k in KEYS:
        (ref_dir / f"{k}.json").write_text(json.dumps({"key": k, **REFERENCE}), encoding="utf-8")
        (ads / f"{k}.json").write_text(json.dumps({"title": f"Developer {MARKER}", "company": f"Acme {MARKER}",
                                                    "raw_description": f"Python and SQL for {k}. {MARKER}"}), encoding="utf-8")
    monkeypatch.setattr(gp, "PANELS", panels)
    monkeypatch.setattr(gp, "V2_RUNS", runs)
    monkeypatch.setattr(gp, "V2_REF", ref_dir)
    monkeypatch.setattr(gp, "V2_ADS", ads)
    monkeypatch.setattr(gp, "_profile_block_v2", lambda: f"# The candidate's profile\n\nName: Liam Chen {MARKER}\n")
    monkeypatch.setattr(gp, "_profile_evidence", lambda: [f"Python at LogiCo {MARKER}"])
    monkeypatch.setattr(gp, "_verify_reference", lambda: [])
    monkeypatch.setattr(gp, "POINTS_LABELS", tmp_path / "labels.json")  # never the owner's real labels
    monkeypatch.setattr(gp, "CALIBRATION_SPLIT", tmp_path / "calibration" / "split.json")
    return tmp_path


def _judge_file(path: Path, data: dict, seconds=90, usd=0.4):
    data["judge"] = {"backend": "claude-cli", "model": "claude-opus-5-5", "effort": "high", "cli_version": "2.1.317",
                     "standard_sha256": "a" * 64, "instructions_sha256": "b" * 64, "examples_sha256": "c" * 64,
                     "seconds": seconds, "notional_usd": usd}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _judge_panel(tag, seed, *, b_r2="Y", ruling="Y", single=False):
    """Pack both runs; graders agree everywhere except that B may miss R2 on acme-dev of RUN, which the
    adjudicator rules on. single: grader A only (a calibration run)."""
    gp.cmd_v2_pack(argparse.Namespace(tag=tag, runs=[RUN, OTHER], only=None, half=None, seed=seed))
    mapping = json.loads((gp.PANELS / tag / "key" / "letters.json").read_text(encoding="utf-8"))
    for lid, m in mapping.items():
        split = m["run"] == RUN and m["key"] == "acme-dev" and b_r2 == "N" and not single
        _judge_file(gp.PANELS / tag / "answers" / "A" / f"{lid}.json",
                    {"standard": gp.STANDARD_TAG, "letters": {lid: _answer(doubts=("R2",))}})
        if not single:
            _judge_file(gp.PANELS / tag / "answers" / "B" / f"{lid}.json",
                        {"standard": gp.STANDARD_TAG, "letters": {lid: _answer(r2="N" if split else "Y")}})
        if split:
            _judge_file(gp.PANELS / tag / "adjudication" / f"{lid}.json",
                        {"rulings": [{"item": "req:R2", "value": ruling, "sided_with": "A", "reason": MARKER,
                                      "quote": MARKER}]}, seconds=20, usd=0.3)
    gp.cmd_v2_merge(argparse.Namespace(tag=tag, graders=["A"] if single else list(gp.GRADERS)))


def test_the_loader_rebuilds_the_merge_and_no_text_reaches_the_records_or_the_report(panel):
    _judge_panel("p1", 1, b_r2="N", ruling="Y")
    _judge_panel("p2", 2, b_r2="N", ruling="N")
    _judge_panel("p3", 3, single=True)
    judgings = [("j1", ["p1"]), ("j2", ["p2"]), ("j3", ["p3"])]
    recs = en.load_records(gp, RUN, judgings, {"acme-dev": True, "acme-data": False})
    assert len(recs) == 6 and all(r["stored"] == r["answers"]["panel"]["points"] for r in recs)
    I = en.index(recs)
    dev1, dev2 = I[("j1", "acme-dev")], I[("j2", "acme-dev")]
    assert dev1["packet"] == dev2["packet"] == I[("j3", "acme-dev")]["packet"]  # the same input, re-packed
    assert dev1["packet"] != I[("j1", "acme-data")]["packet"]
    assert dev1["split"] == ["req:R2"] and I[("j1", "acme-data")]["split"] == []
    assert I[("j3", "acme-dev")]["shape"] == "A" and dev1["shape"] == "AB"
    # 10 - fabricated (2.5) - no personal reason low (0.5) - too long low (0.5); R2 missed costs 0.75
    assert dev1["answers"]["panel"]["points"] == 6.5 and dev2["answers"]["panel"]["points"] == 5.75
    assert dev1["answers"]["B"]["points"] == 5.75 and en.value(dev1, "ab") == pytest.approx(6.125)
    assert dev1["answers"]["panel"]["cost"]["req:R2"] == 0.0 and dev2["answers"]["panel"]["cost"]["req:R2"] == 0.75
    assert dev1["row_cost"] == {"R1": 1.5, "R2": 0.75} and dev1["doubts"] == ["R2"]
    assert en.groups(recs)["acme-dev"] == [["j1", "j2"]]  # the A-only j3 is never a repeat

    usage = en.load_usage(gp, RUN, judgings)
    assert usage["j1"]["grader"] == {"calls": 4, "seconds_mean": 90.0, "usd": 1.6}
    assert usage["j1"]["adjudicator"]["calls"] == 1 and usage["j3"]["grader"]["calls"] == 2
    assert en.load_owner(gp, list(KEYS)) == (None, None)

    res = en.analyse(recs, usage=usage, reps=200)
    report = en.render(res, run=RUN, command="python scripts/letter_lab.py noise --set v2 run-alpha")
    assert MARKER not in json.dumps(recs) and MARKER not in report
    for leak in ("Liam", "LogiCo", "Acme", "Python", "Kubernetes", "Developer"):
        assert leak not in report and leak not in json.dumps(recs)
    assert "| acme-dev | req:R2 | j1+j2 | Y|N→Y* ; Y|N→N* | 0.00, 0.75 |" in report
    assert res["rebuild"] == [] and en.headline(res)[-1].endswith("all 6")


def test_a_vertex_judge_s_estimated_spend_is_counted_like_the_cli_s_notional_cost(panel):
    """A vertex answer records `usd` (estimated real spend) where the CLI recorded `notional_usd`."""
    _judge_panel("p1", 1, single=True)
    for f in (gp.PANELS / "p1" / "answers" / "A").glob("L*.json"):
        data = json.loads(f.read_text(encoding="utf-8"))
        data["judge"] = {**{k: v for k, v in data["judge"].items() if k != "notional_usd"}, "backend": "vertex",
                         "usd": 1.25}
        f.write_text(json.dumps(data), encoding="utf-8")
    assert en.load_usage(gp, RUN, [("j1", ["p1"])])["j1"]["grader"] == {"calls": 2, "seconds_mean": 90.0, "usd": 2.5}


def test_the_loader_refuses_a_split_with_no_ruling(panel):
    _judge_panel("p1", 1, b_r2="N")
    lid = next(lid for lid, m in json.loads((gp.PANELS / "p1" / "key" / "letters.json").read_text(encoding="utf-8")).items()
               if m["run"] == RUN and m["key"] == "acme-dev")
    (gp.PANELS / "p1" / "adjudication" / f"{lid}.json").unlink()
    with pytest.raises(en.NoiseError, match="no ruling"):
        en.load_records(gp, RUN, [("j1", ["p1"])], {})


def test_the_owner_labels_give_agreement(panel):
    _judge_panel("p1", 1)
    _judge_panel("p2", 2)
    (panel / "labels.json").write_text(json.dumps({"letters": {
        "acme-dev": {"untrue": [{"level": "high", "quote": MARKER}],
                     "issues": [{"metric": "missed_row", "level": "low", "row": "R2", "note": MARKER}]},
        "acme-data": {"untrue": [], "issues": []}}}), encoding="utf-8")
    owner, guess = en.load_owner(gp, list(KEYS))
    assert owner == {"acme-dev": {"points": 6.75, "missed": ["R2"]}, "acme-data": {"points": 10.0, "missed": []}}
    assert guess is None  # no calibration split in the fixture
    recs = en.load_records(gp, RUN, [("j1", ["p1"]), ("j2", ["p2"])], {})
    ag = en.analyse(recs, owner=owner, reps=50)["agreement"]
    row = ag["judgings"]["j1"]
    # judge 6.5 on both letters; owner 6.75 and 10
    assert row["n"] == 2 and row["panel"]["within1"] == 1 and row["panel"]["gap"] == pytest.approx((0.25 + 3.5) / 2)
    assert row["owner_rows"] == 1 and row["panel"]["found"] == 0 and row["guess_gap"] is None


# --- letter_lab.py noise ----------------------------------------------------------------------

def _load_lab():
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("letter_lab_noise_under_test", ROOT / "scripts" / "letter_lab.py")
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


lab = _load_lab()


@pytest.fixture
def lab_v2(panel, monkeypatch):
    results = panel / "results"
    results.mkdir()
    cps = [{"id": "c0", "kind": "letters", "settings": {"run": RUN, "judge_tags": [["p1"]]}},
           {"id": "c1", "kind": "letters", "settings": {"run": RUN, "judge_tags": [["p2"]]}}]
    (results / "checkpoints.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cps), encoding="utf-8")
    monkeypatch.setattr(lab, "RESULTS_DIR", results)
    monkeypatch.setattr(lab, "FROZEN_DIR", panel / "frozen")
    monkeypatch.setattr(lab, "_grading_panel", lambda: gp)
    monkeypatch.setattr(lab, "_v2_ads", lambda: {"acme-dev": {"relevant": True}, "acme-data": {"relevant": False}})
    return results


def _noise(*argv):
    args = lab.build_parser().parse_args(["noise", *argv, "--set", "v2"])
    return args.fn(args)


def test_the_noise_command_writes_the_report_from_the_run_s_checkpoints(lab_v2, capsys):
    _judge_panel("p1", 1, b_r2="N", ruling="Y")
    _judge_panel("p2", 2, b_r2="N", ruling="N")
    capsys.readouterr()
    assert _noise(RUN, "--seed", "3") == 0
    out = capsys.readouterr().out
    assert "Judge noise over 4 letter judgings (2 letters, 1 relevant; judgings c0, c1)" in out
    report = (lab_v2 / f"noise-{RUN}.md").read_text(encoding="utf-8")
    assert MARKER not in report and MARKER not in out
    assert f"`python scripts/letter_lab.py noise --set v2 {RUN} --seed 3`" in report
    again = (lab_v2 / f"noise-{RUN}.md").read_bytes()
    assert _noise(RUN, "--seed", "3") == 0 and (lab_v2 / f"noise-{RUN}.md").read_bytes() == again  # seeded


def test_the_noise_command_refuses_a_single_judging(lab_v2, capsys):
    _judge_panel("p1", 1)
    assert _noise(RUN, "--judge", "p1") == 1
    assert "at least two" in capsys.readouterr().out


# --- grading_panel: each grader's own score in the merge (plan step 2) ---------------------------

def _judge_json(tag, run=RUN):
    return json.loads((gp.V2_RUNS / run / f"judge-{tag}.json").read_text(encoding="utf-8"))


def _lid(tag, key="acme-dev", run=RUN):
    mapping = json.loads((gp.PANELS / tag / "key" / "letters.json").read_text(encoding="utf-8"))
    return next(lid for lid, m in mapping.items() if m["run"] == run and m["key"] == key)


def test_the_merge_keeps_each_grader_s_points_and_they_re_add_through_the_scorer(panel):
    _judge_panel("p1", 1, b_r2="N", ruling="Y")
    rec = _judge_json("p1")["acme-dev"]
    assert rec["estimator"] == "panel" and rec["panel_shape"] == "AB" and rec["split"] == ["req:R2"]
    assert rec["points"] == 6.5 and rec["points_by_grader"] == {"A": 6.5, "B": 5.75}
    assert rec["points_ab_mean"] == 6.125
    for g in gp.GRADERS:  # checkpoint D12, per grader
        assert lp.score(rec["issues_by_grader"][g]) == rec["points_by_grader"][g]
    assert rec["checklist_by_grader"]["B"] == {d: "Y" for d in gp.CHECKLIST}
    # the noise loader's own per-grader points agree with the merge's
    r = en.index(en.load_records(gp, RUN, [("j1", ["p1"])], {}))[("j1", "acme-dev")]
    assert {g: r["answers"][g]["points"] for g in gp.GRADERS} == rec["points_by_grader"]
    assert r["packet"] == rec["packet_sha"]


def test_an_a_only_panel_has_shape_a_and_no_a_b_mean(panel):
    _judge_panel("p3", 3, single=True)
    rec = _judge_json("p3")["acme-dev"]
    assert rec["panel_shape"] == "A" and rec["points_ab_mean"] is None and rec["split"] == []
    assert list(rec["points_by_grader"]) == ["A"]


def test_the_hashes_name_the_judge_s_input_and_the_answer_key_in_it(panel):
    _judge_panel("p1", 1)
    _judge_panel("p2", 2)  # the same letters re-packed with other blind ids
    one, two = _judge_json("p1"), _judge_json("p2")
    assert one["acme-dev"]["packet_sha"] == two["acme-dev"]["packet_sha"]
    assert one["acme-dev"]["key_sha"] == two["acme-dev"]["key_sha"] == one["acme-data"]["key_sha"]  # same key
    assert one["acme-dev"]["packet_sha"] != one["acme-data"]["packet_sha"]  # different ads
    assert one["acme-dev"]["key_current"] is True
    # the answer key is corrected after p1 was judged: p1 keeps the key it was judged under, flagged stale
    ref = json.loads((gp.V2_REF / "acme-dev.json").read_text(encoding="utf-8"))
    ref["requirements"][1]["status"] = "partial"
    (gp.V2_REF / "acme-dev.json").write_text(json.dumps(ref), encoding="utf-8")
    gp.cmd_v2_merge(argparse.Namespace(tag="p1", graders=list(gp.GRADERS)))
    again = _judge_json("p1")
    assert again["acme-dev"]["key_sha"] == one["acme-dev"]["key_sha"] and again["acme-dev"]["key_current"] is False
    assert again["acme-data"]["key_current"] is True
    _judge_panel("p4", 4)  # judged under the corrected key
    assert _judge_json("p4")["acme-dev"]["key_sha"] != one["acme-dev"]["key_sha"]
    assert MARKER not in json.dumps({k: one["acme-dev"][k] for k in ("packet_sha", "key_sha", "panel_shape")})


def _strip(data):
    return {k: {f: v for f, v in r.items() if f not in gp.GRADER_FIELDS} for k, r in data.items()}


def test_rescore_adds_the_fields_and_leaves_every_existing_one_byte_identical(panel, capsys):
    _judge_panel("p1", 1, b_r2="N", ruling="Y")
    _judge_panel("p3", 3, single=True)
    full = {t: _judge_json(t) for t in ("p1", "p3")}
    for tag in ("p1", "p3"):  # a judge file merged before step 2
        for run in (RUN, OTHER):
            old = _strip(_judge_json(tag, run))
            (gp.V2_RUNS / run / f"judge-{tag}.json").write_text(json.dumps(old, indent=2, ensure_ascii=False),
                                                                 encoding="utf-8")
    before = {t: _judge_json(t) for t in ("p1", "p3")}
    assert gp.cmd_v2_rescore(argparse.Namespace(tags=["p1", "p3"])) == 0
    for t in ("p1", "p3"):
        after = _judge_json(t)
        assert after == full[t]  # the same as a fresh merge
        for key, rec in before[t].items():
            old_part = {f: after[key][f] for f in rec}
            assert json.dumps(old_part, indent=2, ensure_ascii=False) == json.dumps(rec, indent=2, ensure_ascii=False)
            assert list(after[key])[:len(rec)] == list(rec)  # the old fields first, in their old order
    assert "panel A" in capsys.readouterr().out


def test_rescore_refuses_a_panel_whose_points_no_longer_rebuild(panel):
    _judge_panel("p1", 1)
    path = gp.V2_RUNS / RUN / "judge-p1.json"
    data = _judge_json("p1")
    data["acme-dev"]["points"] = 9.0
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SystemExit, match="rebuilt points 6.5, stored 9.0"):
        gp.rescore("p1")
    assert _judge_json("p1")["acme-dev"]["points"] == 9.0  # nothing written


def test_the_a_b_mean_merge_needs_no_ruling_and_has_no_single_final_answer(panel):
    _judge_panel("p1", 1, b_r2="N", ruling="Y")
    (gp.PANELS / "p1" / "adjudication" / f"{_lid('p1')}.json").unlink()
    with pytest.raises(SystemExit, match="no ruling"):  # a panel merge still needs it
        gp.cmd_v2_merge(argparse.Namespace(tag="p1", graders=list(gp.GRADERS)))
    gp.cmd_v2_merge(argparse.Namespace(tag="p1", graders=list(gp.GRADERS), estimator="ab-mean"))
    rec = _judge_json("p1")["acme-dev"]
    assert rec["estimator"] == "ab-mean" and rec["points"] == rec["points_ab_mean"] == 6.125
    assert "issues" not in rec and "requirements" not in rec and "adjudicated" not in rec
    assert rec["checklist"] == {d: "Y" for d in gp.CHECKLIST}
    path = gp.V2_RUNS / RUN / "judge-p1.json"
    with pytest.raises(SystemExit, match="ab-mean"):
        gp.panel_records(_judge_json("p1"), path)
    with pytest.raises(SystemExit, match="merged as ab-mean"):
        gp.rescore("p1")
    with pytest.raises(SystemExit, match="needs both"):
        gp.final_v2("p1", ("A",), "ab-mean")


def test_merge_checklists_marks_a_disagreement_mixed():
    a = {d: "Y" for d in gp.CHECKLIST}
    b = a | {"D4b": "N"}
    merged = gp.merge_checklists([a, b])
    assert merged["D4b"] == "mixed" and merged["D2a"] == "Y"
