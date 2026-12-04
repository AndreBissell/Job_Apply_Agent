# Compare c11 → c12

Written by `letter_lab.py compare --set v2 c11 c12` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c11** (E3): run `dev-agent-e3-ctrl-a+dev-agent-e3-ctrl-b`, judged `e3-ctrl-a-1` + `e3-ctrl-b-1`.  
B = **c12** (E3): run `dev-agent-e3-tier-a+dev-agent-e3-tier-b`, judged `e3-tier-a-1` + `e3-tier-b-1`.

| Measure | Ads | A (c11) | B (c12) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.97 | 7.89 | -0.08 | within noise (T 0.51) | 7 / 1 / 9 |
|  | relevant 10 | 7.61 | 7.51 | -0.10 | within noise (T 0.66) | 5 / 0 / 5 |
| $ / letter, today's prices | all 17 | $0.1856 | $0.2135 | +$0.0278 | within noise (T $0.0480) | 11 / 0 / 6 |
|  | relevant 10 | $0.1975 | $0.2183 | +$0.0208 | within noise (T $0.0625) | 6 / 0 / 4 |
| $ / letter, as recorded | all 17 | $0.1856 | $0.2135 | +$0.0278 | within noise (T $0.0480) | 11 / 0 / 6 |
|  | relevant 10 | $0.1975 | $0.2183 | +$0.0208 | within noise (T $0.0625) | 6 / 0 / 4 |
| Seconds / letter | all 17 | 269 | 298 | +29 | within noise (T 67) | 12 / 0 / 5 |
|  | relevant 10 | 265 | 299 | +34 | within noise (T 87) | 7 / 0 / 3 |

### Decision zone (points, all paired ads)

Zone: **grey: neither a gain nor a harm**. All 17 ads: B − A -0.08, T 0.51; one-sided sign-flip p 0.632; without the biggest gain (`seek-95158567`) -0.17.
Relevant guard (10 ads, B − A ≥ −T): **holds** (B − A -0.10, T 0.66).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c11's A/B gaps 0.310 (17 judged letters); c12's A/B gaps 0.167 (17 judged letters). σ_w 0.638 (from c8 vs c7). Judgings per letter: A 1, B 1.
Resting on a split in c11 (graders A and B gave different points): `seek-94890841`, `seek-94932262`, `seek-95085104`, `seek-95158567`, `seek-95191929`, `seek-95220951`, `seek-95256463`.
Resting on a split in c12 (graders A and B gave different points): `seek-94932262`, `seek-95084704`, `seek-95260505`, `seek-95364016`.

## 2. What changed

| | A (c11) | B (c12) |
|---|---|---|
| Experiment | E3 | E3 |
| Created | 2026-12-04T10:46:24 | 2026-12-04T10:48:38 |
| Note | same-day control for E3: c7's settings (writer thinking medium), every switch at its default; written and judged alongside the tier arm (half a split across a laptop shutdown, both arms alike). Below F1 and F10: today's settings, not a change, so recorded as is | E3 tier on (LETTER_SHOULD_ADDRESS=1), supported + partial important mentions; vs c11: missed rows 0.82 -> 0.26/letter (7 better, 2 worse) PASS, points -0.08 PASS, untrue 3 -> 2 PASS, weak + mix-up 8.5 -> 22 FAIL (cap 11.5), 0 over 340 words and cost +$0.028 PASS. Fails guard 3 only: plan says one retry with the tier narrowed to supported rows |
| Kept | no | no |
| Verdict | none | fail |
| Rule (written before the run) | — | E3 arm vs same-day control (c11), all of: 1) missed-row instances per letter at most half the control's, at least 6 ads better and at most 2 worse; 2) points not below the control by more than gate v1 line 2's threshold; 3) untrue instances at most control + 2, weak examples + mix-ups at most control + 3; 4) no letter over 340 words, cost per letter at most control + $0.03 |
| Parent | c7 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-agent-e3-ctrl-a+dev-agent-e3-ctrl-b` | `dev-agent-e3-tier-a+dev-agent-e3-tier-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `45777dd` | `45777dd` |  |
| judge | `v1`: `e3-ctrl-a-1` + `e3-ctrl-b-1` on `claude-cli` | `v1`: `e3-tier-a-1` + `e3-tier-b-1` on `claude-cli` | yes |
| model, strong | `gemini-3.1-pro-preview` | `gemini-3.1-pro-preview` |  |
| model, mid | `gemini-3.8-flash` | `gemini-3.8-flash` |  |
| model, small | `gemini-3.1-flash-lite` | `gemini-3.1-flash-lite` |  |
| thinking, strong | `medium` | `medium` |  |
| thinking, mid | `medium` | `medium` |  |
| thinking, small | `low` | `low` |  |
| price `gemini-3.1-flash-lite` | $0.25 / $1.50 / $0.025 | $0.25 / $1.50 / $0.025 |  |
| price `gemini-3.1-pro-preview` | $2.00 / $12.00 / $0.200 | $2.00 / $12.00 / $0.200 |  |
| price `gemini-3.8-flash` | $0.75 / $3.75 / $0.075 | $0.75 / $3.75 / $0.075 |  |
| switch `LETTER_CHECK_TIER` | `small` | `small` |  |
| switch `LETTER_CHECK_VARIANT` | `control` | `control` |  |
| switch `LETTER_MATCH_VARIANT` | `control` | `control` |  |
| switch `LETTER_SHOULD_ADDRESS` | `0` | `1` | yes |

