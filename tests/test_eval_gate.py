"""scripts/eval_gate.py: the letter quality gate (docs/quality-gate-plan.md steps 3 and 4).

Warnings only: the gate never refuses a checkpoint. Fixtures are fake ads (ad-01 ... ad-17) with
chosen numbers; the one real-data test reads the committed checkpoints.jsonl (numbers and ad keys
only) to check that c6 and c7 reproduce the plan's §2 table. No LLM, no judge, no DB."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_checkpoints as ec  # noqa: E402
import eval_gate as eg  # noqa: E402
import letter_lab as lab  # noqa: E402
import letter_points as lp  # noqa: E402

RESULTS = ROOT / "evals" / "results" / "v2"
PRICES = {"gemini-pro": (2.0, 12.0, 0.2)}
SHA, KEY_SHA = "d" * 64, "f" * 64
KEYS = [f"ad-{i:02d}" for i in range(1, 18)]  # 17 fake ads; the first 10 relevant
AKS = ec.answer_key_sha([{"key": k, "key_sha": KEY_SHA} for k in KEYS])
REAL_GATE = eg.load_gate(RESULTS, "v1")
# The real gate with the fixtures' hashes and c0 as the anchor (every limit as frozen).
GATE = copy.deepcopy(REAL_GATE)
GATE["unit"] |= {"scorer_sha256": SHA, "answer_key_sha": AKS}
GATE["anchor"] = "c0"


# ---------------------------------------------------------------------------
# Fixtures: allowlisted, fingerprinted A/B-mean checkpoints with chosen numbers
# ---------------------------------------------------------------------------
def _put(row, metric, low=0.0, high=0.0):
    """Set one metric's A/B-mean totals on a letter, keeping problems_each in step."""
    lo, hi = lp.VALUES[metric]
    row["problems"][metric] = {"n": low + high, "low": low, "high": high, "lost": round(low * lo + high * hi, 4)}
    row["problems_each"] = [{m: {"n": p["n"], "lost": p["lost"]} for m, p in row["problems"].items()}]
    return row


def _row(key, points=7.5, *, relevant=None, clean=True, words=300, seconds=100.0, think=7000, shape="AB"):
    task = {"model": "gemini-pro", "calls": 1, "in": 6000, "cached": 1000, "out": 1000, "think": think,
            "cost_usd": 0.0, "ms": int(seconds * 500)}
    task["cost_usd"] = round(ec.task_cost_at(task, PRICES), 6)
    row = {"key": key, "relevant": KEYS.index(key) < 10 if relevant is None else relevant, "status": "done",
           "clean": clean, "drafts": 1, "seconds": seconds, "cost_usd": task["cost_usd"],
           "by_task": {"generate_letter": task}, "words": words, "stock_hits": 5, "points": points,
           "points_each": [] if points is None else [points],
           "problems": {} if points is None else {m: {"n": 0, "low": 0, "high": 0, "lost": 0.0} for m in lp.METRICS},
           "missed_row_ids": [], "checklist": {}, "panel_shape": None if points is None else shape,
           "packet_sha": None if points is None else "e" * 64, "key_sha": None if points is None else KEY_SHA,
           "points_by_grader": {} if points is None else {g: [points] for g in shape},
           "problems_each": []}
    if points is not None:
        _put(row, "untrue")  # fills problems_each
    return row


def _rows(points=7.5, **kw):
    return [_row(k, points, **kw) for k in KEYS]


def _cp(cid, rows, *, run=None, aa_of=None, parent=None, kept=True, estimator="ab-mean"):
    shapes = {r["panel_shape"] for r in rows if r["points"] is not None}
    cp = {"id": cid, "created": "2026-12-03T10:00:00", "kind": "letters", "experiment": "E9", "note": "",
          "parent": parent, "kept": kept, "verdict": "none", "rule": "", "aa_of": aa_of, "replaces": None,
          "comparable": {"set": "v2", "split": "dev", "judge": "v1", "scorer_sha256": SHA, "judgings": 1,
                         "estimator": estimator, "panel_shape": shapes.pop() if len(shapes) == 1 else ec.MIXED,
                         "answer_key_sha": AKS},
          "settings": {"run": run or f"run-{cid}", "judge_tags": [[f"tag-{cid}"]], "judge_backends": ["claude-cli"],
                       "commit": "abc1234", "engine": "agent", "models": {"strong": "gemini-pro"}, "thinking": {},
                       "prices_seen": {"gemini-pro": list(PRICES["gemini-pro"])}, "given_by_hand": []},
          "totals": {}, "letters": rows, "measures": {}}
    ec.check_allowlist(cp)
    return cp


