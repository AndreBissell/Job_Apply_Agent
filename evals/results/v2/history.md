# Experiment history (eval set v2)

Written by `letter_lab.py history --set v2` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again. $ are at today's prices (`client.PRICES`); differences are over the ads both checkpoints share, with their noise label (a `compare` report gives the detail).

## 1. Kept chain

Every kept checkpoint, oldest first: what is in use now is the last row.

| Checkpoint | Date | Experiment | Note | Judge | Letters | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter | Floors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c0 | 2026-11-25 | baseline | dev baseline, agent engine, judge v1 | `v1` (claude-cli) | 17 | 7.13 | $0.2581 | 487 | 0.88 | 0.47 | — |
| c6 | 2026-12-01 | baseline | baseline, key v2 (step 5): 6 changed letters re-judged 3 times | `v1` (claude-cli, claude-cli, claude-cli) | 17 | 7.34 | $0.2581 | 487 | 0.79 | 0.39 | — |
| c7 | 2026-12-02 | E4 | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 | `v1` (claude-cli) | 17 | 7.22 | $0.1564 | 205 | 1.35 | 0.41 | all met (gate v1, pooled with c8) |

*Floors*: the quality gate's floors the checkpoint is below, as `checkpoint --gate` recorded them (docs/quality-gate-plan.md; warnings only, never a refusal). A dash: not gated.

Change from the parent:

| Checkpoint | Parent | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|
| c0 | — | — | — | — | — | — |
| c6 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c7 | c6 | -0.12, within noise (T 0.49) | -$0.1017, beyond noise (T $0.0480) | -282, beyond noise (T 67) | +0.56, beyond noise (T 0.44) | +0.02, within noise (T 0.46) |

Change from c0, the first kept checkpoint:

| Checkpoint | From | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|
| c0 | — | — | — | — | — | — |
| c6 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c7 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |

## 2. Trends

The kept chain as three line charts (GitHub draws them; VS Code's preview shows the code unless a Mermaid extension is installed). The table above has the same numbers.

```mermaid
xychart-beta
    title "Points per letter"
    x-axis ["c0", "c6", "c7"]
    y-axis "Points (0-10)" 0 --> 10
    line [7.1265, 7.3387, 7.2191]
```

```mermaid
xychart-beta
    title "Cost per letter at today's prices"
    x-axis ["c0", "c6", "c7"]
    y-axis "USD" 0 --> 0.33
    line [0.2581, 0.2581, 0.1564]
```

```mermaid
xychart-beta
    title "Seconds per letter"
    x-axis ["c0", "c6", "c7"]
    y-axis "Seconds" 0 --> 610
    line [487.253, 487.253, 204.782]
```

## 3. Not kept

Experiments that were tried and not adopted, against their parent (failures stay on record, D4).

| Checkpoint | Date | Experiment | Verdict | Note | Parent | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter | Floors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| c11 | 2026-12-04 | E3 | none | same-day control for E3: c7's settings (writer thinking medium), every switch at its default; written and judged alongside the tier arm (half a split across a laptop shutdown, both arms alike). Below F1 and F10: today's settings, not a change, so recorded as is | c7 | +0.75, beyond noise (T 0.51) | +$0.0292, within noise (T $0.0480) | +65, within noise (T 67) | -0.53, beyond noise (T 0.44) | -0.24, within noise (T 0.47) | **below F1, F10** (gate v1) |
| c12 | 2026-12-04 | E3 | fail | E3 tier on (LETTER_SHOULD_ADDRESS=1), supported + partial important mentions; vs c11: missed rows 0.82 -> 0.26/letter (7 better, 2 worse) PASS, points -0.08 PASS, untrue 3 -> 2 PASS, weak + mix-up 8.5 -> 22 FAIL (cap 11.5), 0 over 340 words and cost +$0.028 PASS. Fails guard 3 only: plan says one retry with the tier narrowed to supported rows | c7 | +0.67, beyond noise (T 0.51) | +$0.0571, beyond noise (T $0.0480) | +94, beyond noise (T 67) | -1.09, beyond noise (T 0.44) | -0.29, within noise (T 0.47) | **below F1, F10** (gate v1) |
| c13 | 2026-12-04 | E3 | fail | E3 retry, tier narrowed to supported rows (LETTER_SHOULD_ADDRESS=supported), 1.71 tier rows/letter vs 3.06 in c12; vs c11: missed rows 0.82 -> 0.62/letter (6 better, 2 worse) FAIL (needs <= 0.41), points -0.20 PASS, untrue 3 -> 4 PASS, weak + mix-up 8.5 -> 19.5 FAIL (cap 11.5), 0 over 340 words and cost +$0.012 PASS. Fails guards 1 and 3: the plan's one retry is spent, the tier stays off | c7 | +0.55, beyond noise (T 0.51) | +$0.0414, within noise (T $0.0480) | +46, within noise (T 67) | -0.74, beyond noise (T 0.44) | -0.18, within noise (T 0.47) | all met (gate v1) |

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

| Measure | c1 vs c0 (judge-only, 17 letters, 1 judging) | c2 vs c0 (judge-only, 17 letters, 1 judging) | c3 vs c0 (judge-only, 17 letters, 1 judging) | c4 vs c0 (judge-only, 17 letters, 1 judging) | c8 vs c7 (writer+judge, 17 letters, 1 judging) |
|---|---|---|---|---|---|
| Points (0-10) | 0.65 | 0.70 | 0.58 | 0.88 | 1.05 |
| $ / letter, today's prices | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | $0.0989 |
| $ / letter, as recorded | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | $0.0989 |
| Seconds / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | 138 |
| Drafts / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | 0.94 |
| untrue: instances / letter | 0.33 | 0.24 | 0.33 | 0.35 | 0.97 |
| untrue: points lost / letter | 0.33 | 0.24 | 0.33 | 0.35 | 0.97 |
| missed_row: instances / letter | 0.43 | 0.35 | 0.24 | 0.43 | 0.91 |
| missed_row: points lost / letter | 0.56 | 0.53 | 0.36 | 0.64 | 0.74 |
| mix_up: instances / letter | 0.24 | 0.24 | 0.35 | 0.24 | 0.30 |
| mix_up: points lost / letter | 0.12 | 0.12 | 0.30 | 0.12 | 0.15 |
| weak_example: instances / letter | 0 (never moved) | 0.24 | 0 (never moved) | 0.24 | 0.69 |
| weak_example: points lost / letter | 0 (never moved) | 0.12 | 0 (never moved) | 0.12 | 0.57 |
| no_personal_reason: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.45 |
| no_personal_reason: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.23 |
| too_long: instances / letter | 0 (never moved) | 0.35 | 0.35 | 0 (never moved) | 0.28 |
| too_long: points lost / letter | 0 (never moved) | 0.18 | 0.18 | 0 (never moved) | 0.14 |
| generic: instances / letter | 0 (never moved) | 0 (never moved) | 0.24 | 0.24 | 0.12 |
| generic: points lost / letter | 0 (never moved) | 0 (never moved) | 0.07 | 0.07 | 0.08 |
| stock_phrasing: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.49 |
| stock_phrasing: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0.12 |
