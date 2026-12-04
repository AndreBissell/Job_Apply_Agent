# Missed requirements: plan (v1.0, DONE 2026-12-04: E1, E8 and E3 not kept)

Branch `missed-req-optimise` (from `writer-thinking` at 25c555a, which holds c7 and c8).
Experiment ids follow docs/agent-optimisation-plan.md §7: **E1** (`match_profile`), **E8** (new:
`check_requirements`' definition), **E3** (the "should address" tier). This plan replaces §9.1 and
§9.3 of that plan for E1 and E3; where they differ, this one wins.

## Goal

Cut the rows judge v1 counts as **missed** (standard §4, §7.3) without hurting truth, length or cost.
There are three levers, one for each way a missed row gets through today:

1. **Lever 1, the plan (E3).** Rows rated *important* with the role *mention* are optional for the
   writer ("MAY USE") and no check looks for them. The judge charges every one it can't find. Give
   them their own tier, which the writer is asked to address and the checker looks for.
2. **Lever 2, the checker (E8).** `check_requirements` uses a looser test for "addressed" than the
   judge does. Bring its test in line with standard §4.1, in our own words.
3. **Lever 3, the evidence map (E1).** `match_profile` sometimes calls a row a gap when the answer key
   says the profile backs it. The row then goes to DO NOT CLAIM, so the writer is told never to
   mention it. Cut those wrong gaps without crediting real gaps.

Success is measured on the dev split with judge v1. The headline measure is **missed-row instances
per letter**, and total points must not fall.

## Context (checked against the code and data on 2026-12-03)

### How the judge counts a miss

- **Missable rows** (`grading_panel.missable_rows`): the status is supported or partial, the
  importance is essential or important, and the role is headline or mention. This includes rows
  backed only by a listed skill.
- **Addressed** (standard §4.1). All of these must hold:
  - the skill or subject is named explicitly, with evidence; implication doesn't count;
  - every narrowing word is answered;
  - a row that asks for two things gets both;
  - a hard skill is named, and a trait is named or shown;
  - a neighbouring activity doesn't count;
  - a partial row must name what the ad asks for;
  - a listing-only row must be presented as a skill.
- **Quote check:** code checks each quote against the letter (`check_quotes`, using
  `check_requirements.quote_in_letter`). A quote it can't find means not addressed.
- **Points** (`letter_points.missed_level`): a miss costs **1.5** if the row is must-cover in the
  answer key, else **0.75**. `grading_panel._flags` computes must-cover by calling
  **`guardrails.must_cover` on the answer key** (see Constraints).

### What the agent does today (`app/llm/letter/guardrails.py`)

| Bucket | Rows | Writer told | Checked? |
|---|---|---|---|
| must_cover | backed headline, or backed essential mention; never listing-only | MUST ADDRESS | blocks |
| may_use | important or nice_to_have mentions, implied rows, listing-only rows | "only where they fit naturally" | checked, never blocks; result not stored |
| do_not_claim | gaps, and rows the user left out | not mentioned, not written around | no |
| eligibility | not_for_letter | never in the letter | no |

- The row list comes from the agent's own `analyze_job` (cached in evals; the answer key was built
  from that same output) plus a **fresh `match_profile` on every run**.
- In evals, essential gaps are left out without asking (`letter_lab.py:585`). Important gaps are
  never asked about (`Requirement.needs_user` asks only about essential ones).