def _gate(rows, cps=(), parent=None, gate=GATE):
    """Evaluate a subject made of `rows` (id after the given checkpoints), against parent (an id)."""
    cps = list(cps)
    by_id = {c["id"]: c for c in cps}
    sub = _cp(f"c{len(cps)}", rows, parent=parent)
    return eg.evaluate(cps + [sub], gate, sub, by_id.get(parent), PRICES)


ANCHOR = _cp("c0", _rows())


# ---------------------------------------------------------------------------
# The frozen gate file (step 3)
# ---------------------------------------------------------------------------
def test_gate_v1_is_frozen_with_the_agreed_numbers():
    g = json.loads((RESULTS / "gate-v1.json").read_text(encoding="utf-8"))
    assert eg.content_sha(g) == eg.FROZEN["v1"]  # never edited: a change is gate-v2
    assert (g["name"], g["version"], g["anchor"]) == ("gate-v1", "v1", "c6")
    assert g["unit"]["letters"] == 17 and g["unit"]["estimator"] == "ab-mean" and g["unit"]["split"] == "dev"
    limits = {f["id"]: [(p["measure"], p.get("min", p.get("max"))) for p in f["parts"]] for f in g["floors"]}
    assert list(limits) == [f"F{i}" for i in range(1, 16)]
    assert limits["F1"] == [("untrue.high", 0)]
    assert limits["F2"] == [("points.mean", 6.8)] and "min" in g["floors"][1]["parts"][0]
    assert limits["F7"] == [("missed_row.low", 22)] and limits["F6"] == [("missed_row.high", 4)]
    assert limits["F8"] == [("mix_up.n", 11), ("mix_up.high", 2)]
    assert limits["F14"] == [("letters.points_below_6", 5), ("letters.points_below_5", 2)]
    assert [ln["line"] for ln in g["lines"]] == list(range(11))
    # §3 lines 1, 8 and 9 are the §2 floors (the floor wins)
    assert {ln["line"]: ln["floors"] for ln in g["lines"] if "floors" in ln} == {1: ["F1"], 8: ["F14"],
                                                                               9: ["F13", "F15"]}


def test_an_edited_gate_file_is_not_loaded(tmp_path):
    g = json.loads((RESULTS / "gate-v1.json").read_text(encoding="utf-8"))
    g["floors"][6]["parts"][0]["max"] = 30
    (tmp_path / "gate-v1.json").write_text(json.dumps(g), encoding="utf-8")
    with pytest.raises(eg.GateError, match="never edited"):
        eg.load_gate(tmp_path, "v1")
    with pytest.raises(eg.GateError, match="no gate file"):
        eg.load_gate(tmp_path, "v2")
    with pytest.raises(eg.GateError, match="v1, v2"):
        eg.load_gate(tmp_path, "latest")


def test_check_gate_refuses_a_malformed_gate():
    g = copy.deepcopy(REAL_GATE)
    g["lines"][2]["checks"][0]["ok"] = ["=>", -0.25]
    with pytest.raises(eg.GateError, match="operator"):
        eg.check_gate(g)
    g = copy.deepcopy(REAL_GATE)
    g["floors"][0]["parts"][0]["measure"] = "untrue.serious"
    with pytest.raises(eg.GateError, match="known measure"):
        eg.check_gate(g)


# ---------------------------------------------------------------------------
# c6 and c7 reproduce the plan's §2 table (real, committed checkpoints: numbers only)
# ---------------------------------------------------------------------------
PLAN_TABLE = {  # docs/quality-gate-plan.md §2, rounded as the plan prints them
    "c6": {"points.mean": 7.34, "points.relevant": 7.28, "untrue.high": 0, "untrue.n": 6.7, "untrue.letters": 5.8,
           "missed_row.high": 2.0, "missed_row.low": 11.5, "mix_up.n": 8.3, "mix_up.high": 0.7,
           "weak_example.n": 8.8, "weak_example.high": 4.3, "no_personal_reason.letters": 11, "generic.high": 1,
           "stock_phrasing.high": 6, "letters.over_words": 0, "too_long.high": 0, "letters.points_below_6": 3,
           "letters.points_below_5": 1, "letters.not_clean": 2},
    "c7": {"points.mean": 7.22, "points.relevant": 7.23, "untrue.high": 0, "untrue.n": 7.0, "untrue.letters": 5.5,
           "missed_row.high": 1.5, "missed_row.low": 21.5, "mix_up.n": 2.0, "mix_up.high": 0,
           "weak_example.n": 9.5, "weak_example.high": 4.0, "no_personal_reason.letters": 15, "generic.high": 1,
           "stock_phrasing.high": 0, "letters.over_words": 0, "too_long.high": 0, "letters.points_below_6": 3,
           "letters.points_below_5": 1, "letters.not_clean": 1},
}


@pytest.fixture(scope="module")
def real_all():
    cps = ec.load(RESULTS / "checkpoints.jsonl")
    return cps, {c["id"]: c for c in cps}


