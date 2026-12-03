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

Experiment E1 (docs/missed-req-optimise-plan.md), switch ``LETTER_MATCH_VARIANT``:
``control`` is the prompt above unchanged; ``explain`` adds an explain-then-decide
block to it; ``second_look`` keeps the control prompt and then asks once more, on the
missable rows it marked gap, whether a profile entry shows the same activity (gap ->
partial only, pointers checked the same way).
"""

from __future__ import annotations

import logging
from typing import Any, Literal

from pydantic import BaseModel

from app.llm.client import complete_json
from app.llm.letter import switches
from app.llm.letter.runner import ToolContext, ToolError
from app.llm.letter.gap_policy import apply_remembered
from app.llm.letter.state import LetterState, Requirement

logger = logging.getLogger(__name__)

MAX_EVIDENCE = 3
VARIANT_SWITCH = "LETTER_MATCH_VARIANT"


class MatchedRequirement(BaseModel):
    id: str
    status: Literal["supported", "partial", "gap"]
    evidence: list[str]
    note: str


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

# E1 `explain`: appended to the control prompt. Examples are invented, never from an eval ad.
_EXPLAIN_BLOCK = """
HOW TO DECIDE supported, partial or gap (every requirement except not_for_letter ones). \
Explain first, then decide, and write it in note in this order:
1. The activity the requirement asks for, in a few words.
2. The nearest activity anywhere in the profile (skills list and every experience \
sentence), in a few words.
3. The verdict, from how the two compare:
- the same activity, at the level asked: supported;
- a neighbouring activity that would transfer (the same kind of work with a different \
tool, or at a lower level or smaller scale): partial;
- only a shared topic, with a different activity (studying it, building a product \
about it, working near people who do it): gap.
Before choosing gap, name the profile entry you checked that came closest, so the \
verdict shows what was compared.
Examples of note:
- "asks: building dashboards in Power BI; nearest: built Tableau dashboards for a \
sales team (experience:3#s2); different tool -> partial"
- "asks: writing SQL against a data warehouse; nearest: SQL used in one uni project \
(qualification:2); lower level -> partial"
- "asks: managing supplier contracts; nearest: a thesis on procurement policy \
(qualification:5); topic only -> gap"
"""

# E1 `second_look`: one narrow call on the missable rows the first pass marked gap.
_SECOND_LOOK_PROMPT = """\
A first pass compared a job's requirements against ONE candidate's profile and marked \
the requirements below as gaps: nothing in the profile backs them. Take a second, \
careful look at each one. Judge only from the profile text given; never assume \
experience that is not written there.

For each requirement, ask: does any entry in the profile (an experience sentence, a \
qualification, a project, a listed skill) show this SAME activity, either fully or with \
a different tool or at a lower level? For example, Tableau dashboards for a "Power BI \
dashboards" requirement, or answering customer emails for a "customer support" \
requirement, are the same activity. A shared subject is not: a thesis about logistics \
does not show "coordinating freight bookings".

status:
- partial: an entry shows the same activity, fully or with a different tool or at a \
lower level. Cite it.
- gap: no entry shows the same activity. Keep it a gap rather than stretching.

evidence: for partial, 1 to 3 pointers copied EXACTLY from the square brackets in the \
profile (the text between the brackets, without the brackets). Prefer an experience \
sentence to a skills-list entry. Never invent or alter a pointer. Empty for gap.

note: one short sentence naming the entry and why it is the same activity, or why \
nothing is.

Return every requirement id listed, once.
"""


class SecondLookItem(BaseModel):
    id: str
    status: Literal["supported", "partial", "gap"]
    evidence: list[str]
    note: str


class SecondLook(BaseModel):
    matches: list[SecondLookItem]


def _variant() -> str:
    return switches.value(VARIANT_SWITCH)


def _system_prompt(variant: str) -> str:
    return _SYSTEM_PROMPT + _EXPLAIN_BLOCK if variant == "explain" else _SYSTEM_PROMPT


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
        req_lines.append(f"{r.id} [{r.importance} / {r.letter_role}] {r.text}{implied}")
    facts = "\n".join(f"- {k}: {v}" for k, v in ctx.index.facts.items()) or "- (none on file)"
    return (
        "REQUIREMENTS\n" + "\n".join(req_lines)
        + "\n\nPROFILE (cite pointers from the square brackets)\n" + ctx.index.prompt_catalog()
        + "\n\nPROFILE FACTS (for eligibility items only; not citable)\n" + facts
    )


def _counts(state: LetterState) -> dict[str, int]:
    counts: dict[str, int] = {}
    for r in state.requirements:
        counts[r.status] = counts.get(r.status, 0) + 1
    return counts


def _clean_pointers(req: Requirement, pointers: list[str], ctx: ToolContext, corrections: list[str]) -> list[str]:
    """The model's pointers that resolve to real profile text, deduplicated, at most MAX_EVIDENCE."""
    valid: list[str] = []
    for pointer in pointers:
        # Models sometimes copy the surrounding brackets or quote the pointer.
        pointer = pointer.strip().strip("[]`'\" ").strip()
        if pointer in valid:
            continue
        if ctx.index.resolve(pointer) is None:
            corrections.append(f"{req.id}: dropped unresolvable pointer {pointer!r}")
            continue
        valid.append(pointer)
    return valid[:MAX_EVIDENCE]


