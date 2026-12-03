# Judge noise and noise limits: plan (branch `cost_perform_analysis`)

**Status:** v0.1, steps 0–4 DONE 2026-11-26 (free: code and data, no paid call); committed 2026-12-01.
Steps 5–6 DONE 2026-12-01 (6 rows changed, re-judged): baseline is now **c6** (replaces c5).
Next: step 7, the paid writer-noise run, which needs the `replay` tool (not built). Every step waits for
the owner's go-ahead; paid steps say so.

**Where it fits:** issue I0 ("measurement noise blocks every score experiment") in
[optimisation-map.md](optimisation-map.md), before E3. It sharpens the noise label of the checkpoint
tool ([experiment-checkpoints-plan.md](experiment-checkpoints-plan.md) §3.3) and replaces the working
figure in [agent-optimisation-plan.md](agent-optimisation-plan.md) §9.0 ("one dev run with one
judging cannot confirm a change smaller than about 0.5 to 0.7 points").

Labels as in the optimisation plan: **[M]** measured in this session from the files named, **[E]**
arithmetic on measured numbers, **[G]** a guess an experiment must replace. Ads are named by key,
problems by cell id (`req:R5`, `claims`); no letter, ad or profile text appears here.

---

## Goal

Noise limits the owner can trust and pay little for, so that every experiment ends in **gain, harm
or grey zone** by a rule written before it runs. The limits must cover judge noise and writer noise,
total points and each problem type, all 17 dev ads and the 10 relevant ones. Unlike runs must be
impossible to compare by accident.

## Context

### What exists (checked 2026-11-26)

- **Judge v1** (frozen, `evals/results/v2/judge-v1.json`): per letter, graders A and B (the same
  prompt, two fresh judges), an adjudicator for every letter where any cell splits, then `v2-merge`:
  agreed cells from A, split cells from the ruling (`grading_panel.final_v2`). Code scores the result
  (`letter_points.score`).
- **Five judgings of the same 17 letters** (run `dev-agent-v1`): c0 `v1-dev`, c1 `pts-cal-2` +
  `pts-check-1`, c2 `rep-1`, c3 `rep-2`, c4 `rep-3` (`evals/results/v2/checkpoints.jsonl`). Raw answers
  are in `evals/panels/<tag>/` (gitignored).
- **Scratch work:** `evals/work/v2/judge-repeats/final_noise.py` and `five_way.py` (gitignored). The
  analysis behind this plan was rerun from the raw answers in a scratch script (outside the repo).
  First check: the rebuilt panel points equal the stored points for all 85 letter judgings [M].
- **Tests:** 2142 passed at `d4356f1` (`.venv`, 2026-11-26, 132 s) [M]. This is the baseline count.

### The owner's findings, checked

| Finding | Verdict | Evidence [M] |
|---|---|---|
| c0, c1 used the old answer key; c2–c4 the corrected one; 6 letters differ | **Confirmed.** Only the row status / note lines differ, on `94890841`, `94932262`, `95084704`, `95140202`, `95219353`, `95260505`. The other 11 letters have the **same judge-facing packet in all five judgings**, so they have 5 repeats, not 2 + 3 | Packets compared from the profile heading on |
| Per-letter SD 0.465 (df 51) | **Close: 0.471** (90% CI 0.41–0.56, df 54) with groups made by identical packet, and c1's grader-A-only letters left out | See the next row |
| *(new)* c1 is not a like-for-like repeat | **For 8 letters, c1 is one grader.** `pts-cal-2` has answers from grader A only, with no B and no adjudicator (a calibration run). The checkpoint tool can't see this, because `comparable` has no panel shape | `panels/pts-cal-2/answers/` holds only `A/` |
| T all 17 = 0.32; resampled 95th percentile 0.31 | **Confirmed**: parametric 0.323, resampled 0.324 | Draws within each letter's same-input group |
| T relevant 10 = 0.48 one each, 0.39 against 3 | **Depends on which SD.** 0.48 uses the relevant-only SD (0.537), and one letter drives it. With the pooled SD it is 0.42 (resampled 95th 0.45) | |
| No judging-wide shift | **Confirmed for the panel**: 11 letters with identical packets in 4 full panels: set-mean SD 0.049, permutation p 0.90. **Under the A/B mean it is closer**: set means 7.41 / 7.44 / 7.60 / 7.60 (c0, c2, c3, c4), SD 0.090, p 0.08. Not significant, but a whole-judging shift adds straight to an experiment's d, so step 7's mean(d) check is kept | |
| Lumpy noise from the same items each time | **Mostly confirmed, one correction.** `95084704` R4 flipped only under the old key (c0 N, c1 Y). Under the corrected key, all three judgings agree on R4, and that letter's spread comes from a mix-up call and a filler call | Cell table, F5 |
| `compare` uses only the latest repeat | **Confirmed** (checkpoint plan Decision log: "the most recent matching pair wins") | |
| Writer noise not measured | **Confirmed** | |

### New findings from the same data [M]

- **F1. The adjudicator adds noise; averaging A and B removes it.** Per-letter SD of points within
  same-input groups (df 54):

  | Score | SD all 17 | 90% CI | SD relevant 10 |
  |---|---|---|---|
  | Panel (A + B + adjudicator), today | 0.471 | 0.41–0.56 | 0.523 |
  | One grader (A and B pooled, df 139) | 0.435 | | |
  | **Mean of A's and B's points, no adjudicator** | **0.305** | 0.26–0.36 | 0.262 |

  The mean behaves like two independent draws: 0.435 / √2 = 0.307. The panel is about as noisy as
  one grader, at 2.8 times the calls. On cells where the graders split, the adjudicator's ruling acts
  like a coin. A alone (0.365) and B alone (0.510) differ only by chance: they get the same prompt,
  which shows how far a single SD estimate can wander when a few letters carry the noise.
- **F2. The A/B mean agrees with the owner's labels at least as well.** Points within ±1 of the
  owner: 15–16 of 17 per judging, against the panel's 13–14 (the v1 bar is 16). Mean gap 0.40–0.50
  against 0.46–0.53 (the constant guess: 0.94). Owner-missed rows found: 12.5–13.5 of 14 (a row
  counts half when one grader charges it), against 13–14. Mean level 7.29, panel 7.18, owner 7.31.
- **F3. Each judging measures its own judge noise.** Within one judging, √(mean over letters of
  (A − B)² / 4) is 0.30, 0.31, 0.33 and 0.30 in c0, c2, c3 and c4, against the 0.305 measured across
  repeats. Under the A/B mean, judging new letters once gives their judge noise with no repeat.
- **F4. Most adjudication changes no score.** 62 of 77 full-panel letter judgings went to an
  adjudicator. 27 of those 62 had only checklist (D) cells split, which carry no points. Of the 112
  split cells, 45 could change points. One judging is 34 grader calls (~100 s each) plus 12–15
  adjudications (21–33 s each), about $14–18 notional.
- **F5. Where the noise starts.** 15 (letter, cell) cases changed points between same-input judgings.
  12 were split in at least one judging and settled by an adjudicator. 3 had graders agreeing within
  a judging but differently across judgings (`95220951` req:R6, `95260505` claims, `95364016` weak
  examples). Share of the variance: `95220951` req:R6 26%, `94890841` req:R5 25%, `95084704` req:R4
  11% (old key only), `95205206` claims 8%, `94890841` claims 6%, `95260505` claims 6%, `95140202`
  mix-ups 6%.
- **F6. Only two rows are true coin flips.** Of the 114 rows a letter can miss, 109 got the same
  answer from every grader answer under the current key (step 1's report counts each letter's whole
  current-key group: 6 answers for a changed letter, 8–10 for an unchanged one). Two are coin flips:
  `94890841` R5 (3 of 6 say addressed) and `95220951` R6 (6 of 10; 3 of 6 in c2–c4 alone), both
  must-cover headline rows worth 1.5. Three more are near-unanimous (`95084704` R5 1 in 6,
  `94932262` R8 5 in 6, `95220951` R8 1 in 10).
- **F7. A split predicts a flip; nothing predicts it before judging.** A points cell split by A and B
  in one judging has a different final in another judging 37% of the time (42 of 113), against 1.7%
  (44 of 2601) when they agree. Per letter, |A − B| correlates 0.66 with that letter's spread across
  judgings. Flagging the letters with any points cell split flags 7–8 of 17 and catches 56–76% of the
  variance in c2–c4 (c0: 9 of 17, 97%). Before judging there is no usable signal: 61 must-cover rows, 2 coin flips.
- **F8. Ruling on the two coin flips** (holding R5 and R6 at one answer) would cut the A/B-mean SD
  from 0.305 to 0.222 on all 17 letters and from 0.262 to 0.238 on the relevant 10 [E, upper bound:
  it assumes the ruling ends the split].
- **F9. Judge noise per problem type** (A/B mean, judge only; T = 2·SD·√(2/n), one judging each side):

  | Problem | Points lost SD | T, 17 ads | T, 10 ads | Instances SD | T on the 17-letter total (instances) | Totals c2 / c3 / c4 (panel) |
  |---|---|---|---|---|---|---|
  | Missed row | 0.223 | 0.15 | 0.20 | 0.180 | ±2.1 rows | 15 / 14 / 16 |
  | Untrue | 0.157 | 0.11 | 0.14 | 0.157 | ±1.8 | 7 / 6 / 8 |
  | Weak example | 0.114 | 0.08 | 0.10 | 0.190 | ±2.2 | 7 / 8 / 9 |
  | Mix-up | 0.078 | 0.05 | 0.07 | 0.109 | ±1.3 | 8 / 9 / 8 |
  | Too long | 0.044 | 0.03 | 0.04 | 0.088 | ±1.0 | 1 / 1 / 1 |
  | Generic | 0.036 | 0.02 | 0.03 | 0.121 | ±1.4 | 16 / 15 / 15 |
  | No personal reason, stock phrasing | 0 | — | — | 0 | never moved | 11, 13 |

  Between two judgings with the same input (10 pairs, A/B mean), missed rows moved at most 2 ads up
  and 1 down; untrue at most 2 up and 2 down. The report gives the totals under the A/B mean (missed
  rows 14.5–15.0 per judging, untrue 5.5–7.0).
- **F10. The checklist doubts are a different set from the flipping rows, and they bear on E3.**
  Over each letter's current-key judgings (step 1's report) the judges raised 65 doubts on 30 rows
  (rep-1 to rep-3 alone: 54 on 27). None is on a coin-flip row. Six doubted rows were charged as
  missed by the panel in **every** judging: `95260505` R4 (5 doubts in 6 grader answers),
  `95110025` R6 (3 in 8), `94890841` R10 (2 in 6), `95085104` R6 (2 in 8), `95220951` R8 (2 in 10)
  and `95256463` R4 (1 in 10). That is over a third of the ~15 missed rows E3 is meant to remove. If
  the key is wrong on them, no honest letter can fix them.