@pytest.fixture(scope="module")
def real(real_all):
    """The record as it stood when the plan's §2 table and §3 dry run were written (c0-c7). A later writer
    repeat of c7 (c8) is pooled with it by design, so c7 alone is read from the checkpoints up to c7."""
    cps, _ = real_all
    upto = [c for c in cps if int(c["id"][1:]) <= 7]
    return upto, {c["id"]: c for c in upto}


@pytest.mark.parametrize("cid, parent", [("c6", "c0"), ("c7", "c6")])
def test_c6_and_c7_reproduce_the_plans_floor_table_and_meet_all_15(real, cid, parent):
    cps, by_id = real
    res = eg.evaluate(cps, REAL_GATE, by_id[cid], by_id[parent], PRICES)
    for measure, want in PLAN_TABLE[cid].items():
        places = 2 if measure.startswith("points.") else 1
        assert round(res["values"][measure], places) == pytest.approx(want), measure
    assert res["floors_below"] == [] and res["unit"] == [] and res["valid"] == []
    assert "Result: **all floors met**" in eg.result_line(res)


def test_c7_against_c6_gives_the_plans_dry_run(real):
    """Plan §3 'How c7 does under this gate': CHECK on missed rows, everything else OK."""
    cps, by_id = real
    from app.llm import client
    res = eg.evaluate(cps, REAL_GATE, by_id["c7"], by_id["c6"], client.PRICES)
    got = {(ln["line"], ln["name"]): ln for ln in res["lines"]}
    assert got[(6, "missed rows, points lost / letter")]["result"] == eg.CHECK
    assert got[(6, "missed rows, points lost / letter")]["value"].startswith("+0.40")
    assert got[(2, "points, mean d, all letters")]["value"].startswith("-0.12")
    assert got[(3, "points, mean d, relevant letters")]["value"].startswith("-0.05 over 10 ads")
    assert got[(7, "mix-up, points lost / letter")]["value"].startswith("-0.23")
    assert "cost -$0.1017 (upper -$0.0556); time -282 s" in got[(10, "Cost and time")]["value"]
    assert [k for k, ln in got.items() if ln["result"] != eg.OK] == [(6, "missed rows, points lost / letter")]
    assert eg.result_line(res).endswith("Change warnings: CHECK on line 6.")


def test_c7_pooled_with_its_repeat_c8_gives_the_step_2_scorecard(real_all):
    """Plan §4 step 2 (Decision log 2026-12-03): c8 repeats c7, so c7 and c8 are scored as 2 draws against
    c6: all floors met, line 6 CHECK at +0.25 (0.254), everything else OK."""
    cps, by_id = real_all
    if "c8" not in by_id:
        pytest.skip("no c8 in the record")
    from app.llm import client
    for subject in ("c7", "c8"):  # either draw gives the pool's scorecard
        res = eg.evaluate(cps, REAL_GATE, by_id[subject], by_id["c6"], client.PRICES)
        assert res["subject"] == ["c7", "c8"] and res["parent"] == ["c6"] and res["floors_below"] == []
        assert round(res["values"]["points.mean"], 2) == pytest.approx(7.57)
        assert round(res["values"]["missed_row.low"], 2) == pytest.approx(18.75)
        got = {(ln["line"], ln["name"]): ln for ln in res["lines"]}
        assert got[(6, "missed rows, points lost / letter")]["value"].startswith("+0.25")
        assert [k for k, ln in got.items() if ln["result"] != eg.OK] == [(6, "missed rows, points lost / letter")]


# ---------------------------------------------------------------------------
# Each floor: at its limit OK, just past it BELOW (and only that floor)
# ---------------------------------------------------------------------------
def _points(rows, value, idx):
    for i in idx:
        rows[i]["points"] = value
        rows[i]["points_each"] = [value]
        rows[i]["points_by_grader"] = {"A": [value], "B": [value]}
    return rows


def _many(rows, metric, idx, low=0.0, high=0.0):
    for i in idx:
        _put(rows[i], metric, low, high)
    return rows


def _field(rows, field, value, idx):
    for i in idx:
        rows[i][field] = value
    return rows


