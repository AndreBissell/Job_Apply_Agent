# Compare c6 → c7

Written by `letter_lab.py compare --set v2 c6 c7` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c6** (baseline): run `dev-agent-v1`, judged `rep-1` + `key2-rep-1` and `rep-2` + `key2-rep-2` and `rep-3` + `key2-rep-3`, averaged.  
B = **c7** (E4): run `dev-agent-think-med-g4a+dev-agent-think-med-g4b`, judged `think-med-g4a-1` + `think-med-g4b-1`.

| Measure | Ads | A (c6) | B (c7) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.34 | 7.22 | -0.12 | within noise (T 0.21)† | 6 / 0 / 11 |
|  | relevant 10 | 7.28 | 7.23 | -0.05 | within noise (T 0.28)† | 4 / 0 / 6 |
| $ / letter, today's prices | all 17 | $0.2581 | $0.1564 | -$0.1017 | no noise reference yet | 4 / 0 / 13 |
|  | relevant 10 | $0.2869 | $0.1483 | -$0.1387 | no noise reference yet | 1 / 0 / 9 |
| $ / letter, as recorded | all 17 | $0.2581 | $0.1564 | -$0.1017 | no noise reference yet | 4 / 0 / 13 |
|  | relevant 10 | $0.2869 | $0.1483 | -$0.1387 | no noise reference yet | 1 / 0 / 9 |
| Seconds / letter | all 17 | 487 | 205 | -282 | no noise reference yet | 2 / 0 / 15 |
|  | relevant 10 | 497 | 199 | -298 | no noise reference yet | 0 / 0 / 10 |

