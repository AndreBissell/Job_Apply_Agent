# Experiment history (eval set v2)

Written by `letter_lab.py history --set v2` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again. $ are at today's prices (`client.PRICES`); differences are over the ads both checkpoints share, with their noise label (a `compare` report gives the detail).

## 1. Kept chain

Every kept checkpoint, oldest first: what is in use now is the last row.

| Checkpoint | Date | Experiment | Engine | Note | Judge | Letters | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter | Floors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c0 | 2026-11-25 | baseline | agent | dev baseline, agent engine, judge v1 | `v1` (claude-cli) | 17 | 7.13 | $0.2581 | 487 | 0.88 | 0.47 | — |
| c6 | 2026-12-01 | baseline | agent | baseline, key v2 (step 5): 6 changed letters re-judged 3 times | `v1` (claude-cli, claude-cli, claude-cli) | 17 | 7.34 | $0.2581 | 487 | 0.79 | 0.39 | — |
| c7 | 2026-12-02 | E4 | agent | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 | `v1` (claude-cli) | 17 | 7.22 | $0.1564 | 205 | 1.35 | 0.41 | all met (gate v1, pooled with c8) |
| c21 | 2026-12-09 | E7 | agent | Step 2b + checker id fix vs c20, same writer day. Revisions 0.76 vs 0.82, cost -$0.011, points +0.02: all within noise. Kept despite the line-10 WARN (the cost gain is not beyond noise): requirement failures fell 5 -> 2 as meant, at no cost in points or untrue (owner: keep if it passes). | `v1` (claude-cli) | 17 | 7.74 | $0.1853 | 280 | 1.12 | 0.24 | all met (gate v1) |
| c22 | 2026-12-09 | D-A | workflow | Workflow engine instead of the agent, written the same day as the control c20 (agent on the same letter code). Points -0.09 (within noise), cost -$0.052 and -137 s (beyond noise). Kept below floor F10 (16 letters with no personal reason, limit 15; the control had 14, within noise): a personal reason is the writer's, not the engine's. Parent c7 by name: c21 (step 2b) is not in this branch's code. | `v1` (claude-cli) | 17 | 7.63 | $0.1440 | 163 | 1.00 | 0.44 | **below F10** (gate v1) |
| c24 | 2026-12-10 | E2 | workflow | Flex PayGo for every call in a background letter, same model, prompt and code as c22. Written 2026-12-09 (15 letters) and 2026-12-10 (2, half A resumed after 3e7ed22, whose only change reaching a letter is the 30-min Flex timeout; joined with --mixed-commits). 103 of 103 calls served by Flex, 0 fallbacks. Cost $0.0835 vs $0.144 (-42%; each call exactly half, the rest is the letters' different paths), time 546 s vs 163 s (3.3x). Points -0.30 vs c22 (CHECK, not WARN; no same-day control, within writer noise); -0.01 vs anchor c6. Kept below F1: one letter (seek-95100426) offers an internship as meeting a 2+ years row, graded high by A and low by B (mean 0.5): a writer slip of the years kind (c23's target), not Flex, which changes no prompt. Below F13: one letter at 342 words (limit 340), writer variation. Kept = the code merges with the setting off; the default is step 8. | `v1` (claude-cli) | 17 | 7.33 | $0.0835 | 546 | 1.35 | 0.09 | **below F1, F13** (gate v1) |

*Floors*: the quality gate's floors the checkpoint is below, as `checkpoint --gate` recorded them (docs/quality-gate-plan.md; warnings only, never a refusal). A dash: not gated.

Change from the parent:

| Checkpoint | Parent | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|
| c0 | — | — | — | — | — | — |
| c6 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c7 | c6 | -0.12, within noise (T 0.54) | -$0.1017, beyond noise (T $0.0473) | -282, beyond noise (T 53) | +0.56, beyond noise (T 0.42) | +0.02, within noise (T 0.19) |
| c21 | c7 | +0.52, within noise (T 0.56) | +$0.0289, within noise (T $0.0473) | +76, beyond noise (T 53) | -0.24, within noise (T 0.43) | -0.18, within noise (T 0.21) |
| c22 | c7 | +0.41, within noise (T 0.56) | -$0.0124, within noise (T $0.0473) | -42, within noise (T 53) | -0.35, within noise (T 0.43) | +0.03, within noise (T 0.21) |
| c24 | c22 | -0.30, within noise (T 0.56) | -$0.0606, beyond noise (T $0.0473) | +383, beyond noise (T 53) | +0.35, within noise (T 0.43) | -0.35, beyond noise (T 0.21) |

