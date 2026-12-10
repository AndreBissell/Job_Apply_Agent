# Compare c22 → c24

Written by `letter_lab.py compare --set v2 c22 c24` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c22** (D-A): run `dev-wf-a+dev-wf-b`, judged `wf-a-1` + `wf-b-1`.  
B = **c24** (E2): run `dev-flex-a+dev-flex-b`, judged `flex-a-1` + `flex-b-1`.

| Measure | Ads | A (c22) | B (c24) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.63 | 7.33 | -0.30 | within noise (T 0.56) | 4 / 2 / 11 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, today's prices | all 17 | $0.1440 | $0.0835 | -$0.0606 | beyond noise (T $0.0473) | 5 / 0 / 12 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, as recorded | all 17 | $0.1440 | $0.0835 | -$0.0606 | beyond noise (T $0.0473) | 5 / 0 / 12 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| Seconds / letter | all 17 | 163 | 546 | +383 | beyond noise (T 53) | 15 / 0 / 2 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |

### Decision zone (points, all paired ads)

Zone: **grey: neither a gain nor a harm**. All 17 ads: B − A -0.30, T 0.56; one-sided sign-flip p 0.788; without the biggest gain (`seek-95220951`) -0.53.
Noise: σ_j 0.492, the largest of same-input repeats 0.379 (34 df over 17 letters); c22's A/B gaps 0.492 (17 judged letters); c24's A/B gaps 0.264 (17 judged letters). σ_w 0.653 (from c19 vs c18). Judgings per letter: A 1, B 1.
Resting on a split in c22 (graders A and B gave different points): `seek-94890841`, `seek-95100426`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95219353`, `seek-95220951`.
Resting on a split in c24 (graders A and B gave different points): `seek-94904560`, `seek-95084704`, `seek-95100426`, `seek-95140202`, `seek-95205206`.

## 2. What changed

| | A (c22) | B (c24) |
|---|---|---|
| Experiment | D-A | E2 |
| Created | 2026-12-09T13:03:24 | 2026-12-10T12:16:45 |
| Note | Workflow engine instead of the agent, written the same day as the control c20 (agent on the same letter code). Points -0.09 (within noise), cost -$0.052 and -137 s (beyond noise). Kept below floor F10 (16 letters with no personal reason, limit 15; the control had 14, within noise): a personal reason is the writer's, not the engine's. Parent c7 by name: c21 (step 2b) is not in this branch's code. | Flex PayGo for every call in a background letter, same model, prompt and code as c22. Written 2026-12-09 (15 letters) and 2026-12-10 (2, half A resumed after 3e7ed22, whose only change reaching a letter is the 30-min Flex timeout; joined with --mixed-commits). 103 of 103 calls served by Flex, 0 fallbacks. Cost $0.0835 vs $0.144 (-42%; each call exactly half, the rest is the letters' different paths), time 546 s vs 163 s (3.3x). Points -0.30 vs c22 (CHECK, not WARN; no same-day control, within writer noise); -0.01 vs anchor c6. Kept below F1: one letter (seek-95100426) offers an internship as meeting a 2+ years row, graded high by A and low by B (mean 0.5): a writer slip of the years kind (c23's target), not Flex, which changes no prompt. Below F13: one letter at 342 words (limit 340), writer variation. Kept = the code merges with the setting off; the default is step 8. |
| Kept | yes | yes |
| Verdict | pass | pass |
| Rule (written before the run) | passes when, against the same-day control (c20), cost per letter and seconds per letter are both lower, and the gate v1 scorecard has no WARN on points (lines 2, 3) or untrue | passes when, against c22 (no same-day control: Flex changes the price, not the letter), (a) cost per letter <= $0.086 (60% of c22's $0.144), (b) >= 80% of the run's Gemini calls served by Flex, (c) all 17 letters return a draft and no run fails because of Flex, (e) the gate v1 scorecard has no WARN on points (lines 2, 3) or untrue; seconds per letter reported, not a pass/fail line (owner, 2026-12-09) |
| Parent | c7 | c22 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-wf-a+dev-wf-b` | `dev-flex-a+dev-flex-b` | yes |
| engine | `workflow` | `workflow` |  |
| commit | `f0241fb` | `1a8e3c9-dirty+3e7ed22-dirty` | yes |
| judge | `v1`: `wf-a-1` + `wf-b-1` on `claude-cli` | `v1`: `flex-a-1` + `flex-b-1` on `claude-cli` | yes |
| model, strong | `gemini-3.1-pro-preview` | `gemini-3.1-pro-preview` |  |
| model, mid | `gemini-3.8-flash` | `gemini-3.8-flash` |  |
| model, small | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |  |
| thinking, strong | `medium` | `medium` |  |
| thinking, mid | `medium` | `medium` |  |
| thinking, small | `low` | `low` |  |
| service tier | `standard` (0% of calls served by Flex) | `flex` (100% of calls served by Flex) | yes |
| price `gemini-3.1-flash-lite` | $0.25 / $1.50 / $0.025 | $0.25 / $1.50 / $0.025 |  |
| price `gemini-3.1-pro-preview` | $2.00 / $12.00 / $0.200 | $2.00 / $12.00 / $0.200 |  |
| price `gemini-3.8-flash` | $0.75 / $3.75 / $0.075 | $0.75 / $3.75 / $0.075 |  |