REL, NOT_REL = range(10), range(10, 17)
FLOOR_CASES = [  # (floor, at the limit, just past it)
    ("F1", lambda r: r, lambda r: _put(r[0], "untrue", high=0.5) and r),  # one grader's flag is already BELOW
    ("F2", lambda r: _points(r, 6.8, range(17)), lambda r: _points(r, 6.79, range(17))),
    ("F3", lambda r: _points(r, 6.5, REL), lambda r: _points(r, 6.49, REL)),
    ("F4", lambda r: _put(r[0], "untrue", low=11) and r, lambda r: _put(r[0], "untrue", low=11.5) and r),
    ("F5", lambda r: _many(r, "untrue", range(9), low=1),
     lambda r: _put(_many(r, "untrue", range(9), low=1)[9], "untrue", low=0.5) and r),
    ("F6", lambda r: _put(r[0], "missed_row", high=4) and r, lambda r: _put(r[0], "missed_row", high=4.5) and r),
    ("F7", lambda r: _put(r[0], "missed_row", low=22) and r, lambda r: _put(r[0], "missed_row", low=22.5) and r),
    ("F8", lambda r: _put(r[0], "mix_up", low=9, high=2) and r, lambda r: _put(r[0], "mix_up", low=9.5, high=2) and r),
    ("F8", lambda r: r, lambda r: _put(r[0], "mix_up", high=2.5) and r),
    ("F9", lambda r: _put(r[0], "weak_example", low=7, high=6) and r,
     lambda r: _put(r[0], "weak_example", low=7.5, high=6) and r),
    ("F9", lambda r: r, lambda r: _put(r[0], "weak_example", high=6.5) and r),
    ("F10", lambda r: _many(r, "no_personal_reason", range(15), low=1),
     lambda r: _put(_many(r, "no_personal_reason", range(15), low=1)[15], "no_personal_reason", low=0.5) and r),
    ("F11", lambda r: _put(r[0], "generic", high=3) and r, lambda r: _put(r[0], "generic", high=3.5) and r),
    ("F12", lambda r: _many(r, "stock_phrasing", range(6), high=1),
     lambda r: _put(_many(r, "stock_phrasing", range(6), high=1)[6], "stock_phrasing", high=0.5) and r),
    ("F13", lambda r: _field(r, "words", 340, [0]), lambda r: _field(r, "words", 341, [0])),
    ("F13", lambda r: r, lambda r: _put(r[0], "too_long", high=0.5) and r),
    ("F14", lambda r: _points(r, 5.9, range(10, 15)), lambda r: _points(r, 5.9, range(10, 16))),
    ("F14", lambda r: _points(r, 4.9, range(10, 12)), lambda r: _points(r, 4.9, range(10, 13))),
    ("F15", lambda r: _field(r, "clean", False, [0, 1]), lambda r: _field(r, "clean", False, [0, 1, 2])),
]


@pytest.mark.parametrize("floor, at_limit, past", FLOOR_CASES, ids=[f"{c[0]}-{i}" for i, c in enumerate(FLOOR_CASES)])
def test_each_floor_is_ok_at_its_limit_and_below_just_past_it(floor, at_limit, past):
    at = _gate(at_limit(_rows()), [ANCHOR], parent="c0")
    assert at["floors_below"] == [] and next(f for f in at["floors"] if f["id"] == floor)["result"] == eg.OK
    over = _gate(past(_rows()), [ANCHOR], parent="c0")
    assert over["floors_below"] == [floor]
    assert f"Result: **below 1 floor: {floor}**" in eg.result_line(over)


def test_several_floors_below_are_listed_in_order():
    rows = _put(_rows()[0:1][0], "missed_row", low=23)
    rows = [rows] + _field(_rows()[1:], "clean", False, range(3))
    res = _gate(_many(rows, "no_personal_reason", range(16), low=1), [ANCHOR], parent="c0")
    assert res["floors_below"] == ["F7", "F10", "F15"]
    assert "Result: **below 3 floors: F7, F10, F15**" in eg.result_line(res)


def test_letters_with_a_problem_count_one_graders_flag_as_a_half():
    row = _row("ad-01")
    row["problems_each"] = [{m: {"n": 0, "lost": 0.0} for m in lp.METRICS} for _ in range(3)]
    for each, n in zip(row["problems_each"], (0.5, 1.0, 2.0)):  # one grader; both; both, twice
        each["untrue"] = {"n": n, "lost": n}
    assert eg.has_problem(row, "untrue") == pytest.approx((0.5 + 1 + 1) / 3)


# ---------------------------------------------------------------------------
# Each change line (§3): OK / CHECK / WARN at its boundaries
# ---------------------------------------------------------------------------
def _line(res, line, name=None):
    return next(ln for ln in res["lines"] if ln["line"] == line and (name is None or ln["name"] == name))


def _vs(sub_rows, parent_rows=None, anchor_rows=None):
    """Anchor c0, parent c1 (child of c0), subject c2 (child of c1)."""
    anchor = _cp("c0", anchor_rows or _rows())
    parent = _cp("c1", parent_rows or _rows(), parent="c0")
    return _gate(sub_rows, [anchor, parent], parent="c1")


@pytest.mark.parametrize("d, want", [(-0.25, eg.OK), (-0.3, eg.CHECK), (-0.49, eg.CHECK), (-0.5, eg.WARN)])
def test_line_2_points_vs_parent(d, want):
    res = _vs(_rows(7.5 + d), parent_rows=_rows(7.5), anchor_rows=_rows(7.0))
    assert _line(res, 2)["result"] == want and _line(res, 2)["against"] == "parent"
    assert _line(res, 4)["result"] == eg.OK  # the anchor is lower: no budget spent


