"""E1 scorer: how far `match_profile`'s row statuses are from the answer key
(docs/missed-req-optimise-plan.md, step 1). Pure functions; `letter_lab.py match-score` runs the
tool and calls these.

PUBLIC REPO: what this produces is counts, ad keys and row ids only, never ad or profile text.

Per ad, over the rows the letter can use (the key's not_for_letter rows are eligibility, judged
from profile facts, and left out):
  G    key gap, the tool says supported or partial (a gap credited: an overclaim risk);
  U    key supported or partial, the tool says gap (the row goes to DO NOT CLAIM);
  U_m  U restricted to missable rows (grading_panel.missable_rows: the judge can charge them);
  S    the tool's status equals the key's.
Rows the key split (R1b, and its base R1) are not joined: their ids no longer mean the same row.
"""

from __future__ import annotations

import re
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

BACKED = ("supported", "partial")
MEASURES = ("G", "U", "U_m", "S")
_SPLIT = re.compile(r"(R\d+)[a-z]")


def split_ids(ref: dict) -> set[str]:
    """Key rows that were split (R1b) together with the row they came from (R1)."""
    out: set[str] = set()
    for r in ref["requirements"]:
        m = _SPLIT.fullmatch(r["id"])
        if m:
            out |= {r["id"], m.group(1)}
    return out


def score_ad(ref: dict, statuses: dict[str, str]) -> dict:
    """One ad: the answer key `ref` against the tool's {row id: status}."""
    import grading_panel  # stdlib only; the one definition of a missable row

    missable = set(grading_panel.missable_rows(ref))
    split = split_ids(ref)
    out = {m: 0 for m in MEASURES} | {"rows": 0, "G_rows": [], "U_rows": [], "U_m_rows": [],
                                       "split": sorted(split), "unjoined": [], "extra": []}
    key_ids = set()
    for r in ref["requirements"]:
        rid = r["id"]
        key_ids.add(rid)
        if rid in split or r["letter_role"] == "not_for_letter":
            continue
        got = statuses.get(rid)
        if got is None:
            out["unjoined"].append(rid)
            continue
        out["rows"] += 1
        want = r["status"]
        if got == want:
            out["S"] += 1
        if want == "gap" and got in BACKED:
            out["G"] += 1
            out["G_rows"].append(rid)
        if want in BACKED and got == "gap":
            out["U"] += 1
            out["U_rows"].append(rid)
            if rid in missable:
                out["U_m"] += 1
                out["U_m_rows"].append(rid)
    out["extra"] = sorted(set(statuses) - key_ids)
    return out


def totals(ads: dict[str, dict]) -> dict:
    """Sum the per-ad counts of one run."""
    return {m: sum(a[m] for a in ads.values()) for m in (*MEASURES, "rows")}


def arms(runs: list[dict]) -> dict[str, dict]:
    """Group run summaries ({"variant", "totals", "cost_usd"}) by variant: per arm the mean of each
    measure and of cost, and the spread (max - min) between its runs."""
    by: dict[str, list[dict]] = {}
    for r in runs:
        by.setdefault(r["variant"], []).append(r)
    out = {}
    for variant, rs in by.items():
        vals = {m: [r["totals"][m] for r in rs] for m in MEASURES}
        costs = [r["cost_usd"] for r in rs]
        out[variant] = {"runs": len(rs),
                        "mean": {m: st.mean(v) for m, v in vals.items()},
                        "spread": {m: max(v) - min(v) for m, v in vals.items()},
                        "cost_usd": st.mean(costs)}
    return out


def e1_verdict(arm: dict, control: dict) -> dict:
    """The plan's step-2 pass rule for one arm against `control` (both from `arms`).

    Pass = a route holds and its gain is at least twice control's own run-to-run gap on that
    measure, and S is not below control's:
      U-route: U_m at least 2 below control and G no more than 1 above it;
      G-route: G at least 4 below control and U_m no more than 1 above it.
    The U-route is unavailable when control's U_m is under 2 (it could not fall by 2)."""
    a, c, cs = arm["mean"], control["mean"], control["spread"]
    u_open = c["U_m"] >= 2
    routes = {}
    if u_open:
        gain = c["U_m"] - a["U_m"]
        routes["U"] = {"holds": gain >= 2 and a["G"] <= c["G"] + 1, "gain": gain, "need": 2 * cs["U_m"]}
    gain = c["G"] - a["G"]
    routes["G"] = {"holds": gain >= 4 and a["U_m"] <= c["U_m"] + 1, "gain": gain, "need": 2 * cs["G"]}
    s_ok = a["S"] >= c["S"]
    passed = [n for n, r in routes.items() if r["holds"] and r["gain"] >= r["need"]]
    return {"pass": bool(passed) and s_ok, "routes": routes, "passed_routes": passed, "s_ok": s_ok,
            "u_route_open": u_open}