Change from c0, the first kept checkpoint:

| Checkpoint | From | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|
| c0 | — | — | — | — | — | — |
| c6 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c7 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c21 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c22 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c24 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |

## 2. Trends

The kept chain as three line charts (GitHub draws them; VS Code's preview shows the code unless a Mermaid extension is installed). The table above has the same numbers.

Engine changes along the chain: c22 (agent → workflow).

Flex PayGo used: c24 (marked "(Flex)" on the charts). Flex PayGo serves the same model and prompt at 50% of the price, more slowly, so the drop in cost and the rise in seconds there come from the service tier, not the letter. It is a setting (`letter_flex_enabled`) for background letters; clicked letters always run standard.

```mermaid
xychart-beta
    title "Points per letter"
    x-axis ["c0", "c6", "c7", "c21", "c22", "c24 (Flex)"]
    y-axis "Points (0-10)" 0 --> 10
    line [7.1265, 7.3387, 7.2191, 7.7382, 7.6279, 7.3324]
```

```mermaid
xychart-beta
    title "Cost per letter at today's prices"
    x-axis ["c0", "c6", "c7", "c21", "c22", "c24 (Flex)"]
    y-axis "USD" 0 --> 0.33
    line [0.2581, 0.2581, 0.1564, 0.1853, 0.144, 0.0835]
```

```mermaid
xychart-beta
    title "Seconds per letter"
    x-axis ["c0", "c6", "c7", "c21", "c22", "c24 (Flex)"]
    y-axis "Seconds" 0 --> 690
    line [487.253, 487.253, 204.782, 280.459, 163.112, 545.706]
```

## 3. Not kept

Experiments that were tried and not adopted, against their parent (failures stay on record, D4).

| Checkpoint | Date | Experiment | Engine | Verdict | Note | Parent | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter | Floors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c11 | 2026-12-04 | E3 | agent | none | same-day control for E3: c7's settings (writer thinking medium), every switch at its default; written and judged alongside the tier arm (half a split across a laptop shutdown, both arms alike). Below F1 and F10: today's settings, not a change, so recorded as is | c7 | +0.75, beyond noise (T 0.56) | +$0.0292, within noise (T $0.0473) | +65, beyond noise (T 53) | -0.53, beyond noise (T 0.43) | -0.24, beyond noise (T 0.21) | **below F1, F10** (gate v1) |
| c12 | 2026-12-04 | E3 | agent | fail | E3 tier on (LETTER_SHOULD_ADDRESS=1), supported + partial important mentions; vs c11: missed rows 0.82 -> 0.26/letter (7 better, 2 worse) PASS, points -0.08 PASS, untrue 3 -> 2 PASS, weak + mix-up 8.5 -> 22 FAIL (cap 11.5), 0 over 340 words and cost +$0.028 PASS. Fails guard 3 only: plan says one retry with the tier narrowed to supported rows | c7 | +0.67, beyond noise (T 0.56) | +$0.0571, beyond noise (T $0.0473) | +94, beyond noise (T 53) | -1.09, beyond noise (T 0.43) | -0.29, beyond noise (T 0.21) | **below F1, F10** (gate v1) |
| c13 | 2026-12-04 | E3 | agent | fail | E3 retry, tier narrowed to supported rows (LETTER_SHOULD_ADDRESS=supported), 1.71 tier rows/letter vs 3.06 in c12; vs c11: missed rows 0.82 -> 0.62/letter (6 better, 2 worse) FAIL (needs <= 0.41), points -0.20 PASS, untrue 3 -> 4 PASS, weak + mix-up 8.5 -> 19.5 FAIL (cap 11.5), 0 over 340 words and cost +$0.012 PASS. Fails guards 1 and 3: the plan's one retry is spent, the tier stays off | c7 | +0.55, within noise (T 0.56) | +$0.0414, within noise (T $0.0473) | +46, within noise (T 53) | -0.74, beyond noise (T 0.43) | -0.18, within noise (T 0.21) | all met (gate v1) |
| c14 | 2026-12-07 | E7 | agent | none | same-day control for revision optimisation A+B+C: the arm's commit 61c67fb with LETTER_REVISION_CONTROL=1 (no trim, no one-try release, claims fixes on strong); written and judged alongside the arm | c7 | +0.77, beyond noise (T 0.56) | +$0.0083, within noise (T $0.0473) | +20, within noise (T 53) | -0.26, within noise (T 0.43) | -0.29, beyond noise (T 0.21) | all met (gate v1) |
| c15 | 2026-12-07 | E7 | agent | fail | revision optimisation A (trim on mid@low) + B (one-try rows) + C (claims-only fixes on mid), commit 61c67fb; vs same-day control c14: points -0.73 (4 better, 10 worse; the 2 biggest drops, -4.62 and -2.75, are trimmed letters), revisions 0.76 vs 0.53 FAIL, cost +$0.045 FAIL, 0 over 340 words PASS, gate WARN on line 3 FAIL. 6 of 13 revisions and both budget stops are a writer fault unrelated to the change (4 letters with no line breaks; future_work/writer-flat-letters.md); without them revisions 0.41. B never fired; 3 trims, 1 rejected; C ran twice. Not kept | c7 | +0.04, within noise (T 0.56) | +$0.0271, within noise (T $0.0473) | +69, beyond noise (T 53) | +0.00, within noise (T 0.43) | -0.18, within noise (T 0.21) | **below F10** (gate v1) |
| c16 | 2026-12-07 | E7 | agent | fail | revision-optimisation-2 steps 1+2: length rule + years-of-experience rows out of must-cover + checker id fix, commit b758436. vs c14: revisions 0.53 -> 0.24 (second unjudged run 0.35), cost $0.165 -> $0.143, 0 letters over 340 (all pass); points 7.99 -> 7.30 (-0.70, 2 better / 12 worse), the 7 years ads -1.25, the other 10 -0.31; one high untrue (B: 'experience building integrations'). Fails on points vs c14; vs parent c7 only CHECKs (lines 2,3,6,7), floors F1 and F10 below. Not kept pending the owner; next per gate: one more judged draw (dev-yf2 is written). | c7 | +0.08, within noise (T 0.56) | -$0.0129, within noise (T $0.0473) | +27, within noise (T 53) | -0.09, within noise (T 0.43) | -0.12, within noise (T 0.21) | **below F1, F10** (gate v1, pooled with c17) |
| c18 | 2026-12-08 | E7 | agent | fail | revision-optimisation-2 step 1 alone: length rule (about 250-300 words, never over 340), commit 3a69af9, run 2026-12-07 beside c14, judged 2026-12-08. vs c14: points 7.99 -> 7.36 (-0.64, beyond noise; relevant -0.59 within noise), cost $0.165 -> $0.145, 0 letters over 340, mean words 306 = c14; 2.5 high missed rows (c14 0), 6 untrue (c14 2). Alone vs c14 line 2 would WARN, so fails the rule. vs parent c7+c8 all OK (-0.21). Not kept pending the owner. | c7 | +0.14, within noise (T 0.56) | -$0.0117, within noise (T $0.0473) | -12, within noise (T 53) | -0.15, within noise (T 0.43) | -0.06, within noise (T 0.21) | all met (gate v1, pooled with c19) |
| c20 | 2026-12-09 | E7 | agent | none | Same-day control (2026-12-08) for step 2b and for D-A: main's letter code, agent engine (branch rev2-control, 6b28130). | c7 | +0.50, within noise (T 0.56) | +$0.0397, within noise (T $0.0473) | +95, beyond noise (T 53) | -0.41, within noise (T 0.43) | -0.18, within noise (T 0.21) | **below F1** (gate v1) |
| c23 | 2026-12-09 | D-A+2b | workflow | fail | Workflow + years rows steps 2 and 2b (dc7444a, 8c8ae3d), written and judged 2026-12-09, judged in 10 panels as letters finished. Points +0.23 (within noise; the two years-only ads +1.80 and +2.23), untrue lower, but cost +$0.026 and +56 s a letter and revisions 8 -> 11: fails its rule. A same-day cost check of the workflow alone (63801ce, runs dev-wfc-a/-b, written, not judged) came out $0.143 and 163 s, the same as c22, so the rise is the change, not the day. Below F1: one high stretch on a non-years row (writer variation). Not kept; c22 stays the baseline. | c22 | +0.23, within noise (T 0.56) | +$0.0261, within noise (T $0.0473) | +56, beyond noise (T 53) | -0.06, within noise (T 0.43) | -0.21, within noise (T 0.21) | **below F1** (gate v1) |

## 4. Measure checkpoints

Experiments measured without writing letters (E1-style), one table per experiment.

### E1

| Checkpoint | Date | Kept | Verdict | Note | G_control | U_m_control | S_control | G_explain | U_m_explain | S_explain | cost_control | cost_explain |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c9 | 2026-12-03 | no | fail | match-score dev, 2 runs per arm: control U_m 1.0 (<2) closes the U-route; explain G gain 0 on the G-route and +27% cost; second_look not run (it can only raise G). LETTER_MATCH_VARIANT stays control. | 14.5 | 1 | 155.5 | 14.5 | 1.5 | 156 | 0.2269 | 0.2892 |

### E8

| Checkpoint | Date | Kept | Verdict | Note | fp_control | ff_control | agree_runs_control | fp_strict_small | ff_strict_small | agree_runs_strict_small | fp_strict_mid | ff_strict_mid | extra_per_letter_strict_mid | fp_must_control | judge_N_must | judge_N_optional | spend_usd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c10 | 2026-12-03 | no | fail | req-check on 51 judged dev letters (336 missable rows, judge Y 279): strict/small fails (f.fail 41 > 27.9, run 2 f.pass 10 > 9.25, runs agree 87.5%); strict/mid fails (f.fail 151, +$0.023/letter; run 2 skipped by the cost guard). Control already misses only 2 of 3 judge-N must-cover rows; 47 of 50 judge-N rows are optional rows the checker never blocks on (the E3 target). Code in 9b95402, switches stay control/small. | 18.5 | 11.5 | 0.929 | 9 | 41 | 0.875 | 1 | 151 | 0.0229 | 2 | 3 | 47 | 1.02 |


## 5. Noise references

Each repeat check (A/A): how much a letter's number moved between two checkpoints that should match (s, the standard deviation of the per-letter differences). `compare` uses the most recent one that fits (plan §3.3). *Never moved* = s is 0, which gives no reference.

| Measure | c1 vs c0 (judge-only, 17 letters, 1 judging) | c2 vs c0 (judge-only, 17 letters, 1 judging) | c3 vs c0 (judge-only, 17 letters, 1 judging) | c4 vs c0 (judge-only, 17 letters, 1 judging) | c8 vs c7 (writer+judge, 17 letters, 1 judging) | c17 vs c16 (writer+judge, 17 letters, 1 judging) | c19 vs c18 (writer+judge, 17 letters, 1 judging) |
|---|---|---|---|---|---|---|---|
| Points (0-10) | 0.65 | 0.70 | 0.58 | 0.88 | 1.05 | 1.05 | 1.16 |
| $ / letter, today's prices | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | $0.0989 | $0.0607 | $0.0976 |
| $ / letter, as recorded | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | $0.0989 | $0.0607 | $0.0976 |
| Seconds / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | 138 | 98 | 109 |
| Drafts / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | 0.94 | 0.49 | 0.99 |
| untrue: instances / letter | 0.33 | 0.24 | 0.33 | 0.35 | 0.97 | 0.75 | 0.43 |
| untrue: points lost / letter | 0.33 | 0.24 | 0.33 | 0.35 | 0.97 | 0.78 | 0.43 |
| missed_row: instances / letter | 0.43 | 0.35 | 0.24 | 0.43 | 0.91 | 0.99 | 0.88 |
| missed_row: points lost / letter | 0.56 | 0.53 | 0.36 | 0.64 | 0.74 | 1.05 | 0.82 |
| mix_up: instances / letter | 0.24 | 0.24 | 0.35 | 0.24 | 0.30 | 0.56 | 0.60 |
| mix_up: points lost / letter | 0.12 | 0.12 | 0.30 | 0.12 | 0.15 | 0.28 | 0.30 |
| weak_example: instances / letter | 0 (never moved) | 0.24 | 0 (never moved) | 0.24 | 0.69 | 0.51 | 0.56 |
| weak_example: points lost / letter | 0 (never moved) | 0.12 | 0 (never moved) | 0.12 | 0.57 | 0.38 | 0.41 |
| no_personal_reason: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.45 | 0.39 | 0.51 |
| no_personal_reason: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.23 | 0.20 | 0.26 |
| too_long: instances / letter | 0 (never moved) | 0.35 | 0.35 | 0 (never moved) | 0.28 | 0.24 | 0.37 |
| too_long: points lost / letter | 0 (never moved) | 0.18 | 0.18 | 0 (never moved) | 0.14 | 0.12 | 0.19 |
| generic: instances / letter | 0 (never moved) | 0 (never moved) | 0.24 | 0.24 | 0.12 | 0.28 | 0.26 |
| generic: points lost / letter | 0 (never moved) | 0 (never moved) | 0.07 | 0.07 | 0.08 | 0.08 | 0.11 |
| stock_phrasing: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.49 | 0.33 | 0.61 |
| stock_phrasing: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.12 | 0.08 | 0.15 |