## Constraints

- **Judge v1 is not changed.** Always `v2-run <tag> --judge v1` with `JUDGE_CLAUDE_BIN` at the pinned
  `evals/work/v2/judge-bin/2.1.317/claude.exe`. The standard, the worked examples and
  `JUDGE_SYSTEM` / `JUDGE_TASKS` are never edited, and never while a judge run is going. No judge is
  ever pointed at `key/`. Scoring the same judge answers differently (D1) is a change to the merge
  code only, recorded in the fingerprint as `estimator`.
- **Checkpoints are append-only** (checkpoint plan D1). c0–c4 stay as they are. New fields go into
  new checkpoints.
- **Public repo.** Committed files hold numbers, ad keys, row and cell ids, hashes and settings only,
  built from an allowlist with a planted-marker test, as `eval_checkpoints.py` does.
- **The test split stays closed** until the end (eval-set plan order).
- **Paid steps wait for a go-ahead.** Usage is counted in judge calls. I read the owner's "1.5–2% of
  a 5-hour session per letter-judge" as **per judge call on one letter** (a grader or an
  adjudicator). So an A + B judging of 17 letters (34 calls) is about 51–68% of a session, and a full
  panel (~47 calls) about 70–94%. If it means per letter, all session figures here are 2.8× too
  high. The Gemini writer is about $0.26 a letter.
