"""scripts/eval_checkpoints.py: experiment checkpoints and their comparison
(docs/experiment-checkpoints-plan.md §7). Fixtures only: fake ads (Acme, LogiCo, Initech), a fake
candidate (Liam Chen), no real run, no DB, no LLM and no judge."""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import eval_checkpoints as ec  # noqa: E402
import letter_points as lp  # noqa: E402

# Planted in every text field a run or judge record holds; it must never reach a checkpoint.
MARKER = "ZZSECRETZZ"
VERSION = {"backend": "claude-cli", "model": "claude-opus-5-5", "effort": "high", "cli_version": "2.1.317",
           "standard_sha256": "a" * 64, "instructions_sha256": "b" * 64, "examples_sha256": "c" * 64}
FROZEN = {"name": "v1", "frozen": "2026-11-05", "version": VERSION, "note": "fixture"}
PRICES = {"gemini-pro": (2.0, 12.0, 0.2), "gemini-flash": (0.75, 3.75, 0.075)}
THINKING = {"strong": "high", "mid": "medium", "small": "low"}
SHA = "d" * 64
RUN = "dev-fake-v1"
KEYS = ("acme-dev", "logico-ops", "initech-data")
ADS = {"acme-dev": {"side": "dev", "relevant": True}, "logico-ops": {"side": "dev", "relevant": False},
       "initech-data": {"side": "dev", "relevant": None}}


def _result(key, run_id, **kw):
    return {"key": key, "title": f"{MARKER} Senior Title", "company": f"{MARKER} Acme Pty Ltd", "score": 88,
            "seconds": 100.0, "calls": 5, "cost_usd": 0.2, "input_tokens": 10, "output_tokens": 5,
            "letter_run_id": run_id, "drafts": 1, "final_version": 1, "status": "done", "clean": True,
            "open_issues": [f"{MARKER} open issue"], "stop_reason": f"{MARKER} stop", "steps": [], **kw}


def _run(results=None, **kw):
    return {"run_id": RUN, "engine": "agent", "strong_model": "gemini-pro", "split": "dev",
            "created_at": "2026-10-26T17:29:41",
            "results": results or [_result(k, 100 + i) for i, k in enumerate(KEYS)], **kw}


def _issues(*pairs):
    """('generic', 'high'), ... -> letter_points issues, each quoting the planted marker."""
    return [{"metric": m, "level": lv, "quote": f"{MARKER} quote", "row": "R3" if m == "missed_row" else None}
            for m, lv in pairs]


def _rec(key, issues, *, missed=(), checklist=None, words=300, stock=5, judge=None, run=RUN, points=None):
    return {
        "key": key, "run": run, "job": "7", "letter": "L1234",
        "points": lp.score(issues) if points is None else points, "by_metric": lp.by_metric(issues),
        "issues": issues, "missed_rows": list(missed), "untrue": "N", "words": words, "stock_hits": stock,
        "checklist": checklist or {"D2a": "Y", "D4b": "N"},
        "judge": [judge or dict(VERSION)],
        "note": f"{MARKER} judge note", "problems": {"generic": {"level": "high", "quote": MARKER, "why": MARKER}},
        "claims": [{"quote": MARKER, "why": MARKER, "label": "supported"}],
        "quote_problems": [MARKER], "checklist_doubts": [MARKER], "adjudicated": [MARKER],
        "requirements": [{"id": "R3", "quote": MARKER, "reason": MARKER}],
        "counts": {"supported": 3}, "letter_text": f"Dear Acme, I am Liam Chen. {MARKER}",
    }


def _judging(issues_by_key=None, **kw):
    issues_by_key = issues_by_key or {
        "acme-dev": _issues(("generic", "high")),
        "logico-ops": _issues(("missed_row", "high"), ("missed_row", "low"), ("stock_phrasing", "low")),
        "initech-data": _issues(),
    }
    out = {}
    for key, issues in issues_by_key.items():
        missed = ["R3", "R10"] if any(i["metric"] == "missed_row" for i in issues) else []
        out[key] = _rec(key, issues, missed=missed, **kw)
    return out


def _usage():
    rows = []
    for i, _ in enumerate(KEYS):
        rid = 100 + i
        rows += [
            {"run_id": rid, "task": "generate_letter", "tier": "strong", "model": "gemini-pro", "input_tokens": 6000,
             "cached_tokens": 1000, "output_tokens": 1000, "thinking_tokens": 7000, "cost_usd": 0.1062,
             "duration_ms": 90000},
            {"run_id": rid, "task": "check_claims", "tier": "mid", "model": "gemini-flash", "input_tokens": 4000,
             "cached_tokens": 0, "output_tokens": 1500, "thinking_tokens": 2500, "cost_usd": 0.018,
             "duration_ms": 40000},
            {"run_id": rid, "task": "check_claims", "tier": "mid", "model": "gemini-flash", "input_tokens": 4000,
             "cached_tokens": 0, "output_tokens": 1500, "thinking_tokens": 2500, "cost_usd": 0.018,
             "duration_ms": 40000},
        ]
    rows.append({"run_id": 999, "task": "generate_letter", "tier": "strong", "model": "gemini-other",
                 "input_tokens": 1, "cached_tokens": 0, "output_tokens": 1, "thinking_tokens": 0, "cost_usd": 9.0,
                 "duration_ms": 1})  # another run's letter: never counted
    return rows


def _build(existing=(), judgings=None, run_meta=None, ads=ADS, **kw):
    args = dict(run_meta=run_meta or _run(), judgings=judgings or [[("v1-dev", _judging())]],
                frozen_judge=FROZEN, usage=_usage(), ads=ads, scorer_sha256=SHA, prices=PRICES,
                thinking=THINKING, commit="abc1234", set_name="v2", experiment="baseline", kept=True,
                created="2026-11-25T10:00:00")
    args.update(kw)
    return ec.build_letters_checkpoint(list(existing), **args)


def _row(cp, key):
    return next(r for r in cp["letters"] if r["key"] == key)


# ---------------------------------------------------------------------------
# Privacy (plan §7): the marker never reaches a checkpoint; every key is in the allowlist
# ---------------------------------------------------------------------------
def test_planted_marker_reaches_no_field_of_the_written_line(tmp_path):
    cp = _build(judgings=[[("v1-dev", _judging())], [("v1-dev-b", _judging())]], note="baseline",
                rule="", verdict="none")
    path = tmp_path / "checkpoints.jsonl"
    ec.append(path, cp)
    raw = path.read_text(encoding="utf-8")
    assert MARKER not in raw
    assert "Liam" not in raw and "Acme Pty" not in raw and "Senior Title" not in raw
    line = json.loads(raw)
    assert set(line) == set(ec.TOP_KEYS)
    assert set(line["comparable"]) <= set(ec.COMPARABLE_KEYS)
    assert set(line["settings"]) <= set(ec.SETTINGS_KEYS)
    assert set(line["totals"]) <= set(ec.TOTALS_KEYS)
    for row in line["letters"]:
        assert set(row) == set(ec.LETTER_KEYS)
        for t in row["by_task"].values():
            assert set(t) == set(ec.TASK_KEYS)
        for p in row["problems"].values():
            assert set(p) == set(ec.PROBLEM_KEYS)


def test_allowlist_is_pinned():
    """A new field is added on purpose, with this test, never by copying a record."""
    assert ec.TOP_KEYS == ("id", "created", "kind", "experiment", "note", "parent", "kept", "verdict", "rule",
                           "aa_of", "replaces", "comparable", "settings", "totals", "letters", "measures")
    assert ec.LETTER_KEYS == ("key", "relevant", "status", "clean", "drafts", "seconds", "cost_usd", "by_task",
                              "words", "stock_hits", "points", "points_each", "problems", "missed_row_ids",
                              "checklist")
    assert ec.COMPARABLE_KEYS == ("set", "split", "judge", "scorer_sha256", "judgings")
    assert ec.SETTINGS_KEYS == ("run", "judge_tags", "judge_backends", "commit", "engine", "models", "thinking",
                                "prices_seen", "given_by_hand",  # given_by_hand: D13, added on purpose in step 2
                                "rejudged",  # rejudged: judge-noise plan step 6, added on purpose
                                "service_tier")  # service_tier: docs/flex-paygo-plan.md step 3, added on purpose
    assert ec.REJUDGED_KEYS == ("key", "stale", "by")
    assert ec.TASK_KEYS == ("model", "calls", "in", "cached", "out", "think", "cost_usd", "ms")
    assert ec.TASK_FLEX_KEYS == ("calls", "in", "cached", "out", "think")  # by_task.<task>.flex: flex-paygo plan
    assert ec.PROBLEM_KEYS == ("n", "low", "high", "lost")


@pytest.mark.parametrize("mutate", [
    lambda cp: cp["letters"][0].update(title="Senior Title"),           # a key outside the allowlist
    lambda cp: cp.update(issues=[]),
    lambda cp: cp["letters"][0].update(status="Dear Acme team, I am"),  # text inside an allowed key
    lambda cp: cp["letters"][0]["checklist"].update(D2a="Y because the letter says"),
    lambda cp: cp["letters"][0]["missed_row_ids"].append("R3 not addressed"),
    lambda cp: cp["letters"][0]["by_task"]["generate_letter"].update(quote="x"),
    lambda cp: cp["settings"].update(engine="the agent, run on Acme"),
    lambda cp: cp["measures"].update({"a b": 1}),
])
def test_privacy_guard_refuses_unknown_keys_and_text_values(mutate):
    cp = _build()
    mutate(cp)
    with pytest.raises(ec.CheckpointError, match="privacy guard"):
        ec.check_allowlist(cp)


def test_privacy_guard_accepts_a_lettered_answer_key_row():
    # The v2 answer key has one lettered row (R1b); eval_noise already allows the form.
    cp = _build()
    cp["letters"][0]["missed_row_ids"] = ["R1", "R1b", "R10"]
    ec.check_allowlist(cp)
    for bad in ("R1bb", "R1B", "Rb", "R1-b"):
        cp["letters"][0]["missed_row_ids"] = [bad]
        with pytest.raises(ec.CheckpointError, match="privacy guard"):
            ec.check_allowlist(cp)


def test_row_ids_sort_by_number_then_letter():
    assert sorted(["R10", "R1b", "R2", "R1"], key=ec._row_num) == ["R1", "R1b", "R2", "R10"]


def test_append_refuses_a_checkpoint_the_guard_refuses(tmp_path):
    cp = _build()
    cp["letters"][0]["company"] = "Acme"
    path = tmp_path / "checkpoints.jsonl"
    with pytest.raises(ec.CheckpointError, match="privacy guard"):
        ec.append(path, cp)
    assert not path.exists()


# ---------------------------------------------------------------------------
# What a letters checkpoint holds (plan §1)
# ---------------------------------------------------------------------------
def test_letter_rows_points_problems_cost_and_settings():
    cp = _build(note="baseline run")
    assert cp["id"] == "c0" and cp["kind"] == "letters" and cp["parent"] is None
    assert cp["comparable"] == {"set": "v2", "split": "dev", "judge": "v1", "scorer_sha256": SHA, "judgings": 1}
    s = cp["settings"]
    assert s["run"] == RUN and s["judge_tags"] == [["v1-dev"]] and s["judge_backends"] == ["claude-cli"]
    assert s["models"] == {"strong": "gemini-pro", "mid": "gemini-flash"}  # gemini-other is another run's
    assert s["thinking"] == THINKING and s["engine"] == "agent" and s["commit"] == "abc1234"
    assert s["prices_seen"] == {"gemini-flash": [0.75, 3.75, 0.075], "gemini-pro": [2.0, 12.0, 0.2]}

    logico = _row(cp, "logico-ops")
    assert logico["points"] == 10 - 1.5 - 0.75 - 0.25 and logico["points_each"] == [logico["points"]]
    assert logico["problems"]["missed_row"] == {"n": 2, "low": 1, "high": 1, "lost": 2.25}
    assert logico["problems"]["stock_phrasing"] == {"n": 1, "low": 1, "high": 0, "lost": 0.25}
    assert logico["problems"]["untrue"] == {"n": 0, "low": 0, "high": 0, "lost": 0.0}
    assert set(logico["problems"]) == set(lp.METRICS)  # zeros included
    assert logico["missed_row_ids"] == ["R3", "R10"]  # by row number, not as text
    assert logico["checklist"] == {"D2a": "Y", "D4b": "N"} and logico["relevant"] is False

    gen = logico["by_task"]["generate_letter"]
    assert gen == {"model": "gemini-pro", "calls": 1, "in": 6000, "cached": 1000, "out": 1000, "think": 7000,
                   "cost_usd": 0.1062, "ms": 90000}
    assert logico["by_task"]["check_claims"]["calls"] == 2
    assert logico["cost_usd"] == pytest.approx(0.1422)
    assert cp["totals"] == {"letters": 3, "cost_usd": pytest.approx(0.4266), "seconds": 300.0,
                            "points_mean": pytest.approx((9.4 + 7.5 + 10.0) / 3, abs=1e-4)}


