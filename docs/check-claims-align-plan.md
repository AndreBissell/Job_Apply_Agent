# check_claims aligned with the judge (E6, widened)

**Status:** DRAFT v0.1, 2026-12-02. Plan only: nothing built, nothing run. Starts after E4 arm 3 is
judged and the owner has decided the writer default (plans/writer-thinking/plan.md). Every paid step
needs the owner's go-ahead.

**Relation to E6:** docs/optimisation-map.md E6 is "check_claims catches soft stretches" (a replay on
judged letters, no judge). This plan widens it: rather than adding one rule, check_claims takes the
judge's whole definition of a true claim, so it should flag less where it is stricter than the judge
and more where it is laxer.

## Goal

Make check_claims judge a sentence the way judge v1 does (grading-standard-v2 §5 and §7.2), so that:
- sentences the judge accepts are no longer flagged, so the reviser stops cutting them (fewer missed
  requirements);
- sentences the judge calls a stretch are flagged before the letter is finished (fewer untrue claims).

Win condition: on the dev split, untrue claims a letter go down, missed high rows do not go up, and
cost a letter rises by no more than 10%.

## Context (verified against the code and stored runs, 2026-12-02)

**What the three checkers do today.**

| | match_profile | check_claims | Judge v1 (Opus, CLI) |
|---|---|---|---|
| Question | Can this *requirement* be backed? | Is this *sentence* true? | Is this sentence true? Is each row explicitly answered? |
| Labels | supported / partial / gap | supported / overstated / unsupported / not_a_claim | supported / stretch / fabricated / employer_fact_not_in_ad, each **low or high** |
| Inference | Allowed (a neighbouring activity can back a row) | "Be strict: the source must say it, at the same level" | Paraphrase is fine if it keeps the same activity, scope and audience |
| Sees | profile, requirements | profile, ad, letter, writer's claims list | profile, ad, letter, the owner's answer key |
| Severity | n/a | every flag blocks equally | low costs 1.0 point, high 2.5 (`letter_points.py`) |
| Tier | mid (Gemini 3.8 Flash) | mid (`CLAIMS_TIER`) | Opus via the pinned CLI |

**Where check_claims is stricter than the judge.** It has none of the judge's allowances:
- a summary sentence that sums up the examples told right after it is `supported` (owner, 2026-10-29);
- naming a listed core language as used on a described project, where that is plausible, is
  `supported`;
- understating is fine.

