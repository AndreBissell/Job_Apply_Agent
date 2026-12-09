# Compare c14 → c18

Written by `letter_lab.py compare --set v2 c14 c18` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c14** (E7): run `dev-rev-ctrl-a+dev-rev-ctrl-b`, judged `rev-ctrl-a-1` + `rev-ctrl-b-1`.  
B = **c18** (E7): run `dev-len-rule-a+dev-len-rule-b`, judged `len-rule-a-1` + `len-rule-b-1`.

| Measure | Ads | A (c14) | B (c18) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.99 | 7.36 | -0.64 | beyond noise (T 0.56) | 6 / 0 / 11 |
|  | relevant 10 | 7.66 | 7.08 | -0.59 | within noise (T 0.73) | 4 / 0 / 6 |
| $ / letter, today's prices | all 17 | $0.1647 | $0.1447 | -$0.0200 | within noise (T $0.0473) | 9 / 0 / 8 |
|  | relevant 10 | $0.1782 | $0.1380 | -$0.0402 | within noise (T $0.0617) | 4 / 0 / 6 |
| $ / letter, as recorded | all 17 | $0.1647 | $0.1447 | -$0.0200 | within noise (T $0.0473) | 9 / 0 / 8 |
|  | relevant 10 | $0.1782 | $0.1380 | -$0.0402 | within noise (T $0.0617) | 4 / 0 / 6 |
| Seconds / letter | all 17 | 225 | 193 | -32 | within noise (T 53) | 7 / 0 / 10 |
|  | relevant 10 | 242 | 191 | -51 | within noise (T 69) | 3 / 0 / 7 |

### Decision zone (points, all paired ads)

Zone: **harm**. All 17 ads: B − A -0.64, T 0.56; one-sided sign-flip p 0.987; without the biggest gain (`seek-95084704`) -0.75.
Relevant guard (10 ads, B − A ≥ −T): **holds** (B − A -0.59, T 0.73).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c14's A/B gaps 0.130 (17 judged letters); c18's A/B gaps 0.290 (17 judged letters). σ_w 0.725 (from c19 vs c18). Judgings per letter: A 1, B 1.
Resting on a split in c14 (graders A and B gave different points): `seek-94904560`, `seek-95084704`, `seek-95256463`.
Resting on a split in c18 (graders A and B gave different points): `seek-94904560`, `seek-94932262`, `seek-95110025`, `seek-95140202`, `seek-95220494`, `seek-95220951`, `seek-95364016`.

## 2. What changed

