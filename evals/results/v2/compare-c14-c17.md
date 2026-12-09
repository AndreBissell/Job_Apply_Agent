# Compare c14 → c17

Written by `letter_lab.py compare --set v2 c14 c17` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c14** (E7): run `dev-rev-ctrl-a+dev-rev-ctrl-b`, judged `rev-ctrl-a-1` + `rev-ctrl-b-1`.  
B = **c17** (E7, repeat of c16): run `dev-yf2-a+dev-yf2-b`, judged `yf2-a-1` + `yf2-b-1`.

| Measure | Ads | A (c14) | B (c17) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.99 | 6.93 | -1.07 | beyond noise (T 0.51) | 3 / 2 / 12 |
|  | relevant 10 | 7.66 | 6.53 | -1.13 | beyond noise (T 0.67) | 2 / 1 / 7 |
| $ / letter, today's prices | all 17 | $0.1647 | $0.1472 | -$0.0175 | within noise (T $0.0295) | 6 / 0 / 11 |
|  | relevant 10 | $0.1782 | $0.1523 | -$0.0259 | within noise (T $0.0384) | 3 / 0 / 7 |
| $ / letter, as recorded | all 17 | $0.1647 | $0.1472 | -$0.0175 | within noise (T $0.0295) | 6 / 0 / 11 |
|  | relevant 10 | $0.1782 | $0.1523 | -$0.0259 | within noise (T $0.0384) | 3 / 0 / 7 |
| Seconds / letter | all 17 | 225 | 221 | -4 | within noise (T 48) | 8 / 0 / 9 |
|  | relevant 10 | 242 | 236 | -7 | within noise (T 62) | 5 / 0 / 5 |

### Decision zone (points, all paired ads)

Zone: **harm**. All 17 ads: B − A -1.07, T 0.51; one-sided sign-flip p 0.998; without the biggest gain (`seek-95084704`) -1.21.
Relevant guard (10 ads, B − A ≥ −T): **fails** (B − A -1.13, T 0.67).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c14's A/B gaps 0.130 (17 judged letters); c17's A/B gaps 0.245 (17 judged letters). σ_w 0.640 (from c17 vs c16). Judgings per letter: A 1, B 1.
Resting on a split in c14 (graders A and B gave different points): `seek-94904560`, `seek-95084704`, `seek-95256463`.
Resting on a split in c17 (graders A and B gave different points): `seek-94904560`, `seek-94932262`, `seek-95084704`, `seek-95085104`, `seek-95110025`, `seek-95220494`, `seek-95260505`, `seek-95364016`.

## 2. What changed