- The reviser (`revise.py`) protects MUST ADDRESS sentences only. Its length rule ("make room by
  tightening another sentence") can cut an optional row's sentence.
- `letter_lab.py` reads must-cover misses from the checker's issue text with
  `_UNCOVERED_RE = ^(R\d+) not addressed`. Any new issue line must not match it by accident.
- `guardrails.uncovered_count` counts **all** of the requirements check's issues as must-cover misses.

### Where judge-missed rows sat in the agent's own plan (free analysis, saved states)

| Agent bucket of the judge-missed row | c6 | c7 | c8 |
|---|---|---|---|
| MAY USE (important mention) | 12 | 21 | 12 |
| MAY USE (listing-only, or implied) | 1 | 2 | 1 |
| DO NOT CLAIM (match_profile said gap; the key says backed) | 1 | 1 | 3 |
| MUST ADDRESS, the checker passed it, the judge did not | 2 | 1 | 1 |
| **Total** | 16 | 25 | 17 |

- Of the 25 c7 misses, the answer key has 12 as partial and 9 as supported important mentions.
- **c7 → c8** (same settings): 1.35 → 1.00 instances a letter. Pooled c7 + c8 is about 1.18, against
  0.79 for c6. Part of the c7 rise is writer noise; the rest is likely the shorter, cheaper drafts
  leaving less room for optional rows (not tested).
- In c7, MAY USE misses cost about 0.9 of the 1.08 missed-row points lost per letter.

### Size of a new tier (answer keys, 17 dev ads)

| | Total | Per ad (mean) | Max per ad |
|---|---|---|---|
| must_cover today | 59 | 3.5 | 6 |
| Would join: supported important mentions | 26 | 1.5 | 4 |
| Would join: partial important mentions | 23 | 1.4 | 3 |
| Would join: listing-only rows | 4 | 0.2 | 1 |

### How the checker and the judge differ (lever 2)

| | `check_requirements` today | Judge v1 |
|---|---|---|
| Model | flash-lite (small) | Opus |
| Test | "has, has done or **has related experience**"; "wording does not need to match the ad" | explicit naming; every narrowing word; both parts; no implication; no neighbouring activity |
| Partial rows | related experience connected to the row counts | must name what the ad asks for, then the related evidence |
| Listing-only rows | no rule | must be presented as a skill |
| Output | addressed + quote | Y/N + quote + reason |
| Quote check | `quote_in_letter` (80% word overlap) | the same function |

### Data available for free measurement

- Per-row judge answers for every judged letter: `evals/panels/<tag>/answers/`.
  - c6: `rep-1..3` plus `key2-rep-1..3`, 3 judgings each.
  - c7: `think-med-g4a-1` and `think-med-g4b-1`.
  - c8: `think-med-g4ra-1` and `think-med-g4rb-1`.
- The owner's labels on `dev-agent-v1`: `evals/results/v2/points-labels-dev-agent-v1.json`.
- Saved run states, with every draft: `evals/work/v2/runs/<run>/states/`.
- Answer keys: `evals/work/v2/reference/ads/<key>.json`. The dev split: `evals/sets/v2/split.json`.

## Constraints

- **Dev split only**; the test split stays closed. **Judge v1 pinned**. The standard, the worked
  examples, `letter_points.py`, the answer key and gate v1 are not changed.
- **`guardrails.must_cover` keeps its exact behaviour.** The judge's high/low level for a missed row
  comes from it (`grading_panel._flags`). The scorer fingerprint hashes only `letter_points.py`, so
  changing `must_cover` would silently change how old and new letters are scored. The new tier is a
  **separate function**. A test pins `_flags` on a fake key.
- **Every paid step waits for the owner's go-ahead**, given at that step and not in advance.
  Estimates are in each step.
- **Writer and checker rules target a general failure** (CLAUDE.md). No dev ad, employer or
  letter phrase in a prompt; examples are invented (Acme, Power BI vs Tableau, and so on). The
  checker's rules are written in our own words; the standard file is never pasted into a prompt.
- **The test split is not used to pick between options.**
- **Production is unchanged until the owner keeps a variant.** Every change sits behind a switch
  whose default is today's behaviour (see Switches). A running REAL server reloads on every edit:
  keep the code importable at every save.
- **Both engines keep working.** `workflow` reads the same guardrails, checker and reviser as `agent`.
- **No paid call in tests**; the stub LLM only.
- No private data in commits. Run `git diff --cached` before every commit; the hooks run too.

## Decisions (settled by the owner's delegation, 2026-12-03)

| # | Decision | Chosen | Why |
|---|---|---|---|
| D1 | What shape lever 1 takes | **New SHOULD ADDRESS tier. 2 or more missing blocks; 1 missing is a warning.** | The data shows a row gets covered when something checks it: must-cover rows are missed about 3% of the time, optional ones about 24%. That rules out warn-only. Blocking on any one missing row, with about 3 extra rows a letter, would trigger many more revisions at about $0.08–0.10 each, and add length pressure. Allowing one row to be squeezed out keeps the pressure without forcing a revision for a single row. |
| D2 | Which rows join | **Supported and partial important mentions (49 rows). Listing-only rows stay MAY USE.** | Partial rows are half the misses (12 of 25 in c7), so leaving them out leaves half the problem. Listing-only rows are 4 rows, cost 0.75 each, and carry the highest overclaim risk ("experience with"). If guard 3 (untrue) fails, the retry narrows to supported rows. |
| D3 | Lever 3 arms | **(b) explain-then-decide prompt, and (c) a second, narrow look at missable rows marked gap.** | Both target how a row gets misjudged. (c) aims straight at the wrongly gapped rows that become misses. (b) fixes both directions, wrong gaps and over-credited gaps. More thinking, option (a), would raise the cost of every letter for good and doesn't target the error. |
| D4 | Lever 2 arms | **Both tiers: the new rules on small, and on mid. If both pass, take the cheaper; mid also has to keep the added cost to $0.02 a letter or less.** | Measuring both costs under $1.50. It's unknown whether flash-lite can apply a strict multi-rule test, and mid is the tier that `check_claims` needed. |
| D5 | The judged run's control | **A control arm with c7's settings, run on the same day as the E3 arm and judged the same way.** c7 and c8 are reported beside it for context only. | The standing rule in CLAUDE.md Now: c8 came out +0.70 above c7, a possible run-day effect. |
| D6 | What the judged run contains | **One bundle: the E1 and E8 winners plus the tier, against the same-day control.** | E1 and E8 are each measured on their own targeted measure in steps 2 and 4, so the judged run only has to confirm the combination. One arm plus a control saves a panel and Gemini credit before the trial ends on 2026-12-30. |

## Switches

Environment variables, read where the behaviour lives. Each default is today's behaviour; flipping a
default means the variant is kept (owner confirms first).

| Variable | Values (default first) | Read in |
|---|---|---|
| `LETTER_MATCH_VARIANT` | `control`, `explain`, `second_look` | `match_profile.py` |
| `LETTER_CHECK_VARIANT` | `control`, `strict` | `check_requirements.py` |
| `LETTER_CHECK_TIER` | `small`, `mid` | `check_requirements.py` (the tool's `tier`) |
| `LETTER_SHOULD_ADDRESS` | `0`, `1`, `supported` (the step 6 retry: supported rows only) | `guardrails.py` (`should_address` returns `[]` when off) |

- `letter_lab.py run`, `match-score` and `req-check` record all four in `run.json` settings.
  `checkpoint` copies them into the checkpoint's `settings`.
- An unknown value raises at the point of use, so a typo can't silently run the control.

## Steps

Order: **E1 → E8 → E3**. E3 relies on the checker (E8) to enforce the new tier, and on the row
statuses (E1) that decide which rows enter it. E1 and E8 need no writer and no judge.

### Step 0. Baseline (free)

- Record the full `python -m pytest` count on this branch before any change, in the Decision log.

### Step 1. E1 code and tooling (free)

**`match_profile.py` variants.** `control` is today's prompt, unchanged.

- **`explain`.** Add to the prompt: before choosing supported or partial, write in `note` the
  activity the ad asks for and the nearest activity in the profile, then decide:
  - the same activity is supported;
  - a neighbouring activity that would transfer (a different tool, a lower level) is partial;
  - only a shared topic is gap.
  - Before choosing gap, name the entry you checked that came closest.
  - Examples are invented, not taken from dev ads.
- **`second_look`.** After the normal call, collect the rows marked gap that are essential or
  important, headline or mention, and not not_for_letter. If there are none, make no call.
  - Otherwise make one mid-tier call (`task="match_second_look"`) listing only those rows and the
    profile, with the question: does any entry show this same activity, fully or with a different
    tool?
  - It may change a row from gap to **partial only**, never to supported. It must cite pointers,
    which go through the same `_validate` pointer checks.
  - Every change is listed in the tool's `corrections`.
  - It never runs again on a resumed run's re-match of only `unknown` rows.

**`letter_lab.py match-score --set v2 --split dev --label <tag>`.**

- Runs `match_profile` only, on the cached `analyze_job` rows, as `analyze` does today, with the
  variant from the environment.
- Joins each row's status to the answer key. Rows the key split (R1b) are reported apart, not
  joined.
- Prints per run:
  - **G**: key gaps marked backed;
  - **U**: key-backed rows marked gap;
  - **U_m**: U restricted to missable rows;
  - **S**: rows with the same status;
  - cost.
- `match-score --compare <tag> <tag> ...` prints arm means and the spread between an arm's two runs.
- Writes nothing outside gitignored `evals/work/v2/` and `evals/results/v2/`. Results are counts
  only, never ad text.

**Tests:**

- the scorer on a fake key and fake states (counts, split rows, missable filter);
- `explain` changes only the prompt;
- `second_look`:
  - makes no call when no row qualifies;
  - upgrades only to partial;
  - drops unresolvable pointers;
  - is skipped on an unknown-only re-match;
- an unknown variant raises.

### Step 2. E1 runs. **PAID**, about $1.30–2.00, no judge

- `control`, `explain` and `second_look`, each run twice. That is 6 runs × 17 `match_profile` calls,
  plus small second-look calls.
- **Pass, for an arm, averaged over its two runs.** Both of:
  - (U_m at least 2 below `control` **and** G no more than 1 above it) **or** (G at least 4 below
    `control` **and** U_m no more than 1 above it);
  - the gain is at least twice the gap between `control`'s two runs, and S is not below `control`'s.
- If both arms pass, take the cheaper.
- **If `control`'s own U_m is under 2:** the U-route can't pass. Report it, and decide on the
  G-route only.
- Checkpoint: `letter_lab.py checkpoint --measure --experiment E1 --value G=… --value U_m=… …
  --kept|--not-kept`.
- **Kept:** the winner becomes `LETTER_MATCH_VARIANT`'s default. The owner confirms first, because
  production letters change.

### Step 3. E8 code and tooling (free)

**`check_requirements.py` variants.** `control` is today's prompt and output.

- **`strict`:** a new system prompt in our own words covering:
  1. the letter names the requirement's skill, tool, activity or subject, or a plain synonym, and
     gives the candidate's evidence for it; inferring it doesn't count;
  2. every word that narrows the requirement (a named tool, a scope, a quality) is answered; a
     broader or neighbouring term doesn't count;
  3. a requirement asking for two things needs both;
  4. a hard skill must be named; a trait must be named or shown by an example;
  5. PARTIAL rows: the letter names what the ad asks for and states the related experience honestly
     against it; related work on its own isn't enough;
  6. a skill the profile only lists counts when it is presented as a skill ("skills in X"), not as
     experience;
  7. "if you have to argue that it is covered, it isn't".
- Invented examples only.
- `Coverage` gains `missing: str` (empty when addressed): what is absent, in a few words. It is
  filled in both variants, so the schema is one shape.
- **Issue lines** keep the prefix `"{id} not addressed: {text!r}"` for must-cover rows, with
  `" (missing: …)"` appended when `missing` is set. The reviser shows the whole line.

**`letter_lab.py req-check --runs <run>[,<run>...] --judges <tag>[,<tag>...] --label <tag>`.**

- Replays the checker on each run's **delivered letter** (its letter file) against the **answer
  key's missable rows** with their key status. This isolates the "addressed" test from row-set
  differences.
- It uses a fresh letter run in the eval DB, as `analyze` does, so usage rows are labelled.
- **Truth** is the judge's per-row Y/N from `evals/panels/<tag>/answers/`, after the quote check:
  - where a run has several judgings (c6), the majority;
  - the owner's labels on `dev-agent-v1`, reported beside it as a second view.
- **Measures**, overall and split into supported, partial and listing-only:
  - **false pass**: the checker says Y, the judge says N;
  - **false fail**: the checker says N, the judge says Y;
  - agreement;
  - cost.
- Inputs: c6 `dev-agent-v1`, c7 `dev-agent-think-med-g4a,dev-agent-think-med-g4b` and c8
  `…-g4ra,…-g4rb`, with their tags. That is 51 letters.

**Tests:**

- the scorer on fake data, including majority voting and the quote check;
- `missing` parses and appears in the issue line;
- issue lines still match `_UNCOVERED_RE`;
- a stub-LLM run of each variant;
- `LETTER_CHECK_TIER` routes to the right tier.

### Step 4. E8 runs. **PAID**, under $1.50 in all, no judge

- Arms: `control/small`, `strict/small` and `strict/mid`, each twice.
- **Pass, for an arm, in both of its runs:**
  - false passes at most half of `control`'s;
  - false fails at most 10% of the rows the judge counts as addressed (each one costs a revision in
    a real run);
  - the two runs agree on at least 90% of rows.
  - `strict/mid` also needs a cost increase of $0.02 a letter or less, at about 1.5 checks a letter.
- If both strict arms pass, take the cheaper.
- Checkpoint: `checkpoint --measure --experiment E8 …`.
- **Kept:** the winner becomes the default (owner confirms).

### Step 5. E3 code: the tier (free, off by default)

**`guardrails.py`:**

- `should_address(state)`: empty unless `LETTER_SHOULD_ADDRESS=1`. Otherwise it returns rows that:
  - have status supported or partial;
  - are not left out;
  - are not listing-only;
  - have importance `important` and role `mention`;
  - are not in `must_cover`.
- `may_use` leaves out `should_address` rows.
- `must_cover` is unchanged.
- `uncovered_count` counts only must-cover lines (by the `not addressed` prefix).
- New `should_uncovered_count`.
- `best_draft` key: (passed claims, −must misses, −should misses, passed style, version).
- The module docstring gains the tier.

**`check_requirements.py`:**

- Checks `required + should + optional` in one call.
- Should-address misses use a different prefix, `"{id} should be addressed: {text!r}"` (plus
  `missing`), so `_UNCOVERED_RE` does not count them as must-cover.
- 2 or more should-address misses go in `issues` (the check fails); exactly 1 goes in `warnings`.
- The result dict gains `should_address` (count) and `should_uncovered` (ids).

**Writer (`generate.py`):**

- A `SHOULD ADDRESS (with this evidence):` block in the LETTER PLAN, between MUST ADDRESS and MAY
  USE. It is omitted when empty, so with the switch off the prompt is byte-identical to today's.
- One rule added to `_WRITER_RULES` only when the switch is on, so prompt caching and the control
  are unchanged. The text:

  > SHOULD ADDRESS requirements are expected too. Name each in the ad's words or a close paraphrase
  > a hiring manager would recognise, with its evidence, in a clause or a short sentence inside the
  > paragraph whose theme it shares; group those that share a theme. PARTIAL ones name the ad's ask
  > and frame the related experience honestly. Make room by tightening elsewhere; never drop a MUST
  > ADDRESS requirement for one.

**Reviser (`revise.py`):**

- A `_HOW_TO_FIX` entry covers should-address misses: add them from their evidence, as a clause
  where possible.
- The claims fix's "before cutting, check whether the sentence addresses a MUST ADDRESS
  requirement" becomes "a MUST ADDRESS or SHOULD ADDRESS requirement" when the switch is on.
- So does the closing reminder.

**Orchestrator and registry text:**

- The `check_requirements` description says that 2 or more missing should-address rows fail the
  check.
- The agent's Goal line is unchanged.

**Reports and docs:**

- `letter_lab` drafts report: shows the tier, and should-address misses per draft.
- `docs/cover-letter-agent-explained.md` and `docs/ARCHITECTURE.md`: updated where they describe
  the buckets.

**Tests:**

- `should_address` on and off; `may_use` excludes its rows;
- `must_cover` output pinned on a fixed fake state;
- `grading_panel._flags` pinned on a fake key;
- the writer context with the switch off is identical to today's (golden string from a fake state),
  and on shows the block and the rule;
- the checker with 0, 1 and 2 should-address misses (stub): pass, warning, fail;
- `uncovered_count` and `should_uncovered_count`;
- `best_draft` ordering;
- the reviser's task block names the tier;
- `agent` and `workflow` run end to end with the stub, with the switch on and off.

### Step 6. E3 judged run. **PAID**, about $7.80 Gemini plus two judge panels (subscription)

- **Same day, two arms**, each `letter_lab.py run --set v2 --split dev` (halves in parallel are
  fine; the checkpoint joins them):
  - **E3 arm:** the E1 and E8 winners (or `control` where one wasn't kept) and
    `LETTER_SHOULD_ADDRESS=1`;
  - **control arm:** `LETTER_MATCH_VARIANT=control`, `LETTER_CHECK_VARIANT=control`,
    `LETTER_CHECK_TIER=small`, `LETTER_SHOULD_ADDRESS=0`, with c7's thinking levels.
- Judge both: `grading_panel.py v2-run <tag> --judge v1`, with `JUDGE_CLAUDE_BIN` pinned, A + B.
- Read the free code measures first: words, the code gates, stock hits, the checker's tier results.
- **Pass, all of** (fixed now, the E3 arm against the same-day control):
  1. Missed-row instances per letter at most **half** the control's; at least 6 ads better and at
     most 2 worse (c7 → c8 had 2 worse by chance).
  2. Points: the E3 arm is not below the control by more than gate v1 line 2's threshold.
  3. Untrue instances at most the control's plus 2; weak examples plus mix-ups at most the control's
     plus 3.
  4. No letter over 340 words; cost per letter at most the control's plus $0.03.
- **Fail:**
  - only guard 3 or 4 failed: one retry of the E3 arm with the tier narrowed to supported rows (a
    new go-ahead; `should_address` gains a `LETTER_SHOULD_ADDRESS=supported` value for it);
  - guard 1 failed but the checker passed the tier's rows that the judge missed: back to E8;
  - otherwise the tier stays off.
- Checkpoints:
  - the control: `--experiment E3 --note "same-day control" --not-kept`;
  - the arm, with the control as its comparison:

    ```
    letter_lab.py checkpoint --set v2 <run> --judge <tag> --experiment E3 --kept|--not-kept --gate v1
    ```

  - then `compare --set v2 <control cN> <arm cN> --gate v1`, `compare --set v2 c7 <arm cN> --gate v1`
    and `history --set v2`.
- **Kept:** `LETTER_SHOULD_ADDRESS` defaults to `1` (owner confirms). Then the manual checks below.

### Step 7. Wrap-up (free)

- Decision log complete.
- `PROGRESS.md` entry.
- CLAUDE.md Now updated, with any rule that must outlive the task moved into the permanent sections
  (for example the tier's definition next to the letter-engine notes).
- agent-optimisation-plan §7: E1, E3 and E8 marked with their outcome and a pointer here.
- Anything deferred goes in `future_work/`.

## Done when

- [x] Decisions D1–D6 settled (2026-12-03, delegated by the owner).
- [x] Baseline pytest count recorded before any code (step 0): 2447 passed.
- [x] E1: variants and `match-score` built and tested; runs done with go-ahead; measure checkpoint
      written; kept or not, with the reason. (c9, not kept; `second_look` runs skipped with the
      owner's OK, see the Decision log.)
- [x] E8: variants and `req-check` built and tested; runs done with go-ahead; measure checkpoint
      written; kept or not, with the reason. (c10, not kept; strict/mid run 2 skipped by the cost
      guard, see the Decision log.)
- [x] E3: tier built and tested; same-day judged runs done with go-ahead; checkpoints with
      `--gate v1`; `compare` and `history` regenerated; kept or not, with the reason. (c11 control,
      c12 tier fail on guard 3, c13 supported-rows retry fail on guards 1 and 3: not kept, the
      switch stays off; see the Decision log.)
- [x] With every switch at its default, production behaviour is unchanged, pinned by tests (the
      golden writer context, `must_cover`, `_flags`). (`tests/test_should_address.py`, step 5.)
- [x] Both engines (`agent`, `workflow`) pass their tests with the switches on and off. (Stub-LLM
      end-to-end runs in `tests/test_should_address.py`, every switch off and every one on.)
- [x] The ENTIRE `python -m pytest` suite passes, plus `python scripts/js_globals.py --check`.
      (2561 passed at the end, 2026-12-04; js_globals OK.)
- [x] New tests for every function, variant and tool listed in steps 1, 3 and 5.
- [x] No existing test weakened: none deleted, skipped, xfailed or loosened. Every changed test is
      listed in the Decision log with its reason. (One: `test_allowlist_is_pinned` gained
      `"switches"`, step 1; the only removed test line since f2f1ecd.)
- [x] No private data in any commit (`git diff --cached` checked; hooks pass). (Judge issue quotes
      and ad text stayed in gitignored folders; only counts, row ids and ad keys were committed.)
- [x] Step 7 docs done.

## Manual checks to do at the end

- [ ] ~~TEST env (`run_api.py test`, `LETTER_SHOULD_ADDRESS=1`): Write a letter for one job with an
      important mention. The run's steps view shows the tier in `check_requirements`' result, and
      the letter reads naturally.~~ Not needed (2026-12-04): E3 was not kept, so the tier stays off
      and no user sees it; the stub-LLM end-to-end tests cover its code. Re-add it if the tier is
      ever switched on.
- [ ] Only if E3 is kept (it wasn't: not needed): REAL env, one Rewrite on a real match with important mentions. Read it
      for squeezed or stock lines. Costs one letter, about 25¢.

## Decision log

- **2026-12-03. Plan drafted (v0.1).**
  - Free analysis of c6, c7 and c8: 49 of 58 judge-missed rows were MAY USE rows, 45 of them
    important mentions.
  - The tier would add 53 rows over 17 ads: 26 supported, 23 partial, 4 listing-only.
  - Found the scorer depends on `guardrails.must_cover` (`grading_panel._flags`), hence the
    constraint.
  - No code changed.
- **2026-12-03. v1.0: decisions settled.**
  - The owner delegated D1–D6 (D5 was already settled by the same-day-control rule).
  - Because the same-day control needs the old behaviour from the same code, every change sits
    behind an environment switch, unlike E4, whose arms were edited straight into the prompts.
  - Issue-line prefixes were fixed so `_UNCOVERED_RE` and `uncovered_count` keep counting must-cover
    rows only.
- **2026-12-03. Step 0: baseline.** Full `python -m pytest` on f2f1ecd (plan committed, no code
  changed): **2447 passed**, 0 failed, 0 skipped.
- **2026-12-03. Step 1: E1 code and tooling (free).**
  - `app/llm/letter/switches.py`: the four switches, their allowed values (default first),
    `value()` raises `SwitchError` on an unknown value, `current()` for run records.
  - `match_profile.py`: `control` sends `_SYSTEM_PROMPT` unchanged; `explain` appends
    `_EXPLAIN_BLOCK` (invented examples only); `second_look` makes one mid call
    (`task="match_second_look"`) after `_validate`. Pointer cleaning moved into `_clean_pointers`,
    shared by both passes (same behaviour; the existing tests pass unchanged).
  - Second-look details the plan left open: it asks rows that are gap, essential or important,
    headline or mention, **and have no `user_decision` yet**; it runs before `apply_remembered`, so
    an upgraded row is no longer a remembered-"No" gap; its schema accepts `supported`, which code
    caps to partial (logged as "capped: never supported"), so a stray answer can't fail the tool;
    `pending_gaps` is recomputed after it.
  - `letter_lab.py run` (and `match-score`) save `switches` in run.json; a resumed run marks a
    changed switch `old+new`, like `thinking`. `eval_checkpoints`: `switches` joins
    `SETTINGS_KEYS`, `HALF_FIELDS`, `settings_diff` and the report's settings table (only for runs
    that saved them; older runs show *unknown*).
  - `letter_lab.py match-score` with the scorer in `scripts/eval_match_score.py`. Choices the plan
    left open: the key's **not_for_letter rows are left out** of G, U and S (eligibility is judged
    from profile facts, not evidence); a split row's base id (R1 when R1b exists) is left out with
    it; `--split test` is refused. Counts and row ids go to `evals/results/v2/match-score/<tag>.json`;
    the tool's notes to the gitignored `evals/work/v2/runs/match-score-<tag>/rows.json`. `--compare`
    prints arm means, spreads and the step-2 pass rule per arm.
  - Stub smoke test on one dev ad (`second_look`, no spend): `analyze_job` came from the cache, rows
    joined, the second look asked only missable gap rows. Outputs deleted.
  - **Changed test:** `test_eval_checkpoints.py::test_allowlist_is_pinned` gains `"switches"` in
    the pinned `SETTINGS_KEYS` tuple. The test exists so a new field is added on purpose with it; the
    rest of it is unchanged.
  - New tests: 7 in `test_letter_tools.py` (variants), 5 in `test_eval_checkpoints.py` (switch
    recording, halves, diff, report), 16 in `test_eval_match_score.py` (scorer, pass rule, command
    guards and `--compare`). Full suite **2475 passed**; `js_globals --check` OK.
- **2026-12-03. Step 2: E1 runs (paid, owner's go-ahead).** `match-score --split dev`, 2 runs per arm,
  run in parallel pairs. Spend **$1.03** (4 runs).

  | Arm | G | U | U_m | S (of 183) | Cost/run |
  |---|---|---|---|---|---|
  | control (e1-control-1, -2) | 14.5 ± 1 | 2.5 ± 3 | 1.0 ± 2 | 155.5 ± 9 | $0.227 |
  | explain (e1-explain-1, -2) | 14.5 ± 1 | 2.5 ± 1 | 1.5 ± 1 | 156.0 ± 2 | $0.289 |

  - control's U_m is 1.0 (< 2), so the U-route is closed and E1 is decided on the G-route only.
  - **explain fails:** G gain 0 (needs ≥ 4, and ≥ 2 × control's spread of 1); +27% cost.
  - **second_look not run** (owner agreed): it only moves gap -> partial, so it can only raise G
    and cannot pass the G-route. Saved about $0.55.
  - Free look at the rows: wrong gaps are rare today (2 distinct rows over 4 runs, about 1 a run;
    c8's 3 did not reproduce). G is stable: 9 rows are G in all 4 runs, almost all marked partial.
    Neither prompt moves them; whether the tool over-credits or the key is strict on them is a
    separate question (future_work at step 7).
  - **Verdict: not kept** (checkpoint **c9**, `--verdict fail`). `LETTER_MATCH_VARIANT` stays
    `control`; the E3 run uses `control`. The variants stay in the code behind the switch.
  - Fix on the way: `match-score --compare` crashed printing `≥` on a cp1252 console; it now
    switches stdout to UTF-8 like the other reports (17885a4).
- **2026-12-03. Step 3: E8 code and tooling (free).**
  - `check_requirements.py`: `LETTER_CHECK_VARIANT` (control / strict) and `LETTER_CHECK_TIER`
    (small / mid) are read at the start of the tool, so a typo fails before any call. The `tier`
    argument is now `None` by default (= the switch); a caller's explicit tier still wins.
  - `strict` prompt: the plan's 7 rules in our own words. Its examples are invented and were checked
    against the 17 dev ads (counts only): none of AutoCAD, TIG welding, staff rostering, kitchens,
    forklift, Xero / MYOB, Salesforce or stock control appears in one. (A first draft used PostgreSQL,
    Excel and Python, which do appear in dev ads; replaced.) In `strict` a listing-only row is marked
    `(LISTED)` beside `(PARTIAL)`, so rule 6 can apply; `control`'s user message is unchanged.
  - **`missing`: one change from the plan's wording.** The plan says `missing` is "filled in both
    variants" and also that `control` is "today's prompt and output"; the owner's rule is that every
    switch defaults to today's behaviour, and production runs `control`. So `Coverage.missing` is in
    the one schema shape (optional, default empty), `strict` asks for it, and **`control`'s prompt is
    byte-identical to today's** (pinned by a test). The issue line appends `" (missing: …)"` whenever
    it is set, in either variant. Asking `control` for it too is a default change, for the owner to
    decide (raised at the step-4 stop).
  - Issue lines keep the prefix `"{id} not addressed: {text!r}"` (`issue_line`); a test checks
    `letter_lab._UNCOVERED_RE`, `_uncovered_ids` and `guardrails.uncovered_count` still read them.
  - `letter_lab.py req-check --runs … --judges … --label …`, scorer in `scripts/eval_req_check.py`.
    Choices the plan left open:
    - **Truth = votes.** Every grader answer (A and B) of every judging tag is one vote, after the
      quote check (`grading_panel._answers`); the majority wins. A tie is **split**: counted on its
      own and left out of false pass / false fail (c7 and c8 have 2 votes a letter, c6 has 6).
    - **Stale judgings left out:** a judging whose packet holds an older answer key than today's is
      skipped (`key_block(packet) != _checklist_block(ref)`). This drops c6's 18 rep-1..3 judgings
      of the 6 re-keyed ads; their key2-rep judgings count. No letter is left without a judging.
    - **Owner's view:** `points-labels-dev-agent-v1.json` (missed_row labels = N, other missable rows
      Y), only on dev-agent-v1 letters whose every judging was under today's key (11 letters): the
      labels predate key v2.
    - Rows: each key's missable rows only, with the key's status; the state holds just those rows,
      so the checker sees nothing else. Category: listing-only (`guardrails.listing_only`), else the
      key status.
    - Each letter is one `eval-req-check` letter run in the eval DB (usage rows labelled). Results
      (counts, row ids, Y / N) go to `evals/results/v2/req-check/<tag>.json`; issue lines (ad text)
      to the gitignored `evals/work/v2/runs/req-check-<tag>/rows.json`. Dev letters only: a test-split
      key is refused. `--compare` prints each run and the step-4 pass rule per arm.
  - Free dry run of the inputs (no model): the 10 judging tags give **51 letters, 336 rows**
    (168 supported, 156 partial, 12 listing-only); the judge says Y on 279, N on 50, split on 7.
  - No existing test changed. New tests: 10 in `test_letter_draft_tools.py` (default prompt / tier /
    marks, strict prompt and LISTED, tier routing, unknown values fail before a call, `missing` in
    the issue line, a stub-provider run of control/small, strict/small and strict/mid) and 28 in
    `test_eval_req_check.py` (categories, majority, the quote check flipping a vote, stale judgings,
    owner view, checker answers, counts, the pass rule, the issue-line pattern, command guards and
    `--compare`). Full suite **2513 passed** (`.venv` Python: the system one lacks `httpx2`, which
    `test_grading_panel_v2.py` imports).
- **2026-12-03. Step 4: E8 runs (paid, owner's go-ahead).** `req-check --set v2` on the 51 judged
  dev letters (10 judging tags of c6, c7, c8), 336 missable rows, judge Y 279 / N 50 / split 7.
  5 of the 6 planned runs; spend **$1.02** (cap $1.50). Results in `evals/results/v2/req-check/e8-*.json`;
  `req-check --set v2 --compare e8-control-small-1 e8-control-small-2 e8-strict-small-1
  e8-strict-small-2 e8-strict-mid-1` reprints them with the pass rule.

  | Run | False pass (≤ 9.25) | False fail (≤ 27.9) | Agrees with judge | $/letter (one check) |
  |---|---|---|---|---|
  | control/small 1 | 19 | 10 | 91.2% | $0.0009 |
  | control/small 2 | 18 | 13 | 90.6% | $0.0009 |
  | strict/small 1 | 8 | **41** | 85.1% | $0.0011 |
  | strict/small 2 | **10** | **41** | 84.5% | $0.0010 |
  | strict/mid 1 | 1 | **151** | 53.8% | $0.0161 |

  - Run-to-run agreement (needs ≥ 90%): control 92.9% (for reference), strict/small **87.5%**,
    strict/mid n/a.
  - **strict/small fails** three ways: false fails (41 in both runs; 28 of them partial rows, 12
    supported), run 2's false passes (10 > 9.25) and run agreement (87.5%). It halves false passes
    but triples to quadruples false fails.
  - **strict/mid fails** on false fails (151: it rejects 77 supported and 68 partial rows the judge
    accepts, about half of all rows, so nearly every real letter would get a needless revision)
    and on cost (+$0.0229 a letter at 1.5 checks, over $0.02). Its run 1 cost $0.82, past the
    $0.65 guard in the run plan, so **run 2 was not started**: the arm had already failed and a
    second run could not change that.
  - Not a quote-matching artefact: no run had an unverified quote. All 71 of strict/mid's
    must-cover misses came with a `missing` reason, so its rejections are real strictness.
  - Owner's labels (11 dev-agent-v1 letters, 74 rows) agree: false pass / false fail control 7/4
    and 5/6, strict/small 4/8 and 3/13, strict/mid 1/42.
  - **Why the checker is not the lever (free split of the same rows by `must_cover`):** of the 50
    judge-N rows, only **3 are must-cover** rows (177 of the 336), the rows the checker blocks on, and
    control falsely passes **2** of them in each run. The other **47 are optional (`may_use`)
    rows**, which never block whatever the checker says. So even a perfect checker would save about
    2 judge-missed rows a run, while strict/small adds 23–24 needless must-cover revisions (strict/mid
    66). The missed rows come from what the writer is asked to cover, not from the check: that is
    E3's target, which goes ahead unchanged.
  - Where strictness goes wrong: mostly partial rows, where honest "related experience" framing is
    hard to tell from "related work, not linked to the ask". A future idea, if ever: strict on
    supported rows only. Noted for future_work at step 7, not tried here.
  - **Verdict: not kept** (checkpoint **c10**, measure, `--verdict fail`; `history.md`
    regenerated). `LETTER_CHECK_VARIANT` stays `control`, `LETTER_CHECK_TIER` stays `small`; the
    `strict` prompt and the tier switch stay in the code behind the switches. The E3 run uses
    control/small.
  - The `missing` question from step 3 is moot: `control` stays byte-identical to today's prompt
    and never asks for `missing`, so production is unchanged.
- **2026-12-03. Step 5: E3 code, the SHOULD ADDRESS tier (free, off by default).**
  - `guardrails.py`: `should_address(state)` (empty unless `LETTER_SHOULD_ADDRESS=1`): supported or
    partial, not left out, not listing-only, `important` + `mention`, not must-cover. `may_use` leaves
    its rows out; `must_cover` unchanged. Issue prefixes: must-cover `"{id} not addressed: "`,
    should-address `"{id} should be addressed: "` (`SHOULD_ISSUE_RE`); neither matches the other's
    pattern. `uncovered_count` counts every requirements issue that is **not** a should line (so an old or
    hand-made issue line still counts as must-cover, as before). New `should_uncovered_count` (issues +
    warnings; 0 while the switch is off). `best_draft` key: (claims, −must, −should, style, version).
  - `check_requirements.py`: must + should + may rows in one call; should misses go through
    `should_line` (with `missing` when set); 2 or more → `issues` (fails), exactly 1 → `warnings`
    (`SHOULD_BLOCK_AT = 2`, D1). **One refinement of the plan:** the result dict gains `should_address` /
    `should_uncovered` **only while the switch is on**. The orchestrator reads each tool's result JSON
    (`agent._brief`), so adding keys while off would change what the control agent sees.
  - Writer (`generate.py`): a `SHOULD ADDRESS (with this evidence):` block between MUST ADDRESS and MAY
    USE, omitted when empty. The plan's rule text (`_SHOULD_RULE`) goes in right after the MUST/MAY
    paragraph ("…MAY USE items only where they fit naturally.") via `writer_rules()`, only while on.
  - Reviser (`revise.py`): while on, the requirements fix reads "a MUST ADDRESS or SHOULD ADDRESS
    requirement the letter misses …, as a clause in the paragraph whose theme it shares where you can";
    the claims fix's "before cutting" check and the closing reminder name both tiers. A single should
    miss reaches the reviser only as a "fix only if easy" warning line, like every other warning.
  - Registry: `check_requirements`' description says 2+ should-address misses fail (only while on).
    The agent's Goal line is unchanged.
  - `letter_lab.py loop-report`: a header line says whether the tier was on (from run.json's switches);
    each draft lists `should-miss` ids (`_should_ids`, from issues and warnings).
  - Docs: `cover-letter-agent-explained.md` (bucket table, checker, best draft) and `ARCHITECTURE.md`
    (checker row, `conclude`, glossary) describe the tier as an experiment, off by default.
  - **Switch off = today, checked two ways.** (1) A golden script ran in a worktree of 2e0fe58 (the
    code before the tier) and in the working tree with the switch off, on one fake state: the writer
    context, writer rules, checker prompt, reviser task block and every tool description were
    byte-identical. (2) Those outputs are pinned in `tests/test_should_address.py` (the context as a
    literal, the rest as sha256).
  - New tests (`tests/test_should_address.py`, 42): the tier on/off, `may_use`, `must_cover` /
    `do_not_claim` / eligibility the same on and off, `grading_panel._flags` pinned on a fake key, an
    unknown value raising, the two counts, `best_draft`'s order, the goldens, the writer block and
    rule, the reviser's task block, the registry text, the checker with 0 / 1 / 2 should misses (pass,
    warning, fail) and with a must + should miss, the prefixes against `_UNCOVERED_RE`, letter_lab's
    `_should_ids`, and **both engines end to end on the stub LLM**: switch off (clean on draft 1),
    on with 1 miss (clean, warning), on with 2 misses (revises to the draft cap, flagged), and every
    E1 / E8 / E3 switch away from its default at once. No existing test changed. Full suite **2555
    passed** (2513 + 42); `js_globals.py --check` OK.
- **2026-12-04. Step 6: E3 judged run (paid; the owner's go-ahead of 2026-12-03 for steps 6+).**
  - **Runs** (commit 45777dd, engine agent, c7's thinking medium / medium / low, E1 and E8 switches at
    `control` / `small` since neither was kept): control `dev-agent-e3-ctrl-a` + `-b`
    (`LETTER_SHOULD_ADDRESS=0`) and tier arm `dev-agent-e3-tier-a` + `-b` (`=1`); each half's two arms ran
    side by side, 34 letters, 0 errors. Half a was cut by a laptop shutdown (control 4 of 9 done, tier 3 of
    9) and resumed with `--resume` the next morning; both arms were cut and resumed together, so the
    pairing holds apart from one control letter (`seek-95085104`) written the evening before.
  - **Judged together** at the owner's request: all four halves (`e3-ctrl-a-1`, `e3-ctrl-b-1`,
    `e3-tier-a-1`, `e3-tier-b-1`) started at the same time, judge v1 (pinned CLI 2.1.317), A + B,
    `v2-check` clean, merged `--estimator ab-mean`.
  - **Checkpoints:** **c11** = the same-day control (`--not-kept`, no verdict; below F1, one serious
    untrue claim, and F10, 16 letters with no personal reason, as today's settings, recorded as is).
    **c12** = the tier arm, `--verdict fail --not-kept`. `compare c11 c12`, `compare c7 c12` (both
    `--gate v1`) and `history` written.
  - **Pass rule (c12 against c11):**

    | Guard | Control c11 | Tier arm c12 | Limit | Result |
    |---|---|---|---|---|
    | 1. Missed-row instances / letter | 0.82 | **0.26** | ≤ 0.41, ≥ 6 ads better, ≤ 2 worse | **pass** (7 better, 2 worse) |
    | 2. Points, mean d | 7.97 | 7.89 | d ≥ −0.25 | **pass** (−0.08, within noise) |
    | 3a. Untrue instances | 3 | 2 | ≤ control + 2 | **pass** |
    | 3b. Weak examples + mix-ups | 4 + 4.5 = 8.5 | 13 + 9 = **22** | ≤ control + 3 = 11.5 | **FAIL** |
    | 4. Words / cost | 0 over 340; $0.1856 | 0 over 340; $0.2135 | none over 340; ≤ +$0.03 | **pass** (+$0.0278) |

  - **What the tier did:** it cut missed rows by two thirds (beyond noise, T 0.36), but the rows it
    pulled in were written thinly: weak examples rose 0.24 → 0.76 a letter and mix-ups 0.26 → 0.53
    (both beyond noise). The two roughly cancel in points (−0.08), so the tier traded one problem for
    another. Free per-ad count (weak + mix-up, arm − control): +1.5 a letter on the 5 ads with 2 or
    more partial tier rows, +0.7 on the other 12. So partial rows are the larger part, but
    supported-only ads rose too.
  - Also seen: F9 (weak examples) sits at its floor in c12 (13 of ≤ 13; high 6 of ≤ 6), and gate line 7
    (weak example vs c6) is CHECK; cost line 10 WARN (+$0.033 vs c7 + c8). Gemini spend for the four
    runs **$9.55** (control $4.41, tier arm $5.14), plus the part of one letter lost per arm at the
    shutdown.
  - **Tool fix on the way (`scripts/eval_checkpoints.py`):** the checkpoint privacy guard refused c12
    because a letter missed row `R1b`. Answer key v2 splits one row of `seek-94932262` as R1 + R1b, and
    the guard's row pattern was `R\d{1,3}`; no earlier letter had missed a split row. The pattern is now
    `R\d{1,3}[a-z]?` (as `_CHECK_ID` already was) and `_row_num` sorts R1b right after R1. Still a
    plain id, so the guard's purpose is unchanged. New test
    `test_privacy_guard_accepts_a_split_row_id_and_sorts_it_after_its_base`; no test changed. Nothing
    frozen (judge, standard, `letter_points.py`, keys, gate) was touched.
  - **Verdict: fail, guard 3 only.** Per the plan: one retry of the E3 arm with the tier narrowed to
    supported rows (`LETTER_SHOULD_ADDRESS=supported`), which needs a new go-ahead.
  - **Retry code (free, 2026-12-04):** `LETTER_SHOULD_ADDRESS` gains `supported`: the same tier, writer
    rule, checker rule (2+ missing fail) and reviser text, but only rows the profile **fully** supports
    join it; partial important mentions go back to MAY USE. Nothing else changes, so the retry tests
    the one thing the per-ad count pointed at. `letter_lab loop-report` labels the three values. New
    tests (5): the tier and `may_use` under `supported`, the writer and checker, both engines end to end,
    the report label. No test changed.
- **2026-12-04. Step 6 retry: E3 with the tier narrowed to supported rows (paid; the owner's new
  go-ahead of 2026-12-04).**
  - **Runs** (commit eafd76e, the same settings as c12 except `LETTER_SHOULD_ADDRESS=supported`, saved
    in each `run.json`): `dev-agent-e3-sup-a` + `-b`, 17 letters, 0 errors, written the same day as
    the c11 control. Both halves were judged together (`e3-sup-a-1`, `e3-sup-b-1`): judge v1 (pinned
    CLI 2.1.317), A + B, `v2-check` clean, `--estimator ab-mean`. Gemini spend **$3.36**.
  - **Checkpoint c13** (`--verdict fail --not-kept`, the same rule as c12); `compare c11 c13`,
    `compare c7 c13` (both `--gate v1`) and `history` (14 checkpoints) written. c13 meets every gate v1
    floor.
  - **Pass rule (c13 against c11):**

    | Guard | Control c11 | Retry c13 | Limit | Result |
    |---|---|---|---|---|
    | 1. Missed-row instances / letter | 0.82 | 0.62 | ≤ 0.41, ≥ 6 ads better, ≤ 2 worse | **FAIL** (6 better, 2 worse, but not halved) |
    | 2. Points, mean d | 7.97 | 7.77 | d ≥ −0.25 | **pass** (−0.20, within noise) |
    | 3a. Untrue instances | 3 | 4 | ≤ control + 2 | **pass** |
    | 3b. Weak examples + mix-ups | 4 + 4.5 = 8.5 | 11 + 8.5 = **19.5** | ≤ control + 3 = 11.5 | **FAIL** |
    | 4. Words / cost | 0 over 340; $0.1856 | 0 over 340; $0.1977 | none over 340; ≤ +$0.03 | **pass** (+$0.0121) |

  - **What narrowing did:** the tier carried 1.71 rows a letter (52 → 29 rows over 17 ads, from the
    saved states; c12 had 3.06). Judge-missed rows by answer-key type (free count from the
    checkpoints' `missed_row_ids`, the union of graders A and B):

    | Row type | c11 control | c12 tier (1) | c13 tier (supported) |
    |---|---|---|---|
    | must-cover | 1 | 1 | 1 |
    | important mention, supported (in both tiers) | 7 | 1 | 1 |
    | important mention, partial (in the `1` tier only) | 8 | 2 | 9 |
    | listing-only | 0 | 1 | 0 |

    So the tier fixes supported rows either way (7 → 1). Narrowing gave back the partial-row gain
    (2 → 9 missed), which is why guard 1 fails. But weak examples + mix-ups hardly fell (22 → 19.5;
    weak 0.24 → 0.65 a letter and mix-ups 0.26 → 0.50, both beyond noise). The thin writing is not
    mainly the partial rows: asking the writer to cover more rows at all makes it squeeze them in.
  - **The "back to E8" branch does not apply:** the judge missed only 1 supported tier row in c13,
    so the checker is not passing the tier's rows that the judge then misses. The misses are rows
    outside the tier.
  - **Verdict: fail (guards 1 and 3). The plan's one retry is spent, so E3 is not kept and
    `LETTER_SHOULD_ADDRESS` stays `0`** (no default changed). The switch and its code stay in place,
    off by default and pinned by tests, for any later attempt (future_work, step 7).
- **2026-12-04. Step 7: wrap-up (free).**
  - `PROGRESS.md` entry; CLAUDE.md Now updated (the task's lines replaced by a done line). The
    experiment-switch rule moved into CLAUDE.md's permanent LLM-layer section: switches default to
    production behaviour, a letter-changing experiment goes behind one so its same-day control runs
    on the same code, and a default change needs the owner's OK.
  - docs/agent-optimisation-plan.md §7: E1 and E3 marked not kept, an E8 row added; its Decision log
    points here.
  - future_work/ (indexed): `should-address-tier-thin-writing.md` (E3's results and untested ideas:
    pair the tier with E5's example rules, a short skills-clause cover, a capped tier),
    `checker-strict-on-supported-rows.md` (E8's idea, with why it is low value now: 47 of 50 judge
    misses are optional rows), `match-profile-stable-gap-rows.md` (E1's 9 stable G rows: tool
    over-crediting or a strict key, the owner's row-by-row call).
  - Manual checks: the TEST-env tier check is struck through as not needed (E3 not kept; the tier is
    off and covered by stub-LLM tests); the REAL-env check was only for a kept E3.
  - Final full suite **2561 passed** (baseline 2447); `js_globals.py --check` OK. No existing test
    weakened (one pinned tuple gained `"switches"`, step 1). Total Gemini spend for the task:
    **$14.96** (E1 $1.03, E8 $1.02, E3 $12.91); judging on the subscription.