| | A (c14) | B (c18) |
|---|---|---|
| Experiment | E7 | E7 |
| Created | 2026-12-07T14:29:23 | 2026-12-08T13:30:59 |
| Note | same-day control for revision optimisation A+B+C: the arm's commit 61c67fb with LETTER_REVISION_CONTROL=1 (no trim, no one-try release, claims fixes on strong); written and judged alongside the arm | revision-optimisation-2 step 1 alone: length rule (about 250-300 words, never over 340), commit 3a69af9, run 2026-12-07 beside c14, judged 2026-12-08. vs c14: points 7.99 -> 7.36 (-0.64, beyond noise; relevant -0.59 within noise), cost $0.165 -> $0.145, 0 letters over 340, mean words 306 = c14; 2.5 high missed rows (c14 0), 6 untrue (c14 2). Alone vs c14 line 2 would WARN, so fails the rule. vs parent c7+c8 all OK (-0.21). Not kept pending the owner. |
| Kept | no | no |
| Verdict | none | fail |
| Rule (written before the run) | — | passes when, against c14, gate v1 shows no WARN on points (lines 2, 3) or untrue in either draw |
| Parent | c7 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-rev-ctrl-a+dev-rev-ctrl-b` | `dev-len-rule-a+dev-len-rule-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `61c67fb` | `3a69af9` | yes |
| judge | `v1`: `rev-ctrl-a-1` + `rev-ctrl-b-1` on `claude-cli` | `v1`: `len-rule-a-1` + `len-rule-b-1` on `claude-cli` | yes |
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
| `untrue` | 0.12 | 0.35 | +0.24 | 0.12 | 0.35 | +0.24 | beyond noise (T 0.21) | 2 / 8 / 7 |
| `missed_row` | 1.09 | 1.21 | +0.12 | 0.82 | 1.01 | +0.20 | within noise (T 0.40) | 4 / 9 / 4 |
| `mix_up` | 0.12 | 0.18 | +0.06 | 0.06 | 0.09 | +0.03 | within noise (T 0.15) | 2 / 12 / 3 |
| `weak_example` | 0.29 | 0.53 | +0.24 | 0.16 | 0.35 | +0.19 | within noise (T 0.20) | 1 / 10 / 6 |
| `no_personal_reason` | 0.88 | 0.85 | -0.03 | 0.44 | 0.43 | -0.01 | within noise (T 0.12) | 3 / 12 / 2 |
| `too_long` | 0.00 | 0.06 | +0.06 | 0.00 | 0.03 | +0.03 | within noise (T 0.09) | 0 / 16 / 1 |
| `generic` | 0.97 | 0.97 | +0.00 | 0.31 | 0.29 | -0.02 | within noise (T 0.05) | 2 / 14 / 1 |
| `stock_phrasing` | 0.35 | 0.35 | +0.00 | 0.10 | 0.09 | -0.01 | within noise (T 0.07) | 3 / 12 / 2 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.10 | 0.30 | +0.20 | 0.10 | 0.30 | +0.20 | within noise (T 0.27) | 1 / 5 / 4 |
| `missed_row` | 1.45 | 1.50 | +0.05 | 1.09 | 1.27 | +0.19 | within noise (T 0.52) | 3 / 5 / 2 |
| `mix_up` | 0.20 | 0.20 | +0.00 | 0.10 | 0.10 | +0.00 | within noise (T 0.19) | 2 / 6 / 2 |
| `weak_example` | 0.30 | 0.60 | +0.30 | 0.17 | 0.40 | +0.23 | within noise (T 0.26) | 0 / 6 / 4 |
| `no_personal_reason` | 0.80 | 0.80 | +0.00 | 0.40 | 0.40 | +0.00 | within noise (T 0.16) | 2 / 6 / 2 |
| `too_long` | 0.00 | 0.00 | +0.00 | 0.00 | 0.00 | +0.00 | within noise (T 0.12) | 0 / 10 / 0 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.07) | 0 / 10 / 0 |
| `stock_phrasing` | 0.60 | 0.60 | +0.00 | 0.17 | 0.15 | -0.03 | within noise (T 0.10) | 3 / 5 / 2 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0703 | $0.0765 | +$0.0062 | 50 | 54 | +3 |
| `check_claims` | 1.5 → 1.3 | $0.0293 | $0.0229 | -$0.0064 | 46 | 40 | -6 |
| `revise_letter` | 0.5 → 0.3 | $0.0364 | $0.0176 | -$0.0187 | 23 | 12 | -11 |
| `orchestrate` | 9.5 → 8.6 | $0.0150 | $0.0135 | -$0.0016 | 74 | 53 | -21 |
| `match_profile` | 1.0 → 1.0 | $0.0120 | $0.0127 | +$0.0008 | 22 | 24 | +2 |
| `check_requirements` | 1.5 → 1.2 | $0.0017 | $0.0014 | -$0.0003 | 10 | 11 | +1 |
| **all steps** | | $0.1647 | $0.1447 | -$0.0200 | 224 | 192 | -32 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-94932262` | yes | 2 → 2 | 8.20 → 4.83 | -3.37 | $0.2280 → $0.1799 | 264 → 228 | `untrue` +1, `missed_row` +1.5, `mix_up` +1; missed rows +R1b +R8 |
| `seek-95140202` | yes | 2 → 1 | 7.20 → 5.70 | -1.50 | $0.2205 → $0.1132 | 300 → 156 | `untrue` +0.5, `missed_row` +1, `mix_up` -1, `weak_example` +1, `no_personal_reason` -1; missed rows +R6 |
| `seek-95220951` | no | 1 → 1 | 7.70 → 6.20 | -1.50 | $0.1352 → $0.1437 | 175 → 181 | `missed_row` +1.5; missed rows +R6 +R7 |
| `seek-95364016` | no | 2 → 1 | 7.95 → 6.45 | -1.50 | $0.1677 → $0.0950 | 238 → 125 | `untrue` +1, `missed_row` -1, `weak_example` +1, `no_personal_reason` -0.5, `too_long` +1; missed rows -R2 |
| `seek-94904560` | yes | 1 → 1 | 8.45 → 6.95 | -1.50 | $0.1103 → $0.1138 | 138 → 241 | `untrue` +0.5, `weak_example` +0.5, `no_personal_reason` +1 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 8.20 | -1.00 | $0.0830 → $0.0964 | 118 → 165 | `untrue` +1 |
| `seek-95110025` | yes | 1 → 1 | 6.95 → 6.08 | -0.88 | $0.0924 → $0.1042 | 174 → 131 | `missed_row` -0.5, `weak_example` +1, `stock_phrasing` +1 |
| `seek-95085104` | no | 1 → 3 | 7.95 → 7.20 | -0.75 | $0.1258 → $0.3490 | 173 → 395 | `missed_row` +1, `mix_up` +1, `weak_example` -1; missed rows +R3 |
| `seek-95219353` | yes | 3 → 1 | 7.95 → 7.20 | -0.75 | $0.2998 → $0.1358 | 396 → 208 | `untrue` +1, `mix_up` -1, `stock_phrasing` +1 |
| `seek-95191929` | no | 1 → 1 | 8.90 → 8.20 | -0.70 | $0.0895 → $0.1343 | 132 → 170 | `untrue` +1 |
| `seek-95158567` | yes | 1 → 1 | 9.45 → 8.95 | -0.50 | $0.1097 → $0.0942 | 174 → 132 | `no_personal_reason` +1 |
| `seek-95220494` | no | 1 → 1 | 9.20 → 9.35 | +0.15 | $0.1098 → $0.1295 | 215 → 158 | `generic` -0.5 |
| `seek-94890841` | yes | 2 → 1 | 6.20 → 6.45 | +0.25 | $0.2759 → $0.1250 | 300 → 164 | `stock_phrasing` -1 |
| `seek-95100426` | yes | 1 → 3 | 8.70 → 8.95 | +0.25 | $0.1197 → $0.2717 | 166 → 342 | — |
| `seek-95256463` | no | 3 → 1 | 8.35 → 8.70 | +0.35 | $0.3064 → $0.1322 | 347 → 171 | `untrue` -1, `weak_example` +1, `generic` +0.5 |
| `seek-95260505` | yes | 2 → 1 | 8.20 → 9.20 | +1.00 | $0.2157 → $0.1224 | 361 → 151 | `missed_row` -1, `mix_up` +1, `no_personal_reason` -1, `stock_phrasing` -1; missed rows -R3 |
| `seek-95084704` | yes | 1 → 1 | 5.33 → 6.45 | +1.12 | $0.1099 → $0.1198 | 149 → 157 | `untrue` -1, `missed_row` -0.5, `weak_example` +0.5; missed rows -R8 |

## 6. Left out

- Only in A (c14), not paired: none
- Only in B (c18), not paired: none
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

Checkpoint: **c18 + c19** (2 writer draws pooled). Parent: c14. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c18 1 judging, c19 1 judging; several judgings are averaged, several draws are pooled: the mean of each draw's value).

### Floors (§2)

| # | Floor | c18 + c19 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0 | 0 | OK |
| F2 | Points, mean of all letters | 7.58 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 7.34 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 4.5 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 4.5 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 1.5 | ≤ 4 | OK |
| F7 | Missed important rows | 19 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 2.8 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 6.5 / 2.2 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 14.8 | ≤ 15 | OK |
| F11 | Generic, high | 0.5 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 1.5 / 0.5 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 0 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 OK | the floor wins (§2) | OK |
| 2 | points, mean d, all letters | parent c14 | -0.41 over 17 ads | OK >= -0.25; WARN <= -0.5 | **CHECK** |
| 3 | points, mean d, relevant letters | parent c14 | -0.32 over 10 ads | OK >= -0.4; WARN <= -0.6 | OK |
| 4 | points, mean d, all letters | anchor c6 | +0.24 over 17 ads (vs parent -0.41) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.13 over 17 ads (vs parent +0.15) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.29 over 17 ads (vs parent +0.15) | OK <= +0.25; WARN > +0.5 | **CHECK** |
| 6 | must-cover misses, total | anchor c6 | -0.50 over 17 ads (vs parent +1.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.20 over 17 ads (vs parent +0.02) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.13 over 17 ads (vs parent +0.10) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.11 over 17 ads (vs parent -0.01) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c14 | cost -$0.0089 (upper +$0.0145); time -17 s (upper +13 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **all floors met**. Change warnings: CHECK on lines 2, 6; WARN on line 10.
