# Compare c7 → c12

Written by `letter_lab.py compare --set v2 c7 c12` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c7** (E4): run `dev-agent-think-med-g4a+dev-agent-think-med-g4b`, judged `think-med-g4a-1` + `think-med-g4b-1`.  
B = **c12** (E3): run `dev-agent-e3-tier-a+dev-agent-e3-tier-b`, judged `e3-tier-a-1` + `e3-tier-b-1`.

| Measure | Ads | A (c7) | B (c12) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.22 | 7.89 | +0.67 | beyond noise (T 0.51) | 12 / 1 / 4 |
|  | relevant 10 | 7.23 | 7.51 | +0.29 | within noise (T 0.66) | 7 / 0 / 3 |
| $ / letter, today's prices | all 17 | $0.1564 | $0.2135 | +$0.0571 | beyond noise (T $0.0480) | 11 / 0 / 6 |
|  | relevant 10 | $0.1483 | $0.2183 | +$0.0700 | beyond noise (T $0.0625) | 8 / 0 / 2 |
| $ / letter, as recorded | all 17 | $0.1564 | $0.2135 | +$0.0571 | beyond noise (T $0.0480) | 11 / 0 / 6 |
|  | relevant 10 | $0.1483 | $0.2183 | +$0.0700 | beyond noise (T $0.0625) | 8 / 0 / 2 |
| Seconds / letter | all 17 | 205 | 298 | +94 | beyond noise (T 67) | 13 / 0 / 4 |
|  | relevant 10 | 199 | 299 | +100 | beyond noise (T 87) | 8 / 0 / 2 |

### Decision zone (points, all paired ads)

