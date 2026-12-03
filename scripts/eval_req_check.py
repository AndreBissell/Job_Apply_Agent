"""E8 scorer: how far `check_requirements`' "addressed" is from the judge's
(docs/missed-req-optimise-plan.md, step 3). Pure functions; `letter_lab.py req-check` replays the
checker on judged letters and calls these.

PUBLIC REPO: what this produces is counts, ad keys, row ids and Y / N only, never ad or letter text.

The rows are each answer key's missable rows (grading_panel.missable_rows: the judge can charge
them), with the key's status, so the checker and the judge answer the same question about the same
rows. Each row falls in one category: listing-only (backed only by a skill the profile lists), else
its key status (supported or partial).

Truth is the judge's per-row Y / N after the quote check: every grader answer of every judging is
one vote, and the majority wins. A tie is "split": it is counted on its own and left out of the
false pass / false fail counts (neither side is wrong). Measures, per category and overall:
  false pass  the checker says Y, the judge says N (the reviser is never asked: a judge-missed row);
  false fail  the checker says N, the judge says Y (a revision a real run didn't need);
  agree       the checker and the judge give the same answer.
"""

from __future__ import annotations

import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CATS = ("supported", "partial", "listing-only")
COUNTS = ("rows", "judge_Y", "split", "false_pass", "false_fail", "agree")
# Step 4's pass rule (the plan's numbers).
FALSE_PASS_SHARE = 0.5     # at most half of control's false passes
FALSE_FAIL_SHARE = 0.10    # at most 10% of the rows the judge counts as addressed
RUN_AGREEMENT = 0.90       # an arm's two runs give the same answer on at least 90% of rows
CHECKS_PER_LETTER = 1.5    # a real run checks a letter about 1.5 times
MAX_EXTRA_PER_LETTER = 0.02  # a mid arm may cost at most $0.02 a letter more than control


def _yn(v) -> str:
    return str(v).strip().upper()[:1]


def row_categories(ref: dict) -> dict[str, str]:
    """Missable row id -> supported / partial / listing-only."""
    import grading_panel

    flags = grading_panel._flags(ref)
    status = {r["id"]: r["status"] for r in ref["requirements"]}
    return {rid: "listing-only" if flags[rid][1] else status[rid] for rid in grading_panel.missable_rows(ref)}


def majority(votes: list[str]) -> str:
    """Y, N or split (a tie, or no vote)."""
    y = sum(_yn(v) == "Y" for v in votes)
    n = len(votes) - y
    return "Y" if y > n else "N" if n > y else "split"


def judge_truth(answers: list[list[dict]], rows: list[str]) -> dict[str, str]:
    """Per row, the majority over every answer's requirements list (each already quote-checked)."""
    votes: dict[str, list[str]] = {rid: [] for rid in rows}
    for reqs in answers:
        for r in reqs:
            if r["id"] in votes:
                votes[r["id"]].append(r["addressed"])
    return {rid: majority(v) for rid, v in votes.items()}


def letter_id(run: str, key: str) -> str:
    return f"{run}/{key}"


def collect(entries: list[dict]) -> dict:
    """Join judgings into letters. `entries`: one per judged letter per judging tag, {"tag", "run",
    "key", "current" (its packet holds today's answer key), "answers" (each grader's quote-checked
    requirements list)}. A judging made under an older answer key is left out (its row ids may mean
    other rows): c6's six re-judged letters count only their key-v2 judgings.

    Returns {"letters": {letter id: [answers...]}, "stale": [(tag, letter id)], "no_current": [ids
    judged only under an older key], "all_current": {letter id: every judging was current}}."""
    letters: dict[str, list] = {}
    stale, seen, all_current = [], set(), {}
    for e in entries:
        lid = letter_id(e["run"], e["key"])
        seen.add(lid)
        all_current[lid] = all_current.get(lid, True) and e["current"]
        if not e["current"]:
            stale.append((e["tag"], lid))
            continue
        letters.setdefault(lid, []).extend(e["answers"])
    return {"letters": letters, "stale": stale, "no_current": sorted(seen - set(letters)),
            "all_current": all_current}


def owner_truth(labels: dict, rows: list[str]) -> dict[str, str]:
    """The owner's points labels for one letter: a row they charged as missed is N, the rest Y."""
    missed = {i["row"] for i in labels.get("issues", []) if i.get("metric") == "missed_row"}
    return {rid: "N" if rid in missed else "Y" for rid in rows}


