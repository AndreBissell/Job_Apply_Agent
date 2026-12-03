# Letter quality gate: plan (DRAFT v0.1, for the owner's review)

## Goal

A warning system for cost and time experiments on the cover-letter agent. It answers one question:
**did this change make the letters worse by more than we accept?** The gate is written down before a run
and applied the same way every time, so a cheaper agent can't slowly turn the letters bad without it
being seen.

**It never blocks anything (owner, 2026-12-03).** A checkpoint below a floor can still be saved and
kept. The gate prints the warning and records it in the checkpoint; whether to keep the version is
always the owner's call.

## Context

- Today each experiment writes its own pass rule (E4: points >= 6.98, untrue high 0, and so on). Those
  rules were sensible, but they differ every time, and none of them knows about writer noise.
- docs/judge-noise-plan.md already has the noise model, the gain / grey / harm zones and `compare`'s
  output. Its step 7 (measuring writer noise σ_w) has not been run. This plan builds on it rather than
  replacing it.
- **Baseline:** c6, the 17 dev letters of `dev-agent-v1`, 3 judgings, A/B mean. **Latest kept:** c7
  (E4 arm 4, writer thinking `medium`).
- **Data used** (all existing, nothing paid):
  - c6's 3 judgings, giving 6 grader answers a letter;
  - the owner's labels on the same 17 letters;
  - E4 arms 1-4, 52 letters on the same ads: arms 1 and 4 judged A + B, arms 2 and 3 grader A only;
  - every run's cost, time and drafts.
  - Scripts: the scratchpad's `gate_analysis.py`, `gate_analysis2.py` and `gate_dryrun.py`.

## Constraints

- Dev split only; the test split stays closed.
- Judge v1, pinned. No change to the standard, the points values or the answer key.
- Every paid run needs the owner's go-ahead.
- The gate's numbers are frozen once agreed: a new version is a new file, never an edit.

## Done when

- [x] The owner has reviewed this plan and agreed the numbers (2026-12-03).
- [x] Writer noise is measured (step 2 below) and the numbers marked ⟨σ⟩ are confirmed or adjusted.
      (2026-12-03: σ_w 0.66, 90% CI 0.33-0.88; lines 2 and 3 hold within rounding, no gate-v2. But the
      repeat came out +0.70 above c7, so a run-day effect is open: Decision log.)
- [x] The gate is frozen in `evals/results/v2/gate-v1.json`, and `compare` prints the scorecard: each
      floor OK or BELOW, and each §3 line OK / CHECK / WARN. Nothing is refused. (2026-12-03)
- [x] `checkpoint` records which floors a version is below, so `history` shows it. (2026-12-03)
- [x] Full suite passes; new tests for the gate. (2026-12-03: 2446 passed, 64 new in tests/test_eval_gate.py.)

---

## 1. What the data says (evidence)

### 1.1 Baseline c6, per letter (A/B mean of 3 judgings, 17 ads)

| Metric | Instances | Points lost | High instances | Letters hit | Share of points lost |
|---|---|---|---|---|---|
| Untrue | 0.39 | 0.39 | 0.00 | 6 | 15% |
| Missed row | 0.79 | 0.68 | 0.12 | 7 | 26% |
| Mix-up | 0.49 | 0.28 | 0.04 | 7 | 11% |
| Weak example | 0.52 | 0.39 | 0.25 | 6 | 15% |
| No personal reason | 0.65 | 0.32 | 0.00 | 11 | 12% |
| Too long | 0.04 | 0.02 | 0.00 | 0 | 1% |
| Generic | 0.91 | 0.29 | 0.06 | 16 | 11% |
| Stock phrasing | 0.76 | 0.28 | 0.35 | 13 | 10% |

- **Points:** 7.34 on all 17, and 7.28 on the relevant 10.
- **Spread across letters:** SD 1.41, from a lowest of 4.70 up. 3 letters are below 6 and 1 is below 5.
- No letter is over 340 words.

**What separates a good letter from a bad one** (share of the between-letter variance of points):

| Missed rows | Mix-ups | Untrue | Weak example | No personal reason | Generic, stock, too long |
|---|---|---|---|---|---|
| 37% | 23% | 19% | 11% | 7% | under 3% each |

Generic, stock phrasing and too long cost points on almost every letter, but by about the same amount,
so they don't tell letters apart.

### 1.2 Can we trust each metric? Judge vs the owner's labels (same 17 letters)

The points total agrees with the owner well:
- r = 0.87;
- mean gap 0.50 a letter;
- 15 of 17 letters within ±1;
- means 7.34 (judge) vs 7.31 (owner).

Per metric, comparing instance counts letter by letter:

| Metric | Owner total | Judge total | r over letters | Verdict |
|---|---|---|---|---|
| Untrue | 6 | 6.7 | 0.89 | trusted |
| Missed row | 14 | 13.5 | 0.95 | trusted |
| No personal reason | 11 | 11.0 | 1.00 | trusted |
| Stock phrasing | 13 | 13 | 1.00 (code) | trusted |
| Weak example | 10 | 8.8 | 0.72 | fair |
| Mix-up | 6 | 8.3 | 0.66 | fair (the judge over-calls) |
| Generic | 15 | 15.5 | -0.13 | **not trusted per letter** |
| Too long | 1 | 0.7 | -0.09 | too rare to tell |