Zone: **gain**. All 17 ads: B − A +0.67, T 0.51; one-sided sign-flip p 0.034; without the biggest gain (`seek-95220951`) +0.48.
Relevant guard (10 ads, B − A ≥ −T): **holds** (B − A +0.29, T 0.66).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c7's A/B gaps 0.317 (17 judged letters); c12's A/B gaps 0.167 (17 judged letters). σ_w 0.638 (from c8 vs c7). Judgings per letter: A 1, B 1.
Resting on a split in c7 (graders A and B gave different points): `seek-95085104`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95256463`, `seek-95260505`, `seek-95364016`.
Resting on a split in c12 (graders A and B gave different points): `seek-94932262`, `seek-95084704`, `seek-95260505`, `seek-95364016`.

## 2. What changed

| | A (c7) | B (c12) |
|---|---|---|
| Experiment | E4 | E3 |
| Created | 2026-12-02T21:51:59 | 2026-12-04T10:48:38 |
| Note | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 | E3 tier on (LETTER_SHOULD_ADDRESS=1), supported + partial important mentions; vs c11: missed rows 0.82 -> 0.26/letter (7 better, 2 worse) PASS, points -0.08 PASS, untrue 3 -> 2 PASS, weak + mix-up 8.5 -> 22 FAIL (cap 11.5), 0 over 340 words and cost +$0.028 PASS. Fails guard 3 only: plan says one retry with the tier narrowed to supported rows |
| Kept | yes | no |
| Verdict | pass | fail |
| Rule (written before the run) | points >= 6.98; untrue high = 0; letters flagged untrue <= 8; stock phrasing high <= 6 (all 17 dev ads, grader A, vs c6) | E3 arm vs same-day control (c11), all of: 1) missed-row instances per letter at most half the control's, at least 6 ads better and at most 2 worse; 2) points not below the control by more than gate v1 line 2's threshold; 3) untrue instances at most control + 2, weak examples + mix-ups at most control + 3; 4) no letter over 340 words, cost per letter at most control + $0.03 |
| Parent | c6 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-agent-think-med-g4a+dev-agent-think-med-g4b` | `dev-agent-e3-tier-a+dev-agent-e3-tier-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `4ee5a98-dirty` | `45777dd` | yes |
| judge | `v1`: `think-med-g4a-1` + `think-med-g4b-1` on `claude-cli` | `v1`: `e3-tier-a-1` + `e3-tier-b-1` on `claude-cli` | yes |
| model, strong | `gemini-3.1-pro-preview` | `gemini-3.1-pro-preview` |  |
| model, mid | `gemini-3.8-flash` | `gemini-3.8-flash` |  |
| model, small | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |  |
| thinking, strong | `medium` | `medium` |  |
| thinking, mid | `medium` | `medium` |  |
| thinking, small | `low` | `low` |  |
| price `gemini-3.1-flash-lite` | $0.25 / $1.50 / $0.025 | $0.25 / $1.50 / $0.025 |  |
| price `gemini-3.1-pro-preview` | $2.00 / $12.00 / $0.200 | $2.00 / $12.00 / $0.200 |  |
| price `gemini-3.8-flash` | $0.75 / $3.75 / $0.075 | $0.75 / $3.75 / $0.075 |  |
| switch `LETTER_CHECK_TIER` | unknown | `small` | yes |
| switch `LETTER_CHECK_VARIANT` | unknown | `control` | yes |
| switch `LETTER_MATCH_VARIANT` | unknown | `control` | yes |
| switch `LETTER_SHOULD_ADDRESS` | unknown | `1` | yes |

Comparable (must match, and does): set `v2`, split `dev`, judge `v1`, scorer `0f939b5e88ac`, estimator `ab-mean`, panel `AB`. Judgings per letter: A 1, B 1 (they may differ; T counts both). Answer keys: the same for every paired ad.

Prices: every model both runs used costs the same today as when it ran.

## 3. Problems per letter

Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per letter. Better = fewer points lost on that letter.

### All paired ads (17)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.41 | 0.12 | -0.29 | 0.41 | 0.16 | -0.25 | within noise (T 0.47) | 6 / 9 / 2 |
| `missed_row` | 1.35 | 0.26 | -1.09 | 1.08 | 0.24 | -0.84 | beyond noise (T 0.36) | 11 / 4 / 2 |
| `mix_up` | 0.12 | 0.53 | +0.41 | 0.06 | 0.26 | +0.21 | beyond noise (T 0.11) | 0 / 11 / 6 |
| `weak_example` | 0.56 | 0.76 | +0.21 | 0.40 | 0.56 | +0.16 | within noise (T 0.28) | 3 / 7 / 7 |
| `no_personal_reason` | 0.88 | 0.91 | +0.03 | 0.44 | 0.46 | +0.01 | within noise (T 0.11) | 1 / 15 / 1 |
| `too_long` | 0.06 | 0.03 | -0.03 | 0.03 | 0.01 | -0.01 | within noise (T 0.07) | 1 / 15 / 1 |
| `generic` | 1.00 | 0.94 | -0.06 | 0.32 | 0.31 | -0.01 | within noise (T 0.04) | 1 / 15 / 1 |
| `stock_phrasing` | 0.18 | 0.35 | +0.18 | 0.04 | 0.10 | +0.06 | within noise (T 0.06) | 2 / 10 / 5 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.25 | 0.10 | -0.15 | 0.25 | 0.17 | -0.07 | within noise (T 0.61) | 3 / 6 / 1 |
| `missed_row` | 1.65 | 0.45 | -1.20 | 1.27 | 0.41 | -0.86 | beyond noise (T 0.47) | 7 / 1 / 2 |
| `mix_up` | 0.15 | 0.70 | +0.55 | 0.07 | 0.35 | +0.28 | beyond noise (T 0.14) | 0 / 5 / 5 |
| `weak_example` | 0.60 | 1.00 | +0.40 | 0.45 | 0.70 | +0.25 | within noise (T 0.36) | 2 / 3 / 5 |
| `no_personal_reason` | 0.80 | 0.85 | +0.05 | 0.40 | 0.42 | +0.03 | within noise (T 0.14) | 1 / 8 / 1 |
| `too_long` | 0.00 | 0.05 | +0.05 | 0.00 | 0.03 | +0.03 | within noise (T 0.09) | 0 / 9 / 1 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.05) | 0 / 10 / 0 |
| `stock_phrasing` | 0.10 | 0.30 | +0.20 | 0.03 | 0.10 | +0.07 | within noise (T 0.08) | 1 / 6 / 3 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `revise_letter` | 0.5 → 0.9 | $0.0356 | $0.0752 | +$0.0396 | 23 | 50 | +27 |
| `generate_letter` | 1.0 → 1.0 | $0.0647 | $0.0674 | +$0.0027 | 47 | 50 | +3 |
| `check_claims` | 1.5 → 1.9 | $0.0281 | $0.0374 | +$0.0094 | 44 | 61 | +18 |
| `orchestrate` | 9.2 → 11.1 | $0.0143 | $0.0180 | +$0.0038 | 49 | 101 | +52 |
| `match_profile` | 1.0 → 1.0 | $0.0122 | $0.0131 | +$0.0009 | 24 | 24 | -1 |
| `check_requirements` | 1.4 → 1.9 | $0.0016 | $0.0022 | +$0.0006 | 17 | 11 | -6 |
| **all steps** | | $0.1564 | $0.2135 | +$0.0571 | 204 | 297 | +93 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95084704` | yes | 1 → 2 | 7.70 → 4.95 | -2.75 | $0.0896 → $0.2717 | 131 → 291 | `untrue` +1, `missed_row` -2, `mix_up` +1, `weak_example` +2, `too_long` +0.5, `stock_phrasing` +1; missed rows -R2 -R6 |
| `seek-94932262` | yes | 2 → 2 | 6.45 → 5.58 | -0.88 | $0.2188 → $0.2022 | 250 → 350 | `untrue` -1, `missed_row` +0.5, `mix_up` +1, `weak_example` +1, `stock_phrasing` -1; missed rows +R1b +R7 -R8 |
| `seek-95256463` | no | 1 → 2 | 8.32 → 7.95 | -0.37 | $0.1161 → $0.2322 | 162 → 305 | `untrue` +1, `missed_row` -0.5, `weak_example` -1, `stock_phrasing` +1; missed rows -R11 |
| `seek-95110025` | yes | 1 → 2 | 7.20 → 6.95 | -0.25 | $0.0931 → $0.2176 | 162 → 489 | `missed_row` -1, `mix_up` +2, `no_personal_reason` +1; missed rows -R4 -R5 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 9.20 | +0.00 | $0.1052 → $0.0767 | 133 → 115 | — |
| `seek-94904560` | yes | 1 → 1 | 8.20 → 8.45 | +0.25 | $0.0858 → $0.1172 | 157 → 165 | `stock_phrasing` +1 |
| `seek-95219353` | yes | 1 → 3 | 8.20 → 8.45 | +0.25 | $0.1172 → $0.2758 | 153 → 371 | `untrue` -1, `missed_row` +1; missed rows +R11 |
| `seek-95085104` | no | 3 → 2 | 6.70 → 7.20 | +0.50 | $0.3061 → $0.2073 | 359 → 266 | `untrue` -1, `missed_row` -1, `mix_up` +1.5; missed rows -R6 |
| `seek-95100426` | yes | 2 → 1 | 7.95 → 8.70 | +0.75 | $0.1900 → $0.0899 | 240 → 128 | `missed_row` -1; missed rows -R4 |
| `seek-95158567` | yes | 1 → 2 | 7.95 → 8.70 | +0.75 | $0.1074 → $0.2743 | 150 → 312 | `untrue` -0.5, `missed_row` -1, `weak_example` +1; missed rows -R11 |
| `seek-95140202` | yes | 2 → 2 | 6.20 → 7.20 | +1.00 | $0.2340 → $0.2369 | 275 → 269 | `missed_row` -3, `mix_up` +0.5, `stock_phrasing` +1; missed rows -R2 -R7 -R8 |
| `seek-95220494` | no | 1 → 3 | 8.20 → 9.50 | +1.30 | $0.0951 → $0.3135 | 152 → 494 | `missed_row` -1, `generic` -1, `stock_phrasing` -1; missed rows -R7 |
| `seek-95191929` | no | 1 → 1 | 7.40 → 8.90 | +1.50 | $0.1034 → $0.0815 | 143 → 161 | `untrue` -1, `too_long` -1 |
| `seek-95260505` | yes | 1 → 2 | 7.70 → 9.45 | +1.75 | $0.0995 → $0.2192 | 134 → 276 | `missed_row` -1.5, `no_personal_reason` -0.5; missed rows -R3 -R4 |
| `seek-95364016` | no | 1 → 2 | 5.45 → 7.30 | +1.85 | $0.0844 → $0.2135 | 127 → 264 | `untrue` -2.5, `weak_example` +0.5, `stock_phrasing` +1 |
| `seek-94890841` | yes | 2 → 2 | 4.70 → 6.70 | +2.00 | $0.2472 → $0.2783 | 337 → 338 | `missed_row` -4, `mix_up` +1; missed rows -R6 -R9 -R10 -R11 |
| `seek-95220951` | no | 3 → 3 | 5.20 → 8.95 | +3.75 | $0.3656 → $0.3209 | 417 → 477 | `missed_row` -4; missed rows -R6 -R7 -R8 -R10 |

