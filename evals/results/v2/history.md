# Experiment history (eval set v2)

Written by `letter_lab.py history --set v2` from `evals/results/v2/checkpoints.jsonl`. Don't edit it by hand: run the command again. $ are at today's prices (`client.PRICES`); differences are over the ads both checkpoints share, with their noise label (a `compare` report gives the detail).

## 1. Kept chain

Every kept checkpoint, oldest first: what is in use now is the last row.

| Checkpoint | Date | Experiment | Note | Judge | Letters | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|---|---|---|---|
| c0 | 2026-11-25 | baseline | dev baseline, agent engine, judge v1 | `v1` (claude-cli) | 17 | 7.13 | $0.2581 | 487 | 0.88 | 0.47 |
| c6 | 2026-12-01 | baseline | baseline, key v2 (step 5): 6 changed letters re-judged 3 times | `v1` (claude-cli, claude-cli, claude-cli) | 17 | 7.34 | $0.2581 | 487 | 0.79 | 0.39 |
| c7 | 2026-12-02 | E4 | arm 4: writer thinking medium + forward-looking readiness links; code in 4488136 | `v1` (claude-cli) | 17 | 7.22 | $0.1564 | 205 | 1.35 | 0.41 |

Change from the parent:

| Checkpoint | Parent | Points | $ / letter | Seconds / letter | Missed rows / letter | Untrue / letter |
|---|---|---|---|---|---|---|
| c0 | — | — | — | — | — | — |
| c6 | c0 | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) | not comparable (c0 has no fingerprint) |
| c7 | c6 | -0.12, within noise (T 0.21)† | -$0.1017, no noise reference yet | -282, no noise reference yet | +0.56, beyond noise (T 0.11)† | +0.02, within noise (T 0.12)† |

† provisional: judge noise only (same-input repeats and each side's A/B gaps); writer noise is not measured yet (it needs a writer + judge repeat, judge-noise plan step 7).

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

None yet.

## 4. Measure checkpoints

Experiments measured without writing letters (E1-style), one table per experiment.

None yet.

## 5. Noise references

Each repeat check (A/A): how much a letter's number moved between two checkpoints that should match (s, the standard deviation of the per-letter differences). `compare` uses the most recent one that fits (plan §3.3). *Never moved* = s is 0, which gives no reference.

| Measure | c1 vs c0 (judge-only, 17 letters, 1 judging) | c2 vs c0 (judge-only, 17 letters, 1 judging) | c3 vs c0 (judge-only, 17 letters, 1 judging) | c4 vs c0 (judge-only, 17 letters, 1 judging) |
|---|---|---|---|---|
| Points (0-10) | 0.65 | 0.70 | 0.58 | 0.88 |
| $ / letter, today's prices | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) |
| $ / letter, as recorded | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) |
| Seconds / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) |
| Drafts / letter | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) | not a reference (same letters) |
| untrue: instances / letter | 0.33 | 0.24 | 0.33 | 0.35 |
| untrue: points lost / letter | 0.33 | 0.24 | 0.33 | 0.35 |
| missed_row: instances / letter | 0.43 | 0.35 | 0.24 | 0.43 |
| missed_row: points lost / letter | 0.56 | 0.53 | 0.36 | 0.64 |
| mix_up: instances / letter | 0.24 | 0.24 | 0.35 | 0.24 |
| mix_up: points lost / letter | 0.12 | 0.12 | 0.30 | 0.12 |
| weak_example: instances / letter | 0 (never moved) | 0.24 | 0 (never moved) | 0.24 |
| weak_example: points lost / letter | 0 (never moved) | 0.12 | 0 (never moved) | 0.12 |
| no_personal_reason: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) |
| no_personal_reason: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) |
| too_long: instances / letter | 0 (never moved) | 0.35 | 0.35 | 0 (never moved) |
| too_long: points lost / letter | 0 (never moved) | 0.18 | 0.18 | 0 (never moved) |
| generic: instances / letter | 0 (never moved) | 0 (never moved) | 0.24 | 0.24 |
| generic: points lost / letter | 0 (never moved) | 0 (never moved) | 0.07 | 0.07 |
| stock_phrasing: instances / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) |
| stock_phrasing: points lost / letter | 0 (never moved) | 0 (never moved) | 0 (never moved) | 0 (never moved) |