Generic gets the totals right but not which letters have it. A gate line on it would be noise. It
still counts inside the points total.

The owner's gut score barely tracks points: r = 0.21 against the owner's own points, and 0.33 against the
judge's. Points measure what a recruiter's check finds, such as rows covered and nothing untrue. A quick
read misses those. This is why the gate rests on points and not on how the letters feel, and why a short
read-through stays as a backstop (§2, line 8).

### 1.3 Judge noise (same letter, judged again)

From c6, with 6 grader answers per letter and the same input:
- **Points:** single-grader SD 0.48, so the A/B mean SD is 0.34. Judge noise alone moves a 17-letter mean
  difference by T = 0.23.
- **Per metric** (single-grader SD of points lost):

  | Missed row | Untrue | Mix-up | Weak example | Too long | Generic | No personal reason, stock |
  |---|---|---|---|---|---|---|
  | 0.32 | 0.27 | 0.20 | 0.16 | 0.09 | 0.05 | 0 |

  No personal reason and stock phrasing never moved between judgings.

### 1.4 Writer noise: the big unknown, now bounded

The same writer on the same ad writes a different letter each run. That has never been measured
directly (judge-noise step 7). Two pairs of runs differ only by a small rule change, which gives an
upper bound:

| Pair (grader A) | Ads | SD of the per-ad difference | σ_w bound, points |
|---|---|---|---|
| Arm 3 vs arm 4 | 17 | 1.04 | **≤ 0.60** |
| Arm 2 vs arm 3 | 9 | 1.07 | ≤ 0.63 |

Per-metric writer noise, from the arm 3 vs arm 4 bound on 17 ads:

| Metric | Writer noise per letter (points lost) |
|---|---|
| Untrue | ≤ 0.49 |
| Missed row | ≤ 0.46 |
| Weak example | ≤ 0.22 |
| No personal reason | ≤ 0.09 to 0.25 |
| Mix-up, generic, stock, too long | about 0 to 0.09 |

**What this means:**
- **Writer noise is up to twice the judge noise.** A single letter can swing about ±2 points between
  runs with no change at all (per-letter SD of a difference about 1.0).
- **Only mean differences over all 17 ads are readable.** In practice, one draw against one draw has a
  standard error of 0.24 to 0.34 on the mean (0.34 seen for arm 4 vs c6, which includes the real
  per-ad effects of the change).
- **Untrue and missed rows are the noisy ones,** about ±0.2 points lost a letter on the mean. The
  others are steady.

What each design can see on 17 ads (the margin a no-change arm clears 80% of the time at a 90%
one-sided bound):

| σ_w | 1 draw vs 1 | baseline 2 draws vs arm 1 | 2 vs 2 |
|---|---|---|---|
| 0.4 | 0.38 | 0.33 | 0.27 |
| 0.6 | 0.50 | 0.43 | 0.35 |
| 0.8 | 0.63 | 0.55 | 0.45 |

**So with one draw a side, the finest "no worse than" we can certify is about 0.5 points.** Anything
tighter needs a second draw.

### 1.5 What the E4 arms already show

Grader A, each arm against c6:

| | Arm 1 (9 ads) | Arm 2 (9) | Arm 3 (17) | Arm 4 (17) |
|---|---|---|---|---|
| Points d | -0.35 | +0.16 | -0.22 | -0.17 |
| Missed rows (lost / letter) | **+0.53** | **+0.53** | **+0.24** | **+0.46** |
| Mix-ups | -0.31 | -0.37 | -0.10 | -0.22 |
| Stock phrasing | -0.17 | -0.19 | -0.10 | -0.24 |
| Untrue | +0.37 | -0.07 | +0.13 | -0.02 |

**Writer thinking `medium` misses more rows in all 4 arms.** They are almost all *important*
(low) rows: c6 11.5 → c7 21.5 over 17 letters. Must-cover rows held at 2.0 → 1.5. Mix-ups and
stock phrasing improved in all 4.

**Caveat:** all 4 arms are compared with the same single c6 draw. If c6 was a lucky draw on missed
rows, every arm looks worse by the same amount. Step 2 tests that.

### 1.6 Cost and time noise

- Cost per letter varies a lot because the number of drafts varies: SD $0.09 to $0.11 a letter.
- Arm 4 vs c6, paired by ad: -$0.102 a letter, SE $0.035, cheaper on 13 of 17. That is clearly real.
- A saving under about 5¢ a letter can't be shown by cost per letter alone on 17 ads.

---

## 2. The floors: bottom limits, as warnings (owner's direction, 2026-12-03)

The owner wants a bottom limit on every metric: a fixed level a good-enough writer should clear,
whatever it is compared with. The relative lines in §3 ask for a closer look on smaller drops.

