# Compare c14 → c16

Written by `letter_lab.py compare --set v2 c14 c16` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c14** (E7): run `dev-rev-ctrl-a+dev-rev-ctrl-b`, judged `rev-ctrl-a-1` + `rev-ctrl-b-1`.  
B = **c16** (E7): run `dev-yf-a+dev-yf-b`, judged `yf-a-1` + `yf-b-1`.

| Measure | Ads | A (c14) | B (c16) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.99 | 7.30 | -0.70 | beyond noise (T 0.51) | 2 / 3 / 12 |
|  | relevant 10 | 7.66 | 6.94 | -0.72 | beyond noise (T 0.66) | 2 / 2 / 6 |
| $ / letter, today's prices | all 17 | $0.1647 | $0.1434 | -$0.0212 | within noise (T $0.0480) | 6 / 0 / 11 |
|  | relevant 10 | $0.1782 | $0.1251 | -$0.0531 | within noise (T $0.0625) | 2 / 0 / 8 |
| $ / letter, as recorded | all 17 | $0.1647 | $0.1434 | -$0.0212 | within noise (T $0.0480) | 6 / 0 / 11 |
|  | relevant 10 | $0.1782 | $0.1251 | -$0.0531 | within noise (T $0.0625) | 2 / 0 / 8 |
| Seconds / letter | all 17 | 225 | 232 | +8 | within noise (T 67) | 9 / 0 / 8 |
|  | relevant 10 | 242 | 211 | -32 | within noise (T 87) | 4 / 0 / 6 |

### Decision zone (points, all paired ads)

Zone: **harm**. All 17 ads: B − A -0.70, T 0.51; one-sided sign-flip p 0.999; without the biggest gain (`seek-95084704`) -0.76.
Relevant guard (10 ads, B − A ≥ −T): **fails** (B − A -0.72, T 0.66).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c14's A/B gaps 0.130 (17 judged letters); c16's A/B gaps 0.280 (17 judged letters). σ_w 0.638 (from c8 vs c7). Judgings per letter: A 1, B 1.
Resting on a split in c14 (graders A and B gave different points): `seek-94904560`, `seek-95084704`, `seek-95256463`.
Resting on a split in c16 (graders A and B gave different points): `seek-94932262`, `seek-95100426`, `seek-95256463`, `seek-95260505`.

## 2. What changed

