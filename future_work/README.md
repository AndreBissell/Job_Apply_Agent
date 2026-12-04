# Future work

This folder holds tasks we decided to put off. Each one came up while building something
else and wasn't important enough at that stage to do straight away. Instead of losing the
idea, it's written down here with enough context to pick it up later.

Nothing in here is planned or scheduled. An item is a note that says "worth doing,
not now", plus why it was put off and what doing it would involve.

## How to use it

- **One file per task.** Name it after the task, in kebab-case, e.g.
  `voice-toggle-and-comparison.md`.
- **Each file says:** what the task is, when and why it was put off, what it depends on,
  and roughly how to do it. Write it so someone with no memory of the conversation can
  start on it.
- **Add it to the index below** with one line.
- **When you start an item,** move it into the real plan (e.g.
  `docs/cover-letter-loop-plan.md`) or CLAUDE.md's Now section, then delete the file
  here and its index line. If you decide not to do it, delete it and note why in the
  relevant plan's decision log.

## Index

| Task | Put off | Waiting on |
|---|---|---|
| [Voice toggle + comparison](voice-toggle-and-comparison.md): make the writing-sample personalisation switchable, then test whether it makes letters sound more like you without making them worse | 2026-10-03 | The cover-letter agent being finished (Phase 6+) |
| [check_claims leaks](check-claims-leaks.md): the fact-checker passes invented attachments ("I have included a link to a video"), "daily" frequency claims and "apply my skills in X" for a listed-only skill | 2026-10-04 | The user's go-ahead to tune letters again |
| [Company research](research-company.md): a `research_company` tool using Gemini with Google Search grounding for employer facts when the ad has few; recruiter-posted ads are the risk | 2026-10-01 (out of Phase 9 2026-10-04) | Nothing technical; an experiment, worth it if `specific_detail` keeps failing on thin ads |
| [Letter framing + addressing](letter-framing-and-addressing.md): address a contact the ad names instead of "Dear Hiring Manager", and tune who the writer pictures it is writing to | 2026-10-01 (out of Phase 9 2026-10-04) | The user's go-ahead to tune letter wording again |
| [Learn from edits](learn-from-edits.md): turn the user's edits to generated letters into confirmed style notes the writer reads next time | 2026-10-04 (out of Phase 9) | Wording go-ahead, and enough edited letters to learn from |
| [Quick Apply `user` keywords](quick-apply-user-keywords.md): licence, portfolio-link and interview-availability wordings slip past the keyword filter to layer 5; a plain `skill_yes_no` strategy | 2026-10-05 | Nothing; a judgement call on the patterns |
| [Quick Apply draft follow-ups](quick-apply-draft-followups.md): re-measure the "note for the candidate" prompt fix (~$0.19), per-part 9b view vs 9c draft on compound skills, padding, a no-call answer for no-trace skills | 2026-10-05 | Spend go-ahead; wording go-ahead for item 3 |
| [AI-screener metric](ai-screener-metric.md): a different-family model reads only the ad + letter and scores fit, so "communicated fit" (screener score minus the real match score) shows fit the letter never says; secondary because AI screeners favour AI text | 2026-10-23 | The v2 letter metrics built and a graded baseline |
| [Gap-bridging tick](gap-bridging-tick.md): split `missed_important` into "has it, didn't say it" and "lacks it, but didn't bridge it with related experience or a growth line" | 2026-10-29 | The v2 baseline; changing the grading standard after stage 8 means recalibrating the judge |
| [Grading standard: next version](grading-standard-next-version.md): three rule questions from the owner's review of `pts-check-1` (generic = links target this employer; example rungs for non-software jobs and the absent-stronger-example blind spot; an answer to an ad instruction isn't filler), plus a per-flag untrue check | 2026-11-05 | Fresh letters (test split) and a new judge version |
| [Faster letters](second-worker-and-faster-letters.md): the measured per-step seconds of an ~8 min letter and the levers for each (the second worker for scoring, once part 1 here, was built 2026-11-23: docs/second-worker-plan.md) | 2026-11-20 | Nothing technical; letter-changing speed levers go through docs/agent-optimisation-plan.md |
| [Gemini prompt caching](gemini-prompt-caching.md): `cached_tokens` is always 0, so the implicit prefix cache the prompts were ordered for never saves anything | 2026-10-04 | Nothing; do before the trial ends (~2026-12-30) |
| [Seek capture live checks](seek-capture-live-checks.md): the unverified classification fallback selectors, and search-card `location` / `discovered_query` that were never seen populated | 2026-09-21 / 2026-10-02 | A live Seek session the owner drives |
| [Prefilter whole-phrase gaps](prefilter-whole-phrase-gaps.md): exact-name matching reports false gaps ("Typescript Programming" vs TypeScript) that go into the match prompt | 2026-10-16 | A measurement first: it changes scores |
| [Same-day baseline draw](same-day-baseline-draw.md): write c6's and c7's settings fresh on one day, to tell a run-day effect (c8 came out +0.70 over c7 with no change) from a lucky c6 on missed rows | 2026-12-03 | Optional; the owner's spend go-ahead (~$8 + 68 judge calls), before 2026-12-30 |
| [style_lint gap-led pattern](style-lint-gap-led-pattern.md): "While my X rather than Y" slips past the gap-led sentence check | 2026-10-04 | Nothing; fits the optimisation work |
| [SHOULD ADDRESS tier: thin writing](should-address-tier-thin-writing.md): the off-by-default tier (`LETTER_SHOULD_ADDRESS`) cut missed rows by up to two thirds, but weak examples and mix-ups rose as much, so points stayed level (E3, c12 / c13) | 2026-12-04 | A way to cover a row without a thin example (E5's example rules, or a capped tier); a same-day judged run |
| [Strict checker on supported rows](checker-strict-on-supported-rows.md): E8's `strict` test failed mostly on partial rows; a version strict on supported rows only | 2026-12-03 | Only worth it if the checker comes to block on many more rows |
| [match_profile stable G rows](match-profile-stable-gap-rows.md): 9 rows the key calls gaps are marked backed (mostly partial) in every E1 run; tool over-crediting or a strict key? | 2026-12-03 | Free; the owner's row-by-row call |