## 6. Left out

- Only in A (c7), not paired: none
- Only in B (c12), not paired: none
- No draft on one side (a failed letter), not paired: none
- Relevant on one side only (in *all*, not in *relevant*): none
- Cost at today's prices unknown (a model today's table doesn't list), left out of that row: none

## 7. How to read this

- **Judge measures (points, problems): T = 2 × √(Var ÷ n)**, with Var = 2 σ_w² + σ_j² (1/k_A + 1/k_B) (judge-noise plan § The decision rule). k = each side's judgings per letter, n = the paired ads in the row. σ_j is the largest of the pooled SD of every same-input repeat (the same letter, packet and panel shape judged again, across every checkpoint scored the same way) and, for points under `ab-mean`, each side's own A/B-gap estimate. σ_w (writer noise) comes from a writer + judge repeat; without one the label is provisional.
- Writer measures (cost, time, drafts): repeat check **c8 vs c7** (writer + judge: new letters written with the same settings, then judged; 17 paired letters).
- **The zone** (points, all paired ads): gain = B − A ≥ T, one-sided sign-flip p ≤ 0.05 and the mean still above 0 with the biggest gain left out; harm = B − A ≤ −T; grey = anything else. The relevant ads are a no-harm guard (B − A ≥ −T on them).
- A measure that never moved (σ = 0) shows *no noise reference yet*, never T = 0.
- **No conclusion from one letter.** The per-letter table says where to look; the means decide.
- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking billed as output, cached input at the cached price); *as recorded* is what was logged at the time.