@pytest.mark.parametrize("d, want", [(-0.4, eg.OK), (-0.5, eg.CHECK), (-0.6, eg.WARN)])
def test_line_3_relevant_guard_reads_the_relevant_letters_only(d, want):
    rows = _points(_rows(), 7.5 + d, REL)
    rows = _points(rows, 7.5 - d * 10 / 7, NOT_REL)  # the mean of all 17 stays 7.5
    res = _vs(rows, anchor_rows=_rows(7.0))
    assert _line(res, 3)["result"] == want and "over 10 ads" in _line(res, 3)["value"]
    assert _line(res, 2)["result"] == eg.OK


@pytest.mark.parametrize("d, want", [(-0.25, eg.OK), (-0.4, eg.CHECK), (-0.41, eg.WARN)])
def test_line_4_quality_budget_vs_anchor(d, want):
    res = _vs(_rows(7.5 + d), parent_rows=_rows(7.5 + d), anchor_rows=_rows(7.5))
    assert _line(res, 4)["result"] == want and _line(res, 4)["against"] == "anchor"
    assert _line(res, 2)["result"] == eg.OK  # no change against the parent


@pytest.mark.parametrize("line, metric, name, ok, check, warn", [
    (5, "untrue", "untrue, points lost / letter", 0.25, 0.5, 0.51),
    (6, "missed_row", "missed rows, points lost / letter", 0.25, 0.5, 0.51),
    (7, "mix_up", "mix-up, points lost / letter", 0.15, 0.3, 0.31),
    (7, "weak_example", "weak example, points lost / letter", 0.15, 0.3, 0.31),
    (7, "no_personal_reason", "no personal reason, points lost / letter", 0.15, 0.3, 0.31),
])
def test_lines_5_to_7_points_lost_per_letter_vs_anchor(line, metric, name, ok, check, warn):
    for d, want in ((ok, eg.OK), (check, eg.CHECK), (warn, eg.WARN)):
        rows = _rows()
        _put(rows[0], metric, low=d * 17 / lp.VALUES[metric][0])  # +d points lost per letter on average
        res = _vs(rows)
        got = _line(res, line, name)
        assert got["result"] == want, (d, got)
        assert got["value"].startswith(f"{d:+.2f}")


def test_line_6_must_cover_misses_vs_anchor_plus_two():
    anchor = _put(_rows()[0], "missed_row", high=2)
    for extra, want in ((2, eg.OK), (2.5, eg.WARN)):
        rows = _rows()
        _put(rows[0], "missed_row", high=2 + extra)
        res = _vs(rows, anchor_rows=[anchor] + _rows()[1:])
        assert _line(res, 6, "must-cover misses, total")["result"] == want


def test_anchor_lines_also_show_the_parents_difference():
    rows = _put(_rows()[0], "untrue", low=1)
    res = _vs([rows] + _rows()[1:], parent_rows=[_put(_rows()[0], "untrue", low=2)] + _rows()[1:])
    assert _line(res, 5)["value"] == f"{1 / 17:+.2f} over 17 ads (vs parent {-1 / 17:+.2f})"


def test_lines_1_8_9_are_the_floors():
    rows = _put(_rows()[0], "untrue", high=1)
    res = _vs([rows] + _field(_rows()[1:], "clean", False, range(3)))
    assert _line(res, 1)["result"] == eg.BELOW and _line(res, 1)["value"] == "F1 BELOW"
    assert _line(res, 9)["result"] == eg.BELOW and _line(res, 9)["value"] == "F13 OK, F15 BELOW"
    assert _line(res, 8)["result"] == eg.OK
    # a floor is reported once, as a floor, not again as a change warning (line 10: same cost as the parent)
    assert eg.result_line(res) == "Result: **below 2 floors: F1, F15**. Change warnings: WARN on line 10."


def test_line_0_flags_a_run_that_is_not_a_result():
    assert _line(_vs(_rows()), 0)["result"] == eg.OK
    short = _vs(_rows()[:16])
    assert _line(short, 0)["result"] == eg.WARN and "c2 has 16 letters, not 17" in _line(short, 0)["value"]
    unjudged = _vs(_rows()[:16] + [_row("ad-17", None)])
    assert "c2 has 1 letter(s) not judged" in _line(unjudged, 0)["value"]
    other_key = copy.deepcopy(GATE)
    other_key["unit"]["answer_key_sha"] = "0" * 64
    res = _gate(_rows(), [ANCHOR], parent="c0", gate=other_key)
    assert "the answer keys differ from the gate's" in _line(res, 0)["value"]


