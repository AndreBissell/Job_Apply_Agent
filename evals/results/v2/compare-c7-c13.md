# Compare c7 → c13

Written by `letter_lab.py compare --set v2 c7 c13` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c7** (E4): run `dev-agent-think-med-g4a+dev-agent-think-med-g4b`, judged `think-med-g4a-1` + `think-med-g4b-1`.  
B = **c13** (E3): run `dev-agent-e3-sup-a+dev-agent-e3-sup-b`, judged `e3-sup-a-1` + `e3-sup-b-1`.

| Measure | Ads | A (c7) | B (c13) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.22 | 7.77 | +0.55 | beyond noise (T 0.51) | 10 / 2 / 5 |
|  | relevant 10 | 7.23 | 7.65 | +0.42 | within noise (T 0.66) | 6 / 1 / 3 |
| $ / letter, today's prices | all 17 | $0.1564 | $0.1977 | +$0.0414 | within noise (T $0.0480) | 9 / 0 / 8 |
|  | relevant 10 | $0.1483 | $0.1907 | +$0.0425 | within noise (T $0.0625) | 6 / 0 / 4 |
| $ / letter, as recorded | all 17 | $0.1564 | $0.1977 | +$0.0414 | within noise (T $0.0480) | 9 / 0 / 8 |
|  | relevant 10 | $0.1483 | $0.1907 | +$0.0425 | within noise (T $0.0625) | 6 / 0 / 4 |
| Seconds / letter | all 17 | 205 | 250 | +46 | within noise (T 67) | 9 / 0 / 8 |
|  | relevant 10 | 199 | 239 | +40 | within noise (T 87) | 5 / 0 / 5 |

### Decision zone (points, all paired ads)

Zone: **gain**. All 17 ads: B − A +0.55, T 0.51; one-sided sign-flip p 0.016; without the biggest gain (`seek-95220951`) +0.42.
Relevant guard (10 ads, B − A ≥ −T): **holds** (B − A +0.42, T 0.66).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c7's A/B gaps 0.317 (17 judged letters); c13's A/B gaps 0.286 (17 judged letters). σ_w 0.638 (from c8 vs c7). Judgings per letter: A 1, B 1.
Resting on a split in c7 (graders A and B gave different points): `seek-95085104`, `seek-95110025`, `seek-95140202`, `seek-95158567`, `seek-95256463`, `seek-95260505`, `seek-95364016`.
Resting on a split in c13 (graders A and B gave different points): `seek-94904560`, `seek-94932262`, `seek-95084704`, `seek-95085104`, `seek-95110025`, `seek-95219353`, `seek-95364016`.

## 2. What changed

| | A (c7) | B (c13) |
|---|---|---|
| Experiment | E4 | E3 |
| Created | 2026-12-02T21:51:59 | 2026-12-04T16:34:59 |
| Note | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 | E3 retry, tier narrowed to supported rows (LETTER_SHOULD_ADDRESS=supported), 1.71 tier rows/letter vs 3.06 in c12; vs c11: missed rows 0.82 -> 0.62/letter (6 better, 2 worse) FAIL (needs <= 0.41), points -0.20 PASS, untrue 3 -> 4 PASS, weak + mix-up 8.5 -> 19.5 FAIL (cap 11.5), 0 over 340 words and cost +$0.012 PASS. Fails guards 1 and 3: the plan's one retry is spent, the tier stays off |
| Kept | yes | no |
| Verdict | pass | fail |
| Rule (written before the run) | points >= 6.98; untrue high = 0; letters flagged untrue <= 8; stock phrasing high <= 6 (all 17 dev ads, grader A, vs c6) | E3 arm vs same-day control (c11), all of: 1) missed-row instances per letter at most half the control's, at least 6 ads better and at most 2 worse; 2) points not below the control by more than gate v1 line 2's threshold; 3) untrue instances at most control + 2, weak examples + mix-ups at most control + 3; 4) no letter over 340 words, cost per letter at most control + $0.03 |
| Parent | c6 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-agent-think-med-g4a+dev-agent-think-med-g4b` | `dev-agent-e3-sup-a+dev-agent-e3-sup-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `4ee5a98-dirty` | `eafd76e` | yes |
| judge | `v1`: `think-med-g4a-1` + `think-med-g4b-1` on `claude-cli` | `v1`: `e3-sup-a-1` + `e3-sup-b-1` on `claude-cli` | yes |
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
| switch `LETTER_SHOULD_ADDRESS` | unknown | `supported` | yes |