Comparable (must match, and does): set `v2`, split `dev`, judge `v1`, scorer `0f939b5e88ac`, estimator `ab-mean`, panel `AB`. Judgings per letter: A 1, B 1 (they may differ; T counts both). Answer keys: the same for every paired ad.

Prices: every model both runs used costs the same today as when it ran.

## 3. Problems per letter

Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per letter. Better = fewer points lost on that letter.

### All paired ads (17)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.44 | 0.09 | -0.35 | 0.44 | 0.13 | -0.31 | beyond noise (T 0.21) | 7 / 9 / 1 |
| `missed_row` | 1.00 | 1.35 | +0.35 | 0.77 | 1.15 | +0.38 | within noise (T 0.40) | 3 / 7 / 7 |
| `mix_up` | 0.21 | 0.15 | -0.06 | 0.10 | 0.07 | -0.03 | within noise (T 0.15) | 2 / 13 / 2 |
| `weak_example` | 0.24 | 0.59 | +0.35 | 0.18 | 0.40 | +0.22 | beyond noise (T 0.20) | 1 / 10 / 6 |
| `no_personal_reason` | 0.94 | 0.82 | -0.12 | 0.47 | 0.41 | -0.06 | within noise (T 0.12) | 3 / 13 / 1 |
| `too_long` | 0.00 | 0.06 | +0.06 | 0.00 | 0.06 | +0.06 | within noise (T 0.09) | 0 / 16 / 1 |
| `generic` | 0.97 | 1.00 | +0.03 | 0.29 | 0.30 | +0.01 | within noise (T 0.05) | 0 / 16 / 1 |
| `stock_phrasing` | 0.41 | 0.47 | +0.06 | 0.12 | 0.15 | +0.03 | within noise (T 0.07) | 4 / 8 / 5 |

