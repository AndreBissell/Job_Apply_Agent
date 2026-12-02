"""Judge noise report (docs/judge-noise-plan.md, step 1): how much a frozen judge's points move when
the same letters are judged again, and what that means for the threshold an experiment must clear.

`letter_lab.py noise --set v2 <run> [--judge TAG[,TAG] ...]` reads every judging of one run's letters
(by default the run's single-judging checkpoints), rebuilds every grader's and every panel's points
from the saved answers with grading_panel's own functions, and writes the committed
evals/results/v2/noise-<run>.md. No LLM, no judge call, no database.

Two layers:
- `load_records` / `load_usage` / `load_owner` read the gitignored panels and keep **only numbers and
  ids**: points, cell codes (Y / N / none / low / high), metric names, row ids, ad keys and a SHA-256
  of each judge-facing packet. Every record is built field by field and checked by `check_record`.
- Everything else is pure: same-input groups, pooled SDs with their CI, the within-judging
  self-estimate, flips, predictability, per-problem noise, resampled thresholds and the design table.

PUBLIC REPO. The report is rendered from the records alone, so no quote, reason, note, doubt text,
row wording, title or profile text can reach it (tests/test_eval_noise.py plants a marker in every
text field of a fake panel and checks it never comes out).

Words used here:
- **judging**: one pass of the judge over the run's letters (one checkpoint; halves joined).
- **shape**: the graders a letter's judging had: `AB` (a full panel: A, B and an adjudicator for
  split cells) or `A` (one grader, as in a calibration run).
- **same-input group**: judgings of one letter whose judge-facing packet is identical (same letter,
  same answer key, same profile) and whose shape is `AB`. Only these are repeats of each other.
- **estimators**: `panel` (agreed cells from A, split cells from the adjudicator: today's score),
  `A`, `B`, and `ab` (the mean of A's and B's points, no adjudicator: the plan's D1).
"""

from __future__ import annotations

import copy
import json
import math
import random
import re
import statistics as st
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import letter_points as lp  # noqa: E402  the points scorer: stdlib only

ESTIMATORS = ("panel", "A", "B", "ab")
EST_NAMES = {"panel": "Panel (A + B + adjudicator), today", "A": "Grader A alone", "B": "Grader B alone",
             "ab": "Mean of A's and B's points, no adjudicator"}
# Cells of grading_panel.cells() that can change points, besides `req:<missable row>`, and their metric.
PROBLEM_CELLS = {"claims": "untrue", "weak_examples": "weak_example", "mix_ups": "mix_up", "generic": "generic",
                 "no_personal_reason": "no_personal_reason", "filler": "too_long"}
DEFAULT_SEED = 20261126
RESAMPLES = 20000
SIGN_FLIPS = 4000
CI_Z = 1.645  # a 90% interval
COIN_FLIP = (0.3, 0.7)  # a row whose share of Y grader answers lies in this range is a coin flip
EFFECT_80 = 2.84  # SE multiples: the effect a 2·SE threshold detects 80% of the time (2 + 0.84)
SIGMA_W = (0.0, 0.3, 0.5, 0.7)
# Each side is a list of writer draws, each judged k times (docs/judge-noise-plan.md § The decision rule).
DESIGNS = {"D1": ([1], [1]), "D2": ([3, 1], [1]), "D3": ([1, 1], [1, 1])}
DESIGN_NAMES = {"D1": "1 draw each side", "D2": "control b (3 judgings) + arm A, 1 arm draw",
                "D3": "2 draws each side"}


class NoiseError(Exception):
    """Inputs the report can't be built from honestly; the message says why."""


# ---------------------------------------------------------------------------
# Records: numbers and ids only
# ---------------------------------------------------------------------------
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:+-]{0,79}")
_SHA = re.compile(r"[0-9a-f]{64}")
_ROW = re.compile(r"R\d{1,3}[a-z]?")
_CELL = re.compile(r"req:R\d{1,3}[a-z]?|D\d{1,2}[a-z]?|" + "|".join(PROBLEM_CELLS))
_CODE = re.compile(r"-|Y|N|none|low|high|(low|high)(, (low|high)){1,19}")
RECORD_KEYS = ("judging", "tag", "key", "relevant", "shape", "packet", "stored", "points_cells", "row_cost",
               "split", "answers", "doubts")
ANSWER_KEYS = ("points", "cells", "issues", "cost")
ISSUE_KEYS = ("metric", "level", "row")


def row_order(rid: str) -> tuple[int, str]:
    """R2 before R10, R1 before R1b."""
    m = re.fullmatch(r"R(\d+)([a-z]?)", rid)
    return (int(m.group(1)), m.group(2)) if m else (10 ** 6, rid)


def _bad(where: str, why: str):
    raise NoiseError(f"{where}: {why}")


def _num(v, where: str) -> None:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        _bad(where, f"expected a number, not {type(v).__name__}")


def _str(v, pattern: re.Pattern, where: str) -> None:
    if not isinstance(v, str) or not pattern.fullmatch(v):
        _bad(where, "not an id of the allowed form (a text field must never reach the report)")


def check_record(rec: dict) -> None:
    """Every key and every value's form. A sentence can't pass for an id: no allowed form has a space
    except the comma-joined levels of a cell code."""
    if set(rec) != set(RECORD_KEYS):
        _bad("record", f"keys {sorted(set(rec) ^ set(RECORD_KEYS))} differ from the allowlist")
    for f in ("judging", "tag", "key"):
        _str(rec[f], _NAME, f)
    if rec["relevant"] not in (True, False, None):
        _bad("relevant", "must be true, false or null")
    if rec["shape"] not in ("A", "AB"):
        _bad("shape", "must be A or AB")
    _str(rec["packet"], _SHA, "packet")
    _num(rec["stored"], "stored")
    for c in rec["points_cells"] + rec["split"]:
        _str(c, _CELL, "cell id")
    for rid, v in rec["row_cost"].items():
        _str(rid, _ROW, "row id")
        _num(v, "row cost")
    for d in rec["doubts"]:
        if d != "other":
            _str(d, _ROW, "doubt row")
    if set(rec["answers"]) - {"A", "B", "panel"} or not {"A", "panel"} <= set(rec["answers"]):
        _bad("answers", "must be A, panel and optionally B")
    for who, a in rec["answers"].items():
        if set(a) != set(ANSWER_KEYS):
            _bad(f"answer {who}", "keys differ from the allowlist")
        _num(a["points"], "points")
        for c, code in a["cells"].items():
            _str(c, _CELL, "cell id")
            _str(code, _CODE, f"cell {c}")
        for c, v in a["cost"].items():
            _str(c, _CELL, "cell id")
            _num(v, "cell cost")
        for i in a["issues"]:
            if set(i) - set(ISSUE_KEYS) or i.get("metric") not in lp.METRICS or i.get("level") not in lp.LEVELS:
                _bad(f"answer {who}", "an issue must be {metric, level[, row]}")
            if "row" in i:
                _str(i["row"], _ROW, "issue row")