@pytest.mark.parametrize("seconds, think, want", [(80.0, 7000, eg.OK), (100.0, 5000, eg.OK), (100.0, 7000, eg.WARN)])
def test_line_10_cheaper_or_faster_than_the_parent(seconds, think, want):
    rows = [_row(k, seconds=seconds - i * 0.5 * (seconds < 100), think=think) for i, k in enumerate(KEYS)]
    res = _vs(rows)
    assert _line(res, 10)["result"] == want and _line(res, 10)["against"] == "parent"


def test_upper90_bound():
    assert eg.upper90([1.0]) is None
    d = [-0.1, -0.2, -0.3, 0.0]  # mean -0.15, sd 0.1291, t(3) 1.638
    assert eg.upper90(d) == pytest.approx(-0.15 + 1.638 * 0.129099 / 2, abs=1e-5)


def test_no_parent_and_no_anchor_are_said_not_guessed():
    gate = copy.deepcopy(GATE)
    gate["anchor"] = "c9"
    res = _gate(_rows(), [], gate=gate)
    assert _line(res, 2)["result"] is None and _line(res, 2)["value"] == "no parent"
    assert _line(res, 5)["result"] is None and _line(res, 5)["value"] == "no anchor"
    assert "Anchor: c9 (not found)" in "\n".join(eg.render_scorecard(res))


def test_a_parent_that_is_not_comparable_is_said():
    old = _cp("c0", _rows())
    old["comparable"] = {k: v for k, v in old["comparable"].items() if k not in ec.FINGERPRINT_KEYS}
    for r in old["letters"]:
        for k in ec.LETTER_FINGERPRINT_KEYS:
            r.pop(k)
    res = _gate(_rows(), [old], parent="c0")
    assert _line(res, 2)["result"] is None and _line(res, 2)["value"].startswith("not comparable: c0 has no fingerprint")


# ---------------------------------------------------------------------------
# Two writer draws pooled (a CHECK's extra draw: an A/A repeat with another run)
# ---------------------------------------------------------------------------
def _draws():
    d1 = _put(_rows()[0], "missed_row", low=23)  # alone: below F7
    d2 = _put(_rows()[0], "missed_row", low=20)
    c1 = _cp("c1", [d1] + _rows()[1:], parent="c0", run="arm-a")
    c2 = _cp("c2", [d2] + _rows(7.0)[1:], aa_of="c1", parent="c1", kept=False, run="arm-a-again")
    return c1, c2


def test_two_draws_are_pooled_for_floors_and_lines():
    c1, c2 = _draws()
    alone = eg.evaluate([ANCHOR, c1], GATE, c1, ANCHOR, PRICES)
    assert alone["floors_below"] == ["F7"] and alone["subject"] == ["c1"]
    cps = [ANCHOR, c1, c2]
    for subject in (c1, c2):  # either draw names the same pool
        res = eg.evaluate(cps, GATE, subject, ANCHOR, PRICES)
        assert res["subject"] == ["c1", "c2"]
        assert res["values"]["missed_row.low"] == pytest.approx(21.5)  # the mean of 23 and 20
        assert res["values"]["points.mean"] == pytest.approx((7.5 + (7.5 + 16 * 7.0) / 17) / 2)
        assert res["floors_below"] == []
    # lines pair each ad's mean over the draws: ad-01 misses 21.5 low rows against the anchor's 0
    res = eg.evaluate(cps, GATE, c1, ANCHOR, PRICES)
    assert _line(res, 6)["value"].startswith(f"{21.5 * 0.75 / 17:+.2f}")
    assert _line(res, 2)["value"].startswith(f"{-0.5 * 16 / 2 / 17:+.2f}")
    card = "\n".join(eg.render_scorecard(res))
    assert "Checkpoint: **c1 + c2** (2 writer draws pooled)" in card and "draws are pooled" in card


def test_a_repeat_is_compared_with_the_pools_parent_not_with_itself():
    c1, c2 = _draws()  # c2 repeats c1, so c2's own parent is c1; the pool's parent is c0
    res = eg.evaluate([ANCHOR, c1, c2], GATE, c2, c1, PRICES)
    assert res["subject"] == ["c1", "c2"] and res["parent"] == ["c0"]
    assert _line(res, 2)["value"].startswith(f"{-0.5 * 16 / 2 / 17:+.2f}")


def test_a_pooled_parent_shrinks_the_comparison():
    c1, c2 = _draws()
    sub = _cp("c3", _rows(7.25), parent="c1")
    res = eg.evaluate([ANCHOR, c1, c2, sub], GATE, sub, c1, PRICES)
    assert res["parent"] == ["c1", "c2"]
    parent_mean = (7.5 + (7.5 + 16 * 7.0) / 17) / 2
    assert _line(res, 2)["value"].startswith(f"{7.25 - parent_mean:+.2f}")