Comparable (must match, and does): set `v2`, split `dev`, judge `v1`, scorer `0f939b5e88ac`, estimator `ab-mean`, panel `AB`. Judgings per letter: A 1, B 1 (they may differ; T counts both). Answer keys: the same for every paired ad.

Prices: every model both runs used costs the same today as when it ran.

## 3. Problems per letter

Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per letter. Better = fewer points lost on that letter.

### All paired ads (17)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.41 | 0.24 | -0.18 | 0.41 | 0.24 | -0.18 | within noise (T 0.47) | 6 / 8 / 3 |
| `missed_row` | 1.35 | 0.62 | -0.74 | 1.08 | 0.51 | -0.57 | beyond noise (T 0.36) | 9 / 7 / 1 |
| `mix_up` | 0.12 | 0.50 | +0.38 | 0.06 | 0.25 | +0.19 | beyond noise (T 0.11) | 0 / 10 / 7 |
| `weak_example` | 0.56 | 0.65 | +0.09 | 0.40 | 0.49 | +0.09 | within noise (T 0.28) | 3 / 10 / 4 |
| `no_personal_reason` | 0.88 | 0.71 | -0.18 | 0.44 | 0.35 | -0.09 | within noise (T 0.11) | 4 / 12 / 1 |
| `too_long` | 0.06 | 0.06 | +0.00 | 0.03 | 0.03 | +0.00 | within noise (T 0.07) | 0 / 17 / 0 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.32 | 0.30 | -0.02 | within noise (T 0.04) | 1 / 16 / 0 |
| `stock_phrasing` | 0.18 | 0.24 | +0.06 | 0.04 | 0.07 | +0.03 | within noise (T 0.06) | 0 / 15 / 2 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.25 | 0.20 | -0.05 | 0.25 | 0.20 | -0.05 | within noise (T 0.61) | 3 / 5 / 2 |
| `missed_row` | 1.65 | 0.90 | -0.75 | 1.27 | 0.75 | -0.53 | beyond noise (T 0.47) | 5 / 4 / 1 |
| `mix_up` | 0.15 | 0.45 | +0.30 | 0.07 | 0.23 | +0.15 | beyond noise (T 0.14) | 0 / 6 / 4 |
| `weak_example` | 0.60 | 0.60 | +0.00 | 0.45 | 0.40 | -0.05 | within noise (T 0.36) | 3 / 5 / 2 |
| `no_personal_reason` | 0.80 | 0.80 | +0.00 | 0.40 | 0.40 | +0.00 | within noise (T 0.14) | 1 / 8 / 1 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.09) | 0 / 10 / 0 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.05) | 0 / 10 / 0 |
| `stock_phrasing` | 0.10 | 0.20 | +0.10 | 0.03 | 0.07 | +0.05 | within noise (T 0.08) | 0 / 8 / 2 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0647 | $0.0716 | +$0.0069 | 47 | 56 | +10 |
| `revise_letter` | 0.5 → 0.9 | $0.0356 | $0.0609 | +$0.0253 | 23 | 43 | +19 |
| `check_claims` | 1.5 → 1.9 | $0.0281 | $0.0322 | +$0.0041 | 44 | 49 | +6 |
| `orchestrate` | 9.2 → 10.8 | $0.0143 | $0.0176 | +$0.0033 | 49 | 64 | +15 |
| `match_profile` | 1.0 → 1.0 | $0.0122 | $0.0130 | +$0.0008 | 24 | 24 | -1 |
| `check_requirements` | 1.4 → 1.8 | $0.0016 | $0.0024 | +$0.0008 | 17 | 14 | -4 |
| **all steps** | | $0.1564 | $0.1977 | +$0.0414 | 204 | 250 | +45 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95085104` | no | 3 → 1 | 6.70 → 5.83 | -0.88 | $0.3061 → $0.1259 | 359 → 166 | `untrue` -1, `missed_row` -0.5, `mix_up` +1.5, `weak_example` +1; missed rows +R12 -R6 |
| `seek-94932262` | yes | 2 → 2 | 6.45 → 5.70 | -0.75 | $0.2188 → $0.2351 | 250 → 286 | `untrue` -1, `missed_row` +1, `mix_up` +1.5; missed rows +R7 |
| `seek-95084704` | yes | 1 → 2 | 7.70 → 7.45 | -0.25 | $0.0896 → $0.2288 | 131 → 278 | `mix_up` +0.5; missed rows +R5 -R6 |
| `seek-95110025` | yes | 1 → 1 | 7.20 → 6.95 | -0.25 | $0.0931 → $0.0925 | 162 → 136 | `untrue` +1, `missed_row` -1, `weak_example` -0.5, `no_personal_reason` +1; missed rows -R4 -R5 |
| `seek-95256463` | no | 1 → 2 | 8.32 → 8.20 | -0.12 | $0.1161 → $0.2118 | 162 → 278 | `untrue` +1, `missed_row` -0.5, `no_personal_reason` -1; missed rows -R11 |
| `seek-95100426` | yes | 2 → 2 | 7.95 → 7.95 | +0.00 | $0.1900 → $0.1933 | 240 → 234 | `missed_row` -1, `weak_example` +1, `stock_phrasing` +1; missed rows -R4 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 9.20 | +0.00 | $0.1052 → $0.0871 | 133 → 126 | — |
| `seek-95158567` | yes | 1 → 2 | 7.95 → 8.20 | +0.25 | $0.1074 → $0.2263 | 150 → 249 | `untrue` -0.5, `missed_row` -1, `weak_example` +1; missed rows -R11 |
| `seek-94904560` | yes | 1 → 2 | 8.20 → 8.70 | +0.50 | $0.0858 → $0.1867 | 157 → 296 | `weak_example` -0.5 |
| `seek-95364016` | no | 1 → 3 | 5.45 → 5.95 | +0.50 | $0.0844 → $0.3037 | 127 → 368 | `untrue` -1.5, `mix_up` +1, `weak_example` +0.5 |
| `seek-95219353` | yes | 1 → 2 | 8.20 → 8.95 | +0.75 | $0.1172 → $0.1890 | 153 → 238 | `untrue` -1, `mix_up` +0.5 |
| `seek-94890841` | yes | 2 → 2 | 4.70 → 5.70 | +1.00 | $0.2472 → $0.2447 | 337 → 281 | `missed_row` -1, `weak_example` -1; missed rows +R5 -R6 -R9 |
| `seek-95140202` | yes | 2 → 2 | 6.20 → 7.20 | +1.00 | $0.2340 → $0.2155 | 275 → 267 | `untrue` +1, `missed_row` -3, `mix_up` +0.5; missed rows -R2 -R7 -R8 |
| `seek-95220494` | no | 1 → 3 | 8.20 → 9.45 | +1.25 | $0.0951 → $0.3068 | 152 → 358 | `missed_row` -1, `no_personal_reason` -1; missed rows -R7 |
| `seek-95191929` | no | 1 → 1 | 7.40 → 9.20 | +1.80 | $0.1034 → $0.1032 | 143 → 140 | `untrue` -1, `no_personal_reason` -1 |
| `seek-95260505` | yes | 1 → 1 | 7.70 → 9.70 | +2.00 | $0.0995 → $0.0955 | 134 → 127 | `missed_row` -1.5, `no_personal_reason` -1; missed rows -R3 -R4 |
| `seek-95220951` | no | 3 → 3 | 5.20 → 7.70 | +2.50 | $0.3656 → $0.3158 | 417 → 429 | `missed_row` -3, `mix_up` +1; missed rows -R6 -R8 -R10 |

## 6. Left out

- Only in A (c7), not paired: none
- Only in B (c13), not paired: none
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

Checkpoint: **c13**. Parent: c7 + c8. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c13 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c13 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0 | 0 | OK |
| F2 | Points, mean of all letters | 7.77 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 7.65 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 4 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 4 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 1 | ≤ 4 | OK |
| F7 | Missed important rows | 9.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 8.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 11 / 5.5 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 12 | ≤ 15 | OK |
| F11 | Generic, high | 0 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 1 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 4 / 0 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 1 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 OK | the floor wins (§2) | OK |
| 2 | points, mean d, all letters | parent c7 + c8 | +0.20 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c7 + c8 | +0.27 over 10 ads | OK >= -0.4; WARN <= -0.6 | OK |
| 4 | points, mean d, all letters | anchor c6 | +0.43 over 17 ads (vs parent +0.20) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.16 over 17 ads (vs parent -0.09) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | -0.18 over 17 ads (vs parent -0.43) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | must-cover misses, total | anchor c6 | -1.00 over 17 ads (vs parent -0.25) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.03 over 17 ads (vs parent +0.18) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | +0.10 over 17 ads (vs parent +0.18) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.03 over 17 ads (vs parent -0.06) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c7 + c8 | cost +$0.0174 (upper +$0.0455); time -31 s (upper +6 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **all floors met**. Change warnings: WARN on line 10.
