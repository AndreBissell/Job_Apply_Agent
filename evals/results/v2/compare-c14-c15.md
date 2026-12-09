# Compare c14 → c15

Written by `letter_lab.py compare --set v2 c14 c15` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again.

## 1. Headline

A = **c14** (E7): run `dev-rev-ctrl-a+dev-rev-ctrl-b`, judged `rev-ctrl-a-1` + `rev-ctrl-b-1`.  
B = **c15** (E7): run `dev-rev-abc-a+dev-rev-abc-b`, judged `rev-abc-a-1` + `rev-abc-b-1`.

| Measure | Ads | A (c14) | B (c15) | B − A | Noise | Ads up / same / down |
|---|---|---|---|---|---|---|
| Points (0-10) | all 17 | 7.99 | 7.26 | -0.73 | beyond noise (T 0.51) | 4 / 3 / 10 |
|  | relevant 10 | 7.66 | 6.65 | -1.01 | beyond noise (T 0.66) | 2 / 1 / 7 |
| $ / letter, today's prices | all 17 | $0.1647 | $0.1835 | +$0.0188 | within noise (T $0.0480) | 10 / 0 / 7 |
|  | relevant 10 | $0.1782 | $0.1928 | +$0.0146 | within noise (T $0.0625) | 5 / 0 / 5 |
| $ / letter, as recorded | all 17 | $0.1647 | $0.1835 | +$0.0188 | within noise (T $0.0480) | 10 / 0 / 7 |
|  | relevant 10 | $0.1782 | $0.1928 | +$0.0146 | within noise (T $0.0625) | 5 / 0 / 5 |
| Seconds / letter | all 17 | 225 | 273 | +49 | within noise (T 67) | 10 / 0 / 7 |
|  | relevant 10 | 242 | 275 | +33 | within noise (T 87) | 5 / 0 / 5 |

### Decision zone (points, all paired ads)

Zone: **harm**. All 17 ads: B − A -0.73, T 0.51; one-sided sign-flip p 0.990; without the biggest gain (`seek-95084704`) -0.86.
Relevant guard (10 ads, B − A ≥ −T): **fails** (B − A -1.01, T 0.66).
Noise: σ_j 0.379, the largest of same-input repeats 0.379 (34 df over 17 letters); c14's A/B gaps 0.130 (17 judged letters); c15's A/B gaps 0.293 (17 judged letters). σ_w 0.638 (from c8 vs c7). Judgings per letter: A 1, B 1.
Resting on a split in c14 (graders A and B gave different points): `seek-94904560`, `seek-95084704`, `seek-95256463`.
Resting on a split in c15 (graders A and B gave different points): `seek-94904560`, `seek-94932262`, `seek-95140202`, `seek-95220951`, `seek-95260505`.

## 2. What changed

| | A (c14) | B (c15) |
|---|---|---|
| Experiment | E7 | E7 |
| Created | 2026-12-07T14:29:23 | 2026-12-07T14:30:30 |
| Note | same-day control for revision optimisation A+B+C: the arm's commit 61c67fb with LETTER_REVISION_CONTROL=1 (no trim, no one-try release, claims fixes on strong); written and judged alongside the arm | revision optimisation A (trim on mid@low) + B (one-try rows) + C (claims-only fixes on mid), commit 61c67fb; vs same-day control c14: points -0.73 (4 better, 10 worse; the 2 biggest drops, -4.62 and -2.75, are trimmed letters), revisions 0.76 vs 0.53 FAIL, cost +$0.045 FAIL, 0 over 340 words PASS, gate WARN on line 3 FAIL. 6 of 13 revisions and both budget stops are a writer fault unrelated to the change (4 letters with no line breaks; future_work/writer-flat-letters.md); without them revisions 0.41. B never fired; 3 trims, 1 rejected; C ran twice. Not kept |
| Kept | no | no |
| Verdict | none | fail |
| Rule (written before the run) | — | Judged run passes when, against the same-day control: revisions per letter <= 0.30; cost per letter down >= $0.03; no letter shipped over 340 words; gate v1 scorecard has no WARN on points or untrue. |
| Parent | c7 | c7 |
| Repeats (A/A of) | — | — |
| Replaces | — | — |

Settings (prices are $ per 1M tokens: input / output / cached input; *unknown* = the run did not save it and it was not typed in):