- **Gemini trial ends 2026-12-30** (CLAUDE.md, LLM layer). Writer runs after it cost more (Flash
  prices double 2027-01-01).
- Commit only when the owner asks. Each code step adds tests, the full suite passes, and no test is
  weakened (any changed test is listed with its reason in the Decision log).

## Done when

- [x] Owner decisions D1–D4 are recorded in the Decision log.
- [x] `evals/results/v2/noise-dev-agent-v1.md` (committed, numbers and ids only) reproduces F1–F10
      from the raw files with one command.
- [x] Checkpoints carry `estimator`, `panel_shape`, `answer_key_sha` and per-letter `packet_sha` /
      `key_sha`. `compare` refuses an answer-key mismatch and pools every same-input repeat.
- [x] A baseline checkpoint scored under the chosen estimator, from c2–c4, is kept and is E3's
      parent (c5).
- [ ] Writer noise σ_w is measured (step 7) with a 90% CI, for points, each problem type, cost, time
      and drafts.
- [ ] The decision rule (§ The decision rule) has every number filled in, and is copied into
      agent-optimisation-plan §9.0 and the map's I0 row before E3 arm B is judged.
- [ ] The test-split protocol is written down before any test letter is written.
- [ ] Full suite passes; new tests for every code step; no test weakened.

---

## Decisions for the owner

