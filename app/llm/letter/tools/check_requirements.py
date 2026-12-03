"""``check_requirements``: does the latest draft still address every must-cover item?

After a revision, coverage is rechecked by requirement id instead of by rereading
everything (plan §5.3). Which items must be covered is ``guardrails.must_cover``,
the same list the writer was told to address: headline items and essential
mentions the profile supports, fully or partly. A missing one blocks. ``may_use``
items are reported but never required: a one-page letter can't name 15 things.

The small model must quote the words in the letter that address each item, and
code checks the quote is really there, so "addressed" can't rest on a sentence
the checker imagined.

Two switches (docs/missed-req-optimise-plan.md, E8; app/llm/letter/switches.py):
LETTER_CHECK_VARIANT picks the test (``control``, today's; ``strict``, closer to the
judge's) and LETTER_CHECK_TIER the model tier (``small`` by default). The answer has
one shape in both: ``missing`` (what a row lacks) is optional, ``strict`` asks for it
and ``control`` keeps today's prompt; when set, the issue line carries it to the reviser.

The SHOULD ADDRESS tier (E3, LETTER_SHOULD_ADDRESS=1, ``guardrails.should_address``) is
checked in the same call. Its misses use their own prefix ("{id} should be addressed: ...")
so they are never counted as must-cover misses: 2 or more block, exactly 1 is a warning.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel

from app.llm.client import complete_json
from app.llm.letter import guardrails, switches
from app.llm.letter.runner import ToolContext, ToolError
from app.llm.letter.state import Check, LetterState

REQUIREMENTS_TIER = "small"  # LETTER_CHECK_TIER's default
VARIANT_SWITCH = "LETTER_CHECK_VARIANT"
TIER_SWITCH = "LETTER_CHECK_TIER"
# Share of a quote's words that must appear in the letter for it to count as found
# (models drop or swap a word when quoting; an invented quote shares little).
QUOTE_MATCH = 0.8


class Coverage(BaseModel):
    id: str
    addressed: bool
    quote: str  # the letter's words that address it; empty if not addressed
    missing: str = ""  # what is absent, in a few words; empty when addressed


class CoverageReport(BaseModel):
    items: list[Coverage]


_MISSING_FIELD = """\
missing: when it is not addressed, say in a few words what the letter lacks (for \
example "no tool named", "only the first of the two", "related work not linked to \
the ask"). Empty when it is addressed."""


_SYSTEM_PROMPT = """\
You check whether a cover letter addresses specific job requirements. For EVERY \
requirement id listed, decide whether the letter addresses it: it says the candidate \
has, has done or has related experience with that thing, in words a hiring manager \
would recognise as answering it. The wording does not need to match the ad; grouping \
several requirements into one sentence is fine. A requirement is NOT addressed if it \
is only hinted at, only appears as a generic phrase ("my technical skills"), or is \
mentioned only as something the employer wants.

Items marked PARTIAL are ones the candidate only has related experience for (Tableau \
when Power BI is asked, customer requests when internal stakeholders are asked). The \
letter must NOT claim the full thing, so for these, addressed means the letter \
presents the related experience and connects it to this requirement. That honest \
framing counts as addressed.

quote: copy the exact words from the letter that address it (one sentence or less). \
Empty when it is not addressed."""


# E8 `strict`: the judge's test for "addressed", in our own words, with invented examples.
_STRICT_PROMPT = """\
You check, strictly, whether a cover letter addresses specific job requirements. A \
hiring manager reads quickly and gives no benefit of the doubt. For EVERY requirement \
id listed, decide whether the letter addresses it. It is addressed only if every test \
below that applies to it holds:

1. Named, with evidence. The letter names the requirement's skill, tool, activity or \
subject (or a plain synonym) AND gives the candidate's own evidence for it: something \
they did, used, studied or are trained in. If the reader has to infer it, it is not \
addressed: "kept the warehouse running smoothly" does not address "stock control".
2. Every narrowing word answered. When the requirement narrows its subject (a named \
tool, a setting, a scale, a quality), the letter answers that part too. A broader or \
neighbouring term does not count: "drafting software" does not answer "AutoCAD"; \
"office administration" does not answer "staff rostering"; "welding" does not answer \
"TIG welding".
3. Both halves. A requirement that asks for two things ("design and fit kitchens", \
"forklift and reach-truck licences") needs both. One of the two is not addressed.
4. Skills and traits. A hard skill (a tool, method, licence or technical subject) must \
be named. A trait (attention to detail, composure under pressure) must be named, or \
shown by an example that plainly demonstrates it.
5. Items marked PARTIAL: the candidate has only related experience. Addressed means \
the letter names what the ad asks for and states the related experience honestly \
against it ("I haven't used Xero yet, but I reconcile accounts weekly in MYOB"). \
Related work mentioned with no link to the ask is not addressed. Do not require the \
full claim: the honest framing is what counts.
6. Items marked LISTED: the profile only lists it as a skill. Addressed when the letter \
presents it as a skill the candidate has ("skills in Salesforce"), not as experience; no \
example of its use is needed.
7. If you have to argue that it is covered, it isn't.