| Setting | A | B | Differs |
|---|---|---|---|
| run | `dev-rev-ctrl-a+dev-rev-ctrl-b` | `dev-rev-abc-a+dev-rev-abc-b` | yes |
| engine | `agent` | `agent` |  |
| commit | `61c67fb` | `61c67fb` |  |
| judge | `v1`: `rev-ctrl-a-1` + `rev-ctrl-b-1` on `claude-cli` | `v1`: `rev-abc-a-1` + `rev-abc-b-1` on `claude-cli` | yes |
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
| `untrue` | 0.12 | 0.24 | +0.12 | 0.12 | 0.24 | +0.12 | within noise (T 0.47) | 2 / 11 / 4 |
| `missed_row` | 1.09 | 1.35 | +0.26 | 0.82 | 1.12 | +0.31 | within noise (T 0.36) | 4 / 6 / 7 |
| `mix_up` | 0.12 | 0.38 | +0.26 | 0.06 | 0.19 | +0.13 | beyond noise (T 0.11) | 1 / 10 / 6 |
| `weak_example` | 0.29 | 0.41 | +0.12 | 0.16 | 0.31 | +0.15 | within noise (T 0.28) | 1 / 12 / 4 |
| `no_personal_reason` | 0.88 | 0.91 | +0.03 | 0.44 | 0.46 | +0.01 | within noise (T 0.11) | 2 / 13 / 2 |
| `too_long` | 0.00 | 0.12 | +0.12 | 0.00 | 0.06 | +0.06 | within noise (T 0.07) | 0 / 15 / 2 |
| `generic` | 0.97 | 0.91 | -0.06 | 0.31 | 0.29 | -0.02 | within noise (T 0.04) | 2 / 14 / 1 |
| `stock_phrasing` | 0.35 | 0.29 | -0.06 | 0.10 | 0.07 | -0.03 | within noise (T 0.06) | 5 / 9 / 3 |

### Relevant ads (10)

| Problem | Instances A | B | B − A | Points lost A | B | B − A | Noise (points lost) | Letters better / same / worse |
|---|---|---|---|---|---|---|---|---|
| `untrue` | 0.10 | 0.40 | +0.30 | 0.10 | 0.40 | +0.30 | within noise (T 0.61) | 1 / 5 / 4 |
| `missed_row` | 1.45 | 1.65 | +0.20 | 1.09 | 1.35 | +0.26 | within noise (T 0.47) | 3 / 3 / 4 |
| `mix_up` | 0.20 | 0.55 | +0.35 | 0.10 | 0.28 | +0.17 | beyond noise (T 0.14) | 1 / 4 / 5 |
| `weak_example` | 0.30 | 0.60 | +0.30 | 0.17 | 0.42 | +0.25 | within noise (T 0.36) | 0 / 7 / 3 |
| `no_personal_reason` | 0.80 | 0.95 | +0.15 | 0.40 | 0.47 | +0.07 | within noise (T 0.14) | 1 / 7 / 2 |
| `too_long` | 0.00 | 0.10 | +0.10 | 0.00 | 0.05 | +0.05 | within noise (T 0.09) | 0 / 9 / 1 |
| `generic` | 1.00 | 1.00 | +0.00 | 0.30 | 0.30 | +0.00 | within noise (T 0.05) | 0 / 10 / 0 |
| `stock_phrasing` | 0.60 | 0.30 | -0.30 | 0.17 | 0.07 | -0.10 | beyond noise (T 0.08) | 5 / 4 / 1 |

## 4. Cost and time by step

Per `llm_usage` task, per letter over the 17 paired letters, at today's prices. Seconds are the time inside that step's model calls; a letter's wall-clock time (headline) also counts code and waits.

| Step | Calls / letter A → B | $ A | $ B | $ B − A | Seconds A | Seconds B | Seconds B − A |
|---|---|---|---|---|---|---|---|
| `generate_letter` | 1.0 → 1.0 | $0.0703 | $0.0732 | +$0.0029 | 50 | 54 | +4 |
| `revise_letter` | 0.5 → 0.8 | $0.0364 | $0.0462 | +$0.0099 | 23 | 33 | +11 |
| `check_claims` | 1.5 → 1.8 | $0.0293 | $0.0316 | +$0.0022 | 46 | 58 | +12 |
| `orchestrate` | 9.5 → 10.4 | $0.0150 | $0.0162 | +$0.0012 | 74 | 90 | +16 |
| `match_profile` | 1.0 → 1.0 | $0.0120 | $0.0133 | +$0.0013 | 22 | 24 | +2 |
| `check_requirements` | 1.5 → 1.7 | $0.0017 | $0.0018 | +$0.0002 | 10 | 11 | +1 |
| `trim_letter` | 0.0 → 0.2 | $0.0000 | $0.0011 | +$0.0011 | 0 | 2 | +2 |
| **all steps** | | $0.1647 | $0.1835 | +$0.0188 | 224 | 273 | +49 |

