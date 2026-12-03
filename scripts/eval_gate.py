"""The letter quality gate (docs/quality-gate-plan.md): the floors (§2) and the change warnings (§3)
of a letters checkpoint, against a frozen gate file (evals/results/v2/gate-<version>.json).

WARNINGS ONLY (owner, 2026-12-03). Nothing here refuses, blocks or stops anything: a checkpoint below
a floor still saves and can be kept; whether to keep it is always the owner's call. The gate prints a
scorecard and `checkpoint --gate` records the floors a version is below (`floors_below`).

Units (plan §2): totals over the dev letters, the A/B grader mean (a checkpoint with several judgings
averages them, as c6 does). Every number comes from the checkpoint record, which letter_points scored
(charged issues, levels, VALUES): missed important rows = missed_row low, must-cover = missed_row high,
relevant = the letters' `relevant` flag, "stopped at a limit" = letters not clean.

Several writer draws (an arm and its writer + judge repeats, `aa_of`) are pooled (plan §3, CHECK):
each floor is the mean over the draws of the draw's own value, and each change line pairs the ads'
per-draw means.

Pure functions: checkpoints, a gate and a price table in, numbers and markdown lines out. No LLM, no
judge call, no file written (letter_lab.py reads the gate file and writes the reports).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_checkpoints as ec  # noqa: E402
import letter_points as lp  # noqa: E402

OK, CHECK, WARN, BELOW = "OK", "CHECK", "WARN", "BELOW"
NO_VALUE = "no value"
_EPS = 1e-9
VERSION = re.compile(r"v\d{1,3}")
FLOOR_ID = re.compile(r"F\d{1,2}")
_OPS = {">=": lambda v, x: v >= x - _EPS, "<=": lambda v, x: v <= x + _EPS,
        ">": lambda v, x: v > x + _EPS, "<": lambda v, x: v < x - _EPS}
# One-sided 90% t quantiles by degrees of freedom (line 10's upper bound); past 30, the normal 1.2816.
T90 = (None, 3.078, 1.886, 1.638, 1.533, 1.476, 1.440, 1.415, 1.397, 1.383, 1.372, 1.363, 1.356, 1.350, 1.345,
       1.341, 1.337, 1.333, 1.330, 1.328, 1.325, 1.323, 1.321, 1.319, 1.318, 1.316, 1.315, 1.314, 1.313, 1.311,
       1.310)


class GateError(Exception):
    """The gate file is missing, malformed or edited (a usage error, never a verdict on a checkpoint)."""


# ---------------------------------------------------------------------------
# The gate file. Frozen: each version's content hash is pinned here, so an edit is caught when the
# gate is used (a change is a new version: a new file and a new line here, on purpose).
# ---------------------------------------------------------------------------
FROZEN = {"v1": "953f2ee3c1a5fabff7c89a18c23d98b96fdb7eac89b3384cc178da94df2452d1"}


def content_sha(gate: dict) -> str:
    """SHA-256 of the gate's content as canonical JSON (line endings and spacing don't count)."""
    return hashlib.sha256(json.dumps(gate, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()


def gate_path(results_dir: Path, version: str) -> Path:
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise GateError(f"--gate {version!r}: a gate version is v1, v2, ...")
    return results_dir / f"gate-{version}.json"


def load_gate(results_dir: Path, version: str) -> dict:
    path = gate_path(results_dir, version)
    if not path.exists():
        raise GateError(f"no gate file {path.name} in {results_dir}")
    gate = json.loads(path.read_text(encoding="utf-8"))
    if version not in FROZEN:
        raise GateError(f"gate-{version} is not frozen (eval_gate.FROZEN has no hash for it)")
    if content_sha(gate) != FROZEN[version]:
        raise GateError(f"{path.name} differs from the frozen gate-{version}: a frozen gate is never edited; "
                        "a change is a new version")
    check_gate(gate, version)
    return gate


def check_gate(gate: dict, version: str | None = None) -> None:
    """The shape the code relies on; a frozen file that fails it is a bug, so say exactly where."""
    if version is not None and (gate.get("version") != version or gate.get("name") != f"gate-{version}"):
        raise GateError(f"gate-{version}.json names itself {gate.get('name')!r} / {gate.get('version')!r}")
    for f in ("anchor", "unit", "floors", "lines"):
        if f not in gate:
            raise GateError(f"gate file has no {f!r}")
    ids = [f["id"] for f in gate["floors"]]
    if len(set(ids)) != len(ids) or not all(FLOOR_ID.fullmatch(i) for i in ids):
        raise GateError(f"floor ids must be unique F1, F2, ...: {ids}")
    for f in gate["floors"]:
        for p in f["parts"]:
            if p["measure"] not in MEASURE_NAMES or len({"min", "max"} & set(p)) != 1:
                raise GateError(f"{f['id']}: a part is a known measure with one of min / max: {p}")
    for line in gate["lines"]:
        for fid in line.get("floors", []):
            if fid not in ids:
                raise GateError(f"line {line['line']} points at {fid}, which is not a floor")
        for c in line.get("checks", []):
            if c["against"] not in ("parent", "anchor") or c["stat"] not in ("mean_diff", "total_diff"):
                raise GateError(f"line {line['line']}: {c}")
            for k in ("ok", "warn"):
                if c[k][0] not in _OPS:
                    raise GateError(f"line {line['line']}: {k} operator {c[k][0]!r}")
        if "cheaper" in line and line["cheaper"]["upper_bound"] != 0.9:
            raise GateError("line 10's upper bound is the one-sided 90% one (T90)")


# ---------------------------------------------------------------------------
# Absolute measures of one checkpoint (the floors' values)
# ---------------------------------------------------------------------------
MEASURE_NAMES = {
    "points.mean": "points mean", "points.relevant": "points mean, relevant",
    **{f"{m}.{f}": f"{m} {f}" for m in lp.METRICS for f in ("n", "low", "high", "letters")},
    "letters.over_words": "letters over the word limit", "letters.points_below_6": "letters below 6.0",
    "letters.points_below_5": "letters below 5.0", "letters.not_clean": "letters not clean",
}


def _judged(cp: dict) -> list[dict]:
    return [r for r in cp["letters"] if r["points"] is not None]


def has_problem(row: dict, metric: str) -> float:
    """The A/B mean of "this letter has the problem" (plan §2's "letters with ...").

    The record keeps each judging's A/B mean count (`problems_each`), not each grader's, so one
    judging counts min(1, that mean): one grader flags it = 0.5, both = 1. It is exact unless a single
    grader alone flags it twice or more, which counts the letter fully (an upper bound, never lower)."""
    each = row.get("problems_each") or [{metric: row["problems"].get(metric, {"n": 0})}]
    return sum(min(1.0, e[metric]["n"]) for e in each) / len(each)


def measures(cp: dict, max_words: int) -> dict[str, float | None]:
    """Every floor measure of one checkpoint (one writer draw): totals over its judged letters."""
    judged = _judged(cp)
    rel = [r["points"] for r in judged if r["relevant"] is True]
    out: dict[str, float | None] = {
        "points.mean": sum(r["points"] for r in judged) / len(judged) if judged else None,
        "points.relevant": sum(rel) / len(rel) if rel else None,
    }
    for m in lp.METRICS:
        for f in ("n", "low", "high"):
            out[f"{m}.{f}"] = sum(r["problems"][m][f] for r in judged)
        out[f"{m}.letters"] = sum(has_problem(r, m) for r in judged)
    out["letters.over_words"] = sum(1 for r in cp["letters"] if (r["words"] or 0) > max_words)
    out["letters.points_below_6"] = sum(1 for r in judged if r["points"] < 6)
    out["letters.points_below_5"] = sum(1 for r in judged if r["points"] < 5)
    out["letters.not_clean"] = sum(1 for r in cp["letters"] if r["clean"] is not True)
    return out


def pooled_measures(draws: list[dict], max_words: int) -> dict[str, float | None]:
    """The mean over the draws of each draw's own value (one draw: its values)."""
    each = [measures(d, max_words) for d in draws]
    return {k: None if any(e[k] is None for e in each) else sum(e[k] for e in each) / len(each) for k in each[0]}


# ---------------------------------------------------------------------------
# Draws: the checkpoints scored together
# ---------------------------------------------------------------------------
def draws(cps: list[dict], cp: dict | None) -> list[dict]:
    """The writer draws the gate scores together for `cp`: the checkpoint it repeats (or cp itself),
    then every writer + judge repeat of that one (`aa_of`, another run), oldest first, none replaced.
    A judge-only repeat (the same letters judged again) is not another draw."""
    if cp is None:
        return []
    by_id, gone = {c["id"]: c for c in cps}, ec._replaced(cps)
    root = by_id.get(cp.get("aa_of")) or cp
    reps = [c for c in cps if c.get("aa_of") == root["id"] and c["id"] not in gone
            and ec.aa_kind(c, root) == ec.WRITER_JUDGE]
    return [root] + reps


# ---------------------------------------------------------------------------
# The unit and line 0 (run valid)
# ---------------------------------------------------------------------------
def unit_problems(ds: list[dict]) -> list[str]:
    """Why these draws are not in the gate's unit (the A/B grader mean): an empty list when they are."""
    out = []
    for d in ds:
        c = d["comparable"]
        if c.get("estimator") != "ab-mean":
            out.append(f"{d['id']} is scored {c.get('estimator') or 'by the panel (no fingerprint)'}, not the A/B mean")
            continue
        judged = _judged(d)
        a_only = [r for r in judged if r.get("panel_shape") != "AB"]
        if a_only:
            out.append(f"{d['id']} was judged by grader A only on {len(a_only)} of {len(judged)} letters")
    return out


def valid_problems(ds: list[dict], gate: dict) -> list[str]:
    """Line 0: what keeps this from being a result (empty = valid). v2-check and the judge pin are
    checked when the run is judged and checkpointed, not here."""
    u, out = gate["unit"], []
    for d in ds:
        c, n, judged = d["comparable"], len(d["letters"]), len(_judged(d))
        if n != u["letters"]:
            out.append(f"{d['id']} has {n} letters, not {u['letters']}")
        if judged != n:
            out.append(f"{d['id']} has {n - judged} letter(s) not judged")
        for f in ("set", "split", "judge"):
            if c.get(f) != u[f]:
                out.append(f"{d['id']}: {f} is {c.get(f)!r}, the gate's is {u[f]!r}")
        for f, what in (("scorer_sha256", "scripts/letter_points.py"), ("answer_key_sha", "the answer keys")):
            if c.get(f) != u[f]:
                out.append(f"{d['id']}: {what} differ from the gate's (the floors need re-deriving as a new gate "
                           "version)")
    return out + unit_problems(ds)


# ---------------------------------------------------------------------------
# Floors
# ---------------------------------------------------------------------------
def floor_results(gate: dict, values: dict[str, float | None]) -> list[dict]:
    """Each floor: its parts with value and limit, and OK / BELOW (None when a value is missing)."""
    out = []
    for f in gate["floors"]:
        parts = []
        for p in f["parts"]:
            v = values[p["measure"]]
            op, limit = (">=", p["min"]) if "min" in p else ("<=", p["max"])
            parts.append({"measure": p["measure"], "value": v, "op": op, "limit": limit,
                          "ok": None if v is None else _OPS[op](v, limit)})
        oks = [p["ok"] for p in parts]
        result = None if None in oks else OK if all(oks) else BELOW
        out.append({"id": f["id"], "name": f["name"], "parts": parts, "result": result})
    return out


# ---------------------------------------------------------------------------
# Change lines (§3)
# ---------------------------------------------------------------------------
def _per_ad(ds: list[dict], measure: str, prices: dict) -> dict[str, float]:
    """key -> the mean over the draws of the letter's value (draws without it are left out)."""
    vals: dict[str, list[float]] = {}
    for d in ds:
        for r in d["letters"]:
            v = ec.value(r, measure, prices)
            if v is not None:
                vals.setdefault(r["key"], []).append(v)
    return {k: sum(vs) / len(vs) for k, vs in vals.items()}


def _relevant(ds: list[dict]) -> set[str]:
    """Ads relevant in every draw that has them."""
    seen: dict[str, set] = {}
    for d in ds:
        for r in d["letters"]:
            seen.setdefault(r["key"], set()).add(r["relevant"])
    return {k for k, v in seen.items() if v == {True}}


def _diffs(sub: list[dict], ref: list[dict], measure: str, group: str, prices: dict,
           skip: set[str]) -> list[float]:
    a, b = _per_ad(ref, measure, prices), _per_ad(sub, measure, prices)
    keys = sorted((set(a) & set(b)) - skip)
    if group == "relevant":
        both = _relevant(sub) & _relevant(ref)
        keys = [k for k in keys if k in both]
    return [b[k] - a[k] for k in keys]


def _grade(v: float, ok: list, warn: list) -> str:
    return OK if _OPS[ok[0]](v, ok[1]) else WARN if _OPS[warn[0]](v, warn[1]) else CHECK


def _comparable(sub: list[dict], ref: list[dict]) -> tuple[str | None, set[str]]:
    """(why the two can't be compared, or None; ads judged under different answer keys, left out)."""
    skip: set[str] = set()
    for x in ref:
        for y in sub:
            if x is y:
                continue
            try:
                ec.check_comparable(x, y)
            except ec.CheckpointError as e:  # the reason only, as history's "not comparable (...)" cell
                return "not comparable: " + str(e).split(": ", 1)[-1].split(" (")[0].split("; ")[0], skip
            skip |= set(ec.key_changes(x, y))
    return None, skip


def upper90(d: list[float]) -> float | None:
    """The one-sided 90% upper bound of the mean paired difference (None under 2 pairs)."""
    if len(d) < 2:
        return None
    df = len(d) - 1
    t = T90[df] if df < len(T90) else 1.2816
    return sum(d) / len(d) + t * ec._sd(d) / math.sqrt(len(d))


def line_results(gate: dict, sub: list[dict], refs: dict[str, list[dict]], floors: list[dict],
                 valid: list[str], prices: dict) -> list[dict]:
    """One row per check of each §3 line. refs: {"parent": draws, "anchor": draws} (empty = none)."""
    by_floor = {f["id"]: f for f in floors}
    why_not = {}
    for name, ref in refs.items():
        why_not[name] = (f"no {name}", set()) if not ref else _comparable(sub, ref)
    out = []
    for line in gate["lines"]:
        n = line["line"]
        if line.get("valid"):
            out.append({"line": n, "name": line["name"], "against": None, "value": "; ".join(valid) or "valid",
                        "rule": f"{gate['unit']['letters']} letters, all judged; {gate['unit']['split']} split, judge "
                                f"{gate['unit']['judge']}, A/B mean", "result": WARN if valid else OK})
            continue
        if "floors" in line:
            fs = [by_floor[f] for f in line["floors"]]
            res = [f["result"] for f in fs]
            out.append({"line": n, "name": line["name"], "against": None, "floor": True,
                        "value": ", ".join(f"{f['id']} {f['result'] or NO_VALUE}" for f in fs),
                        "rule": "the floor wins (§2)",
                        "result": None if None in res else OK if all(r == OK for r in res) else BELOW})
            continue
        if "cheaper" in line:
            ch = line["cheaper"]
            ref = refs[ch["against"]]
            why, skip = why_not[ch["against"]]
            row = {"line": n, "name": line["name"], "against": ch["against"],
                   "rule": "OK: cost or time 90% upper bound < 0, and the plan's own target"}
            if why:
                out.append(row | {"value": why, "result": None})
                continue
            parts, cheaper = [], False
            for m in ch["measures"]:
                what, unit = ("cost", "") if m.startswith("cost") else ("time", " s")
                d = _diffs(sub, ref, m, "all", prices, skip)
                if not d:
                    parts.append(f"{what}: no paired value")
                    continue
                up = upper90(d)
                cheaper |= up is not None and up < 0
                parts.append(f"{what} {ec.fmt(m, sum(d) / len(d), True)}{unit} (upper {ec.fmt(m, up, True)}{unit})")
            out.append(row | {"value": "; ".join(parts), "result": OK if cheaper else WARN})
            continue
        for c in line["checks"]:
            ref = refs[c["against"]]
            why, skip = why_not[c["against"]]
            row = {"line": n, "name": c["name"], "against": c["against"],
                   "rule": f"OK {c['ok'][0]} {c['ok'][1]:+g}; WARN {c['warn'][0]} {c['warn'][1]:+g}"}
            if why:
                out.append(row | {"value": why, "result": None})
                continue
            d = _diffs(sub, ref, c["measure"], c["group"], prices, skip)
            if not d:
                out.append(row | {"value": "no paired letters", "result": None})
                continue
            v = sum(d) / len(d) if c["stat"] == "mean_diff" else sum(d)
            text = f"{v:+.2f} over {len(d)} ads"
            other = [x["id"] for x in refs["parent"]] != [x["id"] for x in ref]
            if c["against"] == "anchor" and refs["parent"] and other and not why_not["parent"][0]:
                dp = _diffs(sub, refs["parent"], c["measure"], c["group"], prices, why_not["parent"][1])
                if dp:
                    pv = sum(dp) / len(dp) if c["stat"] == "mean_diff" else sum(dp)
                    text += f" (vs parent {pv:+.2f})"
            out.append(row | {"value": text, "result": _grade(v, c["ok"], c["warn"])})
    return out


# ---------------------------------------------------------------------------
# The whole gate
# ---------------------------------------------------------------------------
def evaluate(cps: list[dict], gate: dict, subject: dict, parent: dict | None, prices: dict) -> dict:
    """The scorecard of `subject` (pooled with its writer repeats) against `parent` and the gate's anchor.
    cps must hold every checkpoint named (the subject included). Never raises on a result."""
    by_id = {c["id"]: c for c in cps}
    sub = draws(cps, subject)
    if parent is not None and draws(cps, parent)[0]["id"] == sub[0]["id"]:
        parent = by_id.get(sub[0]["parent"])  # a repeat's parent is the draw it repeats: use the pool's parent
    par = draws(cps, parent)
    anc = draws(cps, by_id.get(gate["anchor"]))
    values = pooled_measures(sub, gate["unit"]["max_words"])
    floors = floor_results(gate, values)
    unit = unit_problems(sub)
    valid = valid_problems(sub, gate)
    lines = line_results(gate, sub, {"parent": par, "anchor": anc}, floors, valid, prices)
    below = [f["id"] for f in floors if f["result"] == BELOW]
    return {"gate": gate["name"], "version": gate["version"], "subject": [d["id"] for d in sub],
            "parent": [d["id"] for d in par], "anchor": [d["id"] for d in anc], "anchor_id": gate["anchor"],
            "judgings": {d["id"]: d["comparable"].get("judgings") for d in sub},
            "letters": gate["unit"]["letters"], "values": values, "floors": floors, "unit": unit, "valid": valid,
            "lines": lines, "below": below,
            # What `checkpoint --gate` records: None when the draws are not in the gate's unit (never a guess).
            "floors_below": None if unit else below}


# ---------------------------------------------------------------------------
# The scorecard (markdown; letter_lab prints it through ec.terminal_text)
# ---------------------------------------------------------------------------
def _fmt_value(measure: str, v: float | None) -> str:
    if v is None:
        return NO_VALUE
    if measure.startswith("points."):
        return f"{v:.2f}"
    return f"{v:.1f}" if abs(v - round(v)) > _EPS else f"{v:.0f}"


def _fmt_limit(op: str, limit: float) -> str:
    if op == "<=" and limit == 0:
        return "0"
    return f"{'≥' if op == '>=' else '≤'} {limit:g}"


def result_line(res: dict) -> str:
    """The one-line result: 'all floors met' or 'below 2 floors: F7, F10', and the change warnings."""
    if res["unit"]:
        head = ("not a gate result: " + "; ".join(res["unit"]) + ". The gate's unit is the A/B grader mean, so the "
                "numbers above are not its numbers and no floors are recorded")
    elif res["below"]:
        head = f"below {len(res['below'])} floor{'s' if len(res['below']) > 1 else ''}: {', '.join(res['below'])}"
    else:
        head = "all floors met"
    flagged = {}
    for ln in res["lines"]:
        if ln["result"] in (CHECK, WARN):
            flagged.setdefault(ln["result"], []).append(str(ln["line"]))
    warn = "; ".join(f"{k} on line{'s' if len(v) > 1 else ''} {', '.join(dict.fromkeys(v))}"
                     for k, v in sorted(flagged.items())) or "none"
    return f"Result: **{head}**. Change warnings: {warn}."


def render_scorecard(res: dict, number: str = "") -> list[str]:
    """The scorecard as markdown: '## <number> Quality gate vN', the floors, the change lines, the result."""
    ver = res["version"]
    sub = " + ".join(res["subject"])
    judg = ", ".join(f"{cid} {k} judging{'s' if k != 1 else ''}" for cid, k in res["judgings"].items())
    pooled = len(res["subject"]) > 1
    parent = " + ".join(res["parent"]) or "none"
    anchor = " + ".join(res["anchor"]) or f"{res['anchor_id']} (not found)"
    lines = [f"## {number + ' ' if number else ''}Quality gate {ver}", "",
             f"`evals/results/v2/{res['gate']}.json` (docs/quality-gate-plan.md). **Warnings only**: nothing is "
             "refused; keeping a version is the owner's call (a version kept below a floor says why in its note).", "",
             f"Checkpoint: **{sub}**" + (f" ({len(res['subject'])} writer draws pooled)" if pooled else "") +
             f". Parent: {parent}. Anchor: {anchor}.",
             f"Unit: totals over the {res['letters']} dev letters, A/B grader mean ({judg}; several judgings are "
             "averaged" + (", several draws are pooled: the mean of each draw's value" if pooled else "") + ")."]
    if res["unit"]:
        lines += ["", "**Not the gate's unit:** " + "; ".join(res["unit"]) + ". The values below are what the record "
                  "holds (grader A's where only A judged), shown for reference, not as a gate result."]
    lines += ["", "### Floors (§2)", "", f"| # | Floor | {sub} | Limit | Result |", "|---|---|---|---|---|"]
    for f in res["floors"]:
        vals = " / ".join(_fmt_value(p["measure"], p["value"]) for p in f["parts"])
        lims = " / ".join(_fmt_limit(p["op"], p["limit"]) for p in f["parts"])
        result = f["result"] or NO_VALUE
        lines.append(f"| {f['id']} | {f['name']} | {vals} | {lims} | {'**' + result + '**' if result == BELOW else result} |")
    lines += ["", "### Change warnings (§3)", "", "| Line | Check | Against | Value | Rule | Result |",
              "|---|---|---|---|---|---|"]
    for ln in res["lines"]:
        ref = {"parent": f"parent {' + '.join(res['parent']) or 'none'}",
               "anchor": f"anchor {' + '.join(res['anchor']) or res['anchor_id']}"}.get(ln["against"], ec.DASH)
        result = ln["result"] or "n/a"
        lines.append(f"| {ln['line']} | {ec._esc(ln['name'])} | {ref} | {ec._esc(ln['value'])} | {ec._esc(ln['rule'])} | "
                     f"{'**' + result + '**' if result in (CHECK, WARN, BELOW) else result} |")
    lines += ["", "Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), "
              "decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the "
              "checkpoint note.", "", result_line(res)]
    return lines