| # | Decision | Recommendation | What it changes |
|---|---|---|---|
| D1 | **Score with the mean of grader A's and grader B's points, and drop the adjudicator from scoring** (`estimator: ab-mean`) | **Yes.** Judge SD drops from 0.471 to 0.305 (F1), agreement with your labels is at least as good (F2), every judging measures its own noise (F3), and a judging costs 34 calls instead of ~47 (F4). The judge's prompts, model and binary are unchanged. Checklist D items become Y / N when A and B agree and `mixed` when they don't. Keeping the adjudicator for the checklist alone would add back ~13 calls | Every T below; the cost of every judged experiment; steps 2–4 |
| D2 | **All 17 ads decide; the relevant 10 are a no-harm guard** | **Yes.** The writer change is not specific to relevant ads, and T on 10 ads is 1.3× T on 17. Keeping relevant-10 as the deciding metric needs about 1.7× the letters for the same power | Which mean the gain / harm zones are read on |
| D3 | **Allow comparing checkpoints with different numbers of judgings**, with T computed for both sides (relaxes checkpoint plan §3.5's refusal) | **Yes.** It lets a once-judged experiment be compared with a 3-judging baseline, which is the most precise control available, at no cost | The baseline every experiment is measured against |
| D4 | **Borderline items: correct the answer key only where it is wrong about the profile; leave "do these words address the row" to the standard, parked for a judge v2** | **Yes.** A key fix is a fact correction: free, and it re-judges only the letters it touches (step 6). A standard change is a new judge: calibration, probes, a baseline re-judge, and no comparison with v1 results. Under D1, the two coin flips cost 0.305 → 0.222 in SD (F8), which matters only if writer noise turns out small | Steps 5–6; whether a judge v2 is on the table |

---

## Steps

Free steps first. Paid steps are marked **PAID** and wait for a go-ahead.

### Step 0. Baseline test count. Free. DONE

2142 passed at `d4356f1` (2026-11-26) [M].

### Step 1. Noise report tool. Free (code). DONE 2026-11-26

**Result:** `python scripts/letter_lab.py noise --set v2 dev-agent-v1` (≈25 s) writes
`evals/results/v2/noise-dev-agent-v1.md`, byte-identical on a rerun (seeded). It reproduces 0.471 /
0.435 / 0.305, 37.2% vs 1.7% and F9's SD columns to 3 places; all 85 rebuilt panel points equal the
stored ones. Where it counts differently from the scratch analysis (F6, F9 totals, F10, the D2 column),
the findings above now quote the report. 22 new tests (`tests/test_eval_noise.py`); suite 2164 passed.


- **Builds:** `scripts/eval_noise.py` (pure functions) and `letter_lab.py noise --set v2 <run> --judge
  <tag>[,<tag>] ...`. It writes `evals/results/v2/noise-<run>.md` (committed) and prints the
  headline. Contents:
  - same-input groups by judge-facing packet hash and panel shape;
  - per-letter SD with its CI for each estimator (panel, A, B, A/B mean);
  - the within-judging self-estimate (F3);
  - per-problem-type SD and T (F9);
  - the flip table: ad key, cell id, a per-judging code such as `Y|N→N*`, and variance share;
  - the predictability table (F7);
  - the doubt tally by ad key and row id;
  - resampled thresholds;
  - the design table (§ The decision rule).
- **Measures:** F1–F10, reproducibly, from the raw files.
- **Tests:** fixtures only; same-input grouping, so that an A-only judging is never pooled with a
  full panel; pooled SD and CI on hand-worked numbers; the self-estimate; resampling with a seed;
  privacy (a marker planted in every text field never reaches the report).
- **Done:** on the real files the report gives 0.471 / 0.435 / 0.305, 37% vs 1.7%, and the F9 table
  to 3 places. No text in the report (checked by eye and by the test). Suite passes.

### Step 2. Per-grader scores in the merge output. Free (code). DONE 2026-11-26

**Result:** every `v2-merge` record now also has `estimator`, `panel_shape`, `points_by_grader`,
`issues_by_grader`, `checklist_by_grader`, `untrue_by_grader`, `points_ab_mean`, `split`, `packet_sha`,
`key_sha` and `key_current`. `key_sha` hashes the answer key **as the judge was given it** (the packet's
reference checklist), and `key_current` says whether that is still the key the letter is scored
against. `v2-merge --estimator ab-mean` needs no ruling. Its records have the per-grader fields,
`points` = the A/B mean and a merged checklist (`mixed` where A and B differ), and none of the
single-final-answer fields. So `report`, `v2-agreement` and `v2-probe-report` refuse such a file by
name (`grading_panel.panel_records`). `v2-rescore v1-dev pts-cal-2 pts-check-1 rep-1 rep-2 rep-3`
rebuilt all 85 panel points equal to the stored ones and left every existing field byte-identical.
pts-cal-2 is shape A and the rest AB. Six v1-dev letters (four in pts-check-1, two in pts-cal-2) are
`key_current: false`: judged under the key before the 2026-11-05 corrections. The rep-1..3 A/B means
are 7.26 / 7.34 / 7.25. `eval_noise` now uses grading_panel's `packet_sha` (one definition).

- **Builds:**
  - `v2-merge` adds `points_by_grader` {A, B}, `issues_by_grader`, `packet_sha` and `key_sha` to each
    record of `judge-<tag>.json`. The additions are additive; `points` and `issues` are unchanged.
  - Under D1, `v2-merge --estimator ab-mean` runs without rulings and writes `points_ab_mean`.
  - `v2-rescore <tag>` adds the same fields to existing panels from their saved answers, with no
    judge call.
- **Tests:**
  - existing fields are byte-identical before and after;
  - the per-grader points re-add through `letter_points.score` (checkpoint D12, per grader);
  - an A-only panel gets `panel_shape: "A"`.
- **Done:** all six existing panels have the fields, and their panel `points` are unchanged (85 of 85).

### Step 3. Fingerprint and `compare`. Free (code). DONE 2026-11-26

**Result:** built as listed, with these choices:
- **The fingerprint is all or nothing.** A checkpoint is fingerprinted when every judge record has
  the per-grader fields (step 2). Otherwise it is built exactly as before.
  - New key sets: `FINGERPRINT_KEYS` and `LETTER_FINGERPRINT_KEYS` (pinned by their own test). The
    old allowlist test is untouched.
  - Letter rows also get `panel_shape` and `problems_each` (each judging's problem counts), so
    problem measures pool repeats too.
  - `answer_key_sha` hashes the letters' `key_sha`s.
- **`checkpoint` refuses an average that is not a repeat of one input.** That covers judgings with
  different packets, keys or panel shapes, and a letter judged under an older key than it is scored
  against (step 6).
  - `--estimator ab-mean` re-adds each grader's problems through the scorer (D12 per grader).
  - `--allow-mixed-panel` records each letter's shape.
- **A fingerprinted A/A may differ in judgings** (D3), but must have the same key on every shared ad.
- **`compare`:**
  - Two fingerprinted checkpoints may differ in judgings.
  - An ad whose key differs is refused by name; `--allow-key-change` leaves it out and lists it.
  - A fingerprinted checkpoint against c0–c4 is refused; `--allow-unknown` compares on the older
    fields with the older noise reference.
  - Judge measures use T = 2√((2σ_w² + σ_j²(1/k_A + 1/k_B)) / n). σ_j is the largest of the pooled
    same-input repeat SD (every fingerprinted checkpoint scored alike; a judging in two checkpoints
    counts once) and, for points under ab-mean, both sides' A/B-gap self-estimates.
  - σ_w comes from the latest fingerprinted writer + judge A/A. Without one, the label is
    provisional.
  - The headline adds the zone (exact sign-flip p over all 2ⁿ sign patterns, no seed), the mean
    without the biggest gain, the relevant guard and the letters resting on a split.
- **Old reports:** for unfingerprinted checkpoints, every compare, history and list output is
  byte-for-byte what the committed code gives, on the real c0–c4 and on the test fixtures (pinned by
  hash).

27 new tests in `tests/test_eval_checkpoints.py` and 7 in `tests/test_eval_noise.py` (step 2). Suite
2198 passed (2164 + 34); no existing test was changed.

**Found on the way, not changed:** the committed `compare-c0-c1/c2/c3.md`, `compare-c1-c2.md` and
`history.md` were written before c2–c4 existed. Regenerating them today changes their T, because the
newest A/A is now c4 vs c0. They stay as they are (§ What is committed).

- **Builds:**
  1. `comparable` gains `estimator`, `panel_shape` and `answer_key_sha` (over the split's reference
     files). Each letter row gains `packet_sha`, `key_sha` and `points_by_grader`. All are added to
     the allowlist on purpose, with tests.
  2. `checkpoint` refuses a judging whose letters have different panel shapes (the c1 case) unless
     `--allow-mixed-panel` is given; the shape is then recorded per letter.
  3. `compare` refuses when `answer_key_sha` differs, and names the ads whose `key_sha` differs.
     `--allow-key-change` pairs only the ads with the same key and lists the rest.
  4. Judge noise in `compare` comes from **every same-packet repeat** across all checkpoints, pooled
     per letter, not from the latest A/A. Under `ab-mean`, it also comes from each side's own
     self-estimate, and the largest of the three is used. Writer noise comes from the writer + judge
     A/A (step 7). T uses the formula below with each side's draws and judgings (D3).
  5. `compare` adds: the zone (gain / grey / harm), the sign-flip permutation p, the mean with the
     biggest-gain ad left out, and the list of letters resting on a split (A ≠ B).
  6. c0–c4 have no fingerprint: `compare` labels them "fingerprint unknown" and refuses them against
     a fingerprinted checkpoint unless `--allow-unknown` is given.
- **Tests:** one per numbered item above, plus a test that the old reports (`compare-c0-c1.md` and
  others) regenerate byte-for-byte when no new field is present.
- **Done:** suite passes, and no existing test is weakened.

### Step 4. New baseline from the existing judgings. Free (data). DONE 2026-11-26

**Result:** checkpoint **c5** = b:
- `dev-agent-v1` judged rep-1 / rep-2 / rep-3, `--estimator ab-mean`, kept, parent c0;
- commit and thinking typed in as c0's (the same run);
- `git diff` shows one added line, checked by eye: only ids, names, numbers and 36 hashes.

Its numbers:
- Points 7.29 over all 17 (7.30 relevant 10), as predicted.
- Its own judge noise: same-input repeat SD 0.288 (34 df), A/B-gap self-estimate 0.313 (51 judged
  letters). So σ_j = 0.313 in `compare`, against 0.305 pooled over the whole current-key group in
  the noise report.
- An arm judged once against c5 faces T = 0.175 (17 ads) / 0.229 (relevant 10), judge only.
- The noise report is byte-identical after the rescore.

`compare c5` (against its parent c0) is refused as step 3 intends (c0 has no fingerprint), so the
first real `compare` is E3 arm A against c5.

- **Builds:** checkpoint **b** = `dev-agent-v1`, judgings rep-1, rep-2 and rep-3 averaged (3, new
  key), under D1's estimator, `--kept`, note "baseline, corrected key, 3 judgings". It is E3's
  parent. Before writing it: `checkpoint --dry-run`, then a check of the JSONL by eye for text.
- **Measures:** baseline points under the estimator (A/B mean 7.29 all 17, 7.30 relevant 10 [M]); the judge noise
  `compare` uses (0.305, or 0.471 if D1 is no).
- **Done:** `noise` and `compare b` print the step 1 numbers, and `git diff` shows one added line.

### Step 5. Answer-key review. Free (owner time, about an hour). DONE 2026-12-01

Before **any** paid judging. A key change after step 7 would mean re-judging arm A's letters too.

1. **The two coin flips** (F6): `94890841` R5 and `95220951` R6.
   - If the key's status or note misstates what the profile backs: correct it.
   - If the key is right and the question is only whether the letter's words address the row: no
     change. Add it to `future_work/grading-standard-next-version.md` (D4).
2. **The six doubted rows charged as missed in every judging** (F10): `95260505` R4, `95110025`
   R6, `95085104` R6, `94890841` R10, `95220951` R8 and `95256463` R4.
   - A row that is really a gap: its miss disappears in every arm. It also comes out of E3's target,
     whose rule ("half of arm A's missed rows") is then re-based before E3 runs.
3. **Optional, same sitting:** rows doubted 3+ times but never missed (`95084704` R6, `95205206` R3,
   `95219353` R6, `95140202` R4 and `95158567` R5). They cost nothing on these letters, but can on an
   E3 letter that addresses them differently.

- **If nothing changes:** step 6 is skipped (0 calls).
- **If m ads change:** the key version is bumped, and step 6 re-judges m letters.
- **Done:** a Decision log entry per row (kept / changed, one line, ids only), and
  `eval_reference.py verify` passes.

### Step 6. Re-judge the changed baseline letters. **PAID**, only if step 5 changed the key. DONE 2026-12-01

- **Measures:** those m letters judged 3 times under the new key, so baseline **b** keeps 3
  judgings per letter. A new checkpoint replaces b.
- **Cost:** 6 calls per changed letter (3 judgings × A + B). For m = 2 that is 12 calls, about
  18–24% of a session [E]. No Gemini.
- **Done:** b's replacement has one `answer_key_sha`, and every letter has k = 3.

### Step 7. Writer noise: E3 arm A. **PAID**

- **Needs:** `letter_lab.py replay` (E3 tooling, agent-optimisation-plan §9.3). Building it is free
  code under E3's go-ahead.
- **Runs:**
  - Arm A: the 17 dev ads replayed from `dev-agent-v1`'s saved states, with no change.
  - One judging, A + B (D1).
  - Checkpoint `aa_of` b: a writer + judge A/A.
  - This **is** E3's control arm, so it adds no cost to E3.
- **Cost:**
  - Gemini: $4.42 (17 × $0.26; the plan estimates $3.90). Run it before 2026-12-30, on trial credits.
  - Judge: 34 calls, about 51–68% of a session; ~47 calls (70–94%) if D1 is no.
- **Measures, per ad d = arm A − b:**
  - **σ_w**, from σ_w² = (Var(d) − σ_j² (1 + 1/3)) / 2, with a bootstrap 90% CI over ads. Given
    for points and for each problem type.
  - the first noise reference for **cost, time and drafts** (checkpoint plan D14);
  - **mean(d)** with its sign-flip p: does replay itself shift the score?
  - arm A's **own judge noise** from its A/B gaps (against 0.305);
  - **ads better / worse in missed rows and untrue**, to check E3's rule clauses.
- **What each result changes:**

  | Result | Then |
  |---|---|
  | σ_w upper CI ≤ 0.25 | Judge noise is a large share. Default design D1. The grey-zone extension is re-judging the letters resting on a split (2 calls each, ~14 calls) |
  | 0.25 < σ_w ≤ 0.5 | Default design D2: the control is b and arm A pooled. The extension is a second draw of the arm |
  | σ_w > 0.5 | Dev cannot confirm a total-score gain below ~0.5 even with 2 draws a side (table below). Writer experiments are decided on their targeted measure, with a no-harm guard on points; D3 only for a claimed score gain |
  | mean(d) beyond T, with p < 0.05 | Replay is not the baseline. Arm A becomes the kept control, and b stops being a control for replay arms (no pooling, D2 unavailable) |
  | Arm A's self-estimate > 0.40 | Judge noise depends on the letters. T always uses each comparison's own self-estimate (already built in step 3) |
  | Arm A vs b already has 2+ ads worse in missed rows | E3's "at most 1 worse" clause is too strict. It is re-set to that chance count + 1 **before** arm B is judged |

- **Done:** checkpoint written; the noise report shows σ_w with its CI; the rule's numbers filled in.

### Step 8. Write the rule down. Free (docs)

- **Builds:**
  - The decision rule below, with step 7's numbers, goes into agent-optimisation-plan §9.0 (replacing
    the 0.5–0.7 working figure) and the map's I0 row.
  - E3 arm B's pass rule is restated with these numbers before arm B runs.
  - `compare` already prints the zones (step 3).
- **Done:** both docs updated; the Decision log here records the final T values.

### Step 9. Test-split protocol. Free (docs)

See § The test split. **Done:** written into the eval-set plan's Decision log before any test letter
is written.

**Total:**
- **Paid:** $4.42 Gemini + 34 judge calls (about 51–68% of one 5-hour session), all of it E3's
  control arm, which E3 would pay for anyway. Step 6 adds 6 calls per key-changed letter, if any.
- **Free:** everything else.
- **Saving:** D1 saves ~13 calls on every later judging.

---

## The decision rule (numbers marked ⟨7⟩ come from step 7)

**Noise model.** For each ad, the difference d between arm B (m_B draws, each judged k_B times) and
the control (m_A, k_A):

> Var(d) = σ_w² (1/m_A + 1/m_B) + σ_j² (1/(m_A k_A) + 1/(m_B k_B)),  **T = 2 √(Var(d) / n)**

- σ_j = the largest of: the pooled repeat SD (0.305 under D1), and the two sides' self-estimates.
- σ_w = step 7's upper 90% CI ⟨7⟩. Until then, labels read "provisional, judge only".
- T is a false-alarm guard: a real effect exactly equal to T is detected only half the time. The
  effect detected 80% of the time is about 1.4 T.

**Thresholds by design** (σ_j = 0.305, A/B mean; T / effect detected 80% of the time) [E]:

| σ_w | D1: 1 draw each side | D2: control b + arm A, 1 arm draw | D3: 2 draws each side |
|---|---|---|---|
| 0 (judge only) | 17 ads 0.21 / 0.30; 10 ads 0.27 / 0.39 | 0.17 / 0.24; 0.22 / 0.32 | 0.15 / 0.21; 0.19 / 0.27 |
| 0.3 | 0.29 / 0.42; 0.38 / 0.54 | 0.25 / 0.35; 0.32 / 0.46 | 0.21 / 0.29; 0.27 / 0.38 |
| 0.5 | 0.40 / 0.57; 0.52 / 0.74 | 0.34 / 0.49; 0.45 / 0.63 | 0.28 / 0.40; 0.37 / 0.53 |
| 0.7 | 0.52 / 0.74; 0.68 / 0.97 | 0.45 / 0.64; 0.59 / 0.83 | 0.37 / 0.53; 0.48 / 0.69 |

For comparison, today's panel scoring at σ_w = 0: T = 0.32 (17 ads) and 0.47 (10 ads, with the
relevant-only SD 0.523; 0.42 with the pooled SD). The table is step 1's report, `noise-dev-agent-v1.md`.