## 5. Per letter

One row per paired ad, the letter that fell most first. Points in brackets are each judging's score when a checkpoint averages several. $ at today's prices.

| Ad | Relevant | Drafts A → B | Points A → B | Δ | $ A → B | Seconds A → B | What changed |
|---|---|---|---|---|---|---|---|
| `seek-94932262` | yes | 2 → 2 | 8.20 → 3.58 | -4.62 | $0.2280 → $0.1929 | 264 → 327 | `untrue` +1.5, `missed_row` +3.5, `no_personal_reason` -0.5; missed rows +R1b +R6 +R7 +R8 |
| `seek-95140202` | yes | 2 → 1 | 7.20 → 4.45 | -2.75 | $0.2205 → $0.1413 | 300 → 162 | `untrue` +0.5, `mix_up` +0.5, `weak_example` +2; missed rows +R2 -R8 |
| `seek-95260505` | yes | 2 → 1 | 8.20 → 6.95 | -1.25 | $0.2157 → $0.1182 | 361 → 166 | `untrue` +1, `missed_row` -0.5, `mix_up` +1, `stock_phrasing` -1; missed rows +R4 -R3 |
| `seek-94890841` | yes | 2 → 1 | 6.20 → 5.20 | -1.00 | $0.2759 → $0.1195 | 300 → 202 | `missed_row` +1, `mix_up` +1, `stock_phrasing` -1; missed rows +R9 |
| `seek-95085104` | no | 1 → 1 | 7.95 → 6.95 | -1.00 | $0.1258 → $0.1147 | 173 → 160 | `missed_row` +1, `weak_example` -1; missed rows +R4 |
| `seek-95158567` | yes | 1 → 2 | 9.45 → 8.45 | -1.00 | $0.1097 → $0.2267 | 174 → 404 | `missed_row` +1, `no_personal_reason` +1, `stock_phrasing` -1; missed rows +R11 |
| `seek-95220951` | no | 1 → 2 | 7.70 → 6.72 | -0.98 | $0.1352 → $0.1951 | 175 → 366 | `missed_row` +1.5, `generic` -0.5; missed rows +R7 +R12 |
| `seek-94904560` | yes | 1 → 3 | 8.45 → 7.58 | -0.87 | $0.1103 → $0.2818 | 138 → 366 | `missed_row` +0.5, `weak_example` +0.5, `no_personal_reason` +1, `stock_phrasing` -1; missed rows +R6 |
| `seek-95191929` | no | 1 → 1 | 8.90 → 8.40 | -0.50 | $0.0895 → $0.0991 | 132 → 145 | `too_long` +1 |
| `seek-95100426` | yes | 1 → 2 | 8.70 → 8.45 | -0.25 | $0.1197 → $0.1991 | 166 → 289 | `mix_up` +1 |
| `seek-95110025` | yes | 1 → 1 | 6.95 → 6.95 | +0.00 | $0.0924 → $0.1144 | 174 → 139 | `missed_row` -1, `mix_up` +1, `stock_phrasing` +1; missed rows -R5 |
| `seek-95205206` | no | 1 → 1 | 9.20 → 9.20 | +0.00 | $0.0830 → $0.1110 | 118 → 151 | — |
| `seek-95364016` | no | 2 → 1 | 7.95 → 7.95 | +0.00 | $0.1677 → $0.0990 | 238 → 131 | `missed_row` -1, `stock_phrasing` +1; missed rows -R2 |
| `seek-95220494` | no | 1 → 2 | 9.20 → 9.25 | +0.05 | $0.1098 → $0.2338 | 215 → 363 | `generic` -1, `stock_phrasing` +1 |
| `seek-95256463` | no | 3 → 3 | 8.35 → 8.45 | +0.10 | $0.3064 → $0.3390 | 347 → 581 | `untrue` -1, `missed_row` +1, `mix_up` +1, `no_personal_reason` -1, `generic` +0.5; missed rows +R7 |
| `seek-95219353` | yes | 3 → 3 | 7.95 → 8.20 | +0.25 | $0.2998 → $0.2568 | 396 → 364 | `untrue` +1, `missed_row` -1, `mix_up` -1; missed rows -R11 |
| `seek-95084704` | yes | 1 → 3 | 5.33 → 6.70 | +1.38 | $0.1099 → $0.2771 | 149 → 329 | `untrue` -1, `missed_row` -1.5, `weak_example` +0.5, `too_long` +1; missed rows -R8 |

