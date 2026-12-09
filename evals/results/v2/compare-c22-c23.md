# Compare c22 → c23

Written by `letter_lab.py compare --set v2 c22 c23` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c22** (D-A): run `dev-wf-a+dev-wf-b`, judged `wf-a-1` + `wf-b-1`.  
B = **c23** (D-A+2b): run `dev-wfy-a+dev-wfy-b`, judged `wfy-a-p1` + `wfy-b-p2` + `wfy-a-p3` + `wfy-b-p4` + `wfy-a-p5` + `wfy-b-p6` + `wfy-a-p7` + `wfy-b-p8` + `wfy-a-p9` + `wfy-a-p10`.

| Measure | Ads | A (c22) | B (c23) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.63 | 7.86 | +0.23 | within noise (T 0.56) | 11 / 1 / 5 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, today's prices | all 17 | $0.1440 | $0.1702 | +$0.0261 | within noise (T $0.0473) | 10 / 0 / 7 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, as recorded | all 17 | $0.1440 | $0.1702 | +$0.0261 | within noise (T $0.0473) | 10 / 0 / 7 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| Seconds / letter | all 17 | 163 | 219 | +56 | beyond noise (T 53) | 10 / 0 / 7 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |

### Decision zone (points, all paired ads)

Zone: **grey: neither a gain nor a harm**. All 17 ads: B − A +0.23, T 0.56; one-sided sign-flip p 0.232; without the biggest gain (`seek-95220951`) +0.10.
Noise: σ_j 0.492, the largest of same-input repeats 0.379 (34 df over 17 letters); c22's A/B gaps 0.492 (17 judged letters); c23's A/B gaps 0.127 (17 judged letters). σ_w 0.653 (from c19 vs c18). Judgings per letter: A 1, B 1.
Resting on a split in c22 (graders A and B gave different points): `seek-94890841`, `seek-95100426`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95219353`, `seek-95220951`.
Resting on a split in c23 (graders A and B gave different points): `seek-95084704`, `seek-95085104`, `seek-95140202`, `seek-95191929`, `seek-95256463`.

## 2. What changed

| | A (c22) | B (c23) |
|---|---|---|
| Experiment | D-A | D-A+2b |
| Created | 2026-12-09T13:03:24 | 2026-12-09T15:42:14 |
| Note | Workflow engine instead of the agent, written the same day as the control c20 (agent on the same letter code). Points -0.09 (within noise), cost -$0.052 and -137 s (beyond noise). Kept below floor F10 (16 letters with no personal reason, limit 15; the control had 14, within noise): a personal reason is the writer's, not the engine's. Parent c7 by name: c21 (step 2b) is not in this branch's code. | Workflow + years rows steps 2 and 2b (dc7444a, 8c8ae3d), written and judged 2026-12-09, judged in 10 panels as letters finished. Points +0.23 (within noise; the two years-only ads +1.80 and +2.23), untrue lower, but cost +$0.026 and +56 s a letter and revisions 8 -> 11: fails its rule. A same-day cost check of the workflow alone (63801ce, runs dev-wfc-a/-b, written, not judged) came out $0.143 and 163 s, the same as c22, so the rise is the change, not the day. Below F1: one high stretch on a non-years row (writer variation). Not kept; c22 stays the baseline. |
| Kept | yes | no |
| Verdict | pass | fail |
| Rule (written before the run) | passes when, against the same-day control (c20), cost per letter and seconds per letter are both lower, and the gate v1 scorecard has no WARN on points (lines 2, 3) or untrue | passes when, against c22 (the workflow alone, written 2026-12-08; no same-day judged control, owner's choice to save judging), revisions per letter and cost per letter are not higher, and the gate v1 scorecard has no WARN on points (lines 2, 3) or untrue |
| Parent | c7 | c22 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-wf-a+dev-wf-b` | `dev-wfy-a+dev-wfy-b` | yes |
| engine | `workflow` | `workflow` |  |
| commit | `f0241fb` | `8c8ae3d` | yes |
| judge | `v1`: `wf-a-1` + `wf-b-1` on `claude-cli` | `v1`: `wfy-a-p1` + `wfy-b-p2` + `wfy-a-p3` + `wfy-b-p4` + `wfy-a-p5` + `wfy-b-p6` + `wfy-a-p7` + `wfy-b-p8` + `wfy-a-p9` + `wfy-a-p10` on `claude-cli` | yes |
| model, strong | `gemini-3.1-pro-preview` | `gemini-3.1-pro-preview` |  |
| model, mid | `gemini-3.8-flash` | `gemini-3.8-flash` |  |
| model, small | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |  |
| thinking, strong | `medium` | `medium` |  |
| thinking, mid | `medium` | `medium` |  |
| thinking, small | `low` | `low` |  |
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
| `untrue` | 0.44 | 0.24 | -0.21 | 0.44 | 0.32 | -0.12 | within noise (T 0.21) | 7 / 8 / 2 |
| `missed_row` | 1.00 | 0.94 | -0.06 | 0.77 | 0.75 | -0.02 | within noise (T 0.40) | 6 / 7 / 4 |
| `mix_up` | 0.21 | 0.15 | -0.06 | 0.10 | 0.07 | -0.03 | within noise (T 0.15) | 3 / 12 / 2 |
| `weak_example` | 0.24 | 0.41 | +0.18 | 0.18 | 0.32 | +0.15 | within noise (T 0.20) | 1 / 10 / 6 |
| `no_personal_reason` | 0.94 | 0.74 | -0.21 | 0.47 | 0.37 | -0.10 | within noise (T 0.12) | 4 / 12 / 1 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.09) | 0 / 17 / 0 |
| `generic` | 0.97 | 0.94 | -0.03 | 0.29 | 0.29 | +0.00 | within noise (T 0.05) | 1 / 14 / 2 |
| `stock_phrasing` | 0.41 | 0.06 | -0.35 | 0.12 | 0.01 | -0.10 | beyond noise (T 0.07) | 7 / 9 / 1 |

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
| `generate_letter` | 1.0 → 1.0 | $0.0693 | $0.0726 | +$0.0033 | 45 | 45 | +0 |
| `revise_letter` | 0.5 → 0.6 | $0.0360 | $0.0482 | +$0.0122 | 24 | 32 | +8 |
| `check_claims` | 1.5 → 1.6 | $0.0260 | $0.0314 | +$0.0054 | 62 | 72 | +10 |
| `match_profile` | 1.0 → 1.0 | $0.0112 | $0.0161 | +$0.0049 | 28 | 56 | +28 |
| `check_requirements` | 1.4 → 1.6 | $0.0015 | $0.0018 | +$0.0003 | 4 | 14 | +10 |
| **all steps** | | $0.1440 | $0.1702 | +$0.0261 | 163 | 219 | +56 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95205206` | — | 2 → 1 | 9.20 → 6.20 | -3.00 | $0.1639 → $0.0723 | 244 → 67 | `untrue` +2, `no_personal_reason` -1 |
| `seek-95085104` | — | 2 → 1 | 7.70 → 6.70 | -1.00 | $0.2377 → $0.0824 | 510 → 79 | `missed_row` +1, `mix_up` -0.5, `stock_phrasing` -1; missed rows +R4 |
| `seek-95158567` | — | 1 → 1 | 8.82 → 8.20 | -0.62 | $0.1289 → $0.0941 | 127 → 93 | `untrue` +1, `missed_row` -0.5; missed rows -R11 |
| `seek-95256463` | — | 1 → 2 | 9.45 → 8.95 | -0.50 | $0.0895 → $0.1687 | 176 → 188 | `weak_example` +1, `no_personal_reason` +0.5, `stock_phrasing` -1 |
| `seek-95191929` | — | 1 → 1 | 9.20 → 9.05 | -0.15 | $0.0895 → $0.0980 | 77 → 158 | — |
| `seek-94890841` | — | 3 → 3 | 5.95 → 5.95 | +0.00 | $0.3351 → $0.3135 | 267 → 265 | `untrue` -1, `missed_row` +1, `weak_example` +0.5, `stock_phrasing` -1; missed rows +R6 |
| `seek-94932262` | — | 2 → 1 | 8.20 → 8.45 | +0.25 | $0.1932 → $0.1068 | 155 → 108 | `stock_phrasing` -1 |
| `seek-95084704` | — | 1 → 2 | 6.20 → 6.45 | +0.25 | $0.0867 → $0.1692 | 90 → 157 | `missed_row` -1, `weak_example` +0.5, `stock_phrasing` +1; missed rows -R5 |
| `seek-95260505` | — | 1 → 1 | 8.45 → 8.70 | +0.25 | $0.0919 → $0.0973 | 100 → 96 | `missed_row` -1, `weak_example` +1, `no_personal_reason` -1; missed rows -R3 |
| `seek-95364016` | — | 3 → 1 | 6.95 → 7.20 | +0.25 | $0.2406 → $0.1041 | 201 → 245 | `missed_row` -1; missed rows -R2 |
| `seek-94904560` | — | 1 → 1 | 8.70 → 9.20 | +0.50 | $0.0974 → $0.0948 | 94 → 496 | `no_personal_reason` -1 |
| `seek-95100426` | — | 1 → 1 | 7.20 → 7.70 | +0.50 | $0.1032 → $0.1309 | 101 → 113 | `untrue` -0.5, `missed_row` +1, `mix_up` -1, `stock_phrasing` -1; missed rows +R9 |
| `seek-95140202` | — | 1 → 3 | 6.95 → 7.45 | +0.50 | $0.0845 → $0.3475 | 81 → 335 | `untrue` -1, `mix_up` +0.5, `weak_example` +0.5 |
| `seek-95110025` | — | 1 → 1 | 7.58 → 8.20 | +0.62 | $0.1062 → $0.1347 | 137 → 109 | `untrue` -0.5, `missed_row` +0.5, `no_personal_reason` -1; missed rows +R8 -R5 |
| `seek-95220494` | — | 1 → 2 | 7.70 → 9.50 | +1.80 | $0.0886 → $0.2012 | 78 → 187 | `untrue` -1, `generic` -1, `stock_phrasing` -1 |
| `seek-95219353` | — | 1 → 3 | 6.70 → 8.70 | +2.00 | $0.0970 → $0.3369 | 148 → 330 | `untrue` -1.5, `missed_row` -1, `mix_up` +1, `stock_phrasing` -1; missed rows -R11 |
| `seek-95220951` | — | 2 → 3 | 4.72 → 6.95 | +2.23 | $0.2149 → $0.3407 | 187 → 697 | `untrue` -1, `mix_up` -1, `weak_example` -0.5, `generic` +0.5; missed rows -R6 |

## 6. Left out

- Only in A (c22), not paired: none
- Only in B (c23), not paired: none
- No draft on one side (a failed letter), not paired: none
- Relevant on one side only (in *all*, not in *relevant*): none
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

Checkpoint: **c23**. Parent: c22. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c23 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c23 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 1 | 0 | **BELOW** |
| F2 | Points, mean of all letters | 7.86 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | no value | ≥ 6.5 | no value |
| F4 | Untrue claims, all levels | 4 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 3 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 1 | ≤ 4 | OK |
| F7 | Missed important rows | 15 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 2.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 7 / 4 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 12.5 | ≤ 15 | OK |
| F11 | Generic, high | 0.5 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 1 / 0 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 2 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 BELOW | the floor wins (§2) | **BELOW** |
| 2 | points, mean d, all letters | parent c22 | +0.23 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c22 | no paired letters | OK >= -0.4; WARN <= -0.6 | n/a |
| 4 | points, mean d, all letters | anchor c6 | +0.52 over 17 ads (vs parent +0.23) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.07 over 17 ads (vs parent -0.12) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.07 over 17 ads (vs parent -0.02) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | must-cover misses, total | anchor c6 | -1.00 over 17 ads (vs parent +0.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.21 over 17 ads (vs parent -0.03) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.06 over 17 ads (vs parent +0.15) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.04 over 17 ads (vs parent -0.10) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c22 | cost +$0.0261 (upper +$0.0640); time +56 s (upper +124 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 1 floor: F1**. Change warnings: WARN on line 10.