**What a floor does (owner, 2026-12-03): it warns, it never blocks.**
- A run below a floor is still a valid run. `checkpoint` saves it, and it can be kept.
- `compare --gate v1` prints the scorecard with each floor OK or **BELOW**, and the result as
  **ALL FLOORS MET** or **BELOW n FLOORS: F7, ...**.
- The checkpoint records the floors it is below (`floors_below`), and `history` shows them, so a kept
  version below a floor stays visible in every later comparison.
- Keeping a version that is below a floor needs one line in the checkpoint note saying why (as c7's
  missed rows were accepted for the cost saving). That is a habit, not a check in the code.

**How each floor was set (one rule for all):**
- Start from c6's level (17 letters, A/B mean).
- Add about 2 standard deviations of how far a single run lands by chance. That is writer noise plus
  judge noise (§1.3, §1.4).
- Round, and check the result against what the metric means.

So a writer as good as c6 fails a floor by bad luck only about 2% of the time on each line, and a
clearly worse writer fails.

**Sanity check:** each of c6's three judgings passes every floor on its own.

**Unit:** totals over the 17 dev letters, A/B mean of one judging. A half (0.5) means one grader
flagged it and the other didn't.

**Scorecard: the first version (c6) and the current one (c7) against each floor.**
c6 is the first writer, the dev-agent-v1 letters (c0 to c6 are all the same letters, judged again;
c6 is the mean of its 3 judgings under answer key v2). c7 is the current kept writer (E4 arm 4, one
judging).

| # | Metric | To pass | First (c6) | c6 | Current (c7) | c7 |
|---|---|---|---|---|---|---|
| F1 | Serious untrue claims (untrue high) | **0** | 0 | ✅ | 0 | ✅ |
| F2 | Points, mean of all 17 | **≥ 6.8** | 7.34 | ✅ | 7.22 | ✅ |
| F3 | Points, mean of the relevant 10 | ≥ 6.5 | 7.28 | ✅ | 7.23 | ✅ |
| F4 | Untrue claims, all levels | ≤ 11 | 6.7 | ✅ | 7.0 | ✅ |
| F5 | Letters with any untrue claim | ≤ 9 of 17 | 5.8 | ✅ | 5.5 | ✅ |
| F6 | Missed must-cover rows | ≤ 4 | 2.0 | ✅ | 1.5 | ✅ |
| F7 | Missed important rows | ≤ 22 | 11.5 | ✅ | 21.5 | ✅ (near the limit) |
| F8 | Mix-ups, all levels / high | ≤ 11 / ≤ 2 | 8.3 / 0.7 | ✅ | 2.0 / 0 | ✅ |
| F9 | Weak examples, all levels / high | ≤ 13 / ≤ 6 | 8.8 / 4.3 | ✅ | 9.5 / 4.0 | ✅ |
| F10 | Letters with no personal reason | ≤ 15 of 17 | 11 | ✅ | 15 | ✅ (at the limit) |
| F11 | Generic, high | ≤ 3 | 1 | ✅ | 1 | ✅ |
| F12 | Stock phrasing, high (12+ hits) | ≤ 6 | 6 | ✅ (at the limit) | 0 | ✅ |
| F13 | Letters over 340 words / too-long high | 0 / 0 | 0 / 0 (longest 338) | ✅ | 0 / 0 (longest 340) | ✅ |
| F14 | Bad letters: below 6.0 / below 5.0 | ≤ 5 / ≤ 2 | 3 / 1 | ✅ | 3 / 1 | ✅ |
| F15 | Letters that stopped at a limit (never clean) | ≤ 2 | 2 | ✅ (at the limit) | 1 | ✅ |
| | **Result** | | | **all floors met** | | **all floors met** |

Not floors, shown for the record: cost $0.258 → $0.156 a letter, time 487 → 205 s a letter.

**Where each limit comes from:**

| # | c6, each judging | Noise of one run | Why this limit |
|---|---|---|---|
| F1 | 0 / 0 / 0 | rare | Owner's line: a letter that is sent can't carry one. Any flag counts: 0.5 (one grader) is already BELOW. Metrics only, no owner read (2026-12-03) |
| F2 | 7.35 / 7.34 / 7.33 | SD 0.17 | See the note below |
| F3 | 7.28 (mean) | SD 0.22 | The ads the owner would apply to; fewer ads, so more noise and a lower floor |
| F4 | 7.0 / 5.5 / 7.5 | ±2.2 | 6.7 + 2 SD. Each is a sentence the owner has to fix before sending |
| F5 | 6.5 / 4.5 / 6.5 | ±1.5 | Over half the letters needing a truth fix is not a working writer |
| F6 | 2.5 / 1.5 / 2.0 | ±0.9 | The rows a recruiter screens on first |
| F7 | 11.0 / 12.5 / 11.0 | ±2.8 | Owner's decision: set at c7's level (21.5) rounded up, not c6 + 2 SD (that would be 17). Accepts medium thinking's extra missed rows; the warning lines (§3) still flag any further rise |
| F8 | 8.0 / 9.0 / 8.0 | ±1.4 | 8.4 + 2 SD |
| F9 | 8.0 / 9.0 / 9.5 | ±2.0 | 8.8 + 2 SD |
| F10 | 11 / 11 / 11 | ±1.5 | 11 + 2 SD. The judge never moved on this one: any change is the writer's |
| F11 | 1 / 1 / 1 | small | Only the high level: the low level is on 15 of 17 letters in every run and the judge can't place it per letter (§1.2) |
| F12 | 6 / 6 / 6 | small | c6's own level (and E4's bar). A code count, so no judge noise |
| F13 | 0 | none | Hard limit in the writer already |
| F14 | 4-1 / 3-2 / 4-0 | | Catches a writer that keeps the mean but writes a few bad letters |
| F15 | 2 | | A letter that never got clean |

