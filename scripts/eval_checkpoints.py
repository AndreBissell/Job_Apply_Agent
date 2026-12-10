"""Experiment checkpoints and their comparison (docs/experiment-checkpoints-plan.md, v1.0).

A checkpoint records one finished experiment, once: a letter run plus its judging(s), or a few
measured numbers. Checkpoints are appended to the committed evals/results/v2/checkpoints.jsonl and
never edited (a correction is a new checkpoint with `replaces`). `compare` and `history` read them
back and write markdown reports.

Pure functions, no LLM, no database and no judge call: `letter_lab.py` (the checkpoint, checkpoints,
compare and history subcommands) reads the run files and `llm_usage` and hands them in here.

PUBLIC REPO. A checkpoint holds numbers, ad keys, row ids (R10), checklist ids and settings only.
Every row is BUILT from an allowlist of fields, never copied from a run or judge record and pruned:
run.json's results carry the ad's title and company, and the judge records quote the letter in
`issues`, `problems`, `note`, `claims`, `quote_problems` and `checklist_doubts`. `check_allowlist`
runs on every checkpoint before it is written and also checks each value's form, so a text field
that slipped into an allowed key is refused too.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import letter_points as lp  # noqa: E402  the points scorer: stdlib only

CHECKPOINTS_FILE = "checkpoints.jsonl"
KINDS = ("letters", "measure")
VERDICTS = ("pass", "fail", "none")


class CheckpointError(Exception):
    """A refusal (plan §3.1): nothing is written, and the message says why."""


# ---------------------------------------------------------------------------
# The allowlist (plan §1). A test pins these sets; a new field is added here on purpose or not at all.
# ---------------------------------------------------------------------------
TOP_KEYS = ("id", "created", "kind", "experiment", "note", "parent", "kept", "verdict", "rule", "aa_of",
            "replaces", "comparable", "settings", "totals", "letters", "measures")
# The quality gate (docs/quality-gate-plan.md), only on a checkpoint made with --gate, both or neither:
# the gate version and the floors the checkpoint is below (a list, empty when all are met; null when
# its letters are not in the gate's unit, e.g. judged by grader A only). A record, never a refusal.
GATE_KEYS = ("gate", "floors_below")
_GATE_VERSION = re.compile(r"v\d{1,3}")
_FLOOR_ID = re.compile(r"F\d{1,2}")
COMPARABLE_KEYS = ("set", "split", "judge", "scorer_sha256", "judgings")
SETTINGS_KEYS = ("run", "judge_tags", "judge_backends", "commit", "engine", "models", "thinking", "prices_seen",
                 "given_by_hand", "rejudged", "service_tier")
REJUDGED_KEYS = ("key", "stale", "by")  # settings.rejudged: a re-judge under today's key replaced a stale letter
# Settings the owner may type in for a run that did not save them (D13); `given_by_hand` names them.
HAND_SETTINGS = ("commit", "thinking")
TOTALS_KEYS = ("letters", "cost_usd", "seconds", "points_mean")
LETTER_KEYS = ("key", "relevant", "status", "clean", "drafts", "seconds", "cost_usd", "by_task", "words",
               "stock_hits", "points", "points_each", "problems", "missed_row_ids", "checklist")
TASK_KEYS = ("model", "calls", "in", "cached", "out", "think", "cost_usd", "ms")
# by_task.<task>.flex (docs/flex-paygo-plan.md): the part of the task's calls Flex PayGo served, only
# when there was one. Its tokens are already counted in the task's own; cost_at bills them at FLEX_DISCOUNT.
TASK_FLEX_KEYS = ("calls", "in", "cached", "out", "think")
# A Flex-served call's share of the list price. Mirrors app/llm/client.FLEX_DISCOUNT (this module imports
# no app code; tests/test_flex_paygo.py pins the two equal).
FLEX_DISCOUNT = 0.5
SERVICE_TIERS = ("standard", "flex")  # settings.service_tier: what the run asked for (run --flex)
PROBLEM_KEYS = ("n", "low", "high", "lost")
TIERS = ("strong", "mid", "small")
# The fingerprint (docs/judge-noise-plan.md step 3): how the letters were scored and what the judge saw.
# Added on purpose, with a test pinning them; c0-c4 predate it and have none of these keys (their
# fingerprint is unknown). A checkpoint has all of them or none.
FINGERPRINT_KEYS = ("estimator", "panel_shape", "answer_key_sha")
LETTER_FINGERPRINT_KEYS = ("panel_shape", "packet_sha", "key_sha", "points_by_grader", "problems_each")
ESTIMATORS = ("panel", "ab-mean")  # grading_panel.ESTIMATORS
GRADERS = ("A", "B")
SHAPES = ("A", "AB")
MIXED = "mixed"  # comparable.panel_shape when letters differ (--allow-mixed-panel); each letter keeps its own
EACH_KEYS = ("n", "lost")  # problems_each: one judging's instances and points lost per metric
# What grading_panel's merge (or v2-rescore) puts in a judge record for the fingerprint.
GRADER_FIELDS = ("panel_shape", "packet_sha", "key_sha", "key_current", "points_by_grader", "issues_by_grader",
                 "checklist_by_grader")

# The form every short string value must have. None of them allows a space, so a sentence (a title,
# a quote, a judge's note) can't pass as an ad key, a status or a model name.
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}")
_ROW = re.compile(r"R\d{1,3}[a-z]?")  # the answer key has a lettered row (R1b), as eval_noise allows
_CHECK_ID = re.compile(r"D\d{1,2}[a-z]?")
_CHECK_VALUES = ("Y", "N", "mixed")
_CREATED = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d")
_SHA = re.compile(r"[0-9a-f]{64}")
_CP_ID = re.compile(r"c\d+")
_SHAPE = re.compile("|".join(SHAPES))


def _fail(where: str, why: str):
    raise CheckpointError(f"privacy guard: {where}: {why}")


def _keys(d, allowed: tuple, where: str, exact: bool = False) -> None:
    if not isinstance(d, dict):
        _fail(where, "must be an object")
    extra = set(d) - set(allowed)
    if extra:
        _fail(where, f"key(s) outside the allowlist: {sorted(extra)}")
    if exact and set(d) != set(allowed):
        _fail(where, f"missing key(s): {sorted(set(allowed) - set(d))}")


def _name(v, where: str, pattern: re.Pattern = _NAME, nullable: bool = False) -> None:
    if v is None and nullable:
        return
    if not isinstance(v, str) or not pattern.fullmatch(v):
        _fail(where, f"{v!r} is not a plain name (letters, digits, - _ . : + only)")


def _number(v, where: str, nullable: bool = False) -> None:
    if v is None and nullable:
        return
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        _fail(where, f"{v!r} is not a number")


def _flag(v, where: str, nullable: bool = False) -> None:
    if v is None and nullable:
        return
    if not isinstance(v, bool):
        _fail(where, f"{v!r} is not true / false")


def check_allowlist(cp: dict) -> None:
    """Refuse a checkpoint with any key outside the allowlist, or any value not of its field's form.
    Free text is allowed only in `note` and `rule`, which the owner types on the command line."""
    _keys(cp, TOP_KEYS + GATE_KEYS, "checkpoint")
    if set(TOP_KEYS) - set(cp):
        _fail("checkpoint", f"missing key(s): {sorted(set(TOP_KEYS) - set(cp))}")
    gated = [k for k in GATE_KEYS if k in cp]
    if gated:
        if len(gated) != len(GATE_KEYS):
            _fail("checkpoint", f"the gate keys come together: {GATE_KEYS}")
        _name(cp["gate"], "gate", _GATE_VERSION)
        if cp["floors_below"] is not None:
            if not isinstance(cp["floors_below"], list):
                _fail("floors_below", "must be a list of floor ids or null")
            for f in cp["floors_below"]:
                _name(f, "floors_below", _FLOOR_ID)
    _name(cp["id"], "id", _CP_ID)
    if not isinstance(cp["created"], str) or not _CREATED.fullmatch(cp["created"]):
        _fail("created", f"{cp['created']!r} is not YYYY-MM-DDTHH:MM:SS")
    if cp["kind"] not in KINDS:
        _fail("kind", repr(cp["kind"]))
    _name(cp["experiment"], "experiment")
    for f in ("note", "rule"):
        if not isinstance(cp[f], str):
            _fail(f, "must be text")
    for f in ("parent", "aa_of", "replaces"):
        _name(cp[f], f, _CP_ID, nullable=True)
    _flag(cp["kept"], "kept")
    if cp["verdict"] not in VERDICTS:
        _fail("verdict", repr(cp["verdict"]))

    c = cp["comparable"]
    _keys(c, COMPARABLE_KEYS + FINGERPRINT_KEYS, "comparable")
    for f in ("set", "split", "judge"):
        if f in c:
            _name(c[f], f"comparable.{f}", nullable=True)
    if "scorer_sha256" in c:
        _name(c["scorer_sha256"], "comparable.scorer_sha256", _SHA)
    if "judgings" in c:
        _number(c["judgings"], "comparable.judgings")
    fp = fingerprinted(cp)
    if fp:
        missing = [f for f in FINGERPRINT_KEYS if f not in c]
        if missing:
            _fail("comparable", f"a fingerprint needs all of {FINGERPRINT_KEYS}; missing {missing}")
        if c["estimator"] not in ESTIMATORS:
            _fail("comparable.estimator", repr(c["estimator"]))
        if c["panel_shape"] not in (*SHAPES, MIXED):
            _fail("comparable.panel_shape", repr(c["panel_shape"]))
        _name(c["answer_key_sha"], "comparable.answer_key_sha", _SHA)

    s = cp["settings"]
    _keys(s, SETTINGS_KEYS, "settings")
    for f in ("run", "commit", "engine"):
        if f in s:
            _name(s[f], f"settings.{f}", nullable=True)
    if "service_tier" in s and s["service_tier"] not in SERVICE_TIERS:
        _fail("settings.service_tier", repr(s["service_tier"]))
    for i, judging in enumerate(s.get("judge_tags", [])):
        if not isinstance(judging, list) or not judging:
            _fail(f"settings.judge_tags[{i}]", "must be a non-empty list")
        for tag in judging:
            _name(tag, f"settings.judge_tags[{i}]")
    for i, b in enumerate(s.get("judge_backends", [])):
        _name(b, f"settings.judge_backends[{i}]")
    if "rejudged" in s and not isinstance(s["rejudged"], list):
        _fail("settings.rejudged", "must be a list")
    for i, sw in enumerate(s.get("rejudged", [])):
        _keys(sw, REJUDGED_KEYS, f"settings.rejudged[{i}]", exact=True)
        for f in REJUDGED_KEYS:
            _name(sw[f], f"settings.rejudged[{i}].{f}")
    for f in ("models", "thinking"):
        _keys(s.get(f, {}), TIERS, f"settings.{f}")
        for tier, v in s.get(f, {}).items():
            _name(v, f"settings.{f}.{tier}", nullable=True)
    for model, price in s.get("prices_seen", {}).items():
        _name(model, "settings.prices_seen")
        if not isinstance(price, list) or len(price) != 3:
            _fail(f"settings.prices_seen.{model}", "must be [input, output, cached]")
        for p in price:
            _number(p, f"settings.prices_seen.{model}")
    hand = s.get("given_by_hand", [])
    if not isinstance(hand, list) or any(h not in HAND_SETTINGS for h in hand):
        _fail("settings.given_by_hand", f"{hand!r} must be a list of {HAND_SETTINGS}")

    _keys(cp["totals"], TOTALS_KEYS, "totals")
    for f, v in cp["totals"].items():
        _number(v, f"totals.{f}", nullable=True)

    if not isinstance(cp["letters"], list):
        _fail("letters", "must be a list")
    for row in cp["letters"]:
        _check_letter(row, fp)

    if not isinstance(cp["measures"], dict):
        _fail("measures", "must be an object")
    for name, v in cp["measures"].items():
        _name(name, "measures")
        _number(v, f"measures.{name}")


def fingerprinted(cp: dict) -> bool:
    """A checkpoint made after judge-noise plan step 3 (it says how it was scored); c0-c4 are not."""
    return any(f in cp.get("comparable", {}) for f in FINGERPRINT_KEYS)


def _check_letter(row: dict, fingerprint: bool = False) -> None:
    _keys(row, LETTER_KEYS + (LETTER_FINGERPRINT_KEYS if fingerprint else ()), "letter", exact=True)
    _name(row["key"], "letter.key")
    where = f"letter {row['key']}"
    if fingerprint:
        _name(row["panel_shape"], f"{where}.panel_shape", _SHAPE, nullable=True)
        for f in ("packet_sha", "key_sha"):
            _name(row[f], f"{where}.{f}", _SHA, nullable=True)
        _keys(row["points_by_grader"], GRADERS, f"{where}.points_by_grader")
        for g, ps in row["points_by_grader"].items():
            if not isinstance(ps, list):
                _fail(f"{where}.points_by_grader.{g}", "must be a list")
            for p in ps:
                _number(p, f"{where}.points_by_grader.{g}")
        if not isinstance(row["problems_each"], list):
            _fail(f"{where}.problems_each", "must be a list")
        for each in row["problems_each"]:
            _keys(each, lp.METRICS, f"{where}.problems_each", exact=True)
            for metric, p in each.items():
                _keys(p, EACH_KEYS, f"{where}.problems_each.{metric}", exact=True)
                for f in EACH_KEYS:
                    _number(p[f], f"{where}.problems_each.{metric}.{f}")
    _flag(row["relevant"], f"{where}.relevant", nullable=True)
    _name(row["status"], f"{where}.status", nullable=True)
    _flag(row["clean"], f"{where}.clean", nullable=True)
    for f in ("drafts", "seconds", "cost_usd", "words", "stock_hits", "points"):
        _number(row[f], f"{where}.{f}", nullable=True)
    for task, t in row["by_task"].items():
        _name(task, f"{where}.by_task")
        _keys(t, TASK_KEYS + ("flex",), f"{where}.by_task.{task}")
        if set(TASK_KEYS) - set(t):
            _fail(f"{where}.by_task.{task}", f"missing key(s): {sorted(set(TASK_KEYS) - set(t))}")
        _name(t["model"], f"{where}.by_task.{task}.model")
        for f in TASK_KEYS[1:]:
            _number(t[f], f"{where}.by_task.{task}.{f}")
        if "flex" in t:
            _keys(t["flex"], TASK_FLEX_KEYS, f"{where}.by_task.{task}.flex", exact=True)
            for f in TASK_FLEX_KEYS:
                _number(t["flex"][f], f"{where}.by_task.{task}.flex.{f}")
    if not isinstance(row["points_each"], list):
        _fail(f"{where}.points_each", "must be a list")
    for p in row["points_each"]:
        _number(p, f"{where}.points_each")
    for metric, p in row["problems"].items():
        if metric not in lp.METRICS:
            _fail(f"{where}.problems", f"{metric!r} is not a letter_points metric")
        _keys(p, PROBLEM_KEYS, f"{where}.problems.{metric}", exact=True)
        for f in PROBLEM_KEYS:
            _number(p[f], f"{where}.problems.{metric}.{f}")
    for r in row["missed_row_ids"]:
        _name(r, f"{where}.missed_row_ids", _ROW)
    for cid, v in row["checklist"].items():
        _name(cid, f"{where}.checklist", _CHECK_ID)
        if v not in _CHECK_VALUES:
            _fail(f"{where}.checklist.{cid}", f"{v!r} is not one of {_CHECK_VALUES}")


# ---------------------------------------------------------------------------
# Building a checkpoint (plan §1, §3.1, §3.5)
# ---------------------------------------------------------------------------
def _row_num(row_id: str) -> tuple[int, str]:
    """Sort key: R2 < R10, and R1 < R1b < R2."""
    if not _ROW.fullmatch(row_id):
        return (10**6, row_id)
    digits = row_id[1:].rstrip("abcdefghijklmnopqrstuvwxyz")
    return (int(digits), row_id[1 + len(digits):])


def resolve_parent(existing: list[dict], kind: str, parent: str | None, aa_of: str | None) -> str | None:
    """D5: the last kept checkpoint of the same kind, never a failed one. An A/A checkpoint's parent
    is the checkpoint it repeats. A/A checkpoints are never a default parent: they repeat, not change."""
    by_id = {c["id"]: c for c in existing}
    if aa_of is not None:
        if aa_of not in by_id:
            raise CheckpointError(f"--aa-of {aa_of}: no such checkpoint")
        if by_id[aa_of]["kind"] != "letters" or kind != "letters":
            raise CheckpointError("an A/A checkpoint repeats a letters checkpoint")
        if parent is not None and parent != aa_of:
            raise CheckpointError(f"an A/A checkpoint's parent is the one it repeats ({aa_of}), not {parent}")
        return aa_of
    if parent is not None:
        if parent not in by_id:
            raise CheckpointError(f"--parent {parent}: no such checkpoint")
        if not by_id[parent]["kept"]:
            raise CheckpointError(f"--parent {parent} is not kept; a new checkpoint is measured against what is "
                                  "in use (plan D5)")
        return parent
    kept = [c for c in existing if c["kept"] and c["kind"] == kind and c["aa_of"] is None]
    return kept[-1]["id"] if kept else None


def _common(existing: list[dict], *, kind: str, experiment: str, note: str, kept: bool, verdict: str, rule: str,
            parent: str | None, aa_of: str | None, replaces: str | None, created: str | None) -> dict:
    if verdict not in VERDICTS:
        raise CheckpointError(f"verdict must be one of {VERDICTS}, not {verdict!r}")
    if verdict != "none" and not rule.strip():
        raise CheckpointError("a pass / fail verdict needs the --rule it was judged against (plan D10)")
    if replaces is not None and replaces not in {c["id"] for c in existing}:
        raise CheckpointError(f"--replaces {replaces}: no such checkpoint")
    return {
        "id": f"c{len(existing)}",
        "created": created or datetime.datetime.now().isoformat(timespec="seconds"),
        "kind": kind, "experiment": experiment, "note": note,
        "parent": resolve_parent(existing, kind, parent, aa_of),
        "kept": kept, "verdict": verdict, "rule": rule, "aa_of": aa_of, "replaces": replaces,
    }


def _is_current(rec: dict, key: str, current: dict[str, str] | None) -> bool:
    """Was this letter judged under the answer key it is scored against now? The saved `key_current`
    is set once, at merge time; with `current` (key -> SHA-256 of today's key block) the record's
    `key_sha` must also match it, so a key changed after the merge is caught (judge-noise plan step 6)."""
    if rec.get("key_current") is not True:
        return False
    return current is None or key not in current or rec.get("key_sha") == current[key]


# What every half of a run split into parallel halves must share: the same code, settings and split.
HALF_FIELDS = ("engine", "strong_model", "split", "models", "thinking", "commit", "service_tier")


def _joined_commits(metas: list[dict]) -> str | None:
    """Every commit the halves were written from, in order, joined with "+" as a resumed run records
    them ("abc1234+def5678"); unknown if any half's commit is unknown."""
    commits = [m.get("commit") for m in metas]
    if any(c is None for c in commits):
        return None
    return "+".join(dict.fromkeys(part for c in commits for part in c.split("+")))


def join_run_halves(metas: list[dict], mixed_commits: bool = False) -> dict:
    """One run.json from the halves of a run made as parallel letter runs (each with its own label and
    different ads). They must agree on every HALF_FIELDS value and cover different ads; the joined run's
    id is the halves' ids joined with "+" (a plain name for the privacy guard), and it keeps them in
    `halves` so each judge record can belong to any half.

    `mixed_commits` (checkpoint --mixed-commits, given by hand) lets the halves differ in commit only,
    e.g. a half resumed after a commit that changed no letter (docs/flex-paygo-plan.md, 2026-12-10).
    The joined run then records every commit, never one of them."""
    if len(metas) < 2:
        raise CheckpointError("joining run halves needs at least two runs")
    first = metas[0]
    fields = [f for f in HALF_FIELDS if not (mixed_commits and f == "commit")]
    for m in metas[1:]:
        odd = [f for f in fields if m.get(f) != first.get(f)]
        if odd:
            raise CheckpointError(f"run halves {first['run_id']} and {m['run_id']} differ in {', '.join(odd)}: "
                                  "they are not one run")
    seen: dict[str, str] = {}
    for m in metas:
        for r in m["results"]:
            if r["key"] in seen:
                raise CheckpointError(f"run halves {seen[r['key']]} and {m['run_id']} both have {r['key']}; "
                                      "halves must cover different ads")
            seen[r["key"]] = m["run_id"]
    ids = [m["run_id"] for m in metas]
    joined = {**first, "commit": _joined_commits(metas)} if mixed_commits else first
    return {**joined, "run_id": "+".join(ids), "halves": ids,
            "created_at": min(m.get("created_at") or "" for m in metas) or None,
            "results": [r for m in metas for r in m["results"]]}


def _join(judging: list[tuple[str, dict]], run_ids: list[str], frozen: dict,
          current: dict[str, str] | None = None) -> tuple[dict, str, list[dict]]:
    """One judging from one or more tags (halves covering different letters). Checks every record's
    judge block against the frozen judge, and that no two halves cover the same ad, with one
    exception (judge-noise plan step 6): when `current` is given and exactly one of the two records
    was judged under today's answer key, that re-judge replaces the stale one. Returns
    (key -> record, backend, swaps), swaps = [{"key", "stale", "by"}] (tags)."""
    want = frozen["version"]
    joined: dict[str, dict] = {}
    owner: dict[str, str] = {}
    swaps: list[dict] = []
    backends = set()
    for tag, data in judging:
        for key, rec in data.items():
            if key in joined:
                old_now, new_now = (_is_current(r, key, current) for r in (joined[key], rec))
                if current is None or old_now == new_now:
                    raise CheckpointError(f"judge tags {owner[key]} and {tag} both cover {key}; halves joined with a "
                                          "comma must cover different letters (a re-judge may replace a letter "
                                          "only when the other was judged under an older answer key)")
                if old_now:  # the earlier half is the re-judge: keep it, the stale record is dropped
                    swaps.append({"key": key, "stale": tag, "by": owner[key]})
                    continue
                swaps.append({"key": key, "stale": owner[key], "by": tag})
            if rec.get("run") not in (None, *run_ids):
                raise CheckpointError(f"judge-{tag}.json's {key} is a letter of run {rec.get('run')}, "
                                      f"not {' or '.join(run_ids)}")
            blocks = rec.get("judge") or []
            if not blocks:
                raise CheckpointError(f"judge-{tag}.json's {key} has no judge block")
            for b in blocks:
                diff = sorted(f for f in set(want) | set(b) if want.get(f) != b.get(f))
                if diff:
                    raise CheckpointError(f"judge-{tag}.json's {key} was not judged by frozen judge "
                                          f"{frozen['name']}: {', '.join(diff)} differ")
                backends.add(b["backend"])
            joined[key], owner[key] = rec, tag
    if len(backends) != 1:
        raise CheckpointError(f"one judging must use one backend, not {sorted(backends)}")
    return joined, backends.pop(), swaps


def _readd(rec: dict, tag: str, key: str) -> dict[str, list[str]]:
    """D12: re-add the saved problem list with the scorer; it must give the saved points (and the
    saved per-metric levels). Returns the scorer's by_metric."""
    try:
        points, by_metric = lp.score(rec["issues"]), lp.by_metric(rec["issues"])
    except (KeyError, ValueError) as e:
        raise CheckpointError(f"judge-{tag}.json's {key}: the scorer can't read its problem list ({e})") from e
    if points != rec.get("points"):
        raise CheckpointError(f"judge-{tag}.json's {key}: the scorer gives {points}, the file says "
                              f"{rec.get('points')}; scripts/letter_points.py has changed since it was judged (D12)")
    if "by_metric" in rec and by_metric != rec["by_metric"]:
        raise CheckpointError(f"judge-{tag}.json's {key}: the scorer's problem levels differ from the file's (D12)")
    return by_metric


def _readd_graders(rec: dict, tag: str, key: str) -> dict[str, tuple[float, dict]]:
    """D12 per grader: each grader's saved problem list must re-add to that grader's saved points.
    Returns grader -> (points, by_metric)."""
    out = {}
    for g, issues in rec["issues_by_grader"].items():
        try:
            points, by_metric = lp.score(issues), lp.by_metric(issues)
        except (KeyError, ValueError) as e:
            raise CheckpointError(f"judge-{tag}.json's {key}: the scorer can't read grader {g}'s problem list "
                                  f"({e})") from e
        if points != rec["points_by_grader"].get(g):
            raise CheckpointError(f"judge-{tag}.json's {key}: grader {g}'s problems give {points}, the file says "
                                  f"{rec['points_by_grader'].get(g)}; scripts/letter_points.py has changed since it "
                                  "was judged (D12)")
        out[g] = (points, by_metric)
    return out


def _missed_by_graders(rec: dict) -> set[str]:
    return {str(i["row"]) for issues in rec["issues_by_grader"].values() for i in lp.present(issues)
            if i["metric"] == "missed_row"}


def _mean_problems(problems: list[dict]) -> dict[str, dict]:
    return {m: {f: _mean([p[m][f] for p in problems]) for f in PROBLEM_KEYS} for m in lp.METRICS}


def _letter_fingerprint(key: str, recs: list[tuple], by_grader: dict[str, list[float]],
                        problems: list[dict], current: dict[str, str] | None = None) -> dict:
    """One letter's fingerprint over its judgings. Averaged judgings must be repeats of the same input
    under the answer key the letter is scored against, by the same panel shape; else refused."""
    def tags(judging):
        return "+".join(t for t, _ in judging)

    shapes = {rec["panel_shape"] for _, rec in recs}
    if len(shapes) > 1:
        raise CheckpointError(f"{key}'s judgings have different panel shapes ({', '.join(sorted(shapes))}); an "
                              "average is over judgings of one shape")
    stale = [tags(j) for j, rec in recs if not _is_current(rec, key, current)]
    if stale:
        raise CheckpointError(f"{key} was judged under an older answer key than it is scored against (judging "
                              f"{', '.join(stale)}): re-judge it under the current key (judge-noise plan step 6)")
    if len({rec["key_sha"] for _, rec in recs}) > 1:
        raise CheckpointError(f"{key}'s judgings were judged under different answer keys; an average is over "
                              "repeats of the same input")
    if len({rec["packet_sha"] for _, rec in recs}) > 1:
        raise CheckpointError(f"{key}'s judgings saw different inputs (packet_sha differs); an average is over "
                              "repeats of the same input")
    rec = recs[0][1]
    return {"panel_shape": rec["panel_shape"], "packet_sha": rec["packet_sha"], "key_sha": rec["key_sha"],
            "points_by_grader": {g: by_grader[g] for g in GRADERS if g in by_grader},
            "problems_each": [{m: {f: p[m][f] for f in EACH_KEYS} for m in lp.METRICS} for p in problems]}


def answer_key_sha(letters: list[dict]) -> str:
    """One hash of the answer keys a checkpoint's letters were judged under (each letter's key_sha)."""
    pairs = sorted((r["key"], r["key_sha"]) for r in letters if r.get("key_sha"))
    return hashlib.sha256(json.dumps(pairs).encode("utf-8")).hexdigest()


def _problems(by_metric: dict[str, list[str]]) -> dict[str, dict]:
    out = {}
    for m in lp.METRICS:
        levels = by_metric.get(m, [])
        low, high = levels.count("low"), levels.count("high")
        out[m] = {"n": low + high, "low": low, "high": high,
                  "lost": round(low * lp.VALUES[m][0] + high * lp.VALUES[m][1], 4)}
    return out


def _merge_checklists(checklists: list[dict]) -> dict[str, str]:
    """One Y/N per checklist item. With several judgings: their answer when they all agree, else
    "mixed" (the plan does not average a Y/N; Decision log 2026-11-25)."""
    out = {}
    for cid in sorted({cid for c in checklists for cid in c}):
        answers = {c.get(cid) for c in checklists}
        out[cid] = answers.pop() if len(answers) == 1 else "mixed"
    return out


def _mean(values: list[float], places: int = 4) -> float:
    return round(sum(values) / len(values), places)


def _by_task(rows: list[dict]) -> dict[str, dict]:
    """llm_usage rows of one letter -> task -> summed tokens, cost and time (letter_lab._cost_rows,
    per letter instead of per run)."""
    out: dict[str, dict] = {}
    for u in rows:
        t = out.setdefault(u["task"], {"model": u["model"], "calls": 0, "in": 0, "cached": 0, "out": 0,
                                       "think": 0, "cost_usd": 0.0, "ms": 0})
        if t["model"] != u["model"]:
            raise CheckpointError(f"task {u['task']} used two models in one letter ({t['model']}, {u['model']}); "
                                  "a checkpoint row keeps one model per task")
        t["calls"] += 1
        tokens = (("in", "input_tokens"), ("cached", "cached_tokens"), ("out", "output_tokens"),
                  ("think", "thinking_tokens"))
        for f, src in (*tokens, ("ms", "duration_ms")):
            t[f] += int(u.get(src) or 0)
        t["cost_usd"] += float(u.get("cost_usd") or 0)
        if u.get("service_tier") == "flex":
            fx = t.setdefault("flex", dict.fromkeys(TASK_FLEX_KEYS, 0))
            fx["calls"] += 1
            for f, src in tokens:
                fx[f] += int(u.get(src) or 0)
    for t in out.values():
        t["cost_usd"] = round(t["cost_usd"], 6)
    return dict(sorted(out.items()))


def build_letters_checkpoint(existing: list[dict], *, run_meta: dict, judgings: list[list[tuple[str, dict]]],
                             frozen_judge: dict, usage: list[dict], ads: dict[str, dict], scorer_sha256: str,
                             prices: dict, thinking: dict, commit: str, set_name: str, experiment: str,
                             kept: bool, note: str = "", verdict: str = "none", rule: str = "",
                             parent: str | None = None, aa_of: str | None = None, replaces: str | None = None,
                             allow_test: bool = False, created: str | None = None,
                             given_by_hand: tuple | list = (), estimator: str = "panel",
                             allow_mixed_panel: bool = False, current_key_sha: dict[str, str] | None = None) -> dict:
    """A `letters` checkpoint from a run's run.json, its judging(s) and its llm_usage rows.

    judgings: one list per judging (D11), each a list of (tag, judge-<tag>.json) halves.
    usage: llm_usage rows of the run's letter runs (run_id, task, tier, model, tokens, cost, ms).
    ads: letter_lab._v2_ads(), key -> {"side", "relevant", ...}.
    commit / thinking: what the run used; None / {} = unknown (D13: never today's values).
    given_by_hand: which of them the owner typed in (D13), not read from run.json.
    estimator: panel (the adjudicated final answer) or ab-mean (the mean of graders A and B; judge-noise
    plan D1). When every judge record has the per-grader fields (grading_panel's merge or v2-rescore),
    the checkpoint is fingerprinted (judge-noise plan step 3); ab-mean needs them.
    current_key_sha: key -> SHA-256 of the answer key the letter is scored against now (grading_panel's
    checklist block). Given, a letter judged under another key is stale even if its saved flag says
    current, and a re-judge joined after it with a comma replaces it (recorded in settings.rejudged).
    Raises CheckpointError on every refusal of plan §3.1; builds every row from the allowlist."""
    bad = [h for h in given_by_hand if h not in HAND_SETTINGS]
    if bad:
        raise CheckpointError(f"given_by_hand: {bad} are not settings that can be typed in {HAND_SETTINGS}")
    if estimator not in ESTIMATORS:
        raise CheckpointError(f"estimator must be one of {ESTIMATORS}, not {estimator!r}")
    run_id = run_meta["run_id"]
    results = run_meta["results"]
    if not judgings:
        raise CheckpointError("a letters checkpoint needs at least one --judge")
    test_keys = [r["key"] for r in results if ads.get(r["key"], {}).get("side") == "test"]
    if (run_meta.get("split") == "test" or test_keys) and not allow_test:
        raise CheckpointError(f"{run_id} has test-split letters ({len(test_keys)}); the test split stays closed "
                              "until the end of the project. Give --allow-test only for that final run")

    joined, backends, rejudged = [], [], []
    for judging in judgings:
        j, backend, swaps = _join(judging, run_meta.get("halves") or [run_id], frozen_judge, current_key_sha)
        joined.append(j)
        backends.append(backend)
        rejudged += swaps
    run_keys = {r["key"] for r in results}
    for judging, j in zip(judgings, joined):
        stray = sorted(set(j) - run_keys)
        if stray:
            raise CheckpointError(f"judging {'+'.join(t for t, _ in judging)} covers {stray[0]}, which is not a "
                                  f"letter of {run_id}")

    lacking = sorted({t for judging, j in zip(judgings, joined) for t, data in judging
                      if any(not all(f in rec for f in GRADER_FIELDS) for rec in data.values())})
    fingerprint = not lacking
    if estimator == "ab-mean" and lacking:
        raise CheckpointError(f"--estimator ab-mean needs each grader's own points in the judge file; "
                              f"{', '.join(lacking)} has none: run `grading_panel.py v2-rescore {' '.join(lacking)}`")
    if estimator == "panel":
        odd = sorted({t for judging in judgings for t, data in judging
                      if any(rec.get("estimator") == "ab-mean" for rec in data.values())})
        if odd:
            raise CheckpointError(f"{', '.join(odd)} was merged with --estimator ab-mean: it has no panel score; "
                                  "give --estimator ab-mean")

    usage_by_run: dict[int, list[dict]] = {}
    for u in usage:
        usage_by_run.setdefault(u["run_id"], []).append(u)

    letters = []
    for r in results:
        key = r["key"]
        has_draft = "error" not in r and (r.get("drafts") or 0) > 0
        recs = [(judging, j[key]) for judging, j in zip(judgings, joined) if key in j]
        if recs and len(recs) != len(joined):
            missing = next('+'.join(t for t, _ in g) for g, j in zip(judgings, joined) if key not in j)
            raise CheckpointError(f"{key} is missing from judging {missing}; an average must be over the same "
                                  "judgings for every letter (plan §3.1)")
        if has_draft and not recs:
            raise CheckpointError(f"{key} has a draft but no judging covers it")
        by_task = _by_task(usage_by_run.get(r.get("letter_run_id"), []))
        row = {
            "key": key, "relevant": ads.get(key, {}).get("relevant"),
            "status": r.get("status") or ("error" if "error" in r else None),
            "clean": r.get("clean"), "drafts": r.get("drafts"),
            "seconds": round(float(r.get("seconds") or 0), 1),
            "cost_usd": round(sum(t["cost_usd"] for t in by_task.values()), 6),
            "by_task": by_task,
            "words": None, "stock_hits": None, "points": None, "points_each": [], "problems": {},
            "missed_row_ids": [], "checklist": {},
        }
        if fingerprint:
            row |= {"panel_shape": None, "packet_sha": None, "key_sha": None, "points_by_grader": {},
                    "problems_each": []}
        if recs:
            each, problems, missed, checklists = [], [], set(), []
            by_grader: dict[str, list[float]] = {}
            for judging, rec in recs:
                tag = next(t for t, data in judging if key in data)
                graders = _readd_graders(rec, tag, key) if fingerprint else {}
                for g, (p, _) in graders.items():
                    by_grader.setdefault(g, []).append(p)
                if estimator == "ab-mean":
                    if rec["panel_shape"] != "AB":
                        raise CheckpointError(f"judge-{tag}.json's {key} has grader(s) {rec['panel_shape']} only; "
                                              "the A/B mean needs graders A and B")
                    problems.append(_mean_problems([_problems(bm) for _, bm in graders.values()]))
                    each.append(_mean([p for p, _ in graders.values()]))
                    missed |= _missed_by_graders(rec)
                    checklists += list(rec["checklist_by_grader"].values())
                    continue
                problems.append(_problems(_readd(rec, tag, key)))
                each.append(float(rec["points"]))
                missed |= {str(m) for m in rec.get("missed_rows", [])}
                checklists.append(rec.get("checklist", {}))
            if fingerprint:
                row |= _letter_fingerprint(key, recs, by_grader, problems, current_key_sha)
            for f in ("words", "stock_hits"):  # code-set from the letter itself: the same in every judging
                seen = {rec.get(f) for _, rec in recs}
                if len(seen) != 1:
                    raise CheckpointError(f"{key}: the judgings disagree on {f} ({sorted(map(str, seen))}), so "
                                          "they did not judge the same letter")
                row[f] = seen.pop()
            row["points_each"] = each
            row["points"] = _mean(each)
            row["problems"] = {m: {f: _mean([p[m][f] for p in problems]) for f in PROBLEM_KEYS} for m in lp.METRICS}
            row["missed_row_ids"] = sorted(missed, key=_row_num)
            row["checklist"] = _merge_checklists(checklists)
        letters.append(row)

    judged = [x for x in letters if x["points"] is not None]
    models: dict[str, set] = {}
    for u in usage:
        if u["run_id"] in {r.get("letter_run_id") for r in results}:
            models.setdefault(u["tier"], set()).add(u["model"])
    used = sorted({t["model"] for x in letters for t in x["by_task"].values()})
    cp = _common(existing, kind="letters", experiment=experiment, note=note, kept=kept, verdict=verdict, rule=rule,
                 parent=parent, aa_of=aa_of, replaces=replaces, created=created)
    cp |= {
        "comparable": {"set": set_name, "split": run_meta.get("split"), "judge": frozen_judge["name"],
                       "scorer_sha256": scorer_sha256, "judgings": len(judgings)},
        "settings": {
            "run": run_id, "judge_tags": [[t for t, _ in g] for g in judgings], "judge_backends": backends,
            "commit": commit, "engine": run_meta.get("engine"),
            "models": {t: "+".join(sorted(models[t])) for t in TIERS if t in models},
            "thinking": {t: thinking[t] for t in TIERS if t in thinking},
            "prices_seen": {m: list(prices[m]) for m in used if m in prices},
            "given_by_hand": [h for h in HAND_SETTINGS if h in given_by_hand],
        } | ({"rejudged": rejudged} if rejudged else {})
          | ({"service_tier": run_meta["service_tier"]} if run_meta.get("service_tier") else {}),
        "totals": {"letters": len(letters), "cost_usd": round(sum(x["cost_usd"] for x in letters), 6),
                   "seconds": round(sum(x["seconds"] for x in letters), 1),
                   "points_mean": _mean([x["points"] for x in judged]) if judged else None},
        "letters": letters,
        "measures": {},
    }
    if fingerprint:
        shapes = sorted({x["panel_shape"] for x in judged})
        if len(shapes) > 1 and not allow_mixed_panel:
            raise CheckpointError(f"the letters have different panel shapes ({', '.join(shapes)}): some were judged by "
                                  "one grader only. Give --allow-mixed-panel to record each letter's shape")
        cp["comparable"] |= {"estimator": estimator,
                             "panel_shape": shapes[0] if len(shapes) == 1 else MIXED,
                             "answer_key_sha": answer_key_sha(judged)}
    if aa_of is not None:
        _check_aa(cp, next(c for c in existing if c["id"] == aa_of))
    check_allowlist(cp)
    return cp


def _check_aa(cp: dict, orig: dict) -> None:
    """An A/A repeats `orig` with no change, so it must be comparable with it; and a judge-only A/A
    (the same run) must be a fresh judging, or every judge difference is 0 and the noise looks nil."""
    if fingerprinted(cp) != fingerprinted(orig):
        raise CheckpointError(f"an A/A must match the checkpoint it repeats: one of them has a fingerprint "
                              f"(judge-noise plan step 3) and {orig['id'] if fingerprinted(cp) else cp['id']} has none")
    # Fingerprinted: the number of judgings may differ (judge-noise plan D3); T counts each side's.
    # The answer keys are checked letter by letter (key_changes): a failed letter changes answer_key_sha.
    fields = [f for f in COMPARABLE_KEYS + FINGERPRINT_KEYS
              if not (fingerprinted(cp) and f in ("judgings", "answer_key_sha"))]
    for f in fields:
        if cp["comparable"].get(f) != orig["comparable"].get(f):
            raise CheckpointError(f"an A/A must match the checkpoint it repeats: comparable.{f} is "
                                  f"{cp['comparable'].get(f)!r}, {orig['id']} has {orig['comparable'].get(f)!r}")
    changed = key_changes(orig, cp)
    if changed:
        raise CheckpointError(f"an A/A must be judged under the same answer key as {orig['id']}; it differs for "
                              f"{', '.join(changed)}")
    s, o = cp["settings"], orig["settings"]
    if s["run"] == o.get("run"):
        shared = {t for g in s["judge_tags"] for t in g} & {t for g in o.get("judge_tags", []) for t in g}
        if shared:
            raise CheckpointError(f"a judge-only A/A (same run as {orig['id']}) needs a fresh judging; "
                                  f"{sorted(shared)} judged {orig['id']} already")


def build_measure_checkpoint(existing: list[dict], *, experiment: str, values: dict[str, float], commit: str,
                             kept: bool, note: str = "", verdict: str = "none", rule: str = "",
                             parent: str | None = None, replaces: str | None = None,
                             created: str | None = None) -> dict:
    """A `measure` checkpoint (E1, E6 and the like): no letters, the experiment's own named numbers."""
    if not values:
        raise CheckpointError("a measure checkpoint needs at least one --value NAME=NUMBER")
    cp = _common(existing, kind="measure", experiment=experiment, note=note, kept=kept, verdict=verdict, rule=rule,
                 parent=parent, aa_of=None, replaces=replaces, created=created)
    cp |= {"comparable": {}, "settings": {"commit": commit}, "totals": {}, "letters": [],
           "measures": {k: float(v) for k, v in values.items()}}
    check_allowlist(cp)
    return cp


def parse_values(pairs: list[str]) -> dict[str, float]:
    """--value NAME=NUMBER, repeated."""
    out = {}
    for p in pairs:
        name, sep, num = p.partition("=")
        if not sep:
            raise CheckpointError(f"--value {p!r}: expected NAME=NUMBER")
        try:
            out[name.strip()] = float(num)
        except ValueError as e:
            raise CheckpointError(f"--value {p!r}: {num!r} is not a number") from e
    return out


# ---------------------------------------------------------------------------
# Pairing and stats (plan §3.2 - §3.5). Pure: checkpoints and a price table in, numbers out.
# ---------------------------------------------------------------------------
# Who produces a measure decides which A/A can be its noise reference (D14): the judge's measures
# (points, problems) move when the same letters are judged again; the writer's (cost, time, drafts)
# only move when new letters are written.
JUDGE, WRITER = "judge", "writer"
MEASURES: tuple[tuple[str, str], ...] = (
    ("points", JUDGE), ("cost_today", WRITER), ("cost_usd", WRITER), ("seconds", WRITER), ("drafts", WRITER),
    *((f"{m}.{f}", JUDGE) for m in lp.METRICS for f in ("n", "lost")),
)
MEASURE_KIND = dict(MEASURES)
WITHIN, BEYOND, NO_REF = "within noise", "beyond noise", "no noise reference yet"
JUDGE_ONLY, WRITER_JUDGE = "judge-only", "writer+judge"
_EPS = 1e-9


def _tokens_cost(t: dict, price) -> float:
    p_in, p_out, p_cached = price
    fresh = max(0, t["in"] - t["cached"])
    return (fresh * p_in + t["cached"] * p_cached + (t["out"] + t["think"]) * p_out) / 1_000_000


def task_cost_at(task: dict, prices: dict) -> float | None:
    """One task's cost at a price table (USD per 1M tokens: input, output, cached input). Input
    tokens include the cached ones; thinking bills as output (client.estimate_cost_usd's rule).
    The calls Flex PayGo served (``task["flex"]``) bill at FLEX_DISCOUNT of the price.
    None when the table has no price for the model: a cost is never guessed."""
    price = prices.get(task["model"])
    if price is None:
        return None
    full = _tokens_cost(task, price)
    if "flex" in task:
        full -= (1 - FLEX_DISCOUNT) * _tokens_cost(task["flex"], price)
    return full


def flex_share(cp: dict) -> float | None:
    """The share of a checkpoint's model calls that Flex PayGo served; None when it has no calls."""
    calls = flex = 0
    for row in cp["letters"]:
        for t in row["by_task"].values():
            calls += t["calls"]
            flex += t.get("flex", {}).get("calls", 0)
    return flex / calls if calls else None


def cost_at(row: dict, prices: dict) -> float | None:
    """A letter's cost recomputed from its by_task tokens at `prices` (plan §3.4)."""
    costs = [task_cost_at(t, prices) for t in row["by_task"].values()]
    return None if any(c is None for c in costs) else round(sum(costs), 6)


def value(row: dict, measure: str, prices: dict) -> float | None:
    if measure == "cost_today":
        return cost_at(row, prices)
    if "." in measure:
        metric, field = measure.split(".")
        p = row["problems"].get(metric)
        return None if p is None else p[field]
    return row.get(measure)


def _sd(values: list[float]) -> float | None:
    """Sample standard deviation (n - 1), as plan §9.0's 0.65 was measured."""
    if len(values) < 2:
        return None
    m = sum(values) / len(values)
    return (sum((v - m) ** 2 for v in values) / (len(values) - 1)) ** 0.5


def check_comparable(a: dict, b: dict, allow_unknown: bool = False) -> None:
    """§3.2: `comparable` must match exactly, else refuse and name the field. Two fingerprinted
    checkpoints (judge-noise plan step 3) may differ in judgings (D3: T counts each side's) and are
    checked for the answer key ad by ad (key_changes). One fingerprinted and one not is refused unless
    allow_unknown, which compares on the older fields only."""
    if a["kind"] != b["kind"]:
        raise CheckpointError(f"{a['id']} is a {a['kind']} checkpoint and {b['id']} a {b['kind']} one; "
                              "they can't be compared")
    fa, fb = fingerprinted(a), fingerprinted(b)
    if a["kind"] == "letters" and fa != fb and not allow_unknown:
        unknown = b if fa else a
        raise CheckpointError(f"{a['id']} and {b['id']} are not comparable: {unknown['id']} has no fingerprint (made "
                              "before judge-noise plan step 3, so how it was scored is unknown); give --allow-unknown "
                              "to compare on the older fields only")
    both = fa and fb
    for f in COMPARABLE_KEYS + (FINGERPRINT_KEYS if both else ()):
        if both and f in ("judgings", "answer_key_sha"):
            continue
        x, y = a["comparable"].get(f), b["comparable"].get(f)
        if x != y:
            hint = (" (an average and a single judging mix two noise levels: judge the other side again and "
                    "average it, plan §3.5)") if f == "judgings" else ""
            raise CheckpointError(f"{a['id']} and {b['id']} are not comparable: comparable.{f} is {x!r} vs {y!r}"
                                  + hint)


def key_changes(a: dict, b: dict) -> list[str]:
    """Ads both fingerprinted checkpoints judged whose answer key (key_sha) differs."""
    if not (fingerprinted(a) and fingerprinted(b)):
        return []
    ka = {r["key"]: r["key_sha"] for r in a["letters"] if r.get("key_sha")}
    return sorted(r["key"] for r in b["letters"] if r.get("key_sha") and r["key"] in ka and ka[r["key"]] != r["key_sha"])


def pair(a: dict, b: dict) -> dict:
    """Letters paired by ad key (§3.2). A letter with no draft (no points) on either side is not
    paired; ads on one side only are listed and left out. `relevant` = relevant on both sides."""
    ra, rb = {r["key"]: r for r in a["letters"]}, {r["key"]: r for r in b["letters"]}
    pairs, failed = [], []
    for key, x in ra.items():
        if key in rb:
            y = rb[key]
            if x["points"] is None or y["points"] is None:
                failed.append(key)
            else:
                pairs.append((key, x, y))
    return {
        "pairs": pairs,
        "relevant": [p for p in pairs if p[1]["relevant"] is True and p[2]["relevant"] is True],
        "relevant_disagree": [k for k, x, y in pairs if x["relevant"] != y["relevant"]],
        "only_a": [k for k in ra if k not in rb], "only_b": [k for k in rb if k not in ra],
        "failed": failed,
    }


def diff_stats(pairs: list[tuple], measure: str, prices: dict) -> dict:
    """Mean of A and B, the mean paired difference (B - A), its SD, and ads up / same / down,
    over the pairs where both sides have the measure."""
    vals = [(value(x, measure, prices), value(y, measure, prices)) for _, x, y in pairs]
    vals = [(p, q) for p, q in vals if p is not None and q is not None]
    d = [q - p for p, q in vals]
    n = len(vals)
    return {
        "n": n,
        "a": sum(p for p, _ in vals) / n if n else None,
        "b": sum(q for _, q in vals) / n if n else None,
        "diff": sum(d) / n if n else None,
        "sd": _sd(d),
        "up": sum(1 for x in d if x > _EPS), "same": sum(1 for x in d if abs(x) <= _EPS),
        "down": sum(1 for x in d if x < -_EPS),
    }


def _replaced(checkpoints: list[dict]) -> set[str]:
    return {c["replaces"] for c in checkpoints if c.get("replaces")}


def aa_kind(aa: dict, orig: dict) -> str:
    """D14: the same run judged again = judge-only; new letters with the same settings = writer + judge."""
    return JUDGE_ONLY if aa["settings"].get("run") == orig["settings"].get("run") else WRITER_JUDGE


def aa_pairs(checkpoints: list[dict]) -> list[dict]:
    """Every A/A pair, oldest first, with its kind. A checkpoint a later one replaces is skipped."""
    by_id, gone = {c["id"]: c for c in checkpoints}, _replaced(checkpoints)
    return [{"aa": c, "of": by_id[c["aa_of"]], "kind": aa_kind(c, by_id[c["aa_of"]])}
            for c in checkpoints if c.get("aa_of") and c["id"] not in gone and c["aa_of"] in by_id]


def noise_refs(checkpoints: list[dict], comparable: dict, prices: dict) -> dict:
    """§3.3 / §3.5: the A/A pair each kind of measure is labelled against.

    Judge measures: the most recent writer + judge A/A, else the most recent judge-only one; each
    preferring the same `judgings` and falling back to a single-judging one ("conservative").
    Writer measures: a writer + judge A/A only (a judge-only A/A's letters are the same, so its
    cost / time / drafts differences are all 0). Returns {JUDGE: ref | None, WRITER: ref | None},
    a ref = {"aa", "of", "kind", "conservative", "n", "sd": {measure: s}}."""
    def match(c: dict) -> str | None:
        rest = [f for f in COMPARABLE_KEYS if f != "judgings"]
        if any(c["comparable"].get(f) != comparable.get(f) for f in rest):
            return None
        if c["comparable"].get("judgings") == comparable.get("judgings"):
            return "exact"
        if c["comparable"].get("judgings") == 1:
            return "conservative"  # a single-judging reference for an average: its T is larger
        return None  # a reference less noisy than the comparison would over-claim

    found = {}
    for p in reversed(aa_pairs(checkpoints)):
        how = match(p["aa"])
        if how is not None:
            found.setdefault((p["kind"], how), p)

    def ref(p: dict | None, conservative: bool) -> dict | None:
        if p is None:
            return None
        pairs = pair(p["of"], p["aa"])["pairs"]
        return {"aa": p["aa"]["id"], "of": p["of"]["id"], "kind": p["kind"], "conservative": conservative,
                "n": len(pairs), "sd": {m: diff_stats(pairs, m, prices)["sd"] for m, _ in MEASURES}}

    judge = next(((found[k], k[1] == "conservative") for k in
                  ((WRITER_JUDGE, "exact"), (WRITER_JUDGE, "conservative"), (JUDGE_ONLY, "exact"),
                   (JUDGE_ONLY, "conservative")) if k in found), (None, False))
    # The writer's measures don't depend on how often the letters were judged: no conservative mark.
    writer = found.get((WRITER_JUDGE, "exact")) or found.get((WRITER_JUDGE, "conservative"))
    return {JUDGE: ref(*judge), WRITER: ref(writer, False)}


def noise(stats: dict, measure: str, refs: dict) -> dict:
    """The noise label of one mean difference: T = 2 s / sqrt(n), n = this comparison's pairs.
    s = 0 (the A/A never moved on this measure) gives no reference, never T = 0: 17 letters that
    did not move say little about what a new letter would do (Decision log, step 2)."""
    ref = refs[MEASURE_KIND[measure]]
    out = {"label": NO_REF, "T": None, "s": None, "ref": None, "kind": None, "provisional": False,
           "conservative": False}
    if ref is None or not stats["n"]:
        return out
    s = ref["sd"].get(measure)
    out |= {"ref": f"{ref['aa']} vs {ref['of']}", "kind": ref["kind"], "s": s}
    if not s:
        return out
    t = 2 * s / stats["n"] ** 0.5
    return out | {"label": BEYOND if abs(stats["diff"]) > t else WITHIN, "T": t,
                  "provisional": ref["kind"] == JUDGE_ONLY, "conservative": ref["conservative"]}


def label_text(nz: dict) -> str:
    """The label as the reports print it (§3.3, §3.5)."""
    text = nz["label"]
    if nz["label"] == NO_REF and nz["ref"] is not None:
        text += f" ({nz['ref']} never moved on this measure)"
    if nz["provisional"]:
        text += "; provisional: judge noise only, writer noise not included"
    if nz["conservative"]:
        text += "; conservative: reference from single judgings"
    return text


def task_table(pairs: list[tuple], prices: dict) -> list[dict]:
    """§4.4: per llm_usage task, $ / letter at today's prices and s / letter, A and B, over the
    paired letters (a task a letter didn't run counts 0 for it)."""
    n = len(pairs) or 1
    tasks = sorted({t for _, x, y in pairs for r in (x, y) for t in r["by_task"]})
    out = []
    for task in tasks:
        row = {"task": task}
        for side, i in (("a", 1), ("b", 2)):
            ts = [p[i]["by_task"].get(task) for p in pairs]
            costs = [task_cost_at(t, prices) if t else 0.0 for t in ts]
            row[f"{side}_cost"] = None if any(c is None for c in costs) else sum(costs) / n
            row[f"{side}_s"] = sum(t["ms"] for t in ts if t) / 1000 / n
            row[f"{side}_calls"] = sum(t["calls"] for t in ts if t) / n
        out.append(row)
    return sorted(out, key=lambda r: -(r["b_cost"] or 0))


def settings_diff(a: dict, b: dict) -> list[tuple[str, object, object]]:
    """§4.2: every `settings` field that differs, one tier / model at a time. Listed, never refused."""
    sa, sb = a["settings"], b["settings"]
    out = []
    for f in ("run", "engine", "commit", "judge_tags", "judge_backends", "given_by_hand"):
        if sa.get(f) != sb.get(f):
            out.append((f, sa.get(f), sb.get(f)))
    if service_tier(a) != service_tier(b):
        out.append(("service_tier", service_tier(a), service_tier(b)))
    for f in ("models", "thinking"):
        for tier in TIERS:
            x, y = sa.get(f, {}).get(tier), sb.get(f, {}).get(tier)
            if x != y:
                out.append((f"{f}.{tier}", x, y))
    pa, pb = sa.get("prices_seen", {}), sb.get("prices_seen", {})
    for m in sorted(set(pa) & set(pb)):
        if pa[m] != pb[m]:
            out.append((f"prices_seen.{m}", pa[m], pb[m]))
    return out


def service_tier(cp: dict) -> str:
    """What the run asked for. A checkpoint without the field predates Flex PayGo: standard."""
    return cp["settings"].get("service_tier") or "standard"


def price_changes(cps: list[dict], prices: dict) -> list[tuple[str, str, list, list | None]]:
    """(checkpoint, model, price then, price today) for every model whose price differs from today's
    table: a price change must never look like an optimisation (D7)."""
    out = []
    for c in cps:
        for m, p in sorted(c["settings"].get("prices_seen", {}).items()):
            now = list(prices[m]) if m in prices else None
            if now != list(p):
                out.append((c["id"], m, list(p), now))
    return out


def resolve_pair(checkpoints: list[dict], a_id: str, b_id: str | None = None) -> tuple[dict, dict]:
    """D8: two ids = A and B; one id = that checkpoint (B) against its parent (A)."""
    by_id = {c["id"]: c for c in checkpoints}
    for i in (a_id, b_id):
        if i is not None and i not in by_id:
            raise CheckpointError(f"no checkpoint {i}")
    if b_id is not None:
        return by_id[a_id], by_id[b_id]
    b = by_id[a_id]
    if b["parent"] is None:
        raise CheckpointError(f"{a_id} has no parent; name the checkpoint to compare it with")
    return by_id[b["parent"]], b


# ---------------------------------------------------------------------------
# The noise model for fingerprinted checkpoints (docs/judge-noise-plan.md § The decision rule):
#   Var(d) = σ_w² (1/m_A + 1/m_B) + σ_j² (1/(m_A k_A) + 1/(m_B k_B)),  T = 2 √(Var(d) / n)
# m = 1 writer draw a side (a checkpoint is one run), k = its judgings per letter. σ_j = the largest of
# the pooled same-input repeat SD (every checkpoint's judgings of the same packet, pooled per letter)
# and, for points under ab-mean, each side's own A/B-gap self-estimate. σ_w comes from a writer + judge
# A/A; until there is one, judge measures are provisional (judge noise only).
# ---------------------------------------------------------------------------
BASE_FIELDS = ("set", "split", "judge", "scorer_sha256", "estimator")  # what makes two judgings' values alike
GAIN, GREY, HARM = "gain", "grey", "harm"
SIGN_FLIP_P = 0.05


def _same_base(c: dict, comparable: dict) -> bool:
    return (c["kind"] == "letters" and fingerprinted(c)
            and all(c["comparable"].get(f) == comparable.get(f) for f in BASE_FIELDS))


def _judging_value(row: dict, i: int, measure: str) -> float:
    if measure == "points":
        return row["points_each"][i]
    metric, field = measure.split(".")
    return row["problems_each"][i][metric][field]


def repeat_sd(checkpoints: list[dict], comparable: dict, measure: str) -> tuple[float | None, int, int]:
    """(pooled within-letter SD, its degrees of freedom, letters with a repeat): every judging of the
    same letter with the same packet and panel shape, across every fingerprinted checkpoint scored
    alike. A judging (its tags) in two checkpoints counts once; a replaced checkpoint not at all."""
    gone, seen = _replaced(checkpoints), {}
    for c in checkpoints:
        if c["id"] in gone or not _same_base(c, comparable):
            continue
        for row in c["letters"]:
            if row["points"] is None:
                continue
            for i, tags in enumerate(c["settings"]["judge_tags"]):
                seen.setdefault((row["key"], tuple(tags)),
                                ((row["key"], row["packet_sha"], row["panel_shape"]), _judging_value(row, i, measure)))
    groups: dict[tuple, list[float]] = {}
    for g, v in seen.values():
        groups.setdefault(g, []).append(v)
    ss, df, n = 0.0, 0, 0
    for vs in groups.values():
        if len(vs) > 1:
            mu = sum(vs) / len(vs)
            ss, df, n = ss + sum((v - mu) ** 2 for v in vs), df + len(vs) - 1, n + 1
    return ((ss / df) ** 0.5 if df else None), df, n


def self_estimate(cp: dict) -> tuple[float | None, int]:
    """One checkpoint's own judge noise under ab-mean: √(mean (A − B)² / 4) over its letters and
    judgings (the SD of an A/B mean if the graders are independent draws). (None, 0) without both."""
    d = [x - y for r in cp["letters"] if r["points"] is not None
         for x, y in zip(r["points_by_grader"].get("A", []), r["points_by_grader"].get("B", []))]
    return ((sum(x * x for x in d) / len(d) / 4) ** 0.5, len(d)) if d else (None, 0)


def noise_model(checkpoints: list[dict], a: dict, b: dict, prices: dict) -> dict:
    """Everything pooled_noise needs for one fingerprinted comparison."""
    comparable = a["comparable"]
    writer = [p for p in aa_pairs(checkpoints) if p["kind"] == WRITER_JUDGE
              and _same_base(p["aa"], comparable) and _same_base(p["of"], comparable)]
    wp = writer[-1] if writer else None
    wpairs = pair(wp["of"], wp["aa"])["pairs"] if wp else []
    wref = None if wp is None else {"aa": wp["aa"]["id"], "of": wp["of"]["id"], "kind": WRITER_JUDGE,
                                    "conservative": False, "n": len(wpairs),
                                    "sd": {m: diff_stats(wpairs, m, prices)["sd"] for m, _ in MEASURES}}
    ab = comparable.get("estimator") == "ab-mean"
    return {
        "k": (a["comparable"]["judgings"], b["comparable"]["judgings"]),
        "repeat": {m: repeat_sd(checkpoints, comparable, m) for m, kind in MEASURES if kind == JUDGE},
        "self": {c["id"]: self_estimate(c) for c in (a, b)} if ab else {},
        "writer": wref,
        "writer_k": (wp["of"]["comparable"]["judgings"], wp["aa"]["comparable"]["judgings"]) if wp else None,
        "refs": {JUDGE: None, WRITER: wref},
    }


def pooled_noise(stats: dict, measure: str, model: dict) -> dict:
    """A judge measure's noise label under the noise model (T counts both sides' judgings, D3)."""
    out = {"label": NO_REF, "T": None, "s": None, "ref": None, "kind": None, "provisional": False,
           "conservative": False, "model": "pooled", "sigma_j": None, "sigma_w": None}
    sd = model["repeat"][measure][0]
    parts = ([sd] if sd is not None else []) + (
        [s for s, _ in model["self"].values() if s is not None] if measure == "points" else [])
    if not stats["n"] or not parts:
        return out
    sj = max(parts)
    out |= {"ref": "same-input repeats", "s": sj, "sigma_j": sj}
    sw = None
    s_d = model["writer"]["sd"].get(measure) if model["writer"] else None
    if s_d is not None:
        k1, k2 = model["writer_k"]
        sw = math.sqrt(max(0.0, (s_d ** 2 - sj ** 2 * (1 / k1 + 1 / k2)) / 2))
    ka, kb = model["k"]
    var = 2 * (sw or 0.0) ** 2 + sj ** 2 * (1 / ka + 1 / kb)
    if var <= 0:
        return out  # nothing ever moved: no reference, never T = 0
    t = 2 * math.sqrt(var / stats["n"])
    return out | {"label": BEYOND if abs(stats["diff"]) > t else WITHIN, "T": t, "sigma_w": sw,
                  "kind": JUDGE_ONLY if sw is None else WRITER_JUDGE, "provisional": sw is None}


def sign_flip_p(diffs: list[float]) -> float | None:
    """One-sided p of the paired differences' mean under random signs, counted exactly over all 2^n
    sign patterns (no seed): the share whose sum is at least the observed one."""
    if not diffs:
        return None
    scaled = [round(d * 10000) for d in diffs]
    dist = {0: 1}
    for x in scaled:
        nxt: dict[int, int] = {}
        for s, c in dist.items():
            nxt[s + x] = nxt.get(s + x, 0) + c
            nxt[s - x] = nxt.get(s - x, 0) + c
        dist = nxt
    obs = sum(scaled)
    return sum(c for s, c in dist.items() if s >= obs) / 2 ** len(scaled)


def _split_letters(cp: dict) -> list[str]:
    """Judged letters whose graders gave different points in some judging (they rest on a split)."""
    return sorted(r["key"] for r in cp["letters"] if r["points"] is not None and any(
        x != y for x, y in zip(r["points_by_grader"].get("A", []), r["points_by_grader"].get("B", []))))


def decision(cmp: dict) -> dict:
    """The decision rule's zone on points over all paired ads (gain: B − A ≥ T, sign-flip p ≤ 0.05
    and still above 0 with the biggest gain left out; harm: B − A ≤ −T; else grey), the relevant ads'
    no-harm guard (B − A ≥ −T), and the letters resting on a split."""
    out = {}
    for g in ("all", "relevant"):
        pairs = cmp["pairing"]["pairs"] if g == "all" else cmp["pairing"]["relevant"]
        d = {k: y["points"] - x["points"] for k, x, y in pairs}
        st = cmp["groups"][g]["points"]
        top = max(d, key=lambda k: (d[k], k)) if d else None
        out[g] = {"n": len(d), "diff": st["diff"], "T": st["noise"]["T"], "p": sign_flip_p(list(d.values())),
                  "biggest": top, "without": (sum(d.values()) - d[top]) / (len(d) - 1) if len(d) > 1 else None}
    a, r = out["all"], out["relevant"]
    if a["T"] is None or a["diff"] is None:
        zone = None
    elif a["diff"] >= a["T"] and a["p"] <= SIGN_FLIP_P and a["without"] is not None and a["without"] > 0:
        zone = GAIN
    elif a["diff"] <= -a["T"]:
        zone = HARM
    else:
        zone = GREY
    guard = None if r["T"] is None or r["diff"] is None else r["diff"] >= -r["T"]
    return {"zone": zone, "groups": out, "guard": guard,
            "splits": {"a": _split_letters(cmp["a"]), "b": _split_letters(cmp["b"])}}


def compare(checkpoints: list[dict], a: dict, b: dict, prices: dict, allow_unknown: bool = False,
            allow_key_change: bool = False) -> dict:
    """Everything the compare report shows (§4), as numbers. Refuses on a `comparable` mismatch, and
    (fingerprinted) on an ad judged under a different answer key unless allow_key_change, which pairs
    only the ads whose key is the same."""
    check_comparable(a, b, allow_unknown)
    if a["kind"] == "measure":
        shared = [m for m in a["measures"] if m in b["measures"]]
        return {"kind": "measure", "a": a, "b": b,
                "measures": [(m, a["measures"][m], b["measures"][m], b["measures"][m] - a["measures"][m])
                             for m in shared],
                "only_a": [m for m in a["measures"] if m not in b["measures"]],
                "only_b": [m for m in b["measures"] if m not in a["measures"]],
                "settings_diff": settings_diff(a, b)}
    pg = pair(a, b)
    changed = key_changes(a, b)
    if changed and not allow_key_change:
        raise CheckpointError(f"{a['id']} and {b['id']} judged {len(changed)} ad(s) under different answer keys: "
                              f"{', '.join(changed)}; give --allow-key-change to pair only the ads whose key is "
                              "the same")
    if changed:
        pg["pairs"] = [p for p in pg["pairs"] if p[0] not in set(changed)]
        pg["relevant"] = [p for p in pg["relevant"] if p[0] not in set(changed)]
        pg["key_changed"] = changed
    refs = noise_refs(checkpoints, a["comparable"], prices)
    model = noise_model(checkpoints, a, b, prices) if fingerprinted(a) and fingerprinted(b) else None
    groups = {}
    for name, pairs in (("all", pg["pairs"]), ("relevant", pg["relevant"])):
        groups[name] = {}
        for m, kind in MEASURES:
            st = diff_stats(pairs, m, prices)
            nz = (noise(st, m, refs) if model is None else
                  pooled_noise(st, m, model) if kind == JUDGE else noise(st, m, model["refs"]))
            groups[name][m] = st | {"noise": nz}
    out = {"kind": "letters", "a": a, "b": b, "pairing": pg, "refs": refs, "groups": groups,
           "tasks": task_table(pg["pairs"], prices), "settings_diff": settings_diff(a, b),
           "price_changes": price_changes([a, b], prices)}
    if model is not None:
        out |= {"model": model, "decision": decision(out)}
    return out


# ---------------------------------------------------------------------------
# The compare report (plan §4). Markdown rendered from compare(); the JSONL is the only source,
# so the report is never edited by hand. It prints numbers, ad keys, row ids, settings and the
# owner's own note / rule, nothing else (those are all a checkpoint holds).
# ---------------------------------------------------------------------------
VERTEX_LINE = "judged on Vertex: Gemini trial credits, ends 2026-12-30"
UNKNOWN = "unknown"
DASH = "—"
PROVISIONAL_MARK, CONSERVATIVE_MARK = "†", "‡"
MEASURE_NAMES = {"points": "Points (0-10)", "cost_today": "$ / letter, today's prices",
                 "cost_usd": "$ / letter, as recorded", "seconds": "Seconds / letter", "drafts": "Drafts / letter",
                 **{f"{m}.n": f"{m}: instances / letter" for m in lp.METRICS},
                 **{f"{m}.lost": f"{m}: points lost / letter" for m in lp.METRICS}}
HEADLINE = ("points", "cost_today", "cost_usd", "seconds")
GROUP_NAMES = {"all": "all", "relevant": "relevant"}


def fmt(measure: str, v: float | None, signed: bool = False) -> str:
    """One number the way the reports print it: $ to 4 places, seconds whole, the rest to 2."""
    if v is None:
        return DASH
    if measure in ("cost_today", "cost_usd"):
        body = f"${abs(v):.4f}"
        return ("+" if v >= 0 else "-") + body if signed else body
    spec = ".0f" if measure == "seconds" else ".2f"
    return f"{v:+{spec}}" if signed else f"{v:{spec}}"


def _esc(text) -> str:
    """Safe inside a markdown table cell (the owner's note / rule may hold a | or a line break)."""
    return str(text).replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def noise_cell(nz: dict, measure: str) -> str:
    """A noise label for a table cell. The provisional / conservative texts are footnote marks
    (PROVISIONAL_MARK, CONSERVATIVE_MARK) explained under the table, so they aren't repeated per row."""
    if nz["label"] == NO_REF:
        return NO_REF + (f" ({nz['ref']} never moved)" if nz["ref"] else "")
    marks = (PROVISIONAL_MARK if nz["provisional"] else "") + (CONSERVATIVE_MARK if nz["conservative"] else "")
    return f"{nz['label']} (T {fmt(measure, nz['T'])}){marks}"


def footnotes(noises: list[dict]) -> list[str]:
    """The lines explaining the marks noise_cell used in one table (none = no lines)."""
    out = []
    prov = next((nz for nz in noises if nz["provisional"]), None)
    cons = next((nz for nz in noises if nz["conservative"]), None)
    if prov and prov.get("model") == "pooled":
        out.append(f"{PROVISIONAL_MARK} provisional: judge noise only (same-input repeats and each side's A/B gaps); "
                   "writer noise is not measured yet (it needs a writer + judge repeat, judge-noise plan step 7).")
    elif prov:
        out.append(f"{PROVISIONAL_MARK} provisional: judge noise only, writer noise not included "
                   f"(reference {prov['ref']}, the same letters judged again).")
    if cons:
        out.append(f"{CONSERVATIVE_MARK} conservative: reference from single judgings (reference {cons['ref']}; "
                   "its T is larger, so it can only under-claim).")
    return [""] + out if out else []


def _tags(cp: dict) -> str:
    judgings = [" + ".join(f"`{t}`" for t in g) for g in cp["settings"].get("judge_tags", [])]
    if not judgings:
        return UNKNOWN
    return judgings[0] if len(judgings) == 1 else " and ".join(judgings) + ", averaged"


def who(cp: dict) -> str:
    """One line naming a checkpoint: id, experiment, run, judging."""
    if cp["kind"] == "measure":
        return f"**{cp['id']}** ({cp['experiment']}, measure checkpoint)"
    aa = f", repeat of {cp['aa_of']}" if cp.get("aa_of") else ""
    return (f"**{cp['id']}** ({cp['experiment']}{aa}): run `{cp['settings'].get('run')}`, judged {_tags(cp)}")


def _yes(v) -> str:
    return {True: "yes", False: "no"}.get(v, DASH)


TRIAL_BACKENDS = ("vertex", "gemini")  # judge backends paid from the Google trial credits (Opus, Gemini 4 Neon)


def _vertex_lines(cps: list[dict]) -> list[str]:
    return [f"- {c['id']}: {VERTEX_LINE}." for c in cps
            if set(TRIAL_BACKENDS) & set(c["settings"].get("judge_backends", []))]


def render_headline(cmp: dict) -> list[str]:
    """§4.1, also what the terminal prints."""
    a, b = cmp["a"], cmp["b"]
    if cmp["kind"] == "measure":
        lines = ["## 1. Headline", "", f"A = {who(a)}. B = {who(b)}.", "",
                 f"| Measure | A ({a['id']}) | B ({b['id']}) | B − A |", "|---|---|---|---|"]
        lines += [f"| {_esc(m)} | {x:g} | {y:g} | {d:+g} |" for m, x, y, d in cmp["measures"]]
        if not cmp["measures"]:
            lines.append(f"| (no measure on both sides) | {DASH} | {DASH} | {DASH} |")
        return lines + ["", "Measure checkpoints have no repeat check, so these differences carry no noise label."]
    lines = ["## 1. Headline", "", f"A = {who(a)}.  ", f"B = {who(b)}.", "",
             f"| Measure | Ads | A ({a['id']}) | B ({b['id']}) | B − A | Noise | Ads up / same / down |",
             "|---|---|---|---|---|---|---|"]
    noises = []
    for m in HEADLINE:
        for g in ("all", "relevant"):
            st = cmp["groups"][g][m]
            noises.append(st["noise"])
            lines.append(f"| {MEASURE_NAMES[m] if g == 'all' else ''} | {GROUP_NAMES[g]} {st['n']} | "
                         f"{fmt(m, st['a'])} | {fmt(m, st['b'])} | {fmt(m, st['diff'], True)} | "
                         f"{noise_cell(st['noise'], m)} | {st['up']} / {st['same']} / {st['down']} |")
    lines += footnotes(noises)
    return lines + (_decision_lines(cmp) if "decision" in cmp else [])


ZONE_TEXT = {GAIN: "gain", GREY: "grey: neither a gain nor a harm", HARM: "harm"}


def _decision_lines(cmp: dict) -> list[str]:
    """The decision rule on points (judge-noise plan § The decision rule), under the headline."""
    dc, model = cmp["decision"], cmp["model"]
    a, r = dc["groups"]["all"], dc["groups"]["relevant"]

    def p(v):
        return DASH if v is None else f"{v:.3f}"

    lines = ["", "### Decision zone (points, all paired ads)", ""]
    if dc["zone"] is None:
        lines.append("No zone: points have no noise reference yet.")
    else:
        lines.append(f"Zone: **{ZONE_TEXT[dc['zone']]}**. All {a['n']} ads: B − A {fmt('points', a['diff'], True)}, "
                     f"T {fmt('points', a['T'])}; one-sided sign-flip p {p(a['p'])}; without the biggest gain "
                     f"(`{a['biggest']}`) {fmt('points', a['without'], True)}.")
    if dc["guard"] is not None:
        lines.append(f"Relevant guard ({r['n']} ads, B − A ≥ −T): **{'holds' if dc['guard'] else 'fails'}** "
                     f"(B − A {fmt('points', r['diff'], True)}, T {fmt('points', r['T'])}).")
    nz = cmp["groups"]["all"]["points"]["noise"]
    sd, df, n = model["repeat"]["points"]
    parts = ([f"same-input repeats {sd:.3f} ({df} df over {n} letters)"] if sd is not None else []) + [
        f"{cid}'s A/B gaps {s:.3f} ({k} judged letters)" for cid, (s, k) in model["self"].items() if s is not None]
    if nz["sigma_j"] is not None:
        sw = (f"σ_w {nz['sigma_w']:.3f} (from {model['writer']['aa']} vs {model['writer']['of']})"
              if nz["sigma_w"] is not None else "σ_w not measured yet (provisional: judge noise only)")
        ka, kb = model["k"]
        lines.append(f"Noise: σ_j {nz['sigma_j']:.3f}, the largest of {'; '.join(parts)}. {sw}. Judgings per "
                     f"letter: A {ka}, B {kb}.")
    for side, cp in (("a", cmp["a"]), ("b", cmp["b"])):
        ks = dc["splits"][side]
        lines.append(f"Resting on a split in {cp['id']} (graders A and B gave different points): "
                     + (", ".join(f"`{k}`" for k in ks) if ks else "none") + ".")
    return lines


def _flex_involved(cp: dict) -> bool:
    """The run asked for a service tier (made after Flex PayGo existed), or Flex served some call."""
    return "service_tier" in cp["settings"] or bool(flex_share(cp))


def _setting_cells(cp: dict, with_tier: bool = False) -> dict[str, str]:
    """Every setting as the report prints it: unknown when the run did not save it and nobody typed
    it in (D13), "(typed in)" when the owner did. ``with_tier`` adds the service tier row (only when
    either side involves Flex, so older reports stay as they were)."""
    s = cp["settings"]
    hand = s.get("given_by_hand", [])

    def show(v, field=None):
        if v is None or v == "":
            return UNKNOWN
        return f"`{v}`" + (" (typed in)" if field in hand else "")

    backends = s.get("judge_backends", [])
    out = {"run": show(s.get("run")), "engine": show(s.get("engine")), "commit": show(s.get("commit"), "commit"),
           "judge": f"`{cp['comparable'].get('judge')}`: {_tags(cp)} on " + (
               " / ".join(f"`{x}`" for x in backends) if backends else UNKNOWN)}
    for tier in TIERS:
        out[f"model, {tier}"] = show(s.get("models", {}).get(tier))
    for tier in TIERS:
        out[f"thinking, {tier}"] = show(s.get("thinking", {}).get(tier), "thinking")
    if with_tier:
        share = flex_share(cp)
        out["service tier"] = (f"`{service_tier(cp)}`"
                               + ("" if share is None else f" ({share:.0%} of calls served by Flex)"))
    for m, p in sorted(s.get("prices_seen", {}).items()):
        out[f"price `{m}`"] = f"${p[0]:.2f} / ${p[1]:.2f} / ${p[2]:.3f}"
    return out


def _what_changed(cmp: dict) -> list[str]:
    a, b = cmp["a"], cmp["b"]
    lines = ["## 2. What changed", "",
             f"| | A ({a['id']}) | B ({b['id']}) |", "|---|---|---|"]
    for label, f in (("Experiment", "experiment"), ("Created", "created"), ("Note", "note"),
                     ("Kept", "kept"), ("Verdict", "verdict"), ("Rule (written before the run)", "rule"),
                     ("Parent", "parent"), ("Repeats (A/A of)", "aa_of"), ("Replaces", "replaces")):
        cell = [(_yes(c[f]) if f == "kept" else _esc(c[f]) if c[f] not in (None, "") else DASH) for c in (a, b)]
        lines.append(f"| {label} | {cell[0]} | {cell[1]} |")
    if cmp["kind"] == "measure":
        sa, sb = (_esc(c["settings"].get("commit") or UNKNOWN) for c in (a, b))
        return lines + ["", "| Setting | A | B | Differs |", "|---|---|---|---|",
                        f"| commit | {sa} | {sb} | {'yes' if sa != sb else ''} |"]
    with_tier = _flex_involved(a) or _flex_involved(b)
    ca, cb = _setting_cells(a, with_tier), _setting_cells(b, with_tier)
    lines += ["", "Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run "
              "did not save it and it was not typed in):", "",
              "| Setting | A | B | Differs |", "|---|---|---|---|"]
    for f in [*ca, *(f for f in cb if f not in ca)]:
        x, y = ca.get(f, "not used"), cb.get(f, "not used")
        lines.append(f"| {f} | {x} | {y} | {'yes' if x != y else ''} |")
    c = a["comparable"]
    if "model" in cmp:
        changed = cmp["pairing"].get("key_changed", [])
        lines += ["", f"Comparable (must match, and does): set `{c.get('set')}`, split `{c.get('split')}`, judge "
                  f"`{c.get('judge')}`, scorer `{(c.get('scorer_sha256') or '')[:12]}`, estimator "
                  f"`{c.get('estimator')}`, panel `{c.get('panel_shape')}`. Judgings per letter: A "
                  f"{c.get('judgings')}, B {b['comparable'].get('judgings')} (they may differ; T counts both). "
                  "Answer keys: " + ("the same for every paired ad." if not changed else
                                     f"different for {', '.join(f'`{k}`' for k in changed)}, left out "
                                     "(--allow-key-change).")]
    else:
        lines += ["", f"Comparable (must match, and does): set `{c.get('set')}`, split `{c.get('split')}`, judge "
                  f"`{c.get('judge')}`, scorer `{(c.get('scorer_sha256') or '')[:12]}`, {c.get('judgings')} judging(s) "
                  "per letter."]
        unknown = [x["id"] for x in (a, b) if not fingerprinted(x)]
        if len(unknown) == 1:
            lines.append(f"{unknown[0]} has no fingerprint (made before judge-noise plan step 3): compared on the "
                         "fields above only (--allow-unknown), with the older noise reference.")
    vertex = _vertex_lines([a, b])
    if vertex:
        lines += [""] + vertex
    lines.append("")
    if cmp["price_changes"]:
        lines.append("Prices that differ from today's (costs \"at today's prices\" use today's):")
        for cid, m, then, now in cmp["price_changes"]:
            today = (f"${now[0]:.2f} / ${now[1]:.2f} / ${now[2]:.3f}" if now else
                     "not in today's table, so its cost at today's prices is unknown")
            lines.append(f"- {cid}, `{m}`: ${then[0]:.2f} / ${then[1]:.2f} / ${then[2]:.3f} then; today {today}.")
    else:
        lines.append("Prices: every model both runs used costs the same today as when it ran.")
    return lines


def _problems_section(cmp: dict) -> list[str]:
    lines = ["## 3. Problems per letter", "",
             "Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per "
             "letter. Better = fewer points lost on that letter.", ""]
    for g in ("all", "relevant"):
        n = cmp["groups"][g]["points"]["n"]
        lines += [f"### {'All paired ads' if g == 'all' else 'Relevant ads'} ({n})", "",
                  "| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | "
                  "Letters better / same / worse |", "|---|---|---|---|---|---|---|---|---|"]
        noises = []
        for m in lp.METRICS:
            sn, sl = cmp["groups"][g][f"{m}.n"], cmp["groups"][g][f"{m}.lost"]
            noises.append(sl["noise"])
            lines.append(f"| `{m}` | {fmt('n', sn['a'])} | {fmt('n', sn['b'])} | {fmt('n', sn['diff'], True)} | "
                         f"{fmt('lost', sl['a'])} | {fmt('lost', sl['b'])} | {fmt('lost', sl['diff'], True)} | "
                         f"{noise_cell(sl['noise'], f'{m}.lost')} | {sl['down']} / {sl['same']} / {sl['up']} |")
        lines += footnotes(noises) + [""]
    return lines


def _tasks_section(cmp: dict) -> list[str]:
    n = len(cmp["pairing"]["pairs"])
    lines = ["## 4. Cost and time by step", "",
             f"Per `llm_usage` task, per letter over the {n} paired letters, at today's prices. Seconds are the "
             "time inside that step's model calls; a letter's wall-clock time (headline) also counts code and "
             "waits.", "",
             "| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |",
             "|---|---|---|---|---|---|---|---|"]
    tot = {"a_cost": 0.0, "b_cost": 0.0, "a_s": 0.0, "b_s": 0.0}
    for r in cmp["tasks"]:
        d = None if r["a_cost"] is None or r["b_cost"] is None else r["b_cost"] - r["a_cost"]
        lines.append(f"| `{r['task']}` | {r['a_calls']:.1f} → {r['b_calls']:.1f} | {fmt('cost_today', r['a_cost'])} | "
                     f"{fmt('cost_today', r['b_cost'])} | {fmt('cost_today', d, True)} | {r['a_s']:.0f} | "
                     f"{r['b_s']:.0f} | {r['b_s'] - r['a_s']:+.0f} |")
        for f in tot:
            tot[f] = None if tot[f] is None or r[f] is None else tot[f] + r[f]
    if not cmp["tasks"]:
        lines.append(f"| (no model calls recorded) | {DASH} | {DASH} | {DASH} | {DASH} | {DASH} | {DASH} | {DASH} |")
    else:
        d = None if tot["a_cost"] is None or tot["b_cost"] is None else tot["b_cost"] - tot["a_cost"]
        lines.append(f"| **all steps** | | {fmt('cost_today', tot['a_cost'])} | {fmt('cost_today', tot['b_cost'])} | "
                     f"{fmt('cost_today', d, True)} | {tot['a_s']:.0f} | {tot['b_s']:.0f} | "
                     f"{tot['b_s'] - tot['a_s']:+.0f} |")
    return lines


def _pts(row: dict) -> str:
    each = row["points_each"]
    return f"{row['points']:.2f}" + (f" ({', '.join(f'{p:g}' for p in each)})" if len(each) > 1 else "")


def letter_changes(x: dict, y: dict) -> str:
    """What moved on one letter: problem instances (B − A) and the missed row ids gained / lost."""
    parts = []
    for m in lp.METRICS:
        d = round(y["problems"].get(m, {}).get("n", 0) - x["problems"].get(m, {}).get("n", 0), 2)
        if d:
            parts.append(f"`{m}` {d:+g}")
    rows_a, rows_b = set(x["missed_row_ids"]), set(y["missed_row_ids"])
    moved = [f"+{r}" for r in sorted(rows_b - rows_a, key=_row_num)] + \
            [f"-{r}" for r in sorted(rows_a - rows_b, key=_row_num)]
    text = ", ".join(parts)
    if moved:
        text += ("; " if text else "") + "missed rows " + " ".join(moved)
    return text or DASH


def _per_letter_section(cmp: dict, prices: dict) -> list[str]:
    lines = ["## 5. Per letter", "",
             "One row per paired ad, the letter that fell most first. Points in brackets are each judging's "
             "score when a checkpoint averages several. $ at today's prices.", "",
             "| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |",
             "|---|---|---|---|---|---|---|---|"]
    rows = sorted(cmp["pairing"]["pairs"], key=lambda p: (p[2]["points"] - p[1]["points"], p[0]))
    for key, x, y in rows:
        rel = _yes(x["relevant"]) if x["relevant"] == y["relevant"] else f"{_yes(x['relevant'])} → {_yes(y['relevant'])}"
        drafts = f"{x['drafts'] if x['drafts'] is not None else DASH} → {y['drafts'] if y['drafts'] is not None else DASH}"
        lines.append(f"| `{key}` | {rel} | {drafts} | {_pts(x)} → {_pts(y)} | {y['points'] - x['points']:+.2f} | "
                     f"{fmt('cost_today', cost_at(x, prices))} → {fmt('cost_today', cost_at(y, prices))} | "
                     f"{fmt('seconds', x['seconds'])} → {fmt('seconds', y['seconds'])} | {letter_changes(x, y)} |")
    if not rows:
        lines.append("| (no paired ads) | | | | | | | |")
    return lines


def _left_out_section(cmp: dict, prices: dict) -> list[str]:
    a, b, pg = cmp["a"], cmp["b"], cmp["pairing"]
    unpriced = [k for k, x, y in pg["pairs"] if cost_at(x, prices) is None or cost_at(y, prices) is None]

    def keys(ks):
        return ", ".join(f"`{k}`" for k in ks) if ks else "none"

    return ["## 6. Left out", "",
            f"- Only in A ({a['id']}), not paired: {keys(pg['only_a'])}",
            f"- Only in B ({b['id']}), not paired: {keys(pg['only_b'])}",
            f"- No draft on one side (a failed letter), not paired: {keys(pg['failed'])}",
            f"- Relevant on one side only (in *all*, not in *relevant*): {keys(pg['relevant_disagree'])}",
            f"- Cost at today's prices unknown (a model today's table doesn't list), left out of that row: "
            f"{keys(unpriced)}"] + (
        [f"- Judged under different answer keys, not paired (--allow-key-change): {keys(pg['key_changed'])}"]
        if "key_changed" in pg else [])


def _ref_line(ref: dict | None, what: str, missing: str) -> str:
    if ref is None:
        return f"- {what}: {missing}"
    kind = ("judge-only: the same letters judged again, so writer noise is not in it" if ref["kind"] == JUDGE_ONLY
            else "writer + judge: new letters written with the same settings, then judged")
    cons = "; conservative: a single-judging reference for averaged checkpoints" if ref["conservative"] else ""
    return f"- {what}: repeat check **{ref['aa']} vs {ref['of']}** ({kind}; {ref['n']} paired letters{cons})."


def _how_to_read(cmp: dict) -> list[str]:
    refs = cmp["refs"]
    if "model" in cmp:
        return ["## 7. How to read this", "",
                "- **Judge measures (points, problems): T = 2 × √(Var ÷ n)**, with Var = 2 σ_w² + σ_j² (1/k_A + 1/k_B) "
                "(judge-noise plan § The decision rule). k = each side's judgings per letter, n = the paired ads in "
                "the row. σ_j is the largest of the pooled SD of every same-input repeat (the same letter, packet "
                "and panel shape judged again, across every checkpoint scored the same way) and, for points under "
                "`ab-mean`, each side's own A/B-gap estimate. σ_w (writer noise) comes from a writer + judge repeat; "
                "without one the label is provisional.",
                _ref_line(cmp["model"]["writer"], "Writer measures (cost, time, drafts)",
                          "no noise reference yet: that needs a writer + judge repeat (new letters written with the "
                          "same settings), such as E3's control arm."),
                "- **The zone** (points, all paired ads): gain = B − A ≥ T, one-sided sign-flip p ≤ 0.05 and the "
                "mean still above 0 with the biggest gain left out; harm = B − A ≤ −T; grey = anything else. The "
                "relevant ads are a no-harm guard (B − A ≥ −T on them).",
                "- A measure that never moved (σ = 0) shows *no noise reference yet*, never T = 0.",
                "- **No conclusion from one letter.** The per-letter table says where to look; the means decide.",
                "- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking "
                "billed as output, cached input at the cached price); *as recorded* is what was logged at the time."]
    return ["## 7. How to read this", "",
            "- **Noise threshold T = 2 × s ÷ √n.** s is how much each letter's number moved between two "
            "checkpoints that should match (a repeat check, A/A); n is the number of paired ads in the row. "
            "A difference bigger than T is *beyond noise*; otherwise *within noise*.",
            _ref_line(refs[JUDGE], "Judge measures (points, problems)", "no repeat check yet, so no noise label."),
            _ref_line(refs[WRITER], "Writer measures (cost, time, drafts)",
                      "no noise reference yet: that needs a writer + judge repeat (new letters written with the "
                      "same settings), such as E3's control arm."),
            "- A measure the repeat check never moved (s = 0) shows *no noise reference yet*, never T = 0.",
            "- **No conclusion from one letter.** The per-letter table says where to look; the means decide.",
            "- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking "
            "billed as output, cached input at the cached price); *as recorded* is what was logged at the time."]


def report_name(a: dict, b: dict) -> str:
    return f"compare-{a['id']}-{b['id']}.md"


def render_compare(cmp: dict, prices: dict, set_name: str = "v2") -> str:
    """The whole compare report (§4), sections in the plan's order."""
    a, b = cmp["a"], cmp["b"]
    lines = [f"# Compare {a['id']} → {b['id']}", "",
             f"Written by `letter_lab.py compare --set {set_name} {a['id']} {b['id']}` from "
             f"`evals/results/{set_name}/checkpoints.jsonl`. Don't edit it by hand: run the command again.", ""]
    lines += render_headline(cmp) + [""] + _what_changed(cmp)
    if cmp["kind"] == "measure":
        only = [f"- Only in A ({a['id']}): {', '.join(cmp['only_a']) or 'none'}",
                f"- Only in B ({b['id']}): {', '.join(cmp['only_b']) or 'none'}"]
        return "\n".join(lines + ["", "## Left out", ""] + only) + "\n"
    lines += [""] + _problems_section(cmp) + _tasks_section(cmp) + [""] + _per_letter_section(cmp, prices)
    lines += [""] + _left_out_section(cmp, prices) + [""] + _how_to_read(cmp)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# The history report and the checkpoints list (plan §5, §2)
# ---------------------------------------------------------------------------
HISTORY_MEASURES = ("points", "cost_today", "seconds", "missed_row.n", "untrue.n")
HISTORY_NAMES = {"points": "Points", "cost_today": "$ / letter", "seconds": "Seconds / letter",
                 "missed_row.n": "Missed rows / letter", "untrue.n": "Untrue / letter"}


def summary(cp: dict, prices: dict) -> dict:
    """One letters checkpoint's per-letter means. Cost and time over every letter (a failed letter
    cost money too); points and problems over the judged ones. Cost at today's prices is unknown
    if any letter's is."""
    rows = cp["letters"]
    judged = [r for r in rows if r["points"] is not None]

    def mean(vs):
        vs = [v for v in vs if v is not None]
        return sum(vs) / len(vs) if vs else None

    costs = [cost_at(r, prices) for r in rows]
    out = {"letters": len(rows), "judged": len(judged),
           "points": mean([r["points"] for r in judged]),
           "cost_today": None if not rows or any(c is None for c in costs) else sum(costs) / len(rows),
           "cost_usd": mean([r["cost_usd"] for r in rows]),
           "seconds": mean([r["seconds"] for r in rows])}
    for m in lp.METRICS:
        out[f"{m}.n"] = mean([r["problems"].get(m, {}).get("n") for r in judged])
    return out


def kept_chain(cps: list[dict]) -> list[dict]:
    """Kept letters checkpoints, oldest first: no A/A (it repeats, it changes nothing) and none that a
    later checkpoint replaces (the correction stands in its place)."""
    gone = _replaced(cps)
    return [c for c in cps if c["kind"] == "letters" and c["kept"] and not c.get("aa_of") and c["id"] not in gone]


def _diff_cell(cps: list[dict], a: dict | None, b: dict, measure: str, prices: dict) -> tuple[str, dict | None]:
    """One "B − A (noise label)" cell of the history tables, over all paired ads."""
    if a is None:
        return DASH, None
    try:
        st = compare(cps, a, b, prices)["groups"]["all"][measure]
    except CheckpointError as e:
        why = str(e).split(": ", 1)[-1].split(" (")[0]
        return f"not comparable ({_esc(why)})", None
    return f"{fmt(measure, st['diff'], True)}, {noise_cell(st['noise'], measure)}", st["noise"]


def _change_table(cps: list[dict], rows: list[tuple[dict, dict | None]], prices: dict, against: str) -> list[str]:
    lines = [f"| Checkpoint | {against} | " + " | ".join(HISTORY_NAMES[m] for m in HISTORY_MEASURES) + " |",
             "|---|---|" + "---|" * len(HISTORY_MEASURES)]
    noises = []
    for b, a in rows:
        cells = []
        for m in HISTORY_MEASURES:
            text, nz = _diff_cell(cps, a, b, m, prices)
            cells.append(text)
            if nz:
                noises.append(nz)
        lines.append(f"| {b['id']} | {a['id'] if a else DASH} | " + " | ".join(cells) + " |")
    return lines + footnotes(noises)


def _nice_max(x: float) -> float:
    """A round chart ceiling a little above the largest value."""
    x = max(x, 1e-9) * 1.25
    step = 10 ** (math.floor(math.log10(x)) - 1)
    return round(math.ceil(x / step) * step, 10)


# The trend charts (plan §5.2): one SVG file each, linked from history.md. SVG rather than Mermaid so the
# line can be thick, every point a large dot and its exact value written beside it (Mermaid's xychart
# can do none of these). GitHub and VS Code's preview both show a linked SVG.
HISTORY_CHARTS = (("points", "history-points.svg", "Points per letter", "Points (0-10)", 10),
                  ("cost_today", "history-cost.svg", "Cost per letter at today's prices", "USD", None),
                  ("seconds", "history-seconds.svg", "Seconds per letter", "Seconds", None))
_SVG_W, _SVG_H = 720, 340
_SVG_L, _SVG_R, _SVG_T, _SVG_B = 70, 30, 56, 50   # plot margins: left, right, top, bottom
_LINE, _DOT = "#2563eb", "#f97316"


_NOTE = "#7c3aed"  # a marked point (notes): dashed line, the note at its top, its id


def svg_chart(measure: str, title: str, y_label: str, points: list[tuple[str, float | None]],
              y_max: float | None = None, notes: dict[str, str] | None = None) -> str | None:
    """A line chart as a standalone SVG: thick line, big highlighted dots, each value written above its
    dot (in the reports' number format, `fmt`). Points without a value are left out; None if none has.
    `notes` ({checkpoint id: short text}) marks a point: a dashed line through it, the text at the
    line's top and its id, in another colour (Flex PayGo, docs/flex-paygo-plan.md). No notes: the same bytes."""
    notes = notes or {}
    from html import escape
    pts = [(i, v) for i, v in points if v is not None]
    if not pts:
        return None
    top = y_max if y_max is not None else _nice_max(max(v for _, v in pts))
    pw, ph = _SVG_W - _SVG_L - _SVG_R, _SVG_H - _SVG_T - _SVG_B

    def x(k: int) -> float:
        return _SVG_L + (pw / 2 if len(pts) == 1 else pw * (0.04 + 0.92 * k / (len(pts) - 1)))

    def y(v: float) -> float:
        return _SVG_T + ph * (1 - min(max(v / top, 0), 1))

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{_SVG_W}" height="{_SVG_H}" '
           f'viewBox="0 0 {_SVG_W} {_SVG_H}" font-family="Segoe UI, Helvetica, Arial, sans-serif">',
           f'<rect width="{_SVG_W}" height="{_SVG_H}" fill="#ffffff"/>',
           f'<text x="{_SVG_W / 2:g}" y="30" text-anchor="middle" font-size="18" font-weight="700" '
           f'fill="#111827">{escape(title)}</text>',
           f'<text x="18" y="{_SVG_T + ph / 2:g}" text-anchor="middle" font-size="13" fill="#4b5563" '
           f'transform="rotate(-90 18 {_SVG_T + ph / 2:g})">{escape(y_label)}</text>']
    for t in range(5):                                         # gridlines + y ticks at 0, 1/4 .. top
        tv = top * t / 4
        gy = y(tv)
        out.append(f'<line x1="{_SVG_L}" y1="{gy:.1f}" x2="{_SVG_W - _SVG_R}" y2="{gy:.1f}" '
                   f'stroke="#e5e7eb" stroke-width="1"/>')
        out.append(f'<text x="{_SVG_L - 8}" y="{gy + 4:.1f}" text-anchor="end" font-size="12" '
                   f'fill="#6b7280">{tv:.3g}</text>')
    for k, (cid, _) in enumerate(pts):                         # x labels: the checkpoint ids
        out.append(f'<text x="{x(k):.1f}" y="{_SVG_H - _SVG_B + 24}" text-anchor="middle" font-size="13" '
                   f'font-weight="600" fill="{_NOTE if cid in notes else "#374151"}">{escape(cid)}</text>')
        if cid in notes:                                       # a marked point: dashed line + its note
            nx = min(max(x(k), _SVG_L + 50), _SVG_W - 64)       # the note stays inside the picture
            out.append(f'<line x1="{x(k):.1f}" y1="{_SVG_T - 2}" x2="{x(k):.1f}" y2="{_SVG_H - _SVG_B}" '
                       f'stroke="{_NOTE}" stroke-width="2" stroke-dasharray="6 4"/>')
            out.append(f'<text x="{nx:.1f}" y="{_SVG_T - 8}" text-anchor="middle" font-size="13" '
                       f'font-weight="700" fill="{_NOTE}">{escape(notes[cid])}</text>')
    if len(pts) > 1:
        path = " ".join(f"{x(k):.1f},{y(v):.1f}" for k, (_, v) in enumerate(pts))
        out.append(f'<polyline points="{path}" fill="none" stroke="{_LINE}" stroke-width="5" '
                   f'stroke-linejoin="round" stroke-linecap="round"/>')
    for k, (_, v) in enumerate(pts):
        cx, cy = x(k), y(v)
        ly = cy - 16 if cy - 16 > _SVG_T - 6 else cy + 28        # the value above its dot, below at the top
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="{_DOT}" stroke="#ffffff" stroke-width="3"/>')
        out.append(f'<text x="{cx:.1f}" y="{ly:.1f}" text-anchor="middle" font-size="14" font-weight="700" '
                   f'fill="#111827" stroke="#ffffff" stroke-width="4" paint-order="stroke">'
                   f'{escape(fmt(measure, v))}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def history_charts(cps: list[dict], prices: dict) -> dict[str, str]:
    """The kept chain's trend charts: {file name: SVG}, for `letter_lab.py history` to write beside
    history.md. A chart with no values yet is left out (history.md says so instead)."""
    chain = kept_chain(cps)
    sums = {c["id"]: summary(c, prices) for c in chain}
    notes = {c["id"]: "Flex PayGo used" for c in chain if service_tier(c) == "flex"}
    charts = {}
    for m, name, title, y_label, top in HISTORY_CHARTS:
        svg = svg_chart(m, title, y_label, [(c["id"], sums[c["id"]][m]) for c in chain], top, notes)
        if svg is not None:
            charts[name] = svg
    return charts


def floors_cell(cp: dict, cps: list[dict]) -> str:
    """History's Floors cell (docs/quality-gate-plan.md): what `checkpoint --gate` recorded; when a later
    writer repeat of it was gated, that one's (the draws pooled). A dash when it was never gated."""
    gone = _replaced(cps)
    reps = [c for c in cps if c.get("aa_of") == cp["id"] and c["id"] not in gone and "gate" in c
            and aa_kind(c, cp) == WRITER_JUDGE]
    shown = reps[-1] if reps else cp
    if "gate" not in shown:
        return DASH
    fb = shown["floors_below"]
    text = "not gated (not the A/B mean)" if fb is None else "all met" if not fb else f"**below {', '.join(fb)}**"
    return f"{text} (gate {shown['gate']}" + (f", pooled with {shown['id']})" if reps else ")")


def _judge_cell(cp: dict) -> str:
    backends = cp["settings"].get("judge_backends", [])
    return f"`{cp['comparable'].get('judge')}` ({', '.join(backends) or UNKNOWN})"


def render_history(cps: list[dict], prices: dict, set_name: str = "v2") -> str:
    """The history report (plan §5): kept chain, trends, not kept, measure checkpoints, noise refs."""
    by_id, gone = {c["id"]: c for c in cps}, _replaced(cps)
    chain = kept_chain(cps)
    sums = {c["id"]: summary(c, prices) for c in cps if c["kind"] == "letters"}
    # The Floors column appears once any checkpoint was made with --gate (until then the report is unchanged).
    gated = any("gate" in c for c in cps)
    f_head, f_rule = (" Floors |", "---|") if gated else ("", "")

    def f_cell(c: dict) -> str:
        return f" {floors_cell(c, cps)} |" if gated else ""

    # The Engine column appears once the letters checkpoints use more than one engine (the workflow
    # became the default at D-A, docs/workflow-default-plan.md); until then the report is unchanged.
    live = [c for c in cps if c["kind"] == "letters" and c["id"] not in gone]
    mixed = len({c["settings"].get("engine") for c in live}) > 1
    e_head, e_rule = (" Engine |", "---|") if mixed else ("", "")

    def e_cell(c: dict) -> str:
        return f" {_esc(c['settings'].get('engine') or '') or DASH} |" if mixed else ""

    lines = [f"# Experiment history (eval set {set_name})", "",
             f"Written by `letter_lab.py history --set {set_name}` from `evals/results/{set_name}/checkpoints.jsonl`. "
             "Don't edit it by hand: run the command again. $ are at today's prices (`client.PRICES`); "
             "differences are over the ads both checkpoints share, with their noise label (a `compare` "
             "report gives the detail).", ""]

    # 1. Kept chain
    lines += ["## 1. Kept chain", "",
              "Every kept checkpoint, oldest first: what is in use now is the last row.", ""]
    if not chain:
        lines.append("No kept letters checkpoint yet.")
    else:
        lines += ["| Checkpoint | Date | Experiment |" + e_head + " Note | Judge | Letters | " +
                  " | ".join(HISTORY_NAMES[m] for m in HISTORY_MEASURES) + " |" + f_head,
                  "|---|---|---|" + e_rule + "---|---|---|" + "---|" * len(HISTORY_MEASURES) + f_rule]
        for c in chain:
            s = sums[c["id"]]
            lines.append(f"| {c['id']} | {c['created'][:10]} | {_esc(c['experiment'])} |{e_cell(c)} "
                         f"{_esc(c['note']) or DASH} | "
                         f"{_judge_cell(c)} | {s['letters']} | " +
                         " | ".join(fmt(m, s[m]) for m in HISTORY_MEASURES) + " |" + f_cell(c))
        if gated:
            lines += ["", "*Floors*: the quality gate's floors the checkpoint is below, as `checkpoint --gate` "
                      "recorded them (docs/quality-gate-plan.md; warnings only, never a refusal). A dash: not gated."]
        first = chain[0]
        lines += ["", "Change from the parent:", ""]
        lines += _change_table(cps, [(c, by_id.get(c["parent"])) for c in chain], prices, "Parent")
        lines += ["", f"Change from {first['id']}, the first kept checkpoint:", ""]
        lines += _change_table(cps, [(c, first if c is not first else None) for c in chain], prices, "From")
    vertex = _vertex_lines([c for c in cps if c["kind"] == "letters" and c["id"] not in gone])
    if vertex:
        lines += [""] + vertex
    changes = price_changes([c for c in cps if c["kind"] == "letters"], prices)
    if changes:
        lines += ["", "Prices that differ from today's (every $ above is at today's):"]
        for cid, m, then, now in changes:
            today = (f"${now[0]:.2f} / ${now[1]:.2f} / ${now[2]:.3f}" if now else "not in today's table (unknown)")
            lines.append(f"- {cid}, `{m}`: ${then[0]:.2f} / ${then[1]:.2f} / ${then[2]:.3f} then; today {today}.")

    # 2. Trends
    lines += ["", "## 2. Trends", "",
              "The kept chain as three line charts, each value written beside its dot (SVG files beside this "
              "report, written with it). The table above has the same numbers.", ""]
    switches = [f"{c['id']} ({_esc(p['settings'].get('engine') or DASH)} → {_esc(c['settings'].get('engine') or DASH)})"
                for p, c in zip(chain, chain[1:]) if p["settings"].get("engine") != c["settings"].get("engine")]
    if switches:
        lines += ["Engine changes along the chain: " + ", ".join(switches) + ".", ""]
    # A checkpoint run on Flex PayGo is marked on every chart (a dashed line through its point,
    # "Flex PayGo used" at its top) and named here, so the jump in cost and time explains itself
    # (docs/flex-paygo-plan.md, owner 2026-12-10). A chain with no Flex checkpoint reads as it always did.
    flex = [c["id"] for c in chain if service_tier(c) == "flex"]
    if flex:
        lines += [f"Flex PayGo used: {', '.join(flex)} (marked on the charts). Flex PayGo serves the same model and "
                  f"prompt at {FLEX_DISCOUNT:.0%} of the price, more slowly, so the drop in cost and the rise in "
                  "seconds there come from the service tier, not the letter. It is a setting "
                  "(`letter_flex_enabled`) for background letters; clicked letters always run standard.", ""]
    for m, name, title, _, _ in HISTORY_CHARTS:
        has = any(sums[c["id"]][m] is not None for c in chain)
        lines += [f"![{title}]({name})" if has else f"*{title}: no values yet.*", ""]

    # 3. Not kept
    lines += ["## 3. Not kept", "",
              "Experiments that were tried and not adopted, against their parent (failures stay on record, D4).", ""]
    dropped = [c for c in cps if c["kind"] == "letters" and not c["kept"] and not c.get("aa_of")
               and c["id"] not in gone]
    if not dropped:
        lines.append("None yet.")
    else:
        lines += ["| Checkpoint | Date | Experiment |" + e_head + " Verdict | Note | Parent | " +
                  " | ".join(HISTORY_NAMES[m] for m in HISTORY_MEASURES) + " |" + f_head,
                  "|---|---|---|" + e_rule + "---|---|---|" + "---|" * len(HISTORY_MEASURES) + f_rule]
        noises = []
        for c in dropped:
            cells = []
            for m in HISTORY_MEASURES:
                text, nz = _diff_cell(cps, by_id.get(c["parent"]), c, m, prices)
                cells.append(text)
                noises += [nz] if nz else []
            lines.append(f"| {c['id']} | {c['created'][:10]} | {_esc(c['experiment'])} |{e_cell(c)} {c['verdict']} | "
                         f"{_esc(c['note']) or DASH} | {c['parent'] or DASH} | " + " | ".join(cells) + " |" +
                         f_cell(c))
        lines += footnotes(noises)

    # 4. Measure checkpoints
    lines += ["", "## 4. Measure checkpoints", "",
              "Experiments measured without writing letters (E1-style), one table per experiment.", ""]
    measures = [c for c in cps if c["kind"] == "measure" and c["id"] not in gone]
    if not measures:
        lines.append("None yet.")
    for exp in dict.fromkeys(c["experiment"] for c in measures):
        group = [c for c in measures if c["experiment"] == exp]
        names = list(dict.fromkeys(m for c in group for m in c["measures"]))
        lines += [f"### {_esc(exp)}", "",
                  "| Checkpoint | Date | Kept | Verdict | Note | " + " | ".join(_esc(n) for n in names) + " |",
                  "|---|---|---|---|---|" + "---|" * len(names)]
        for c in group:
            vals = [f"{c['measures'][n]:g}" if n in c["measures"] else DASH for n in names]
            lines.append(f"| {c['id']} | {c['created'][:10]} | {_yes(c['kept'])} | {c['verdict']} | "
                         f"{_esc(c['note']) or DASH} | " + " | ".join(vals) + " |")
        lines.append("")

    # 5. Noise references
    lines += ["", "## 5. Noise references", "",
              "Each repeat check (A/A): how much a letter's number moved between two checkpoints that should match "
              "(s, the standard deviation of the per-letter differences). `compare` uses the most recent one that "
              "fits (plan §3.3). *Never moved* = s is 0, which gives no reference.", ""]
    pairs = aa_pairs(cps)
    if not pairs:
        lines.append("No repeat check yet.")
    else:
        heads = []
        cols = []
        for p in pairs:
            n = len(pair(p["of"], p["aa"])["pairs"])
            heads.append(f"{p['aa']['id']} vs {p['of']['id']} ({p['kind']}, {n} letters, "
                         f"{p['aa']['comparable'].get('judgings')} judging)")
            cols.append((p, pair(p["of"], p["aa"])["pairs"]))
        lines += ["| Measure | " + " | ".join(heads) + " |", "|---|" + "---|" * len(heads)]
        for m, kind in MEASURES:
            cells = []
            for p, prs in cols:
                if kind == WRITER and p["kind"] == JUDGE_ONLY:
                    cells.append("not a reference (same letters)")
                    continue
                sd = diff_stats(prs, m, prices)["sd"]
                cells.append(DASH if sd is None else "0 (never moved)" if not sd else fmt(m, sd))
            lines.append(f"| {MEASURE_NAMES[m]} | " + " | ".join(cells) + " |")
    return "\n".join(lines).rstrip("\n") + "\n"


LIST_HEADERS = ("Checkpoint", "Date", "Kind", "Experiment", "Kept", "Verdict", "Parent", "Repeats", "Points",
                "$ / letter", "Seconds / letter", "Note")
LIST_TEXT_HEADERS = LIST_HEADERS[:10] + ("Seconds",) + LIST_HEADERS[11:]  # shorter in a terminal
NO_CHECKPOINTS = "No checkpoints yet.\n"


def _one_line(text) -> str:
    """The owner's note / experiment on one line (it may hold a line break)."""
    return str(text).replace("\r", " ").replace("\n", " ").strip()


def list_rows(cps: list[dict], prices: dict) -> list[list[str]]:
    """The `checkpoints` cells (plan §2), one list per checkpoint, as plain text; render_list adds the
    markdown escaping and render_list_text the padding, so both show the same cells."""
    replaced_by = {c["replaces"]: c["id"] for c in cps if c.get("replaces")}
    rows = []
    for c in cps:
        cid = c["id"] + (f" (replaced by {replaced_by[c['id']]})" if c["id"] in replaced_by else "")
        note = _one_line(c["note"]) or DASH
        if c["kind"] == "measure":
            vals = ", ".join(f"{k}={v:g}" for k, v in c["measures"].items())
            cells = [DASH, DASH, DASH]
            note = f"{vals}; {note}" if note != DASH else vals
        else:
            s = summary(c, prices)
            cells = [fmt("points", s["points"]), fmt("cost_today", s["cost_today"]), fmt("seconds", s["seconds"])]
        rows.append([cid, c["created"][:10], c["kind"], _one_line(c["experiment"]), _yes(c["kept"]), c["verdict"],
                     c["parent"] or DASH, c.get("aa_of") or DASH, *cells, note])
    return rows


def render_list(cps: list[dict], prices: dict) -> str:
    """`checkpoints --markdown`: the list as a markdown table (for pasting into a doc)."""
    if not cps:
        return NO_CHECKPOINTS
    lines = ["| " + " | ".join(LIST_HEADERS) + " |", "|" + "---|" * len(LIST_HEADERS)]
    lines += ["| " + " | ".join(_esc(cell) for cell in row) + " |" for row in list_rows(cps, prices)]
    return "\n".join(lines) + "\n"


def render_list_text(cps: list[dict], prices: dict) -> str:
    """`checkpoints` in a terminal: the same cells in padded columns, Note last so a long note is the
    only thing that wraps."""
    if not cps:
        return NO_CHECKPOINTS
    return "\n".join(align([list(LIST_TEXT_HEADERS)] + list_rows(cps, prices))) + "\n"


# ---------------------------------------------------------------------------
# Markdown -> terminal text. The reports stay markdown (GitHub draws them); what a command prints in
# a terminal goes through terminal_text, which only changes the layout, never a number or a word.
# ---------------------------------------------------------------------------
_PIPE = re.compile(r"(?<!\\)\|")  # a cell border, not an escaped \| inside a cell
_RULE = re.compile(r"\|(\s*:?-+:?\s*\|)+")  # a table's |---|---| line


def align(rows: list[list[str]]) -> list[str]:
    """Rows of cells in padded columns, two spaces apart, no trailing spaces."""
    n = max(len(r) for r in rows)
    rows = [r + [""] * (n - len(r)) for r in rows]
    widths = [max(len(r[i]) for r in rows) for i in range(n)]
    return ["  ".join(cell.ljust(w) for cell, w in zip(r, widths)).rstrip() for r in rows]


def _plain(text: str) -> str:
    return text.replace("**", "").replace("`", "")


def terminal_text(lines: list[str]) -> str:
    """Markdown lines as terminal text: each table in aligned columns (its |---| line dropped, \\| back
    to |), headings without their #, and no ** or backticks."""
    out, table = [], []
    for line in lines + [""]:
        if line.lstrip().startswith("|"):
            if not _RULE.fullmatch(line.strip()):
                cells = _PIPE.split(line.strip())[1:-1]
                table.append([_plain(c.strip().replace("\\|", "|")) for c in cells])
            continue
        if table:
            out += align(table)
            table = []
        out.append(_plain(line).lstrip("#").strip() if line.startswith("#") else _plain(line).rstrip())
    return "\n".join(out[:-1]) + "\n"


# ---------------------------------------------------------------------------
# The JSONL file: append-only (plan D1)
# ---------------------------------------------------------------------------
def dumps(cp: dict) -> str:
    return json.dumps(cp, ensure_ascii=True)


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for i, cp in enumerate(out):
        if cp.get("id") != f"c{i}":
            raise CheckpointError(f"{path.name} line {i + 1} is {cp.get('id')}, expected c{i}: the file was edited")
    return out


def append(path: Path, cp: dict) -> None:
    """Add one line. Never rewrites the file: earlier lines stay byte-for-byte as they were."""
    existing = load(path)
    if cp["id"] != f"c{len(existing)}":
        raise CheckpointError(f"{cp['id']} would not be the next id (c{len(existing)}); rebuild it")
    check_allowlist(cp)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = path.read_bytes() if path.exists() else b""
    with path.open("ab") as fh:
        if raw and not raw.endswith(b"\n"):
            fh.write(b"\n")
        fh.write((dumps(cp) + "\n").encode("utf-8"))


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