def test_a_failed_letter_without_a_draft_is_kept_unjudged():
    results = [_result("acme-dev", 100), _result("logico-ops", 101, drafts=0, status="failed", clean=False)]
    j = _judging({"acme-dev": _issues()})
    cp = _build(run_meta=_run(results=results), judgings=[[("v1-dev", j)]])
    failed = _row(cp, "logico-ops")
    assert failed["points"] is None and failed["points_each"] == [] and failed["status"] == "failed"
    assert cp["totals"]["points_mean"] == 10.0


def test_a_letter_with_a_draft_but_no_judging_is_refused():
    j = _judging({"acme-dev": _issues(), "logico-ops": _issues()})
    with pytest.raises(ec.CheckpointError, match="initech-data has a draft but no judging"):
        _build(judgings=[[("v1-dev", j)]])


def test_a_judged_letter_of_another_run_is_refused():
    j = _judging()
    j["acme-dev"]["run"] = "other-run"
    with pytest.raises(ec.CheckpointError, match="letter of run other-run"):
        _build(judgings=[[("v1-dev", j)]])
    j2 = _judging()
    j2["stray-ad"] = _rec("stray-ad", _issues())
    with pytest.raises(ec.CheckpointError, match="stray-ad, which is not a letter"):
        _build(judgings=[[("v1-dev", j2)]])


def test_a_task_with_two_models_in_one_letter_is_refused():
    usage = _usage()
    usage[1]["model"] = "gemini-pro"
    with pytest.raises(ec.CheckpointError, match="two models"):
        _build(usage=usage)


# ---------------------------------------------------------------------------
# Refusals (plan §3.1)
# ---------------------------------------------------------------------------
def test_refuses_a_judge_block_that_differs_from_the_frozen_judge():
    j = _judging(judge=dict(VERSION, cli_version="2.1.999"))
    with pytest.raises(ec.CheckpointError, match="not judged by frozen judge v1: cli_version differ"):
        _build(judgings=[[("v1-dev", j)]])


def test_refuses_overlapping_joined_halves():
    full = _judging()
    a = {k: full[k] for k in ("acme-dev", "logico-ops")}
    b = {k: full[k] for k in ("logico-ops", "initech-data")}
    with pytest.raises(ec.CheckpointError, match="half-a and half-b both cover logico-ops"):
        _build(judgings=[[("half-a", a), ("half-b", b)]])


def test_joined_halves_make_one_judging():
    full = _judging()
    a = {k: full[k] for k in ("acme-dev",)}
    b = {k: full[k] for k in ("logico-ops", "initech-data")}
    cp = _build(judgings=[[("half-a", a), ("half-b", b)]])
    assert cp["comparable"]["judgings"] == 1 and cp["settings"]["judge_tags"] == [["half-a", "half-b"]]
    assert [r["points"] for r in cp["letters"]] == [r["points"] for r in _build()["letters"]]


def _halves():
    """The fixture run made as two parallel halves: acme-dev in one, the other two ads in the other."""
    a = _run([_result("acme-dev", 100)], run_id="half-a", commit="abc1234", thinking=THINKING)
    b = _run([_result("logico-ops", 101), _result("initech-data", 102)], run_id="half-b", commit="abc1234",
             thinking=THINKING, created_at="2026-10-26T17:30:00")
    return a, b


def test_run_halves_join_into_one_run():
    a, b = _halves()
    full = _judging()
    ja = {k: dict(full[k], run="half-a") for k in ("acme-dev",)}
    jb = {k: dict(full[k], run="half-b") for k in ("logico-ops", "initech-data")}
    cp = _build(run_meta=ec.join_run_halves([a, b]), judgings=[[("ja", ja), ("jb", jb)]])
    assert cp["settings"]["run"] == "half-a+half-b"
    assert [r["key"] for r in cp["letters"]] == list(KEYS)
    assert [r["points"] for r in cp["letters"]] == [r["points"] for r in _build()["letters"]]
    assert cp["totals"]["cost_usd"] == _build()["totals"]["cost_usd"]


def test_run_halves_refuse_a_judge_record_of_another_run():
    a, b = _halves()
    j = {k: dict(v, run="other-run") for k, v in _judging().items()}
    with pytest.raises(ec.CheckpointError, match="letter of run other-run, not half-a or half-b"):
        _build(run_meta=ec.join_run_halves([a, b]), judgings=[[("j", j)]])


@pytest.mark.parametrize("field,value", [("commit", "zzz9999"), ("thinking", {"strong": "medium"}),
                                         ("engine", "workflow"), ("split", "test")])
def test_run_halves_must_share_code_and_settings(field, value):
    a, b = _halves()
    b[field] = value
    with pytest.raises(ec.CheckpointError, match=f"differ in {field}"):
        ec.join_run_halves([a, b])


def test_run_halves_mixed_commits_join_and_record_every_commit():
    # --mixed-commits: a half resumed after a later commit still joins, and the joined run names
    # every commit (in order, no repeats), never just one of them.
    a, b = _halves()
    a["commit"] = "abc1234-dirty+def5678-dirty"
    b["commit"] = "abc1234-dirty"
    joined = ec.join_run_halves([a, b], mixed_commits=True)
    assert joined["commit"] == "abc1234-dirty+def5678-dirty"
    assert joined["run_id"] == "half-a+half-b"
    b["commit"] = None  # one half's commit unknown: the whole is unknown
    assert ec.join_run_halves([a, b], mixed_commits=True)["commit"] is None


def test_run_halves_same_commit_unchanged_by_mixed_commits():
    a, b = _halves()
    assert ec.join_run_halves([a, b], mixed_commits=True)["commit"] == "abc1234"


@pytest.mark.parametrize("field,value", [("thinking", {"strong": "medium"}), ("engine", "workflow"),
                                         ("split", "test"), ("service_tier", "flex")])
def test_run_halves_mixed_commits_relaxes_nothing_else(field, value):
    a, b = _halves()
    b["commit"] = "zzz9999"
    b[field] = value
    with pytest.raises(ec.CheckpointError, match=f"differ in {field}"):
        ec.join_run_halves([a, b], mixed_commits=True)


def test_run_halves_must_cover_different_ads():
    a, b = _halves()
    b["results"].append(_result("acme-dev", 103))
    with pytest.raises(ec.CheckpointError, match="both have acme-dev"):
        ec.join_run_halves([a, b])


@pytest.mark.parametrize("which", [0, 1])
def test_refuses_a_points_mismatch_in_any_judging(which):
    judgings = [[("j1", _judging())], [("j2", _judging())]]
    judgings[which][0][1]["logico-ops"]["points"] = 9.99
    with pytest.raises(ec.CheckpointError, match=r"j%d.json's logico-ops: the scorer gives 7.5" % (which + 1)):
        _build(judgings=judgings)


def test_refuses_a_per_metric_mismatch():
    j = _judging()
    j["acme-dev"]["by_metric"]["generic"] = ["low"]
    with pytest.raises(ec.CheckpointError, match="problem levels differ"):
        _build(judgings=[[("v1-dev", j)]])


def test_refuses_the_test_split_without_allow_test():
    with pytest.raises(ec.CheckpointError, match="test split stays closed"):
        _build(run_meta=_run(split="test"))
    ads = dict(ADS, **{"acme-dev": {"side": "test", "relevant": True}})  # an --only run on a test ad
    with pytest.raises(ec.CheckpointError, match="test split stays closed"):
        _build(run_meta=_run(split=None), ads=ads)
    assert _build(run_meta=_run(split="test"), allow_test=True)["comparable"]["split"] == "test"


def test_a_verdict_needs_its_rule():
    with pytest.raises(ec.CheckpointError, match="needs the --rule"):
        _build(verdict="pass")
    assert _build(verdict="fail", rule="missed rows halve")["rule"] == "missed rows halve"
    with pytest.raises(ec.CheckpointError, match="verdict must be"):
        _build(verdict="maybe")


# ---------------------------------------------------------------------------
# Averaged judgings (plan §3.5)
# ---------------------------------------------------------------------------
def test_two_judgings_average_points_and_every_problem_field():
    second = _judging({
        "acme-dev": _issues(),                                          # 10.0 (first: 9.4)
        "logico-ops": _issues(("missed_row", "high"), ("stock_phrasing", "low")),   # 8.25 (first: 7.5)
        "initech-data": _issues(("generic", "low")),                    # 9.7 (first: 10.0)
    })
    second["initech-data"]["checklist"] = {"D2a": "N", "D4b": "N"}
    second["logico-ops"]["missed_rows"] = ["R12"]
    cp = _build(judgings=[[("v1-dev", _judging())], [("again", second)]])
    assert cp["comparable"]["judgings"] == 2 and cp["settings"]["judge_tags"] == [["v1-dev"], ["again"]]
    assert cp["settings"]["judge_backends"] == ["claude-cli", "claude-cli"]
    logico = _row(cp, "logico-ops")
    assert logico["points_each"] == [7.5, 8.25] and logico["points"] == pytest.approx(7.875)
    assert logico["problems"]["missed_row"] == {"n": 1.5, "low": 0.5, "high": 1.0, "lost": 1.875}
    assert logico["missed_row_ids"] == ["R3", "R10", "R12"]  # every id any judging charged
    acme = _row(cp, "acme-dev")
    assert acme["points_each"] == [9.4, 10.0] and acme["problems"]["generic"]["n"] == 0.5
    assert _row(cp, "initech-data")["checklist"] == {"D2a": "mixed", "D4b": "N"}


def test_averaging_refuses_a_letter_missing_from_one_judging():
    second = _judging()
    del second["initech-data"]
    with pytest.raises(ec.CheckpointError, match="initech-data is missing from judging again"):
        _build(judgings=[[("v1-dev", _judging())], [("again", second)]])


def test_averaging_refuses_judgings_of_different_letters():
    second = _judging()
    second["acme-dev"]["words"] = 999
    with pytest.raises(ec.CheckpointError, match="disagree on words"):
        _build(judgings=[[("v1-dev", _judging())], [("again", second)]])


# ---------------------------------------------------------------------------
# Append-only file and the parent rule (plan D1, D5)
# ---------------------------------------------------------------------------
def test_append_only_ids_run_in_order_and_earlier_lines_stay_byte_for_byte(tmp_path):
    path = tmp_path / "v2" / "checkpoints.jsonl"
    ec.append(path, _build(ec.load(path)))
    first = path.read_bytes()
    ec.append(path, _build(ec.load(path), experiment="E1", kept=False))
    ec.append(path, _build(ec.load(path), experiment="baseline", replaces="c0", note="corrected c0"))
    assert path.read_bytes().startswith(first)
    cps = ec.load(path)
    assert [c["id"] for c in cps] == ["c0", "c1", "c2"]
    assert cps[2]["replaces"] == "c0" and cps[1]["replaces"] is None
    assert len(path.read_text(encoding="utf-8").splitlines()) == 3


def test_append_refuses_a_stale_id_and_load_refuses_an_edited_file(tmp_path):
    path = tmp_path / "checkpoints.jsonl"
    stale = _build()
    ec.append(path, _build())
    with pytest.raises(ec.CheckpointError, match="would not be the next id"):
        ec.append(path, stale)
    path.write_text(path.read_text().replace('"id": "c0"', '"id": "c7"'))
    with pytest.raises(ec.CheckpointError, match="the file was edited"):
        ec.load(path)


def test_replaces_must_name_an_existing_checkpoint():
    with pytest.raises(ec.CheckpointError, match="--replaces c4: no such"):
        _build(replaces="c4")


def test_default_parent_is_the_last_kept_checkpoint():
    c0 = _build()
    c1 = _build([c0], experiment="E1", kept=False)
    assert c1["parent"] == "c0"
    c2 = _build([c0, c1], experiment="E2", kept=True)
    assert c2["parent"] == "c0"  # not the failed c1
    c3 = _build([c0, c1, c2], experiment="E3", kept=True)
    assert c3["parent"] == "c2"


def test_an_explicit_parent_that_is_not_kept_is_refused():
    c0 = _build()
    c1 = _build([c0], experiment="E1", kept=False)
    with pytest.raises(ec.CheckpointError, match="--parent c1 is not kept"):
        _build([c0, c1], parent="c1")
    with pytest.raises(ec.CheckpointError, match="--parent c9: no such"):
        _build([c0, c1], parent="c9")
    assert _build([c0, c1], parent="c0")["parent"] == "c0"


