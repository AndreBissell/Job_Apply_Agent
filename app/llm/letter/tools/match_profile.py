"""``match_profile``: for each requirement, find the profile evidence that backs it.

Reads the checklist ``analyze_job`` produced and the user's profile, and marks every
requirement ``supported`` / ``partial`` / ``gap`` with evidence pointers
(``experience:12#s3``) into the profile. This is the evidence map the writer later
cites from and the claim checker verifies against: a letter claim with no pointer has
nothing to stand on.

Separate from ``match.py``, which stays the cheap whole-job score deciding *whether*
a letter is worth writing. This is the per-requirement view of *what* it can say.

The model proposes; code disposes (``_validate``): pointers must resolve to real
profile text, a bare skills-list entry can't make a requirement ``supported`` by
itself, and "supported/partial with no valid evidence" is demoted to ``gap``. A model
that hallucinates a pointer or inflates its confidence is corrected here, not trusted.

Years-of-experience rows ("3+ years in software engineering") are counted, not
judged: code reads the years from the wording and the profile's role dates; the model
only names the roles doing the same kind of work (``years_from``) and what the row asks
for besides the time (``beyond_years``). The row keeps its status. A row the dates fall
short of leaves must-cover only when it asks for nothing but the time
(``guardrails.years_only``); otherwise the letter covers what it asks besides the time,
without the years (app/llm/letter/years.py).
"""

from __future__ import annotations

import logging
import re
from typing import Any, Literal

from pydantic import BaseModel

from app.llm.client import complete_json
from app.llm.letter.runner import ToolContext, ToolError
from app.llm.letter.gap_policy import apply_remembered
from app.llm.letter.state import LetterState, Requirement
from app.llm.letter.years import years_asked

logger = logging.getLogger(__name__)

MAX_EVIDENCE = 3
_YEARS_WORD = re.compile(r"\byears?\b", re.I)  # beyond_years must not carry the time asked


class MatchedRequirement(BaseModel):
    id: str
    status: Literal["supported", "partial", "gap"]
    evidence: list[str]
    note: str
    years_from: list[str]
    beyond_years: str


class ProfileMatch(BaseModel):
    matches: list[MatchedRequirement]


_SYSTEM_PROMPT = """\
You compare a job's requirements against ONE candidate's profile, to decide what a \
cover letter can honestly claim. Judge only from the profile text given; never assume \
the candidate has experience that is not written there.

For EVERY requirement id, return a status, evidence pointers and a short note.

status:
- supported: the profile directly shows the candidate has done, used or holds this, at \
the level the requirement asks, as the SAME kind of activity. Building a product about \
X is not using X as a tool in day-to-day work (an AI thesis does not show "uses AI \
tools in daily delivery"); studying X is not working with X in production. A shared \
subject is not evidence: if the activity differs, it is a gap (the candidate is then \
asked, and may well have it). Partial means the same kind of activity with a different \
tool or at a lower level, not a different activity on the same topic.
- partial: related but not the same thing (Tableau when Power BI is asked), shown only \
lightly (one university project when "strong experience" is asked), or only listed as \
a skill with no experience demonstrating it. The letter can frame these as related \
experience but must not claim more. A requirement that bundles several asks \
("software development with a focus on cyber security") is partial when the profile \
covers some of them.
- gap: nothing in the profile supports it. Before choosing gap, check BOTH the skills \
list and every experience sentence: if a listed skill or a sentence relates to the \
requirement, it is partial, not gap. Use gap rather than stretching.

Be consistent across requirements: a profile sentence that counts as evidence for one \
requirement (e.g. teamwork, customer requests, software development, problem solving) \
counts for every other requirement it equally supports.

evidence: pointers copied EXACTLY from the square brackets in the profile, e.g. \
experience:12#s3 (the text between the brackets, WITHOUT the brackets). Prefer the narrowest pointer (a sentence, not the whole role). At \
most 3. Leave empty for gap. Never invent or alter a pointer. A skills-list entry \
alone is weak: cite the experience sentence that demonstrates the skill when there is \
one.

note: one short sentence saying why, naming what is matched or missing (for example \
"Tableau at uni, not Power BI" or "no cloud deployment mentioned").

Requirements marked "asks N+ years" want an amount of experience. For those, years_from lists the roles (experience:<id> from the role header lines, never a sentence, qualification or skill) that are the SAME kind of work the requirement asks years of: development roles for years of software development, testing roles for years of QA. A role in another field never counts toward it, however long (a retail or hospitality job is not years of software development), and neither does study. Code adds up the dates of the roles you list, so list a role only when all of its time was that kind of work. For every other requirement years_from is empty. Judge status and evidence as usual.

For those same rows, beyond_years is what the requirement asks for besides the amount of time, in the ad's own words: a specific skill, tool or activity ("4+ years of React" -> "React"; "3+ years building data pipelines in Python" -> "building data pipelines in Python"). Leave it empty when, without the time, the requirement asks only for experience in the job's field or in a role like this one ("3+ years in software development", "2 years' industry experience", "5+ years in a similar role", "4+ years of commercial engineering experience"). For every other requirement beyond_years is empty.

Requirements marked implied are things a competent person in the headline item's area \
would have. Judge them the same way, and they may share evidence with the item they \
follow from.

Requirements marked not_for_letter are eligibility items (work rights, licence, \
clearance, availability). Judge them against the PROFILE FACTS only; evidence stays \
empty. supported only if a profile fact clearly states it, otherwise gap with the note \
"not stated in profile". A location matching the profile's location or target \
location is supported. Terms the candidate accepts simply by applying (contract \
length, full-time hours, start in the office) are not gaps: judge only the parts a \
profile fact could confirm or contradict, and if a fact confirms those, it is \
supported.
"""


