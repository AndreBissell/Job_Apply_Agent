"""Years-of-experience requirements, counted in code (docs/revision-optimisation-2-plan.md step 2).

An ad row like "3+ years' experience in software engineering" is a fact about time,
and the profile has the dates to settle it. A model asked "partial or gap?" credits
it as partial whenever any related work exists (a 3-month internship for "5+ years"),
which made it a must-cover row the letter could only meet by stretching. So:

  years_asked(text)      the least number of years a row asks for, or None when the
                         row is not a years row (code, from the wording)
  years_in(index, roles) how many years the given profile roles span (code, from
                         their dates)

Which roles count is the one judgement left to the model (``match_profile``'s
``years_from``): only roles doing the same kind of work the row asks years of, so five
years at a supermarket never count toward "2+ years of software development".
``guardrails.short_on_years`` then keeps such a row out of must-cover.
"""

from __future__ import annotations

import datetime
import re

_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
          "nine": 9, "ten": 10}
_NUM = r"(\d+(?:\.\d+)?|" + "|".join(_WORDS) + r")"
# "3+ years", "2-3 years", "2 – 5 yrs", "five plus years", "3 years+"
_YEARS_RE = re.compile(
    rf"\b{_NUM}\s*(?:\+|plus)?\s*(?:(?:-|–|—|to)\s*{_NUM}\s*)?\+?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
# A number of years that is not an amount of experience: "a 2-year contract", "within
# the last 2 years", "final year".
_NOT_AFTER = re.compile(r"^\W*(?:contract|old|term|course|degree|program|programme|warranty|fixed)\b", re.IGNORECASE)
_NOT_BEFORE = re.compile(r"\b(?:last|past|within|next|first|over the next|for)\s*$", re.IGNORECASE)
# One way among others to meet the row: "a degree ..., or 1-2 years' commercial experience".
_ALTERNATIVE = re.compile(r"\bor\s+(?:\w+\s+){0,2}$", re.IGNORECASE)
_EXPERIENCE = re.compile(r"\b(?:experience|experienced|commercial|professional|industry|working)\b", re.IGNORECASE)


def _number(token: str) -> float:
    return float(_WORDS.get(token.lower(), token))


def years_asked(text: str) -> float | None:
    """The least number of years of experience the row asks for ("2-3 years" -> 2), or
    None when it is not a years-of-experience row. A row that also offers another way
    to meet it ("a degree, or 1-2 years' experience") is not one: the years are optional."""
    if not text or not _EXPERIENCE.search(text):
        return None
    for m in _YEARS_RE.finditer(text):
        before, after = text[: m.start()], text[m.end():]
        if _NOT_AFTER.match(after) or _NOT_BEFORE.search(before) or _ALTERNATIVE.search(before):
            continue
        return _number(m.group(1))
    return None


def span_years(spans: list[tuple[datetime.date, datetime.date]]) -> float:
    """Years covered by the date ranges, overlaps counted once."""
    total, end_so_far = 0, None
    for start, end in sorted(spans):
        if end_so_far is not None and start < end_so_far:
            start = end_so_far
        if end > start:
            total += (end - start).days
            end_so_far = end
    return round(total / 365.25, 2)


def describe(years: float) -> str:
    """"about 3 months", "about 2.5 years", "none"."""
    if years <= 0:
        return "none"
    if years < 1:
        return f"about {max(1, round(years * 12))} months"
    return f"about {round(years, 1):g} years"