**Marginal cost per experiment arm** (A/B mean):
- D1 and D2: $4.42 Gemini + 34 calls (51–68% of a session). D2's second control draw is step 7's
  arm A, paid once.
- D3: $8.84 + 68 calls (1.0–1.4 sessions), plus a second control draw once.
- Panel scoring adds ~13 calls per judging.
- More judgings of the same letters shrink only the σ_j term. A second writer draw shrinks both
  terms for the same 34 calls plus $4.42. So re-judging is the right extension only when σ_w is
  small (step 7, first row).

**Zones**, read on the mean d over all 17 ads (D2):

- **Gain:** all three hold:
  - mean d ≥ T;
  - the sign-flip permutation test on the 17 differences gives one-sided p ≤ 0.05;
  - the mean with the biggest-gain ad left out is still above 0.

  The last two need no noise model: they include writer noise and stop a win carried by one
  letter (a single letter here has swung by 2.5).

  On judge-only A/A pairs the sign-flip p ran from 0.17 to 0.84 [M], as it should with no effect.
- **Harm:** mean d ≤ −T.
- **Grey:** anything else.
- **Guard, the relevant 10:** mean d over them ≥ −T₁₀.

**Actions:**

| Experiment type | Gain | Grey | Harm |
|---|---|---|---|
| Quality (E3, E5) | Pass on score | If mean d ≥ T/2: **one** extension (step 7's choice), then decide on the pooled data at 2.2 × SE (the stricter bar for a second look). If below T/2: no score gain. It may still be kept on its targeted measure if that measure passes its own rule (E3's structure) | Fail |
| Cost or time (E2, E4, E7) | Pass | Pass if mean d ≥ −T/2; if between −T and −T/2, one extension, then the same 2.2 × SE bar | Fail |