def test_an_aa_checkpoints_parent_is_the_one_it_repeats():
    c0 = _build()
    c1 = _build([c0], experiment="E1", kept=True)
    again = [[("v1-dev-again", _judging())]]  # a fresh judging: the same tag again is refused (step 2)
    aa = _build([c0, c1], aa_of="c0", kept=False, judgings=again)
    assert aa["parent"] == "c0" and aa["aa_of"] == "c0"
    with pytest.raises(ec.CheckpointError, match="parent is the one it repeats"):
        _build([c0, c1], aa_of="c0", parent="c1", kept=False, judgings=again)
    # an A/A is never a default parent, even when marked kept
    aa_kept = _build([c0], aa_of="c0", kept=True, judgings=again)
    assert _build([c0, aa_kept], experiment="E2")["parent"] == "c0"


def test_default_parent_is_of_the_same_kind():
    c0 = _build()
    m1 = ec.build_measure_checkpoint([c0], experiment="E1", values={"G": 5}, commit="abc1234", kept=True,
                                     created="2026-11-25T10:00:00")
    assert m1["parent"] is None
    assert _build([c0, m1], experiment="E2")["parent"] == "c0"


# ---------------------------------------------------------------------------
# Measure checkpoints (plan §1)
# ---------------------------------------------------------------------------
def test_measure_checkpoint_holds_only_its_named_numbers(tmp_path):
    values = ec.parse_values(["G=5", "U=2", "cost_usd=1.31"])
    cp = ec.build_measure_checkpoint([], experiment="E1", values=values, commit="abc1234", kept=False,
                                     verdict="fail", rule="G at most 2", note="arm B",
                                     created="2026-11-25T10:00:00")
    assert cp["kind"] == "measure" and cp["letters"] == [] and cp["measures"] == {"G": 5.0, "U": 2.0,
                                                                                  "cost_usd": 1.31}
    ec.append(tmp_path / "c.jsonl", cp)
    with pytest.raises(ec.CheckpointError, match="NAME=NUMBER"):
        ec.parse_values(["G5"])
    with pytest.raises(ec.CheckpointError, match="not a number"):
        ec.parse_values(["G=five"])
    with pytest.raises(ec.CheckpointError, match="at least one --value"):
        ec.build_measure_checkpoint([], experiment="E1", values={}, commit="x", kept=False)


def test_build_does_not_touch_its_inputs():
    judgings = [[("v1-dev", _judging())]]
    run_meta = _run()
    before = copy.deepcopy((judgings, run_meta))
    _build(judgings=judgings, run_meta=run_meta)
    assert (judgings, run_meta) == before


# ---------------------------------------------------------------------------
# Run settings given by hand (plan D13)
# ---------------------------------------------------------------------------
def test_given_by_hand_is_recorded_and_checked():
    cp = _build(given_by_hand=["thinking", "commit"])
    assert cp["settings"]["given_by_hand"] == ["commit", "thinking"]  # fixed order
    assert _build()["settings"]["given_by_hand"] == []
    with pytest.raises(ec.CheckpointError, match="not settings that can be typed in"):
        _build(given_by_hand=["models"])
    cp["settings"]["given_by_hand"] = ["typed by Liam"]
    with pytest.raises(ec.CheckpointError, match="privacy guard: settings.given_by_hand"):
        ec.check_allowlist(cp)


def test_unknown_commit_and_thinking_stay_unknown():
    cp = _build(commit=None, thinking={})
    assert cp["settings"]["commit"] is None and cp["settings"]["thinking"] == {}


# ---------------------------------------------------------------------------
# A/A checkpoints (plan §3.3, D14)
# ---------------------------------------------------------------------------
def test_an_aa_must_be_comparable_with_what_it_repeats():
    c0 = _build()
    with pytest.raises(ec.CheckpointError, match="comparable.scorer_sha256"):
        _build([c0], aa_of="c0", kept=False, scorer_sha256="e" * 64, judgings=[[("again", _judging())]])


def test_a_judge_only_aa_needs_a_fresh_judging():
    c0 = _build()
    with pytest.raises(ec.CheckpointError, match=r"needs a fresh judging; \['v1-dev'\]"):
        _build([c0], aa_of="c0", kept=False)
    # a writer + judge A/A (another run) may reuse a tag name: its letters are new
    other = _run(run_id="dev-fake-v2")
    j = _judging(run="dev-fake-v2")
    assert _build([c0], aa_of="c0", kept=False, run_meta=other, judgings=[[("v1-dev", j)]])["aa_of"] == "c0"


# ---------------------------------------------------------------------------
# Hand-made checkpoints for pairing and stats: allowlisted rows with chosen numbers
# ---------------------------------------------------------------------------
def _problems_row(missed=0.0, generic=0.0):
    out = {m: {"n": 0, "low": 0, "high": 0, "lost": 0.0} for m in lp.METRICS}
    out["missed_row"] = {"n": missed, "low": 0, "high": missed, "lost": missed * lp.VALUES["missed_row"][1]}
    out["generic"] = {"n": generic, "low": generic, "high": 0, "lost": generic * lp.VALUES["generic"][0]}
    return out


def _letter(key, points, *, relevant=True, seconds=100.0, drafts=1, think=7000, missed=0, generic=0,
            model="gemini-pro"):
    task = {"model": model, "calls": 1, "in": 6000, "cached": 1000, "out": 1000, "think": think, "cost_usd": 0.0,
            "ms": int(seconds * 500)}
    task["cost_usd"] = round(ec.task_cost_at(task, PRICES), 6)
    return {"key": key, "relevant": relevant, "status": "done", "clean": True, "drafts": drafts, "seconds": seconds,
            "cost_usd": task["cost_usd"], "by_task": {"generate_letter": task}, "words": 300, "stock_hits": 5,
            "points": points, "points_each": [] if points is None else [points],
            "problems": {} if points is None else _problems_row(missed, generic), "missed_row_ids": [],
            "checklist": {}}


def _cp(cid, letters, *, run="r1", aa_of=None, parent=None, kept=True, judgings=1, tags=None, split="dev",
        prices=None, **settings):
    cp = {"id": cid, "created": "2026-11-25T10:00:00", "kind": "letters", "experiment": "baseline", "note": "",
          "parent": parent, "kept": kept, "verdict": "none", "rule": "", "aa_of": aa_of, "replaces": None,
          "comparable": {"set": "v2", "split": split, "judge": "v1", "scorer_sha256": SHA, "judgings": judgings},
          "settings": {"run": run, "judge_tags": tags or [[f"tag-{cid}"]] * judgings,
                       "judge_backends": ["claude-cli"] * judgings, "commit": "abc1234", "engine": "agent",
                       "models": {"strong": "gemini-pro"}, "thinking": dict(THINKING),
                       "prices_seen": {"gemini-pro": list(prices or PRICES["gemini-pro"])}, "given_by_hand": [],
                       **settings},
          "totals": {}, "letters": letters, "measures": {}}
    ec.check_allowlist(cp)  # the fixtures are real checkpoints, not shapes the guard would refuse
    return cp


K = ("k1", "k2", "k3", "k4")
REL = {"k1": True, "k2": True, "k3": False, "k4": None}


def _letters(points, **kw):
    return [_letter(k, p, relevant=REL[k], **kw) for k, p in zip(K, points)]


A = _cp("c0", _letters([8, 7, 9, 6]))
AA = _cp("c1", _letters([8.5, 7, 9, 5.5]), aa_of="c0", parent="c0", kept=False)  # same run: judge-only
B = _cp("c2", _letters([9, 7, 8, 8], seconds=120.0, think=9000), run="r2", parent="c0")


# ---------------------------------------------------------------------------
# Pairing (plan §3.2)
# ---------------------------------------------------------------------------
def test_pairing_lists_one_sided_ads_and_skips_failed_letters():
    a = _cp("c0", _letters([8, 7, 9, 6]) + [_letter("only-a", 5)])
    b = _cp("c1", [_letter("k1", 9), _letter("k2", None), _letter("k3", 8, relevant=True), _letter("k4", 7),
                   _letter("only-b", 6)], run="r2")
    pg = ec.pair(a, b)
    assert [k for k, _, _ in pg["pairs"]] == ["k1", "k3", "k4"]
    assert pg["failed"] == ["k2"] and pg["only_a"] == ["only-a"] and pg["only_b"] == ["only-b"]
    assert [k for k, _, _ in pg["relevant"]] == ["k1"]  # relevant on both sides only
    assert pg["relevant_disagree"] == ["k3", "k4"]


def test_comparable_mismatch_is_refused_and_names_the_field():
    with pytest.raises(ec.CheckpointError, match="comparable.split is 'dev' vs 'test'"):
        ec.check_comparable(A, _cp("c3", _letters([1, 2, 3, 4]), split="test"))
    with pytest.raises(ec.CheckpointError, match="comparable.judgings is 1 vs 2.*judge the other side again"):
        ec.check_comparable(A, _cp("c3", _letters([1, 2, 3, 4]), judgings=2))
    m = ec.build_measure_checkpoint([], experiment="E1", values={"G": 5}, commit="abc1234", kept=True,
                                    created="2026-11-25T10:00:00")
    with pytest.raises(ec.CheckpointError, match="can't be compared"):
        ec.check_comparable(A, m)


def test_differing_settings_are_listed_not_refused():
    b = _cp("c3", _letters([8, 7, 9, 6]), run="r3", engine="workflow",
            thinking={"strong": "low", "mid": "medium", "small": "low"}, given_by_hand=["thinking"])
    diff = {f: (x, y) for f, x, y in ec.settings_diff(A, b)}
    assert diff["engine"] == ("agent", "workflow") and diff["thinking.strong"] == ("high", "low")
    assert diff["run"] == ("r1", "r3") and diff["given_by_hand"] == ([], ["thinking"])
    assert "thinking.mid" not in diff and "models.strong" not in diff
    assert ec.compare([A, b], A, b, PRICES)["settings_diff"] == ec.settings_diff(A, b)


# ---------------------------------------------------------------------------
# Stats (plan §3.3): hand-worked numbers
# ---------------------------------------------------------------------------
def test_paired_difference_sd_and_up_same_down():
    st = ec.diff_stats(ec.pair(A, B)["pairs"], "points", PRICES)
    # A 8 7 9 6, B 9 7 8 8: differences +1 0 -1 +2
    assert st["n"] == 4 and st["a"] == 7.5 and st["b"] == 8.0 and st["diff"] == 0.5
    assert st["sd"] == pytest.approx((5 / 3) ** 0.5)  # deviations .5 -.5 -1.5 1.5, squares sum 5, n - 1 = 3
    assert (st["up"], st["same"], st["down"]) == (2, 1, 1)
    assert ec._sd([1.0]) is None


def test_t_and_the_labels_on_hand_worked_numbers():
    cmp = ec.compare([A, AA, B], A, B, PRICES)
    pts = cmp["groups"]["all"]["points"]
    # A/A differences +0.5 0 0 -0.5: s = sqrt(0.5 / 3); T = 2 s / sqrt(4) = s
    s = (0.5 / 3) ** 0.5
    assert pts["noise"]["s"] == pytest.approx(s) and pts["noise"]["T"] == pytest.approx(s)
    assert pts["noise"]["label"] == ec.BEYOND  # 0.5 > 0.408
    rel = cmp["groups"]["relevant"]["points"]
    assert rel["n"] == 2 and rel["diff"] == 0.5  # k1 +1, k2 0
    assert rel["noise"]["T"] == pytest.approx(2 * s / 2 ** 0.5)
    assert rel["noise"]["label"] == ec.WITHIN  # 0.5 < 0.577
    assert pts["noise"]["ref"] == "c1 vs c0"


# ---------------------------------------------------------------------------
# Which A/A is the noise reference (plan §3.3, §3.5, D14)
# ---------------------------------------------------------------------------
def test_aa_kind_same_run_is_judge_only_other_run_is_writer_and_judge():
    wj = _cp("c3", _letters([8, 7, 9, 6]), run="r9", aa_of="c0", parent="c0", kept=False)
    assert ec.aa_kind(AA, A) == ec.JUDGE_ONLY and ec.aa_kind(wj, A) == ec.WRITER_JUDGE


def test_a_judge_only_reference_is_provisional_and_gives_nothing_for_cost_time_or_drafts():
    g = ec.compare([A, AA, B], A, B, PRICES)["groups"]["all"]
    assert g["points"]["noise"]["provisional"] is True
    assert "provisional: judge noise only, writer noise not included" in ec.label_text(g["points"]["noise"])
    for m in ("cost_today", "cost_usd", "seconds", "drafts"):
        assert g[m]["noise"]["label"] == ec.NO_REF and g[m]["noise"]["T"] is None, m  # never T = 0
        assert ec.label_text(g[m]["noise"]) == ec.NO_REF