| | A (c14) | B (c17) |
|---|---|---|
| Experiment | E7 | E7 |
| Created | 2026-12-07T14:29:23 | 2026-12-08T09:40:45 |
| Note | same-day control for revision optimisation A+B+C: the arm's commit 61c67fb with LETTER_REVISION_CONTROL=1 (no trim, no one-try release, claims fixes on strong); written and judged alongside the arm | second judged draw of c16's arm (dev-yf2, same code b758436): points 6.93 vs c14 7.99; the 7 years ads 8.04 -> 6.45 (c16 6.80), the other 10 7.96 -> 7.26. The drop repeats, so not noise. Two high missed rows come from the years rule itself: seek-94932262 R1b (the key splits the years row's skills into a must-cover row; the agent's combined row went optional) and seek-95100426 R1 (key must-cover). Not kept. |
| Kept | no | no |
| Verdict | none | fail |
| Rule (written before the run) | — | Passes when, against the same-day control c14, revisions per letter and cost per letter are both lower in each final run, no letter ships over 340 words, and the gate v1 scorecard has no WARN on points or untrue. |
| Parent | c7 | c16 |
| Repeats (A/A of) | — | c16 |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-rev-ctrl-a+dev-rev-ctrl-b` | `dev-yf2-a+dev-yf2-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `61c67fb` | `ed0a7a5-dirty` | yes |
| judge | `v1`: `rev-ctrl-a-1` + `rev-ctrl-b-1` on `claude-cli` | `v1`: `yf2-a-1` + `yf2-b-1` on `claude-cli` | yes |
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
| `untrue` | 0.12 | 0.47 | +0.35 | 0.12 | 0.47 | +0.35 | within noise (T 0.38) | 2 / 6 / 9 |
| `missed_row` | 1.09 | 1.65 | +0.56 | 0.82 | 1.41 | +0.60 | beyond noise (T 0.51) | 1 / 9 / 7 |
| `mix_up` | 0.12 | 0.21 | +0.09 | 0.06 | 0.10 | +0.04 | within noise (T 0.14) | 1 / 13 / 3 |
| `weak_example` | 0.29 | 0.44 | +0.15 | 0.16 | 0.31 | +0.15 | within noise (T 0.19) | 2 / 9 / 6 |
| `no_personal_reason` | 0.88 | 0.82 | -0.06 | 0.44 | 0.41 | -0.03 | within noise (T 0.10) | 2 / 14 / 1 |
| `too_long` | 0.00 | 0.06 | +0.06 | 0.00 | 0.03 | +0.03 | within noise (T 0.06) | 0 / 16 / 1 |
| `generic` | 0.97 | 0.97 | +0.00 | 0.31 | 0.31 | +0.00 | within noise (T 0.04) | 1 / 15 / 1 |
| `stock_phrasing` | 0.35 | 0.12 | -0.24 | 0.10 | 0.03 | -0.07 | beyond noise (T 0.04) | 5 / 12 / 0 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.10 | 0.50 | +0.40 | 0.10 | 0.50 | +0.40 | within noise (T 0.49) | 1 / 4 / 5 |
| `missed_row` | 1.45 | 1.95 | +0.50 | 1.09 | 1.69 | +0.60 | within noise (T 0.67) | 1 / 5 / 4 |
| `mix_up` | 0.20 | 0.25 | +0.05 | 0.10 | 0.12 | +0.03 | within noise (T 0.18) | 1 / 7 / 2 |
| `weak_example` | 0.30 | 0.60 | +0.30 | 0.17 | 0.42 | +0.25 | beyond noise (T 0.24) | 1 / 4 / 5 |
| `no_personal_reason` | 0.80 | 0.80 | +0.00 | 0.40 | 0.40 | +0.00 | within noise (T 0.12) | 1 / 8 / 1 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.08) | 0 / 10 / 0 |
| `generic` | 1.00 | 0.95 | -0.05 | 0.30 | 0.28 | -0.01 | within noise (T 0.05) | 1 / 9 / 0 |
| `stock_phrasing` | 0.60 | 0.20 | -0.40 | 0.17 | 0.05 | -0.12 | beyond noise (T 0.05) | 5 / 5 / 0 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0703 | $0.0652 | -$0.0051 | 50 | 48 | -2 |
| `check_claims` | 1.5 → 1.4 | $0.0293 | $0.0297 | +$0.0004 | 46 | 48 | +2 |
| `revise_letter` | 0.5 → 0.4 | $0.0364 | $0.0240 | -$0.0124 | 23 | 16 | -6 |
| `match_profile` | 1.0 → 1.0 | $0.0120 | $0.0136 | +$0.0016 | 22 | 27 | +6 |
| `orchestrate` | 9.5 → 8.7 | $0.0150 | $0.0133 | -$0.0017 | 74 | 71 | -3 |
| `check_requirements` | 1.5 → 1.3 | $0.0017 | $0.0014 | -$0.0002 | 10 | 10 | -0 |
| **all steps** | | $0.1647 | $0.1472 | -$0.0175 | 224 | 220 | -4 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-94932262` | yes | 2 → 1 | 8.20 → 5.58 | -2.62 | $0.2280 → $0.1340 | 264 → 207 | `missed_row` +2.5; missed rows +R1b +R7 +R9 |
| `seek-95100426` | yes | 1 → 1 | 8.70 → 6.20 | -2.50 | $0.1197 → $0.1230 | 166 → 215 | `untrue` +1, `missed_row` +2, `no_personal_reason` -1; missed rows +R1 +R4 +R9 |
| `seek-94890841` | yes | 2 → 2 | 6.20 → 3.95 | -2.25 | $0.2759 → $0.2212 | 300 → 344 | `untrue` +1, `mix_up` +1, `weak_example` +1, `stock_phrasing` -1 |
| `seek-95220951` | no | 1 → 1 | 7.70 → 5.45 | -2.25 | $0.1352 → $0.1114 | 175 → 149 | `missed_row` +2; missed rows +R6 +R7 |
| `seek-95260505` | yes | 2 → 1 | 8.20 → 6.10 | -2.10 | $0.2157 → $0.1152 | 361 → 233 | `untrue` +1, `missed_row` +1, `generic` -0.5, `stock_phrasing` -1; missed rows +R4 |
| `seek-95364016` | no | 2 → 1 | 7.95 → 5.95 | -2.00 | $0.1677 → $0.0903 | 238 → 146 | `untrue` +1, `weak_example` +0.5, `too_long` +1 |
| `seek-95140202` | yes | 2 → 1 | 7.20 → 5.70 | -1.50 | $0.2205 → $0.1066 | 300 → 156 | `untrue` +1, `weak_example` +1 |
| `seek-95158567` | yes | 1 → 1 | 9.45 → 7.95 | -1.50 | $0.1097 → $0.1037 | 174 → 146 | `missed_row` +1, `weak_example` +1, `no_personal_reason` +1, `stock_phrasing` -1; missed rows +R11 |
| `seek-95220494` | no | 1 → 1 | 9.20 → 7.70 | -1.50 | $0.1098 → $0.1087 | 215 → 178 | `untrue` +0.5, `missed_row` +2, `no_personal_reason` -1; missed rows +R7 +R8 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 8.20 | -1.00 | $0.0830 → $0.1065 | 118 → 168 | `untrue` +1 |
| `seek-95085104` | no | 1 → 2 | 7.95 → 7.08 | -0.88 | $0.1258 → $0.2217 | 173 → 320 | `untrue` +0.5, `missed_row` +0.5, `mix_up` +1, `weak_example` -1; missed rows +R12 |
| `seek-95219353` | yes | 3 → 2 | 7.95 → 7.45 | -0.50 | $0.2998 → $0.1947 | 396 → 260 | `untrue` +1, `mix_up` -1 |
| `seek-94904560` | yes | 1 → 1 | 8.45 → 8.45 | +0.00 | $0.1103 → $0.0857 | 138 → 166 | `stock_phrasing` -1 |
| `seek-95191929` | no | 1 → 1 | 8.90 → 8.90 | +0.00 | $0.0895 → $0.1184 | 132 → 147 | — |
| `seek-95110025` | yes | 1 → 2 | 6.95 → 7.33 | +0.38 | $0.0924 → $0.2328 | 174 → 373 | `missed_row` -1.5, `mix_up` +0.5, `weak_example` +0.5; missed rows -R6 |
| `seek-95256463` | no | 3 → 2 | 8.35 → 9.20 | +0.85 | $0.3064 → $0.2227 | 347 → 286 | `untrue` -1, `generic` +0.5 |
| `seek-95084704` | yes | 1 → 2 | 5.33 → 6.58 | +1.25 | $0.1099 → $0.2059 | 149 → 256 | `untrue` -1, `weak_example` -0.5 |

## 6. Left out

- Only in A (c14), not paired: none
- Only in B (c17), not paired: none
- No draft on one side (a failed letter), not paired: none
- Relevant on one side only (in *all*, not in *relevant*): none
- Cost at today's prices unknown (a model today's table doesn't list), left out of that row: none

## 7. How to read this

- **Judge measures (points, problems): T = 2 × √(Var ÷ n)**, with Var = 2 σ_w² + σ_j² (1/k_A + 1/k_B) (judge-noise plan § The decision rule). k = each side's judgings per letter, n = the paired ads in the row. σ_j is the largest of the pooled SD of every same-input repeat (the same letter, packet and panel shape judged again, across every checkpoint scored the same way) and, for points under `ab-mean`, each side's own A/B-gap estimate. σ_w (writer noise) comes from a writer + judge repeat; without one the label is provisional.
- Writer measures (cost, time, drafts): repeat check **c17 vs c16** (writer + judge: new letters written with the same settings, then judged; 17 paired letters).
- **The zone** (points, all paired ads): gain = B − A ≥ T, one-sided sign-flip p ≤ 0.05 and the mean still above 0 with the biggest gain left out; harm = B − A ≤ −T; grey = anything else. The relevant ads are a no-harm guard (B − A ≥ −T on them).
- A measure that never moved (σ = 0) shows *no noise reference yet*, never T = 0.
- **No conclusion from one letter.** The per-letter table says where to look; the means decide.
- Cost at today's prices is recomputed from each letter's tokens with `client.PRICES` (thinking billed as output, cached input at the cached price); *as recorded* is what was logged at the time.

## 8. Quality gate v1

`evals/results/v2/gate-v1.json` (docs/quality-gate-plan.md). **Warnings only**: nothing is refused; keeping a version is the owner's call (a version kept below a floor says why in its note).

Checkpoint: **c16 + c17** (2 writer draws pooled). Parent: c14. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c16 1 judging, c17 1 judging; several judgings are averaged, several draws are pooled: the mean of each draw's value).

### Floors (§2)

| # | Floor | c16 + c17 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0.2 | 0 | **BELOW** |
| F2 | Points, mean of all letters | 7.11 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 6.73 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 6.5 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 6 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 3 | ≤ 4 | OK |
| F7 | Missed important rows | 21.8 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 7.2 / 3.8 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 15.5 | ≤ 15 | **BELOW** |
| F11 | Generic, high | 1 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 3.5 / 0.5 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 0 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 BELOW | the floor wins (§2) | **BELOW** |
| 2 | points, mean d, all letters | parent c14 | -0.88 over 17 ads | OK >= -0.25; WARN <= -0.5 | **WARN** |
| 3 | points, mean d, relevant letters | parent c14 | -0.93 over 10 ads | OK >= -0.4; WARN <= -0.6 | **WARN** |
| 4 | points, mean d, all letters | anchor c6 | -0.23 over 17 ads (vs parent -0.88) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | +0.01 over 17 ads (vs parent +0.29) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.54 over 17 ads (vs parent +0.41) | OK <= +0.25; WARN > +0.5 | **WARN** |
| 6 | must-cover misses, total | anchor c6 | +1.00 over 17 ads (vs parent +3.00) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.14 over 17 ads (vs parent +0.09) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.06 over 17 ads (vs parent +0.16) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.13 over 17 ads (vs parent +0.01) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c14 | cost -$0.0193 (upper +$0.0035); time +2 s (upper +32 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 2 floors: F1, F10**. Change warnings: WARN on lines 2, 3, 6, 10.