def _validate(
    state: LetterState, ctx: ToolContext, proposed: ProfileMatch, targets: list[Requirement] | None = None,
) -> dict[str, Any]:
    """Apply the model's matches to the state, correcting what code can check."""
    by_id = {m.id.strip(): m for m in proposed.matches}
    corrections: list[str] = []

    for req in state.requirements if targets is None else targets:
        m = by_id.get(req.id)
        if m is None:
            req.status, req.evidence = "gap", []
            req.note = "not assessed by the model"
            corrections.append(f"{req.id}: missing from the model's answer -> gap")
            continue

        valid = _clean_pointers(req, m.evidence, ctx, corrections)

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

    return {
        "by_status": _counts(state),
        "pending_gaps": [r.id for r in state.pending_gaps()],
        "corrections": corrections,
    }


def _second_look_rows(state: LetterState) -> list[Requirement]:
    """Rows a letter could be charged for missing that the first pass called a gap: essential or
    important, headline or mention (so never not_for_letter), not yet decided by the user."""
    return [r for r in state.requirements
            if r.status == "gap" and r.importance in ("essential", "important")
            and r.letter_role in ("headline", "mention") and r.user_decision is None]


def _second_look(state: LetterState, ctx: ToolContext) -> dict[str, Any] | None:
    """E1 `second_look`: one mid call over the qualifying gap rows. It may move a row from gap to
    partial only, with pointers that pass the same checks as ``_validate``; every change is listed
    in the returned corrections. None (and no call) when no row qualifies."""
    rows = _second_look_rows(state)
    if not rows:
        return None
    lines = []
    for r in rows:
        first = f" (first pass: {r.note})" if r.note else ""
        lines.append(f"{r.id} [{r.importance} / {r.letter_role}] {r.text}{first}")
    data = complete_json(
        _SECOND_LOOK_PROMPT,
        "REQUIREMENTS MARKED GAP\n" + "\n".join(lines)
        + "\n\nPROFILE (cite pointers from the square brackets)\n" + ctx.index.prompt_catalog(),
        schema=SecondLook,
        tier="mid",
        task="match_second_look",
        job_id=state.job.job_id,
        run_id=ctx.run.id,
    )
    answer = {m.id.strip(): m for m in SecondLook.model_validate(data).matches}
    corrections: list[str] = []
    upgraded: list[str] = []
    for req in rows:
        m = answer.get(req.id)
        if m is None or m.status == "gap":
            continue
        valid = _clean_pointers(req, m.evidence, ctx, corrections)
        if not valid:
            corrections.append(f"{req.id}: second look said {m.status} with no valid evidence -> stays gap")
            continue
        req.status, req.evidence = "partial", valid
        req.note = " ".join((m.note or "").split()) or req.note
        upgraded.append(req.id)
        capped = " (capped: never supported)" if m.status == "supported" else ""
        corrections.append(f"{req.id}: second look gap -> partial{capped}")
    return {"asked": [r.id for r in rows], "upgraded": upgraded, "corrections": corrections}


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

    variant = _variant()  # raises on an unknown value, before any call
    targets = _targets(state)
    data = complete_json(
        _system_prompt(variant),
        _build_prompt(state, ctx, targets),
        schema=ProfileMatch,
        tier="mid",
        task="match_profile",
        job_id=state.job.job_id,
        run_id=ctx.run.id,
    )
    summary = _validate(state, ctx, ProfileMatch.model_validate(data), targets)
    rematch = len(targets) < len(state.requirements)
    if rematch:
        summary["rematched"] = [r.id for r in targets]
    elif variant == "second_look":  # never on a resumed run's re-match of only `unknown` rows
        look = _second_look(state, ctx)
        if look is not None:
            summary["corrections"] += look.pop("corrections")
            summary["second_look"] = look
            summary["by_status"] = _counts(state)
            _summary_status(state, summary)  # an upgraded essential row no longer waits on the user
    remembered = apply_remembered(state, ctx)
    if remembered:
        summary["remembered_no"] = remembered
        _summary_status(state, summary)
    if summary["corrections"]:
        logger.info("match_profile corrected %d item(s): %s", len(summary["corrections"]), summary["corrections"])
    return summary