def _issues(issues: list[dict]) -> list[dict]:
    """letter_points issues stripped to metric / level / row: no quote, no label, no counts."""
    out = []
    for i in lp.present(issues):
        x = {"metric": i["metric"], "level": i["level"]}
        if i["metric"] == "missed_row":
            x["row"] = i["row"]
        out.append(x)
    return out


def cell_costs(issues: list[dict], cell_ids: list[str]) -> dict[str, float]:
    """Points each points cell costs, from the charged issues (so the cap and the word count count)."""
    got = lp.charged(issues)
    out = {}
    for c in cell_ids:
        if c.startswith("req:"):
            out[c] = sum(lp.cost(i) for i in got if i["metric"] == "missed_row" and i.get("row") == c[4:])
        else:
            out[c] = sum(lp.cost(i) for i in got if i["metric"] == PROBLEM_CELLS[c])
        out[c] = round(out[c], 4)
    return out


def _answer(gp, ref: dict, ans: dict, words: int, hits: int, pcells: list[str]) -> dict:
    issues = _issues(gp.letter_issues(ref, ans, words, hits))
    return {"points": lp.score(issues), "cells": {c: (v or "-") for c, v in gp.cells(ans).items()},
            "issues": issues, "cost": cell_costs(issues, pcells)}


def load_records(gp, run: str, judgings: list[tuple[str, list[str]]], relevant: dict[str, bool | None]) -> list[dict]:
    """One record per (judging, letter of `run`), rebuilt from the panels' saved answers and rulings the
    way grading_panel.final_v2 builds the panel's answer. gp is the grading_panel module."""
    recs = []
    for name, tags in judgings:
        seen: set[str] = set()
        for tag in tags:
            mapping = gp._mapping(tag)
            stored_path = gp.V2_RUNS / run / f"judge-{tag}.json"
            if not stored_path.exists():
                raise NoiseError(f"no judge-{tag}.json in run {run} (grading_panel.py v2-merge writes it)")
            stored = json.loads(stored_path.read_text(encoding="utf-8"))
            for lid, m in sorted(mapping.items()):
                if m["run"] != run:
                    continue
                key = m["key"]
                if key in seen:
                    raise NoiseError(f"judging {name} covers {key} twice")
                seen.add(key)
                ref, letter = gp._reference(key), gp._letter(run, key, gp.V2_RUNS)
                s = stored[key]
                by = {}
                for g in gp.GRADERS:
                    raw = gp._raw_answer(tag, g, lid)
                    if raw is not None:
                        by[g], _ = gp.check_quotes(raw, letter)
                if "A" not in by:
                    raise NoiseError(f"{tag} {lid} ({key}): no grader A answer")
                shape = "".join(by)
                split = []
                final = copy.deepcopy(by["A"])
                if shape == "AB":
                    ca, cb = gp.cells(by["A"]), gp.cells(by["B"])
                    split = sorted(i for i in ca if ca[i] != cb.get(i))
                    path = gp.PANELS / tag / "adjudication" / f"{lid}.json"
                    rulings = ({r["item"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rulings"]}
                               if path.exists() else {})
                    missing = [i for i in split if i not in rulings]
                    if missing:
                        raise NoiseError(f"{tag} {lid} ({key}): split cells with no ruling: {missing}")
                    for i in split:
                        gp._apply(final, rulings[i], by)
                    final, _ = gp.check_quotes(final, letter)
                missable = gp.missable_rows(ref)
                flags = gp._flags(ref)
                pcells = [*PROBLEM_CELLS, *(f"req:{r}" for r in missable)]
                words, hits = s["words"], s["stock_hits"]
                answers = {g: _answer(gp, ref, a, words, hits, pcells) for g, a in by.items()}
                answers["panel"] = _answer(gp, ref, final, words, hits, pcells)
                packet = (gp.PANELS / tag / "packets" / f"{lid}.md").read_text(encoding="utf-8")
                try:
                    psha = gp.packet_sha(packet, lid, m["job"])
                except ValueError as e:
                    raise NoiseError(str(e)) from e
                rec = {
                    "judging": name, "tag": tag, "key": key, "relevant": relevant.get(key), "shape": shape,
                    "packet": psha,
                    "stored": float(s["points"]), "points_cells": pcells,
                    "row_cost": {r: lp.VALUES["missed_row"][1 if flags[r][0] else 0] for r in missable},
                    "split": split, "answers": answers,
                    "doubts": [d.get("id") if _ROW.fullmatch(str(d.get("id"))) else "other"
                               for g in by for d in by[g].get("checklist_doubts", [])],
                }
                check_record(rec)
                recs.append(rec)
    return recs


def load_usage(gp, run: str, judgings: list[tuple[str, list[str]]]) -> dict[str, dict]:
    """judging -> judge calls with their recorded seconds and USD: claude-cli's notional count, or a
    vertex judge's estimated spend."""
    out = {}
    for name, tags in judgings:
        calls = {"grader": [], "adjudicator": []}
        for tag in tags:
            for lid, m in gp._mapping(tag).items():
                if m["run"] != run:
                    continue
                paths = [("grader", gp.PANELS / tag / "answers" / g / f"{lid}.json") for g in gp.GRADERS]
                paths.append(("adjudicator", gp.PANELS / tag / "adjudication" / f"{lid}.json"))
                for stage, p in paths:
                    if p.exists():
                        j = json.loads(p.read_text(encoding="utf-8")).get("judge") or {}
                        usd = j.get("usd", j.get("notional_usd"))  # vertex: estimated real spend; CLI: notional
                        calls[stage].append((float(j.get("seconds") or 0), float(usd or 0)))
        out[name] = {stage: {"calls": len(c), "seconds_mean": round(st.mean(x for x, _ in c), 1) if c else None,
                             "usd": round(sum(u for _, u in c), 2)} for stage, c in calls.items()}
    return out


def load_owner(gp, keys: list[str]) -> tuple[dict | None, float | None]:
    """key -> {points, missed} from the owner's points labels, and the constant guess; (None, None)
    when there are no labels."""
    try:
        labels = gp.read_labels()
    except SystemExit:
        return None, None
    owner = {}
    for k in keys:
        if k in labels:
            missed = sorted({i["row"] for i in labels[k].get("issues", []) if i.get("metric") == "missed_row"
                             and i.get("level") not in (None, "none") and _ROW.fullmatch(str(i.get("row")))})
            owner[k] = {"points": lp.score(lp.label_issues(labels[k])), "missed": missed}
    try:
        guess = gp.guess_points(labels)
    except (SystemExit, KeyError, ZeroDivisionError, OSError):
        guess = None
    return owner, guess


def judgings_from(specs: list[str] | None, checkpoints: list[dict], run: str) -> list[tuple[str, list[str]]]:
    """(name, tags) per judging. Given specs `TAG[,TAG]`: named after the checkpoint that has exactly
    that one judging of `run`, else after the tags. None: every single-judging checkpoint of `run`."""
    mine = [c for c in checkpoints if c.get("kind") == "letters" and c["settings"].get("run") == run]
    if specs:
        out = []
        for spec in specs:
            tags = [t.strip() for t in spec.split(",") if t.strip()]
            cp = next((c for c in mine if c["settings"]["judge_tags"] == [tags]), None)
            out.append((cp["id"] if cp else "+".join(tags), tags))
    else:
        out, seen = [], set()
        for c in mine:
            tj = c["settings"]["judge_tags"]
            if len(tj) == 1 and tuple(tj[0]) not in seen:
                seen.add(tuple(tj[0]))
                out.append((c["id"], list(tj[0])))
    if len({n for n, _ in out}) != len(out):
        raise NoiseError("two judgings have the same name")
    if len(out) < 2:
        raise NoiseError(f"run {run} has {len(out)} judging(s); judge noise needs at least two")
    return out


# ---------------------------------------------------------------------------
# Pure analysis
# ---------------------------------------------------------------------------
def index(recs: list[dict]) -> dict[tuple[str, str], dict]:
    return {(r["judging"], r["key"]): r for r in recs}


def judging_order(recs: list[dict]) -> list[str]:
    return list(dict.fromkeys(r["judging"] for r in recs))


def value(rec: dict, est: str) -> float | None:
    """A record's points under one estimator; None where it has no B (an A-only judging)."""
    a = rec["answers"]
    if est == "ab":
        return (a["A"]["points"] + a["B"]["points"]) / 2 if "B" in a else None
    if est == "B":
        return a["B"]["points"] if "B" in a else None
    return a[est]["points"]


def groups(recs: list[dict]) -> dict[str, list[list[str]]]:
    """key -> its same-input groups (judgings in order), full panels only, two judgings or more."""
    by: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for r in recs:
        if r["shape"] == "AB":
            by[r["key"]].setdefault(r["packet"], []).append(r["judging"])
    return {k: [g for g in v.values() if len(g) >= 2] for k, v in sorted(by.items())}


def current_group(recs: list[dict], key: str) -> list[str]:
    """The judgings of `key` with the same input as its last full-panel judging (the current answer key)."""
    full = [r for r in recs if r["key"] == key and r["shape"] == "AB"]
    if not full:
        return []
    last = full[-1]["packet"]
    return [r["judging"] for r in full if r["packet"] == last]


def pooled(I: dict, G: dict, fn, keys) -> tuple[float | None, int]:
    """(pooled within-group SD, degrees of freedom) of fn(rec) over each key's same-input groups."""
    ss, df = 0.0, 0
    for k in keys:
        for g in G.get(k, []):
            v = [fn(I[(j, k)]) for j in g]
            v = [x for x in v if x is not None]
            if len(v) < 2:
                continue
            m = st.mean(v)
            ss += sum((x - m) ** 2 for x in v)
            df += len(v) - 1
    return (math.sqrt(ss / df) if df else None), df


def chi_ci(sd: float | None, df: int, z: float = CI_Z) -> tuple[float | None, float | None]:
    """A two-sided CI for an SD from its chi-square distribution (Wilson-Hilferty quantiles)."""
    if sd is None or df < 1:
        return None, None
    q = lambda zz: df * (1 - 2 / (9 * df) + zz * math.sqrt(2 / (9 * df))) ** 3  # noqa: E731
    return sd * math.sqrt(df / q(z)), sd * math.sqrt(df / q(-z))


def grader_draws_sd(recs: list[dict]) -> tuple[float | None, int]:
    """Every grader answer for the same packet is one fresh judge's draw (A-only judgings included)."""
    by: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in recs:
        by[(r["key"], r["packet"])] += [r["answers"][g]["points"] for g in ("A", "B") if g in r["answers"]]
    ss, df = 0.0, 0
    for v in by.values():
        if len(v) > 1:
            m = st.mean(v)
            ss += sum((x - m) ** 2 for x in v)
            df += len(v) - 1
    return (math.sqrt(ss / df) if df else None), df


def self_estimates(recs: list[dict]) -> dict[str, tuple[float, int]]:
    """judging -> (√(mean over its full-panel letters of (A − B)² / 4), letters): the A/B mean's judge
    SD measured inside one judging, with no repeat."""
    out = {}
    for j in judging_order(recs):
        d = [(r["answers"]["A"]["points"] - r["answers"]["B"]["points"]) ** 2 / 4
             for r in recs if r["judging"] == j and r["shape"] == "AB"]
        if d:
            out[j] = (math.sqrt(st.mean(d)), len(d))
    return out


def noise_by_estimator(I, G, keys, rel_keys) -> dict[str, dict]:
    out = {}
    for est in ESTIMATORS:
        row = {}
        for lab, ks in (("all", keys), ("rel", rel_keys)):
            sd, df = pooled(I, G, lambda r, e=est: value(r, e), ks)
            row[lab] = {"sd": sd, "df": df, "ci": chi_ci(sd, df)}
        out[est] = row
    return out


def agreement(recs: list[dict], owner: dict, guess: float | None) -> dict:
    """Per judging, panel and A/B mean against the owner's labels: points within ±1, mean |gap|, and the
    owner's missed rows found (under the A/B mean a row counts half when one grader charges it)."""
    out = {"judgings": {}, "means": {}}
    full = [r for r in recs if r["shape"] == "AB" and r["key"] in owner]
    for est in ("panel", "A", "B", "ab"):
        out["means"][est] = round(st.mean(value(r, est) for r in full), 3) if full else None
    out["means"]["owner"] = round(st.mean(o["points"] for o in owner.values()), 3) if owner else None
    for j in judging_order(recs):
        rs = [r for r in full if r["judging"] == j]
        if not rs:
            continue
        row = {"n": len(rs), "owner_rows": sum(len(owner[r["key"]]["missed"]) for r in rs)}
        for est in ("panel", "ab"):
            gaps = [abs(value(r, est) - owner[r["key"]]["points"]) for r in rs]
            row[est] = {"within1": sum(g <= 1 + 1e-9 for g in gaps), "gap": st.mean(gaps)}
        row["guess_gap"] = st.mean(abs(guess - owner[r["key"]]["points"]) for r in rs) if guess is not None else None

        def charged(r, who):
            return {i["row"] for i in r["answers"][who]["issues"] if i["metric"] == "missed_row"}
        row["panel"]["found"] = sum(len(set(owner[r["key"]]["missed"]) & charged(r, "panel")) for r in rs)
        row["ab"]["found"] = sum(((x in charged(r, "A")) + (x in charged(r, "B"))) / 2
                                 for r in rs for x in owner[r["key"]]["missed"])
        out["judgings"][j] = row
    return out


def adjudication(recs: list[dict]) -> dict:
    full = [r for r in recs if r["shape"] == "AB"]
    sent = [r for r in full if r["split"]]
    pts = [r for r in sent if set(r["split"]) & set(r["points_cells"])]
    return {"full": len(full), "sent": len(sent), "points_split": len(pts), "checklist_only": len(sent) - len(pts),
            "split_cells": sum(len(r["split"]) for r in full),
            "points_split_cells": sum(len(set(r["split"]) & set(r["points_cells"])) for r in full)}


def _code(rec: dict, cell: str) -> str:
    a = rec["answers"]
    b = a["B"]["cells"].get(cell, "-") if "B" in a else "-"
    return (f"{a['A']['cells'].get(cell, '-')}|{b}→{a['panel']['cells'].get(cell, '-')}"
            + ("*" if cell in rec["split"] else ""))


def flips(I: dict, G: dict) -> list[dict]:
    """Points cells whose panel cost differs between same-input judgings (F5), with their variance and
    where the flip starts: a split settled by the adjudicator, or graders agreeing differently."""
    out = []
    for k, gs in G.items():
        for g in gs:
            first = I[(g[0], k)]
            for cell in first["points_cells"]:
                costs = [I[(j, k)]["answers"]["panel"]["cost"].get(cell, 0.0) for j in g]
                if len(set(costs)) == 1:
                    continue
                m = st.mean(costs)
                n_split = sum(cell in I[(j, k)]["split"] for j in g)
                agreed = {I[(j, k)]["answers"]["panel"]["cells"].get(cell) for j in g if cell not in I[(j, k)]["split"]}
                if len(agreed) > 1:
                    source = "graders agree, differently in different judgings"
                elif n_split == len(g):
                    source = "split in every judging, the adjudicator decides"
                else:
                    source = "split in some judgings, the adjudicator decides"
                out.append({"key": k, "cell": cell, "judgings": list(g), "codes": [_code(I[(j, k)], cell) for j in g],
                            "lost": costs, "var": sum((x - m) ** 2 for x in costs), "split_in": n_split,
                            "source": source})
    total = sum(f["var"] for f in out)
    for f in out:
        f["share"] = f["var"] / total if total else 0.0
    return sorted(out, key=lambda f: -f["var"])


def predictability(I: dict, G: dict) -> dict:
    """A points cell split (agreed) by A and B in judging X: how often its panel value differs in a
    same-input judging Y (F7)."""
    tab = Counter()
    for k, gs in G.items():
        for g in gs:
            ordered = [p for a, b in combinations(g, 2) for p in ((a, b), (b, a))]
            for x, y in ordered:
                rx, ry = I[(x, k)], I[(y, k)]
                for cell in rx["points_cells"]:
                    differs = rx["answers"]["panel"]["cells"].get(cell) != ry["answers"]["panel"]["cells"].get(cell)
                    tab[(cell in rx["split"], differs)] += 1
    return {s: {"differs": tab[(s, True)], "n": tab[(s, True)] + tab[(s, False)]} for s in (True, False)}


def _corr(x: list[float], y: list[float]) -> float | None:
    mx, my = st.mean(x), st.mean(y)
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / den if den else None


def letter_spread(recs: list[dict], I: dict, G: dict) -> dict:
    """Per letter: the panel's SD across same-input judgings, the mean |A − B| and points cells split
    per judging; their correlation; and per judging, the share of the noise caught by flagging the
    letters with any points cell split."""
    rows = []
    for k in sorted(G):
        full = [r for r in recs if r["key"] == k and r["shape"] == "AB"]
        sd, _ = pooled(I, G, lambda r: value(r, "panel"), [k])
        rows.append({"key": k, "relevant": full[0]["relevant"] if full else None, "sd": sd or 0.0,
                     "gap": st.mean(abs(r["answers"]["A"]["points"] - r["answers"]["B"]["points"]) for r in full),
                     "splits": st.mean(len(set(r["split"]) & set(r["points_cells"])) for r in full)})
    rows.sort(key=lambda r: (-r["sd"], r["key"]))
    total = sum(r["sd"] ** 2 for r in rows)
    flag = {}
    for j in judging_order(recs):
        rs = {r["key"]: r for r in recs if r["judging"] == j and r["shape"] == "AB"}
        flagged = [k for k, r in rs.items() if set(r["split"]) & set(r["points_cells"])]
        flag[j] = {"flagged": len(flagged), "of": len(rs),
                   "caught": sum(r["sd"] ** 2 for r in rows if r["key"] in flagged) / total if total else 0.0}
    xs, ys = [r["gap"] for r in rows], [r["sd"] for r in rows]
    return {"rows": rows, "corr_gap": _corr(xs, ys) if len(rows) > 1 else None,
            "corr_splits": _corr([r["splits"] for r in rows], ys) if len(rows) > 1 else None, "flag": flag}


def row_agreement(recs: list[dict]) -> dict:
    """For each missable row, the share of grader answers (current answer key, full panels) that said
    it is addressed. Rows strictly between 0 and 1 are listed; coin flips lie in COIN_FLIP."""
    I = index(recs)
    total = unanimous = 0
    mixed = []
    for k in sorted({r["key"] for r in recs}):
        cur = current_group(recs, k)
        if not cur:
            continue
        rows = I[(cur[-1], k)]["row_cost"]
        for rid, cost in rows.items():
            ys = [I[(j, k)]["answers"][g]["cells"].get(f"req:{rid}") == "Y" for j in cur for g in ("A", "B")]
            total += 1
            p = sum(ys) / len(ys)
            if 0 < p < 1:
                mixed.append({"key": k, "row": rid, "yes": sum(ys), "n": len(ys), "cost": cost,
                              "coin_flip": COIN_FLIP[0] <= p <= COIN_FLIP[1]})
            else:
                unanimous += 1
    mixed.sort(key=lambda m: (abs(m["yes"] / m["n"] - 0.5), m["key"], m["row"]))
    return {"rows": total, "unanimous": unanimous, "mixed": mixed}


def held(rec: dict, who: str, rows: set[tuple[str, str]]) -> float:
    """One answer's points with these (key, row) pairs counted as addressed (a ruling on a coin flip)."""
    issues = [i for i in rec["answers"][who]["issues"]
              if not (i["metric"] == "missed_row" and (rec["key"], i.get("row")) in rows)]
    return lp.score(issues)


def held_sd(I, G, keys, rel_keys, rows: set[tuple[str, str]]) -> dict:
    fn = lambda r: (held(r, "A", rows) + held(r, "B", rows)) / 2 if "B" in r["answers"] else None  # noqa: E731
    return {"all": pooled(I, G, fn, keys)[0], "rel": pooled(I, G, fn, rel_keys)[0]}


def _metric(rec: dict, who: str, metric: str) -> tuple[float, int]:
    got = [i for i in lp.charged(rec["answers"][who]["issues"]) if i["metric"] == metric]
    return sum(lp.cost(i) for i in got), len(got)


def metric_value(rec: dict, est: str, metric: str, part: int) -> float | None:
    """Points lost (part 0) or instances (part 1) of one metric under one estimator."""
    if est == "ab":
        if "B" not in rec["answers"]:
            return None
        return (_metric(rec, "A", metric)[part] + _metric(rec, "B", metric)[part]) / 2
    if est not in rec["answers"]:
        return None
    return _metric(rec, est, metric)[part]


def per_metric(recs, I, G, keys, rel_keys, est: str = "ab") -> dict[str, dict]:
    """Per problem type (F9): SD of points lost and of instances within same-input groups, T on the mean
    for 17 and 10 letters (one judging each side), T on the set's total instances, and the totals."""
    n, nr = len(keys), len(rel_keys)
    out = {}
    order = judging_order(recs)
    for m in lp.METRICS:
        sd, _ = pooled(I, G, lambda r: metric_value(r, est, m, 0), keys)
        sdi, _ = pooled(I, G, lambda r: metric_value(r, est, m, 1), keys)
        totals = {}
        for j in order:
            vals = [metric_value(I[(j, k)], est, m, 1) for k in keys if (j, k) in I]
            if vals and None not in vals and len(vals) == n:
                totals[j] = sum(vals)
        out[m] = {"sd": sd or 0.0, "t_all": 2 * (sd or 0) * math.sqrt(2 / n),
                  "t_rel": 2 * (sd or 0) * math.sqrt(2 / nr) if nr else None,
                  "sd_inst": sdi or 0.0, "t_total": 2 * (sdi or 0) * math.sqrt(2 * n), "totals": totals}
    return out


def moves(recs, I, G, est: str = "ab") -> dict[str, list[dict]]:
    """Missed rows and untrue: per pair of judgings, letters with more / fewer instances and the change
    of the total, over letters the two judgings saw with the same input."""
    out = {}
    order = judging_order(recs)
    for m in ("missed_row", "untrue"):
        rows = []
        for x, y in combinations(order, 2):
            ks = [k for k, gs in G.items() if any(x in g and y in g for g in gs)]
            if not ks:
                continue
            d = [metric_value(I[(y, k)], est, m, 1) - metric_value(I[(x, k)], est, m, 1) for k in ks]
            rows.append({"pair": (x, y), "letters": len(ks), "up": sum(v > 1e-9 for v in d),
                         "down": sum(v < -1e-9 for v in d), "total": sum(d)})
        out[m] = rows
    return out


def doubt_tally(recs: list[dict]) -> list[dict]:
    """Rows of the answer key the judges doubted (current answer key, full panels): doubts, grader answers,
    grader answers charging it as missed, panel finals charging it as missed."""
    I = index(recs)
    out = []
    for k in sorted({r["key"] for r in recs}):
        cur = current_group(recs, k)
        cnt = Counter(d for j in cur for d in I[(j, k)]["doubts"])
        for rid, n in cnt.items():
            if rid == "other":
                continue
            rs = [I[(j, k)] for j in cur]
            grader_missed = sum(any(i["metric"] == "missed_row" and i.get("row") == rid for i in r["answers"][g]["issues"])
                                for r in rs for g in ("A", "B"))
            panel_missed = sum(any(i["metric"] == "missed_row" and i.get("row") == rid
                                   for i in r["answers"]["panel"]["issues"]) for r in rs)
            out.append({"key": k, "row": rid, "doubts": n, "answers": 2 * len(rs), "missable": rid in rs[0]["row_cost"],
                        "grader_missed": grader_missed, "panel_missed": panel_missed, "judgings": len(rs)})
    return sorted(out, key=lambda d: (-d["doubts"], d["key"], row_order(d["row"])))


def shift_test(recs, I, G, est: str, rng: random.Random, reps: int = 5000) -> dict | None:
    """Does a whole judging run high or low? Letters judged with the same input in the same 4+ full
    judgings: the SD of the judgings' set means against shuffling each letter's values (F-shift)."""
    common = [k for k, gs in G.items() if len(gs) == 1 and len(gs[0]) >= 4]
    if not common:
        return None
    jj = sorted(set.intersection(*(set(G[k][0]) for k in common)), key=judging_order(recs).index)
    common = [k for k in common if set(jj) <= set(G[k][0])]
    if len(jj) < 2 or len(common) < 2:
        return None
    obs = {k: [value(I[(j, k)], est) for j in jj] for k in common}

    def set_sd(vals):
        return st.pstdev([st.mean(vals[k][i] for k in common) for i in range(len(jj))])
    o = set_sd(obs)
    hits = sum(set_sd({k: rng.sample(v, len(v)) for k, v in obs.items()}) >= o - 1e-12 for _ in range(reps))
    return {"letters": len(common), "judgings": jj,
            "means": [st.mean(obs[k][i] for k in common) for i in range(len(jj))], "sd": o, "p": hits / reps}


def resample_null(I, G, keys, est: str, k_a: int, k_b: int, rng: random.Random, reps: int = RESAMPLES):
    """Judge-only null of |mean difference| over `keys`: per letter, k_a + k_b judgings drawn from one of
    its same-input groups; the 95th and 99th percentiles. None if a letter has too few repeats."""
    if not keys:
        return None
    pools = {}
    for k in keys:
        gs = [g for g in G.get(k, []) if len(g) >= k_a + k_b]
        if not gs:
            return None
        pools[k] = [[value(I[(j, k)], est) for j in g] for g in gs]
    res = []
    for _ in range(reps):
        tot = 0.0
        for k in keys:
            vals = rng.choice(pools[k])
            pick = rng.sample(vals, k_a + k_b)
            tot += st.mean(pick[k_a:]) - st.mean(pick[:k_a])
        res.append(abs(tot / len(keys)))
    res.sort()
    return res[int(0.95 * reps)], res[int(0.99 * reps)]


def sign_flip_p(diffs: list[float], rng: random.Random, reps: int = SIGN_FLIPS) -> float:
    """One-sided p of the mean difference under random signs (no noise model needed)."""
    obs = st.mean(diffs)
    hits = sum(st.mean(d * rng.choice((1, -1)) for d in diffs) >= obs - 1e-12 for _ in range(reps))
    return hits / reps


def aa_sign_flips(recs, I, G, keys, est: str, rng: random.Random) -> list[dict]:
    """Judge-only A/A pairs (two judgings that saw every letter with the same input): the sign-flip p,
    which should be spread over 0-1 with no effect."""
    out = []
    order = judging_order(recs)
    for x, y in combinations(order, 2):
        if all(any(x in g and y in g for g in G.get(k, [])) for k in keys):
            for a, b in ((x, y), (y, x)):
                d = [value(I[(b, k)], est) - value(I[(a, k)], est) for k in keys]
                out.append({"pair": (a, b), "mean": st.mean(d), "p": sign_flip_p(d, rng)})
    return out


def side_var(draws: list[int], sigma_w: float, sigma_j: float) -> float:
    """Variance of one side's per-letter mean: writer draws, each judged k times."""
    return sum(sigma_w ** 2 + sigma_j ** 2 / k for k in draws) / len(draws) ** 2


def threshold(n: int, sigma_w: float, sigma_j: float, control: list[int], arm: list[int]) -> tuple[float, float]:
    """(T, the effect detected 80% of the time) for the mean difference over n letters."""
    se = math.sqrt((side_var(control, sigma_w, sigma_j) + side_var(arm, sigma_w, sigma_j)) / n)
    return 2 * se, EFFECT_80 * se


def design_table(sigma_j: float, n_all: int, n_rel: int) -> list[dict]:
    return [{"sigma_w": sw, **{d: {"all": threshold(n_all, sw, sigma_j, *DESIGNS[d]),
                                   "rel": threshold(n_rel, sw, sigma_j, *DESIGNS[d]) if n_rel else None}
                               for d in DESIGNS}} for sw in SIGMA_W]


def analyse(recs: list[dict], *, owner: dict | None = None, guess: float | None = None,
            usage: dict | None = None, seed: int = DEFAULT_SEED, reps: int = RESAMPLES) -> dict:
    if not recs:
        raise NoiseError("no records")
    for r in recs:
        check_record(r)
    I, G = index(recs), groups(recs)
    keys = sorted({r["key"] for r in recs})
    rel_keys = [k for k in keys if next(r["relevant"] for r in recs if r["key"] == k)]
    rng = random.Random(seed)
    est = noise_by_estimator(I, G, keys, rel_keys)
    ra = row_agreement(recs)
    coin = {(m["key"], m["row"]) for m in ra["mixed"] if m["coin_flip"]}
    sigma_j = est["ab"]["all"]["sd"]
    out = {
        "keys": keys, "rel_keys": rel_keys, "judgings": judging_order(recs), "seed": seed, "reps": reps,
        "shapes": {j: dict(Counter(r["shape"] for r in recs if r["judging"] == j)) for j in judging_order(recs)},
        "tags": {j: list(dict.fromkeys(r["tag"] for r in recs if r["judging"] == j)) for j in judging_order(recs)},
        "groups": G, "dropped": {k: [r["judging"] for r in recs if r["key"] == k and r["shape"] != "AB"] for k in keys},
        "rebuild": [(r["judging"], r["key"]) for r in recs if abs(r["stored"] - r["answers"]["panel"]["points"]) > 1e-9],
        "records": len(recs),
        "estimators": est,
        "one_grader": grader_draws_sd(recs),
        "self": self_estimates(recs),
        "agreement": agreement(recs, owner, guess) if owner else None,
        "adjudication": adjudication(recs), "usage": usage,
        "flips": flips(I, G), "predict": predictability(I, G), "spread": letter_spread(recs, I, G),
        "rows": ra, "coin": sorted(coin), "held": held_sd(I, G, keys, rel_keys, coin) if coin else None,
        "metrics": per_metric(recs, I, G, keys, rel_keys), "moves": moves(recs, I, G),
        "doubts": doubt_tally(recs),
        "shift": {e: shift_test(recs, I, G, e, rng) for e in ("panel", "ab")},
        "resample": {e: {lab: {f"{a}v{b}": resample_null(I, G, ks, e, a, b, rng, reps) for a, b in ((1, 1), (2, 1))}
                         for lab, ks in (("all", keys), ("rel", rel_keys))} for e in ("panel", "ab")},
        "aa": aa_sign_flips(recs, I, G, keys, "ab", rng),
        "sigma_j": sigma_j,
        "design": design_table(sigma_j, len(keys), len(rel_keys)) if sigma_j is not None else None,
        "panel_t": {lab: threshold(n, 0.0, est["panel"][lab]["sd"], [1], [1])[0]
                    for lab, n in (("all", len(keys)), ("rel", len(rel_keys)))
                    if n and est["panel"][lab]["sd"] is not None},
    }
    return out


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
def _f(v, places: int = 3, signed: bool = False) -> str:
    if v is None:
        return "—"
    return f"{v:+.{places}f}" if signed else f"{v:.{places}f}"


def _pct(n: int, d: int) -> str:
    return f"{n}/{d} = {100 * n / d:.1f}%" if d else "—"


def _ci(ci) -> str:
    return f"{_f(ci[0])}–{_f(ci[1])}" if ci and ci[0] is not None else "—"


def headline(res: dict) -> list[str]:
    e = res["estimators"]
    n, nr = len(res["keys"]), len(res["rel_keys"])
    lines = [f"Judge noise over {res['records']} letter judgings ({n} letters, {nr} relevant; judgings "
             f"{', '.join(res['judgings'])})"]
    for est in ESTIMATORS:
        a, r = e[est]["all"], e[est]["rel"]
        lines.append(f"  {EST_NAMES[est]}: SD {_f(a['sd'])} (90% CI {_ci(a['ci'])}, df {a['df']}); "
                     f"relevant {_f(r['sd'])} (df {r['df']})")
    sd1, df1 = res["one_grader"]
    lines.append(f"  One grader (A and B pooled): SD {_f(sd1)} (df {df1}); two independent graders would give "
                 f"{_f(sd1 / math.sqrt(2) if sd1 else None)}")
    p = res["predict"]
    lines.append(f"  A split cell flips in another judging {_pct(p[True]['differs'], p[True]['n'])}; "
                 f"an agreed one {_pct(p[False]['differs'], p[False]['n'])}")
    lines.append("  Rebuilt panel points equal the stored points: "
                 + ("all " + str(res["records"]) if not res["rebuild"] else f"NO, {len(res['rebuild'])} differ"))
    return lines


def render(res: dict, *, run: str, command: str) -> str:
    n, nr = len(res["keys"]), len(res["rel_keys"])
    rel = set(res["rel_keys"])
    L = [f"# Judge noise: run `{run}`", "",
         f"Generated by `{command}` (seed {res['seed']}, {res['reps']} resamples). No LLM, no judge call: every "
         "grader's and panel's points are rebuilt from the saved answers. Numbers, ad keys, row and cell ids "
         "only. Plan: docs/judge-noise-plan.md.", "",
         "## Judgings", "", "| Judging | Panel tags | Letters by shape |", "|---|---|---|"]
    for j in res["judgings"]:
        L.append(f"| {j} | {', '.join(res['tags'][j])} | "
                 + ", ".join(f"{s} {c}" for s, c in sorted(res["shapes"][j].items())) + " |")
    L += ["", "Shape `AB` = graders A and B and an adjudicator; `A` = grader A only (left out of every repeat "
          "comparison below except the one-grader SD).", "",
          "Rebuild check: the rebuilt panel points equal the points stored in each `judge-<tag>.json` for "
          + (f"all {res['records']} letter judgings." if not res["rebuild"] else
             f"all but {len(res['rebuild'])}: " + ", ".join(f"{j} {k}" for j, k in res["rebuild"]) + "."), "",
          "## Same-input groups", "",
          "Judgings of a letter whose judge-facing packet hashes the same (full panels only).", "",
          "| Ad | Relevant | Groups | Left out (shape A) |", "|---|---|---|---|"]
    for k in res["keys"]:
        gs = " ; ".join("+".join(g) for g in res["groups"].get(k, [])) or "none"
        L.append(f"| {k} | {'yes' if k in rel else ''} | {gs} | {', '.join(res['dropped'][k])} |")

    e = res["estimators"]
    L += ["", "## F1. Points noise by estimator", "",
          "Per-letter SD of points within same-input groups, pooled; 90% CI from the chi-square distribution.", "",
          f"| Score | SD, {n} ads | 90% CI | df | SD, {nr} relevant | 90% CI | df |", "|---|---|---|---|---|---|---|"]
    for est in ESTIMATORS:
        a, r = e[est]["all"], e[est]["rel"]
        L.append(f"| {EST_NAMES[est]} | {_f(a['sd'])} | {_ci(a['ci'])} | {a['df']} | {_f(r['sd'])} | "
                 f"{_ci(r['ci'])} | {r['df']} |")
    sd1, df1 = res["one_grader"]
    L += ["", f"One grader (every grader answer to the same packet, A and B pooled, shape A included): SD "
          f"{_f(sd1)} (df {df1}). Two independent graders would give {_f(sd1 / math.sqrt(2) if sd1 else None)}.", "",
          "## F2. Agreement with the owner's labels", ""]
    ag = res["agreement"]
    if not ag:
        L.append("No owner labels found: section skipped.")
    else:
        m = ag["means"]
        L += [f"Mean points over full-panel letter judgings: panel {_f(m['panel'])}, A {_f(m['A'])}, B {_f(m['B'])}, "
              f"A/B mean {_f(m['ab'])}; owner {_f(m['owner'])}.", "",
              "| Judging | Letters | ±1, panel | ±1, A/B mean | Mean gap, panel | Mean gap, A/B mean | Constant guess's gap "
              "| Owner-missed rows | Found, panel | Found, A/B mean |", "|---|---|---|---|---|---|---|---|---|---|"]
        for j, r in ag["judgings"].items():
            L.append(f"| {j} | {r['n']} | {r['panel']['within1']} | {r['ab']['within1']} | {_f(r['panel']['gap'], 2)} | "
                     f"{_f(r['ab']['gap'], 2)} | {_f(r['guess_gap'], 2)} | {r['owner_rows']} | {r['panel']['found']} | "
                     f"{_f(r['ab']['found'], 1)} |")
        L += ["", "Under the A/B mean a row counts half when one grader charges it."]

    L += ["", "## F3. The within-judging self-estimate", "",
          "√(mean over the judging's full-panel letters of (A − B)² / 4): the A/B mean's judge SD measured "
          f"inside one judging. Across repeats it is {_f(e['ab']['all']['sd'])}.", "",
          "| Judging | Letters | Self-estimate |", "|---|---|---|"]
    for j, (v, c) in res["self"].items():
        L.append(f"| {j} | {c} | {_f(v)} |")

    a = res["adjudication"]
    L += ["", "## F4. Adjudication", "",
          f"- {a['full']} full-panel letter judgings; {a['sent']} went to an adjudicator.",
          f"- {a['points_split']} of those had a points cell split; {a['checklist_only']} had only checklist "
          "(D) cells split, which carry no points.",
          f"- Split cells: {a['split_cells']} in all, {a['points_split_cells']} could change points."]
    if res["usage"]:
        L += ["", "| Judging | Grader calls | Mean s | Adjudications | Mean s | Notional $ |", "|---|---|---|---|---|---|"]
        for j, u in res["usage"].items():
            g, ad = u["grader"], u["adjudicator"]
            L.append(f"| {j} | {g['calls']} | {_f(g['seconds_mean'], 0)} | {ad['calls']} | {_f(ad['seconds_mean'], 0)} | "
                     f"{_f(g['usd'] + ad['usd'], 2)} |")

    L += ["", "## F5. Where the noise starts", "",
          "Points cells whose panel cost differs between same-input judgings. Code per judging: grader A | "
          "grader B → panel, `*` = settled by the adjudicator. Share = of the summed per-cell variance.", "",
          "| Ad | Cell | Judgings | Codes | Points lost | Share | Source |", "|---|---|---|---|---|---|---|"]
    for f in res["flips"]:
        L.append(f"| {f['key']} | {f['cell']} | {'+'.join(f['judgings'])} | {' ; '.join(f['codes'])} | "
                 f"{', '.join(_f(x, 2) for x in f['lost'])} | {100 * f['share']:.0f}% | {f['source']} |")
    src = Counter(f["source"] for f in res["flips"])
    L += ["", f"{len(res['flips'])} cases: " + "; ".join(f"{v} {k}" for k, v in src.most_common()) + "."]

    ra = res["rows"]
    L += ["", "## F6. Rows the graders split on", "",
          f"Missable rows, current answer key (each letter's judgings with the same input as its last full panel), "
          f"every grader answer. {ra['unanimous']} of {ra['rows']} rows got the same answer from every grader answer. "
          f"The rest (coin flip: a Y share from {COIN_FLIP[0]} to {COIN_FLIP[1]}):", "",
          "| Ad | Row | Y answers | Points if missed | Coin flip |", "|---|---|---|---|---|"]
    for m in ra["mixed"]:
        L.append(f"| {m['key']} | {m['row']} | {m['yes']} of {m['n']} | {_f(m['cost'], 2)} | "
                 f"{'yes' if m['coin_flip'] else ''} |")

    p = res["predict"]
    sp = res["spread"]
    L += ["", "## F7. What predicts a flip", "",
          f"- A points cell split by A and B in judging X has a different panel value in a same-input judging Y "
          f"{_pct(p[True]['differs'], p[True]['n'])} of the time; an agreed cell {_pct(p[False]['differs'], p[False]['n'])}.",
          f"- Per letter, the mean |A − B| correlates {_f(sp['corr_gap'], 2)} with the letter's panel SD across "
          f"judgings; points cells split per judging {_f(sp['corr_splits'], 2)}.", "",
          "| Ad | Relevant | Panel SD across judgings | Mean abs(A − B) | Points cells split per judging |",
          "|---|---|---|---|---|"]
    for r in sp["rows"]:
        L.append(f"| {r['key']} | {'yes' if r['relevant'] else ''} | {_f(r['sd'], 2)} | {_f(r['gap'], 2)} | "
                 f"{_f(r['splits'], 1)} |")
    L += ["", "Flagging the letters with any points cell split in one judging:", "",
          "| From judging | Letters flagged | Share of the per-letter variance caught |", "|---|---|---|"]
    for j, fl in sp["flag"].items():
        L.append(f"| {j} | {fl['flagged']}/{fl['of']} | {100 * fl['caught']:.0f}% |")

    L += ["", "## F8. Ruling on the coin flips", ""]
    if res["held"]:
        L.append(f"Holding {', '.join(f'{k} {r}' for k, r in res['coin'])} as addressed in every grader answer: "
                 f"A/B-mean SD {_f(e['ab']['all']['sd'])} → {_f(res['held']['all'])} ({n} ads), "
                 f"{_f(e['ab']['rel']['sd'])} → {_f(res['held']['rel'])} ({nr} relevant). An upper bound: it assumes "
                 "the ruling ends the split.")
    else:
        L.append("No coin-flip rows.")

    L += ["", "## F9. Judge noise per problem type (A/B mean)", "",
          f"T = 2·SD·√(2/n), one judging each side. T on the total = 2·SD(instances)·√(2·{n}): the set's total count.", "",
          f"| Problem | Points lost SD | T, {n} ads | T, {nr} ads | Instances SD | T on the {n}-letter total | "
          "Totals per judging (A/B mean) |", "|---|---|---|---|---|---|---|"]
    for m, v in res["metrics"].items():
        L.append(f"| {m} | {_f(v['sd'])} | {_f(v['t_all'], 2)} | {_f(v['t_rel'], 2)} | {_f(v['sd_inst'])} | "
                 f"±{_f(v['t_total'], 1)} | " + " / ".join(f"{j} {_f(t, 1)}" for j, t in v["totals"].items()) + " |")
    for m, rows in res["moves"].items():
        if rows:
            L.append("")
            L.append(f"{m}, between two judgings (letters with the same input): most letters up "
                     f"{max(r['up'] for r in rows)}, most down {max(r['down'] for r in rows)}, total change from "
                     f"{_f(min(r['total'] for r in rows), 1, True)} to {_f(max(r['total'] for r in rows), 1, True)} "
                     f"({len(rows)} pairs).")

    L += ["", "## F10. Rows the judges doubted", "",
          "Current answer key, full panels. A doubt never changes a score; the owner reviews these (plan step 5).", "",
          "| Ad | Row | Doubts | Grader answers | Missable | Charged missed, graders | Charged missed, panel |",
          "|---|---|---|---|---|---|---|"]
    for d in res["doubts"]:
        L.append(f"| {d['key']} | {d['row']} | {d['doubts']} | {d['answers']} | {'yes' if d['missable'] else 'no'} | "
                 f"{d['grader_missed']} of {d['answers']} | {d['panel_missed']} of {d['judgings']} |")
    always = [d for d in res["doubts"] if d["missable"] and d["panel_missed"] == d["judgings"]]
    L += ["", f"{sum(d['doubts'] for d in res['doubts'])} doubts on {len(res['doubts'])} rows; "
          f"{len(always)} doubted rows charged as missed by the panel in every judging"
          + (": " + ", ".join(f"{d['key']} {d['row']}" for d in always) if always else "") + "."]

    L += ["", "## Is there a judging-wide shift?", ""]
    for est in ("panel", "ab"):
        s = res["shift"][est]
        if s:
            L.append(f"- {EST_NAMES[est]}: {s['letters']} letters with the same input in judgings {', '.join(s['judgings'])}; "
                     f"set means {', '.join(_f(x) for x in s['means'])}; SD {_f(s['sd'])}; permutation p {_f(s['p'], 2)}.")
        else:
            L.append(f"- {EST_NAMES[est]}: not enough letters with 4+ same-input judgings.")

    L += ["", "## Thresholds: parametric and resampled", "",
          "Judge-only null for the mean difference: per letter, judgings drawn from one same-input group.", "",
          "| Score | Ads | Baseline vs arm | Parametric T | Resampled 95th | Resampled 99th |", "|---|---|---|---|---|---|"]
    for est in ("panel", "ab"):
        for lab, ks in (("all", res["keys"]), ("rel", res["rel_keys"])):
            sd = e[est][lab]["sd"]
            for ab, (ka, kb) in (("1v1", (1, 1)), ("2v1", (2, 1))):
                r = res["resample"][est][lab][ab]
                par = 2 * sd * math.sqrt((1 / ka + 1 / kb) / len(ks)) if sd is not None and ks else None
                L.append(f"| {'panel' if est == 'panel' else 'A/B mean'} | {len(ks)} | {ka} judging(s) vs {kb} | "
                         f"{_f(par)} | {_f(r[0] if r else None)} | {_f(r[1] if r else None)} |")
    if res["aa"]:
        ps = [x["p"] for x in res["aa"]]
        L += ["", f"Sign-flip one-sided p on judge-only A/A pairs (A/B mean, {n} ads): {_f(min(ps), 2)} to "
              f"{_f(max(ps), 2)} over {len(ps)} ordered pairs (no effect: spread over 0–1)."]

    L += ["", "## The design table", ""]
    if res["design"]:
        L += [f"σ_j = {_f(res['sigma_j'])} (A/B mean, all {n} ads). Var(d) = Σ over each side's draws of "
              "(σ_w² + σ_j²/k) / m²; T = 2·√(Var/n); the effect detected 80% of the time is "
              f"{EFFECT_80}·√(Var/n). Cells: T / effect detected 80% of the time; {n} ads, then {nr} ads.", "",
              "| σ_w | " + " | ".join(f"{d}: {DESIGN_NAMES[d]}" for d in DESIGNS) + " |",
              "|---|" + "---|" * len(DESIGNS)]
        for row in res["design"]:
            cells = []
            for d in DESIGNS:
                a, r = row[d]["all"], row[d]["rel"]
                cells.append(f"{_f(a[0], 2)} / {_f(a[1], 2)}; {_f(r[0], 2) if r else '—'} / {_f(r[1], 2) if r else '—'}")
            L.append(f"| {_f(row['sigma_w'], 1)} | " + " | ".join(cells) + " |")
        pt = res["panel_t"]
        L += ["", f"For comparison, today's panel scoring at σ_w = 0, D1: T = {_f(pt.get('all'), 2)} ({n} ads) and "
              f"{_f(pt.get('rel'), 2)} ({nr} ads)."]
    return "\n".join(L) + "\n"