def test_no_aa_gives_no_reference():
    g = ec.compare([A, B], A, B, PRICES)["groups"]["all"]
    assert all(g[m]["noise"]["label"] == ec.NO_REF for m, _ in ec.MEASURES)


def test_a_writer_and_judge_reference_is_preferred_and_covers_cost_and_time():
    wj = _cp("c3", _letters([7.5, 7, 9.5, 6], seconds=110.0), run="r9", aa_of="c0", parent="c0", kept=False)
    cps = [A, AA, B, wj]
    refs = ec.noise_refs(cps, A["comparable"], PRICES)
    assert refs[ec.JUDGE]["aa"] == "c3" and refs[ec.WRITER]["aa"] == "c3"
    g = ec.compare(cps, A, B, PRICES)["groups"]["all"]
    assert g["points"]["noise"]["provisional"] is False and g["points"]["noise"]["ref"] == "c3 vs c0"
    # the writer + judge A/A's seconds: all +10, so s = 0: still no reference, never T = 0
    assert g["seconds"]["noise"]["label"] == ec.NO_REF and g["seconds"]["noise"]["ref"] == "c3 vs c0"
    assert "c3 vs c0 never moved on this measure" in ec.label_text(g["seconds"]["noise"])


def test_a_writer_and_judge_reference_labels_cost():
    wj = _cp("c3", [_letter(k, 8, relevant=REL[k], think=t) for k, t in zip(K, (6000, 8000, 7000, 7500))],
             run="r9", aa_of="c0", parent="c0", kept=False)
    g = ec.compare([A, wj, B], A, B, PRICES)["groups"]["all"]
    cost = g["cost_today"]
    # B's letters think 2000 more tokens each: +$0.024 a letter at $12 / 1M
    assert cost["diff"] == pytest.approx(0.024) and cost["noise"]["label"] == ec.BEYOND
    # A/A think differences -1000 +1000 0 +500 -> cost differences x $12 / 1M
    s = ec._sd([-0.012, 0.012, 0.0, 0.006])
    assert cost["noise"]["s"] == pytest.approx(s) and cost["noise"]["T"] == pytest.approx(s)


def test_a_judge_measure_whose_aa_never_moved_has_no_reference():
    g = ec.compare([A, AA, B], A, B, PRICES)["groups"]["all"]
    assert g["untrue.n"]["noise"]["label"] == ec.NO_REF and g["untrue.n"]["noise"]["ref"] == "c1 vs c0"


def test_an_averaged_comparison_falls_back_to_a_single_judging_reference_as_conservative():
    a2 = _cp("c3", _letters([8, 7, 9, 6]), judgings=2, run="r5")
    b2 = _cp("c4", _letters([9, 7, 8, 8]), judgings=2, run="r6")
    g = ec.compare([A, AA, B, a2, b2], a2, b2, PRICES)["groups"]["all"]
    assert g["points"]["noise"]["conservative"] is True and g["points"]["noise"]["ref"] == "c1 vs c0"
    assert "conservative: reference from single judgings" in ec.label_text(g["points"]["noise"])
    # a 2-judging A/A, once it exists, is used instead and is not marked
    aa2 = _cp("c5", _letters([8.5, 7, 9, 6]), judgings=2, run="r5", aa_of="c3", parent="c3", kept=False)
    g = ec.compare([A, AA, B, a2, b2, aa2], a2, b2, PRICES)["groups"]["all"]
    assert g["points"]["noise"]["conservative"] is False and g["points"]["noise"]["ref"] == "c5 vs c3"
    # a single-judging comparison never borrows a less noisy averaged reference
    assert ec.noise_refs([a2, aa2], A["comparable"], PRICES)[ec.JUDGE] is None


def test_a_replaced_aa_is_not_a_reference():
    fix = dict(_cp("c3", _letters([8, 7, 9, 6]), run="r1"), replaces="c1")
    assert ec.noise_refs([A, AA, B, fix], A["comparable"], PRICES)[ec.JUDGE] is None


# ---------------------------------------------------------------------------
# Cost at one price table (plan §3.4, D7)
# ---------------------------------------------------------------------------
def test_cost_is_recomputed_at_todays_prices_and_a_change_is_noted():
    row = A["letters"][0]
    assert ec.cost_at(row, PRICES) == pytest.approx(row["cost_usd"])  # 5000 x 2 + 1000 x 0.2 + 8000 x 12
    doubled = dict(PRICES, **{"gemini-pro": (4.0, 24.0, 0.4)})
    assert ec.cost_at(row, doubled) == pytest.approx(2 * row["cost_usd"])
    cmp = ec.compare([A, B], A, B, doubled)
    st = cmp["groups"]["all"]
    assert st["cost_today"]["a"] == pytest.approx(2 * st["cost_usd"]["a"])
    assert cmp["price_changes"] == [("c0", "gemini-pro", [2.0, 12.0, 0.2], [4.0, 24.0, 0.4]),
                                    ("c2", "gemini-pro", [2.0, 12.0, 0.2], [4.0, 24.0, 0.4])]
    assert ec.compare([A, B], A, B, PRICES)["price_changes"] == []
    assert ec.cost_at(row, {}) is None  # no price today: unknown, never guessed


def test_a_price_change_between_two_checkpoints_is_listed():
    b = _cp("c3", _letters([9, 7, 8, 8]), run="r3", prices=(4.0, 24.0, 0.4))
    assert ("prices_seen.gemini-pro", [2.0, 12.0, 0.2], [4.0, 24.0, 0.4]) in ec.settings_diff(A, b)


def test_task_table_per_letter_at_todays_prices():
    rows = ec.task_table(ec.pair(A, B)["pairs"], PRICES)
    assert [r["task"] for r in rows] == ["generate_letter"]
    r = rows[0]
    assert r["a_cost"] == pytest.approx(A["letters"][0]["cost_usd"])
    assert r["b_cost"] == pytest.approx(B["letters"][0]["cost_usd"])
    assert r["a_s"] == pytest.approx(50.0) and r["b_s"] == pytest.approx(60.0) and r["a_calls"] == 1


# ---------------------------------------------------------------------------
# compare with one or two ids (D8) and measure checkpoints
# ---------------------------------------------------------------------------
def test_one_id_compares_with_its_parent():
    a, b = ec.resolve_pair([A, AA, B], "c2")
    assert (a["id"], b["id"]) == ("c0", "c2")
    a, b = ec.resolve_pair([A, AA, B], "c1", "c2")
    assert (a["id"], b["id"]) == ("c1", "c2")
    with pytest.raises(ec.CheckpointError, match="c0 has no parent"):
        ec.resolve_pair([A], "c0")
    with pytest.raises(ec.CheckpointError, match="no checkpoint c9"):
        ec.resolve_pair([A], "c0", "c9")


def test_measure_checkpoints_compare_on_shared_measures_only():
    m1 = ec.build_measure_checkpoint([], experiment="E1", values={"G": 5, "U": 2}, commit="abc1234", kept=True,
                                     created="2026-11-25T10:00:00")
    m2 = ec.build_measure_checkpoint([m1], experiment="E1", values={"G": 3, "S": 162}, commit="abc1234",
                                     kept=True, created="2026-11-25T10:00:00")
    cmp = ec.compare([m1, m2], m1, m2, PRICES)
    assert cmp["measures"] == [("G", 5.0, 3.0, -2.0)] and cmp["only_a"] == ["U"] and cmp["only_b"] == ["S"]


# ---------------------------------------------------------------------------
# The compare report (plan §4)
# ---------------------------------------------------------------------------
SECTIONS = ("## 1. Headline", "## 2. What changed", "## 3. Problems per letter", "## 4. Cost and time by step",
            "## 5. Per letter", "## 6. Left out", "## 7. How to read this")


def _report(cps, a, b, prices=PRICES):
    return ec.render_compare(ec.compare(cps, a, b, prices), prices)


def test_compare_report_has_every_section_in_order_and_the_headline_numbers():
    md = _report([A, AA, B], A, B)
    at = [md.index(s) for s in SECTIONS]
    assert at == sorted(at)
    assert md.startswith("# Compare c0 → c2")
    # points: 7.50 -> 8.00, +0.50, T = s = 0.41 (beyond), relevant n 2 within (T 0.58), 2 / 1 / 1
    assert "| Points (0-10) | all 4 | 7.50 | 8.00 | +0.50 | beyond noise (T 0.41)† | 2 / 1 / 1 |" in md
    assert "|  | relevant 2 | 7.50 | 8.00 | +0.50 | within noise (T 0.58)† | 1 / 1 / 0 |" in md
    assert "† provisional: judge noise only, writer noise not included (reference c1 vs c0" in md
    assert "| Seconds / letter | all 4 | 100 | 120 | +20 | no noise reference yet | 4 / 0 / 0 |" in md
    assert "$0.1062" in md and "+$0.0240" in md


def test_the_terminal_headline_is_the_reports_first_section():
    cmp = ec.compare([A, AA, B], A, B, PRICES)
    head = "\n".join(ec.render_headline(cmp))
    md = ec.render_compare(cmp, PRICES)
    assert head in md and md.index(head) < md.index("## 2. What changed")
    assert ec.report_name(A, B) == "compare-c0-c2.md"


def test_per_letter_rows_are_worst_first_and_name_what_changed():
    a_rows = _letters([8, 7, 9, 6])
    b_rows = _letters([9, 7, 8, 8])
    b_rows[2] = _letter("k3", 8, relevant=False, missed=1, generic=0)
    b_rows[2]["missed_row_ids"] = ["R3", "R10"]
    a_rows[2]["missed_row_ids"] = ["R10", "R12"]
    a, b = _cp("c0", a_rows), _cp("c1", b_rows, run="r2", parent="c0")
    md = _report([a, b], a, b)
    per = md[md.index("## 5. Per letter"):md.index("## 6. Left out")]
    order = [per.index(f"| `{k}` |") for k in ("k3", "k2", "k1", "k4")]  # deltas -1, 0, +1, +2
    assert order == sorted(order)
    assert "`missed_row` +1; missed rows +R3 -R12" in per
    assert "| `k3` | no | 1 → 1 | 9.00 → 8.00 | -1.00 |" in per


def test_problems_section_counts_better_and_worse_letters():
    b = _cp("c1", [_letter(k, 8, relevant=REL[k], missed=m) for k, m in zip(K, (0, 1, 0, 0))], run="r2")
    a = _cp("c0", [_letter(k, 8, relevant=REL[k], missed=m) for k, m in zip(K, (1, 1, 1, 0))])
    md = _report([a, b], a, b)
    # missed_row lost A 0.75 / letter (3 x 1.5 / 4), B 0.375; better on k1 and k3, same on k2 and k4
    assert "| `missed_row` | 0.75 | 0.25 | -0.50 | 1.12 | 0.38 | -0.75 | no noise reference yet | 2 / 2 / 0 |" in md


def test_unknown_and_typed_in_settings_are_shown_as_such():
    a = _cp("c0", _letters([8, 7, 9, 6]), commit=None, thinking={})
    b = _cp("c1", _letters([8, 7, 9, 6]), run="r2", given_by_hand=["commit", "thinking"])
    md = _report([a, b], a, b)
    assert "| commit | unknown | `abc1234` (typed in) | yes |" in md
    assert "| thinking, strong | unknown | `high` (typed in) | yes |" in md
    assert "| model, mid | unknown | unknown |  |" in md


def test_a_vertex_judging_gets_the_trial_deadline_line_and_claude_cli_does_not():
    b = _cp("c1", _letters([9, 7, 8, 8]), run="r2", judge_backends=["vertex"])
    assert "c1: judged on Vertex: Gemini trial credits, ends 2026-12-30." in _report([A, b], A, b)
    assert "Vertex" not in _report([A, B], A, B)
    assert "`v1`: `tag-c1` on `vertex`" in _report([A, b], A, b)


def test_a_gemini_judging_gets_the_trial_deadline_line_too():
    """docs/neon-judge-plan.md: Gemini 4 Neon judgings are paid from the same trial credits."""
    g = _cp("c1", _letters([9, 7, 8, 8]), run="r2", judge_backends=["gemini"])
    assert "c1: judged on Vertex: Gemini trial credits, ends 2026-12-30." in _report([A, g], A, g)
    assert ec.TRIAL_BACKENDS == ("vertex", "gemini")