def checker_answers(summary: dict, rows: list[str], must: set[str]) -> dict[str, str]:
    """The checker's Y / N per row, from check_requirements' result: a must-cover row (`must`) is Y
    unless uncovered, any other row is Y only if it is in optional_covered (its quote was found)."""
    uncovered, optional = set(summary.get("uncovered", [])), set(summary.get("optional_covered", []))
    return {rid: ("N" if rid in uncovered else "Y") if rid in must else ("Y" if rid in optional else "N")
            for rid in rows}


def _zero() -> dict:
    return {c: 0 for c in COUNTS}


def score_letter(checker: dict[str, str], truth: dict[str, str], cats: dict[str, str]) -> dict[str, dict]:
    """Counts per category and "all" for one letter."""
    out = {c: _zero() for c in (*CATS, "all")}
    for rid, cat in cats.items():
        got, want = checker.get(rid), truth.get(rid)
        if got is None or want is None:
            continue
        for bucket in (out[cat], out["all"]):
            bucket["rows"] += 1
            if want == "split":
                bucket["split"] += 1
                continue
            bucket["judge_Y"] += want == "Y"
            bucket["agree"] += got == want
            bucket["false_pass"] += got == "Y" and want == "N"
            bucket["false_fail"] += got == "N" and want == "Y"
    return out


def totals(letters: dict[str, dict]) -> dict[str, dict]:
    """Sum score_letter results over letters."""
    out = {c: _zero() for c in (*CATS, "all")}
    for counts in letters.values():
        for cat, c in counts.items():
            for k in COUNTS:
                out[cat][k] += c[k]
    return out


def run_agreement(a: dict[str, dict[str, str]], b: dict[str, dict[str, str]]) -> tuple[int, int]:
    """(same, compared): rows where two runs' checker answers ({letter: {row: Y/N}}) both exist."""
    same = n = 0
    for lid, rows in a.items():
        for rid, got in rows.items():
            other = b.get(lid, {}).get(rid)
            if other is not None:
                n += 1
                same += got == other
    return same, n


def arm_name(run: dict) -> str:
    return f"{run['variant']}/{run['tier']}"


def arms(runs: list[dict]) -> dict[str, list[dict]]:
    """Run summaries ({"variant", "tier", "totals", "checker", "cost_usd", "letters_n"}) by arm."""
    by: dict[str, list[dict]] = {}
    for r in runs:
        by.setdefault(arm_name(r), []).append(r)
    return by


def per_letter_cost(run: dict) -> float:
    return run["cost_usd"] / run["letters_n"] if run["letters_n"] else 0.0


def e8_verdict(arm: list[dict], control: list[dict]) -> dict:
    """The plan's step-4 pass rule for one arm's runs against control's runs. Every run of the arm:
    false passes at most half of control's mean, false fails at most 10% of the judge-addressed
    rows; the arm's runs agree with each other on at least 90% of rows; a mid arm costs at most
    $0.02 a letter more than control at 1.5 checks a letter."""
    ctrl_fp = st.mean(r["totals"]["all"]["false_pass"] for r in control)
    checks = []
    for i, r in enumerate(arm, 1):
        t = r["totals"]["all"]
        checks.append({"run": r.get("label", str(i)),
                       "false_pass": t["false_pass"], "fp_max": FALSE_PASS_SHARE * ctrl_fp,
                       "fp_ok": t["false_pass"] <= FALSE_PASS_SHARE * ctrl_fp,
                       "false_fail": t["false_fail"], "ff_max": FALSE_FAIL_SHARE * t["judge_Y"],
                       "ff_ok": t["false_fail"] <= FALSE_FAIL_SHARE * t["judge_Y"]})
    agree = None
    if len(arm) >= 2:
        same, n = run_agreement(arm[0]["checker"], arm[1]["checker"])
        agree = same / n if n else 0.0
    agree_ok = agree is not None and agree >= RUN_AGREEMENT
    extra = (st.mean(per_letter_cost(r) for r in arm) - st.mean(per_letter_cost(r) for r in control)) \
        * CHECKS_PER_LETTER
    cost_ok = arm[0]["tier"] != "mid" or extra <= MAX_EXTRA_PER_LETTER
    passed = all(c["fp_ok"] and c["ff_ok"] for c in checks) and agree_ok and cost_ok
    return {"pass": passed, "runs": checks, "agreement": agree, "agree_ok": agree_ok,
            "extra_per_letter": extra, "cost_ok": cost_ok}