def test_a_judge_only_or_replaced_repeat_is_not_another_draw():
    c1, _ = _draws()
    judge_only = _cp("c2", _rows(), aa_of="c1", parent="c1", kept=False, run="arm-a")  # same run
    assert eg.draws([ANCHOR, c1, judge_only], c1) == [c1]
    _, c2 = _draws()
    fix = _cp("c3", _rows(), parent="c1")
    fix["replaces"] = "c2"
    assert eg.draws([ANCHOR, c1, c2, fix], c1) == [c1]


# ---------------------------------------------------------------------------
# Grader A only: said on the scorecard, never recorded as floors
# ---------------------------------------------------------------------------
def test_grader_a_only_is_said_and_no_floors_are_recorded():
    rows = _rows(shape="A")
    _put(rows[0], "untrue", high=1)
    res = _gate(rows, [ANCHOR], parent="c0")
    assert res["unit"] == ["c1 was judged by grader A only on 17 of 17 letters"]
    assert res["floors_below"] is None and res["below"] == ["F1"]  # shown, not recorded
    assert _line(res, 0)["result"] == eg.WARN
    card = "\n".join(eg.render_scorecard(res))
    assert "**Not the gate's unit:** c1 was judged by grader A only" in card
    assert "Result: **not a gate result: c1 was judged by grader A only" in card


def test_a_panel_scored_checkpoint_is_not_the_gates_unit():
    res = _gate(_rows(), [ANCHOR], parent="c0") | {}
    assert res["unit"] == []
    panel = _cp("c1", _rows(), parent="c0", estimator="panel")
    res = eg.evaluate([ANCHOR, panel], GATE, panel, ANCHOR, PRICES)
    assert res["floors_below"] is None and "c1 is scored panel, not the A/B mean" in res["unit"]


# ---------------------------------------------------------------------------
# The record: gate + floors_below, an optional pair in the allowlist; history shows it
# ---------------------------------------------------------------------------
def test_gate_keys_are_pinned_and_optional_together():
    assert ec.GATE_KEYS == ("gate", "floors_below")
    cp = _cp("c1", _rows(), parent="c0")
    ec.check_allowlist(cp | {"gate": "v1", "floors_below": ["F7", "F10"]})
    ec.check_allowlist(cp | {"gate": "v1", "floors_below": []})
    ec.check_allowlist(cp | {"gate": "v1", "floors_below": None})
    for bad in ({"gate": "v1"}, {"floors_below": []}, {"gate": "v1", "floors_below": "F7"},
                {"gate": "v1", "floors_below": ["F7 missed rows"]}, {"gate": "gate one", "floors_below": []}):
        with pytest.raises(ec.CheckpointError, match="privacy guard"):
            ec.check_allowlist(cp | bad)
    with pytest.raises(ec.CheckpointError, match="missing key"):
        ec.check_allowlist({k: v for k, v in cp.items() if k != "note"})


def test_history_shows_the_recorded_floors_and_a_pooled_repeats():
    c1, c2 = _draws()
    assert "Floors" not in ec.render_history([ANCHOR, c1], PRICES)  # nothing gated yet: the report as before
    c1 = c1 | {"gate": "v1", "floors_below": ["F7"]}
    md = ec.render_history([ANCHOR, c1], PRICES)
    assert "| Seconds / letter | Missed rows / letter | Untrue / letter | Floors |" in md
    assert "| **below F7** (gate v1) |" in md and md.count("| — |") >= 1  # c0 was never gated
    c2 = c2 | {"gate": "v1", "floors_below": []}
    assert "| all met (gate v1, pooled with c2) |" in ec.render_history([ANCHOR, c1, c2], PRICES)
    dropped = _cp("c3", _rows(), parent="c1", kept=False) | {"gate": "v1", "floors_below": None}
    hist = ec.render_history([ANCHOR, c1, c2, dropped], PRICES)
    assert "| not gated (not the A/B mean) (gate v1) |" in hist


# ---------------------------------------------------------------------------
# The commands: a checkpoint below a floor still saves and can be kept
# ---------------------------------------------------------------------------
RUN = "dev-gate-fake"
FAKE_KEYS = ("acme-dev", "logico-ops", "initech-data")
VERSION = {"backend": "claude-cli", "model": "claude-opus-5-5", "effort": "high", "cli_version": "2.1.317",
           "standard_sha256": "a" * 64, "instructions_sha256": "b" * 64, "examples_sha256": "c" * 64}


def _judge_file(issues_by_key):
    """A fingerprinted judging (both graders agree) of the fake run."""
    out = {}
    for key, issues in issues_by_key.items():
        pts = lp.score(issues)
        out[key] = {"key": key, "run": RUN, "points": pts, "by_metric": lp.by_metric(issues), "issues": issues,
                    "missed_rows": [], "words": 300, "stock_hits": 5, "checklist": {}, "judge": [dict(VERSION)],
                    "panel_shape": "AB", "packet_sha": "e" * 64, "key_sha": KEY_SHA, "key_current": True,
                    "points_by_grader": {"A": pts, "B": pts}, "issues_by_grader": {"A": issues, "B": issues},
                    "checklist_by_grader": {"A": {}, "B": {}}}
    return out