def _targets(state: LetterState) -> list[Requirement]:
    """The requirements to judge: all of them on the first pass; afterwards only the
    ones reset to ``unknown`` (a "Yes" answer added profile rows for them). Re-judging
    the rest would let a noisy verdict flip and raise a new question mid-run."""
    unknown = [r for r in state.requirements if r.status == "unknown"]
    return unknown or list(state.requirements)


def _build_prompt(state: LetterState, ctx: ToolContext, targets: list[Requirement]) -> str:
    req_lines = []
    for r in targets:
        implied = f" (follows from {', '.join(r.implied_by)})" if r.implied_by else ""
        years = _asked(r)
        asks = f" (asks {years:g}+ years)" if years is not None else ""
        req_lines.append(f"{r.id} [{r.importance} / {r.letter_role}]{asks} {r.text}{implied}")
    facts = "\n".join(f"- {k}: {v}" for k, v in ctx.index.facts.items()) or "- (none on file)"
    return (
        "REQUIREMENTS\n" + "\n".join(req_lines)
        + "\n\nPROFILE (cite pointers from the square brackets)\n" + ctx.index.prompt_catalog()
        + "\n\nPROFILE FACTS (for eligibility items only; not citable)\n" + facts
    )


def _asked(r: Requirement) -> float | None:
    """Years asked, for rows the letter could address (eligibility rows never are)."""
    return None if r.letter_role == "not_for_letter" else years_asked(r.text)


def _parse(data: dict) -> ProfileMatch:
    """``years_from`` and ``beyond_years`` are required in the model's schema; an answer
    without them (a stub, an older recording) means no roles and nothing beyond the time."""
    for m in (data or {}).get("matches", []) or []:
        if isinstance(m, dict):
            m.setdefault("years_from", [])
            m.setdefault("beyond_years", "")
    return ProfileMatch.model_validate(data)