### Relevant ads (0)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `missed_row` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `mix_up` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `weak_example` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `no_personal_reason` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `too_long` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `generic` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |
| `stock_phrasing` | — | — | — | — | — | — | no noise reference yet | 0 / 0 / 0 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0693 | $0.0359 | -$0.0334 | 45 | 140 | +95 |
| `revise_letter` | 0.5 → 0.7 | $0.0360 | $0.0252 | -$0.0108 | 24 | 94 | +70 |
| `check_claims` | 1.5 → 1.7 | $0.0260 | $0.0147 | -$0.0113 | 62 | 117 | +55 |
| `match_profile` | 1.0 → 1.0 | $0.0112 | $0.0067 | -$0.0045 | 28 | 105 | +77 |
| `check_requirements` | 1.4 → 1.6 | $0.0015 | $0.0010 | -$0.0006 | 4 | 87 | +84 |
| **all steps** | | $0.1440 | $0.0835 | -$0.0606 | 163 | 544 | +382 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95140202` | — → yes | 1 → 1 | 6.95 → 4.45 | -2.50 | $0.0845 → $0.0561 | 81 → 369 | `untrue` -0.5, `missed_row` +2, `mix_up` +0.5, `weak_example` +1, `no_personal_reason` -1, `stock_phrasing` +1; missed rows +R6 +R7 |
| `seek-95260505` | — → yes | 1 → 2 | 8.45 → 5.95 | -2.50 | $0.0919 → $0.1004 | 100 → 447 | `missed_row` +1, `weak_example` +1; missed rows +R4 |
| `seek-94932262` | — → yes | 2 → 2 | 8.20 → 6.45 | -1.75 | $0.1932 → $0.1027 | 155 → 569 | `missed_row` +2; missed rows +R7 +R8 |
| `seek-95085104` | — → no | 2 → 2 | 7.70 → 6.45 | -1.25 | $0.2377 → $0.0895 | 510 → 369 | `missed_row` +1, `stock_phrasing` -1; missed rows +R4 |
| `seek-95256463` | — → no | 1 → 3 | 9.45 → 8.20 | -1.25 | $0.0895 → $0.1343 | 176 → 1254 | `weak_example` +2, `no_personal_reason` +1, `stock_phrasing` -1 |
| `seek-95110025` | — → yes | 1 → 1 | 7.58 → 6.95 | -0.62 | $0.1062 → $0.0455 | 137 → 338 | `untrue` -0.5, `missed_row` +1.5; missed rows +R8 |
| `seek-95084704` | — → yes | 1 → 1 | 6.20 → 5.70 | -0.50 | $0.0867 → $0.0505 | 90 → 814 | `weak_example` +0.5, `stock_phrasing` +1 |
| `seek-95100426` | — → yes | 1 → 2 | 7.20 → 6.70 | -0.50 | $0.1032 → $0.1118 | 101 → 543 | `untrue` +0.5, `mix_up` -1, `stock_phrasing` -1; missed rows +R9 -R4 |
| `seek-95158567` | — → yes | 1 → 1 | 8.82 → 8.45 | -0.38 | $0.1289 → $0.0405 | 127 → 258 | `missed_row` +0.5 |
| `seek-95191929` | — → no | 1 → 1 | 9.20 → 8.95 | -0.25 | $0.0895 → $0.0479 | 77 → 551 | `stock_phrasing` +1 |
| `seek-95205206` | — → no | 2 → 1 | 9.20 → 8.95 | -0.25 | $0.1639 → $0.0373 | 244 → 203 | `mix_up` +0.5 |
| `seek-94890841` | — → yes | 3 → 3 | 5.95 → 5.95 | +0.00 | $0.3351 → $0.1804 | 267 → 769 | `untrue` -1, `missed_row` +2, `weak_example` +0.5, `no_personal_reason` -1; missed rows +R6 +R9 |
| `seek-94904560` | — → yes | 1 → 1 | 8.70 → 8.70 | +0.00 | $0.0974 → $0.0531 | 94 → 205 | `weak_example` +0.5, `no_personal_reason` -1 |
| `seek-95220494` | — → no | 1 → 3 | 7.70 → 7.95 | +0.25 | $0.0886 → $0.1245 | 78 → 1088 | `untrue` -1, `too_long` +1 |
| `seek-95364016` | — → no | 3 → 2 | 6.95 → 7.70 | +0.75 | $0.2406 → $0.0805 | 201 → 367 | `untrue` -1, `missed_row` -1, `weak_example` +1; missed rows -R2 |
| `seek-95219353` | — → yes | 1 → 2 | 6.70 → 8.95 | +2.25 | $0.0970 → $0.0990 | 148 → 796 | `untrue` -1.5, `missed_row` -1; missed rows -R11 |
| `seek-95220951` | — → no | 2 → 1 | 4.72 → 8.20 | +3.47 | $0.2149 → $0.0647 | 187 → 336 | `untrue` -1, `missed_row` -2, `mix_up` -1, `weak_example` -0.5, `generic` +0.5, `stock_phrasing` +1; missed rows -R6 -R8 -R10 |

## 6. Left out

- Only in A (c22), not paired: none
- Only in B (c24), not paired: none
- No draft on one side (a failed letter), not paired: none
- Relevant on one side only (in *all*, not in *relevant*): `seek-94932262`, `seek-95220494`, `seek-95110025`, `seek-95085104`, `seek-94890841`, `seek-95205206`, `seek-95220951`, `seek-95219353`, `seek-95256463`, `seek-95158567`, `seek-95260505`, `seek-95100426`, `seek-95084704`, `seek-95191929`, `seek-95364016`, `seek-94904560`, `seek-95140202`
- Cost at today's prices unknown (a model today's table doesn't list), left out of that row: none

## 7. How to read this

- **Judge measures (points, problems): T = 2 × √(Var ÷ n)**, with Var = 2 σ_w² + σ_j² (1/k_A + 1/k_B) (judge-noise plan § The decision rule). k = each side's judgings per letter, n = the paired ads in the row. σ_j is the largest of the pooled SD of every same-input repeat (the same letter, packet and panel shape judged again, across every checkpoint scored the same way) and, for points under `ab-mean`, each side's own A/B-gap estimate. σ_w (writer noise) comes from a writer + judge repeat; without one the label is provisional.
- Writer measures (cost, time, drafts): repeat check **c19 vs c18** (writer + judge: new letters written with the same settings, then judged; 17 paired letters).
- **The zone** (points, all paired ads): gain = B − A ≥ T, one-sided sign-flip p ≤ 0.05 and the mean still above 0 with the biggest gain left out; harm = B − A ≤ −T; grey = anything else. The relevant ads are a no-harm guard (B − A ≥ −T on them).
- A measure that never moved (σ = 0) shows *no noise reference yet*, never T = 0.
- **No conclusion from one letter.** The per-letter table says where to look; the means decide.
- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking billed as output, cached input at the cached price); *as recorded* is what was logged at the time.

## 8. Quality gate v1

`evals/results/v2/gate-v1.json` (docs/quality-gate-plan.md). **Warnings only**: nothing is refused; keeping a version is the owner's call (a version kept below a floor says why in its note).

Checkpoint: **c24**. Parent: c22. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c24 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c24 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0.5 | 0 | **BELOW** |
| F2 | Points, mean of all letters | 7.33 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 6.83 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 1.5 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 1.5 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 3 | ≤ 4 | OK |
| F7 | Missed important rows | 20 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 2.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 10 / 3.5 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 14 | ≤ 15 | OK |
| F11 | Generic, high | 0 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 2 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 1 / 1 | 0 / 0 | **BELOW** |
| F14 | Bad letters: below 6.0 / below 5.0 | 4 / 1 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 2 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 BELOW | the floor wins (§2) | **BELOW** |
| 2 | points, mean d, all letters | parent c22 | -0.30 over 17 ads | OK >= -0.25; WARN <= -0.5 | **CHECK** |
| 3 | points, mean d, relevant letters | parent c22 | no paired letters | OK >= -0.4; WARN <= -0.6 | n/a |
| 4 | points, mean d, all letters | anchor c6 | -0.01 over 17 ads (vs parent -0.30) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.26 over 17 ads (vs parent -0.31) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.46 over 17 ads (vs parent +0.38) | OK <= +0.25; WARN > +0.5 | **CHECK** |
| 6 | must-cover misses, total | anchor c6 | +1.00 over 17 ads (vs parent +2.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.21 over 17 ads (vs parent -0.03) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | +0.01 over 17 ads (vs parent +0.22) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.09 over 17 ads (vs parent -0.06) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 BELOW, F15 OK | the floor wins (§2) | **BELOW** |
| 10 | Cost and time | parent c22 | cost -$0.0606 (upper -$0.0381); time +383 s (upper +492 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | OK |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 2 floors: F1, F13**. Change warnings: CHECK on lines 2, 6.
