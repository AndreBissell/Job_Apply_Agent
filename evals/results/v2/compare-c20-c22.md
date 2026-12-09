# Compare c20 → c22

Written by `letter_lab.py compare --set v2 c20 c22` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c20** (E7): run `dev-main-a+dev-main-b`, judged `main-a-1` + `main-b-1`.  
B = **c22** (D-A): run `dev-wf-a+dev-wf-b`, judged `wf-a-1` + `wf-b-1`.

| Measure | Ads | A (c20) | B (c22) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.71 | 7.63 | -0.09 | within noise (T 0.56) | 7 / 2 / 8 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, today's prices | all 17 | $0.1961 | $0.1440 | -$0.0520 | beyond noise (T $0.0473) | 4 / 0 / 13 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| $ / letter, as recorded | all 17 | $0.1961 | $0.1440 | -$0.0520 | beyond noise (T $0.0473) | 4 / 0 / 13 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |
| Seconds / letter | all 17 | 300 | 163 | -137 | beyond noise (T 53) | 3 / 0 / 14 |
|  | relevant 0 | — | — | — | no noise reference yet | 0 / 0 / 0 |

### Decision zone (points, all paired ads)

Zone: **grey: neither a gain nor a harm**. All 17 ads: B − A -0.09, T 0.56; one-sided sign-flip p 0.596; without the biggest gain (`seek-95158567`) -0.25.
Noise: σ_j 0.492, the largest of same-input repeats 0.379 (34 df over 17 letters); c20's A/B gaps 0.340 (17 judged letters); c22's A/B gaps 0.492 (17 judged letters). σ_w 0.653 (from c19 vs c18). Judgings per letter: A 1, B 1.
Resting on a split in c20 (graders A and B gave different points): `seek-94890841`, `seek-95084704`, `seek-95085104`, `seek-95100426`, `seek-95158567`, `seek-95205206`, `seek-95260505`.
Resting on a split in c22 (graders A and B gave different points): `seek-94890841`, `seek-95100426`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95219353`, `seek-95220951`.

## 2. What changed

| | A (c20) | B (c22) |
|---|---|---|
| Experiment | E7 | D-A |
| Created | 2026-12-09T13:02:19 | 2026-12-09T13:03:24 |
| Note | Same-day control (2026-12-08) for step 2b and for D-A: main's letter code, agent engine (branch rev2-control, 6b28130). | Workflow engine instead of the agent, written the same day as the control c20 (agent on the same letter code). Points -0.09 (within noise), cost -$0.052 and -137 s (beyond noise). Kept below floor F10 (16 letters with no personal reason, limit 15; the control had 14, within noise): a personal reason is the writer's, not the engine's. Parent c7 by name: c21 (step 2b) is not in this branch's code. |
| Kept | no | yes |
| Verdict | none | pass |
| Rule (written before the run) | — | passes when, against the same-day control (c20), cost per letter and seconds per letter are both lower, and the gate v1 scorecard has no WARN on points (lines 2, 3) or untrue |
| Parent | c7 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-main-a+dev-main-b` | `dev-wf-a+dev-wf-b` | yes |
| engine | `agent` | `workflow` | yes |
| commit | `6b28130` | `f0241fb` | yes |
| judge | `v1`: `main-a-1` + `main-b-1` on `claude-cli` | `v1`: `wf-a-1` + `wf-b-1` on `claude-cli` | yes |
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
| `untrue` | 0.24 | 0.44 | +0.21 | 0.32 | 0.44 | +0.12 | within noise (T 0.21) | 3 / 7 / 7 |
| `missed_row` | 0.94 | 1.00 | +0.06 | 0.75 | 0.77 | +0.02 | within noise (T 0.40) | 4 / 8 / 5 |
| `mix_up` | 0.09 | 0.21 | +0.12 | 0.04 | 0.10 | +0.06 | within noise (T 0.15) | 0 / 14 / 3 |
| `weak_example` | 0.53 | 0.24 | -0.29 | 0.38 | 0.18 | -0.21 | beyond noise (T 0.20) | 6 / 9 / 2 |
| `no_personal_reason` | 0.82 | 0.94 | +0.12 | 0.41 | 0.47 | +0.06 | within noise (T 0.12) | 1 / 13 / 3 |
| `too_long` | 0.06 | 0.00 | -0.06 | 0.03 | 0.00 | -0.03 | within noise (T 0.09) | 1 / 16 / 0 |
| `generic` | 0.94 | 0.97 | +0.03 | 0.30 | 0.29 | -0.01 | within noise (T 0.05) | 1 / 15 / 1 |
| `stock_phrasing` | 0.12 | 0.41 | +0.29 | 0.04 | 0.12 | +0.07 | within noise (T 0.07) | 1 / 11 / 5 |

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
| `generate_letter` | 1.0 → 1.0 | $0.0676 | $0.0693 | +$0.0017 | 47 | 45 | -2 |
| `revise_letter` | 0.8 → 0.5 | $0.0583 | $0.0360 | -$0.0222 | 34 | 24 | -10 |
| `check_claims` | 1.8 → 1.5 | $0.0394 | $0.0260 | -$0.0134 | 66 | 62 | -4 |
| `match_profile` | 1.0 → 1.0 | $0.0121 | $0.0112 | -$0.0009 | 24 | 28 | +4 |
| `check_requirements` | 1.8 → 1.4 | $0.0020 | $0.0015 | -$0.0004 | 12 | 4 | -8 |
| `orchestrate` | 10.6 → 0.0 | $0.0168 | $0.0000 | -$0.0168 | 117 | 0 | -117 |
| **all steps** | | $0.1961 | $0.1440 | -$0.0520 | 299 | 163 | -137 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95220951` | no → — | 2 → 2 | 8.00 → 4.72 | -3.28 | $0.2345 → $0.2149 | 324 → 187 | `untrue` +1, `missed_row` +1, `mix_up` +1, `weak_example` +0.5, `generic` +0.5; missed rows +R6 +R7 |
| `seek-95100426` | yes → — | 2 → 1 | 8.95 → 7.20 | -1.75 | $0.2418 → $0.1032 | 302 → 101 | `untrue` +0.5, `missed_row` +1, `mix_up` +0.5, `no_personal_reason` +1; missed rows +R4 |
| `seek-95219353` | yes → — | 3 → 1 | 8.20 → 6.70 | -1.50 | $0.3447 → $0.0970 | 453 → 148 | `untrue` +0.5, `missed_row` +1, `stock_phrasing` +1; missed rows +R11 |
| `seek-95220494` | no → — | 3 → 1 | 9.20 → 7.70 | -1.50 | $0.3273 → $0.0886 | 376 → 78 | `untrue` +1, `stock_phrasing` +1 |
| `seek-95084704` | yes → — | 1 → 1 | 7.33 → 6.20 | -1.12 | $0.1069 → $0.0867 | 199 → 90 | `missed_row` +1.5; missed rows +R5 |
| `seek-95364016` | no → — | 1 → 3 | 7.95 → 6.95 | -1.00 | $0.0831 → $0.2406 | 170 → 201 | `untrue` +1 |
| `seek-95140202` | yes → — | 2 → 1 | 7.20 → 6.95 | -0.25 | $0.2013 → $0.0845 | 285 → 81 | `untrue` +1, `missed_row` -2, `mix_up` +0.5; missed rows -R7 -R8 |
| `seek-95110025` | yes → — | 1 → 1 | 7.70 → 7.58 | -0.12 | $0.1069 → $0.1062 | 164 → 137 | `untrue` -0.5, `missed_row` +1.5, `weak_example` -1, `no_personal_reason` +1; missed rows +R5 +R6 |
| `seek-94932262` | yes → — | 3 → 2 | 8.20 → 8.20 | +0.00 | $0.2672 → $0.1932 | 414 → 155 | — |
| `seek-95260505` | yes → — | 2 → 1 | 8.45 → 8.45 | +0.00 | $0.2434 → $0.0919 | 596 → 100 | `missed_row` +0.5; missed rows +R3 -R4 |
| `seek-95085104` | no → — | 3 → 2 | 7.20 → 7.70 | +0.50 | $0.3262 → $0.2377 | 392 → 510 | `missed_row` -0.5, `stock_phrasing` +1; missed rows -R7 |
| `seek-95191929` | no → — | 1 → 1 | 8.40 → 9.20 | +0.80 | $0.1186 → $0.0895 | 207 → 77 | `weak_example` -1 |
| `seek-94904560` | yes → — | 2 → 1 | 7.45 → 8.70 | +1.25 | $0.1993 → $0.0974 | 398 → 94 | `missed_row` -1, `weak_example` -1, `no_personal_reason` +1; missed rows -R6 |
| `seek-94890841` | yes → — | 2 → 3 | 4.70 → 5.95 | +1.25 | $0.2175 → $0.3351 | 332 → 267 | `untrue` +0.5, `missed_row` -2, `weak_example` -0.5, `stock_phrasing` +1; missed rows -R6 -R9 |
| `seek-95256463` | no → — | 1 → 1 | 8.20 → 9.45 | +1.25 | $0.1243 → $0.0895 | 184 → 176 | `weak_example` -1, `no_personal_reason` -1, `too_long` -1, `stock_phrasing` +1 |
| `seek-95205206` | no → — | 1 → 2 | 7.70 → 9.20 | +1.50 | $0.1005 → $0.1639 | 156 → 244 | `untrue` -0.5, `weak_example` -1 |
| `seek-95158567` | yes → — | 1 → 1 | 6.33 → 8.82 | +2.50 | $0.0894 → $0.1289 | 148 → 127 | `untrue` -1 |

## 6. Left out

- Only in A (c20), not paired: none
- Only in B (c22), not paired: none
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

Checkpoint: **c22**. Parent: c20. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c22 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c22 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0 | 0 | OK |
| F2 | Points, mean of all letters | 7.63 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | no value | ≥ 6.5 | no value |
| F4 | Untrue claims, all levels | 7.5 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 7 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 0.5 | ≤ 4 | OK |
| F7 | Missed important rows | 16.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 3.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 4 / 2 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 16 | ≤ 15 | **BELOW** |
| F11 | Generic, high | 0 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 1 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 2 / 1 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 1 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 OK | the floor wins (§2) | OK |
| 2 | points, mean d, all letters | parent c20 | -0.09 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c20 | no paired letters | OK >= -0.4; WARN <= -0.6 | n/a |
| 4 | points, mean d, all letters | anchor c6 | +0.29 over 17 ads (vs parent -0.09) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | +0.05 over 17 ads (vs parent +0.12) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.09 over 17 ads (vs parent +0.02) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | must-cover misses, total | anchor c6 | -1.50 over 17 ads (vs parent -0.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.18 over 17 ads (vs parent +0.06) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.21 over 17 ads (vs parent -0.21) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.15 over 17 ads (vs parent +0.06) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c20 | cost -$0.0520 (upper -$0.0159); time -137 s (upper -84 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | OK |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 1 floor: F10**. Change warnings: none.
