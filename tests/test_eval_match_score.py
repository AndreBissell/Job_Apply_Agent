"""scripts/eval_match_score.py and `letter_lab.py match-score` (docs/missed-req-optimise-plan.md
step 1, E1). Fake answer keys and fake statuses only: no DB, no LLM, no real ad."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_match_score as ems  # noqa: E402


def _row(rid, status, importance="important", role="mention"):
    return {"id": rid, "text": "Acme thing", "status": status, "importance": importance, "letter_role": role}


KEY = {"key": "seek-1", "requirements": [
    _row("R1", "supported", "essential", "headline"),   # missable
    _row("R2", "partial"),                              # missable
    _row("R3", "partial", "nice_to_have"),              # backed, not missable
    _row("R4", "supported", role="implied"),            # backed, not missable
    _row("R5", "gap"),
    _row("R6", "gap", "essential", "headline"),
    _row("R7", "supported", "essential", "not_for_letter"),  # eligibility: left out
    _row("R8", "supported"),                            # the key split R8 into R8 + R8b
    _row("R8b", "partial"),
]}


def test_score_ad_counts_each_measure_and_keeps_split_and_eligibility_rows_apart():
    got = {"R1": "gap", "R2": "gap", "R3": "gap", "R4": "partial", "R5": "partial", "R6": "supported",
           "R7": "gap", "R8": "gap", "R9": "supported"}
    a = ems.score_ad(KEY, got)
    assert (a["U"], a["U_rows"]) == (3, ["R1", "R2", "R3"])
    assert (a["U_m"], a["U_m_rows"]) == (2, ["R1", "R2"])  # R3 is nice-to-have: the judge can't charge it
    assert (a["G"], a["G_rows"]) == (2, ["R5", "R6"])
    assert a["S"] == 0 and a["rows"] == 6  # R7 (eligibility) and R8 / R8b (split) not joined
    assert a["split"] == ["R8", "R8b"] and a["extra"] == ["R9"] and a["unjoined"] == []


def test_score_ad_same_status_and_rows_the_tool_did_not_return():
    got = {"R1": "supported", "R2": "partial", "R3": "supported", "R5": "gap"}
    a = ems.score_ad(KEY, got)
    assert (a["S"], a["G"], a["U"], a["U_m"]) == (3, 0, 0, 0)  # R3 supported vs partial: not the same, not U or G
    assert a["unjoined"] == ["R4", "R6"] and a["rows"] == 4


def test_totals_and_arms():
    ad = {m: 1 for m in ems.MEASURES} | {"rows": 5}
    assert ems.totals({"a": ad, "b": ad}) == {"G": 2, "U": 2, "U_m": 2, "S": 2, "rows": 10}
    runs = [{"variant": "control", "totals": {"G": 4, "U": 9, "U_m": 6, "S": 100}, "cost_usd": 0.20},
            {"variant": "control", "totals": {"G": 6, "U": 7, "U_m": 4, "S": 98}, "cost_usd": 0.22},
            {"variant": "explain", "totals": {"G": 5, "U": 3, "U_m": 1, "S": 104}, "cost_usd": 0.30}]
    arms = ems.arms(runs)
    assert arms["control"]["mean"] == {"G": 5, "U": 8, "U_m": 5, "S": 99}
    assert arms["control"]["spread"] == {"G": 2, "U": 2, "U_m": 2, "S": 2}
    assert arms["control"]["cost_usd"] == pytest.approx(0.21) and arms["explain"]["runs"] == 1


def _arm(G, U_m, S, spread_G=0, spread_U_m=0):
    return {"mean": {"G": G, "U": U_m, "U_m": U_m, "S": S},
            "spread": {"G": spread_G, "U": spread_U_m, "U_m": spread_U_m, "S": 0}}


@pytest.mark.parametrize("arm,expect,why", [
    (_arm(G=6, U_m=3, S=100), True, "U_m 2 below, G 1 above, gain 2 >= 2 x spread 1"),
    (_arm(G=7, U_m=3, S=100), False, "G 2 above control"),
    (_arm(G=5, U_m=4, S=100), False, "U_m only 1 below"),
    (_arm(G=5, U_m=3, S=99), False, "S below control"),
    (_arm(G=1, U_m=6, S=100), True, "G-route: G 4 below, U_m 1 above, gain 4 >= 2 x spread 0"),
    (_arm(G=1, U_m=7, S=100), False, "G-route: U_m 2 above"),
])
def test_e1_verdict_follows_the_plans_pass_rule(arm, expect, why):
    control = _arm(G=5, U_m=5, S=100, spread_U_m=1)
    assert ems.e1_verdict(arm, control)["pass"] is expect, why


def test_e1_gain_must_be_twice_controls_own_run_gap():
    control = _arm(G=5, U_m=5, S=100, spread_U_m=2)  # control's two runs were 2 apart: a gain of 3 is noise
    v = ems.e1_verdict(_arm(G=5, U_m=2, S=100), control)
    assert v["routes"]["U"] == {"holds": True, "gain": 3, "need": 4} and v["pass"] is False


def test_e1_u_route_is_closed_when_controls_u_m_is_under_2():
    control = _arm(G=8, U_m=1.5, S=100)
    v = ems.e1_verdict(_arm(G=8, U_m=0, S=100), control)
    assert not v["u_route_open"] and "U" not in v["routes"] and v["pass"] is False
    assert ems.e1_verdict(_arm(G=4, U_m=1, S=100), control)["pass"] is True  # the G-route still can


# ---------------------------------------------------------------------------
# letter_lab.py match-score: the parts that run without a model
# ---------------------------------------------------------------------------
def _lab():
    """Import letter_lab by path, then undo its env and sys.path edits (as test_letter_lab_sets does)."""
    import importlib.util
    import os
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("letter_lab_match_score_under_test",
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


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(_LAB, "RESULTS_DIR", tmp_path)
    return _LAB


def _args(**kw):
    import argparse
    base = dict(set="v2", label=None, only=None, split=None, compare=None)
    return argparse.Namespace(**(base | kw))


@pytest.mark.parametrize("kw,msg", [
    (dict(set="v1", label="x", split="dev"), "needs --set v2"),
    (dict(split="dev"), "Give --label"),
    (dict(label="x"), "needs --split dev"),
    (dict(label="x", split="test"), "test split stays closed"),
])
def test_match_score_refuses_before_any_work(lab, capsys, kw, msg):
    assert lab.cmd_match_score(_args(**kw)) == 1
    assert msg in capsys.readouterr().out


def test_match_score_compare_prints_arms_and_the_verdict(lab, capsys):
    out = lab.RESULTS_DIR / "match-score"
    out.mkdir()
    runs = {"c1": ("control", 5, 6), "c2": ("control", 5, 4), "e1": ("explain", 5, 1), "e2": ("explain", 6, 1)}
    for tag, (variant, g, um) in runs.items():
        (out / f"{tag}.json").write_text(json.dumps(
            {"variant": variant, "cost_usd": 0.2, "totals": {"G": g, "U": um, "U_m": um, "S": 100}}))
    assert lab.cmd_match_score(_args(compare=list(runs))) == 0
    text = capsys.readouterr().out
    assert "control" in text and "explain: PASS" in text
    assert lab.cmd_match_score(_args(compare=["c1", "nope"])) == 1