## 6. Left out

- Only in A (c14), not paired: none
- Only in B (c15), not paired: none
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

Checkpoint: **c15**. Parent: c14. Anchor: c6.
Unit: totals over the 17 dev letters, A/B grader mean (c15 1 judging; several judgings are averaged).

### Floors (§2)

| # | Floor | c15 | Limit | Result |
|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | 0 | 0 | OK |
| F2 | Points, mean of all letters | 7.26 | ≥ 6.8 | OK |
| F3 | Points, mean of the relevant letters | 6.65 | ≥ 6.5 | OK |
| F4 | Untrue claims, all levels | 4 | ≤ 11 | OK |
| F5 | Letters with any untrue claim | 3.5 | ≤ 9 | OK |
| F6 | Missed must-cover rows | 2.5 | ≤ 4 | OK |
| F7 | Missed important rows | 20.5 | ≤ 22 | OK |
| F8 | Mix-ups, all levels / high | 6.5 / 0 | ≤ 11 / ≤ 2 | OK |
| F9 | Weak examples, all levels / high | 7 / 3.5 | ≤ 13 / ≤ 6 | OK |
| F10 | Letters with no personal reason | 15.5 | ≤ 15 | **BELOW** |
| F11 | Generic, high | 1 | ≤ 3 | OK |
| F12 | Stock phrasing, high (12+ hits) | 0 | ≤ 6 | OK |
| F13 | Letters over 340 words / too long, high | 0 / 0 | 0 / 0 | OK |
| F14 | Bad letters: below 6.0 / below 5.0 | 3 / 2 | ≤ 5 / ≤ 2 | OK |
| F15 | Letters that stopped at a limit (never clean) | 2 | ≤ 2 | OK |

### Change warnings (§3)

| Line | Check | Against | Value | Rule | Result |
|---|---|---|---|---|---|
| 0 | Run valid | — | valid | 17 letters, all judged; dev split, judge v1, A/B mean | OK |
| 1 | Truth floor | — | F1 OK | the floor wins (§2) | OK |
| 2 | points, mean d, all letters | parent c14 | -0.73 over 17 ads | OK >= -0.25; WARN <= -0.5 | **WARN** |
| 3 | points, mean d, relevant letters | parent c14 | -1.01 over 10 ads | OK >= -0.4; WARN <= -0.6 | **WARN** |
| 4 | points, mean d, all letters | anchor c6 | -0.08 over 17 ads (vs parent -0.73) | OK >= -0.25; WARN < -0.4 | OK |
| 5 | untrue, points lost / letter | anchor c6 | -0.16 over 17 ads (vs parent +0.12) | OK <= +0.25; WARN > +0.5 | OK |
| 6 | missed rows, points lost / letter | anchor c6 | +0.44 over 17 ads (vs parent +0.31) | OK <= +0.25; WARN > +0.5 | **CHECK** |
| 6 | must-cover misses, total | anchor c6 | +0.50 over 17 ads (vs parent +2.50) | OK <= +2; WARN > +2 | OK |
| 7 | mix-up, points lost / letter | anchor c6 | -0.09 over 17 ads (vs parent +0.13) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | weak example, points lost / letter | anchor c6 | -0.08 over 17 ads (vs parent +0.15) | OK <= +0.15; WARN > +0.3 | OK |
| 7 | no personal reason, points lost / letter | anchor c6 | +0.13 over 17 ads (vs parent +0.01) | OK <= +0.15; WARN > +0.3 | OK |
| 8 | Tails | — | F14 OK | the floor wins (§2) | OK |
| 9 | Process | — | F13 OK, F15 OK | the floor wins (§2) | OK |
| 10 | Cost and time | parent c14 | cost +$0.0188 (upper +$0.0493); time +49 s (upper +94 s) | OK: cost or time 90% upper bound < 0, and the plan's own target | **WARN** |

Results: OK = nothing to do. CHECK = one extra writer draw of the arm (a repeat, `--aa-of`), decided on the draws pooled; at most one extra draw. WARN = keeping it anyway takes a reason in the checkpoint note.

Result: **below 1 floor: F10**. Change warnings: CHECK on line 6; WARN on lines 2, 3, 10.