**Where check_claims is laxer than the judge.** It has no rule for:
- a skill placed in the wrong experience (by naming it, or by the paragraph it sits in);
- a method, process or soft skill in action added to real work (made-up example: the entry says Liam
  "built the Acme booking app", the letter says he built it "by applying rigorous design standards").
  Its self-description rule ("supported when the
  profile shows work that reasonably demonstrates it") passes these;
- a fact carried by a sentence of interest (the `not_a_claim` outlet lets it skip them);
- an employer acronym spelled out from the model's own knowledge.

The judge also counts something check_claims doesn't: self-assessment adjectives on a listed skill
("strong SQL skills") are not claims for the judge, but check_claims treats self-descriptions as claims.

**What the stored runs show** (c6 = `dev-agent-v1`, E4 arm 1, E4 arm 2; free analysis, 2026-12-02):
- check_claims flagged 14 sentences in 43 letters (about 0.3 a letter). Read against the judge's §5
  (Claude's reading, not a judge run): about 7 the judge would also flag, about 4 it likely would
  not (a listed core language on a project; a summary sentence; a natural summary of real scope; one
  coin flip on a must-cover row), and about 3 borderline. The coin flip is the one that cost a high
  missed row in arm 2 (95085104 R4).
- The judge graded 35 of those letters (1 to 8 gradings each). **17 sentences** were flagged untrue by at
  least half of a letter's gradings, all `low` and none `fabricated`. **check_claims had passed the final
  draft of every one** (the only exception is a single grading of a letter whose final draft failed at
  the draft limit). 19 of the 35 letters were flagged by no grading.
- So overall check_claims is **laxer** than the judge, and stricter only in a few narrow places.
- match_profile agrees with the answer key on about 86% of rows. When it differs it is mostly more
  lenient (about a quarter of the key's gaps come out `partial`), and it is noisy (95085104 R4:
  `partial` in c6, `supported` in arm 2, same input). It is not a good source of truth for wording.

**Points arithmetic for a sentence that is the only answer to a must-cover row:** cut it = missed
high row, −1.5. Keep it and the judge says supported = 0. Keep it and the judge says stretch = high
untrue, −2.5. Readiness link (arm 3's form) = 0. So the checker should send these to a rewrite,
never to a cut.

**What already exists:**
- `guardrails.must_cover` and `guardrails.listing_only` are the same functions the judge's packet
  flags come from (`grading_panel.py` imports them), so check_claims can work out levels with the
  judge's own definitions, from the run's own requirements.
- `letter_lab.py plant` already re-runs check_claims on stored states (`start_run` + `execute_tool`);
  a replay command can copy that pattern.
- The reviser (revise.py `_HOW_TO_FIX["claims"]`, arm 3) already says: rewrite rather than cut when
  the sentence addresses a MUST ADDRESS row. Arm 3 deferred "a code tag linking claims issues to rows"
  until a run showed the reviser still cutting. This plan supplies that tag (D6).
- Suite baseline: 2374 tests collected with the `.venv` Python (2026-12-02, arm 3's working tree);
  recount before the first code change.

## Decisions (OPEN until the owner answers)

- **D1. How close to the judge? Proposed: copy the claims rules word for word, nothing else.** Copy
  §5 (the labels table, the stretch list, the summary-sentence, wrong-experience, listed-skill-wording,
  stretch-or-fabricated and gap-claim rulings) and §7.2 (levels) into the check_claims prompt. Leave
  out §4 (requirements; check_requirements' job), §6 (recruiter checklist) and §7.3 onward. Reword
  only where the judge's text points at things check_claims doesn't have ("the reference checklist"
  becomes "the requirements list").
- **D2. Labels. Proposed: the judge's labels**, `supported` / `stretch` / `fabricated` /
  `employer_fact_not_in_ad`, plus `not_a_claim` kept as an audited outlet, with one change: a
  sentence of interest that carries a fact about the candidate is a claim (the judge flagged these).
  `level` (low / high) and `requirement` (row id or null) added, as in the judge's answer.
- **D3. What blocks? Proposed: every non-supported claim blocks, as today.** A low stretch still costs
  1.0 point, and a revision costs about $0.05. The alternative (only high blocks, low becomes a
  warning) is cheaper but leaves points on the table. Revisit if drafts a letter rise past the cost bar.
- **D4. Levels from the production requirements**, since there is no answer key in production: rows
  and statuses from match_profile, must-cover from `guardrails.must_cover`, listing-only from
  `guardrails.listing_only`. A gap row claimed as had is `fabricated`. Accepted risk: match_profile's
  noise sometimes gives the wrong level.
- **D5. Tier. Proposed: stay on mid.** Caution: Gemini 4 Hydrogen, given the whole standard, caught
  25% of untrue claims against Opus's 89% (neon-judge plan). If calibration (step 4) misses its recall
  bar on mid, a `strong` arm is the next option (its own go-ahead, about 4× the cost per call).
- **D6. Tell the reviser how to fix each issue.** Each issue names its row when it has one, and its
  fix: "the only answer to must-cover R4: rewrite as the backed fact plus a readiness link naming the
  ask; do not cut" vs "side sentence: reword to what the entry says, or cut". This is a change to
  check_claims' issue text only. The reviser prompt stays as arm 3 left it.
- **D7. Drift guard.** A test reads evals/grading-standard-v2.md and checks that every copied block in
  the check_claims prompt still appears there word for word (after the D1 rewording map). If the
  standard ever moves to a new version, the test fails and forces a deliberate update.
- **D8. Who labels the 14 cut sentences? Proposed: the owner** (free, about 10 minutes), as
  supported / stretch / fabricated, before the calibration runs. Claude's reading above is not the
  truth. The 17 judge-flagged sentences and the 19 clean letters already have judge labels.

## Constraints (what not to touch)

- Judge v1 is frozen: no change to grading-standard-v2.md, the worked examples, judge-v1.json or
  grading_panel.py's judging. The copy goes one way only, standard → checker. Never edit the standard
  to match the checker.
- check_claims stage 1 (bad pointers, invented links) and the code rule "supported needs a pointer
  that resolves" stay as they are.
- Keep the outputs other code reads: `Check(passed, issues, warnings)` and the summary keys that
  guardrails.py, outcome.py and registry.py use. New fields are additions only.
- No change to match_profile, check_requirements, the writer prompt (generate.py) or the reviser
  prompt (revise.py). E4 arm 3 owns those. One change at a time.
- The test split stays closed. Measure on dev only.
- Public repo: replay reports with letter quotes go to gitignored evals/work/v2/. Only counts go to
  evals/results/v2/. No profile or letter text in this doc or in tests (tests use fake people and
  employers).
- No paid model call in tests (stub LLM). Each paid step below waits for the owner's go-ahead.

## Steps

0. **Before starting:** arm 3 judged and the writer default decided. The owner labels the 14 cut
   sentences (D8). The owner answers D1 to D8.
1. **Replay tool (free to build).** `letter_lab.py claims-replay <run> [--drafts final|flagged]
   [--repeat N] --label <tag>`: re-runs check_claims on stored drafts (the `plant` pattern). It scores
   them against the labelled set: the judge's flags and clean letters from the panels' answers, plus
   the owner's labels for the 14. It matches sentences by quote overlap and reports per-sentence
   verdicts (gitignored) and counts (results).
2. **Control replay, current checker (paid, small).** Once on the labelled set: 35 final letters +
   14 flagged drafts = 49 calls, about $1. Gives the current checker's numbers on exactly this set.
3. **Build the change (free).** Prompt (D1, D2), schema (+ `level`, `requirement`), `judge_claims`
   gets the requirements block (D4), `assess` maps labels to blocking issues (D3) with fix text (D6),
   drift-guard test (D7). Tests with the stub: label mapping, levels, the issue text, the drift guard,
   the old output keys unchanged.
4. **Calibration replay, new checker (paid, small).** The same 49 drafts, **2 repeats** (Gemini
   verdicts flip between identical runs): 98 calls, about $2.50 (the prompt grows by about 1,500
   tokens). Pass bars, written now, met in **each** repeat:
   - recall: flags **≥ 9 of the 17** judge-flagged sentences (control: about 0);
   - false alarms: fails **≤ 3 of the 19** judge-clean letters;
   - over-strict: passes all but at most one of the cut sentences the owner labelled `supported`,
     and still flags all but at most one of those labelled stretch or fabricated;
   - levels: agreement with the judge's levels reported, not a bar.
   If it fails, stop and report. A `strong` arm (D5) needs its own go-ahead.
5. **Writer run (paid).** The same 9 dev ads as E4's arms, on whatever writer setup is the default
   after E4. Run with the new checker, judged by grader A, one letter at a time. About $2 Gemini + 9
   judge calls. Pass rule (proposed; the owner confirms before the run), against that default's
   judged result on the same 9 ads:
   - letters flagged untrue (A) no more than the baseline, and untrue issues a letter lower;
   - missed high rows no more than the baseline;
   - points not below the baseline by more than 0.24 (judge noise on 9 ads, one grader);
   - cost a letter ≤ baseline + 10%; drafts a letter and time reported.
   Provisional (9 ads, one grader, writer noise unmeasured); the closed test split is the real check later.
6. **Decide.** If kept, the new checker becomes the code default (no env switch). The result goes into
   the E6 row of docs/optimisation-map.md and into PROGRESS.md.

**Total paid:** about $3.50 for the replays + about $2 and 9 judge calls for the run.

## Risks

- **Flash may not apply Opus's rules the way Opus does** (the Hydrogen result). Step 4 measures this
  before any letter is written.
- **More flags mean more revisions and more cost.** E4 arm 2 already went from 1.78 to 2.11 drafts a
  letter. Step 5's cost bar watches this; D3's alternative is the fallback.
- **Levels rest on match_profile, not the owner's key** (D4), so some high/low calls will be wrong.
  A wrong level only changes the fix text (D6), not whether the sentence blocks.
- **Shared blind spots.** If the checker and the judge use the same rules, a gap in the rules is a
  gap in both. They are still different models, and the owner's labels stay the truth.
- **Teaching to the test.** The copied rules are the owner's general rulings, not fixes for
  particular dev letters, so this fits "writer rules target a general failure". The closed test
  split is the guard.

## Done when

- [ ] D1 to D8 answered by the owner and recorded in the Decision log.
- [ ] Suite baseline recounted before the first code change.
- [ ] `claims-replay` built, with tests (stub LLM), and run as the control (step 2).
- [ ] check_claims changed per D1 to D7, with new tests: label mapping, levels from must-cover and
      only-support, gap claimed as had is fabricated, issue fix text, the drift guard, the old output
      keys still present.
- [ ] The ENTIRE suite passes (`.venv` Python). No existing test weakened: none deleted, skipped,
      xfailed or loosened; every changed test listed here with its reason.
- [ ] Calibration (step 4) run, result and verdict against the written bars recorded.
- [ ] If calibration passed: writer run judged (step 5), verdict recorded, a few letters read by eye.
- [ ] Result in docs/optimisation-map.md (E6) and PROGRESS.md; CLAUDE.md's Now section updated.

## Decision log

- 2026-12-02. Plan drafted after the free three-way comparison (match_profile / check_claims / judge)
  done for E4 arm 2's missed rows. Owner: write the plan now, implement after arm 3 is finished.