def test_a_price_change_is_noted_in_the_report():
    doubled = dict(PRICES, **{"gemini-pro": (4.0, 24.0, 0.4)})
    md = _report([A, B], A, B, doubled)
    assert "- c0, `gemini-pro`: $2.00 / $12.00 / $0.200 then; today $4.00 / $24.00 / $0.400." in md
    assert "costs the same today" in _report([A, B], A, B)
    md = _report([A, B], A, B, {})
    assert "not in today's table, so its cost at today's prices is unknown" in md
    assert "left out of that row: `k1`, `k2`, `k3`, `k4`" in md


def test_an_averaged_comparison_shows_each_judging_and_the_conservative_mark():
    def two(points):
        rows = _letters(points)
        for r, p in zip(rows, points):
            r["points_each"] = [p - 0.5, p + 0.5]
        return rows
    a2, b2 = _cp("c3", two([8, 7, 9, 6]), judgings=2, run="r5"), _cp("c4", two([9, 7, 8, 8]), judgings=2, run="r6")
    md = _report([A, AA, B, a2, b2], a2, b2)
    assert "8.00 (7.5, 8.5) → 9.00 (8.5, 9.5)" in md
    assert "beyond noise (T 0.41)†‡" in md and "‡ conservative: reference from single judgings" in md
    assert "`tag-c3` and `tag-c3`, averaged" in md


def test_left_out_lists_one_sided_failed_and_relevance_changes():
    a = _cp("c0", _letters([8, 7, 9, 6]) + [_letter("only-a", 5)])
    b = _cp("c1", [_letter("k1", 9), _letter("k2", None), _letter("k3", 8, relevant=True), _letter("k4", 7),
                   _letter("only-b", 6)], run="r2")
    md = _report([a, b], a, b)
    assert "- Only in A (c0), not paired: `only-a`" in md and "- Only in B (c1), not paired: `only-b`" in md
    assert "not paired: `k2`" in md and "(in *all*, not in *relevant*): `k3`, `k4`" in md
    assert "| `k3` | no → yes |" in md


def test_how_to_read_names_the_reference_pairs():
    md = _report([A, AA, B], A, B)
    assert "repeat check **c1 vs c0** (judge-only" in md
    assert "Writer measures (cost, time, drafts): no noise reference yet" in md
    assert "No conclusion from one letter" in md
    assert "no repeat check yet" in _report([A, B], A, B)


def test_the_owners_note_cannot_break_a_table():
    b = dict(_cp("c1", _letters([9, 7, 8, 8]), run="r2"), note="arm B | tier\nshould-address")
    assert r"| Note | — | arm B \| tier should-address |" in _report([A, b], A, b)


def test_measure_compare_report_has_no_noise_label():
    m1 = ec.build_measure_checkpoint([], experiment="E1", values={"G": 5, "U": 2}, commit="abc1234", kept=True,
                                     created="2026-11-25T10:00:00")
    m2 = ec.build_measure_checkpoint([m1], experiment="E1", values={"G": 3, "S": 162}, commit="abc1234",
                                     kept=True, created="2026-11-25T10:00:00")
    md = _report([m1, m2], m1, m2)
    assert "| G | 5 | 3 | -2 |" in md and "carry no noise label" in md
    assert "- Only in A (c0): U" in md and "- Only in B (c1): S" in md


# ---------------------------------------------------------------------------
# The history report and the checkpoints list (plan §5, §2)
# ---------------------------------------------------------------------------
H_SECTIONS = ("## 1. Kept chain", "## 2. Trends", "## 3. Not kept", "## 4. Measure checkpoints",
              "## 5. Noise references")
M1 = ec.build_measure_checkpoint([A, AA, B], experiment="E1", values={"G": 5, "U": 2}, commit="abc1234",
                                 kept=True, created="2026-11-25T10:00:00")
DROP = _cp("c4", _letters([7, 7, 8, 6]), run="r4", parent="c2", kept=False)
HIST = [A, AA, B, M1, DROP]


def _section(md, head, nxt=None):
    start = md.index(head)
    return md[start:md.index(nxt, start) if nxt else None]


def test_history_has_every_section_and_the_kept_chain_skips_aa_and_dropped():
    md = ec.render_history(HIST, PRICES)
    at = [md.index(s) for s in H_SECTIONS]
    assert at == sorted(at)
    chain = _section(md, "## 1. Kept chain", "Change from the parent")
    assert "| c0 | 2026-11-25 | baseline | — | `v1` (claude-cli) | 4 | 7.50 | $0.1062 | 100 | 0.00 | 0.00 |" in chain
    assert "| c2 |" in chain and "| c1 |" not in chain and "| c4 |" not in chain
    assert "| c2 | c0 | +0.50, beyond noise (T 0.41)† |" in md
    dropped = _section(md, "## 3. Not kept", "## 4.")
    assert "| c4 | 2026-11-25 | baseline | none | — | c2 | -1.00, beyond noise (T 0.41)† |" in dropped


def test_history_trend_charts_are_well_formed_svgs():
    import xml.etree.ElementTree as ET
    md = ec.render_history(HIST, PRICES)
    trends = _section(md, "## 2. Trends", "## 3.")
    charts = ec.history_charts(HIST, PRICES)
    assert list(charts) == ["history-points.svg", "history-cost.svg", "history-seconds.svg"]
    for name in charts:
        assert f"]({name})" in trends                                  # linked from history.md
    ns = "{http://www.w3.org/2000/svg}"
    for name, svg in charts.items():
        root = ET.fromstring(svg)                                      # parses as XML
        texts = [t.text for t in root.iter(ns + "text")]
        assert "c0" in texts and "c2" in texts                         # the kept chain on the x axis
        assert len(list(root.iter(ns + "circle"))) == 2                # one dot per checkpoint
        line = next(root.iter(ns + "polyline"))
        assert float(line.get("stroke-width")) >= 4                    # thick enough to see
    points = ET.fromstring(charts["history-points.svg"])
    labels = [t.text for t in points.iter(ns + "text")]
    assert "7.50" in labels and "8.00" in labels                       # each exact value beside its dot
    assert "Points (0-10)" in labels and "10" in labels                # y label, fixed 0-10 axis
    assert ec.svg_chart("points", "Points", "P", [("c0", None)]) is None


def test_history_measure_tables_and_noise_references():
    md = ec.render_history(HIST, PRICES)
    meas = _section(md, "## 4. Measure checkpoints", "## 5.")
    assert "### E1" in meas and "| c3 | 2026-11-25 | yes | none | — | 5 | 2 |" in meas
    ref = _section(md, "## 5. Noise references")
    assert "c1 vs c0 (judge-only, 4 letters, 1 judging)" in ref
    assert "| Points (0-10) | 0.41 |" in ref
    assert "| Seconds / letter | not a reference (same letters) |" in ref
    assert "| untrue: points lost / letter | 0 (never moved) |" in ref
    assert "No repeat check yet." in ec.render_history([A, B], PRICES)


def test_history_skips_a_replaced_checkpoint_and_the_list_marks_it():
    fix = _cp("c5", _letters([9, 7, 8, 9]), run="r2b", parent="c0")
    fix["replaces"] = "c2"
    cps = HIST + [fix]
    chain = _section(ec.render_history(cps, PRICES), "## 1. Kept chain", "Change from the parent")
    assert "| c5 |" in chain and "| c2 |" not in chain
    assert "| c2 (replaced by c5) |" in ec.render_list(cps, PRICES)


def test_history_charts_mark_a_flex_checkpoint():
    # A kept checkpoint run on Flex PayGo is marked on every chart (a dashed line through its point,
    # "Flex PayGo used" at its top, its id in the same colour) and named in a line under the Trends heading (owner, 2026-12-10:
    # a visual note for the jump in cost and time).
    import xml.etree.ElementTree as ET
    ns = "{http://www.w3.org/2000/svg}"
    std = _cp("c5", _letters([9, 8, 8, 8]), run="r5", parent="c2", service_tier="standard")
    flex = _cp("c6", _letters([9, 8, 8, 8]), run="r6", parent="c5", service_tier="flex")
    cps = HIST + [std, flex]
    trends = _section(ec.render_history(cps, PRICES), "## 2. Trends", "## 3.")
    assert "Flex PayGo used: c6 (marked on the charts)." in trends
    assert "at 50% of the price" in trends and "`letter_flex_enabled`" in trends
    charts = ec.history_charts(cps, PRICES)
    assert len(charts) == 3
    for svg in charts.values():
        root = ET.fromstring(svg)
        texts = {t.text: t for t in root.iter(ns + "text")}
        assert texts["Flex PayGo used"].get("fill") == ec._NOTE         # the note, in the marker colour
        assert texts["c6"].get("fill") == ec._NOTE and texts["c5"].get("fill") != ec._NOTE
        dashed = [ln for ln in root.iter(ns + "line") if ln.get("stroke-dasharray")]
        assert len(dashed) == 1                                        # one marker line, through c6
        assert dashed[0].get("x1") == texts["c6"].get("x")
        assert list(texts).count("Flex PayGo used") == 1


def test_history_without_flex_has_no_flex_marker():
    # No Flex checkpoint: no note, no marker, and the chart is byte for byte what it was before notes.
    std = _cp("c5", _letters([9, 8, 8, 8]), run="r5", parent="c2", service_tier="standard")
    cps = HIST + [std]
    assert "Flex" not in ec.render_history(cps, PRICES)
    for svg in ec.history_charts(cps, PRICES).values():
        assert "Flex" not in svg and "stroke-dasharray" not in svg
    pts = [("c0", 7.5), ("c2", 8.0)]
    assert ec.svg_chart("points", "P", "P", pts, 10) == ec.svg_chart("points", "P", "P", pts, 10, {})


def test_history_shows_the_engine_only_once_two_are_used():
    md = ec.render_history(HIST, PRICES)
    assert "Engine" not in md  # one engine so far: the report reads as it always did
    wf = _cp("c5", _letters([9, 8, 8, 8]), run="r5", parent="c2", engine="workflow")
    wf_drop = _cp("c6", _letters([7, 7, 8, 6]), run="r6", parent="c5", kept=False, engine="workflow")
    md = ec.render_history(HIST + [wf, wf_drop], PRICES)
    chain = _section(md, "## 1. Kept chain", "Change from the parent")
    assert "| Checkpoint | Date | Experiment | Engine | Note | Judge | Letters |" in chain
    assert "| c0 | 2026-11-25 | baseline | agent | — |" in chain
    assert "| c5 | 2026-11-25 | baseline | workflow | — |" in chain
    assert "Engine changes along the chain: c5 (agent → workflow)." in _section(md, "## 2. Trends", "## 3.")
    dropped = _section(md, "## 3. Not kept", "## 4.")
    assert "| Checkpoint | Date | Experiment | Engine | Verdict | Note | Parent |" in dropped
    assert "| c4 | 2026-11-25 | baseline | agent | none |" in dropped
    assert "| c6 | 2026-11-25 | baseline | workflow | none |" in dropped
    for table in (chain, dropped):  # every row has as many cells as the header
        rows = [ln for ln in table.splitlines() if ln.startswith("|")]
        assert len({ln.count("|") for ln in rows}) == 1


def test_history_says_when_a_change_is_not_comparable():
    b2 = _cp("c3", _letters([9, 7, 8, 8]), judgings=2, run="r3", parent="c0")
    md = ec.render_history([A, b2], PRICES)
    assert "| c3 | c0 | not comparable (comparable.judgings is 1 vs 2)" in md


def test_history_shows_the_vertex_line_and_price_changes():
    vb = _cp("c2", _letters([9, 7, 8, 8]), run="r2", parent="c0", judge_backends=["vertex"])
    md = ec.render_history([A, vb], PRICES)
    assert "c2: judged on Vertex: Gemini trial credits, ends 2026-12-30." in md and "`v1` (vertex)" in md
    assert "Vertex" not in ec.render_history(HIST, PRICES)
    doubled = dict(PRICES, **{"gemini-pro": (4.0, 24.0, 0.4)})
    assert "- c0, `gemini-pro`: $2.00 / $12.00 / $0.200 then; today $4.00 / $24.00 / $0.400." in \
        ec.render_history(HIST, doubled)


def test_summary_costs_every_letter_and_scores_the_judged_ones():
    rows = _letters([8, 7, 9, 6])
    rows[3] = _letter("k4", None, relevant=None, seconds=60.0)  # failed: no points, still cost and time
    s = ec.summary(_cp("c0", rows), PRICES)
    assert s["letters"] == 4 and s["judged"] == 3 and s["points"] == pytest.approx(8.0)
    assert s["seconds"] == pytest.approx(90.0)  # (3 x 100 + 60) / 4
    assert s["cost_today"] == pytest.approx(rows[0]["cost_usd"])
    assert ec.summary(_cp("c0", rows), {})["cost_today"] is None


