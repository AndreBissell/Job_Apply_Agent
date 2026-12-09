# Years-only rows, done cheaply

**What:** take a job ad's "years of experience" rows off the must-cover list when the profile's
role dates fall short, but only rows that ask for time and nothing else ("3+ years' experience
in software engineering"). Do it with as little extra model work as possible.

**Why it was put off (2026-12-09):** the full years change (steps 2 + 2b, branch
`revision-optimisation-2`) was judged on the workflow as checkpoint c23 and not kept. It cost
+$0.026 and +56 s a letter against the workflow alone (a same-day cost check ruled out the run
day). Points were +0.23 (within noise), but most of the gain came from the two ads whose row
asked only for years: +1.80 and +2.23, each with fewer untrue claims. Most of the extra cost
came from `match_profile` doing new work for every ad (choosing which roles count, splitting
off the skill a years row names) and from longer writer briefs. Details:
docs/workflow-default-plan.md, Decision log, 2026-12-09 (c23).

**Idea:** keep the part that earned the gain, drop the part that costs:
- Spot a years-only row in code (a pattern for "N+ years" with nothing after it beyond a
  generic field), and count the profile's years from role dates in code (`years.py` on
  `revision-optimisation-2` already does the counting).
- Leave rows that also name a skill as they are today: no skill split, no new
  `match_profile` output, no change to the writer's brief for them.

**Depends on:** nothing technical. A paid experiment (Gemini + judge v1) with the owner's
go-ahead, measured against a same-day control on the workflow engine.