**Targeted measures:**
- Each experiment's own measure gets its own T: F9's judge part plus step 7's writer part ⟨7⟩.
- Judge-only today, on the 17-letter total: missed rows ±2.1, untrue ±1.8, weak examples ±2.2,
  mix-ups ±1.3.
- E3's target (15 → ≤7 missed rows) is far above judge noise; whether it is above writer noise is
  ⟨7⟩.
- The untrue guard ("arm B at most control + 2") already sits at judge noise's edge. It becomes
  "control + max(2, step 7's A/A change + 1)".

**Fixed rules:**
- At most one extension per experiment.
- No re-running until a result passes.
- No conclusion from one letter.
- The rule and its numbers are written in the experiment's plan entry before the run.

---

## The test split

- **Ads:** 14 (11 relevant). The same σ_j holds, but n is smaller.
  - At σ_w = 0.5: D1 gives T = 0.44 (14 ads) and 0.50 (11 ads); D3 gives 0.31 and 0.35 [E].
  - "Judged once at the end" therefore means **one pre-registered judging event**, sized by step 7:
    D3 if σ_w > 0.3. That is the final writer and the baseline writer, 2 draws each on 14 ads:
    56 letters, $14.56 Gemini and 112 calls (1.7–2.2 sessions).
- **Answer key first.** The dev key was corrected after it had been judged (6 letters). On test
  that would be peeking. So the test key is built under the same rules as dev, including any step 5
  rulings, and owner-corrected and frozen before any test letter is written. Doubts raised by the
  test judging are logged, never applied to that result.