| | A (c14) | B (c16) |
|---|---|---|
| Experiment | E7 | E7 |
| Created | 2026-12-07T14:29:23 | 2026-12-07T21:39:26 |
| Note | same-day control for revision optimisation A+B+C: the arm's commit 61c67fb with LETTER_REVISION_CONTROL=1 (no trim, no one-try release, claims fixes on strong); written and judged alongside the arm | revision-optimisation-2 steps 1+2: length rule + years-of-experience rows out of must-cover + checker id fix, commit b758436. vs c14: revisions 0.53 -> 0.24 (second unjudged run 0.35), cost $0.165 -> $0.143, 0 letters over 340 (all pass); points 7.99 -> 7.30 (-0.70, 2 better / 12 worse), the 7 years ads -1.25, the other 10 -0.31; one high untrue (B: 'experience building integrations'). Fails on points vs c14; vs parent c7 only CHECKs (lines 2,3,6,7), floors F1 and F10 below. Not kept pending the owner; next per gate: one more judged draw (dev-yf2 is written). |
| Kept | no | no |
| Verdict | none | fail |
| Rule (written before the run) | — | Passes when, against the same-day control c14, revisions per letter and cost per letter are both lower in each final run, no letter ships over 340 words, and the gate v1 scorecard has no WARN on points or untrue. |
| Parent | c7 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-rev-ctrl-a+dev-rev-ctrl-b` | `dev-yf-a+dev-yf-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `61c67fb` | `ed0a7a5-dirty` | yes |
| judge | `v1`: `rev-ctrl-a-1` + `rev-ctrl-b-1` on `claude-cli` | `v1`: `yf-a-1` + `yf-b-1` on `claude-cli` | yes |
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
| `untrue` | 0.12 | 0.29 | +0.18 | 0.12 | 0.34 | +0.22 | within noise (T 0.47) | 2 / 11 / 4 |
| `missed_row` | 1.09 | 1.26 | +0.18 | 0.82 | 1.04 | +0.22 | within noise (T 0.36) | 2 / 8 / 7 |
| `mix_up` | 0.12 | 0.38 | +0.26 | 0.06 | 0.19 | +0.13 | beyond noise (T 0.11) | 0 / 12 / 5 |
| `weak_example` | 0.29 | 0.41 | +0.12 | 0.16 | 0.34 | +0.18 | within noise (T 0.28) | 2 / 10 / 5 |
| `no_personal_reason` | 0.88 | 1.00 | +0.12 | 0.44 | 0.50 | +0.06 | within noise (T 0.11) | 0 / 15 / 2 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.07) | 0 / 17 / 0 |
| `generic` | 0.97 | 0.94 | -0.03 | 0.31 | 0.30 | -0.01 | within noise (T 0.04) | 1 / 15 / 1 |
| `stock_phrasing` | 0.35 | 0.00 | -0.35 | 0.10 | 0.00 | -0.10 | beyond noise (T 0.06) | 6 / 11 / 0 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.10 | 0.30 | +0.20 | 0.10 | 0.38 | +0.28 | within noise (T 0.61) | 1 / 7 / 2 |
| `missed_row` | 1.45 | 1.45 | +0.00 | 1.09 | 1.16 | +0.07 | within noise (T 0.47) | 1 / 5 / 4 |
| `mix_up` | 0.20 | 0.65 | +0.45 | 0.10 | 0.33 | +0.23 | beyond noise (T 0.14) | 0 / 5 / 5 |
| `weak_example` | 0.30 | 0.45 | +0.15 | 0.17 | 0.40 | +0.23 | within noise (T 0.36) | 1 / 6 / 3 |
| `no_personal_reason` | 0.80 | 1.00 | +0.20 | 0.40 | 0.50 | +0.10 | within noise (T 0.14) | 0 / 8 / 2 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.09) | 0 / 10 / 0 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.05) | 0 / 10 / 0 |
| `stock_phrasing` | 0.60 | 0.00 | -0.60 | 0.17 | 0.00 | -0.17 | beyond noise (T 0.08) | 6 / 4 / 0 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0703 | $0.0734 | +$0.0031 | 50 | 54 | +4 |
| `check_claims` | 1.5 → 1.2 | $0.0293 | $0.0250 | -$0.0044 | 46 | 47 | +1 |
| `revise_letter` | 0.5 → 0.2 | $0.0364 | $0.0156 | -$0.0208 | 23 | 9 | -14 |
| `match_profile` | 1.0 → 1.0 | $0.0120 | $0.0155 | +$0.0035 | 22 | 40 | +18 |
| `orchestrate` | 9.5 → 8.3 | $0.0150 | $0.0127 | -$0.0023 | 74 | 64 | -10 |
| `check_requirements` | 1.5 → 1.2 | $0.0017 | $0.0013 | -$0.0004 | 10 | 18 | +8 |
| **all steps** | | $0.1647 | $0.1434 | -$0.0212 | 224 | 232 | +8 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-95100426` | yes | 1 → 1 | 8.70 → 6.20 | -2.50 | $0.1197 → $0.1088 | 166 → 148 | `untrue` +1, `missed_row` +1, `mix_up` +1, `stock_phrasing` -1; missed rows +R9 |
| `seek-94932262` | yes | 2 → 1 | 8.20 → 6.08 | -2.12 | $0.2280 → $0.1407 | 264 → 224 | `untrue` +2, `missed_row` +0.5, `stock_phrasing` -1; missed rows +R9 |
| `seek-95085104` | no | 1 → 2 | 7.95 → 6.20 | -1.75 | $0.1258 → $0.2480 | 173 → 458 | `missed_row` +2, `weak_example` -1; missed rows +R3 +R7 |
| `seek-94904560` | yes | 1 → 1 | 8.45 → 7.20 | -1.25 | $0.1103 → $0.1098 | 138 → 169 | `weak_example` +0.5, `no_personal_reason` +1, `stock_phrasing` -1 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 8.20 | -1.00 | $0.0830 → $0.0803 | 118 → 127 | `untrue` +1 |
| `seek-94890841` | yes | 2 → 1 | 6.20 → 5.45 | -0.75 | $0.2759 → $0.1403 | 300 → 171 | `missed_row` +0.5, `mix_up` +0.5, `weak_example` -0.5, `stock_phrasing` -1; missed rows +R5 +R9 -R6 |
| `seek-95158567` | yes | 1 → 1 | 9.45 → 8.70 | -0.75 | $0.1097 → $0.1244 | 174 → 156 | `mix_up` +1, `no_personal_reason` +1, `stock_phrasing` -1 |
| `seek-95220951` | no | 1 → 2 | 7.70 → 6.95 | -0.75 | $0.1352 → $0.2419 | 175 → 323 | `missed_row` +1; missed rows +R7 |
| `seek-95220494` | no | 1 → 1 | 9.20 → 8.50 | -0.70 | $0.1098 → $0.1525 | 215 → 258 | `untrue` +1, `generic` -1 |
| `seek-95140202` | yes | 2 → 1 | 7.20 → 6.70 | -0.50 | $0.2205 → $0.1057 | 300 → 147 | `weak_example` +1 |
| `seek-95364016` | no | 2 → 1 | 7.95 → 7.70 | -0.25 | $0.1677 → $0.1185 | 238 → 175 | `missed_row` -1, `weak_example` +1; missed rows -R2 |
| `seek-95256463` | no | 3 → 2 | 8.35 → 8.20 | -0.15 | $0.3064 → $0.2073 | 347 → 304 | `untrue` -1, `missed_row` +1, `weak_example` +0.5, `generic` +0.5; missed rows +R7 |
| `seek-95110025` | yes | 1 → 1 | 6.95 → 6.95 | +0.00 | $0.0924 → $0.0971 | 174 → 226 | `missed_row` -2, `mix_up` +1, `weak_example` +1; missed rows -R6 -R8 |
| `seek-95191929` | no | 1 → 1 | 8.90 → 8.90 | +0.00 | $0.0895 → $0.1389 | 132 → 197 | — |
| `seek-95219353` | yes | 3 → 2 | 7.95 → 7.95 | +0.00 | $0.2998 → $0.2117 | 396 → 451 | — |
| `seek-95260505` | yes | 2 → 1 | 8.20 → 8.45 | +0.25 | $0.2157 → $0.1112 | 361 → 201 | `missed_row` -0.5, `stock_phrasing` -1; missed rows +R4 -R3 |
| `seek-95084704` | yes | 1 → 1 | 5.33 → 5.70 | +0.38 | $0.1099 → $0.1015 | 149 → 213 | `untrue` -1, `missed_row` +0.5, `mix_up` +1, `weak_example` -0.5 |

## 6. Left out

- Only in A (c14), not paired: none
- Only in B (c16), not paired: none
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

Checkpoint: **c16**. Parent: c14. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c16 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c16 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0.5 | 0 | **BELOW** |
| F2 | Points, mean of all letters | 7.30 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 6.94 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 5 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 4 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 2 | ≤ 4 | OK |
| F7 | Missed important rows | 19.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 6.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 7 / 4.5 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 17 | ≤ 15 | **BELOW** |
| F11 | Generic, high | 1 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 2 / 0 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 0 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 BELOW | the floor wins (§2) | **BELOW** |
| 2 | points, mean d, all letters | parent c14 | -0.70 over 17 ads | OK >= -0.25; WARN <= -0.5 | **WARN** |
| 3 | points, mean d, relevant letters | parent c14 | -0.72 over 10 ads | OK >= -0.4; WARN <= -0.6 | **WARN** |
| 4 | points, mean d, all letters | anchor c6 | -0.04 over 17 ads (vs parent -0.70) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.05 over 17 ads (vs parent +0.22) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.35 over 17 ads (vs parent +0.22) | OK <= +0.25; WARN > +0.5 | **CHECK** |
| 6 | must-cover misses, total | anchor c6 | +0.00 over 17 ads (vs parent +2.00) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.09 over 17 ads (vs parent +0.13) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.05 over 17 ads (vs parent +0.18) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.18 over 17 ads (vs parent +0.06) | OK <= +0.15; WARN > +0.3 | **CHECK** |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c14 | cost -$0.0212 (upper +$0.0036); time +8 s (upper +43 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 2 floors: F1, F10**. Change warnings: CHECK on lines 6, 7; WARN on lines 2, 3, 10.
