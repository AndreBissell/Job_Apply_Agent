# check_requirements: a strict test on supported rows only

**What it is.** `check_requirements` decides whether the letter addressed each must-cover row. A
`strict` variant (the judge's "addressed" test from standard §4.1, in our own words) is built and
tested behind `LETTER_CHECK_VARIANT=strict` (default `control`). The idea here is a narrower
version: apply the strict test to **supported** rows only and keep today's test on partial rows.

**Why it was put off (2026-12-03, E8 in docs/missed-req-optimise-plan.md).** `strict` on the small
model halved the checker's false passes (19 → 8–10 of 336 rows) but raised false fails 10 → 41,
and 28 of those 41 were partial rows: honest "related experience" framing is hard to tell from
"related work, not linked to the ask". On mid it rejected about half of all rows. More important,
only 3 of the 50 judge-missed rows were must-cover rows (the only ones the checker blocks on), so
even a perfect checker saves about 2 missed rows a run. The lever for missed rows is what the
writer is asked to cover (see should-address-tier-thin-writing.md), not the check.

**When it might be worth it.** Only if a later change makes the checker block on many more rows
(for example a tier that's kept), so its false passes start to matter.

**How.** In `check_requirements.py`, choose the prompt per row by status (or mark partial rows
`(PARTIAL)` with an instruction to use the lenient test on them). Re-use `letter_lab.py req-check`
on the 51 judged dev letters: about $0.20 a run, no judge. The pass rule from E8 step 4 applies
(false passes ≤ 9.25, false fails ≤ 27.9, run-to-run agreement ≥ 90%).