† provisional: judge noise only (same-input repeats and each side's A/B gaps); writer noise is not measured yet (it needs a writer + judge repeat, judge-noise plan step 7).

### Decision zone (points, all paired ads)

Zone: **grey: neither a gain nor a harm**. All 17 ads: B − A -0.12, T 0.21; one-sided sign-flip p 0.639; without the biggest gain (`seek-95205206`) -0.26.
Relevant guard (10 ads, B − A ≥ −T): **holds** (B − A -0.05, T 0.28).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c6's A/B gaps 0.308 (51 judged letters); c7's A/B gaps 0.317 (17 judged letters). σ_w not measured yet (provisional: judge noise only). Judgings per letter: A 3, B 1.
Resting on a split in c6 (graders A and B gave different points): `seek-94890841`, `seek-94904560`, `seek-94932262`, `seek-95084704`, `seek-95085104`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95191929`, `seek-95205206`, `seek-95219353`, `seek-95220951`, `seek-95256463`, `seek-95364016`.
Resting on a split in c7 (graders A and B gave different points): `seek-95085104`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95256463`, `seek-95260505`, `seek-95364016`.

## 2. What changed

| | A (c6) | B (c7) |
|---|---|---|
| Experiment | baseline | E4 |
| Created | 2026-12-01T16:08:48 | 2026-12-02T21:51:59 |
| Note | baseline, key v2 (step 5): 6 changed letters re-judged 3 times | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 |
| Kept | yes | yes |
| Verdict | none | pass |
| Rule (written before the run) | — | points >= 6.98; untrue high = 0; letters flagged untrue <= 8; stock phrasing high <= 6 (all 17 dev ads, grader A, vs c6) |
| Parent | c0 | c6 |
| Repeats (A/A of) | — | — |
| Replaces | c5 | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-agent-v1` | `dev-agent-think-med-g4a+dev-agent-think-med-g4b` | yes |
| engine | `agent` | `agent` |  |
| commit | `b423842` (typed in) | `4ee5a98-dirty` | yes |
| judge | `v1`: `rep-1` + `key2-rep-1` and `rep-2` + `key2-rep-2` and `rep-3` + `key2-rep-3`, averaged on `claude-cli` / `claude-cli` / `claude-cli` | `v1`: `think-med-g4a-1` + `think-med-g4b-1` on `claude-cli` | yes |
| model, strong | `gemini-3.1-pro-preview` | `gemini-3.1-pro-preview` |  |
| model, mid | `gemini-3.8-flash` | `gemini-3.8-flash` |  |
| model, small | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |  |
| thinking, strong | `high` (typed in) | `medium` | yes |
| thinking, mid | `medium` (typed in) | `medium` | yes |
| thinking, small | `low` (typed in) | `low` | yes |
| price `gemini-3.1-flash-lite` | $0.25 / $1.50 / $0.025 | $0.25 / $1.50 / $0.025 |  |
| price `gemini-3.1-pro-preview` | $2.00 / $12.00 / $0.200 | $2.00 / $12.00 / $0.200 |  |
| price `gemini-3.8-flash` | $0.75 / $3.75 / $0.075 | $0.75 / $3.75 / $0.075 |  |

Comparable (must match, and does): set `v2`, split `dev`, judge `v1`, scorer `0f939b5e88ac`, estimator `ab-mean`, panel `AB`. Judgings per letter: A 3, B 1 (they may differ; T counts both). Answer keys: the same for every paired ad.

Prices: every model both runs used costs the same today as when it ran.

## 3. Problems per letter

Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per letter. Better = fewer points lost on that letter.

### All paired ads (17)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.39 | 0.41 | +0.02 | 0.39 | 0.41 | +0.02 | within noise (T 0.12)† | 6 / 7 / 4 |
| `missed_row` | 0.79 | 1.35 | +0.56 | 0.68 | 1.08 | +0.40 | beyond noise (T 0.12)† | 3 / 5 / 9 |
| `mix_up` | 0.49 | 0.12 | -0.37 | 0.28 | 0.06 | -0.23 | beyond noise (T 0.09)† | 7 / 9 / 1 |
| `weak_example` | 0.52 | 0.56 | +0.04 | 0.39 | 0.40 | +0.01 | within noise (T 0.09)† | 5 / 9 / 3 |
| `no_personal_reason` | 0.65 | 0.88 | +0.24 | 0.32 | 0.44 | +0.12 | no noise reference yet (same-input repeats never moved) | 0 / 13 / 4 |
| `too_long` | 0.04 | 0.06 | +0.02 | 0.02 | 0.03 | +0.01 | within noise (T 0.03)† | 1 / 15 / 1 |
| `generic` | 0.91 | 1.00 | +0.09 | 0.29 | 0.32 | +0.03 | beyond noise (T 0.02)† | 0 / 14 / 3 |
| `stock_phrasing` | 0.76 | 0.18 | -0.59 | 0.28 | 0.04 | -0.24 | no noise reference yet (same-input repeats never moved) | 12 / 5 / 0 |

† provisional: judge noise only (same-input repeats and each side's A/B gaps); writer noise is not measured yet (it needs a writer + judge repeat, judge-noise plan step 7).

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.30 | 0.25 | -0.05 | 0.30 | 0.25 | -0.05 | within noise (T 0.15)† | 4 / 4 / 2 |
| `missed_row` | 1.00 | 1.65 | +0.65 | 0.86 | 1.27 | +0.41 | beyond noise (T 0.16)† | 3 / 1 / 6 |
| `mix_up` | 0.53 | 0.15 | -0.38 | 0.28 | 0.07 | -0.21 | beyond noise (T 0.12)† | 5 / 4 / 1 |
| `weak_example` | 0.48 | 0.60 | +0.12 | 0.34 | 0.45 | +0.11 | within noise (T 0.12)† | 2 / 5 / 3 |
| `no_personal_reason` | 0.60 | 0.80 | +0.20 | 0.30 | 0.40 | +0.10 | no noise reference yet (same-input repeats never moved) | 0 / 8 / 2 |
| `too_long` | 0.03 | 0.00 | -0.03 | 0.02 | 0.00 | -0.02 | within noise (T 0.04)† | 1 / 9 / 0 |
| `generic` | 0.98 | 1.00 | +0.02 | 0.29 | 0.30 | +0.00 | within noise (T 0.02)† | 0 / 9 / 1 |
| `stock_phrasing` | 0.80 | 0.10 | -0.70 | 0.33 | 0.03 | -0.30 | no noise reference yet (same-input repeats never moved) | 8 / 2 / 0 |

† provisional: judge noise only (same-input repeats and each side's A/B gaps); writer noise is not measured yet (it needs a writer + judge repeat, judge-noise plan step 7).

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.1178 | $0.0647 | -$0.0531 | 143 | 47 | -96 |
| `revise_letter` | 0.7 → 0.5 | $0.0795 | $0.0356 | -$0.0440 | 53 | 23 | -30 |
| `check_claims` | 1.6 → 1.5 | $0.0307 | $0.0281 | -$0.0026 | 73 | 44 | -29 |
| `orchestrate` | 10.0 → 9.2 | $0.0159 | $0.0143 | -$0.0016 | 128 | 49 | -79 |
| `match_profile` | 1.0 → 1.0 | $0.0123 | $0.0122 | -$0.0001 | 40 | 24 | -15 |
| `check_requirements` | 1.6 → 1.4 | $0.0019 | $0.0016 | -$0.0003 | 12 | 17 | +5 |
| **all steps** | | $0.2581 | $0.1564 | -$0.1017 | 448 | 204 | -244 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95364016` | no | 1 → 1 | 7.78 (7.7, 7.7, 7.95) → 5.45 | -2.33 | $0.1431 → $0.0844 | 1016 → 127 | `untrue` +1.83, `no_personal_reason` +1 |
| `seek-94932262` | yes | 2 → 2 | 8.57 (8.7, 8.325, 8.7) → 6.45 | -2.12 | $0.2905 → $0.2188 | 398 → 250 | `untrue` +1, `missed_row` +1.83; missed rows +R5 |
| `seek-94890841` | yes | 2 → 2 | 5.87 (6.2, 5.95, 5.45) → 4.70 | -1.17 | $0.3208 → $0.2472 | 947 → 337 | `untrue` -0.17, `missed_row` +1.5, `mix_up` -0.83, `weak_example` +2, `stock_phrasing` -1; missed rows +R6 +R9 -R5 |
| `seek-95191929` | no | 1 → 1 | 8.48 (8.4, 8.4, 8.65) → 7.40 | -1.08 | $0.1650 → $0.1034 | 200 → 143 | `untrue` +1, `too_long` +0.67, `stock_phrasing` -1 |
| `seek-95220951` | no | 2 → 3 | 6.20 (5.45, 6.95, 6.2) → 5.20 | -1.00 | $0.2415 → $0.3656 | 391 → 417 | `missed_row` +1.5, `mix_up` -1; missed rows +R10 |
| `seek-95100426` | yes | 2 → 2 | 8.95 (8.95, 8.95, 8.95) → 7.95 | -1.00 | $0.2980 → $0.1900 | 316 → 240 | `missed_row` +1, `mix_up` +1, `stock_phrasing` -1; missed rows +R4 |
| `seek-95220494` | no | 3 → 1 | 9.00 (9, 9, 9) → 8.20 | -0.80 | $0.4158 → $0.0951 | 487 → 152 | `missed_row` +1, `generic` +1; missed rows +R7 |
| `seek-94904560` | yes | 1 → 1 | 8.78 (8.7, 8.7, 8.95) → 8.20 | -0.58 | $0.1443 → $0.0858 | 857 → 157 | `weak_example` +0.17 |
| `seek-95256463` | no | 2 → 1 | 8.80 (8.6, 8.95, 8.85) → 8.32 | -0.48 | $0.2570 → $0.1161 | 832 → 162 | `untrue` -0.17, `missed_row` +0.5, `weak_example` -0.17, `no_personal_reason` +1, `generic` +0.33, `stock_phrasing` -1; missed rows +R11 |
| `seek-95110025` | yes | 2 → 1 | 7.58 (7.575, 7.2, 7.95) → 7.20 | -0.38 | $0.3327 → $0.0931 | 416 → 162 | `missed_row` +0.5, `mix_up` -1, `weak_example` +1, `stock_phrasing` -1; missed rows +R4 +R8 -R6 |
| `seek-95219353` | yes | 3 → 1 | 8.28 (8.45, 8.45, 7.95) → 8.20 | -0.08 | $0.4520 → $0.1172 | 600 → 153 | `untrue` +0.83, `missed_row` -1, `mix_up` -1, `no_personal_reason` +1; missed rows -R11 |
| `seek-95158567` | yes | 1 → 1 | 7.25 (7.35, 7.2, 7.2) → 7.95 | +0.70 | $0.1609 → $0.1074 | 176 → 150 | `untrue` -0.5, `missed_row` +1, `weak_example` -1, `no_personal_reason` +1, `generic` +0.17, `stock_phrasing` -1; missed rows +R11 |
| `seek-95140202` | yes | 1 → 2 | 5.12 (5.2, 4.7, 5.45) → 6.20 | +1.08 | $0.2282 → $0.2340 | 456 → 275 | `untrue` -1, `missed_row` +3, `mix_up` -1.33, `weak_example` -1, `stock_phrasing` -1; missed rows +R2 +R7 +R8 |
| `seek-95084704` | yes | 1 → 1 | 6.33 (6.575, 6.2, 6.2) → 7.70 | +1.38 | $0.1712 → $0.0896 | 204 → 131 | `missed_row` -0.83, `mix_up` -0.67, `too_long` -0.33, `stock_phrasing` -1; missed rows +R6 -R5 -R8 |
| `seek-95260505` | yes | 3 → 1 | 6.03 (5.7, 6.7, 5.7) → 7.70 | +1.67 | $0.4705 → $0.0995 | 602 → 134 | `untrue` -0.67, `missed_row` -0.5, `stock_phrasing` -1 |
| `seek-95085104` | no | 1 → 3 | 4.70 (4.7, 4.2, 5.2) → 6.70 | +2.00 | $0.1986 → $0.3061 | 214 → 359 | `mix_up` -1.5, `stock_phrasing` -1 |
| `seek-95205206` | no | 1 → 1 | 7.03 (7.7, 7.2, 6.2) → 9.20 | +2.17 | $0.0968 → $0.1052 | 171 → 133 | `untrue` -1.83, `weak_example` -0.33 |

## 6. Left out

- Only in A (c6), not paired: none
- Only in B (c7), not paired: none
- No draft on one side (a failed letter), not paired: none
- Relevant on one side only (in *all*, not in *relevant*): none
- Cost at today's prices unknown (a model today's table doesn't list), left out of that row: none

## 7. How to read this

- **Judge measures (points, problems): T = 2 × √(Var ÷ n)**, with Var = 2 σ_w² + σ_j² (1/k_A + 1/k_B) (judge-noise plan § The decision rule). k = each side's judgings per letter, n = the paired ads in the row. σ_j is the largest of the pooled SD of every same-input repeat (the same letter, packet and panel shape judged again, across every checkpoint scored the same way) and, for points under `ab-mean`, each side's own A/B-gap estimate. σ_w (writer noise) comes from a writer + judge repeat; without one the label is provisional.
- Writer measures (cost, time, drafts): no noise reference yet: that needs a writer + judge repeat (new letters written with the same settings), such as E3's control arm.
- **The zone** (points, all paired ads): gain = B − A ≥ T, one-sided sign-flip p ≤ 0.05 and the mean still above 0 with the biggest gain left out; harm = B − A ≤ −T; grey = anything else. The relevant ads are a no-harm guard (B − A ≥ −T on them).
- A measure that never moved (σ = 0) shows *no noise reference yet*, never T = 0.
- **No conclusion from one letter.** The per-letter table says where to look; the means decide.
- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking billed as output, cached input at the cached price); *as recorded* is what was logged at the time.

