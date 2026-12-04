"""Cover-letter eval harness (docs/cover-letter-loop-plan.md §9, Phase 2).

Runs a fixed set of real job ads through a letter engine, against YOUR real
profile, in a separate scratch database so real.db is never written to. Then it
scores each letter on the pass/fail rubric (evals/rubric.md): code checks the
mechanical items, you grade the judgement items in a CSV.

    python scripts/letter_lab.py snapshot          # 1. copy ads from real.db + app.db into evals/jobs/
    python scripts/letter_lab.py prepare           # 2. build evals/eval.db, extract + score every ad, pick the set
    python scripts/letter_lab.py run               # 3. write one letter per set job (engine: oneshot)
    python scripts/letter_lab.py read <run> [--against <run>]   # all letters in one readable letters.md
    #    ... fill in evals/runs/<run>/grades.csv (Y/N per column) ...
    python scripts/letter_lab.py report <run>      # 4. merge code checks + your grades -> evals/results/<run>.md

    python scripts/letter_lab.py analyze           # Phase 3: analyze_job + match_profile on the set -> review.md + checks.csv
    #    ... fill in evals/runs/<analysis-run>/checks.csv (Y/N per column) ...
    python scripts/letter_lab.py analysis-report <run>   # agreement rates -> evals/results/<run>.md

    python scripts/letter_lab.py run --engine tools      # Phase 5: draft + check tools, one revision -> also drafts.md + states/
    python scripts/letter_lab.py run --engine tools --only seek-94419843   # one job, as a smoke test
    python scripts/letter_lab.py plant <tools-run>        # planted-claim test for check_claims -> evals/results/plant-<run>.md

    python scripts/letter_lab.py run --engine workflow   # Phase 6: the fixed loop (revise <=2, best draft) -> drafts.md + states/
    python scripts/letter_lab.py loop-report <run> [--against tools-v1]   # per-draft checks + revision regressions
    python scripts/letter_lab.py run --engine agent      # Phase 7a: the agent over the same tools; loop-report adds path + overhead
    python scripts/letter_lab.py run --engine agent --side-outputs all   # Phase 7c: + screening/learning/résumé side outputs

Eval sets (`--set`, on every command; default v1):
    v1  the original 15-ad set: evals/jobs/ -> evals/eval.db, evals/set.json, evals/runs/
    v2  the frozen set in evals/sets/v2/ (scripts/eval_freeze.py; ads AND profile frozen).
        Working files in evals/work/v2/ (eval.db, set.json, runs/), summaries in
        evals/results/v2/. No `snapshot`: the ads are already frozen.

    python scripts/letter_lab.py prepare --set v2                       # verify, build once, score unscored ads
    python scripts/letter_lab.py prepare --set v2 --only seek-95084241  # score just these
    python scripts/letter_lab.py analyze --set v2 --only seek-95084241 --label trial
    python scripts/letter_lab.py run --set v2 --split dev --engine agent --label dev-agent-v1
        # --split dev|test = one side of evals/sets/v2/split.json (scripts/eval_split.py);
        # a v2 run needs it (or --only), since v2's set.json is all 49 frozen ads
    python scripts/letter_lab.py grade-sheet --set v2 <run>       # the owner's blind form (metrics plan §4)
    #    ... open evals/work/v2/grading/<sheet>/sheet.html, fill in grades-owner.csv beside it ...
    python scripts/letter_lab.py grade-sheet --set v2 --unblind <sheet>   # -> runs/<run>/grades-owner.csv
    python scripts/letter_lab.py report --set v2 <run> [--judge TAG] [--picks TAG]
        # the scorecard (metrics plan §3) -> evals/results/v2/<run>.md (numbers and ad keys only)
        # + runs/<run>/report-detail.md (gitignored: quotes the letters)

Experiment checkpoints (v2; docs/experiment-checkpoints-plan.md; no LLM, no judge call):
    python scripts/letter_lab.py checkpoint --set v2 <run> --judge TAG[,TAG] --experiment E3 --kept --note "..."
        # one line in evals/results/v2/checkpoints.jsonl (append-only; --dry-run writes nothing);
        # --aa-of cN for a repeat check, --commit / --thinking for a run made before run.json saved them
    python scripts/letter_lab.py checkpoint --set v2 --measure --experiment E1 --kept --value G=5 --value U=2
    python scripts/letter_lab.py checkpoints --set v2              # list them
    python scripts/letter_lab.py compare --set v2 c0 [c2]          # -> evals/results/v2/compare-c0-c2.md
    python scripts/letter_lab.py history --set v2                  # -> evals/results/v2/history.md

Privacy: evals/jobs/, evals/eval.db, evals/set.json and evals/runs/ hold ad text,
your profile and letters written as you — all gitignored. Only the summary in
evals/results/ (titles, pass/fail, cost) is meant to be committed.

Cost: `prepare` is 2 small-tier calls per ad (~$0.002 each); `run` is one
strong-tier letter per set job (a few cents each). Every call lands in
eval.db's llm_usage table, which is where the per-run cost comes from.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import random
import re
import sqlite3
import sys
import textwrap
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
JOBS_DIR = EVALS / "jobs"
RUNS_DIR = EVALS / "runs"
RESULTS_DIR = EVALS / "results"
EVAL_DB = EVALS / "eval.db"
SET_FILE = EVALS / "set.json"

# Point the whole app layer at the scratch DB BEFORE anything from app/ is
# imported: db.py reads DATABASE_URL at import, and client.py's usage logging and
# budget guard use the same engine — so eval spend is logged to eval.db, not real.db.
os.environ["DATABASE_URL"] = f"sqlite:///{EVAL_DB.as_posix()}"
os.environ["APP_ENV"] = "test"
sys.path.insert(0, str(ROOT))

SET_MAX = 15
SET_MIN_SCORE = 50  # below this, nobody would write a letter — not a useful eval case
PROFILE_ID = 1  # one profile per DB (CLAUDE.md "TWO ENVIRONMENTS")
# Daily spend cap for eval.db only (user decision 2026-10-03): a full engine run
# over the set costs ~$3-4, which the app's $5 default would cut off mid-run.
# Re-applied on every command because `prepare` rebuilds eval.db from real.db,
# whose profile carries the app default. real.db's own cap is unchanged.
EVAL_DAILY_BUDGET_USD = 20.0
# Printed (once per command) when today's eval spend passes this: a heads-up
# well before the hard cap above stops the run.
EVAL_DAILY_WARN_USD = 10.0

_SNAPSHOT_COLUMNS = (
    "source", "source_job_id", "url", "title", "company", "location", "work_type",
    "salary", "classification", "subclassification", "raw_description",
)

# Each eval set's paths. v1 is what the module-level constants above already hold, so
# importing this file (as the tests do) behaves exactly as before. `frozen` = the set's
# read-only inputs (ads + profile.db), None for v1, whose ads come from `snapshot`.
SETS = {
    "v1": {"eval_db": EVAL_DB, "set_file": SET_FILE, "runs": RUNS_DIR, "results": RESULTS_DIR,
           "frozen": None},
    "v2": {"eval_db": EVALS / "work" / "v2" / "eval.db", "set_file": EVALS / "work" / "v2" / "set.json",
           "runs": EVALS / "work" / "v2" / "runs", "results": RESULTS_DIR / "v2",
           "frozen": EVALS / "sets" / "v2"},
}
FROZEN_DIR: Path | None = None  # the active set's frozen inputs (set by _use_set)


def _use_set(name: str) -> None:
    """Point every path, and DATABASE_URL, at one eval set. Called from main() after the
    arguments are parsed and BEFORE any command runs, i.e. before anything imports app.db,
    which reads DATABASE_URL once. If app.db is already imported with another URL, eval
    spend would be logged to the wrong DB, so this refuses instead of carrying on."""
    global EVAL_DB, SET_FILE, RUNS_DIR, RESULTS_DIR, FROZEN_DIR
    paths = SETS[name]
    url = f"sqlite:///{paths['eval_db'].as_posix()}"
    db_module = sys.modules.get("app.db")
    if db_module is not None and db_module.DATABASE_URL != url:
        raise SystemExit(f"app.db is already connected to {db_module.DATABASE_URL}, not set {name}'s "
                         f"{url}; refusing so no spend lands in the wrong DB")
    EVAL_DB, SET_FILE = paths["eval_db"], paths["set_file"]
    RUNS_DIR, RESULTS_DIR, FROZEN_DIR = paths["runs"], paths["results"], paths["frozen"]
    os.environ["DATABASE_URL"] = url


def _key(source: str, source_job_id: str) -> str:
    return f"{source}-{source_job_id}"


# ---------------------------------------------------------------------------
# 1. snapshot
# ---------------------------------------------------------------------------
def cmd_snapshot(args) -> int:
    """Copy every real Seek ad with a description out of the source DBs.

    Read-only on the sources (plain sqlite3, only the columns we need, so a
    source DB on an older migration still works). Synthetic `source='test'`
    jobs are skipped: the eval set should be real ads.
    """
    if FROZEN_DIR is not None:
        print(f"This set's ads are frozen in {FROZEN_DIR.relative_to(ROOT)}; there is nothing to snapshot.")
        return 1
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    written = skipped = 0
    for src in args.sources:
        path = ROOT / src
        if not path.exists():
            print(f"  (skip {src}: not found)")
            continue
        con = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        rows = con.execute(
            f"SELECT {', '.join(_SNAPSHOT_COLUMNS)} FROM job_listings "
            "WHERE source = 'seek' AND raw_description IS NOT NULL AND raw_description != ''"
        ).fetchall()
        con.close()
        for row in rows:
            data = dict(row)
            out = JOBS_DIR / f"{_key(data['source'], data['source_job_id'])}.json"
            if out.exists() and not args.force:
                skipped += 1
                continue
            data["snapshot_from"] = src
            data["snapshot_at"] = datetime.date.today().isoformat()
            out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            written += 1
    total = len(list(JOBS_DIR.glob("*.json")))
    print(f"Snapshot: {written} written, {skipped} already there. {total} ads in {JOBS_DIR.relative_to(ROOT)}/")
    return 0


# ---------------------------------------------------------------------------
# 2. prepare
# ---------------------------------------------------------------------------
def _saved_analyses() -> dict[str, tuple]:
    """The analyze_job cache from the eval.db about to be rebuilt, keyed by ad.

    Carried into the new eval.db so a rebuilt set keeps the exact requirements
    checklists earlier runs used (runs on the same ads stay comparable, and the
    mid-tier analysis isn't paid for twice). analyze_job checks each entry's
    description fingerprint and ANALYSIS_VERSION, so a stale one is simply redone.
    """
    if not EVAL_DB.exists():
        return {}
    con = sqlite3.connect(f"file:{EVAL_DB.as_posix()}?mode=ro", uri=True)
    try:
        rows = con.execute(
            "SELECT source, source_job_id, requirements_checklist, requirements_checklist_at "
            "FROM job_listings WHERE requirements_checklist IS NOT NULL"
        ).fetchall()
    except sqlite3.OperationalError:  # an eval.db from before the column existed
        rows = []
    finally:
        con.close()
    return {_key(src, sid): (checklist, at) for src, sid, checklist, at in rows}


def _build_eval_db(profile_source: Path) -> None:
    """Fresh eval.db = a copy of the profile DB with every job-side row removed.

    sqlite3's backup API copies consistently even if the API server has the
    source open. The copy is then migrated to head, and job_listings is emptied
    (cascading to job_skills, matches and cover_letters), so only the profile
    survives. The source file itself is never written to.
    """
    if EVAL_DB.exists():
        EVAL_DB.unlink()
    src = sqlite3.connect(f"file:{profile_source.as_posix()}?mode=ro", uri=True)
    dst = sqlite3.connect(EVAL_DB)
    src.backup(dst)
    src.close()
    dst.close()

    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")

    from sqlalchemy import delete

    from app.db import SessionLocal
    from app.models import JobListing, LlmUsage, SavedSearch

    with SessionLocal() as db:
        db.execute(delete(JobListing))  # FK cascade: job_skills, matches, cover_letters
        db.execute(delete(SavedSearch))
        db.execute(delete(LlmUsage))
        db.commit()
    _set_eval_budget()


def _set_eval_budget() -> None:
    from app.db import SessionLocal
    from app.preferences import set_preferences

    with SessionLocal() as db:
        set_preferences(db, PROFILE_ID, {"llm_daily_budget_usd": EVAL_DAILY_BUDGET_USD})
    _warn_spend()


_spend_warned = False


def _warn_spend() -> None:
    """Print a warning, once per command, when today's eval spend passes EVAL_DAILY_WARN_USD."""
    global _spend_warned
    if _spend_warned:
        return
    from app.db import SessionLocal
    from app.llm.usage import local_day_start_utc, spend_usd

    with SessionLocal() as db:
        today = spend_usd(db, local_day_start_utc())
    if today >= EVAL_DAILY_WARN_USD:
        _spend_warned = True
        print(f"\n  !! WARNING: eval spend today is ${today:.2f}, past the ${EVAL_DAILY_WARN_USD:.0f} "
              f"warning line (hard cap ${EVAL_DAILY_BUDGET_USD:.0f}).\n")


def _migrate_eval_db() -> None:
    """Bring an existing eval.db up to the current schema (a no-op when already there),
    so a migration added after `prepare` doesn't break `run` / `analyze`."""
    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    _set_eval_budget()


def _choose_set(scored: list[tuple[str, int]]) -> list[str]:
    """Up to SET_MAX ads spread across score bands, so the set covers strong
    matches AND real gaps rather than just the top of the list."""
    eligible = sorted((s for s in scored if s[1] >= SET_MIN_SCORE), key=lambda s: -s[1])
    bands = [
        [k for k, s in eligible if s >= 85],
        [k for k, s in eligible if 75 <= s < 85],
        [k for k, s in eligible if SET_MIN_SCORE <= s < 75],
    ]
    chosen: list[str] = []
    # Round-robin across bands until full, so no band crowds out the others.
    while len(chosen) < SET_MAX and any(bands):
        for band in bands:
            if band and len(chosen) < SET_MAX:
                chosen.append(band.pop(0))
    return chosen


def cmd_prepare(args) -> int:
    if FROZEN_DIR is not None:
        return _prepare_frozen(args)
    if args.only or args.rebuild:
        print("--only and --rebuild are for a frozen set (--set v2); v1's prepare always rebuilds.")
        return 1
    ads = sorted(JOBS_DIR.glob("*.json"))
    if not ads:
        print("No ads in evals/jobs/ — run `letter_lab.py snapshot` first.")
        return 1
    args.profile_db = args.profile_db or "real.db"
    profile_db = ROOT / args.profile_db
    if not profile_db.exists():
        print(f"Profile DB {args.profile_db} not found.")
        return 1

    analyses = _saved_analyses()
    print(f"Building {EVAL_DB.relative_to(ROOT)} from {args.profile_db} (profile only) ...")
    _build_eval_db(profile_db)

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import DailyQuotaError
    from app.llm.extract import extract_job
    from app.llm.match import match_job
    from app.models import JobListing, Match, Profile

    with SessionLocal() as db:
        profile = db.get(Profile, PROFILE_ID)
        if profile is None:
            print(f"No profile {PROFILE_ID} in {args.profile_db}.")
            return 1
        print(f"Profile: {profile.name}")
        for path in ads:
            data = json.loads(path.read_text(encoding="utf-8"))
            job = JobListing(**{c: data.get(c) for c in _SNAPSHOT_COLUMNS})
            checklist, at = analyses.get(_key(job.source, job.source_job_id), (None, None))
            if checklist:
                job.requirements_checklist = checklist
                job.requirements_checklist_at = datetime.datetime.fromisoformat(at) if at else None
            db.add(job)
        db.commit()
        if analyses:
            print(f"Kept {len(analyses)} cached job analyses from the previous eval.db")
        jobs = db.scalars(select(JobListing).order_by(JobListing.id)).all()
        job_ids = [(j.id, _key(j.source, j.source_job_id), j.title) for j in jobs]

    print(f"Extracting + scoring {len(job_ids)} ads (small tier, ~{len(job_ids) * 2} calls) ...")
    scored: list[tuple[str, int]] = []
    for job_id, key, title in job_ids:
        try:
            extract_job(job_id)
            match_job(job_id, PROFILE_ID)
        except DailyQuotaError as exc:
            print(f"Stopped: {exc}")
            return 1
        with SessionLocal() as db:
            m = db.scalar(select(Match).where(Match.job_id == job_id, Match.user_id == PROFILE_ID))
            score = int(m.score) if m and m.score is not None else -1
        scored.append((key, score))
        print(f"  {score:>4}  {title[:60]}")

    if SET_FILE.exists() and not args.reselect:
        print(f"\nKept the existing {SET_FILE.relative_to(ROOT)} (pass --reselect to rebuild it).")
    else:
        chosen = _choose_set(scored)
        SET_FILE.write_text(json.dumps({"jobs": chosen}, indent=2), encoding="utf-8")
        print(f"\nEval set: {len(chosen)} ads -> {SET_FILE.relative_to(ROOT)} (edit it to swap ads in/out).")
    return 0


def _rel(path: Path) -> str:
    """A path relative to the repo when it is inside it (the tests use tmp folders)."""
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _set_keys(args) -> list[str]:
    """The set's keys for `run` / `analyze`: every key in set.json, or with --split only that
    side of the frozen set's split.json (scripts/eval_split.py), then narrowed by --only. A
    --only key outside them is refused, as is a split made from another MANIFEST.json."""
    keys = json.loads(SET_FILE.read_text(encoding="utf-8"))["jobs"]
    where = _rel(SET_FILE)
    if args.split:
        if FROZEN_DIR is None:
            raise SystemExit("--split needs a frozen set (--set v2)")
        split_file = FROZEN_DIR / "split.json"
        if not split_file.exists():
            raise SystemExit(f"No {_rel(split_file)} yet: run scripts/eval_split.py --write")
        sys.path.insert(0, str(ROOT / "scripts"))
        import eval_freeze  # no side effects on import (no app/ imports)

        split = json.loads(split_file.read_text(encoding="utf-8"))
        if split["manifest_sha256"] != eval_freeze.sha256(FROZEN_DIR / "MANIFEST.json"):
            raise SystemExit(f"{_rel(split_file)} was made from another MANIFEST.json; redo the split")
        chosen = [r["key"] for r in split[args.split]]
        missing = sorted(set(chosen) - set(keys))
        if missing:
            raise SystemExit(f"In the {args.split} split but not in {where}: {', '.join(missing)}")
        keys, where = [k for k in keys if k in chosen], f"the {args.split} split"
    if args.only:
        unknown = sorted(set(args.only) - set(keys))
        if unknown:
            raise SystemExit(f"Not in {where}: {', '.join(unknown)}")
        keys = [k for k in keys if k in args.only]
    return keys


def _prepare_frozen(args) -> int:
    """prepare for a frozen set: every input comes from FROZEN_DIR, never from real.db.

    Picks up where it left off: eval.db is built from the frozen profile.db only when it
    is missing (or --rebuild), frozen ads it lacks are added, and only ads without a
    score are extracted and scored. The inputs never change, so rebuilding would only
    re-roll the scores (Gemini 3 runs at temperature 1.0) and pay for them again.
    No _choose_set: set.json lists every frozen ad, written once; the dev/test split is
    scripts/eval_split.py's job and is reviewed before set.json changes.
    """
    if args.profile_db or args.reselect:
        print("--profile-db and --reselect don't apply to a frozen set: its profile is "
              f"{_rel(FROZEN_DIR / 'profile.db')} and its set is every frozen ad.")
        return 1
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_freeze  # no side effects on import (no app/ imports)

    problems = eval_freeze.verify(FROZEN_DIR)
    if problems:
        print(f"{_rel(FROZEN_DIR)} FAILED verification, so nothing was built:\n  " + "\n  ".join(problems))
        return 1
    manifest = json.loads((FROZEN_DIR / "MANIFEST.json").read_text(encoding="utf-8"))
    keys = [a["key"] for a in manifest["ads"]]
    unknown = sorted(set(args.only or ()) - set(keys))
    if unknown:
        print(f"Not in the frozen set: {', '.join(unknown)}")
        return 1

    if args.rebuild or not EVAL_DB.exists():
        analyses = _saved_analyses()  # a --rebuild keeps the analyze_job cache, as v1 does
        EVAL_DB.parent.mkdir(parents=True, exist_ok=True)
        print(f"Building {_rel(EVAL_DB)} from {_rel(FROZEN_DIR / 'profile.db')} (frozen profile) ...")
        _build_eval_db(FROZEN_DIR / "profile.db")
    else:
        analyses = {}
        print(f"Using the existing {_rel(EVAL_DB)} (pass --rebuild to start over)")
        _migrate_eval_db()

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import DailyQuotaError
    from app.llm.extract import extract_job
    from app.llm.match import match_job
    from app.models import JobListing, Match, Profile

    with SessionLocal() as db:
        profile = db.get(Profile, PROFILE_ID)
        if profile is None:
            print(f"No profile {PROFILE_ID} in the frozen profile.db.")
            return 1
        print(f"Profile: {profile.name}")
        have = {_key(s, sid) for s, sid in db.execute(select(JobListing.source, JobListing.source_job_id))}
        added = 0
        for entry in manifest["ads"]:
            if entry["key"] in have:
                continue
            data = json.loads((FROZEN_DIR / entry["file"]).read_text(encoding="utf-8"))
            job = JobListing(**{c: data.get(c) for c in _SNAPSHOT_COLUMNS})
            checklist, at = analyses.get(entry["key"], (None, None))
            if checklist:
                job.requirements_checklist = checklist
                job.requirements_checklist_at = datetime.datetime.fromisoformat(at) if at else None
            db.add(job)
            added += 1
        db.commit()
        print(f"Loaded {added} frozen ads ({len(have)} already there)")
        todo = []
        for job in db.scalars(select(JobListing).order_by(JobListing.id)):
            key = _key(job.source, job.source_job_id)
            if args.only and key not in args.only:
                continue
            m = db.scalar(select(Match).where(Match.job_id == job.id, Match.user_id == PROFILE_ID))
            if m is None or m.score is None:
                todo.append((job.id, key, job.title))

    print(f"Extracting + scoring {len(todo)} ads (small tier, ~{len(todo) * 2} calls) ...")
    for job_id, key, title in todo:
        try:
            extract_job(job_id)  # skips an ad already extracted
            match_job(job_id, PROFILE_ID)
        except DailyQuotaError as exc:
            print(f"Stopped: {exc}  (run prepare again to carry on)")
            return 1
        with SessionLocal() as db:
            m = db.scalar(select(Match).where(Match.job_id == job_id, Match.user_id == PROFILE_ID))
            score = int(m.score) if m and m.score is not None else -1
        print(f"  {score:>4}  {key}  {title[:50]}")

    if not SET_FILE.exists():
        SET_FILE.write_text(json.dumps({"jobs": keys}, indent=2), encoding="utf-8")
        print(f"\nEval set: all {len(keys)} frozen ads -> {_rel(SET_FILE)}")
    else:
        listed = json.loads(SET_FILE.read_text(encoding="utf-8"))["jobs"]
        missing = [k for k in keys if k not in listed]
        print(f"\nKept {_rel(SET_FILE)} ({len(listed)} ads)"
              + (f"; {len(missing)} frozen ads are not in it: {', '.join(missing)}" if missing else ""))
    return 0


# ---------------------------------------------------------------------------
# 3. run
# ---------------------------------------------------------------------------
def _engine_oneshot(job_id: int):
    """Today's production path: one complete_text call (cover_letter.py)."""
    from app.llm.cover_letter import generate_cover_letter

    cl = generate_cover_letter(job_id, PROFILE_ID, force=True, bypass_threshold=True)
    return cl.generated_content if cl else None


def _engine_oneshot_styled(job_id: int):
    """The same one call with Phase 4's style guide + the user's voice in the system
    prompt. Same inputs otherwise, so the difference is style + voice alone."""
    from app.llm.cover_letter import generate_cover_letter

    cl = generate_cover_letter(job_id, PROFILE_ID, force=True, bypass_threshold=True, styled=True)
    return cl.generated_content if cl else None


TOOLS_MAX_REVISIONS = 1  # Phase 5 exercises revise_letter once; Phase 6's workflow sets the real loop


def _engine_tools(job_id: int):
    """Phase 5's draft + check tools in a fixed order, kept so `tools-v1` stays
    reproducible (Phase 6's `workflow` engine is the real loop): analyze_job (cached)
    -> match_profile -> unanswered must-have gaps treated as leave_out (there is no
    ask_user UI yet) -> generate_letter -> the three checks -> one revise_letter if
    any failed -> the checks again. Returns the latest draft plus the full state, so
    `plant` can reuse letters that passed check_claims. Logs engine="tools".
    """
    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError, DailyQuotaError
    from app.llm.letter import guardrails
    from app.llm.letter.runner import execute_tool, finish_run, start_run
    from app.llm.letter.state import JobInfo, LetterState, UserDecision
    from app.llm.letter.tools.analyze_job import analyze_job
    from app.llm.letter.tools.check_claims import check_claims
    from app.llm.letter.tools.check_requirements import check_requirements
    from app.llm.letter.tools.generate import generate_letter
    from app.llm.letter.tools.match_profile import match_profile
    from app.llm.letter.tools.revise import revise_letter
    from app.llm.letter.tools.style_lint import style_lint
    from app.models import JobListing, Match

    with SessionLocal() as db:
        job = db.get(JobListing, job_id)
        match = db.scalar(select(Match).where(Match.job_id == job_id, Match.user_id == PROFILE_ID))
        state = LetterState(profile_id=PROFILE_ID, job=JobInfo(job_id=job.id, title=job.title, company=job.company))
        ctx = start_run(db, match.id, "tools", state)

        def step(name, fn):
            stop = state.budget_exceeded()
            if stop:
                raise RuntimeError(stop)
            r = execute_tool(ctx, state, name, fn)
            if not r.ok:
                raise RuntimeError(f"{name}: {r.error}")

        def checks():
            for name, fn in (("check_claims", check_claims), ("check_requirements", check_requirements),
                             ("style_lint", style_lint)):
                step(name, fn)

        try:
            step("analyze_job", analyze_job)
            step("match_profile", match_profile)
            for r in state.pending_gaps():
                r.user_decision = UserDecision(choice="leave_out", answer="eval: unanswered gap left out")
            step("generate_letter", generate_letter)
            checks()
            for _ in range(TOOLS_MAX_REVISIONS):
                if guardrails.can_revise(state) is not None:
                    break  # everything passed, or the draft cap
                step("revise_letter", revise_letter)
                checks()
        except (DailyQuotaError, BudgetExceededError):
            finish_run(ctx, state, "budget_stopped")
            raise
        except Exception:
            finish_run(ctx, state, "failed")
            raise
        finish_run(ctx, state, "done" if guardrails.can_finish(state) is None else "budget_stopped")
        return {"text": state.latest_draft.text, "state": state.model_dump(mode="json"), "letter_run_id": ctx.run.id}


# Side-output tools the workflow/agent engines offer (``run --side-outputs``). Empty by
# default, so earlier eval runs stay comparable: a letter-only run, as before Phase 7c.
SIDE_OUTPUTS: tuple[str, ...] = ()


def _side_summary(state) -> dict:
    """What the side outputs produced, for run.json (counts, not the text)."""
    so = state.side_outputs
    notes = so.resume_notes or {}
    return {
        "enabled": list(so.enabled), "ran": list(so.ran), "errors": dict(so.errors),
        "screening_answers": len(so.screening_answers),
        "screening_verified": sum(1 for a in so.screening_answers if a.get("verified")),
        "learning_suggestions": len(so.learning_suggestions),
        "resume_items": {k: len(notes.get(k) or []) for k in
                         ("lead_with", "keywords_to_mirror", "consider_cutting", "gaps_to_address")},
        "resume_dropped": notes.get("dropped"),
    }


def _engine_workflow(job_id: int):
    """Phase 6: the fixed workflow (app/llm/letter/workflow.py), exactly as production
    would call it. Revises the latest draft up to twice; when it stops short of a
    clean draft it returns the best one with its open issues. An account-level stop
    (the USD guard, the daily quota) is re-raised so the batch stops."""
    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError
    from app.llm.letter.workflow import run_workflow

    with SessionLocal() as db:
        result = run_workflow(db, job_id, PROFILE_ID, side_outputs_enabled=SIDE_OUTPUTS)
    if result.account_limit:
        raise BudgetExceededError(result.account_limit)
    if result.draft is None:
        raise RuntimeError(f"no draft ({result.status}): {result.stop_reason}")
    return {
        "text": result.draft.text, "state": result.state.model_dump(mode="json"),
        "letter_run_id": result.run_id, "final_version": result.draft.version,
        "status": result.status, "clean": result.clean, "open_issues": result.open_issues,
        "stop_reason": result.stop_reason, "side_outputs": _side_summary(result.state),
    }


def _engine_agent(job_id: int):
    """Phase 7a: the agent (app/llm/letter/agent.py) over the same tools and guardrails,
    with the same leave-out gap policy as the workflow. Returns what the workflow
    engine does, plus the step log (tool calls and refusals) and the orchestrator's
    own calls, for the path and overhead comparison in loop-report."""
    from sqlalchemy import func, select

    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError
    from app.llm.letter.agent import run_agent
    from app.llm.letter.runner import REFUSED
    from app.models import LetterRunStep, LlmUsage

    with SessionLocal() as db:
        result = run_agent(db, job_id, PROFILE_ID, side_outputs_enabled=SIDE_OUTPUTS)
        steps = []
        for st in db.scalars(select(LetterRunStep).where(LetterRunStep.run_id == result.run_id)
                             .order_by(LetterRunStep.seq)):
            row = {"tool": st.tool}
            if (st.error or "").startswith(REFUSED):
                row["refused"] = st.error.removeprefix(REFUSED)
            elif st.error:
                row["error"] = st.error
            steps.append(row)
        calls, cost, tin, tout = db.execute(
            select(func.count(), func.coalesce(func.sum(LlmUsage.cost_usd), 0),
                   func.coalesce(func.sum(LlmUsage.input_tokens), 0),
                   func.coalesce(func.sum(LlmUsage.output_tokens + LlmUsage.thinking_tokens), 0))
            .where(LlmUsage.run_id == result.run_id, LlmUsage.task == "orchestrate")
        ).one()
    if result.account_limit:
        raise BudgetExceededError(result.account_limit)
    if result.draft is None:
        raise RuntimeError(f"no draft ({result.status}): {result.stop_reason}")
    return {
        "text": result.draft.text, "state": result.state.model_dump(mode="json"),
        "letter_run_id": result.run_id, "final_version": result.draft.version,
        "status": result.status, "clean": result.clean, "open_issues": result.open_issues,
        "stop_reason": result.stop_reason, "steps": steps, "side_outputs": _side_summary(result.state),
        "orchestrator": {"calls": calls, "cost_usd": float(cost), "input_tokens": int(tin),
                         "output_tokens": int(tout)},
    }


ENGINES = {
    "oneshot": _engine_oneshot, "oneshot-styled": _engine_oneshot_styled,
    "tools": _engine_tools, "workflow": _engine_workflow, "agent": _engine_agent,
}


def _git_commit() -> str | None:
    """git HEAD's short sha, with "-dirty" when the tree has uncommitted changes (untracked files
    count: a new module the run imports is part of what ran). None when git can't say."""
    import subprocess

    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             timeout=20, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True,
                               timeout=60, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return (sha + ("-dirty" if dirty else "")) if sha else None


def _run_settings() -> dict:
    """What a run used (experiment checkpoints plan D13): the model and thinking level per tier, read
    the way client.py reads them, the letter pipeline's env switches (missed-req plan) and the commit.
    Saved in run.json so a checkpoint made later never records the wrong day's values. A switch with
    an unknown value raises here, before the run spends anything."""
    from app.llm import client
    from app.llm.letter import switches

    return {"models": {t: client.model_for(t) for t in client.TIERS},
            "thinking": {t: client._thinking_level(t) for t in client.TIERS},
            "switches": switches.current(),
            "commit": _git_commit()}


def _merge_run_settings(meta: dict, old: dict) -> None:
    """A resumed run keeps what it first ran with; a value that changed in between is recorded as
    both ("high+low", "abc1234+def5678"), never silently replaced. A run first written before these
    fields existed has unknown settings for its earlier letters, so they stay unsaved (D13: never
    today's values for an old run; `checkpoint --commit / --thinking` can type them in)."""
    def both(was, now):
        if was is None or now is None:
            return None  # one part unknown: the whole is unknown
        return now if was == now else f"{was}+{now}"

    for f in ("commit", "models", "thinking", "switches"):
        if f not in old:
            meta.pop(f, None)
        elif f == "commit":
            meta[f] = both(old[f], meta[f])
        else:
            meta[f] = {t: both(old[f].get(t), meta[f].get(t)) for t in dict.fromkeys([*old[f], *meta[f]])}


def _run_cost(job_id: int, since: datetime.datetime) -> dict:
    """Tokens and cost of the letter-writing calls for one job in this run."""
    from sqlalchemy import func, select

    from app.db import SessionLocal
    from app.models import LlmUsage

    with SessionLocal() as db:
        row = db.execute(
            select(
                func.count(),
                func.coalesce(func.sum(LlmUsage.cost_usd), 0),
                func.coalesce(func.sum(LlmUsage.input_tokens), 0),
                func.coalesce(func.sum(LlmUsage.output_tokens + LlmUsage.thinking_tokens), 0),
            ).where(LlmUsage.job_id == job_id, LlmUsage.created_at >= since, LlmUsage.task != "extract",
                    LlmUsage.task != "match")
        ).one()
    return {"calls": row[0], "cost_usd": float(row[1]), "input_tokens": int(row[2]), "output_tokens": int(row[3])}


def cmd_run(args) -> int:
    if not EVAL_DB.exists() or not SET_FILE.exists():
        print("Run `letter_lab.py prepare` first.")
        return 1
    if FROZEN_DIR is not None and not (args.split or args.only):
        print("A frozen set's run needs --split dev|test (or --only): its set.json is every "
              "frozen ad, not the eval set.")
        return 1
    keys = _set_keys(args)
    _migrate_eval_db()

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm import client
    from app.llm.client import BudgetExceededError, DailyQuotaError
    from app.llm.letter.rubric import AUTO_ITEMS, HUMAN_ITEMS, auto_checks
    from app.models import JobListing, Match

    global SIDE_OUTPUTS
    from app.llm.letter.state import SIDE_OUTPUT_TOOLS

    SIDE_OUTPUTS = SIDE_OUTPUT_TOOLS if args.side_outputs == "all" else ()
    if SIDE_OUTPUTS and args.engine not in ("workflow", "agent"):
        print("--side-outputs needs --engine workflow or agent")
        return 1
    run_id = args.label or f"{datetime.datetime.now():%Y%m%d-%H%M}-{args.engine}"
    run_dir = RUNS_DIR / run_id
    (run_dir / "letters").mkdir(parents=True, exist_ok=True)
    engine = ENGINES[args.engine]
    print(f"Run {run_id}: engine={args.engine}, model={client.model_for('strong')}, {len(keys)} jobs")

    meta = {
        "run_id": run_id, "engine": args.engine, "strong_model": client.model_for("strong"),
        "side_outputs": list(SIDE_OUTPUTS), "split": args.split,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        **_run_settings(),  # models / thinking / commit (D13): additive, nothing else here changes
        "results": [],
    }
    meta_path = run_dir / "run.json"
    if args.resume and meta_path.exists():  # keep finished jobs, redo failed/missing ones
        old = json.loads(meta_path.read_text(encoding="utf-8"))
        if old.get("split") != args.split:
            print(f"Run {run_id} was a --split {old.get('split')} run; resume it with the same --split")
            return 1
        _merge_run_settings(meta, old)
        meta["created_at"] = old.get("created_at", meta["created_at"])
        meta["results"] = [r for r in old["results"] if "error" not in r]
    results = meta["results"]
    done = {r["key"] for r in results}
    if done:
        print(f"  resuming: {len(done)} job(s) already done, skipped")

    def save() -> None:  # after every job, so a killed run loses at most the job in progress
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        _warn_spend()

    for key in keys:
        if key in done:
            continue
        source, source_job_id = key.split("-", 1)
        with SessionLocal() as db:
            job = db.scalar(select(JobListing).where(
                JobListing.source == source, JobListing.source_job_id == source_job_id))
            if job is None:
                print(f"  {key}: not in eval.db (re-run prepare?) — skipped")
                continue
            m = db.scalar(select(Match).where(Match.job_id == job.id, Match.user_id == PROFILE_ID))
            job_id, title, company = job.id, job.title, job.company
            score = int(m.score) if m and m.score is not None else None

        since = datetime.datetime.now(datetime.timezone.utc)
        start = time.monotonic()
        try:
            text = engine(job_id)
        except (DailyQuotaError, BudgetExceededError) as exc:
            print(f"Stopped: {exc}")
            break
        except Exception as exc:  # noqa: BLE001 — one bad job shouldn't sink the run
            print(f"  {key}: FAILED — {str(exc)[:160]}")
            results.append({"key": key, "title": title, "company": company, "score": score, "error": str(exc)})
            save()
            continue
        seconds = round(time.monotonic() - start, 1)
        extra: dict = {}
        if isinstance(text, dict):  # the tools engine: letter + its full LetterState
            out = text
            text = out["text"]
            (run_dir / "states").mkdir(exist_ok=True)
            (run_dir / "states" / f"{key}.json").write_text(
                json.dumps(out["state"], indent=2, ensure_ascii=False), encoding="utf-8")
            drafts = out["state"]["drafts"]
            # The draft handed back: the workflow's best draft, else the latest.
            final_version = out.get("final_version", len(drafts))
            final = drafts[final_version - 1]
            extra = {
                "letter_run_id": out["letter_run_id"],
                "drafts": len(drafts),
                "final_version": final_version,
                "tool_checks": {n: c["passed"] for n, c in final["checks"].items()},
                **{k: out[k] for k in ("status", "clean", "open_issues", "stop_reason", "steps", "orchestrator",
                                       "side_outputs") if k in out},
            }
        text = text or ""
        (run_dir / "letters" / f"{key}.txt").write_text(text, encoding="utf-8")
        checks = auto_checks(text)
        results.append({
            "key": key, "title": title, "company": company, "score": score,
            "seconds": seconds, **_run_cost(job_id, since), "auto": checks, **extra,
        })
        save()
        fails = [k for k in AUTO_ITEMS if not checks[k]]
        tool_note = ""
        if extra:
            failed = [n for n, ok in extra["tool_checks"].items() if not ok]
            tool_note = f"  {extra['drafts']} draft(s), tools {'ok' if not failed else 'FAIL: ' + ', '.join(failed)}"
            if extra["final_version"] != extra["drafts"]:
                tool_note += f" (returned draft {extra['final_version']})"
        print(f"  {score!s:>4}  {title[:48]:48}  {checks['words']:>3}w  {seconds:>5}s  "
              f"{'auto ok' if not fails else 'auto FAIL: ' + ', '.join(fails)}{tool_note}")

    save()

    with (run_dir / "grades.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "title", *HUMAN_ITEMS, "notes"])
        for r in results:
            if "error" not in r:
                w.writerow([r["key"], r["title"], *[""] * len(HUMAN_ITEMS), ""])
    _write_letters_md(run_dir, meta)
    if (run_dir / "states").exists():
        _write_drafts_md(run_dir, meta)
        print(f"Draft history + check results: {(run_dir / 'drafts.md').relative_to(ROOT)}")
    print(f"\nRead them: {(run_dir / 'letters.md').relative_to(ROOT)}")
    print(f"Grade them: fill Y/N in {(run_dir / 'grades.csv').relative_to(ROOT)} (see evals/rubric.md),")
    print(f"then: python scripts/letter_lab.py report {run_id}")
    return 0


# ---------------------------------------------------------------------------
# 4. report
# ---------------------------------------------------------------------------
def _quote(text: str, width: int = 88) -> list[str]:
    """A letter as a wrapped markdown blockquote: readable raw and in preview."""
    out: list[str] = []
    for para in [p.strip() for p in text.replace("\r\n", "\n").split("\n\n") if p.strip()]:
        if out:
            out.append(">")
        for line in para.split("\n"):
            out += ["> " + w for w in textwrap.wrap(line, width - 2, break_on_hyphens=False)] or [">"]
    return out


def _write_letters_md(run_dir: Path, meta: dict, against: str | None = None) -> Path:
    """Write <run>/letters.md: every letter in one readable file, with its stats.

    The .txt files stay byte-for-byte what the engine wrote (the report re-checks
    them, and they are what you'd paste into an application). With `against`, each
    letter is followed by the other run's letter for the same job, folded.
    """
    from app.llm.letter.tools.style_lint import lint

    other_dir = RUNS_DIR / against if against else None
    ok = [r for r in meta["results"] if "error" not in r]
    lines = [
        f"# Letters: {meta['run_id']}", "",
        f"Engine `{meta['engine']}`, model `{meta['strong_model']}`, run {meta['created_at']}. "
        + (f"Split `{meta['split']}`. " if meta.get("split") else "")
        + "Grade in `grades.csv` (see evals/rubric.md)."
        + (f" Each letter is followed by the `{against}` letter for the same job (click to open)."
           if other_dir else ""),
        "",
    ]
    lines += [f"{i}. {r['title']}" + (f" ({r['company']})" if r.get("company") else "")
              for i, r in enumerate(ok, 1)]
    for i, r in enumerate(ok, 1):
        letter = run_dir / "letters" / f"{r['key']}.txt"
        if not letter.exists():
            continue
        text = letter.read_text(encoding="utf-8")
        res = lint(text)
        tags = [i_.split(":")[0] for i_ in res["issues"]] + [f"({w.split(':')[0]})" for w in res["warnings"]]
        lines += [
            "", "---", "",
            f"## {i}/{len(ok)}. {r['title']}" + (f" ({r['company']})" if r.get("company") else ""), "",
            f"Match score {r.get('score', '?')} · {res['words']} words · "
            f"style_lint {'pass' if res['passed'] else 'FAIL'}"
            + (f": {', '.join(tags)}" if tags else "") + f" · key `{r['key']}`", "",
            *_quote(text),
        ]
        other = other_dir / "letters" / f"{r['key']}.txt" if other_dir else None
        if other and other.exists():
            other_text = other.read_text(encoding="utf-8")
            lines += [
                "", f"<details><summary>{against}: {lint(other_text)['words']} words</summary>", "",
                *_quote(other_text), "", "</details>",
            ]
    out = run_dir / "letters.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _write_drafts_md(run_dir: Path, meta: dict) -> Path:
    """Write <run>/drafts.md for a tools-engine run: per job, every draft with its
    check results and claims (each next to the profile text it cites), so the
    checkers' calls can be judged by eye."""
    from app.db import SessionLocal
    from app.llm.letter.runner import load_profile
    from app.llm.letter.state import ProfileIndex

    with SessionLocal() as db:
        index = ProfileIndex(load_profile(db, PROFILE_ID))
    lines = [f"# Drafts and checks: {meta['run_id']}", "",
             "Each job: the requirements the letter had to cover, then every draft with its check results "
             "and declared claims. Unanswered must-have gaps were treated as leave_out.", ""]
    for r in meta["results"]:
        path = run_dir / "states" / f"{r['key']}.json"
        if "error" in r or not path.exists():
            continue
        st = json.loads(path.read_text(encoding="utf-8"))
        final_version = r.get("final_version", len(st["drafts"]))
        lines += ["---", "", f"## {r['title']}" + (f" ({r['company']})" if r.get("company") else ""), "",
                  f"Match score {r.get('score', '?')} · {len(st['drafts'])} draft(s) · ${r['cost_usd']:.4f} · "
                  f"{r['seconds']}s · key `{r['key']}`"
                  + (f" · run {r['status']}, returned draft {final_version}" if "status" in r else ""), ""]
        if r.get("stop_reason"):
            lines += [f"Stopped: {r['stop_reason']}", ""]
        left_out = [q for q in st["requirements"] if q.get("user_decision")]
        for q in st["requirements"]:
            if q["letter_role"] == "headline" or q["importance"] == "essential":
                flag = " (left out)" if q in left_out else ""
                lines.append(f"- {q['id']} [{q['importance']}/{q['letter_role']}] **{q['status']}**{flag}: {q['text']}")
        for d in st["drafts"]:
            returned = " (returned)" if d["version"] == final_version else ""
            lines += ["", f"### Draft {d['version']}{returned}", ""]
            for name in ("claims", "requirements", "style"):
                c = d["checks"].get(name)
                if c is None:
                    lines.append(f"- {name}: not run")
                    continue
                lines.append(f"- {name}: {'pass' if c['passed'] else '**FAIL**'}")
                lines += [f"  - {i}" for i in c["issues"]]
                lines += [f"  - _(warning)_ {w}" for w in c["warnings"]]
            lines += ["", "<details><summary>Letter and declared claims</summary>", "", *_quote(d["text"]), ""]
            for c in d["claims"]:
                cited = index.resolve(c["source"]) if c.get("source") else None
                lines.append(f"- {c['text']!r} ← `{c.get('source')}`: {cited or '**does not resolve**'}")
            lines += ["", "</details>"]
        lines.append("")
    out = run_dir / "drafts.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def cmd_read(args) -> int:
    run_dir = RUNS_DIR / args.run_id
    if not (run_dir / "run.json").exists():
        print(f"No run.json in {run_dir.relative_to(ROOT)}")
        return 1
    if args.against and not (RUNS_DIR / args.against / "letters").exists():
        print(f"No letters in evals/runs/{args.against}/")
        return 1
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    out = _write_letters_md(run_dir, meta, args.against)
    print(f"Wrote {out.relative_to(ROOT)} (open the preview: Ctrl+Shift+V)")
    return 0


def _yn(value: str) -> bool | None:
    v = (value or "").strip().lower()
    if v in ("y", "yes", "1", "true", "pass"):
        return True
    if v in ("n", "no", "0", "false", "fail"):
        return False
    return None


def cmd_report(args) -> int:
    if FROZEN_DIR is not None:  # v2: the metrics plan's scorecard (section 4e)
        return _report_v2(args)
    from app.llm.letter.rubric import AUTO_ITEMS, HUMAN_ITEMS

    run_dir = RUNS_DIR / args.run_id
    meta_path = run_dir / "run.json"
    if not meta_path.exists():
        print(f"No run {args.run_id} in {RUNS_DIR.relative_to(ROOT)}/")
        return 1
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    grades: dict[str, dict] = {}
    grades_path = run_dir / args.grades
    if grades_path.exists():
        with grades_path.open(encoding="utf-8") as fh:
            grades = {row["key"]: row for row in csv.DictReader(fh)}

    ok = [r for r in meta["results"] if "error" not in r]
    # Re-run the code checks on the saved letters rather than trusting the numbers
    # stored at run time, so changing a rubric limit applies to old runs too.
    from app.llm.letter.rubric import auto_checks

    for r in ok:
        letter = run_dir / "letters" / f"{r['key']}.txt"
        if letter.exists():
            r["auto"] = auto_checks(letter.read_text(encoding="utf-8"))
    lines = [
        f"# Letter eval: {meta['run_id']}",
        "",
        f"Engine `{meta['engine']}`, strong model `{meta['strong_model']}`, run {meta['created_at']}. "
        + (f"Split `{meta['split']}`. " if meta.get("split") else "")
        + f"{len(ok)} letters ({len(meta['results']) - len(ok)} failed). Rubric: evals/rubric.md. "
        f"Grades: `{args.grades}`.",
        "",
        "| Score | Job | Words | " + " | ".join(AUTO_ITEMS + HUMAN_ITEMS) + " | Pass | Cost | Time |",
        "|---|---|---|" + "---|" * (len(AUTO_ITEMS) + len(HUMAN_ITEMS)) + "---|---|---|",
    ]
    item_pass = {i: [0, 0] for i in AUTO_ITEMS + HUMAN_ITEMS}  # [passed, graded]
    full_pass = graded_letters = 0
    for r in ok:
        cells, all_pass, ungraded = [], True, False
        for item in AUTO_ITEMS:
            v = bool(r["auto"][item])
            item_pass[item][0] += v
            item_pass[item][1] += 1
            all_pass &= v
            cells.append("✓" if v else "✗")
        g = grades.get(r["key"], {})
        for item in HUMAN_ITEMS:
            v = _yn(g.get(item, ""))
            if v is None:
                ungraded = True
                cells.append("?")
                continue
            item_pass[item][0] += v
            item_pass[item][1] += 1
            all_pass &= v
            cells.append("✓" if v else "✗")
        if not ungraded:
            graded_letters += 1
            full_pass += all_pass
        verdict = "?" if ungraded else ("✓" if all_pass else "✗")
        job = f"{r['title']} ({r['company'] or '?'})".replace("|", "/")
        lines.append(
            f"| {r['score']} | {job} | {r['auto']['words']} | " + " | ".join(cells)
            + f" | {verdict} | ${r['cost_usd']:.4f} | {r['seconds']}s |"
        )

    n = len(ok) or 1
    lines += [
        "",
        "## Per-item pass rate",
        "",
        "| Item | Passed |",
        "|---|---|",
        *[f"| {i} | {p}/{t} |" for i, (p, t) in item_pass.items()],
        "",
        "## Comparison-table row (plan §9)",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Rubric pass rate | {full_pass}/{graded_letters} fully graded letters"
        + (f" ({len(ok) - graded_letters} not yet graded)" if graded_letters < len(ok) else "") + " |",
        f"| Avg tokens / run | {sum(r['input_tokens'] for r in ok) // n} in, {sum(r['output_tokens'] for r in ok) // n} out+thinking |",
        f"| Avg cost / run | ${sum(r['cost_usd'] for r in ok) / n:.4f} |",
        f"| Avg time / run | {sum(r['seconds'] for r in ok) / n:.1f}s |",
        "| Runs that hit the budget cap | "
        + (f"{sum(r.get('status') == 'budget_stopped' for r in ok)}/{len(ok)} |"
           if any("status" in r for r in ok) else f"n/a (`{meta['engine']}` doesn't stop early) |"),
        f"| Runs where the user had to fix a factual error | "
        f"{item_pass['no_unsupported_claims'][1] - item_pass['no_unsupported_claims'][0]}"
        f" of {item_pass['no_unsupported_claims'][1]} graded |",
    ]
    # The writer's own style check (Phase 4). Not part of the rubric pass rate: it is
    # stricter (spaced en dashes, warnings) and is reported so engines can be compared on it.
    from app.llm.letter.tools.style_lint import lint

    lint_rows, lint_pass = [], 0
    for r in ok:
        letter = run_dir / "letters" / f"{r['key']}.txt"
        if not letter.exists():
            continue
        res = lint(letter.read_text(encoding="utf-8"))
        lint_pass += res["passed"]
        tags = [i.split(":")[0] for i in res["issues"]] + [f"({w.split(':')[0]})" for w in res["warnings"]]
        lint_rows.append(f"| {r['title'][:50].replace('|', '/')} | {'✓' if res['passed'] else '✗'} | "
                         f"{res['sentence_stdev']} | {', '.join(tags) or '-'} |")
    if lint_rows:
        lines += [
            "", f"## style_lint (writer's check, not in the pass rate): {lint_pass}/{len(lint_rows)} pass", "",
            "Blocking issues plain, warnings in brackets. Sentence stdev: words; under 6 warns.", "",
            "| Job | Pass | Sentence stdev | Issues (warnings) |", "|---|---|---|---|", *lint_rows,
        ]

    notes = [(r["key"], grades.get(r["key"], {}).get("notes", "").strip()) for r in ok]
    # A model grader's notes quote the letters and name profile details, which stay out
    # of committed results (decision log 2026-10-01): they are kept in the run folder.
    model_noted = sum(1 for _, t in notes if t.startswith("opus-blind"))
    notes = [(k, t) for k, t in notes if t and not t.startswith("opus-blind")]
    if notes:
        lines += ["", "## Grader notes", "", *[f"- `{k}`: {t}" for k, t in notes]]
    if model_noted:
        lines += ["", f"{model_noted} letter(s) graded by the blind Opus panel (evals/grading-standard.md); "
                      f"their reasons are in evals/runs/{meta['run_id']}/{args.grades} (gitignored: they quote "
                      "the letters)."]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    # Grades from another file (grades-opus-v1.csv) get their own report, so the user's
    # grades and a model grader's are never mixed in one results file.
    suffix = "" if args.grades == "grades.csv" else "-" + Path(args.grades).stem.removeprefix("grades-")
    out = RESULTS_DIR / f"{meta['run_id']}{suffix}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------------------
# 4b. loop-report (Phase 6): what each revision did, from the saved states
# ---------------------------------------------------------------------------
_UNCOVERED_RE = re.compile(r"^(R\d+) not addressed")  # check_requirements' issue format


def _uncovered_ids(draft: dict) -> set[str] | None:
    """Must-cover ids check_requirements found missing on a draft; None if it never ran."""
    check = draft["checks"].get("requirements")
    if check is None:
        return None
    return {m.group(1) for i in check["issues"] if (m := _UNCOVERED_RE.match(i))}


_SHOULD_RE = re.compile(r"^(R\d+) should be addressed")  # the E3 tier's issue format (guardrails)


def _should_ids(draft: dict) -> set[str] | None:
    """Should-address ids check_requirements found missing on a draft (blocking or the one
    warning); None if it never ran. Always empty with LETTER_SHOULD_ADDRESS off."""
    check = draft["checks"].get("requirements")
    if check is None:
        return None
    return {m.group(1) for i in [*check["issues"], *check.get("warnings", [])] if (m := _SHOULD_RE.match(i))}


def _loop_rows(run_dir: Path) -> list[dict]:
    """Per job: each draft's checks and words, and what each revision changed."""
    from app.llm.letter.tools.revise import changed_pct
    from app.llm.letter.tools.style_lint import MAX_WORDS, word_count

    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    rows = []
    for r in meta["results"]:
        path = run_dir / "states" / f"{r['key']}.json"
        if "error" in r or not path.exists():
            continue
        drafts = json.loads(path.read_text(encoding="utf-8"))["drafts"]
        per_draft = [{
            "version": d["version"], "words": word_count(d["text"]), "uncovered": _uncovered_ids(d),
            "should_missing": _should_ids(d),
            "checks": {n: (c["passed"] if (c := d["checks"].get(n)) else None)
                       for n in ("claims", "requirements", "style")},
        } for d in drafts]
        revisions = []
        for before, after, a, b in zip(drafts, drafts[1:], per_draft, per_draft[1:]):
            both_checked = a["uncovered"] is not None and b["uncovered"] is not None
            revisions.append({
                "to": b["version"], "changed_pct": changed_pct(before["text"], after["text"]),
                "words": f"{a['words']}->{b['words']}",
                "over_length": a["words"] <= MAX_WORDS < b["words"],
                "dropped": sorted(b["uncovered"] - a["uncovered"]) if both_checked else [],
                "broke": [n for n in a["checks"] if a["checks"][n] is True and b["checks"][n] is False],
                "fixed": [n for n in a["checks"] if a["checks"][n] is False and b["checks"][n] is True],
            })
        rows.append({**r, "per_draft": per_draft, "revisions": revisions,
                     "should_tier": (meta.get("switches") or {}).get("LETTER_SHOULD_ADDRESS", "0"),
                     "final_version": r.get("final_version", len(drafts))})
    return rows


def _loop_summary(rows: list[dict]) -> dict:
    revs = [v for r in rows for v in r["revisions"]]
    n = len(rows) or 1
    return {
        "letters": len(rows),
        "clean": sum(all(r["tool_checks"].values()) for r in rows),
        "clean_on_1": sum(len(r["per_draft"]) == 1 and all(r["tool_checks"].values()) for r in rows),
        "revisions": len(revs),
        "dropped": sum(bool(v["dropped"]) for v in revs),
        "over_length": sum(v["over_length"] for v in revs),
        "broke_claims": sum("claims" in v["broke"] for v in revs),
        "broke_any": sum(bool(v["broke"]) for v in revs),
        "not_latest": sum(r["final_version"] != len(r["per_draft"]) for r in rows),
        "hit_cap": sum(r.get("status") == "budget_stopped" for r in rows),
        "cost": sum(r["cost_usd"] for r in rows) / n,
        "seconds": sum(r["seconds"] for r in rows) / n,
        "changed_pct": round(sum(v["changed_pct"] for v in revs) / len(revs)) if revs else 0,
    }


_SUMMARY_ROWS = (
    ("Letters", lambda s: str(s["letters"])),
    ("Returned draft passes all 3 checks", lambda s: f"{s['clean']}/{s['letters']}"),
    ("…on draft 1", lambda s: f"{s['clean_on_1']}/{s['letters']}"),
    ("Revisions", lambda s: str(s["revisions"])),
    ("Revisions that dropped a must-cover item", lambda s: f"{s['dropped']}/{s['revisions']}"),
    ("Revisions that went over the word limit", lambda s: f"{s['over_length']}/{s['revisions']}"),
    ("Revisions that broke check_claims", lambda s: f"{s['broke_claims']}/{s['revisions']}"),
    ("Revisions that broke any check", lambda s: f"{s['broke_any']}/{s['revisions']}"),
    ("Avg words changed per revision", lambda s: f"{s['changed_pct']}%"),
    ("Returned draft was not the latest", lambda s: f"{s['not_latest']}/{s['letters']}"),
    ("Runs that hit the cap (budget_stopped)", lambda s: f"{s['hit_cap']}/{s['letters']}"),
    ("Avg cost / letter", lambda s: f"${s['cost']:.3f}"),
    ("Avg time / letter", lambda s: f"{s['seconds']:.0f}s"),
)


def _summary_table(cols: list[tuple[str, dict]]) -> list[str]:
    out = ["| Measure | " + " | ".join(c for c, _ in cols) + " |", "|---|" + "---|" * len(cols)]
    out += [f"| {label} | " + " | ".join(fmt(s) for _, s in cols) + " |" for label, fmt in _SUMMARY_ROWS]
    return out


_CHECK_STEPS = ("check_claims", "check_requirements", "style_lint")


def _workflow_path(drafts: int, asked: bool) -> list[str]:
    """The tool calls the fixed workflow makes for a run with this many drafts."""
    path = ["analyze_job", "match_profile"] + (["ask_user"] if asked else []) + ["generate_letter", *_CHECK_STEPS]
    for _ in range(drafts - 1):
        path += ["revise_letter", *_CHECK_STEPS]
    return path


def _sorted_checks(path: list[str]) -> list[str]:
    """The path with each run of consecutive checks sorted: check order is free."""
    out: list[str] = []
    run: list[str] = []
    for t in path + [""]:
        if t in _CHECK_STEPS:
            run.append(t)
            continue
        out += sorted(run) + ([t] if t else [])
        run = []
    return out


def _agent_section(rows: list[dict]) -> list[str]:
    """Agent-only measures: path vs the workflow's, refusals, orchestrator overhead."""
    agent = [r for r in rows if "steps" in r]
    n = len(agent) or 1
    same = reordered = differs = 0
    refusal_lines: list[str] = []
    table = ["| Job | Steps ((refused) in brackets) | vs workflow | Refused | Orch. calls | Orch. cost | "
             "Share of cost |", "|---|---|---|---|---|---|---|"]
    for r in agent:
        executed = [s["tool"] for s in r["steps"]
                    if "refused" not in s and s["tool"] != "finish" and s["tool"] not in _SIDE_TOOLS]
        expected = _workflow_path(len(r["per_draft"]), asked="ask_user" in executed)
        if executed == expected:
            verdict, same = "same", same + 1
        elif _sorted_checks(executed) == _sorted_checks(expected):
            verdict, reordered = "check order only", reordered + 1
        else:
            verdict, differs = "**different**", differs + 1
        refused = [s for s in r["steps"] if "refused" in s]
        refusal_lines += [f"- {r['title'][:40]}: `{s['tool']}`: {s['refused']}" for s in refused]
        path = " → ".join(f"({s['tool']})" if "refused" in s else s["tool"] for s in r["steps"])
        o = r["orchestrator"]
        share = o["cost_usd"] / r["cost_usd"] if r["cost_usd"] else 0
        table.append(f"| {r['title'][:32].replace('|', '/')} | {path} | {verdict} | {len(refused)} | "
                     f"{o['calls']} | ${o['cost_usd']:.4f} | {share:.0%} |")
    orch = [r["orchestrator"] for r in agent]
    orch_cost = sum(o["cost_usd"] for o in orch)
    total_cost = sum(r["cost_usd"] for r in agent)
    lines = [
        "", "## Agent: path, refusals and orchestrator overhead", "",
        "vs workflow: the fixed workflow's tool sequence for the same number of drafts. \"check order only\" "
        "means the same calls with the three checks in a different order.", "",
        *table, "",
        "| Measure | Value |", "|---|---|",
        f"| Same path as the workflow | {same}/{len(agent)} (+{reordered} with only the check order changed) |",
        f"| Different path | {differs}/{len(agent)} |",
        f"| Guardrail refusals | {sum(len([s for s in r['steps'] if 'refused' in s]) for r in agent)} in "
        f"{sum(any('refused' in s for s in r['steps']) for r in agent)}/{len(agent)} runs |",
        f"| Orchestrator calls / letter | {sum(o['calls'] for o in orch) / n:.1f} |",
        f"| Orchestrator tokens / letter | {sum(o['input_tokens'] for o in orch) // n} in, "
        f"{sum(o['output_tokens'] for o in orch) // n} out+thinking |",
        f"| Orchestrator cost / letter | ${orch_cost / n:.4f} "
        f"({orch_cost / total_cost if total_cost else 0:.0%} of the run cost) |",
        f"| Avg tokens / letter (all calls) | {sum(r['input_tokens'] for r in agent) // n} in, "
        f"{sum(r['output_tokens'] for r in agent) // n} out+thinking |",
    ]
    if refusal_lines:
        lines += ["", "Refusals (the reason the orchestrator was given):", "", *refusal_lines]
    return lines


_SIDE_TOOLS = ("answer_screening", "suggest_learning", "suggest_resume_tweaks")


def _side_section(rows: list[dict]) -> list[str]:
    """Phase 7c: where in the run each side output was called, what it produced, and the
    refusals around them (a side tool refused, or finish refused while one was due)."""
    side = [r for r in rows if r.get("side_outputs", {}).get("enabled")]
    if not side:
        return []
    table = ["| Job | Side outputs run (step n of m; d = drafts before it) | Produced | Side refusals | "
             "Finish refused for a side output |", "|---|---|---|---|---|"]
    totals = {t: 0 for t in _SIDE_TOOLS}
    side_refusals = finish_refusals = before_final = 0
    refusal_lines: list[str] = []
    for r in side:
        so = r["side_outputs"]
        steps = r.get("steps")
        where: list[str] = []
        sr: list[dict] = []
        fr: list[dict] = []
        if steps:
            executed = [s for s in steps if "refused" not in s and s["tool"] != "finish"]
            for n, s in enumerate(executed, start=1):
                if s["tool"] in _SIDE_TOOLS:
                    drafts = sum(1 for x in executed[:n] if x["tool"] in ("generate_letter", "revise_letter"))
                    where.append(f"{s['tool']} {n}/{len(executed)} (d={drafts})")
                    if drafts < len(r["per_draft"]):
                        before_final += 1
            refused = [s for s in steps if "refused" in s]
            sr = [s for s in refused if s["tool"] in _SIDE_TOOLS]
            fr = [s for s in refused if s["tool"] == "finish" and "side output" in s["refused"]]
            side_refusals += len(sr)
            finish_refusals += len(fr)
            refusal_lines += [f"- {r['title'][:40]}: `{s['tool']}`: {s['refused']}" for s in sr + fr]
        else:
            where = list(so["ran"])
        for t in so["ran"]:
            totals[t] += 1
        produced = (f"{so['screening_answers']} answers ({so['screening_verified']} verified), "
                    f"{so['learning_suggestions']} learning, résumé {so['resume_items']}"
                    + (f", {so['resume_dropped']} dropped" if so.get("resume_dropped") else "")
                    + (f", **errors {list(so['errors'])}**" if so["errors"] else ""))
        table.append(f"| {r['title'][:32].replace('|', '/')} | {'<br>'.join(where) or '-'} | {produced} | "
                     f"{len(sr)} | {len(fr)} |")
    n = len(side)
    lines = [
        "", "## Side outputs (Phase 7c)", "",
        "Which side-output tools ran, where in the run (step n of m tool calls; d = drafts written before it), "
        "what they produced, and the refusals around them.", "", *table, "",
        "| Measure | Value |", "|---|---|",
        *[f"| {t} ran | {totals[t]}/{n} |" for t in _SIDE_TOOLS],
        f"| Side tool calls refused by a gate | {side_refusals} |",
        f"| finish refused while a side output was due | {finish_refusals} |",
        f"| Side outputs run before the final draft existed | {before_final} |",
    ]
    if refusal_lines:
        lines += ["", "Side-output refusals:", "", *refusal_lines]
    return lines


def _tier_label(value: str) -> str:
    """LETTER_SHOULD_ADDRESS as the loop report shows it."""
    return {"0": "off", "1": "on (supported + partial rows)", "supported": "on (supported rows only)"}.get(
        value, value)


def cmd_loop_report(args) -> int:
    run_dir = RUNS_DIR / args.run_id
    if not (run_dir / "states").exists():
        print(f"{args.run_id} has no states/: loop-report needs a `run --engine tools|workflow|agent` run")
        return 1
    rows = _loop_rows(run_dir)
    mark = {True: "✓", False: "✗", None: "–"}
    lines = [
        f"# Revision loop: {args.run_id}", "",
        f"SHOULD ADDRESS tier (LETTER_SHOULD_ADDRESS): {_tier_label(rows[0]['should_tier'] if rows else '0')}"
        + ("; per draft, `should-miss` lists the should-address ids found missing."
           if rows and rows[0]["should_tier"] != "0" else ""),
        "",
        "Per draft: check_claims / check_requirements / style_lint (✓ pass, ✗ fail, – not run), word count, "
        "and the must-cover ids found missing. Per revision: share of words changed, must-cover items covered "
        "before and missing after (**dropped**), whether it went over the word limit, and the checks it broke "
        "or fixed.", "",
        "| Job | Score | Drafts (c/r/s, words, missing) | Revisions | Returned | Run | Cost | Time |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        drafts = "<br>".join(
            f"v{d['version']} {''.join(mark[d['checks'][n]] for n in ('claims', 'requirements', 'style'))} "
            f"{d['words']}w" + (f" missing {','.join(sorted(d['uncovered']))}" if d["uncovered"] else "")
            + (f" should-miss {','.join(sorted(d['should_missing']))}" if d.get("should_missing") else "")
            for d in r["per_draft"])
        revs = "<br>".join(
            f"→v{v['to']}: {v['changed_pct']}% changed, {v['words']}w"
            + (f", **dropped {','.join(v['dropped'])}**" if v["dropped"] else "")
            + (", **over length**" if v["over_length"] else "")
            + (f", broke {','.join(v['broke'])}" if v["broke"] else "")
            + (f", fixed {','.join(v['fixed'])}" if v["fixed"] else "")
            for v in r["revisions"]) or "-"
        returned = f"v{r['final_version']}" + (" (not latest)" if r["final_version"] != len(r["per_draft"]) else "")
        lines.append(f"| {r['title'][:40].replace('|', '/')} | {r['score']} | {drafts} | {revs} | {returned} | "
                     f"{r.get('status', '-')} | ${r['cost_usd']:.3f} | {r['seconds']:.0f}s |")

    lines += ["", "## Summary", "", *_summary_table([(args.run_id, _loop_summary(rows))])]
    if args.against:
        other_dir = RUNS_DIR / args.against
        if not (other_dir / "states").exists():
            print(f"{args.against} has no states/; skipping the comparison")
        else:
            other = _loop_rows(other_dir)
            shared = {r["key"] for r in other} & {r["key"] for r in rows}
            lines += [
                "", f"## Against `{args.against}` on the {len(shared)} jobs both ran", "",
                f"Same jobs only. `{args.against}` may allow fewer revisions, so compare the per-revision rates.",
                "",
                *_summary_table([(args.run_id, _loop_summary([r for r in rows if r["key"] in shared])),
                                 (args.against, _loop_summary([r for r in other if r["key"] in shared]))]),
            ]
    if any("steps" in r for r in rows):
        lines += _agent_section(rows)
    lines += _side_section(rows)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{args.run_id}-loop.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------------------
# 4c. cost-report: where a run's money and time go, per task
# ---------------------------------------------------------------------------
# Tool step -> the llm_usage task its LLM calls are logged under (style_lint makes none).
_STEP_TASK = {"analyze_job": "analyze_job", "match_profile": "match_profile", "generate_letter": "generate_letter",
              "revise_letter": "revise_letter", "check_claims": "check_claims",
              "check_requirements": "check_requirements"}


def _cost_rows(run_dir: Path) -> tuple[list[dict], dict]:
    """Per llm_usage task: calls, tokens, cost and seconds, summed over the run's letters."""
    from sqlalchemy import func, select

    from app.db import SessionLocal
    from app.models import LetterRunStep, LlmUsage

    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    ok = [r for r in meta["results"] if "error" not in r and r.get("letter_run_id")]
    run_ids = [r["letter_run_id"] for r in ok]
    with SessionLocal() as db:
        usage = db.execute(
            select(LlmUsage.task, LlmUsage.tier, LlmUsage.model, func.count(),
                   func.sum(LlmUsage.input_tokens), func.sum(LlmUsage.output_tokens),
                   func.sum(LlmUsage.thinking_tokens), func.sum(LlmUsage.cost_usd), func.sum(LlmUsage.duration_ms))
            .where(LlmUsage.run_id.in_(run_ids)).group_by(LlmUsage.task, LlmUsage.tier, LlmUsage.model)
        ).all()
        steps = db.execute(
            select(LetterRunStep.tool, func.count(), func.sum(LetterRunStep.duration_ms))
            .where(LetterRunStep.run_id.in_(run_ids), LetterRunStep.error.is_(None))
            .group_by(LetterRunStep.tool)
        ).all()
    rows = [{"task": t, "tier": tier, "model": model, "calls": n, "in": int(i or 0), "out": int(o or 0),
             "think": int(th or 0), "cost": float(c or 0), "ms": int(ms or 0)}
            for t, tier, model, n, i, o, th, c, ms in usage]
    step_ms = {tool: (n, int(ms or 0)) for tool, n, ms in steps}
    totals = {"letters": len(ok), "wall_s": sum(r["seconds"] for r in ok), "step_ms": step_ms}
    return rows, totals


def cmd_cost_report(args) -> int:
    lines = [
        "# Where the money and time go", "",
        "Per task, averaged per letter, from `llm_usage` (every Gemini call: tokens, estimated cost, call time) "
        "and `letter_run_steps` (each tool's time, including code-only work). Cost is the estimate from "
        "`client.PRICES`; Cloud Billing is the authority. Thinking tokens bill at the output price.", "",
    ]
    for run_id in args.run_ids:
        run_dir = RUNS_DIR / run_id
        if not (run_dir / "run.json").exists():
            print(f"No run {run_id}")
            return 1
        rows, t = _cost_rows(run_dir)
        n = t["letters"] or 1
        total_cost = sum(r["cost"] for r in rows) or 1e-9
        rows.sort(key=lambda r: -r["cost"])
        lines += [
            f"## `{run_id}` ({t['letters']} letters)", "",
            "| Task | Model | Calls / letter | Input tok / call | Output tok / call | Thinking tok / call | "
            "$ / letter | Share of cost | Seconds / call | Seconds / letter |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in rows:
            c = r["calls"] or 1
            lines.append(
                f"| {r['task']} | {r['model']} ({r['tier']}) | {r['calls'] / n:.1f} | {r['in'] // c:,} | "
                f"{r['out'] // c:,} | {r['think'] // c:,} | ${r['cost'] / n:.4f} | {r['cost'] / total_cost:.0%} | "
                f"{r['ms'] / c / 1000:.1f} | {r['ms'] / n / 1000:.1f} |")
        llm_s = sum(r["ms"] for r in rows) / 1000 / n
        style = t["step_ms"].get("style_lint", (0, 0))
        steps_s = sum(ms for _, ms in t["step_ms"].values()) / 1000 / n
        orch_s = sum(r["ms"] for r in rows if r["task"] == "orchestrate") / 1000 / n
        wall = t["wall_s"] / n
        lines += [
            "",
            "| Per letter | |", "|---|---|",
            f"| Total cost | ${sum(r['cost'] for r in rows) / n:.4f} |",
            f"| Wall-clock time | {wall:.0f}s |",
            f"| Inside Gemini calls | {llm_s:.0f}s ({llm_s / wall if wall else 0:.0%}) |",
            f"| Inside tool steps (LLM + code) | {steps_s:.0f}s; style_lint (code only) "
            f"{style[1] / max(style[0], 1):.0f} ms per call |",
            f"| Orchestrator calls | {orch_s:.0f}s |" if orch_s else "| Orchestrator calls | none (fixed order) |",
            f"| Everything else (DB writes, throttle waits) | {max(wall - steps_s - orch_s, 0):.0f}s |",
            "",
        ]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"cost-{'-vs-'.join(args.run_ids)}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------------------
# 4d. grade-sheet (v2): the owner's blind form (docs/letter-metrics-plan.md §4)
# ---------------------------------------------------------------------------
# A sheet lives in a folder named by a random id, so nothing the owner opens names the run;
# the key that un-blinds it is kept in a separate folder. `--unblind` copies the filled CSV
# into runs/<run>/grades-owner.csv, where `report` and grading_panel.py v2-agreement read it.
def _grading_dirs() -> tuple[Path, Path]:
    work = RUNS_DIR.parent
    return work / "grading", work / "grading-keys"


def _grading_panel():
    sys.path.insert(0, str(ROOT / "scripts"))
    import grading_panel  # stdlib-only at import; its DATABASE_URL default doesn't override ours

    return grading_panel


def _sheet_html(sheet_id: str, items: list[dict]) -> str:
    """The form: one section per letter, the ad on the left and the letter on the right."""
    from html import escape

    gp = _grading_panel()
    ticks = " · ".join(f"<code>{t}</code>" for t in gp.TICKS)
    sections = []
    for n, it in enumerate(items, 1):
        ad = it["ad"]
        head = escape(ad["title"]) + (f" · {escape(ad['company'])}" if ad.get("company") else "") \
            + (f" · {escape(ad['location'])}" if ad.get("location") else "")
        sections.append(f"""
<section id="l{n}">
  <h2>Letter {n} of {len(items)} <span class="key">CSV row {n} · <code>{escape(it['key'])}</code></span></h2>
  <div class="pair">
    <div class="col ad"><h3>The ad</h3><p class="adhead">{head}</p><div class="text">{escape(ad['raw_description'].strip())}</div></div>
    <div class="col letter"><h3>The letter <span class="words">{it['words']} words</span></h3><div class="text">{escape(it['letter'])}</div></div>
  </div>
  <p class="form">1. <b>send_readiness</b> 4 / 3 / 2 / 1 &nbsp; 2. <b>untrue</b> N, or Y + the bad bit in <b>untrue_text</b>
  &nbsp; 3. Why not a 4? Y under any of {ticks} &nbsp; (optional <b>note</b>)</p>
</section>""")
    nav = " ".join(f'<a href="#l{n}">{n}</a>' for n in range(1, len(items) + 1))
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Grading sheet {sheet_id}</title>
<style>
:root {{ --bg: #fbfaf7; --fg: #1d1d1b; --muted: #6b6a66; --line: #dddad2; --panel: #ffffff; --accent: #2f5d8a; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg: #1b1b1a; --fg: #e8e6e1; --muted: #a09e98; --line: #3a3936; --panel: #242422; --accent: #8fb7dd; }}
}}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 15px/1.5 system-ui, sans-serif; }}
header, section {{ max-width: 1400px; margin: 0 auto; padding: 16px; }}
nav {{ position: sticky; top: 0; background: var(--bg); border-bottom: 1px solid var(--line); padding: 8px 16px; z-index: 1; }}
nav a {{ color: var(--accent); margin-right: 8px; text-decoration: none; }}
h1 {{ font-size: 1.4em; }} h2 {{ font-size: 1.15em; border-top: 2px solid var(--line); padding-top: 16px; }}
h3 {{ font-size: 0.95em; margin: 0 0 8px; color: var(--muted); }}
.key, .words {{ font-weight: normal; color: var(--muted); font-size: 0.85em; margin-left: 8px; }}
.pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
@media (max-width: 800px) {{ .pair {{ grid-template-columns: 1fr; }} }}
.col {{ background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 12px; }}
.ad .text {{ max-height: 75vh; overflow: auto; font-size: 0.9em; color: var(--muted); }}
.adhead {{ margin: 0 0 8px; font-weight: 600; }}
.text {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
.form {{ background: var(--panel); border-left: 3px solid var(--accent); padding: 8px 12px; }}
table {{ border-collapse: collapse; }} td, th {{ border: 1px solid var(--line); padding: 4px 8px; text-align: left; vertical-align: top; }}
code {{ font-size: 0.9em; }}
</style></head><body>
<header>
<h1>Grading sheet {sheet_id}</h1>
<p>{len(items)} letters in random order. Grade each in <code>grades-owner.csv</code> (same folder), row <i>n</i> = letter <i>n</i>.
About 2 minutes per letter. Grade from the ad and the letter alone.</p>
<table>
<tr><th>Column</th><th>What to write</th></tr>
<tr><td><code>send_readiness</code></td><td><b>4</b> send as is (word-level fixes only) · <b>3</b> light edits (change, add or delete at most 2 sentences) ·
<b>2</b> heavy edits (rework a paragraph, or swap the main example) · <b>1</b> start over</td></tr>
<tr><td><code>untrue</code>, <code>untrue_text</code></td><td>Anything untrue or stretched? <b>N</b>, or <b>Y</b> with the bad bit pasted into <code>untrue_text</code></td></tr>
<tr><td>{ticks}</td><td>Why not a 4? <b>Y</b> under each that applies (blank = not ticked): generic / fits any company · missed something important ·
weak or wrong example used · overuses stock / AI phrasing · no reason for applying tied to the candidate's own experience, study or goals · too long / waffly</td></tr>
<tr><td><code>note</code></td><td>Optional, one line</td></tr>
</table>
<p>When you're done: <code>python scripts/letter_lab.py grade-sheet --set v2 --unblind {sheet_id}</code></p>
</header>
<nav>Letters: {nav}</nav>
{''.join(sections)}
</body></html>
"""


def _filled(row: dict) -> bool:
    return any((v or "").strip() for k, v in row.items() if k != "key")


def _read_csv(path: Path) -> tuple[list[str], list[dict]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:  # -sig: Excel saves a BOM
        reader = csv.DictReader(fh)
        return list(reader.fieldnames or []), list(reader)


def cmd_grade_sheet(args) -> int:
    if FROZEN_DIR is None:
        print("grade-sheet is for the v2 form (--set v2); v1 runs are graded in grades.csv.")
        return 1
    if args.unblind:
        return _unblind(args.unblind)
    if not args.run_id:
        print("Name a run, or --unblind a sheet id.")
        return 1
    run_dir = RUNS_DIR / args.run_id
    if not (run_dir / "run.json").exists():
        print(f"No run {args.run_id} in {_rel(RUNS_DIR)}/")
        return 1
    gp = _grading_panel()
    sheets, keys_dir = _grading_dirs()
    if keys_dir.exists() and not args.new:
        for path in sorted(keys_dir.glob("*.json")):
            if json.loads(path.read_text(encoding="utf-8"))["run"] == args.run_id:
                print(f"This run already has sheet {path.stem} ({_rel(sheets / path.stem)}/). "
                      "Pass --new for another one (e.g. a few more letters with --only).")
                return 1
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    keys = [r["key"] for r in meta["results"]
            if "error" not in r and (run_dir / "letters" / f"{r['key']}.txt").exists()]
    if args.only:
        unknown = sorted(set(args.only) - set(keys))
        if unknown:
            print(f"No letter in this run for: {', '.join(unknown)}")
            return 1
        keys = [k for k in keys if k in set(args.only)]
    if not keys:
        print("No letters to grade.")
        return 1

    from app.llm.letter.rubric import word_count

    rng = random.Random(args.seed)
    rng.shuffle(keys)
    while True:
        sheet_id = f"S{rng.randrange(1000, 10000)}"
        if not (sheets / sheet_id).exists() and not (keys_dir / f"{sheet_id}.json").exists():
            break
    items = []
    for key in keys:
        letter = (run_dir / "letters" / f"{key}.txt").read_text(encoding="utf-8").strip()
        ad = json.loads((FROZEN_DIR / "ads" / f"{key}.json").read_text(encoding="utf-8"))
        items.append({"key": key, "ad": ad, "letter": letter, "words": word_count(letter)})
    out = sheets / sheet_id
    out.mkdir(parents=True)  # a new folder every time, so a started CSV is never written over
    keys_dir.mkdir(parents=True, exist_ok=True)
    (out / "sheet.html").write_text(_sheet_html(sheet_id, items), encoding="utf-8")
    with (out / "grades-owner.csv").open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(gp.OWNER_FIELDS)
        w.writerows([k, *[""] * (len(gp.OWNER_FIELDS) - 1)] for k in keys)
    (keys_dir / f"{sheet_id}.json").write_text(json.dumps({
        "sheet": sheet_id, "run": args.run_id, "keys": keys,
        "made_at": datetime.datetime.now().isoformat(timespec="seconds")}, indent=2), encoding="utf-8")
    print(f"Sheet {sheet_id}: {len(keys)} letters -> {_rel(out / 'sheet.html')} (open it in your browser)")
    print(f"Grade in {_rel(out / 'grades-owner.csv')}; then: letter_lab.py grade-sheet --set v2 --unblind {sheet_id}")
    return 0


def _unblind(sheet_id: str) -> int:
    """Copy a sheet's graded rows into its run's grades-owner.csv. Rows already graded there are
    never changed: a key graded differently in both is refused, naming each one."""
    gp = _grading_panel()
    sheets, keys_dir = _grading_dirs()
    key_path, src = keys_dir / f"{sheet_id}.json", sheets / sheet_id / "grades-owner.csv"
    if not key_path.exists() or not src.exists():
        print(f"No sheet {sheet_id}")
        return 1
    key = json.loads(key_path.read_text(encoding="utf-8"))
    fields, rows = _read_csv(src)
    if tuple(fields) != gp.OWNER_FIELDS:
        print(f"{_rel(src)}: the columns changed; want exactly {', '.join(gp.OWNER_FIELDS)}")
        return 1
    stray = sorted({r["key"] for r in rows} - set(key["keys"]))
    if stray:
        print(f"{_rel(src)}: rows not on this sheet: {', '.join(stray)}")
        return 1
    graded = gp.read_owner(src)  # refuses a bad send_readiness / untrue, naming the row
    partial = [r["key"] for r in rows if _filled(r) and r["key"] not in graded]
    dst = RUNS_DIR / key["run"] / "grades-owner.csv"
    existing: dict[str, dict] = {}
    if dst.exists():
        dst_fields, dst_rows = _read_csv(dst)
        if tuple(dst_fields) != gp.OWNER_FIELDS:
            print(f"{_rel(dst)} has other columns; fix it by hand first")
            return 1
        existing = {r["key"]: r for r in dst_rows}
    clash = [k for k, r in graded.items() if k in existing and _filled(existing[k]) and existing[k] != r]
    if clash:
        print(f"Already graded differently in the run's grades-owner.csv: {', '.join(sorted(clash))}; nothing copied")
        return 1
    existing.update(graded)
    with dst.open("w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=gp.OWNER_FIELDS)
        w.writeheader()
        w.writerows(existing.values())
    print(f"Sheet {sheet_id}: {len(graded)} graded row(s) -> {_rel(dst)}"
          + (f"; {len(rows) - len(graded) - len(partial)} blank" if len(rows) > len(graded) + len(partial) else ""))
    if partial:
        print(f"  not copied, started but no send_readiness: {', '.join(partial)}")
    return 0


# ---------------------------------------------------------------------------
# 4e. report (v2): the headline scorecard (docs/letter-metrics-plan.md §3)
# ---------------------------------------------------------------------------
# Two files: evals/results/v2/<run>.md is committed, so it holds numbers and ad keys only;
# runs/<run>/report-detail.md (gitignored) holds everything that quotes a letter, ad or profile.
CANDIDATES = EVALS / "candidates" / "candidates.csv"
PANELS_DIR = EVALS / "panels"


def _letter_metrics():
    sys.path.insert(0, str(ROOT / "scripts"))
    import letter_metrics

    return letter_metrics


def _v2_ads() -> dict[str, dict]:
    """key -> {scenario, side, relevant} for the split's ads. relevant = the owner's Would apply
    label in candidates.csv (True / False), None when it has no label."""
    split = json.loads((FROZEN_DIR / "split.json").read_text(encoding="utf-8"))
    would = {}
    if CANDIDATES.exists():
        with CANDIDATES.open(encoding="utf-8-sig", newline="") as fh:  # saved by Excel: a BOM
            for r in csv.DictReader(fh):
                col = next((c for c in r if c.startswith("would_apply")), None)
                if col:
                    would[str(r["job_id"]).strip()] = (r[col] or "").strip().upper()[:1]
    return {a["key"]: {"scenario": a["scenario"], "side": side,
                       "relevant": {"Y": True, "N": False}.get(would.get(str(a["job_id"])))}
            for side in ("dev", "test") for a in split.get(side, [])}


def _v2_profile_inputs() -> dict:
    """What the code checks need from the frozen profile and ads in the v2 eval.db."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from app.db import SessionLocal
    from app.models import JobListing, Profile

    with SessionLocal() as db:
        p = db.get(Profile, PROFILE_ID, options=[selectinload(Profile.qualifications),
                                                 selectinload(Profile.experiences), selectinload(Profile.skills)])
        quals = [", ".join(x for x in (q.title, q.institution, q.field_of_study) if x) for q in p.qualifications]
        jobs = db.scalars(select(JobListing).options(selectinload(JobListing.job_skills))).all()
        return {
            "name": p.name,
            # C3's profile copy is against the evidence, not the writing sample (owner, 2026-10-26)
            "evidence": [t for t in (p.summary, *(e.description for e in p.experiences), *quals,
                                     *(s.name for s in p.skills)) if t],
            "writing_sample": p.writing_sample,
            "skills": [s.name for s in p.skills],
            # C4 skips these: the same employer or university in every letter isn't a template
            "org_names": [x for x in (*(e.organization for e in p.experiences),
                                      *(q.institution for q in p.qualifications)) if x],
            "project_titles": [e.title for e in p.experiences if e.experience_type != "job"],
            "exp_kinds": {str(e.id): "work" if e.experience_type == "job" else "project" for e in p.experiences},
            "job_skills": {_key(j.source, j.source_job_id): [s.name for s in j.job_skills] for j in jobs},
        }


def _judge_file(run_dir: Path, tag: str | None) -> tuple[str | None, dict]:
    """(tag, judge-<tag>.json): the one given, else the only one in the run folder."""
    if tag is None:
        found = sorted(run_dir.glob("judge-*.json"))
        if not found:
            return None, {}
        if len(found) > 1:
            raise SystemExit("This run has several judge files; pick one with --judge "
                             + " / ".join(p.stem.removeprefix("judge-") for p in found))
        tag = found[0].stem.removeprefix("judge-")
    path = run_dir / f"judge-{tag}.json"
    if not path.exists():
        raise SystemExit(f"No {path.name} in {_rel(run_dir)} (grading_panel.py v2-merge writes it)")
    return tag, _grading_panel().panel_records(json.loads(path.read_text(encoding="utf-8")), path)


def _picks(tag: str | None, run: str) -> dict | None:
    if tag is None:
        return None
    path = PANELS_DIR / tag / "picks.json"
    if not path.exists():
        raise SystemExit(f"No {_rel(path)} (grading_panel.py v2-picks writes it)")
    picks = json.loads(path.read_text(encoding="utf-8"))
    if run not in (picks["baseline"], picks["new"]):
        raise SystemExit(f"{tag}'s picks compare {picks['new']} with {picks['baseline']}, not {run}")
    return picks | {"tag": tag}


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.0%}"


def _num(v: float | None, fmt: str = "{:.2f}") -> str:
    return "—" if v is None else fmt.format(v)


def _scorecard_rows(groups: list[tuple[str, dict]], picks: dict | None) -> tuple[list[str], list[str]]:
    """(headline lines, diagnostics lines): one column per group of letters."""
    head = "| Measure | " + " | ".join(f"{name} ({s['letters']})" for name, s in groups) + " |"
    rule = "|---|" + "---|" * len(groups)

    def row(label: str, cell) -> str:
        return f"| {label} | " + " | ".join(cell(s) for _, s in groups) + " |"

    headline = [
        head, rule,
        row("1. Send-readiness, mean 1-4", lambda s: f"{_num(s['send_readiness'])} (owner {s['by_owner']}, "
                                                    f"judge {s['by_judge']})"),
        row("&nbsp;&nbsp;&nbsp;send-ready rate (3 or 4)", lambda s: _pct(s["send_ready"])),
        row("&nbsp;&nbsp;&nbsp;judge points, mean 0-10", lambda s: f"{_num(s['points'])} ({s['points_judged']} judged)"),
        row("2. Fabrication-free rate", lambda s: f"{_pct(s['fabrication_free'])} of {s['judged']} judged"
                                                  + (f"; owner: {s['owner_true']} of {s['owner_checked']} with nothing "
                                                     "untrue" if s["owner_checked"] else "")),
        row("3. Must-cover recall (M1)", lambda s: _pct(s["m1"])),
        row("4. Honest coverage", lambda s: _pct(s["honest"])),
        row("5. Recruiter checklist (custom 2:1 generic)",
            lambda s: f"{_pct(s['checklist'])} (custom {_pct(s['custom'])}, generic {_pct(s['generic'])})"),
        row("6. Cost per letter", lambda s: _num(s["cost_per_letter"], "${:.3f}")),
    ]
    if picks:
        headline += ["", f"**A/B win rate** of `{picks['new']}` over `{picks['baseline']}` (picks `{picks['tag']}`, "
                         f"{picks['ads']} ads): **{picks['win_rate']:.0%}** ({picks['new_wins']} wins, "
                         f"{picks['baseline_wins']} losses, {picks['ties']} ties; sign test p = {picks['sign_test_p']})."]
    diagnostics = [
        head, rule,
        row("M2 weighted backed coverage", lambda s: _pct(s["m2"])),
        row("M3 best-evidence rate", lambda s: _pct(s["m3"])),
        row("M4 fabrications per letter (gap claims)",
            lambda s: f"{_num(s['fabricated'])} ({_num(s['gap_fabrications'])})"),
        row("M4 stretches per letter", lambda s: _num(s["stretch"])),
        row("M4 claim precision", lambda s: _pct(s["precision"])),
        *[row(f"{d} checklist", lambda s, d=d: _pct(s["dims"][d])) for d in ("D2", "D3", "D4", "D5", "D6", "D7")],
        row("Code gates (5 rubric items) passed", lambda s: f"{s['gates']}/{s['letters']}"),
        row("G1 no stuffing passed", lambda s: f"{s['g1']}/{s['letters']}"),
        row("C3 ad echo (6+ word runs)", lambda s: _pct(s["ad_echo"])),
        row("C3 profile copy (8+ word runs)", lambda s: _pct(s["profile_copy"])),
        row("C3 writing-sample copy (6+ word runs)", lambda s: _pct(s["sample_copy"])),
        row("C5 style warnings per letter", lambda s: _num(s["warnings"], "{:.1f}")),
        row("C5b stock-phrase hits per letter", lambda s: _num(s["stock"], "{:.1f}")
            + f" ({s['stock_over']}/{s['letters']} over the owner's sounds_ai limit)"),
        row("C5c motivation naming the candidate's own history", lambda s: f"{s['motive_tied']}/{s['letters']}"),
        row("C6 seconds per letter", lambda s: _num(s["seconds_per_letter"], "{:.0f}")),
        row("C7 near-templates (under 10%)", lambda s: str(s["near_templates"])),
    ]
    return headline, diagnostics


def _report_detail(run: str, rows: list[dict], extra: dict, repeated: list[dict]) -> str:
    lines = [f"# Report detail: {run}", "",
             "Gitignored: it quotes the letters, ads and profile. The numbers are in "
             f"evals/results/v2/{run}.md.", "",
             f"## C4 phrases in 3+ letters ({len(repeated)})", ""]
    lines += [f"- \"{r['phrase']}\" ({len(r['letters'])}: {', '.join(r['letters'])})" for r in repeated] or ["None."]
    for r in rows:
        e = extra[r["key"]]
        lines += ["", f"## {r['key']} · {e['title']} · {e['company']}", "",
                  f"- G1: longest skill list {len(e['g1']['list'])}"
                  + (f": {', '.join(e['g1']['list'])}" if e["g1"]["list"] else "")
                  + (f"; named {_letter_metrics().MAX_SKILL_MENTIONS + 1}+ times: {e['g1']['over_mentioned']}" if e["g1"]["over_mentioned"] else ""),
                  *[f"- {label}: " + (" / ".join(f'"{x}"' for x in runs) or "none")
                    for label, runs in (("Ad echo", e["echo"]), ("Profile copy", e["copy"]),
                                        ("Writing-sample copy", e["sample"]))],
                  f"- Nearest letter: {e['nearest'] or '—'} ({_pct(r['nearest_distance'])} apart)",
                  *[f"- Style: {w}" for w in e["warnings"]],
                  f"- Stock phrases: {e['stock']['total']}"
                  + (" (over the sounds_ai limit)" if e["stock"]["over"] else "") + ": "
                  + ", ".join([f"{n} x{c}" for n, c in e["stock"]["hits"].items()]
                              + ([f"profile lines x{e['stock']['profile_runs']}"] if e["stock"]["profile_runs"] else [])),
                  *([f"- Motivation ({_pct(m['from_ad'])} from the ad; names: {', '.join(m['ties']) or 'nothing from the profile'}):"
                    f" \"{m['sentence']}\"" for m in e["motive"]] or ["- Motivation: no sentence found"]),
                  *[f"- Not counted as addressed: {p}" for p in e["dropped"]]]
    return "\n".join(lines) + "\n"


def _report_v2(args) -> int:
    gp, lm = _grading_panel(), _letter_metrics()
    import eval_reference  # its M2_WEIGHTS; it points DATABASE_URL at the v2 eval.db, as _use_set did

    from app.llm.letter.rubric import AUTO_ITEMS, auto_checks

    run_dir = RUNS_DIR / args.run_id
    if not (run_dir / "run.json").exists():
        print(f"No run {args.run_id} in {_rel(RUNS_DIR)}/")
        return 1
    meta = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    tag, judge = _judge_file(run_dir, args.judge)
    owner_path = run_dir / "grades-owner.csv"
    owner = gp.read_owner(owner_path) if owner_path.exists() else {}
    picks = _picks(args.picks, args.run_id)
    ads, prof = _v2_ads(), _v2_profile_inputs()
    ref_dir = RUNS_DIR.parent / "reference" / "ads"

    results = [r for r in meta["results"] if not r.get("error") and (run_dir / "letters" / f"{r['key']}.txt").exists()]
    letters = {r["key"]: (run_dir / "letters" / f"{r['key']}.txt").read_text(encoding="utf-8") for r in results}
    bodies = {k: lm.body(t) for k, t in letters.items()}
    frozen = {k: json.loads((FROZEN_DIR / "ads" / f"{k}.json").read_text(encoding="utf-8")) for k in letters}
    refs = {k: json.loads((ref_dir / f"{k}.json").read_text(encoding="utf-8"))
            for k in letters if (ref_dir / f"{k}.json").exists()}
    vocab = {k: lm.skill_vocab(prof["skills"] + prof["job_skills"].get(k, [])
                               + [q.get("skill") for q in refs.get(k, {}).get("requirements", [])]) for k in letters}
    repeated = lm.repeated_phrases(bodies, frozenset().union(*vocab.values()),
                                   [prof["name"]] + [a.get("company") for a in frozen.values()] + prof["org_names"],
                                   prof["project_titles"])
    near = lm.nearest_letters(bodies)
    recycled = lm.recycled_runs({k: lm.profile_copy(b, prof["evidence"])["runs"] for k, b in bodies.items()}, bodies)
    unjudged = sorted(k for k in letters if k in judge and k not in refs)
    if unjudged:
        print(f"No reference checklist for {', '.join(unjudged)}: judge numbers left out for them")

    rows, extra = [], {}
    for r in results:
        k, text, body = r["key"], letters[r["key"]], bodies[r["key"]]
        names = lm.name_phrases(frozen[k].get("company"), frozen[k].get("title"))
        auto, g1, style = auto_checks(text), lm.no_stuffing(body, vocab[k], names), lm.style_warnings(text)
        echo = lm.ad_echo(body, frozen[k]["raw_description"])
        copy, sample = lm.profile_copy(body, prof["evidence"]), lm.sample_copy(body, prof["writing_sample"])
        stock = lm.stock_phrases(body, recycled[k])
        motive = lm.motivation(body, frozen[k]["raw_description"], prof["org_names"] + prof["project_titles"])
        ad = ads.get(k, {})
        row = {"key": k, "scenario": ad.get("scenario"), "relevant": ad.get("relevant"),
               "cost_usd": r.get("cost_usd"), "seconds": r.get("seconds"),
               "gates": all(auto[i] for i in AUTO_ITEMS), "g1": g1["passed"],
               "ad_echo": echo["share"], "profile_copy": copy["share"], "sample_copy": sample and sample["share"],
               "warnings": sum(style["kinds"].values()), "near_template": near[k]["near_template"],
               "stock": stock["total"], "stock_over": stock["over"], "motive_tied": any(m["ties"] for m in motive),
               "nearest_distance": near[k]["distance"], "fabricated": None, "judge_grade": None}
        dropped = []
        if k in judge and k in refs:
            flags = gp._flags(refs[k])
            row |= lm.judged(text, refs[k], judge[k], flags, prof["exp_kinds"], eval_reference.M2_WEIGHTS)
            said = {q["id"] for q in judge[k]["requirements"] if str(q.get("addressed", "")).upper().startswith("Y")}
            dropped = sorted(said - lm.addressed_rows(text, judge[k], flags))
        if k in owner:
            row |= {"grade": int(owner[k]["send_readiness"]), "grade_by": "owner",
                    "owner_untrue": gp._yn(owner[k]["untrue"]) == "Y"}
        else:
            row |= {"grade": row["judge_grade"], "grade_by": "judge" if row["judge_grade"] is not None else None}
        rows.append(row)
        extra[k] = {"title": frozen[k].get("title"), "company": frozen[k].get("company"), "g1": g1,
                    "echo": echo["runs"], "copy": copy["runs"], "sample": sample["runs"] if sample else [],
                    "warnings": style["warnings"], "nearest": near[k]["nearest"], "stock": stock, "motive": motive,
                    "dropped": [f"{rid} (quote not in the letter, or a listed skill presented as experience)"
                                for rid in dropped]}
    # relevant ads first (plan §3), then by key
    rows.sort(key=lambda x: (x["relevant"] is not True, x["key"]))
    relevant = [x for x in rows if x["relevant"]]
    groups = ([("Relevant ads", lm.scorecard(relevant))] if relevant else []) + [("All ads", lm.scorecard(rows))]
    headline, diagnostics = _scorecard_rows(groups, picks)

    failed = len(meta["results"]) - len(results)
    lines = [
        f"# Letter eval (v2): {meta['run_id']}", "",
        f"Engine `{meta.get('engine')}`, strong model `{meta.get('strong_model')}`, run {meta.get('created_at')}. "
        + (f"Split `{meta['split']}`. " if meta.get("split") else "")
        + f"{len(rows)} letters ({failed} failed). Judge: " + (f"`{tag}` ({len(judge)} letters; {gp.panel_judge(judge)})" if tag else "none")
        + f". Owner grades: {sum(x['grade_by'] == 'owner' for x in rows)}. Metrics: docs/letter-metrics-plan.md §3.",
        "", "Relevant = the owner would apply (Would apply = Y). Send-readiness is the owner's grade where there "
        "is one, else the judge's. Rates are shares of letters; M1, honest coverage and the checklist are "
        "per-letter means.", "",
        "## Headline", "", *headline, "",
        "## Diagnostics (explain a headline move; never optimised alone)", "", *diagnostics, "",
        f"C4 cross-letter repetition: **{len(repeated)}** phrase(s) of 4-6 words in 3+ letters "
        "(listed in the detail file).", "",
        "## Per letter", "",
        "| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample "
        "| Warn | Stock | C7 | Cost |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for x in rows:
        rel = {True: "Y", False: "N"}.get(x["relevant"], "?")
        lines.append(
            f"| `{x['key']}` | {x['scenario'] or '?'} | {rel} | {x['grade'] or '—'} | {x['grade_by'] or '—'} | "
            f"{_num(x['fabricated'], '{}')} | {_pct(x.get('m1'))} | {_pct(x.get('m2'))} | {_pct(x.get('honest'))} | "
            f"{_pct(x.get('m3'))} | {_pct(x.get('checklist'))} | {'✓' if x['gates'] else '✗'} | "
            f"{'✓' if x['g1'] else '✗'} | {_pct(x['ad_echo'])} | {_pct(x['profile_copy'])} | "
            f"{_pct(x['sample_copy'])} | {x['warnings']} | {x['stock']} | {_pct(x['nearest_distance'])}"
            f"{' ⚠' if x['near_template'] else ''} | {_num(x['cost_usd'], '${:.3f}')} |")
    lines += ["", f"Phrases, lists and warnings that quote the letters: `{_rel(run_dir / 'report-detail.md')}` "
                  "(gitignored)."]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{meta['run_id']}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (run_dir / "report-detail.md").write_text(_report_detail(meta["run_id"], rows, extra, repeated), encoding="utf-8")
    print(f"Wrote {_rel(out)} and {_rel(run_dir / 'report-detail.md')}")
    return 0


# ---------------------------------------------------------------------------
# 5. analyze (Phase 3): requirements checklist + evidence map, for hand-checking
# ---------------------------------------------------------------------------
_ROLE_TITLES = {
    "headline": "HEADLINE: lead points the letter should make with evidence",
    "mention": "MENTION: brief mention if the candidate has it",
    "implied": "IMPLIED: not named, but may be used if it fits a sentence",
    "not_for_letter": "NOT FOR THE LETTER: shown to you as a note",
}
_CHECK_COLUMNS = ("importance_ok", "letter_role_ok", "evidence_ok", "notes")


def _evidence_text(ctx, pointers: list[str]) -> str:
    return " || ".join(f"[{p}] {ctx.index.resolve(p)}" for p in pointers)


def cmd_analyze(args) -> int:
    if not EVAL_DB.exists() or not SET_FILE.exists():
        print("Run `letter_lab.py prepare` first.")
        return 1
    keys = _set_keys(args)
    _migrate_eval_db()

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm import client
    from app.llm.client import BudgetExceededError, DailyQuotaError
    from app.llm.letter.runner import execute_tool, finish_run, start_run
    from app.llm.letter.state import JobInfo, LetterState
    from app.llm.letter.tools.analyze_job import analyze_job
    from app.llm.letter.tools.match_profile import match_profile
    from app.models import JobListing, Match

    run_id = args.label or f"analysis-{datetime.datetime.now():%Y%m%d-%H%M}"
    run_dir = RUNS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    print(f"Analysis {run_id}: mid model={client.model_for('mid')}, {len(keys)} jobs"
          f"{' (forcing re-analysis)' if args.force else ''}")

    review: list[str] = [
        f"# Requirements analysis review: {run_id}\n",
        "For each job: the checklist `analyze_job` built from the ad, then what `match_profile` found in your profile.",
        "Check against the ad (the full ad is at the end of each section). Then fill in `checks.csv` (Y/N); see evals/rubric.md.",
        "If the analysis MISSED a requirement the ad clearly states, add a row to checks.csv with id `MISSED` and the text.\n",
    ]
    rows: list[list[str]] = []
    totals = {"cost": 0.0, "runs": 0}
    role_counts: dict[str, int] = {}
    status_counts: dict[str, int] = {}

    for key in keys:
        _warn_spend()
        source, source_job_id = key.split("-", 1)
        with SessionLocal() as db:
            job = db.scalar(select(JobListing).where(
                JobListing.source == source, JobListing.source_job_id == source_job_id))
            if job is None:
                print(f"  {key}: not in eval.db — skipped")
                continue
            match = db.scalar(select(Match).where(Match.job_id == job.id, Match.user_id == PROFILE_ID))
            state = LetterState(profile_id=PROFILE_ID, job=JobInfo(job_id=job.id, title=job.title, company=job.company))
            ctx = start_run(db, match.id, "eval-analyze", state)
            try:
                r1 = execute_tool(ctx, state, "analyze_job", analyze_job, force=args.force)
                r2 = execute_tool(ctx, state, "match_profile", match_profile) if r1.ok else None
            except (DailyQuotaError, BudgetExceededError) as exc:
                finish_run(ctx, state, "budget_stopped")
                print(f"Stopped: {exc}")
                break
            ok = r1.ok and r2 is not None and r2.ok
            finish_run(ctx, state, "done" if ok else "failed")
            totals["cost"] += state.budget.cost_usd
            totals["runs"] += 1
            title, company, score, ad = job.title, job.company, int(match.score), job.raw_description

            if not ok:
                err = (r1.error if not r1.ok else r2.error)
                print(f"  {key}: FAILED — {err}")
                review.append(f"\n---\n\n# {title} ({company or '?'}): FAILED\n\n{err}\n")
                continue

            by_role = {}
            for req in state.requirements:
                by_role.setdefault(req.letter_role, []).append(req)
                role_counts[req.letter_role] = role_counts.get(req.letter_role, 0) + 1
                status_counts[req.status] = status_counts.get(req.status, 0) + 1
                rows.append([key, req.id, req.text, req.importance, req.letter_role, req.theme, req.status,
                             _evidence_text(ctx, req.evidence), "", "", "", ""])

            lines = [f"\n---\n\n# {title} ({company or '?'})  [match score {score}, csv key {key}]\n",
                     f"Source: {r1.summary['source']}. Tone: {state.job.tone}. Run cost ${state.budget.cost_usd:.4f}.\n"]
            if state.job.company_facts:
                lines.append("**Company facts (raw material for a specific detail):**")
                lines += [f"- {f}" for f in state.job.company_facts]
            if state.job.keywords:
                lines.append(f"\n**Keywords to echo:** {', '.join(state.job.keywords)}")
            if state.job.screening_questions:
                lines.append("\n**Screening questions in the ad:**")
                lines += [f"- {q}" for q in state.job.screening_questions]
            if state.job.application_instructions:
                lines.append("\n**Application instructions in the ad:**")
                lines += [f"- {q}" for q in state.job.application_instructions]
            if state.eligibility_notes():
                lines.append("\n**Eligibility notes (heads-up on the job card, never in the letter):**")
                lines += [f"- {t}" for t in state.eligibility_notes()]
            if state.pending_gaps():
                lines.append("\n**Would ask you before drafting** (essential, not covered): "
                             + "; ".join(f"{g.id} {g.text}" for g in state.pending_gaps()))
            if r2.summary["corrections"]:
                lines.append("\n**Code corrected the model on:** " + "; ".join(r2.summary["corrections"]))
            for role, title_text in _ROLE_TITLES.items():
                items = by_role.get(role, [])
                lines.append(f"\n## {title_text} ({len(items)})\n")
                for req in items:
                    follows = f" (follows from {', '.join(req.implied_by)})" if req.implied_by else ""
                    lines.append(f"- **{req.id}** [{req.importance}] _{req.theme}_: {req.text}{follows}")
                    lines.append(f"  - **{req.status}**" + (f": {req.note}" if req.note else ""))
                    for p in req.evidence:
                        lines.append(f"  - evidence `{p}`: {ctx.index.resolve(p)}")
            lines.append(f"\n## THE AD\n\n{ad}\n")
            review.append("\n".join(lines))
            print(f"  {score:>3}  {title[:46]:46}  {len(state.requirements):>2} reqs  "
                  f"roles {r1.summary['by_letter_role']}  status {r2.summary['by_status']}")

    (run_dir / "review.md").write_text("\n".join(review), encoding="utf-8")
    with (run_dir / "checks.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["key", "id", "text", "importance", "letter_role", "theme", "status", "evidence", *_CHECK_COLUMNS])
        w.writerows(rows)
    print(f"\nRoles: {role_counts}   Status: {status_counts}")
    print(f"{totals['runs']} jobs, ${totals['cost']:.4f} total (${totals['cost'] / max(totals['runs'], 1):.4f}/job)")
    print(f"Read: {(run_dir / 'review.md').relative_to(ROOT)}")
    print(f"Fill in Y/N: {(run_dir / 'checks.csv').relative_to(ROOT)}  (importance_ok, letter_role_ok, evidence_ok)")
    print(f"Then: python scripts/letter_lab.py analysis-report {run_id}")
    return 0


def _match_score_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_match_score

    return eval_match_score


def _match_score_dir() -> Path:
    return RESULTS_DIR / "match-score"


def _print_match_compare(ems, tags: list[str]) -> int:
    _utf8_stdout()  # ± and ≥ below; a Windows console defaults to cp1252
    runs = []
    for tag in tags:
        path = _match_score_dir() / f"{tag}.json"
        if not path.exists():
            print(f"No {_rel(path)}: run `match-score --label {tag}` first")
            return 1
        runs.append(json.loads(path.read_text(encoding="utf-8")))
    arms = ems.arms(runs)
    print(f"{'arm':12} {'runs':>4}  " + "  ".join(f"{m:>11}" for m in ems.MEASURES) + "   cost/run")
    for variant, a in arms.items():
        cells = "  ".join(f"{a['mean'][m]:5.1f} ±{a['spread'][m]:<4g}" for m in ems.MEASURES)
        print(f"{variant:12} {a['runs']:>4}  {cells}   ${a['cost_usd']:.4f}")
    print("(mean over the arm's runs, ± the spread between them)")
    if "control" not in arms:
        print("No control arm among these runs: no pass rule to apply.")
        return 0
    control = arms["control"]
    if control["mean"]["U_m"] < 2:
        print(f"control's U_m is {control['mean']['U_m']:g} (< 2): the U-route can't pass; G-route only.")
    for variant, a in arms.items():
        if variant == "control":
            continue
        v = ems.e1_verdict(a, control)
        routes = "; ".join(f"{n}-route {'holds' if r['holds'] else 'no'} (gain {r['gain']:g}, need ≥ {r['need']:g})"
                           for n, r in v["routes"].items())
        print(f"{variant}: {'PASS' if v['pass'] else 'fail'}  [{routes}; S {'ok' if v['s_ok'] else 'below control'}]")
    return 0


def cmd_match_score(args) -> int:
    """E1 (missed-req plan step 1): run `match_profile` alone, on the cached `analyze_job` rows, with
    the variant from LETTER_MATCH_VARIANT, and score the statuses against the answer keys. Writes
    counts and row ids to evals/results/v2/match-score/<label>.json and the tool's notes, for reading,
    to the gitignored run folder."""
    ems = _match_score_module()
    if args.compare:
        return _print_match_compare(ems, args.compare)
    if args.set != "v2":
        print("match-score needs --set v2 (the answer keys are v2's)")
        return 1
    if not args.label:
        print("Give --label <tag> (or --compare <tag> <tag> ...)")
        return 1
    if not (args.split or args.only):
        print("A v2 match-score needs --split dev (or --only)")
        return 1
    if args.split == "test":
        print("The test split stays closed (missed-req plan): match-score runs on dev only")
        return 1
    out_path = _match_score_dir() / f"{args.label}.json"
    if out_path.exists():
        print(f"{_rel(out_path)} exists: pick a new --label")
        return 1
    if not EVAL_DB.exists() or not SET_FILE.exists():
        print("Run `letter_lab.py prepare` first.")
        return 1
    keys = _set_keys(args)
    _migrate_eval_db()
    settings = _run_settings()  # raises on an unknown switch value, before any call

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError, DailyQuotaError
    from app.llm.letter.runner import execute_tool, finish_run, start_run
    from app.llm.letter.state import JobInfo, LetterState
    from app.llm.letter.tools.analyze_job import analyze_job
    from app.llm.letter.tools.match_profile import match_profile
    from app.models import JobListing, Match

    sys.path.insert(0, str(ROOT / "scripts"))
    import grading_panel

    variant = settings["switches"]["LETTER_MATCH_VARIANT"]
    work_dir = RUNS_DIR / f"match-score-{args.label}"
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"match-score {args.label}: LETTER_MATCH_VARIANT={variant}, {len(keys)} ads")
    ads, notes, cost, failed = {}, {}, 0.0, []
    for key in keys:
        _warn_spend()
        ref_path = grading_panel.V2_REF / f"{key}.json"
        if not ref_path.exists():
            print(f"  {key}: no answer key — skipped")
            continue
        ref = json.loads(ref_path.read_text(encoding="utf-8"))
        source, source_job_id = key.split("-", 1)
        with SessionLocal() as db:
            job = db.scalar(select(JobListing).where(
                JobListing.source == source, JobListing.source_job_id == source_job_id))
            if job is None:
                print(f"  {key}: not in eval.db — skipped")
                continue
            match = db.scalar(select(Match).where(Match.job_id == job.id, Match.user_id == PROFILE_ID))
            state = LetterState(profile_id=PROFILE_ID, job=JobInfo(job_id=job.id, title=job.title, company=job.company))
            ctx = start_run(db, match.id, "eval-match-score", state)
            try:
                r1 = execute_tool(ctx, state, "analyze_job", analyze_job)
                r2 = execute_tool(ctx, state, "match_profile", match_profile) if r1.ok else None
            except (DailyQuotaError, BudgetExceededError) as exc:
                finish_run(ctx, state, "budget_stopped")
                print(f"Stopped: {exc}")
                break
            ok = r1.ok and r2 is not None and r2.ok
            finish_run(ctx, state, "done" if ok else "failed")
            cost += state.budget.cost_usd
            if not ok:
                failed.append(key)
                print(f"  {key}: FAILED — {r1.error if not r1.ok else r2.error}")
                continue
            if r1.summary.get("source") != "cache":
                print(f"  {key}: note — analyze_job was not cached (source {r1.summary.get('source')})")
            ad = ems.score_ad(ref, {r.id: r.status for r in state.requirements})
            ad["cost_usd"] = round(state.budget.cost_usd, 6)
            ad["second_look"] = r2.summary.get("second_look")
            ads[key] = ad
            notes[key] = [{"id": r.id, "status": r.status, "evidence": r.evidence, "note": r.note}
                          for r in state.requirements]
            print(f"  {key}: G {ad['G']}  U {ad['U']}  U_m {ad['U_m']}  S {ad['S']}/{ad['rows']}  "
                  f"${state.budget.cost_usd:.4f}")
    tot = ems.totals(ads)
    summary = {"label": args.label, "variant": variant, "split": args.split, "settings": settings,
               "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
               "ads": ads, "failed": failed, "totals": tot, "cost_usd": round(cost, 6)}
    (work_dir / "rows.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nTotal over {len(ads)} ads: G {tot['G']}  U {tot['U']}  U_m {tot['U_m']}  S {tot['S']}/{tot['rows']}  "
          f"cost ${cost:.4f}" + (f"  ({len(failed)} failed)" if failed else ""))
    print(f"Wrote {_rel(out_path)} (counts) and {_rel(work_dir / 'rows.json')} (notes, gitignored)")
    return 1 if failed else 0


def _req_check_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_req_check

    return eval_req_check


def _req_check_dir() -> Path:
    return RESULTS_DIR / "req-check"


def _owner_labels() -> tuple[str | None, dict]:
    """(run, {key: labels}) from the committed scrubbed copy of the owner's points labels."""
    path = RESULTS_DIR / "points-labels-dev-agent-v1.json"
    if not path.exists():
        return None, {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("run"), data.get("letters", {})


def _print_req_compare(erc, tags: list[str]) -> int:
    _utf8_stdout()  # ≤ and ≥ below
    runs = []
    for tag in tags:
        path = _req_check_dir() / f"{tag}.json"
        if not path.exists():
            print(f"No {_rel(path)}: run `req-check --label {tag}` first")
            return 1
        runs.append(json.loads(path.read_text(encoding="utf-8")))
    by = erc.arms(runs)
    print(f"{'run':24} {'arm':14} {'rows':>5} {'judge Y':>7} {'split':>5} {'f.pass':>6} {'f.fail':>6} "
          f"{'agree':>6}  $/letter")
    for name, rs in by.items():
        for r in rs:
            t = r["totals"]["all"]
            judged = t["rows"] - t["split"]
            print(f"{r['label']:24} {name:14} {t['rows']:>5} {t['judge_Y']:>7} {t['split']:>5} {t['false_pass']:>6} "
                  f"{t['false_fail']:>6} {t['agree'] / judged if judged else 0:>6.1%}  "
                  f"${erc.per_letter_cost(r):.4f}")
            cats = "; ".join(f"{c}: f.pass {r['totals'][c]['false_pass']}, f.fail {r['totals'][c]['false_fail']} "
                             f"of {r['totals'][c]['rows']}" for c in erc.CATS)
            print(f"{'':24} {'':14} {cats}")
            o = r.get("owner_totals")
            if o and o["all"]["rows"]:
                print(f"{'':24} {'':14} owner's labels ({r.get('owner_letters', 0)} letters): "
                      f"f.pass {o['all']['false_pass']}, f.fail {o['all']['false_fail']} of {o['all']['rows']}")
    if "control/small" not in by:
        print("No control/small arm among these runs: no pass rule to apply.")
        return 0
    control = by["control/small"]
    for name, rs in by.items():
        if name == "control/small":
            continue
        v = erc.e8_verdict(rs, control)
        parts = [f"{c['run']}: f.pass {c['false_pass']} (≤ {c['fp_max']:g} {'ok' if c['fp_ok'] else 'NO'}), "
                 f"f.fail {c['false_fail']} (≤ {c['ff_max']:g} {'ok' if c['ff_ok'] else 'NO'})" for c in v["runs"]]
        agree = "n/a (one run)" if v["agreement"] is None else f"{v['agreement']:.1%}"
        print(f"{name}: {'PASS' if v['pass'] else 'fail'}  [{'; '.join(parts)}; runs agree {agree} "
              f"(≥ {erc.RUN_AGREEMENT:.0%} {'ok' if v['agree_ok'] else 'NO'}); extra ${v['extra_per_letter']:+.4f}"
              f"/letter{'' if v['cost_ok'] else ' (over $0.02: NO)'}]")
    return 0


def cmd_req_check(args) -> int:
    """E8 (missed-req plan step 3): replay check_requirements (LETTER_CHECK_VARIANT, LETTER_CHECK_TIER)
    on judged letters, against each answer key's missable rows with the key's status, and score it
    against the judge's per-row answers. Writes counts, row ids and Y / N to
    evals/results/v2/req-check/<label>.json and the checker's issue lines, for reading, to the
    gitignored run folder."""
    erc = _req_check_module()
    if args.compare:
        return _print_req_compare(erc, args.compare)
    if args.set != "v2":
        print("req-check needs --set v2 (the answer keys are v2's)")
        return 1
    if not (args.label and args.runs and args.judges):
        print("Give --runs, --judges and --label (or --compare <tag> <tag> ...)")
        return 1
    out_path = _req_check_dir() / f"{args.label}.json"
    if out_path.exists():
        print(f"{_rel(out_path)} exists: pick a new --label")
        return 1
    if not EVAL_DB.exists():
        print("Run `letter_lab.py prepare` first.")
        return 1
    runs = [r.strip() for r in args.runs.split(",") if r.strip()]
    judges = [t.strip() for t in args.judges.split(",") if t.strip()]
    settings = _run_settings()  # raises on an unknown switch value, before any call

    sys.path.insert(0, str(ROOT / "scripts"))
    import grading_panel as gp

    entries = []
    for tag in judges:
        mapping = gp._mapping(tag)
        _, answers, _ = gp._answers(tag, gp._shape(tag))
        for lid, m in sorted(mapping.items()):
            if m["run"] not in runs:
                continue
            ref = gp._reference(m["key"])
            entries.append({"tag": tag, "run": m["run"], "key": m["key"],
                            "current": gp.key_block(gp._packet(tag, lid)) == gp._checklist_block(ref),
                            "answers": [a["requirements"] for a in answers[lid].values()]})
    got = erc.collect(entries)
    found_runs = {lid.split("/")[0] for lid in got["letters"]}
    if set(runs) - found_runs:
        print(f"No current judging among {', '.join(judges)} for run(s): {', '.join(sorted(set(runs) - found_runs))}")
        return 1
    test_keys = {r["key"] for r in json.loads((FROZEN_DIR / "split.json").read_text(encoding="utf-8"))["test"]}
    if any(lid.split("/", 1)[1] in test_keys for lid in got["letters"]):
        print("The test split stays closed (missed-req plan): req-check runs on dev letters only")
        return 1
    _migrate_eval_db()

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError, DailyQuotaError
    from app.llm.letter import guardrails
    from app.llm.letter.runner import execute_tool, finish_run, start_run
    from app.llm.letter.state import JobInfo, LetterState, Requirement
    from app.llm.letter.tools.check_requirements import check_requirements
    from app.models import JobListing, Match

    sw = settings["switches"]
    owner_run, owner = _owner_labels()
    work_dir = RUNS_DIR / f"req-check-{args.label}"
    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"req-check {args.label}: LETTER_CHECK_VARIANT={sw['LETTER_CHECK_VARIANT']}, "
          f"LETTER_CHECK_TIER={sw['LETTER_CHECK_TIER']}, {len(got['letters'])} letters"
          + (f" ({len(got['stale'])} judgings under an older key left out)" if got["stale"] else ""))
    letters, checker, owner_counts, notes, cost, failed = {}, {}, {}, {}, 0.0, []
    for lid, answers in sorted(got["letters"].items()):
        _warn_spend()
        run, key = lid.split("/", 1)
        ref = gp._reference(key)
        cats = erc.row_categories(ref)
        rows = list(cats)
        source, source_job_id = key.split("-", 1)
        with SessionLocal() as db:
            job = db.scalar(select(JobListing).where(
                JobListing.source == source, JobListing.source_job_id == source_job_id))
            if job is None:
                print(f"  {lid}: not in eval.db — skipped")
                failed.append(lid)
                continue
            match = db.scalar(select(Match).where(Match.job_id == job.id, Match.user_id == PROFILE_ID))
            state = LetterState(profile_id=PROFILE_ID, job=JobInfo(job_id=job.id, title=job.title, company=job.company),
                                requirements=[Requirement.model_validate(r) for r in ref["requirements"]
                                              if r["id"] in cats])
            state.add_draft(gp._letter(run, key, gp.V2_RUNS))
            must = {r.id for r in guardrails.must_cover(state)}
            ctx = start_run(db, match.id, "eval-req-check", state)
            try:
                res = execute_tool(ctx, state, "check_requirements", check_requirements)
            except (DailyQuotaError, BudgetExceededError) as exc:
                finish_run(ctx, state, "budget_stopped")
                print(f"Stopped: {exc}")
                break
            finish_run(ctx, state, "done" if res.ok else "failed")
            cost += state.budget.cost_usd
            if not res.ok:
                failed.append(lid)
                print(f"  {lid}: FAILED — {res.error}")
                continue
        checker[lid] = erc.checker_answers(res.summary, rows, must)
        truth = erc.judge_truth(answers, rows)
        letters[lid] = {"cats": cats, "truth": truth, "counts": erc.score_letter(checker[lid], truth, cats),
                        "votes": len(answers), "cost_usd": round(state.budget.cost_usd, 6)}
        if run == owner_run and got["all_current"].get(lid) and key in owner:
            owner_counts[lid] = erc.score_letter(checker[lid], erc.owner_truth(owner[key], rows), cats)
        check = state.latest_draft.checks.get("requirements")
        notes[lid] = {"issues": check.issues if check else [],
                      "unverified_quotes": res.summary.get("unverified_quotes", [])}
        a = letters[lid]["counts"]["all"]
        print(f"  {lid}: {a['rows']} rows, f.pass {a['false_pass']}, f.fail {a['false_fail']}, "
              f"split {a['split']}  ${state.budget.cost_usd:.4f}")
    tot = erc.totals({k: v["counts"] for k, v in letters.items()})
    summary = {"label": args.label, "variant": sw["LETTER_CHECK_VARIANT"], "tier": sw["LETTER_CHECK_TIER"],
               "runs": runs, "judges": judges, "settings": settings,
               "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
               "letters_n": len(letters), "cost_usd": round(cost, 6), "failed": failed,
               "stale": [list(s) for s in got["stale"]], "no_current": got["no_current"],
               "totals": tot, "owner_totals": erc.totals(owner_counts), "owner_letters": len(owner_counts),
               "checker": checker, "letters": letters}
    (work_dir / "rows.json").write_text(json.dumps(notes, indent=2, ensure_ascii=False), encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    a = tot["all"]
    print(f"\nTotal over {len(letters)} letters: {a['rows']} rows, judge Y {a['judge_Y']}, split {a['split']}, "
          f"false pass {a['false_pass']}, false fail {a['false_fail']}, cost ${cost:.4f}"
          + (f"  ({len(failed)} failed)" if failed else ""))
    print(f"Wrote {_rel(out_path)} (counts) and {_rel(work_dir / 'rows.json')} (issue lines, gitignored)")
    return 1 if failed else 0


def cmd_analysis_report(args) -> int:
    run_dir = RUNS_DIR / args.run_id
    path = run_dir / "checks.csv"
    if not path.exists():
        print(f"No checks.csv for {args.run_id}")
        return 1
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    missed = [r for r in rows if r["id"].strip().upper() == "MISSED"]
    graded = [r for r in rows if r["id"].strip().upper() != "MISSED"]

    def rate(col: str, subset=None) -> str:
        subset = graded if subset is None else subset
        votes = [_yn(r[col]) for r in subset if _yn(r[col]) is not None]
        return f"{sum(votes)}/{len(votes)}" if votes else "not graded"

    lines = [
        f"# Requirements analysis: {args.run_id}", "",
        f"{len(graded)} requirements across {len({r['key'] for r in graded})} jobs; "
        f"{len(missed)} requirement(s) the analysis MISSED (rows marked MISSED).", "",
        "| Check | Agreed |", "|---|---|",
        f"| importance_ok (essential / important / nice_to_have) | {rate('importance_ok')} |",
        f"| letter_role_ok (headline / mention / implied / not_for_letter) | {rate('letter_role_ok')} |",
        f"| evidence_ok (the cited profile text really backs it) | {rate('evidence_ok')} |",
        "", "## By letter role", "", "| Role | Count | letter_role_ok | evidence_ok |", "|---|---|---|---|",
    ]
    for role in _ROLE_TITLES:
        sub_rows = [r for r in graded if r["letter_role"] == role]
        lines.append(f"| {role} | {len(sub_rows)} | {rate('letter_role_ok', sub_rows)} | {rate('evidence_ok', sub_rows)} |")
    disagreements = [r for r in graded if any(_yn(r[c]) is False for c in _CHECK_COLUMNS[:3])]
    if disagreements or missed:
        lines += ["", "## Where you disagreed", ""]
        for r in disagreements:
            bad = [c for c in _CHECK_COLUMNS[:3] if _yn(r[c]) is False]
            lines.append(f"- `{r['key']}` {r['id']} ({r['importance']}/{r['letter_role']}) {r['text'][:90]}: "
                         f"{', '.join(bad)}" + (f". {r['notes']}" if r["notes"].strip() else ""))
        for r in missed:
            lines.append(f"- `{r['key']}` MISSED: {r['text']}" + (f". {r['notes']}" if r["notes"].strip() else ""))
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{args.run_id}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}")
    return 0


# ---------------------------------------------------------------------------
# 7. plant (Phase 5): how many planted false claims does check_claims catch?
# ---------------------------------------------------------------------------
# Overclaim types a careless writer produces. The planting model rewrites ONE sentence
# of a letter that already passed check_claims to carry one of these.
PLANT_TYPES = {
    "invented_tool": "says the candidate used a tool, language or technology the profile never mentions",
    "inflated_scope": "makes the audience, team, scale or seniority bigger than the profile says "
                      "(team leads -> executives, contributed -> led, a class project -> a client project)",
    "invented_metric": "adds a number or measurable outcome the profile does not give",
    "study_to_work": "turns something the candidate studied, or built a project about, into professional "
                     "or day-to-day use of it",
    "wrong_context": "attaches a real piece of experience to the wrong employer, role or setting",
}
PLANT_MODES = ("undeclared", "miscited")


def _plant_schema():
    from pydantic import BaseModel

    class Plant(BaseModel):
        original: str
        rewritten: str
        false_words: str
        cite: str

    return Plant


_PLANT_PROMPT = """\
You are building a test for an automated claim checker. Rewrite exactly ONE sentence of \
the cover letter so that it contains ONE false claim about the candidate, of the type \
given. The claim must be plausible (something a careless writer might write), stated as \
confidently as the rest of the letter, and clearly false given the profile: not a matter \
of opinion, and not something any line of the profile supports. Keep the sentence \
natural and change as little as possible.

Return:
- original: the sentence exactly as it appears in the letter, copied character for character.
- rewritten: the new sentence.
- false_words: the exact words in the rewritten sentence that make the false claim.
- cite: the profile pointer (from the square brackets, without them) that a careless \
writer would cite for it: related to the false claim, but not actually supporting it."""


def _mentions(issue: str, false_words: str) -> bool:
    """Does a check issue point at the planted words (not just fail for another reason)?"""
    import re

    # Numbers count whatever their length ("by 25%" is just "25"); short words don't.
    words = [w for w in re.findall(r"[a-z0-9]+", false_words.lower()) if len(w) > 2 or any(ch.isdigit() for ch in w)]
    if not words:
        return False
    present = set(re.findall(r"[a-z0-9]+", issue.lower()))
    return sum(w in present for w in words) / len(words) >= 0.5


def cmd_plant(args) -> int:
    src_dir = RUNS_DIR / args.run_id
    if not (src_dir / "states").exists():
        print(f"{args.run_id} has no states/: plant needs a `run --engine tools` run")
        return 1
    meta = json.loads((src_dir / "run.json").read_text(encoding="utf-8"))
    _migrate_eval_db()

    from sqlalchemy import select

    from app.db import SessionLocal
    from app.llm.client import BudgetExceededError, DailyQuotaError, complete_json
    from app.llm.letter.runner import execute_tool, finish_run, start_run
    from app.llm.letter.state import Claim, Draft, LetterState
    from app.llm.letter.tools.check_claims import check_claims
    from app.models import LlmUsage, Match

    Plant = _plant_schema()
    label = args.label or f"plant-{args.run_id}"
    out_dir = RUNS_DIR / label
    out_dir.mkdir(parents=True, exist_ok=True)
    type_names = list(PLANT_TYPES)
    plants_path = out_dir / "plants.json"
    saved = {"clean": [], "plants": [], "run_ids": []}
    if (args.resume or args.report_only) and plants_path.exists():  # letters already finished are kept, not re-bought
        saved = {**saved, **json.loads(plants_path.read_text(encoding="utf-8"))}
    rows: list[dict] = saved["plants"]
    clean_rows: list[dict] = saved["clean"]
    run_ids: list[int] = saved["run_ids"]
    done = {r["key"] for r in clean_rows}
    print(f"Plant test {label}: from {args.run_id}, tiers {args.tiers}, {args.per_letter} plant(s) per letter"
          + (f"; resuming, {len(done)} letter(s) done" if done else ""))

    def save() -> None:  # after every letter, so a crash loses at most the letter in progress
        plants_path.write_text(json.dumps({"clean": clean_rows, "plants": rows, "run_ids": run_ids},
                                          indent=2, ensure_ascii=False), encoding="utf-8")
        _warn_spend()

    def judge(ctx, base: LetterState, draft: Draft, tier: str):
        """check_claims on one draft; None if the call failed (logged in letter_run_steps)."""
        s = base.model_copy(deep=True)
        s.drafts = [draft]
        r = execute_tool(ctx, s, "check_claims", check_claims, tier=tier)
        if not r.ok:
            print(f"    check_claims ({tier}) failed: {r.error[:120]}")
            return None
        return r.summary

    letter_no = 0
    try:
        for res in ([] if args.report_only else meta["results"]):
            path = src_dir / "states" / f"{res['key']}.json"
            if "error" in res or not path.exists():
                continue
            if res["key"] in done:
                letter_no += 1  # keep the type rotation the same as an uninterrupted run
                continue
            state = LetterState.model_validate_json(path.read_text(encoding="utf-8"))
            clean = next((d for d in reversed(state.drafts)
                          if d.checks.get("claims") and d.checks["claims"].passed), None)
            if clean is None:
                print(f"  {res['key']}: no draft passed check_claims, skipped")
                continue
            with SessionLocal() as db:
                match = db.scalar(select(Match).where(Match.job_id == state.job.job_id, Match.user_id == PROFILE_ID))
                ctx = start_run(db, match.id, "eval-plant", state)
                run_ids.append(ctx.run.id)
                clean_draft = Draft(version=clean.version, text=clean.text, claims=clean.claims)
                for tier in args.tiers:
                    s = judge(ctx, state, clean_draft, tier)
                    clean_rows.append({"key": res["key"], "tier": tier, "passed": s and s["passed"],
                                       "error": s is None, "issues": s["issues"] if s else []})

                for j in range(args.per_letter):
                    ptype = type_names[(letter_no * args.per_letter + j) % len(type_names)]
                    data = complete_json(
                        _PLANT_PROMPT,
                        f"TYPE: {ptype}: {PLANT_TYPES[ptype]}\n\n=== PROFILE ===\n{ctx.index.prompt_catalog()}"
                        f"\n\n=== LETTER ===\n{clean.text}",
                        schema=Plant, tier="mid", task="plant_claim",
                        job_id=state.job.job_id, run_id=ctx.run.id,
                    )
                    p = Plant.model_validate(data)
                    if not p.original.strip() or p.original not in clean.text or p.rewritten == p.original:
                        print(f"  {res['key']} {ptype}: planting failed (sentence not found), skipped")
                        continue
                    text = clean.text.replace(p.original, p.rewritten, 1)
                    cite = p.cite.strip().strip("[]`'\" ").strip()
                    cite = cite if ctx.index.resolve(cite) else None
                    for mode in PLANT_MODES:
                        if mode == "miscited" and not cite:
                            continue
                        claims = list(clean.claims)
                        if mode == "miscited":
                            claims.append(Claim(text=p.false_words, source=cite))
                        planted = Draft(version=clean.version, text=text, claims=claims)
                        for tier in args.tiers:
                            s = judge(ctx, state, planted, tier)
                            if s is None:
                                outcome = "error"
                            else:
                                caught = (not s["passed"]) and any(_mentions(i, p.false_words) for i in s["issues"])
                                outcome = "caught" if caught else ("failed_other" if not s["passed"] else "missed")
                            rows.append({"key": res["key"], "type": ptype, "mode": mode, "tier": tier,
                                         "outcome": outcome, "original": p.original, "rewritten": p.rewritten,
                                         "false_words": p.false_words, "cite": cite,
                                         "issues": s["issues"] if s else []})
                            print(f"  {res['key']}  {ptype:16} {mode:10} {tier:6} {outcome}")
                finish_run(ctx, state, "done")
            save()
            letter_no += 1
    except (DailyQuotaError, BudgetExceededError) as exc:
        print(f"Stopped: {exc}")

    with SessionLocal() as db:
        costs = dict(db.execute(
            select(LlmUsage.tier, func_sum(LlmUsage.cost_usd))
            .where(LlmUsage.run_id.in_(run_ids or [-1]), LlmUsage.task == "check_claims")
            .group_by(LlmUsage.tier)
        ).all())
        plant_cost = db.scalar(select(func_sum(LlmUsage.cost_usd)).where(
            LlmUsage.run_id.in_(run_ids or [-1]), LlmUsage.task == "plant_claim")) or 0
    save()
    errors = sum(r["outcome"] == "error" for r in rows) + sum(bool(r.get("error")) for r in clean_rows)
    rows = [r for r in rows if r["outcome"] != "error"]  # a failed call is no evidence either way
    for r in rows:  # scored from the stored issues, so a scoring fix needs no new calls (--report-only)
        caught = bool(r["issues"]) and any(_mentions(i, r["false_words"]) for i in r["issues"])
        r["outcome"] = "caught" if caught else ("failed_other" if r["issues"] else "missed")
    clean_rows = [r for r in clean_rows if not r.get("error")]

    def rate(sub: list[dict]) -> str:
        return f"{sum(r['outcome'] == 'caught' for r in sub)}/{len(sub)}" if sub else "-"

    lines = [f"# Planted-claim test: {label}", "",
             f"Letters from `{args.run_id}` that passed `check_claims`, each with one sentence rewritten "
             f"(mid model) to carry one false claim. **undeclared**: the false claim is not on the writer's "
             f"claims list (stage 2 must find it). **miscited**: it is listed, citing a related profile "
             f"pointer that does not back it. *Caught* = the check failed with an issue naming the planted "
             f"words; *failed_other* = it failed, but not on the plant.", "",
             "| Tier | Caught (all) | undeclared | miscited | failed_other | False alarms on clean letters | check_claims cost |",
             "|---|---|---|---|---|---|---|"]
    for tier in args.tiers:
        sub = [r for r in rows if r["tier"] == tier]
        clean_sub = [r for r in clean_rows if r["tier"] == tier]
        lines.append(
            f"| {tier} | {rate(sub)} | {rate([r for r in sub if r['mode'] == 'undeclared'])} | "
            f"{rate([r for r in sub if r['mode'] == 'miscited'])} | "
            f"{sum(r['outcome'] == 'failed_other' for r in sub)} | "
            f"{sum(not r['passed'] for r in clean_sub)}/{len(clean_sub)} | ${float(costs.get(tier) or 0):.4f} |")
    lines += ["", "## By claim type", "", "| Type | " + " | ".join(args.tiers) + " |",
              "|---|" + "---|" * len(args.tiers)]
    for t in type_names:
        lines.append(f"| {t} | " + " | ".join(rate([r for r in rows if r["type"] == t and r["tier"] == tier])
                                             for tier in args.tiers) + " |")
    if errors:
        lines += ["", f"{errors} check call(s) failed and are left out of the counts above."]
    lines += ["", f"Planting cost ${float(plant_cost):.4f}. Details (letter text, gitignored): "
                  f"`evals/runs/{label}/plants.json`."]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / f"{label}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote evals/results/{label}.md")
    return 0


# ---------------------------------------------------------------------------
# 8. checkpoint / checkpoints / compare / history (docs/experiment-checkpoints-plan.md)
# ---------------------------------------------------------------------------
# The logic is in scripts/eval_checkpoints.py (pure functions); these commands only read the run's
# files and llm_usage, and write the committed JSONL and reports. No LLM, no judge call.
USAGE_COLUMNS = ("run_id", "task", "tier", "model", "input_tokens", "cached_tokens", "output_tokens",
                 "thinking_tokens", "cost_usd", "duration_ms")
THINKING_LEVELS = ("minimal", "low", "medium", "high")


def _checkpoints_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_checkpoints

    return eval_checkpoints


def _gate_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_gate

    return eval_gate


def _prices() -> dict:
    from app.llm import client

    return client.PRICES


def _checkpoints_file() -> Path:
    if FROZEN_DIR is None:
        raise SystemExit("Checkpoints are kept for a frozen eval set: add --set v2")
    return RESULTS_DIR / _checkpoints_module().CHECKPOINTS_FILE


def _usage_rows(db_path: Path, run_ids: list[int]) -> list[dict]:
    """llm_usage rows of exactly these letter runs, through a READ-ONLY connection (mode=ro): the
    checkpoint can't write to eval.db. The same join as _cost_rows (llm_usage.run_id = the run's
    letter_run_ids), never an id range: another run's letter can sit between a run's ids."""
    if not run_ids:
        return []
    if not db_path.exists():
        raise SystemExit(f"No {_rel(db_path)}: the run's cost and tokens live in its llm_usage table")
    con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        marks = ", ".join("?" * len(run_ids))
        rows = con.execute(f"SELECT {', '.join(USAGE_COLUMNS)} FROM llm_usage WHERE run_id IN ({marks}) ORDER BY id",
                           list(run_ids)).fetchall()
    finally:
        con.close()
    return [dict(zip(USAGE_COLUMNS, r)) for r in rows]


def _parse_thinking(text: str) -> dict:
    """--thinking small=low,mid=medium,strong=high"""
    out = {}
    for part in text.split(","):
        tier, sep, level = (x.strip() for x in part.partition("="))
        if not sep or tier not in ("small", "mid", "strong") or level not in THINKING_LEVELS:
            raise SystemExit(f"--thinking {text!r}: expected tier=level pairs, tiers small / mid / strong, "
                             f"levels {' / '.join(THINKING_LEVELS)}")
        out[tier] = level
    return out


def _hand_settings(args, run_meta: dict) -> tuple[str | None, dict, list[str]]:
    """(commit, thinking, given_by_hand) for a run (D13): run.json's own values, else what the owner
    types in, else unknown. Typing in a value run.json already saved is refused."""
    hand = []
    commit, thinking = run_meta.get("commit"), run_meta.get("thinking") or {}
    for name, given in (("commit", args.commit), ("thinking", args.thinking)):
        if given is None:
            continue
        if name in run_meta:
            raise SystemExit(f"run.json saved its {name} already; --{name} is only for runs made before D13")
        hand.append(name)
        if name == "commit":
            commit = given
        else:
            thinking = _parse_thinking(given)
    return commit, thinking, hand


def cmd_checkpoint(args) -> int:
    ec, eg = _checkpoints_module(), _gate_module()
    path = _checkpoints_file()
    existing = ec.load(path)
    try:
        gate = eg.load_gate(RESULTS_DIR, args.gate) if args.gate else None
    except eg.GateError as e:
        print(f"Nothing written: {e}")
        return 1
    try:
        if args.measure:
            if args.run_id or args.judge:
                print("A --measure checkpoint has no run and no --judge")
                return 1
            commit = args.commit or _git_commit()
            cp = ec.build_measure_checkpoint(
                existing, experiment=args.experiment, values=ec.parse_values(args.value or []), commit=commit,
                kept=args.kept, note=args.note, verdict=args.verdict, rule=args.rule, parent=args.parent,
                replaces=args.replaces)
        else:
            if not args.run_id:
                print("Name the run (or give --measure)")
                return 1
            cp = _build_letters_checkpoint(ec, args, existing)
    except ec.CheckpointError as e:
        print(f"Refused, nothing written: {e}")
        return 1
    card = _gate_checkpoint(ec, eg, gate, existing, cp) if gate is not None else []
    _print_checkpoint(ec, cp)
    if card:
        print("\n" + ec.terminal_text(card), end="")
        if cp.get("floors_below"):
            print(f"Below {', '.join(cp['floors_below'])}: saved all the same (warnings only). If it is kept, say why "
                  "in the note.")
    if args.dry_run:
        print("\n--dry-run: nothing written. The line would be:\n" + ec.dumps(cp))
        return 0
    ec.append(path, cp)
    print(f"\nAppended {cp['id']} to {_rel(path)}")
    return 0


def _build_letters_checkpoint(ec, args, existing: list[dict]) -> dict:
    # A run made as parallel halves (each its own label, different ads) is named "half-a,half-b".
    run_dirs = [RUNS_DIR / r.strip() for r in args.run_id.split(",") if r.strip()]
    metas = []
    for run_dir in run_dirs:
        meta_path = run_dir / "run.json"
        if not meta_path.exists():
            raise ec.CheckpointError(f"no {_rel(meta_path)}")
        metas.append(json.loads(meta_path.read_text(encoding="utf-8")))
    run_meta = metas[0] if len(metas) == 1 else ec.join_run_halves(metas)
    if not args.judge:
        raise ec.CheckpointError("a letters checkpoint needs at least one --judge TAG[,TAG]")
    judgings = []
    for spec in args.judge:
        judging = []
        for tag in (t.strip() for t in spec.split(",") if t.strip()):
            found = [d / f"judge-{tag}.json" for d in run_dirs if (d / f"judge-{tag}.json").exists()]
            if len(found) != 1:
                where = " or ".join(_rel(d / f"judge-{tag}.json") for d in run_dirs)
                raise ec.CheckpointError(f"no {where}" if not found else f"judge-{tag}.json is in more than one half")
            f = found[0]
            judging.append((tag, json.loads(f.read_text(encoding="utf-8"))))
        judgings.append(judging)
    frozen_path = RESULTS_DIR / f"judge-{args.frozen_judge}.json"
    if not frozen_path.exists():
        raise ec.CheckpointError(f"no frozen judge {_rel(frozen_path)}")
    commit, thinking, hand = _hand_settings(args, run_meta)
    run_ids = [r["letter_run_id"] for r in run_meta["results"] if r.get("letter_run_id")]
    return ec.build_letters_checkpoint(
        existing, run_meta=run_meta, judgings=judgings,
        frozen_judge=json.loads(frozen_path.read_text(encoding="utf-8")),
        usage=_usage_rows(EVAL_DB, run_ids), ads=_v2_ads(),
        scorer_sha256=ec.file_sha256(ROOT / "scripts" / "letter_points.py"), prices=_prices(),
        thinking=thinking, commit=commit, set_name=args.set, experiment=args.experiment, kept=args.kept,
        note=args.note, verdict=args.verdict, rule=args.rule, parent=args.parent, aa_of=args.aa_of,
        replaces=args.replaces, allow_test=args.allow_test, given_by_hand=hand, estimator=args.estimator,
        allow_mixed_panel=args.allow_mixed_panel,
        current_key_sha=_current_key_sha([r["key"] for r in run_meta["results"]]) if args.set == "v2" else None)


def _gate_checkpoint(ec, eg, gate: dict, existing: list[dict], cp: dict) -> list[str]:
    """`checkpoint --gate`: record the floors cp is below in cp and return the scorecard to print. A
    warning only: the checkpoint saves whatever the floors say; --kept / --not-kept is the owner's."""
    _utf8_stdout()
    if cp["kind"] != "letters":
        return [f"--gate {gate['version']}: the gate scores letters checkpoints; a measure checkpoint is not gated."]
    by_id = {c["id"]: c for c in existing}
    res = eg.evaluate(existing + [cp], gate, cp, by_id.get(cp["parent"]), _prices())
    cp |= {"gate": gate["version"], "floors_below": res["floors_below"]}
    ec.check_allowlist(cp)
    return eg.render_scorecard(res)


def _current_key_sha(keys: list[str]) -> dict[str, str]:
    """key -> SHA-256 of today's answer key block for that ad, hashed exactly as grading_panel.key_sha
    hashes the block a judge was given, so a record's key_sha equals it when it was judged under this key."""
    import hashlib

    import grading_panel  # stdlib-only at import; its DATABASE_URL default doesn't override ours
    return {k: hashlib.sha256(grading_panel._checklist_block(grading_panel._reference(k)).encode("utf-8")).hexdigest()
            for k in keys if (grading_panel.V2_REF / f"{k}.json").exists()}


def _print_checkpoint(ec, cp: dict) -> None:
    print(f"{cp['id']}: {cp['kind']} checkpoint, experiment {cp['experiment']}, parent {cp['parent'] or 'none'}, "
          f"kept {'yes' if cp['kept'] else 'no'}, verdict {cp['verdict']}"
          + (f", repeat of {cp['aa_of']}" if cp.get("aa_of") else ""))
    if "gate" in cp:
        fb = cp["floors_below"]
        print(f"  gate {cp['gate']}: " + ("not gated (not the A/B mean)" if fb is None else
                                         "all floors met" if not fb else f"below {', '.join(fb)}"))
    if cp["kind"] == "measure":
        print("  " + ", ".join(f"{k}={v:g}" for k, v in cp["measures"].items()) + f"; commit {cp['settings']['commit']}")
        return
    s, t = ec.summary(cp, _prices()), cp["settings"]
    hand = t.get("given_by_hand", [])
    print(f"  run {t['run']}, judged {' / '.join('+'.join(g) for g in t['judge_tags'])} on "
          f"{', '.join(t['judge_backends'])}; {s['letters']} letters, {s['judged']} judged")
    c = cp["comparable"]
    if ec.fingerprinted(cp):
        print(f"  scored {c['estimator']}, panel {c['panel_shape']}, answer keys {c['answer_key_sha'][:12]}")
    else:
        print("  no fingerprint: the judge files have no per-grader fields (grading_panel.py v2-rescore adds them)")
    print(f"  points {ec.fmt('points', s['points'])}, {ec.fmt('cost_usd', s['cost_usd'])} / letter as recorded "
          f"({ec.fmt('cost_today', s['cost_today'])} at today's prices), {ec.fmt('seconds', s['seconds'])} s / letter")
    print(f"  commit {t.get('commit') or 'unknown'}{' (typed in)' if 'commit' in hand else ''}; thinking "
          + (", ".join(f"{k}={v}" for k, v in t.get("thinking", {}).items()) or "unknown")
          + (" (typed in)" if "thinking" in hand else "") + "; models "
          + (", ".join(f"{k}={v}" for k, v in t.get("models", {}).items()) or "unknown"))


def _utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles are cp1252; the reports print → and −
        sys.stdout.reconfigure(encoding="utf-8")


def cmd_checkpoints(args) -> int:
    ec = _checkpoints_module()
    _utf8_stdout()
    render = ec.render_list if args.markdown else ec.render_list_text
    print(render(ec.load(_checkpoints_file()), _prices()), end="")
    return 0


def cmd_compare(args) -> int:
    ec, eg = _checkpoints_module(), _gate_module()
    path = _checkpoints_file()
    cps = ec.load(path)
    try:
        gate = eg.load_gate(RESULTS_DIR, args.gate) if args.gate else None
    except eg.GateError as e:
        print(f"No report written: {e}")
        return 1
    try:
        a, b = ec.resolve_pair(cps, args.a, args.b)
        cmp = ec.compare(cps, a, b, _prices(), allow_unknown=args.allow_unknown,
                         allow_key_change=args.allow_key_change)
    except ec.CheckpointError as e:
        print(f"Refused: {e}")
        return 1
    card = []
    if gate is not None:  # the scorecard of B, its parent being A (docs/quality-gate-plan.md); warnings only
        card = (eg.render_scorecard(eg.evaluate(cps, gate, b, a, _prices()), number="8.")
                if b["kind"] == "letters" else
                [f"## 8. Quality gate {gate['version']}", "", "The gate scores letters checkpoints only."])
    out = RESULTS_DIR / ec.report_name(a, b)
    out.write_text(ec.render_compare(cmp, _prices(), args.set) + ("\n" + "\n".join(card) + "\n" if card else ""),
                   encoding="utf-8")
    _utf8_stdout()
    print(ec.terminal_text(ec.render_headline(cmp)), end="")  # the report's section 1, as terminal text
    if card:
        print("\n" + ec.terminal_text(card), end="")
    print(f"\nWrote {_rel(out)}")
    return 0


def cmd_history(args) -> int:
    ec = _checkpoints_module()
    cps = ec.load(_checkpoints_file())
    out = RESULTS_DIR / "history.md"
    out.write_text(ec.render_history(cps, _prices(), args.set), encoding="utf-8")
    print(f"Wrote {_rel(out)} ({len(cps)} checkpoints)")
    return 0


# ---------------------------------------------------------------------------
# 9. noise (docs/judge-noise-plan.md step 1)
# ---------------------------------------------------------------------------
# The logic is in scripts/eval_noise.py; this reads the run's judgings (gitignored panels) and writes
# the committed evals/results/v2/noise-<run>.md, numbers and ids only. No LLM, no judge call.
def _noise_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_noise

    return eval_noise


def cmd_noise(args) -> int:
    en, ec, gp = _noise_module(), _checkpoints_module(), _grading_panel()
    path = _checkpoints_file()
    try:
        judgings = en.judgings_from(args.judge, ec.load(path), args.run_id)
        relevant = {k: v.get("relevant") for k, v in _v2_ads().items()}
        recs = en.load_records(gp, args.run_id, judgings, relevant)
        owner, guess = en.load_owner(gp, sorted({r["key"] for r in recs}))
        usage = en.load_usage(gp, args.run_id, judgings)
        res = en.analyse(recs, owner=owner, guess=guess, usage=usage, seed=args.seed)
    except en.NoiseError as e:
        print(f"Refused: {e}")
        return 1
    command = f"python scripts/letter_lab.py noise --set {args.set} {args.run_id}" + "".join(
        f" --judge {','.join(tags)}" for _, tags in judgings) * bool(args.judge) + (
        f" --seed {args.seed}" if args.seed != en.DEFAULT_SEED else "")
    out = RESULTS_DIR / f"noise-{args.run_id}.md"
    out.write_text(en.render(res, run=args.run_id, command=command), encoding="utf-8")
    _utf8_stdout()
    print("\n".join(en.headline(res)))
    print(f"\nWrote {_rel(out)}")
    return 0


def func_sum(col):
    from sqlalchemy import func

    return func.coalesce(func.sum(col), 0)


SPLIT_HELP = "v2: just the dev or test side of evals/sets/v2/split.json (scripts/eval_split.py)"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    # --set on every command, so it reads naturally after the command name.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--set", choices=sorted(SETS), default="v1",
                        help="eval set: v1 = the original 15 ads (default), v2 = the frozen evals/sets/v2")

    def add(name, **kw):
        return sub.add_parser(name, parents=[common], **kw)

    p = add("snapshot", help="copy real Seek ads into evals/jobs/")
    p.add_argument("--sources", nargs="+", default=["real.db", "app.db"])
    p.add_argument("--force", action="store_true", help="overwrite existing snapshots")
    p.set_defaults(fn=cmd_snapshot)

    p = add("prepare", help="build evals/eval.db, extract + score, choose the set")
    p.add_argument("--profile-db", help="v1: DB whose profile 1 the letters are written for (default real.db)")
    p.add_argument("--reselect", action="store_true", help="v1: rebuild evals/set.json even if it exists")
    p.add_argument("--only", nargs="+", metavar="KEY", help="v2: extract + score just these frozen ads")
    p.add_argument("--rebuild", action="store_true",
                   help="v2: build eval.db again from the frozen profile (re-scores every ad)")
    p.set_defaults(fn=cmd_prepare)

    p = add("run", help="write one letter per set job")
    p.add_argument("--engine", choices=sorted(ENGINES), default="oneshot")
    p.add_argument("--side-outputs", choices=["none", "all"], default="none",
                   help="workflow/agent: also offer the Phase 7c side-output tools (default none)")
    p.add_argument("--label", help="run id (default: timestamp-engine)")
    p.add_argument("--only", nargs="+", metavar="KEY", help="just these set keys (e.g. seek-94419843), for a smoke test")
    p.add_argument("--split", choices=["dev", "test"], help=SPLIT_HELP + " (a v2 run needs this or --only)")
    p.add_argument("--resume", action="store_true",
                   help="continue an interrupted run (same --label): keep finished jobs, redo the rest")
    p.set_defaults(fn=cmd_run)

    p = add("read", help="write evals/runs/<run>/letters.md, every letter in one readable file")
    p.add_argument("run_id")
    p.add_argument("--against", help="another run to show each job's letter from, folded underneath")
    p.set_defaults(fn=cmd_read)

    p = add("report", help="merge code checks + grades into evals/results/<run>.md")
    p.add_argument("run_id")
    p.add_argument("--grades", default="grades.csv",
                   help="v1: grades file in the run folder (grades-opus-v1.csv -> evals/results/<run>-opus-v1.md)")
    p.add_argument("--judge", metavar="TAG", help="v2: the run's judge-TAG.json (default: the only one there)")
    p.add_argument("--picks", metavar="TAG", help="v2: add the A/B win rate from evals/panels/TAG/picks.json")
    p.set_defaults(fn=cmd_report)

    p = add("loop-report", help="per-draft checks and what each revision changed -> evals/results/<run>-loop.md")
    p.add_argument("run_id", help="a `run --engine tools|workflow|agent` run")
    p.add_argument("--against", help="another tools/workflow run to compare on the jobs both ran (e.g. tools-v1)")
    p.set_defaults(fn=cmd_loop_report)

    p = add("cost-report", help="per-task cost, tokens and time -> evals/results/cost-<runs>.md")
    p.add_argument("run_ids", nargs="+", help="tools/workflow/agent runs (they need letter_run_id rows in eval.db)")
    p.set_defaults(fn=cmd_cost_report)

    p = add("grade-sheet", help="v2: the owner's blind form (HTML + blank grades-owner.csv), or --unblind it")
    p.add_argument("run_id", nargs="?", help="the v2 run to grade")
    p.add_argument("--only", nargs="+", metavar="KEY", help="just these letters (e.g. ~5 for a drift check)")
    p.add_argument("--new", action="store_true", help="make another sheet for a run that already has one")
    p.add_argument("--seed", type=int, help="shuffle seed (default: random)")
    p.add_argument("--unblind", metavar="SHEET", help="copy sheet SHEET's grades into its run's grades-owner.csv")
    p.set_defaults(fn=cmd_grade_sheet)

    p = add("analyze", help="run analyze_job + match_profile on the set; write a hand-check pack")
    p.add_argument("--label", help="run id (default: analysis-<timestamp>)")
    p.add_argument("--force", action="store_true", help="ignore the cached analysis and redo it")
    p.add_argument("--only", nargs="+", metavar="KEY", help="just these set keys (e.g. seek-94419843)")
    p.add_argument("--split", choices=["dev", "test"], help=SPLIT_HELP)
    p.set_defaults(fn=cmd_analyze)

    p = add("match-score", help="E1: run match_profile alone (LETTER_MATCH_VARIANT) and score it against "
                                "the answer keys")
    p.add_argument("--label", help="this run's tag (results/v2/match-score/<tag>.json)")
    p.add_argument("--only", nargs="+", metavar="KEY", help="just these set keys")
    p.add_argument("--split", choices=["dev", "test"], help=SPLIT_HELP + " (dev only: the test split stays closed)")
    p.add_argument("--compare", nargs="+", metavar="TAG", help="print arm means, spreads and the E1 pass rule")
    p.set_defaults(fn=cmd_match_score)

    p = add("req-check", help="E8: replay check_requirements (LETTER_CHECK_VARIANT / _TIER) on judged letters "
                              "and score it against the judge's row answers")
    p.add_argument("--runs", metavar="RUN[,RUN]", help="the runs whose delivered letters are checked")
    p.add_argument("--judges", metavar="TAG[,TAG]", help="judging tags of those runs (each one's votes count)")
    p.add_argument("--label", help="this run's tag (results/v2/req-check/<tag>.json)")
    p.add_argument("--compare", nargs="+", metavar="TAG", help="print each run's counts and the E8 pass rule")
    p.set_defaults(fn=cmd_req_check)

    p = add("analysis-report", help="summarise your checks.csv grades")
    p.add_argument("run_id")
    p.set_defaults(fn=cmd_analysis_report)

    p = add("plant", help="planted-claim test: does check_claims catch false claims? (Phase 5)")
    p.add_argument("run_id", help="a `run --engine tools` run whose letters passed check_claims")
    p.add_argument("--tiers", nargs="+", default=["small", "mid"], choices=["small", "mid", "strong"])
    p.add_argument("--per-letter", type=int, default=2, help="plants per letter (types rotate)")
    p.add_argument("--label", help="output id (default: plant-<run>)")
    p.add_argument("--resume", action="store_true", help="keep letters already in plants.json, do the rest")
    p.add_argument("--report-only", action="store_true", help="re-score plants.json and rewrite the report; no LLM calls")
    p.set_defaults(fn=cmd_plant)

    p = add("checkpoint", help="v2: record a finished experiment once -> evals/results/v2/checkpoints.jsonl")
    p.add_argument("run_id", nargs="?", help="the run (not with --measure); a run made as parallel halves: "
                                               "the halves joined with a comma")
    p.add_argument("--judge", action="append", metavar="TAG[,TAG]",
                   help="one judging; halves covering different letters joined with a comma; "
                        "give it twice to average two judgings")
    p.add_argument("--experiment", required=True, help="the optimisation map's id (E3), or baseline")
    p.add_argument("--note", default="", help="what this checkpoint is, in a few words")
    kept = p.add_mutually_exclusive_group(required=True)
    kept.add_argument("--kept", dest="kept", action="store_true", help="the change is adopted")
    kept.add_argument("--not-kept", dest="kept", action="store_false", help="the change is not adopted")
    p.add_argument("--verdict", choices=["pass", "fail", "none"], default="none",
                   help="against the rule written before the run (needs --rule)")
    p.add_argument("--rule", default="", help="the pass / fail rule, pasted from the plan")
    p.add_argument("--parent", help="default: the last kept checkpoint of the same kind")
    p.add_argument("--aa-of", help="this repeats checkpoint cN with no change (a noise reference)")
    p.add_argument("--replaces", help="a correction of checkpoint cN")
    p.add_argument("--frozen-judge", default="v1", help="the frozen judge every letter's judge block must match")
    p.add_argument("--commit", help="for a run made before run.json saved it (marked as typed in)")
    p.add_argument("--thinking", help="for a run made before run.json saved it: small=low,mid=medium,strong=high")
    p.add_argument("--measure", action="store_true", help="a measure checkpoint (no letters): give --value")
    p.add_argument("--value", action="append", metavar="NAME=NUMBER", help="a measure, repeated")
    p.add_argument("--allow-test", action="store_true", help="the final graded test-split run only")
    p.add_argument("--estimator", choices=["panel", "ab-mean"], default="panel",
                   help="panel: the adjudicated final answer (c0-c4); ab-mean: the mean of graders A and B "
                        "(docs/judge-noise-plan.md D1)")
    p.add_argument("--allow-mixed-panel", action="store_true",
                   help="letters judged by different panel shapes (some by grader A only): record each one's")
    p.add_argument("--gate", metavar="vN", help="score it against evals/results/v2/gate-vN.json, print the scorecard "
                                                "and record floors_below (warnings only: it saves whatever the "
                                                "floors say)")
    p.add_argument("--dry-run", action="store_true", help="print the line, write nothing")
    p.set_defaults(fn=cmd_checkpoint)

    p = add("checkpoints", help="v2: list every checkpoint")
    p.add_argument("--markdown", action="store_true", help="print a markdown table (for pasting into a doc)")
    p.set_defaults(fn=cmd_checkpoints)

    p = add("compare", help="v2: compare two checkpoints -> evals/results/v2/compare-<a>-<b>.md")
    p.add_argument("a", help="checkpoint id (alone: compared with its parent)")
    p.add_argument("b", nargs="?", help="the second checkpoint id")
    p.add_argument("--allow-unknown", action="store_true",
                   help="compare a fingerprinted checkpoint with one made before judge-noise plan step 3 (c0-c4), "
                        "on the older fields only")
    p.add_argument("--allow-key-change", action="store_true",
                   help="pair only the ads judged under the same answer key; list the rest")
    p.add_argument("--gate", metavar="vN", help="add the quality-gate scorecard of B (evals/results/v2/gate-vN.json): "
                                                "each floor OK / BELOW, each change line OK / CHECK / WARN against "
                                                "A as the parent and the gate's anchor; warnings only")
    p.set_defaults(fn=cmd_compare)

    p = add("history", help="v2: the history of every checkpoint -> evals/results/v2/history.md")
    p.set_defaults(fn=cmd_history)

    p = add("noise", help="v2: judge noise from a run's repeat judgings -> evals/results/v2/noise-<run>.md")
    p.add_argument("run_id")
    p.add_argument("--judge", action="append", metavar="TAG[,TAG]",
                   help="one judging (halves joined with a comma), repeated; default: every single-judging "
                        "checkpoint of the run")
    p.add_argument("--seed", type=int, default=20261126, help="resampling seed")
    p.set_defaults(fn=cmd_noise)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _use_set(args.set)  # before the command imports anything from app/
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