def test_checkpoints_list_rows():
    out = ec.render_list(HIST, PRICES)
    assert "| c1 | 2026-11-25 | letters | baseline | no | none | c0 | c0 | 7.50 | $0.1062 | 100 | — |" in out
    assert "| c3 | 2026-11-25 | measure | E1 | yes | none | — | — | — | — | — | G=5, U=2 |" in out
    assert ec.render_list([], PRICES) == "No checkpoints yet.\n"


def test_checkpoints_list_text_is_aligned_and_shows_the_same_cells():
    out = ec.render_list_text(HIST, PRICES)
    lines = out.splitlines()
    assert len(lines) == 1 + len(HIST) and "|" not in out
    assert lines[0].startswith("Checkpoint  Date") and lines[0].endswith("Seconds  Note")
    # Every column starts at the same place on every line, the header included.
    for name in ("Date", "Kind", "Points", "$ / letter", "Seconds", "Note"):
        col = lines[0].index(name)
        assert all(line[col - 2:col] == "  " and line[col] != " " for line in lines[1:]), name
    assert all(line == line.rstrip() for line in lines)
    # The same cells as the markdown table, only laid out differently.
    for row in ec.list_rows(HIST, PRICES):
        assert any(line.split() == " ".join(row).split() for line in lines[1:])
    assert ec.render_list_text([], PRICES) == "No checkpoints yet.\n"


def test_terminal_text_aligns_tables_and_drops_markdown_marks():
    md = ["## 1. Headline", "", "A = **c0**: run `r1`.  ", "",
          "| Measure | Ads | B − A |", "|---|---|---|",
          "| Points | all 4 | +0.50 |", "|  | relevant 2 | a \\| b |", "", "† a footnote."]
    assert ec.terminal_text(md) == (
        "1. Headline\n\nA = c0: run r1.\n\n"
        "Measure  Ads         B − A\n"
        "Points   all 4       +0.50\n"
        "         relevant 2  a | b\n\n"
        "† a footnote.\n")


def test_the_terminal_headline_has_the_same_numbers_in_aligned_columns():
    cmp = ec.compare([A, AA, B], A, B, PRICES)
    md = ec.render_headline(cmp)
    text = ec.terminal_text(md)
    assert "|" not in text and "**" not in text and "`" not in text and "#" not in text
    lines = text.splitlines()
    head = next(i for i, line in enumerate(lines) if line.startswith("Measure  "))
    rows = lines[head:head + 1 + 2 * len(ec.HEADLINE)]
    for name in ("Ads", "Noise"):
        col = rows[0].index(name)
        assert all(r[col - 2:col] == "  " and r[col] != " " for r in rows[1:]), name
    # Every cell of the markdown table is still there, word for word.
    for line in md:
        if line.startswith("| ") and not line.startswith("|---"):
            for cell in (c.strip() for c in line.strip("|").split(" | ")):
                assert cell.replace("**", "") in text


def test_checkpoints_list_text_keeps_a_note_on_one_line_unescaped():
    cps = [{**A, "note": "two | parts\nsecond line"}]
    text = ec.render_list_text(cps, PRICES)
    assert text.splitlines()[1].endswith("two | parts second line") and len(text.splitlines()) == 2
    assert "two \\| parts second line |" in ec.render_list(cps, PRICES)


# ---------------------------------------------------------------------------
# letter_lab.py's checkpoint / checkpoints / compare / history and run's saved settings (plan §2, D13).
# Every path points at tmp_path: never the real runs, eval.db or checkpoints.jsonl.
# ---------------------------------------------------------------------------
def _load_lab():
    """Import letter_lab by path, then undo its env and sys.path edits (as test_letter_lab_sets does)."""
    import importlib.util
    import os
    saved_env = {k: os.environ.get(k) for k in ("DATABASE_URL", "APP_ENV")}
    saved_path = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("letter_lab_checkpoints_under_test",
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


lab = _load_lab()


def _usage_db(path, rows):
    import sqlite3
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE llm_usage (id INTEGER PRIMARY KEY, created_at TEXT, run_id INTEGER, task TEXT, "
                "tier TEXT, model TEXT, input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER, "
                "thinking_tokens INTEGER, cost_usd NUMERIC, duration_ms INTEGER, job_id INTEGER)")
    for r in rows:
        con.execute("INSERT INTO llm_usage (run_id, task, tier, model, input_tokens, cached_tokens, output_tokens, "
                    "thinking_tokens, cost_usd, duration_ms) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [r[c] for c in ("run_id", "task", "tier", "model", "input_tokens", "cached_tokens",
                                    "output_tokens", "thinking_tokens", "cost_usd", "duration_ms")])
    con.commit()
    con.close()


@pytest.fixture()
def v2(tmp_path, monkeypatch):
    """letter_lab pointed at a fake v2 set in tmp_path: one run with two judgings, its llm_usage
    rows in a scratch eval.db, the frozen judge in results/."""
    runs, results, frozen = tmp_path / "runs", tmp_path / "results", tmp_path / "frozen"
    for d in (runs / RUN, results, frozen):
        d.mkdir(parents=True)
    (runs / RUN / "run.json").write_text(json.dumps(_run()), encoding="utf-8")
    for tag in ("v1-dev", "v1-again"):
        (runs / RUN / f"judge-{tag}.json").write_text(json.dumps(_judging()), encoding="utf-8")
    (results / "judge-v1.json").write_text(json.dumps(FROZEN), encoding="utf-8")
    _usage_db(tmp_path / "eval.db", _usage())
    for name, value in (("RUNS_DIR", runs), ("RESULTS_DIR", results), ("FROZEN_DIR", frozen),
                        ("EVAL_DB", tmp_path / "eval.db")):
        monkeypatch.setattr(lab, name, value)
    monkeypatch.setattr(lab, "_v2_ads", lambda: ADS)
    monkeypatch.setattr(lab, "_prices", lambda: PRICES)
    return tmp_path


def _cmd(*argv):
    args = lab.build_parser().parse_args([*argv, "--set", "v2"])
    return args.fn(args)


C0 = ("checkpoint", RUN, "--judge", "v1-dev", "--experiment", "baseline", "--kept", "--note", "dev baseline")