## 8. Quality gate v1

`evals/results/v2/gate-v1.json` (docs/quality-gate-plan.md). **Warnings only**: nothing is refused; keeping a version is the owner's call (a version kept below a floor says why in its note).

Checkpoint: **c7**. Parent: c6. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c7 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c7 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0 | 0 | OK |
| F2 | Points, mean of all letters | 7.22 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 7.23 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 7 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 5.5 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 1.5 | ≤ 4 | OK |
| F7 | Missed important rows | 21.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 2 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 9.5 / 4 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 15 | ≤ 15 | OK |
| F11 | Generic, high | 1 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 3 / 1 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 1 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 OK | the floor wins (§2) | OK |
| 2 | points, mean d, all letters | parent c6 | -0.12 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c6 | -0.05 over 10 ads | OK >= -0.4; WARN <= -0.6 | OK |
| 4 | points, mean d, all letters | anchor c6 | -0.12 over 17 ads | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | +0.02 over 17 ads | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.40 over 17 ads | OK <= +0.25; WARN > +0.5 | **CHECK** |
| 6 | must-cover misses, total | anchor c6 | -0.50 over 17 ads | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.23 over 17 ads | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | +0.01 over 17 ads | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.12 over 17 ads | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c6 | cost -$0.1017 (upper -$0.0556); time -282 s (upper -185 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | OK |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **all floors met**. Change warnings: CHECK on line 6.