- **Pre-registered beforehand:** the arms, the design, the rule above with the dev numbers, and
  σ_j taken as the larger of 0.305 and the test judging's own self-estimate.
- **It is also the judge's first unseen-letter test.** The paired design cancels a constant judge
  bias. The self-estimate shows whether the noise held.

---

## What is committed and what stays gitignored

| Committed (numbers, ad keys, row and cell ids, hashes, settings) | Gitignored |
|---|---|
| This plan and its Decision log | `evals/panels/**` (packets, answers, quotes, reasons, rulings, `checklist-doubts.md`, `key/`) |
| `scripts/eval_noise.py` and its tests, plus the changes to `grading_panel.py`, `eval_checkpoints.py` and `letter_lab.py` | `evals/work/**` (runs, letters, states, judge files, the reference key, `judge-repeats/`, the pinned binary) |
| `evals/results/v2/noise-<run>.md`, new `checkpoints.jsonl` lines, regenerated `compare-*.md` / `history.md` | Any scratch analysis that prints row text, quotes or titles |
| SHA-256 hashes of packets and key files (one-way, of long documents) | The doubt texts and row wording; step 5's reasons, if they quote the ad or the profile |

The existing `compare-c0-c2/c3/c4.md` pair old-key with new-key judgings. They stay as they are
(append-only spirit); the noise report supersedes their noise labels, and the Decision log says so.

---

## Decision log

- **2026-11-26. Drafted (v0.1).** From the five judgings, with no paid call and no code change.
  The owner's findings were checked (§ Context); new findings are F1–F10. The main change of course:
  the adjudicator adds noise, and the A/B mean of the two graders has an SD of 0.305 against the
  panel's 0.471 (D1). Waiting for D1–D4 and the go-ahead for steps 1–5.
- **2026-11-26. Approved (owner).** The plan is accepted, and D1–D4 are taken as recommended: score
  by the A/B mean (`estimator: ab-mean`); all 17 ads decide, with the relevant 10 as a guard; compare
  across different numbers of judgings; fix the answer key only where it is wrong about the profile.
  Still open: whether "1.5–2% of a session per letter-judge" is per judge call (the reading used
  here) or per letter judged by the whole panel. Next: step 1, on the owner's "go".
- **2026-11-26. Usage settled; step 1 started (owner: "go").** "1.5–2% per letter-judge" is one
  judge judging one letter, i.e. per judge call, as read here, so every session figure stands.
- **2026-11-26. Step 1 done.** `scripts/eval_noise.py` + `letter_lab.py noise`; the report is
  at `evals/results/v2/noise-dev-agent-v1.md` (nothing committed yet). Corrections from the report:
  - F6 / F10 count each letter's whole current-key group (not c2–c4 only): 109 of 114 rows
    unanimous; 65 doubts on 30 rows; a sixth always-missed doubted row, `95256463` R4, added to step 5.
  - The design table's D2 column was slightly off (e.g. 0.18 → 0.17 at σ_w = 0); now the report's.
  - New: under the A/B mean the judging-wide shift test gives p 0.08 (panel 0.90). Not significant;
    noted in § Context. No test changed or weakened; 22 added (2142 → 2164).