def _validate(
    state: LetterState, ctx: ToolContext, proposed: ProfileMatch, targets: list[Requirement] | None = None,
) -> dict[str, Any]:
    """Apply the model's matches to the state, correcting what code can check."""
    by_id = {m.id.strip(): m for m in proposed.matches}
    corrections: list[str] = []

    for req in state.requirements if targets is None else targets:
        m = by_id.get(req.id)
        asked = _asked(req)
        req.years_asked = asked
        req.years_shown = None
        req.years_beyond = None
        if m is None:
            req.status, req.evidence = "gap", []
            req.note = "not assessed by the model"
            if asked is not None:
                req.years_shown, req.years_beyond = 0.0, ""
            corrections.append(f"{req.id}: missing from the model's answer -> gap")
            continue
        if asked is not None:
            beyond = " ".join((m.beyond_years or "").split()).strip(" .;:'\"")
            if beyond and _YEARS_WORD.search(beyond):
                corrections.append(f"{req.id}: beyond_years {beyond!r} still asks for years, treated as empty")
                beyond = ""
            req.years_beyond = beyond
            roles: list[str] = []
            for pointer in m.years_from:
                role = ctx.index.role_of(pointer.strip().strip("[]`'\" ").strip())
                if role is None:
                    corrections.append(f"{req.id}: years_from {pointer!r} is not a profile role, not counted")
                elif role not in roles:
                    roles.append(role)
            req.years_shown = ctx.index.years_in(roles)

        valid: list[str] = []
        for pointer in m.evidence:
            # Models sometimes copy the surrounding brackets or quote the pointer.
            pointer = pointer.strip().strip("[]`'\" ").strip()
            if pointer in valid:
                continue
            if ctx.index.resolve(pointer) is None:
                corrections.append(f"{req.id}: dropped unresolvable pointer {pointer!r}")
                continue
            valid.append(pointer)
        valid = valid[:MAX_EVIDENCE]

        status = m.status
        if req.letter_role == "not_for_letter":
            valid = []  # eligibility is judged from profile facts, never cited in a letter
        elif status in ("supported", "partial") and not valid:
            corrections.append(f"{req.id}: {status} with no valid evidence -> gap")
            status = "gap"
        elif status == "supported" and all(p.startswith("skill:") for p in valid):
            corrections.append(f"{req.id}: only a listed skill backs it -> partial")
            status = "partial"
        if status == "gap":
            valid = []

        req.status, req.evidence = status, valid
        req.note = " ".join((m.note or "").split()) or None

    counts: dict[str, int] = {}
    for r in state.requirements:
        counts[r.status] = counts.get(r.status, 0) + 1
    summary: dict[str, Any] = {
        "by_status": counts,
        "pending_gaps": [r.id for r in state.pending_gaps()],
        "corrections": corrections,
    }
    years = [r for r in state.requirements if r.years_asked is not None]
    if years:
        summary["years"] = {
            r.id: {"asked": r.years_asked, "shown": r.years_shown, "beyond": r.years_beyond} for r in years
        }
    return summary


def _summary_status(state: LetterState, summary: dict[str, Any]) -> dict[str, Any]:
    """Refresh the counts after remembered decisions were applied."""
    summary["pending_gaps"] = [r.id for r in state.pending_gaps()]
    return summary


def match_profile(state: LetterState, ctx: ToolContext) -> dict[str, Any]:
    """Map every requirement to profile evidence and mark it supported/partial/gap.

    Use after ``analyze_job`` and before drafting. After the user adds profile rows
    for some requirements (an ask_user "Yes" resets them to ``unknown``), run again:
    only those are re-judged, and user decisions are kept.

    A gap the user already said "No" to on an earlier ad is left out here without
    asking, and counted as a sighting for the to-work-on list (plan §5.9).
    """
    if not state.requirements:
        raise ToolError("no requirements yet: run analyze_job first")

    targets = _targets(state)
    data = complete_json(
        _SYSTEM_PROMPT,
        _build_prompt(state, ctx, targets),
        schema=ProfileMatch,
        tier="mid",
        task="match_profile",
        job_id=state.job.job_id,
        run_id=ctx.run.id,
    )
    summary = _validate(state, ctx, _parse(data), targets)
    if len(targets) < len(state.requirements):
        summary["rematched"] = [r.id for r in targets]
    remembered = apply_remembered(state, ctx)
    if remembered:
        summary["remembered_no"] = remembered
        _summary_status(state, summary)
    if summary["corrections"]:
        logger.info("match_profile corrected %d item(s): %s", len(summary["corrections"]), summary["corrections"])
    return summary