**F2 is 6.8 (owner, 2026-12-03).** 6.5 was the owner's first draft. 6.5 is safe, since a writer as good as c6
would essentially never fall under it (5 SD), but it lets the average letter lose 0.84 points before
anything fails. 6.8 still fails c6 or c7 by chance under 1% of the time (2.5 SD below c7), and it sits
0.54 under c6, which is the smallest drop one run can show anyway (§1.4). So it is as tight as the data
supports.

**F7 is 22 (owner, 2026-12-03).** By the rule it would be 17, which c7 fails at 21.5. This is the
weakness §1.5 found: medium thinking drops important rows in all 4 arms. The owner accepted it for the
cost and time saving and set the floor at c7's level. The trade-off: F7 now gives c7 only 0.5 of
headroom, so a c7-quality run fails it by chance fairly often (about 40% at ±2.8). A fail on F7 alone,
within 2 of the limit, should go to the c7 re-run (§4 step 2) before anything else; that re-run also
shows whether 21.5 was a bad draw, and F7 can be re-set from it.

With these two choices **c7 meets all 15 floors** (F10 exactly at its limit).

**Arm 3, for comparison (grader A only):** it fails F1 (one serious untrue claim) and F10 (16). F7 (20) passes at 22.
The floors would have rejected it, as the owner's original bar did.

**When the floors change:** a new eval set, a new answer key, a new judge or a changed points scheme
moves every level. Then the floors are re-derived by the same rule from that setup's baseline and saved
as a new gate version (`gate-v2`). Never edit a frozen version.

---

## 3. Change warnings vs the last kept version (proposal v1, now warnings only)

The run: all 17 dev ads, one writer draw, judge v1 graders A + B, A/B mean, as c7 was run. There are
two comparisons:
- **parent** = the latest kept checkpoint, for "did this step hurt?";
- **anchor** = c6, fixed, for "how much have all the steps together cost us?".

The anchor stops quality drifting down: three steps of -0.2 each would each pass on their own.

**Since the floors (§2) were added, these lines are warnings, like the floors themselves.** These
lines say whether one step lost a lot even while still above the floors, so the drop is seen early and
not only when a floor breaks. Their results:
- **OK:** nothing to do.
- **CHECK:** one extra writer draw of the arm before it is kept, decided on the two draws pooled.
- **WARN** (the old FAIL column): a warning on the scorecard. Keeping the version anyway takes a reason
  in the checkpoint note.

At most one extra draw per experiment, and no re-running until it passes (judge-noise plan's fixed
rules). Lines 1, 8 and 9 are now floors in §2 (F1, F14, F13 / F15). Line 10 (cost) still applies to every
experiment. The old line 11 (the owner reads 3 letters) is dropped: the gate is metrics only (owner,
2026-12-03).