- **2026-11-26. Steps 2–4 done (owner: "do steps 2-4").** No paid call, nothing committed.
  - Step 2: per-grader fields in `v2-merge`, `--estimator ab-mean`, `v2-rescore`. The six panels are
    rescored with their points unchanged (85 of 85).
  - Step 3: the checkpoint fingerprint and the new `compare` (zone, pooled noise, D3, key checks).
    Old reports are byte-for-byte unchanged.
  - Step 4: c5 = baseline b (A/B mean 7.29; σ_j 0.313 from its own judgings).
  - Choices made on the way (§ Steps 2–4):
    - `key_sha` hashes the key the judge saw, with `key_current` beside it.
    - `--estimator ab-mean` merges have no single final answer, so `report` / `v2-agreement` /
      `v2-probe-report` refuse them. Supporting them is open, for E3.
    - `checkpoint` refuses an average over different inputs or a stale key.
    - c5's commit and thinking are typed in as c0's.
  - 34 tests added (2164 → 2198); none changed or weakened.
  - Next: step 5, the owner's answer-key review.
- **2026-12-01. Step 5 done (owner, in chat).** 13 rows. Rule as on 2026-11-05: supported = every part
  backed, partial = some parts, gap = none.
  - Already decided on 2026-11-04/05, kept: `94890841` R5 and R10, `95260505` R4, `95220951` R8, `95158567` R5.
  - Kept, with a no-change note: `95220951` R6 (key right; the split is about the letter's wording, so it went
    to future_work/grading-standard-next-version.md item 4) and `95084704` R6 (the thesis was individual work).
  - Changed (6 ads): `95110025` R6 and `95085104` R6 (pointers only, stay supported); `95205206` R3 (pointer
    swapped, stays supported); `95219353` R6 partial -> supported (the ad accepts an equivalent);
    `95256463` R4 and `95140202` R4 partial -> gap (no part backed).
  - Recorded the usual way (`inputs.json`, `propose`, `decide`); freeze lifted on purpose (backup
    `evals/work/v2/reference.bak-20261201/`), `build` and `verify` re-run. Only those 6 rows changed: supported
    153 -> 154, partial 125 -> 122, gap 99 -> 101, must_cover 106 -> 104, M2 weight base 635 -> 629.
  - Step 6 (owner: "run the next stage"): panels `key2-rep-1..3`, the 6 letters, graders A + B, ab-mean
    (36 judge calls, no Gemini).
- **2026-12-01. Step 6 done.** Panels `key2-rep-1..3` (6 letters × A + B, 36 judge calls, no Gemini, no
  failure). Checkpoint **c6** = `dev-agent-v1`, judgings `rep-N,key2-rep-N` (N = 1..3), ab-mean, kept,
  `--replaces c5`, parent c0, commit and thinking typed in as c5's. Points 7.29 -> **7.34** (all 17), 7.30 ->
  7.28 (relevant 10). Per changed letter: `95256463` +1.33 (R4 now a gap, no longer missed); `95110025` R6 and
  `95085104` R6 are still missed in every judging (the key is right, the letters don't address them); the
  other four moved -0.41 to +0.38, within one letter's judge noise.
  - Tooling found on the way: the saved `key_current` flag is set at merge time, so the rep-1..3 records still
    said "current" for the 6 changed ads, and `v2-rescore` (rightly) refuses because their points rebuild
    differently. `letter_lab.py checkpoint` now hashes today's key per ad (`_current_key_sha`): a record whose
    `key_sha` differs is stale whatever its flag says, and a re-judge joined after it with a comma replaces it,
    recorded in `settings.rejudged` (eval_checkpoints `_is_current` / `_join`; allowlisted, 12 tests added,
    the pinned SETTINGS_KEYS test updated on purpose, none weakened).
- **2026-12-03. A fresh-run writer + judge A/A, informing step 7 (quality-gate plan step 2; not step 7
  itself).** c8 = c7's settings run again (`dev-agent-think-med-g4ra` + `-g4rb`), judged once A + B, v1,
  ab-mean, `--aa-of c7`. Formula: σ_w² = (Var(d) − 2σ_j²) / 2, with σ_j 0.338 (c6, single-grader SD / √2).
  Result: **σ_w 0.66 points a letter, 90% CI 0.33-0.88** (`compare c8`: 0.638 with σ_j 0.379). Per
  problem: untrue 0.66, missed row 0.48, weak example 0.39, no personal reason 0.16, the rest ≤ 0.09. The
  first noise reference for cost / time / drafts: $0.070, 97 s and 0.66 drafts a letter. In step 7's table
  that is the **σ_w > 0.5 row**: dev can't confirm a total-score gain below about 0.5 even with 2 draws a
  side, so writer experiments are decided on their targeted measure with a points no-harm guard. The
  **"mean(d) beyond T, p < 0.05" row also fired**: c8 − c7 = +0.70 (p 0.016), with 1.3 times the drafts and
  +153 s a letter at the same code and settings. That points to a run-day effect (model or API behaviour)
  that pairing by ad doesn't cancel. It argues for E3's control arm being run **on the same day** as its
  arm. Step 7 (replay of dev-agent-v1) stays open; whether this run replaces it is the owner's call.
  Details: docs/quality-gate-plan.md Decision log, 2026-12-03.