@pytest.fixture()
def v2(tmp_path, monkeypatch):
    runs, results = tmp_path / "runs", tmp_path / "results"
    (runs / RUN).mkdir(parents=True)
    results.mkdir()
    meta = {"run_id": RUN, "engine": "agent", "strong_model": "gemini-pro", "split": "dev",
            "results": [{"key": k, "letter_run_id": None, "drafts": 1, "status": "done", "clean": True,
                         "seconds": 100.0} for k in FAKE_KEYS]}
    (runs / RUN / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    untrue_high = [{"metric": "untrue", "level": "high"}]  # both graders: below F1
    judged = _judge_file({"acme-dev": untrue_high, "logico-ops": [], "initech-data": []})
    for tag in ("g1", "g2"):
        (runs / RUN / f"judge-{tag}.json").write_text(json.dumps(judged), encoding="utf-8")
    (results / "judge-v1.json").write_text(json.dumps({"name": "v1", "version": VERSION}), encoding="utf-8")
    (results / "gate-v1.json").write_text((RESULTS / "gate-v1.json").read_text(encoding="utf-8"), encoding="utf-8")
    for name, value in (("RUNS_DIR", runs), ("RESULTS_DIR", results), ("FROZEN_DIR", tmp_path),
                        ("EVAL_DB", tmp_path / "eval.db")):
        monkeypatch.setattr(lab, name, value)
    monkeypatch.setattr(lab, "_v2_ads", lambda: {k: {"side": "dev", "relevant": True} for k in FAKE_KEYS})
    monkeypatch.setattr(lab, "_prices", lambda: PRICES)
    monkeypatch.setattr(lab, "_current_key_sha", lambda keys: {})
    return tmp_path


def _cmd(*argv):
    args = lab.build_parser().parse_args([*argv, "--set", "v2"])
    return args.fn(args)


def test_a_checkpoint_below_a_floor_still_saves_and_is_kept(v2, capsys):
    assert _cmd("checkpoint", RUN, "--judge", "g1", "--experiment", "E9", "--kept", "--estimator", "ab-mean",
                "--gate", "v1", "--note", "kept below F1 on purpose (test)") == 0
    out = capsys.readouterr().out
    assert "Appended c0" in out and "gate v1: below F1" in out and "saved all the same" in out
    assert "Result: below 1 floor: F1" in out and "Refused" not in out
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert cp["kept"] is True and cp["gate"] == "v1" and cp["floors_below"] == ["F1"]
    # the next checkpoint takes it as its parent: below a floor and kept is still what is in use
    assert _cmd("checkpoint", RUN, "--judge", "g2", "--experiment", "E10", "--not-kept", "--estimator", "ab-mean",
                "--gate", "v1") == 0
    second = ec.load(v2 / "results" / "checkpoints.jsonl")[1]
    assert second["parent"] == "c0" and second["floors_below"] == ["F1"]
    capsys.readouterr()
    assert _cmd("compare", "c1", "--gate", "v1") == 0
    out = capsys.readouterr().out
    assert "8. Quality gate v1" in out and "F1" in out and "**" not in out  # terminal text
    md = (v2 / "results" / "compare-c0-c1.md").read_text(encoding="utf-8")
    assert "## 8. Quality gate v1" in md and "| F1 | Serious untrue claims (untrue high) | 1 | 0 | **BELOW** |" in md
    assert _cmd("history") == 0
    hist = (v2 / "results" / "history.md").read_text(encoding="utf-8")
    assert "| **below F1** (gate v1) |" in hist


def test_checkpoint_without_gate_records_no_gate_keys(v2, capsys):
    assert _cmd("checkpoint", RUN, "--judge", "g1", "--experiment", "E9", "--kept", "--estimator", "ab-mean") == 0
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert "gate" not in cp and "floors_below" not in cp and set(cp) == set(ec.TOP_KEYS)


def test_an_unknown_gate_writes_nothing(v2, capsys):
    assert _cmd("checkpoint", RUN, "--judge", "g1", "--experiment", "E9", "--kept", "--estimator", "ab-mean",
                "--gate", "v7") == 1
    assert "Nothing written: no gate file gate-v7.json" in capsys.readouterr().out
    assert not (v2 / "results" / "checkpoints.jsonl").exists()


def test_a_measure_checkpoint_is_not_gated(v2, capsys):
    assert _cmd("checkpoint", "--measure", "--value", "g=1", "--experiment", "E1", "--kept", "--gate", "v1") == 0
    assert "a measure checkpoint is not gated" in capsys.readouterr().out
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert "gate" not in cp