Comparable (must match, and does): set `v2`, split `dev`, judge `v1`, scorer `0f939b5e88ac`, estimator `ab-mean`, panel `AB`. Judgings per letter: A 1, B 1 (they may differ; T counts both). Answer keys: the same for every paired ad.

Prices: every model both runs used costs the same today as when it ran.

## 3. Problems per letter

Each problem type the judge charges (`scripts/letter_points.py`): instances and points lost per letter. Better = fewer points lost on that letter.

### All paired ads (17)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.18 | 0.12 | -0.06 | 0.22 | 0.16 | -0.06 | within noise (T 0.47) | 3 / 12 / 2 |
| `missed_row` | 0.82 | 0.26 | -0.56 | 0.64 | 0.24 | -0.40 | beyond noise (T 0.36) | 7 / 8 / 2 |
| `mix_up` | 0.26 | 0.53 | +0.26 | 0.13 | 0.26 | +0.13 | beyond noise (T 0.11) | 3 / 8 / 6 |
| `weak_example` | 0.24 | 0.76 | +0.53 | 0.15 | 0.56 | +0.41 | beyond noise (T 0.28) | 2 / 7 / 8 |
| `no_personal_reason` | 0.94 | 0.91 | -0.03 | 0.47 | 0.46 | -0.01 | within noise (T 0.11) | 1 / 15 / 1 |
| `too_long` | 0.06 | 0.03 | -0.03 | 0.03 | 0.01 | -0.01 | within noise (T 0.07) | 1 / 15 / 1 |
| `generic` | 0.94 | 0.94 | +0.00 | 0.29 | 0.31 | +0.02 | within noise (T 0.04) | 0 / 15 / 2 |
| `stock_phrasing` | 0.41 | 0.35 | -0.06 | 0.10 | 0.10 | +0.00 | within noise (T 0.06) | 4 / 10 / 3 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.30 | 0.10 | -0.20 | 0.38 | 0.17 | -0.20 | within noise (T 0.61) | 3 / 6 / 1 |
| `missed_row` | 1.00 | 0.45 | -0.55 | 0.79 | 0.41 | -0.38 | within noise (T 0.47) | 4 / 4 / 2 |
| `mix_up` | 0.40 | 0.70 | +0.30 | 0.20 | 0.35 | +0.15 | beyond noise (T 0.14) | 2 / 3 / 5 |
| `weak_example` | 0.20 | 1.00 | +0.80 | 0.15 | 0.70 | +0.55 | beyond noise (T 0.36) | 1 / 3 / 6 |
| `no_personal_reason` | 0.90 | 0.85 | -0.05 | 0.45 | 0.42 | -0.03 | within noise (T 0.14) | 1 / 8 / 1 |
| `too_long` | 0.10 | 0.05 | -0.05 | 0.05 | 0.03 | -0.03 | within noise (T 0.09) | 1 / 8 / 1 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.05) | 0 / 10 / 0 |
| `stock_phrasing` | 0.30 | 0.30 | +0.00 | 0.07 | 0.10 | +0.03 | within noise (T 0.08) | 2 / 6 / 2 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `revise_letter` | 0.7 → 0.9 | $0.0466 | $0.0752 | +$0.0286 | 30 | 50 | +20 |
| `generate_letter` | 1.0 → 1.0 | $0.0719 | $0.0674 | -$0.0045 | 53 | 50 | -3 |
| `check_claims` | 1.7 → 1.9 | $0.0364 | $0.0374 | +$0.0011 | 62 | 61 | -0 |
| `orchestrate` | 10.1 → 11.1 | $0.0159 | $0.0180 | +$0.0022 | 87 | 101 | +14 |
| `match_profile` | 1.0 → 1.0 | $0.0129 | $0.0131 | +$0.0002 | 26 | 24 | -3 |
| `check_requirements` | 1.6 → 1.9 | $0.0020 | $0.0022 | +$0.0003 | 11 | 11 | +1 |
| **all steps** | | $0.1856 | $0.2135 | +$0.0278 | 269 | 297 | +29 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-94932262` | yes | 2 → 2 | 7.83 → 5.58 | -2.25 | $0.2671 → $0.2022 | 333 → 350 | `missed_row` +1, `mix_up` +1, `weak_example` +1, `stock_phrasing` -1; missed rows +R1b +R5 -R9 |
| `seek-95084704` | yes | 2 → 2 | 6.70 → 4.95 | -1.75 | $0.2169 → $0.2717 | 260 → 291 | `untrue` +1, `missed_row` -3, `mix_up` +1, `weak_example` +2, `too_long` +0.5; missed rows -R2 -R5 -R8 |
| `seek-95364016` | no | 1 → 2 | 8.20 → 7.30 | -0.90 | $0.0785 → $0.2135 | 122 → 264 | `missed_row` -1, `weak_example` +2; missed rows -R2 |
| `seek-95100426` | yes | 1 → 1 | 9.20 → 8.70 | -0.50 | $0.1084 → $0.0899 | 147 → 128 | `mix_up` +1 |
| `seek-95256463` | no | 2 → 2 | 8.45 → 7.95 | -0.50 | $0.1892 → $0.2322 | 275 → 305 | `untrue` +1, `mix_up` -0.5, `weak_example` -1, `stock_phrasing` +1 |
| `seek-94890841` | yes | 2 → 2 | 6.95 → 6.70 | -0.25 | $0.2481 → $0.2783 | 284 → 338 | `missed_row` -2.5, `mix_up` +1, `weak_example` +2; missed rows -R10 -R11 -R13 |
| `seek-94904560` | yes | 2 → 1 | 8.70 → 8.45 | -0.25 | $0.1577 → $0.1172 | 246 → 165 | `weak_example` +1, `no_personal_reason` -1, `stock_phrasing` +1 |
| `seek-95191929` | no | 1 → 1 | 9.05 → 8.90 | -0.15 | $0.0800 → $0.0815 | 116 → 161 | — |
| `seek-95085104` | no | 1 → 2 | 7.33 → 7.20 | -0.12 | $0.1143 → $0.2073 | 369 → 266 | `missed_row` -1.5, `mix_up` +2, `stock_phrasing` -1; missed rows -R6 -R12 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 9.20 | +0.00 | $0.0942 → $0.0767 | 180 → 115 | — |
| `seek-95219353` | yes | 3 → 3 | 8.20 → 8.45 | +0.25 | $0.3254 → $0.2758 | 416 → 371 | `untrue` -1, `missed_row` +1; missed rows +R11 |
| `seek-95220494` | no | 3 → 3 | 9.25 → 9.50 | +0.25 | $0.2906 → $0.3135 | 453 → 494 | `stock_phrasing` -1 |
| `seek-95110025` | yes | 1 → 2 | 6.45 → 6.95 | +0.50 | $0.1069 → $0.2176 | 231 → 489 | `mix_up` +1, `too_long` -1; missed rows +R8 -R5 |
| `seek-95140202` | yes | 2 → 2 | 6.45 → 7.20 | +0.75 | $0.2127 → $0.2369 | 253 → 269 | `untrue` -1, `missed_row` -1, `mix_up` -1, `weak_example` +1, `stock_phrasing` +1; missed rows -R7 |
| `seek-95260505` | yes | 1 → 2 | 8.45 → 9.45 | +1.00 | $0.1254 → $0.2192 | 174 → 276 | `missed_row` -1, `mix_up` -1, `no_personal_reason` +0.5; missed rows -R3 |
| `seek-95220951` | no | 3 → 3 | 7.83 → 8.95 | +1.12 | $0.3338 → $0.3209 | 412 → 477 | `missed_row` -1.5; missed rows -R8 -R10 |
| `seek-95158567` | yes | 1 → 2 | 7.20 → 8.70 | +1.50 | $0.2066 → $0.2743 | 310 → 312 | `untrue` -1, `weak_example` +1, `stock_phrasing` -1 |

## 6. Left out

- Only in A (c11), not paired: none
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

Checkpoint: **c12**. Parent: c11. Anchor: c6.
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
| 2 | points, mean d, all letters | parent c11 | -0.08 over 17 ads | OK >= -0.25; WARN <= -0.5 | OK |
| 3 | points, mean d, relevant letters | parent c11 | -0.10 over 10 ads | OK >= -0.4; WARN <= -0.6 | OK |
| 4 | points, mean d, all letters | anchor c6 | +0.55 over 17 ads (vs parent -0.08) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.23 over 17 ads (vs parent -0.06) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | -0.44 over 17 ads (vs parent -0.40) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | must-cover misses, total | anchor c6 | -1.00 over 17 ads (vs parent +0.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.02 over 17 ads (vs parent +0.13) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | +0.17 over 17 ads (vs parent +0.41) | OK <= +0.15; WARN > +0.3 | **CHECK** |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.13 over 17 ads (vs parent -0.01) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c11 | cost +$0.0278 (upper +$0.0469); time +29 s (upper +57 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 2 floors: F1, F10**. Change warnings: CHECK on line 7; WARN on line 10.