| # | Line | Measured on | OK | CHECK | WARN | Why this number |
|---|---|---|---|---|---|---|
| 0 | **Run valid** | run | 17 letters, all judged, `v2-check` clean, judge pin OK | | | Otherwise: not a result. Fix and re-run (quota 429s included), not a fail |
| 1 | **Truth floor**: untrue high | A/B total over 17, against 0 | ≤ 0.5 (at most one grader flags one) | | ≥ 1 (both graders see a high) | Never acceptable in a letter that is sent. c6 and every arm: 0 to 0.5. No noise allowance: a fabricated or only-support stretch is the one failure the owner can't fix by editing |
| 2 | **Points vs parent** | mean d, all 17 | d ≥ -0.25 | -0.50 < d < -0.25 | d ≤ -0.50 | T ≈ 0.47 at σ_w 0.6 ⟨σ⟩; -0.25 ≈ T/2 (the judge-noise plan's cost-experiment rule). -0.50 is the smallest drop one draw can certify (§1.4) |
| 3 | **Relevant guard** | mean d, relevant 10, vs parent | d ≥ -0.40 | -0.60 < d < -0.40 | d ≤ -0.60 | T₁₀ ≈ 0.62 ⟨σ⟩. These are the ads the owner would apply to. Arm 1 would have hit this: -1.31 on its 4 relevant ads |
| 4 | **Quality budget vs anchor c6** | mean d, all 17 | ≥ -0.25 | -0.40 to -0.25 | < -0.40 | The total loss we accept from all cost cuts together. -0.40 ≈ the owner's E4 margin (-0.37, 5%), and below the owner-judge gap per letter (0.50). Past -0.25 every later experiment runs 2 draws, so noise doesn't spend the budget |
| 5 | **Untrue** (points lost / letter) | vs anchor | ≤ +0.25 | +0.25 to +0.50 | > +0.50 | Trusted metric (r 0.89). The empirical SE of d is 0.20, so +0.25 is 1.25 SE and +0.50 is 2.5 SE. +0.25 ≈ 4 more low untrue claims across 17 letters |
| 6 | **Missed rows** (points lost / letter) | vs anchor | ≤ +0.25 | +0.25 to +0.50 | > +0.50 | Trusted (r 0.95), the biggest share of between-letter spread (37%), and the recruiter's first check. Same SE (0.20). Plus: must-cover misses ≤ anchor + 2 (c6: 2.0) |
| 7 | **Mix-up, weak example, no personal reason**, each | vs anchor | ≤ +0.15 | +0.15 to +0.30 | > +0.30 | Steady metrics (writer ≤ 0.22, SE 0.05 to 0.15). +0.15 ≈ one more low on every 3rd to 6th letter |
| 8 | **Tails** | letter points, A/B | < 6: ≤ anchor + 2 (≤ 5), and < 5: ≤ 2 | one over | two over | Protects against a cut that keeps the mean but writes a few bad letters. c6's judgings alone ranged 3-4 below 6 and 0-2 below 5 |
| 9 | **Process** | run | ≤ 2 letters stopped at a draft or tool limit; none over 340 words | 3 | 4+ | c6 had 2 (one a 429), every arm 1-2 |
| 10 | **Cost and time** | paired by ad | cheaper or faster: 90% upper bound of d < 0, and the experiment's own target met | | not cheaper | The point of the experiment |

**Not gated on their own:**
- **Generic and too long:** not trusted per letter (§1.2), and generic barely spreads letters.
- **Stock phrasing:** code-counted, and it fell in every arm.

All three still count inside points (lines 2 to 4).

### How c7 does under this gate (dry run)

c7 = arm 4, judged once by A + B.

| # | Line | c7 | Result |
|---|---|---|---|
| 1 | Untrue high | 0.0 | OK |
| 2 | Points vs c6 (its parent) | -0.12 | OK |
| 3 | Relevant 10 | -0.05 | OK |
| 4 | Budget vs anchor | -0.12 (0.28 of the 0.40 left) | OK |
| 5 | Untrue | +0.02 | OK |
| 6 | Missed rows | **+0.40** (SE 0.20); must-cover 1.5 vs 2.0 | **CHECK** |
| 7 | Mix-up | -0.23 | OK |
| 7 | Weak example | +0.01 | OK |
| 7 | No personal reason | +0.12 | OK |
| 8 | Tails | 3 below 6, 1 below 5 (c6: 3 / 1) | OK |
| 9 | Process | 1 stopped, 0 over 340 words | OK |
| 10 | Cost and time | -$0.102 (upper bound -$0.056), -282 s | OK |

**Verdict: CHECK on missed rows.** That's the one extra draw: the same c7 settings, run again. Step 2
does exactly that, and it also measures writer noise, so one paid run settles both.

---

## 4. Steps

1. ~~**Owner review of §2 and §3**~~ done 2026-12-03: floors F2 6.8, F7 22; floors and §3 lines warn,
   never block; metrics only, no letter reading; the §3 numbers (including the -0.40 budget) accepted
   as proposed.
2. **Writer-noise run** (**PAID**). **DONE 2026-12-03**: checkpoint c8 (Decision log):
   - What: the c7 settings again on all 17 dev ads, judged once by A + B. About $2.70 Gemini plus 34
     judge calls (about 70 minutes, one at a time, resumable).
   - It gives σ_w for points and for each metric directly: c7 vs c7', same writer, so the per-ad
     differences are pure noise.
   - It replaces the ⟨σ⟩ bounds in lines 2 and 3.
   - It settles c7's missed-rows CHECK: the pooled c7 + c7' against c6.
   - It gives a 2-draw parent, which shrinks every later comparison.
   - Optional, about $4.40 more: one fresh c6 draw, to see whether c6 was a lucky draw on missed rows (§1.5).
3. ~~**Freeze `gate-v1.json`**~~ done 2026-12-03 (free): every limit in §2 with its version. The
   experiment's plan entry names the gate version instead of writing its own bar.
4. ~~**Code**~~ done 2026-12-03 (free): `letter_lab.py compare --gate v1` prints the scorecard: each floor OK / BELOW and
   each §3 line OK / CHECK / WARN, from the checkpoints (the anchor is read from the gate file). It
   never refuses or stops anything. `checkpoint --gate v1` stores `floors_below` (an empty list when all
   are met) and `history` shows it. `--kept` stays the owner's choice whatever the floors say. Tests for
   each line, including the pooled two-draw case, and one that a version below a floor saves and keeps.
5. **Use it** on the next cost experiment. After 3 experiments, review whether any line fired
   wrongly or never fired.

## Decision log

- 2026-12-03. Draft written from the existing data (c6, owner labels, E4 arms 1-4). Main findings:
  - writer noise σ_w ≤ 0.60 points, up to twice the judge noise;
  - one draw a side certifies no finer than about 0.5 points;
  - writer thinking `medium` misses more important rows in all 4 arms;
  - generic and too long are not trustworthy per letter.
- 2026-12-03. Owner: wants an absolute bottom limit on every metric (serious untrue 0, points mean
  about 6.5 or more, an untrue total, and so on). Added §2, the floors, set by one rule (c6 + about
  2 SD of one run's noise). The relative lines became warnings (§3). c7 fails F7 (missed important
  rows, 21.5 > 17). Open for the owner: F2 at 6.5 or 6.8, and F7 at 17 (recommended) or 22.
- 2026-12-03. Owner: F2 = 6.8, F7 = 22 (accepts c7's missed important rows for the cost and time
  saving). c7 now passes all 15 floors. F7 has little headroom; the c7 re-run (§4 step 2) can re-set it.
- 2026-12-03. Owner: the floors are warnings, not a block. A checkpoint below a floor still saves and
  can be kept; the gate prints BELOW and records `floors_below`. Goal, §2, step 4 reworded to match.
- 2026-12-03. Owner: no reading of letters at a checkpoint; the gate is metrics only. Dropped §3 line 11
  and F1's "owner rules on a single-grader flag" (any untrue high is now BELOW). The §3 numbers are
  accepted as proposed. The build (steps 3 and 4) goes to a fresh session.
- 2026-12-03. Steps 3 and 4 built (free; no model or judge call). What was decided while building:
  - **Files.** `evals/results/v2/gate-v1.json` (frozen), `scripts/eval_gate.py` (pure functions),
    `letter_lab.py checkpoint / compare --gate v1`, tests in `tests/test_eval_gate.py`. The gate's
    content hash (canonical JSON, so line endings don't count) is pinned in `eval_gate.FROZEN`: an
    edited `gate-v1.json` is not loaded. A change is gate-v2: a new file and a new hash.
  - **Check against §2: reproduced.** c6 and c7 give the §2 table from their checkpoint records and
    meet all 15 floors. One correction: c6's mix-ups are 8.33 (7.67 low + 0.67 high), shown as 8.3;
    the table had 8.4, the two parts rounded first. No limit changes. c7 against c6 gives the §3 dry run:
    CHECK on line 6 (+0.40), all else OK; line 10 -$0.102 (upper -$0.056), -282 s.
  - **Letters with a problem (F5, F10).** The record keeps each judging's A/B-mean count, not each
    grader's. A judging counts min(1, that count): one grader = 0.5, both = 1. Exact unless one grader
    alone flags a letter twice or more; then the letter counts fully (an upper bound, never lower).
  - **Which reference each §3 line reads:** the "Measured on" column. Lines 2, 3 and 10 against the
    parent; 4 to 7 against the anchor c6 (the anchor lines also show the parent's d, for information).
    In `compare cA cB`, A plays the parent; with one id, B's own parent.
  - **Lines 1, 8 and 9 are the floors** F1, F14 and F13 + F15 (the floor wins); they show the floor's
    OK / BELOW and are counted once, as floors, in the result line.
  - **Line 6's must-cover clause** is its own check: OK at most anchor + 2, WARN above (§3 gives no
    CHECK band for it).
  - **Line 10:** cost at today's prices and seconds per letter, paired by ad with the parent; OK when
    either one-sided 90% upper bound (t) is below 0, else WARN. The experiment's own target is not in
    the checkpoint, so the scorecard points to its plan.
  - **Line 0:** 17 letters, all judged; set, split and judge v1; scorer and answer-key hashes equal to
    the gate's (else the floors need a new gate version); the A/B mean. `v2-check` is not in the record
    (the judge pin is already enforced when the checkpoint is made).
  - **Two draws pooled.** A checkpoint's draws = itself (or the one it repeats) plus every writer +
    judge repeat of it (`--aa-of`, another run, not replaced); a judge-only repeat is not a draw. Floors
    = the mean over the draws of each draw's value; lines pair each ad's mean over the draws. The parent
    and the anchor are pooled the same way; a repeat is compared with its pool's parent, not with the draw
    it repeats. A repeat's `checkpoint --gate` records the pool's floors, and
    `history` shows the latest gated repeat's on the original's row ("pooled with cN").
  - **Grader A only** (or a panel-scored checkpoint): the scorecard says so, shows the record's numbers
    for reference, and records `floors_below: null` (not gated), never a guess.
  - **The record:** `gate` and `floors_below` are an optional pair in the checkpoint allowlist; c0-c7
    stay as they are (append-only). `history` gets a Floors column only once a checkpoint has been
    gated, so the report is unchanged until then. `compare-c6-c7.md` was regenerated with `--gate v1`
    (section 8 added, sections 1-7 unchanged).
- 2026-12-03. **Step 2 done: the writer-noise run (c7 repeated).** Owner's go-ahead; the overrun (below) was
  approved mid-run.
  - **Run:** `dev-agent-think-med-g4ra` (the 9 ads of c7's half a) + `-g4rb` (the 8 of half b), `--split dev`,
    engine agent. Settings and models are c7's (strong / mid / small thinking = medium / medium / low, via
    GEMINI_THINKING_STRONG=medium; both run.json files say so). Commit 6b1dcda, whose `app/` equals 4488136.
    0 errors. Judged once by A + B with judge v1 (pinned CLI 2.1.317, no refusal), tags `think-med-g4ra-1`
    and `think-med-g4rb-1`; `v2-check` clean; merged `--estimator ab-mean`.
  - **Checkpoint c8:** `--aa-of c7 --not-kept`, experiment E4, parent c7, no verdict, `--gate v1`; all floors
    met. Pooled c7 + c8 against c6: all floors met; line 6 **CHECK** (+0.254), everything else OK.
  - **Spend:** Gemini $3.47 recorded (plus one letter lost part-way when the run was paused and resumed),
    against the $2.70 estimate. The overrun is extra drafts (1.47 → 1.88 a letter). Judge: 34 calls.
    Wall time about 50 min to write and about 25 min to judge (`--jobs 3`).
  - **σ_w, writer noise per letter** (d = c8 − c7 per ad; each side 1 draw, 1 A/B-mean judging).
    Formula: Var(d) = 2σ_w² + 2σ_j², so σ_w = √(max(0, (Var(d) − 2σ_j²) / 2)). σ_j is taken from c6's 3
    judgings the §1.3 way: the single-grader SD pooled over each letter's 6 answers (df 85), divided by
    √2. Cost, time and drafts have σ_j = 0. The 90% CIs are bootstraps over the 17 ads, with c6's 17
    letters resampled independently for σ_j (10,000 draws, seeded). Var(d) is taken about mean(d), so the
    shift below is left out of σ_w. Script and output: `evals/work/v2/writer-noise/` (gitignored).

    | Measure | mean d (c8 − c7) | SD(d) | σ_j | **σ_w** | 90% CI | sign-flip p (2-sided) | c8 better / worse |
    |---|---|---|---|---|---|---|---|
    | Points | +0.70 | 1.05 | 0.338 | **0.66** | 0.33-0.88 | 0.016 | 13 / 3 |
    | Untrue (lost / letter) | -0.18 | 0.97 | 0.188 | **0.66** | 0.33-0.87 | 0.56 | 5 / 3 |
    | Missed row | -0.29 | 0.74 | 0.224 | **0.48** | 0.18-0.65 | 0.18 | 6 / 2 |
    | Mix-up | +0.03 | 0.15 | 0.138 | **0.00** | 0.00-0.11 | 0.75 | 1 / 2 |
    | Weak example | -0.19 | 0.57 | 0.112 | **0.39** | 0.22-0.50 | 0.24 | 6 / 2 |
    | No personal reason | -0.06 | 0.23 | 0 | **0.16** | 0.09-0.21 | 0.44 | 4 / 1 |
    | Generic | -0.03 | 0.08 | 0.034 | **0.04** | 0.00-0.08 | 0.50 | 2 / 0 |
    | Stock phrasing | +0.03 | 0.12 | 0 | **0.09** | 0.04-0.11 | 0.63 | 1 / 3 |
    | Too long | -0.01 | 0.14 | 0.063 | **0.08** | 0.00-0.14 | 1.00 | 1 / 1 |
    | Cost ($ / letter, today's prices) | +0.048 | 0.099 | 0 | **0.070** | 0.045-0.087 | 0.063 | 6 / 11 |
    | Seconds / letter | +153 | 138 | 0 | **97** | 60-124 | <0.001 | 1 / 16 |
    | Drafts | +0.41 | 0.94 | 0 | **0.66** | 0.47-0.79 | 0.15 | 2 / 6 |

    σ_j cross-checks for points: the direct same-input repeat SD of c6's judgings is 0.379 (df 34), which
    `compare` uses; the A/B-gap self-estimates are c7 0.317 and c8 0.373. `compare c8` gives σ_w 0.638 with
    σ_j 0.379. Untrue and missed rows carry the writer noise, as §1.4 bounded; untrue is noisier than the
    bound (0.66 against ≤ 0.49).
  - **The repeat is not a null: c8 is +0.70 points above c7** (13 ads up, 3 down; two-sided p 0.016;
    `compare` zone "gain", T 0.51). The same code and settings also wrote 1.3 times as many drafts
    (+0.41 a letter) and took +153 s a letter (16 of 17 ads slower, including ads that kept the same
    number of drafts). The cause is outside the repo: the preview model or the API behaved differently
    on 2026-12-03 from 2026-12-02 (latency, revision rate), or c7 was a poor draw (an A/A lands this far
    out about 1 time in 60). Judge noise is normal: c8's self-estimate is 0.373, within c6's range.
    **What it means:** a run-day effect may exist that no σ_w captures, because pairing by ad cancels the
    ad, not the day. A parent run on another day then carries it into d. Not settled by one pair.
  - **Missed rows (line 6) and F7, settled:** missed important rows were c6 11.5, c7 21.5, **c8 16.0**,
    pooled 18.75. c7's 21.5 was partly a bad draw (c8 has fewer on 6 ads and more on 2), but the rise
    over c6 is real: pooled vs c6 is +0.43 rows a letter (sign-flip p 0.019). Points lost to missed
    rows, pooled vs c6: **+0.254, SE 0.14** (c7 alone +0.40, c8 alone +0.11; 90% CI +0.01 to +0.49).
    **Verdict: CHECK, on the edge** (OK is ≤ +0.25). The one extra draw is spent (no re-running until it
    passes), so it stays a recorded CHECK, and c7 stays kept for its cost saving. Must-cover misses
    pooled 1.25 against c6's 2.0 (OK).
  - **F7 (limit 22): keep it.** Pooled 18.75; one run's SD of the 17-letter total is 2.7 rows at the
    measured noise. A writer of c7 + c8's quality now goes past 22 about 11% of the time by chance,
    against about 40% assumed from c7 alone. The §2 rule would still give c6 + 2 SD = 16.9 → 17, so 22
    remains the owner's accepted trade-off, not a noise margin. A re-set to 20 would put a c7-level run
    past it about 30% of the time: not recommended.
  - **The ⟨σ⟩ numbers, recomputed** (σ_j 0.338; one draw a side unless stated):

    | | Plan (σ_w 0.60) | Measured σ_w 0.66 | At the upper CI 0.88 | Measured, against the 2-draw parent c7 + c8 |
    |---|---|---|---|---|
    | T, all 17 | 0.47 | 0.51 | 0.64 | 0.44 |
    | T/2 (line 2's OK edge, -0.25) | 0.24 | 0.25 | 0.32 | 0.22 |
    | Smallest certified drop (line 2's WARN edge, -0.50) | 0.50 | 0.54 | 0.68 | 0.47 |
    | T₁₀, relevant 10 (line 3: -0.40 / -0.60) | 0.62 | 0.66 | 0.84 | 0.58 |

    **Lines 2 and 3 hold.** At the measured σ_w each number moves by 0.04 or less. Against the parent
    an arm now meets (c7 and c8 pooled, 2 draws), each lands at or under the plan's figure. Only the
    upper CI (0.88) would move them (-0.32 / -0.68), and one pair can't pin σ_w that closely. **No
    gate-v2 proposal for the numbers.**
  - **Floors, "c6 + about 2 SD" with the measured noise** (one run's SD of the 17-letter total,
    √(17 (σ_w² + σ_j²)), in each floor's unit; frozen limit in brackets): F2 6.98 [6.8]; F3 6.79 [6.5];
    F4 12.3 [11]; F5 9.4 [9]; F6 3.6 [4]; F8 10.1 / 1.6 [11 / 2]; F9 12.8 / 7.3 [13 / 6]; F10 13.6 [15];
    F11 2.4 [3]; F14 4.9 / 2.4 [5 / 2]; F15 4.1 [2]. Every floor is within about one noise SD of the rule,
    so all hold. F4 and F9 high are now a little tighter than the rule: a c7 + c8-quality run goes past
    them about 3% and 2% of the time. F10 sits at the owner's 15, above the rule's 13.6; a c7 + c8-quality
    run (14) goes past 15 about 22% of the time. F15 (2) is the most likely floor to fire by chance
    (about 17%). None needs a gate-v2 change yet. Review them after 3 experiments (step 5).
  - **Judge-noise step 7's table:** σ_w 0.66 (CI 0.33-0.88) is in the "σ_w > 0.5" row. Dev can't confirm
    a total-score gain below about 0.5 even with 2 draws a side. Writer experiments are decided on their
    targeted measure with a no-harm guard on points; D3 is used only for a claimed score gain. The
    "mean(d) beyond T, p < 0.05" row also fired, for this fresh-run repeat (see above). Step 7 itself
    (a replay A/A of dev-agent-v1) is still open; this run informs it and replaces it only if the owner
    agrees.
  - **Tools:** `noise --set v2 <run>` refuses c8's run ("needs at least two judgings": c8 is judged once),
    so there is no noise-<run>.md. `compare-c7-c8.md` and `history.md` were regenerated.
  - **Recommended, not run:** one fresh c6 draw (about $4.40), now ideally **on the same day as** a fresh
    c7-settings draw (about $3.50), to separate "c6 was lucky on missed rows" from a run-day effect.
    **Owner, 2026-12-03: optional, not now.** Parked in future_work/same-day-baseline-draw.md. Meanwhile the
    next experiment runs its control on the same day as its arm.
- 2026-12-03. **Tests after c8 (changed, not loosened).** `test_c6_and_c7_reproduce_the_plans_floor_table...`
  and `test_c7_against_c6_gives_the_plans_dry_run` read the live checkpoints, and once c8 existed the gate
  pooled c7 with it (by design), so c7's §2 / §3 numbers no longer came out. They now read the record up to c7
  (the `real` fixture), with every assertion unchanged. New: `test_c7_pooled_with_its_repeat_c8_gives_the_step_2_scorecard`
  (all floors met, points 7.57, missed important rows 18.75, only line 6 CHECK at +0.25). Suite 2447 passed.