def test_checkpoint_command_writes_one_clean_line_from_the_run_and_eval_db(v2, capsys):
    db_before = (v2 / "eval.db").read_bytes()
    assert _cmd(*C0, "--commit", "b423842", "--thinking", "small=low,mid=medium,strong=high") == 0
    assert "Appended c0" in capsys.readouterr().out
    raw = (v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8")
    assert MARKER not in raw and "Acme Pty" not in raw and "Liam" not in raw
    cp = json.loads(raw)
    assert cp["settings"]["commit"] == "b423842" and cp["settings"]["given_by_hand"] == ["commit", "thinking"]
    assert cp["settings"]["thinking"] == THINKING
    assert cp["settings"]["models"] == {"strong": "gemini-pro", "mid": "gemini-flash"}  # from llm_usage
    row = _row(cp, "acme-dev")
    assert row["by_task"]["check_claims"]["calls"] == 2 and row["cost_usd"] == pytest.approx(0.1422)
    assert cp["totals"]["cost_usd"] == pytest.approx(3 * 0.1422)  # run 999's $9 row is another run's
    assert (v2 / "eval.db").read_bytes() == db_before  # read through a read-only connection


def test_checkpoint_dry_run_writes_nothing(v2, capsys):
    assert _cmd(*C0, "--dry-run") == 0
    out = capsys.readouterr().out
    assert "nothing written" in out and '"id": "c0"' in out
    assert not (v2 / "results" / "checkpoints.jsonl").exists()


def test_settings_saved_by_the_run_are_copied_and_cannot_be_typed_over(v2, capsys):
    meta = _run(commit="def5678-dirty", thinking={"small": "low", "mid": "low", "strong": "high"},
                models={"small": "x", "mid": "y", "strong": "z"})
    (v2 / "runs" / RUN / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(SystemExit, match="saved its commit already"):
        _cmd(*C0, "--commit", "b423842")
    assert _cmd(*C0) == 0
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert cp["settings"]["commit"] == "def5678-dirty" and cp["settings"]["given_by_hand"] == []
    assert cp["settings"]["thinking"]["mid"] == "low"
    assert cp["settings"]["models"]["strong"] == "gemini-pro"  # models always from llm_usage (D13.1)


def test_neither_saved_nor_typed_in_stays_unknown(v2, capsys):
    assert _cmd(*C0) == 0
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert cp["settings"]["commit"] is None and cp["settings"]["thinking"] == {}
    assert cp["settings"]["given_by_hand"] == []
    assert "commit unknown; thinking unknown" in capsys.readouterr().out


def test_repeat_check_then_compare_history_and_list(v2, capsys):
    assert _cmd(*C0, "--commit", "b423842") == 0
    assert _cmd("checkpoint", RUN, "--judge", "v1-again", "--experiment", "baseline", "--not-kept",
                "--aa-of", "c0", "--commit", "b423842") == 0
    capsys.readouterr()
    assert _cmd("compare", "c1") == 0  # one id: against its parent, c0
    out = capsys.readouterr().out
    assert "1. Headline" in out and "Wrote " in out and "compare-c0-c1.md" in out
    assert "##" not in out and "|" not in out and "**" not in out  # terminal text, not markdown
    md = (v2 / "results" / "compare-c0-c1.md").read_text(encoding="utf-8")
    assert "# Compare c0 → c1" in md and "## 7. How to read this" in md and MARKER not in md
    assert _cmd("history") == 0
    hist = (v2 / "results" / "history.md").read_text(encoding="utf-8")
    assert "c1 vs c0 (judge-only, 3 letters, 1 judging)" in hist
    capsys.readouterr()
    assert _cmd("checkpoints") == 0  # the terminal default: aligned columns
    listing = capsys.readouterr().out.splitlines()
    assert listing[0].startswith("Checkpoint  Date") and listing[1].startswith("c0  ")
    assert listing[2].startswith("c1  ") and len(listing) == 3
    assert _cmd("checkpoints", "--markdown") == 0
    listing = capsys.readouterr().out
    assert "| c0 |" in listing and "| c1 |" in listing


@pytest.mark.parametrize("argv, says", [
    (("checkpoint", "no-such-run", "--judge", "v1-dev", "--experiment", "baseline", "--kept"), "run.json"),
    (("checkpoint", RUN, "--judge", "v1-missing", "--experiment", "baseline", "--kept"), "judge-v1-missing.json"),
    (("checkpoint", RUN, "--judge", "v1-dev", "--experiment", "baseline", "--kept", "--frozen-judge", "v9"),
     "no frozen judge"),
    (("checkpoint", RUN, "--experiment", "baseline", "--kept"), "needs at least one --judge"),
    (("compare", "c0", "c5"), "no checkpoint c0"),  # the file is empty: the first missing id is named
])
def test_command_refusals_write_nothing(v2, capsys, argv, says):
    assert _cmd(*argv) == 1
    out = capsys.readouterr().out
    assert says in out and "Refused" in out
    assert not (v2 / "results" / "checkpoints.jsonl").exists()


def test_the_test_split_stays_closed_from_the_command(v2, capsys):
    (v2 / "runs" / RUN / "run.json").write_text(json.dumps(_run(split="test")), encoding="utf-8")
    assert _cmd(*C0) == 1 and "test split stays closed" in capsys.readouterr().out
    assert _cmd(*C0, "--allow-test") == 0


def test_checkpoints_need_a_frozen_set(v2, monkeypatch):
    monkeypatch.setattr(lab, "FROZEN_DIR", None)
    with pytest.raises(SystemExit, match="--set v2"):
        _cmd("checkpoints")


def test_measure_checkpoint_command(v2, capsys):
    assert _cmd("checkpoint", "--measure", "--experiment", "E1", "--kept", "--value", "G=5", "--value", "U=2",
                "--commit", "abc1234") == 0
    cp = json.loads((v2 / "results" / "checkpoints.jsonl").read_text(encoding="utf-8"))
    assert cp["kind"] == "measure" and cp["measures"] == {"G": 5.0, "U": 2.0}
    assert _cmd("checkpoint", RUN, "--measure", "--experiment", "E1", "--kept", "--value", "G=1") == 1


def test_thinking_must_name_tiers_and_levels():
    assert lab._parse_thinking("small=low, strong=high") == {"small": "low", "strong": "high"}
    for bad in ("small:low", "huge=low", "small=extreme"):
        with pytest.raises(SystemExit, match="tier=level"):
            lab._parse_thinking(bad)


def test_usage_rows_take_the_runs_exact_ids(v2):
    rows = lab._usage_rows(v2 / "eval.db", [100, 102])
    assert {r["run_id"] for r in rows} == {100, 102} and len(rows) == 6
    assert lab._usage_rows(v2 / "eval.db", []) == []


def test_git_commit_marks_a_dirty_tree(monkeypatch):
    import subprocess

    def fake(status):
        def run(cmd, **kw):
            out = "abc1234\n" if "rev-parse" in cmd else status
            return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
        return run
    monkeypatch.setattr(subprocess, "run", fake(""))
    assert lab._git_commit() == "abc1234"
    monkeypatch.setattr(subprocess, "run", fake(" M scripts/letter_lab.py\n"))
    assert lab._git_commit() == "abc1234-dirty"

    def broken(cmd, **kw):
        raise OSError("no git")
    monkeypatch.setattr(subprocess, "run", broken)
    assert lab._git_commit() is None


def test_run_settings_read_thinking_the_way_client_does(monkeypatch):
    from app.llm import client
    monkeypatch.setenv("GEMINI_THINKING_STRONG", "medium")
    monkeypatch.setattr(lab, "_git_commit", lambda: "abc1234")
    s = lab._run_settings()
    assert s["thinking"]["strong"] == "medium" and s["thinking"]["small"] == client._thinking_level("small")
    assert s["models"] == {t: client.model_for(t) for t in client.TIERS} and s["commit"] == "abc1234"


def test_a_resumed_run_keeps_its_first_settings_and_marks_a_change():
    new = {"commit": "def5678", "models": {"strong": "m"}, "thinking": {"strong": "low", "mid": "medium"}}
    old = {"commit": "abc1234", "models": {"strong": "m"}, "thinking": {"strong": "high", "mid": "medium"}}
    meta = copy.deepcopy(new)
    lab._merge_run_settings(meta, old)
    assert meta == {"commit": "abc1234+def5678", "models": {"strong": "m"},
                    "thinking": {"strong": "high+low", "mid": "medium"}}
    meta = copy.deepcopy(new)
    lab._merge_run_settings(meta, {"results": []})  # a run started before D13: its first letters are unknown
    assert meta == {}


# ---------------------------------------------------------------------------
# The fingerprint and the noise model (docs/judge-noise-plan.md step 3)
# ---------------------------------------------------------------------------
def _sha(text):
    import hashlib
    return hashlib.sha256(text.encode()).hexdigest()


def _fp(data, *, b_extra=(("weak_example", "low"),), packet="p1", key="k1", shape="AB", current=True, skip=()):
    """judge records as grading_panel's merge writes them since step 2: grader A = the panel's issues,
    grader B = them plus b_extra. skip: ads left without the per-grader fields."""
    for k, rec in data.items():
        if k in skip:
            continue
        by = {"A": list(rec["issues"])}
        if shape == "AB":
            by["B"] = list(rec["issues"]) + _issues(*b_extra)
        rec |= {"panel_shape": shape, "packet_sha": _sha(packet + k), "key_sha": _sha(key + k),
                "key_current": current, "issues_by_grader": by,
                "points_by_grader": {g: lp.score(i) for g, i in by.items()},
                "checklist_by_grader": {g: {"D2a": "Y", "D4b": "N" if g == "A" else "Y"} for g in by},
                "estimator": "panel"}
    return data


def test_the_fingerprint_keys_are_pinned():
    """Added on purpose with judge-noise plan step 3; the older sets above stay as they were."""
    assert ec.FINGERPRINT_KEYS == ("estimator", "panel_shape", "answer_key_sha")
    assert ec.LETTER_FINGERPRINT_KEYS == ("panel_shape", "packet_sha", "key_sha", "points_by_grader", "problems_each")
    assert ec.ESTIMATORS == ("panel", "ab-mean")


def test_a_fingerprinted_checkpoint_carries_its_fields_and_no_text():
    cp = _build(judgings=[[("v1-dev", _fp(_judging()))]])
    c = cp["comparable"]
    assert c["estimator"] == "panel" and c["panel_shape"] == "AB" and ec._SHA.fullmatch(c["answer_key_sha"])
    row = _row(cp, "acme-dev")
    assert row["packet_sha"] == _sha("p1acme-dev") and row["key_sha"] == _sha("k1acme-dev")
    assert row["points_by_grader"] == {"A": [9.4], "B": [8.9]} and row["points"] == 9.4  # panel = A here
    assert row["problems_each"] == [{m: {"n": v["n"], "lost": v["lost"]} for m, v in row["problems"].items()}]
    assert list(row)[:len(ec.LETTER_KEYS)] == list(ec.LETTER_KEYS)
    assert MARKER not in ec.dumps(cp)
    ec.check_allowlist(cp)
    plain = _build()  # judge files without the per-grader fields: no fingerprint, as before step 3
    assert not ec.fingerprinted(plain) and set(_row(plain, "acme-dev")) == set(ec.LETTER_KEYS)


@pytest.mark.parametrize("mutate", [
    lambda cp: cp["comparable"].pop("answer_key_sha"),                       # all three or none
    lambda cp: cp["comparable"].update(estimator="the A/B mean"),
    lambda cp: cp["letters"][0].update(packet_sha="Dear Acme"),
    lambda cp: cp["letters"][0]["points_by_grader"].update(C=[1.0]),
    lambda cp: cp["letters"][0]["problems_each"][0]["generic"].update(quote="x"),
    lambda cp: cp["letters"][0].pop("problems_each"),
])
def test_the_privacy_guard_checks_the_fingerprint_fields(mutate):
    cp = _build(judgings=[[("v1-dev", _fp(_judging()))]])
    mutate(cp)
    with pytest.raises(ec.CheckpointError, match="privacy guard"):
        ec.check_allowlist(cp)


def test_ab_mean_scores_the_graders_mean_and_re_adds_each_grader():
    cp = _build(judgings=[[("v1-dev", _fp(_judging()))], [("v1-again", _fp(_judging(), b_extra=()))]],
                estimator="ab-mean")
    assert cp["comparable"]["estimator"] == "ab-mean" and cp["comparable"]["judgings"] == 2
    row = _row(cp, "acme-dev")
    # judging 1: A 9.4 (generic high), B 8.9 (+ a weak example, low): 9.15; judging 2: A = B = 9.4
    assert row["points_each"] == [9.15, 9.4] and row["points"] == 9.275
    assert row["points_by_grader"] == {"A": [9.4, 9.4], "B": [8.9, 9.4]}
    assert row["problems_each"][0]["weak_example"] == {"n": 0.5, "lost": 0.25}
    assert row["problems_each"][0]["generic"] == {"n": 1.0, "lost": 0.6}
    assert row["problems"]["weak_example"]["n"] == 0.25 and row["problems"]["generic"]["lost"] == 0.6
    assert row["checklist"] == {"D2a": "Y", "D4b": "mixed"}  # A says N, B says Y
    assert _row(cp, "logico-ops")["missed_row_ids"] == ["R3"]  # from both graders' issues


def _current(old="k1", new=None, rejudged=("logico-ops",)):
    """today's key SHA per ad: `new` for the ads whose key changed, `old` for the rest (as _fp hashes them)."""
    return {k: _sha((new if new and k in rejudged else old) + k) for k in KEYS}


@pytest.mark.parametrize("order", ["stale-first", "rejudge-first"])
def test_a_rejudge_under_todays_key_replaces_the_stale_letter(order):
    """Judge-noise plan step 6: a letter whose answer key changed is re-judged alone and joined with a
    comma; the re-judge is used, the stale record dropped, and the swap recorded."""
    full = _fp(_judging())                                                         # key k1 for every ad
    rejudge = _fp(_judging({"logico-ops": _issues(("generic", "low"))}), key="k2")  # a better letter, key k2
    halves = [("rep-1", full), ("key2-rep-1", rejudge)]
    if order == "rejudge-first":
        halves.reverse()
    cp = _build(judgings=[halves], current_key_sha=_current(new="k2"))
    row = _row(cp, "logico-ops")
    assert row["key_sha"] == _sha("k2logico-ops") and row["points"] == lp.score(_issues(("generic", "low")))
    assert _row(cp, "acme-dev")["key_sha"] == _sha("k1acme-dev")  # the other letters come from rep-1
    assert cp["settings"]["rejudged"] == [{"key": "logico-ops", "stale": "rep-1", "by": "key2-rep-1"}]
    assert cp["comparable"]["judgings"] == 1
    ec.check_allowlist(cp)
    assert "rejudged" not in _build(judgings=[[("rep-1", _fp(_judging()))]], current_key_sha=_current())["settings"]


@pytest.mark.parametrize("rejudge_key,current", [
    ("k1", _current()),                        # both judged under today's key: two judgings of one letter
    ("k3", _current(new="k2")),                 # both under an older key: neither can replace the other
    ("k2", None),                              # no key to check against: as before step 6
])
def test_two_halves_covering_one_letter_are_still_refused(rejudge_key, current):
    full = _fp(_judging())
    rejudge = _fp(_judging({"logico-ops": _issues()}), key=rejudge_key)
    with pytest.raises(ec.CheckpointError, match="rep-1 and key2-rep-1 both cover logico-ops"):
        _build(judgings=[[("rep-1", full), ("key2-rep-1", rejudge)]], current_key_sha=current)


def test_a_saved_current_flag_is_checked_against_todays_key():
    """`key_current` is saved at merge time; a key changed after that must still make the letter stale."""
    j = _fp(_judging())  # saved key_current True, key k1
    _build(judgings=[[("rep-1", j)]], current_key_sha=_current())  # today's key is k1: fine
    with pytest.raises(ec.CheckpointError, match="logico-ops was judged under an older answer key"):
        _build(judgings=[[("rep-1", _fp(_judging()))]], current_key_sha=_current(new="k2"))


@pytest.mark.parametrize("mutate", [
    lambda s: s.update(rejudged={"key": "logico-ops"}),                                  # not a list
    lambda s: s["rejudged"][0].update(why="the key changed"),                            # a key outside the list
    lambda s: s["rejudged"][0].pop("by"),                                                # all three keys
    lambda s: s["rejudged"][0].update(stale="Dear Acme, I am"),                          # not a plain name
])
def test_the_privacy_guard_checks_the_rejudged_record(mutate):
    full, rejudge = _fp(_judging()), _fp(_judging({"logico-ops": _issues()}), key="k2")
    cp = _build(judgings=[[("rep-1", full), ("key2-rep-1", rejudge)]], current_key_sha=_current(new="k2"))
    mutate(cp["settings"])
    with pytest.raises(ec.CheckpointError, match="privacy guard"):
        ec.check_allowlist(cp)


def test_ab_mean_needs_the_per_grader_fields_and_both_graders():
    with pytest.raises(ec.CheckpointError, match="v2-rescore v1-dev"):
        _build(estimator="ab-mean")
    with pytest.raises(ec.CheckpointError, match="needs graders A and B"):
        _build(judgings=[[("v1-dev", _fp(_judging(), shape="A"))]], estimator="ab-mean")
    ab_only = _fp(_judging())
    for rec in ab_only.values():
        rec["estimator"] = "ab-mean"
    with pytest.raises(ec.CheckpointError, match="no panel score"):
        _build(judgings=[[("v1-dev", ab_only)]])


def test_a_grader_whose_problems_no_longer_re_add_is_refused():
    data = _fp(_judging())
    data["acme-dev"]["points_by_grader"]["B"] = 9.0
    with pytest.raises(ec.CheckpointError, match="grader B's problems give 8.9, the file says 9.0"):
        _build(judgings=[[("v1-dev", data)]], estimator="ab-mean")


def test_mixed_panel_shapes_are_refused_unless_allowed_and_then_kept_per_letter():
    half_a = _fp({k: v for k, v in _judging().items() if k == "acme-dev"}, shape="A")
    half_b = _fp({k: v for k, v in _judging().items() if k != "acme-dev"})
    with pytest.raises(ec.CheckpointError, match="--allow-mixed-panel"):
        _build(judgings=[[("cal", half_a), ("check", half_b)]])
    cp = _build(judgings=[[("cal", half_a), ("check", half_b)]], allow_mixed_panel=True)
    assert cp["comparable"]["panel_shape"] == "mixed"
    assert _row(cp, "acme-dev")["panel_shape"] == "A" and _row(cp, "logico-ops")["panel_shape"] == "AB"


@pytest.mark.parametrize("second, why", [
    (lambda: _fp(_judging(), packet="p2"), "saw different inputs"),
    (lambda: _fp(_judging(), packet="p2", key="k2"), "different answer keys"),
    (lambda: _fp(_judging(), current=False), "older answer key"),
    (lambda: _fp(_judging(), shape="A"), "different panel shapes"),
])
def test_an_average_is_over_repeats_of_the_same_input_under_the_current_key(second, why):
    with pytest.raises(ec.CheckpointError, match=why):
        _build(judgings=[[("v1-dev", _fp(_judging()))], [("v1-again", second())]])


# Hand-made fingerprinted checkpoints. X: two letters judged three times (ab-mean); Y: new letters
# judged once. X's repeats: k1 7.5 / 7 / 8.5, k2 6 / 6.5 / 5.5 -> pooled SD sqrt(1.6667 / 4) = 0.6455.
def _fpl(key, a, b, *, packet, key_sha="k", relevant=True):
    row = _letter(key, None, relevant=relevant)
    each = [round((x + y) / 2, 4) for x, y in zip(a, b)]
    probs = [{m: {"n": 0, "lost": 0.0} for m in lp.METRICS} for _ in each]
    return row | {"points": round(sum(each) / len(each), 4), "points_each": each, "problems": _problems_row(),
                  "panel_shape": "AB", "packet_sha": _sha(packet + key), "key_sha": _sha(key_sha + key),
                  "points_by_grader": {"A": list(a), "B": list(b)}, "problems_each": probs}


def _fpcp(cid, letters, *, judgings, run="r1", tags=None, aa_of=None, parent=None, kept=True, estimator="ab-mean"):
    plain = [{k: v for k, v in r.items() if k in ec.LETTER_KEYS} for r in letters]
    cp = _cp(cid, plain, run=run, judgings=judgings, tags=tags, aa_of=aa_of, parent=parent, kept=kept)
    cp["letters"] = letters
    cp["comparable"] |= {"estimator": estimator, "panel_shape": "AB", "answer_key_sha": ec.answer_key_sha(letters)}
    ec.check_allowlist(cp)
    return cp


X = _fpcp("c5", [_fpl("k1", [8, 7, 8], [7, 7, 9], packet="x"), _fpl("k2", [6, 6, 6], [6, 7, 5], packet="x")],
          judgings=3, tags=[["r1"], ["r2"], ["r3"]])
Y = _fpcp("c6", [_fpl("k1", [9], [9], packet="y"), _fpl("k2", [7], [6], packet="y")], judgings=1, run="r9",
          tags=[["arm"]], parent="c5")


def test_the_noise_model_on_hand_worked_numbers():
    cmp = ec.compare([A, X, Y], X, Y, PRICES)  # 3 judgings against 1: allowed when both are fingerprinted (D3)
    model = cmp["model"]
    sd, df, n = model["repeat"]["points"]
    assert sd == pytest.approx((1.66667 / 4) ** 0.5, abs=1e-4) and df == 4 and n == 2
    assert model["self"]["c5"][0] == pytest.approx((4 / 6 / 4) ** 0.5) and model["self"]["c6"][0] == pytest.approx(0.125 ** 0.5)
    nz = cmp["groups"]["all"]["points"]["noise"]
    # sigma_j = the largest (0.6455); Var = 0.41667 * (1/3 + 1/1); T = 2 * sqrt(Var / 2)
    assert nz["sigma_j"] == pytest.approx(0.6455, abs=1e-4) and nz["sigma_w"] is None and nz["provisional"]
    assert nz["T"] == pytest.approx(2 * (0.416667 * (1 / 3 + 1) / 2) ** 0.5, abs=1e-4)
    assert cmp["groups"]["all"]["points"]["diff"] == pytest.approx((9 - 7.6667 + 6.5 - 6) / 2, abs=1e-4)
    assert nz["label"] == ec.WITHIN


def test_a_judging_in_two_checkpoints_counts_once_and_a_new_repeat_of_the_same_input_adds():
    again = _fpcp("c7", X["letters"], judgings=3, tags=X["settings"]["judge_tags"], kept=False)
    assert ec.repeat_sd([X, again], X["comparable"], "points") == ec.repeat_sd([X], X["comparable"], "points")
    more = _fpcp("c7", [_fpl("k1", [10], [10], packet="x")], judgings=1, tags=[["r4"]], kept=False)
    assert ec.repeat_sd([X, more], X["comparable"], "points")[1] == 5  # k1 now has 4 judgings
    other = _fpcp("c7", [_fpl("k1", [10], [10], packet="z")], judgings=1, tags=[["r4"]], kept=False)
    assert ec.repeat_sd([X, other], X["comparable"], "points")[1] == 4  # another input: never pooled
    panel = _fpcp("c7", [_fpl("k1", [10], [10], packet="x")], judgings=1, tags=[["r4"]], kept=False,
                  estimator="panel")
    assert ec.repeat_sd([X, panel], X["comparable"], "points")[1] == 4  # scored another way: never pooled


def test_writer_noise_comes_from_a_writer_and_judge_repeat():
    w = _fpcp("c6", [_fpl("k1", [9], [8], packet="w"), _fpl("k2", [5], [5], packet="w")], judgings=1, run="r8",
              tags=[["wa"]], aa_of="c5", parent="c5", kept=False)
    y = _fpcp("c7", Y["letters"], judgings=1, run="r9", tags=[["arm"]], parent="c5")
    cmp = ec.compare([X, w, y], X, y, PRICES)
    nz = cmp["groups"]["all"]["points"]["noise"]
    s_d = ec._sd([8.5 - 7.6667, 5 - 6])
    sj = nz["sigma_j"]
    assert nz["sigma_w"] == pytest.approx(max(0.0, (s_d ** 2 - sj ** 2 * (1 / 3 + 1)) / 2) ** 0.5, abs=1e-6)
    assert not nz["provisional"] and nz["kind"] == ec.WRITER_JUDGE


def test_an_unfingerprinted_side_is_refused_unless_allowed():
    with pytest.raises(ec.CheckpointError, match="c0 has no fingerprint"):
        ec.compare([A, X], A, X, PRICES)
    a3 = _cp("c0", _letters([8, 7, 9, 6]), judgings=3)
    cmp = ec.compare([a3, X], a3, X, PRICES, allow_unknown=True)
    assert "model" not in cmp  # compared on the older fields, with the older noise reference
    md = ec.render_compare(cmp, PRICES)
    assert "c0 has no fingerprint (made before judge-noise plan step 3)" in md and "Decision zone" not in md
    with pytest.raises(ec.CheckpointError, match="comparable.judgings"):  # the older rules hold
        ec.compare([A, X], A, X, PRICES, allow_unknown=True)


def test_a_changed_answer_key_is_refused_and_named_or_left_out_when_allowed():
    y = _fpcp("c6", [_fpl("k1", [9], [9], packet="y", key_sha="new"), _fpl("k2", [7], [6], packet="y")],
              judgings=1, run="r9", tags=[["arm"]], parent="c5")
    assert ec.key_changes(X, y) == ["k1"]
    with pytest.raises(ec.CheckpointError, match="different answer keys: k1;"):
        ec.compare([X, y], X, y, PRICES)
    cmp = ec.compare([X, y], X, y, PRICES, allow_key_change=True)
    assert [k for k, _, _ in cmp["pairing"]["pairs"]] == ["k2"] and cmp["pairing"]["key_changed"] == ["k1"]
    md = ec.render_compare(cmp, PRICES)
    assert "- Judged under different answer keys, not paired (--allow-key-change): `k1`" in md
    assert "Answer keys: different for `k1`, left out (--allow-key-change)." in md


def test_sign_flip_p_counts_every_sign_pattern():
    assert ec.sign_flip_p([1.0, 1.0, 1.0]) == 1 / 8
    assert ec.sign_flip_p([1.0, -1.0]) == 3 / 4
    assert ec.sign_flip_p([0.5, 0.25, -0.25]) == 3 / 8  # sums >= 0.5: (+,+,-), (+,+,+)... counted exactly
    assert ec.sign_flip_p([]) is None


def _zone_cps(diffs, rel=True):
    keys = [f"k{i}" for i in range(len(diffs))]
    xa = [_fpl(k, [5], [5], packet="x", relevant=rel) for k in keys]
    xb = [_fpl(k, [5 + d], [5 + d], packet="y", relevant=rel) for k, d in zip(keys, diffs)]
    # a repeat of the control so there is judge noise: each letter 5 then 5.2
    rep = [_fpl(k, [5.2], [5.2], packet="x", relevant=rel) for k in keys]
    a = _fpcp("c5", xa, judgings=1, tags=[["r1"]])
    aa = _fpcp("c6", rep, judgings=1, tags=[["r2"]], aa_of="c5", parent="c5", kept=False)
    b = _fpcp("c7", xb, judgings=1, run="r9", tags=[["arm"]], parent="c5")
    return ec.compare([a, aa, b], a, b, PRICES)


def test_the_zone_reads_gain_grey_and_harm():
    gain = _zone_cps([0.5] * 8)
    t = gain["decision"]["groups"]["all"]["T"]
    # sigma_j = the SD of each letter's two judgings 5 and 5.2 (0.1414); Var = 0.02 * (1/1 + 1/1)
    assert t == pytest.approx(2 * (0.02 * 2 / 8) ** 0.5)
    assert gain["decision"]["zone"] == ec.GAIN and gain["decision"]["guard"] is True
    assert gain["decision"]["groups"]["all"]["p"] == 1 / 2 ** 8
    one_letter = _zone_cps([4.0] + [-0.02] * 7)  # the mean clears T on one letter only
    assert one_letter["decision"]["groups"]["all"]["without"] < 0 and one_letter["decision"]["zone"] == ec.GREY
    harm = _zone_cps([-0.5] * 8)
    assert harm["decision"]["zone"] == ec.HARM and harm["decision"]["guard"] is False
    md = ec.render_compare(gain, PRICES)
    assert "Zone: **gain**. All 8 ads: B − A +0.50" in md and "Relevant guard (8 ads, B − A ≥ −T): **holds**" in md


def test_letters_resting_on_a_split_are_listed():
    cmp = ec.compare([A, X, Y], X, Y, PRICES)
    assert cmp["decision"]["splits"] == {"a": ["k1", "k2"], "b": ["k2"]}
    assert "Resting on a split in c6 (graders A and B gave different points): `k2`." in ec.render_compare(cmp, PRICES)


def test_a_fingerprinted_aa_may_differ_in_judgings_but_not_in_answer_key():
    one = _build(judgings=[[("v1-dev", _fp(_judging()))], [("v1-again", _fp(_judging()))]], estimator="ab-mean")
    aa = _build([one], judgings=[[("v1-third", _fp(_judging()))]], estimator="ab-mean", aa_of="c0", kept=False)
    assert aa["comparable"]["judgings"] == 1 and aa["aa_of"] == "c0"
    with pytest.raises(ec.CheckpointError, match="same answer key as c0"):
        _build([one], judgings=[[("v1-third", _fp(_judging(), key="k2"))]], estimator="ab-mean", aa_of="c0",
               kept=False)


def test_reports_without_a_fingerprint_are_byte_for_byte_what_they_were():
    """The compare and history reports of the older checkpoints, as rendered by the code before step 3.
    History re-pinned 2026-12-09: its Trends section became SVG chart links (was Mermaid); every other
    byte checked unchanged against the old code."""
    import hashlib
    md = _report([A, AA, B], A, B)
    assert hashlib.sha256(md.encode()).hexdigest() == "9656464a6e571fd9a196f2c44ddc68bec2b25bbef86dac29ec6f95f6d68210fe"
    hist = ec.render_history([A, AA, B], PRICES)
    assert hashlib.sha256(hist.encode()).hexdigest() == "6aa0a504aff2e825ff3ff4a30f6ea390514da4fa4159e75b297c86a1777b092a"


def test_the_commands_take_the_estimator_and_the_allow_flags(v2, capsys):
    for tag in ("v1-dev", "v1-again"):
        path = v2 / "runs" / RUN / f"judge-{tag}.json"
        path.write_text(json.dumps(_fp(json.loads(path.read_text(encoding="utf-8")))), encoding="utf-8")
    assert _cmd("checkpoint", RUN, "--judge", "v1-dev", "--judge", "v1-again", "--experiment", "baseline",
                "--kept", "--estimator", "ab-mean") == 0
    out = capsys.readouterr().out
    assert "scored ab-mean, panel AB, answer keys" in out
    assert _cmd("checkpoint", RUN, "--judge", "v1-dev", "--experiment", "baseline", "--kept") == 0
    assert _cmd("compare", "c0", "c1") == 1  # ab-mean against panel: not comparable
    assert "comparable.estimator" in capsys.readouterr().out
    parsed = lab.build_parser().parse_args(["compare", "c0", "c1", "--allow-unknown", "--allow-key-change"])
    assert parsed.allow_unknown and parsed.allow_key_change
    parsed = lab.build_parser().parse_args(["checkpoint", RUN, "--experiment", "x", "--kept", "--allow-mixed-panel"])
    assert parsed.allow_mixed_panel and parsed.estimator == "panel"
