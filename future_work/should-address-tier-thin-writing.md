# SHOULD ADDRESS tier: covers more rows, but writes them thinly

**What it is.** The cover-letter agent has a third requirement tier between MUST ADDRESS and MAY
USE: important mentions the profile backs. It is built and tested but **off**
(`LETTER_SHOULD_ADDRESS`, default `0`; `1` = supported and partial rows, `supported` = supported
rows only). With it on, the writer is asked to cover these rows and `check_requirements` blocks
when 2 or more are missing. Code: `app/llm/letter/guardrails.py` (`should_address`), the writer,
reviser and checker read it. Full record: docs/missed-req-optimise-plan.md (steps 5–6 and the
Decision log).

**Why it was put off (2026-12-04).** Two judged runs against a same-day control (c11):

| | Control c11 | `1` (c12) | `supported` (c13) |
|---|---|---|---|
| Tier rows per letter | 0 | 3.06 | 1.71 |
| Missed-row instances / letter | 0.82 | 0.26 | 0.62 |
| Weak examples + mix-ups (17 letters) | 8.5 | 22 | 19.5 |
| Points | 7.97 | 7.89 | 7.77 |

- The tier works on the rows it is given: judge-missed *supported* important mentions fell 7 → 1 in
  both arms. Partial rows are most of what's left (9 of 11 missed in c13, where they were outside
  the tier).
- But the writer squeezes the extra rows in: weak examples and mix-ups rise about as much as missed
  rows fall, so points come out level. Narrowing to supported rows hardly reduced that (22 → 19.5),
  so the thin writing comes from the pressure to cover more, not from partial rows.
- Background from E8 (same plan): 47 of 50 judge-missed rows were optional rows the checker never
  blocks on, so the misses come from what the writer is asked to cover, not from the check.

**What would have to change first.** A way to cover a row without a thin example. Ideas, untested:
- pair the tier with E5's example rules (docs/agent-optimisation-plan.md §8), so each covered row
  needs a concrete, correctly attributed example; run them together, against a same-day control;
- let a row be covered in a short skills clause ("I also bring X from Y") rather than its own
  example, if the standard counts that as addressed (check standard §4.1 first; don't change the
  standard under judge v1);
- cap the tier at the 1–2 rows with the strongest evidence instead of every important mention.

**How to run it again.** The switch, the checkpoint tooling and the pass rule are in place: set the
switch on the arm, write a same-day control, judge both together with judge v1 (A + B, ab-mean),
then `letter_lab.py checkpoint … --experiment E3` and `compare` against the control. About $5 of
Gemini per arm plus one judge panel. Each paid run needs the owner's go-ahead.