## 8. Quality gate v1

`evals/results/v2/gate-v1.json` (docs/quality-gate-plan.md). **Warnings only**: nothing is refused; keeping a version is the owner's call (a version kept below a floor says why in its note).

Checkpoint: **c12**. Parent: c7 + c8. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c12 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c12 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0.5 | 0 | **BELOW** |
| F2 | Points, mean of all letters | 7.89 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 7.51 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 2 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 2 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 1 | ≤ 4 | OK |
| F7 | Missed important rows | 3.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 9 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 13 / 6 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 15.5 | ≤ 15 | **BELOW** |
| F11 | Generic, high | 1.5 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 1 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 2 / 1 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 0 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 BELOW | the floor wins (§2) | **BELOW** |
| 2 | points, mean d, all letters | parent c7 + c8 | +0.32 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c7 + c8 | +0.13 over 10 ads | OK >= -0.4; WARN <= -0.6 | OK |
| 4 | points, mean d, all letters | anchor c6 | +0.55 over 17 ads (vs parent +0.32) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.23 over 17 ads (vs parent -0.16) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | -0.44 over 17 ads (vs parent -0.69) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | must-cover misses, total | anchor c6 | -1.00 over 17 ads (vs parent -0.25) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.02 over 17 ads (vs parent +0.19) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | +0.17 over 17 ads (vs parent +0.26) | OK <= +0.15; WARN > +0.3 | **CHECK** |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.13 over 17 ads (vs parent +0.04) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c7 + c8 | cost +$0.0331 (upper +$0.0591); time +17 s (upper +54 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 2 floors: F1, F10**. Change warnings: CHECK on line 7; WARN on line 10.