Grouping several requirements into one sentence is fine when each one passes. Words \
that only say the employer wants the thing, or a generic phrase ("my technical \
skills"), never address it.

quote: copy the exact words from the letter that address it (one sentence or less). \
Empty when it is not addressed.""" + "\n\n" + _MISSING_FIELD


_PROMPTS = {"control": _SYSTEM_PROMPT, "strict": _STRICT_PROMPT}


def _marks(r, variant: str) -> str:
    """The flags shown after a requirement's id: PARTIAL in both variants, LISTED in `strict`."""
    out = " (PARTIAL)" if r.status == "partial" else ""
    if variant == "strict" and guardrails.listing_only(r):
        out += " (LISTED)"
    return out


def issue_line(r, item: "Coverage | None") -> str:
    """One must-cover miss for the reviser. The prefix is fixed: letter_lab's _UNCOVERED_RE and
    guardrails.uncovered_count read it."""
    line = f"{r.id} not addressed: {r.text!r}"
    missing = (item.missing or "").strip() if item is not None else ""
    return line + (f" (missing: {missing})" if missing else "")


def should_line(r, item: "Coverage | None") -> str:
    """One should-address miss. Its prefix must not match the must-cover one (guardrails.SHOULD_ISSUE_RE)."""
    line = f"{r.id} should be addressed: {r.text!r}"
    missing = (item.missing or "").strip() if item is not None else ""
    return line + (f" (missing: {missing})" if missing else "")


# Should-address misses that fail the check (fewer are a warning): docs/missed-req-optimise-plan.md D1.
SHOULD_BLOCK_AT = 2


_WORD_RE = re.compile(r"[a-z0-9]+")


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower().replace("’", "'"))


def quote_in_letter(quote: str, letter: str) -> bool:
    q = _words(quote)
    if not q:
        return False
    if " ".join(q) in " ".join(_words(letter)):
        return True
    present = set(_words(letter))
    return sum(1 for w in q if w in present) / len(q) >= QUOTE_MATCH


def check_requirements(state: LetterState, ctx: ToolContext, tier: str | None = None) -> dict[str, Any]:
    """Confirm the latest draft addresses every requirement it must cover.

    Use after every new draft, alongside check_claims and style_lint. If it fails,
    pass the uncovered ids to revise_letter, which adds them from their evidence.
    """
    variant = switches.value(VARIANT_SWITCH)  # an unknown value raises here, before any call
    tier = tier or switches.value(TIER_SWITCH)
    draft = state.latest_draft
    if draft is None:
        raise ToolError("check_requirements needs a draft; call generate_letter first")
    tiered = guardrails.should_address_on()
    required = guardrails.must_cover(state)
    should = guardrails.should_address(state)
    optional = guardrails.may_use(state)
    to_check = required + should + optional
    extra = {"should_address": len(should), "should_uncovered": []} if tiered else {}
    if not to_check:
        state.record_check("requirements", Check(passed=True))
        return {"draft": draft.version, "passed": True, "must_cover": 0, "uncovered": [], "optional_covered": [],
                **extra, "variant": variant, "tier": tier}

    user = (
        "REQUIREMENTS\n"
        + "\n".join(f"{r.id}{_marks(r, variant)}: {r.text}" for r in to_check)
        + f"\n\nLETTER\n{draft.text}"
    )
    data = complete_json(
        _PROMPTS[variant], user, schema=CoverageReport, tier=tier, task="check_requirements",
        job_id=state.job.job_id, match_id=ctx.run.match_id, run_id=ctx.run.id,
    )
    report = CoverageReport.model_validate(data)
    found = {
        c.id.strip(): c for c in report.items
        if c.addressed and quote_in_letter(c.quote, draft.text)
    }
    answered = {c.id.strip(): c for c in report.items}

    uncovered = [r for r in required if r.id not in found]
    issues = [issue_line(r, answered.get(r.id)) for r in uncovered]
    should_missed = [r for r in should if r.id not in found]
    should_lines = [should_line(r, answered.get(r.id)) for r in should_missed]
    warnings: list[str] = []
    if len(should_lines) >= SHOULD_BLOCK_AT:
        issues += should_lines
    else:
        warnings += should_lines
    if tiered:
        extra["should_uncovered"] = [r.id for r in should_missed]
    state.record_check("requirements", Check(passed=not issues, issues=issues, warnings=warnings))
    return {
        "draft": draft.version,
        "passed": not issues,
        "must_cover": len(required),
        "uncovered": [r.id for r in uncovered],
        **extra,
        "optional_covered": [r.id for r in optional if r.id in found],
        "unverified_quotes": [
            c.id for c in report.items if c.addressed and not quote_in_letter(c.quote, draft.text)
        ],
        "variant": variant,
        "tier": tier,
    }
