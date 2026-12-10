# Flex PayGo for background letters — plan

Branch `flex-paygo` (from main at bff0cd5, 2026-12-09). Experiment E2 of
docs/agent-optimisation-plan.md (§9.2), widened to a judged dev run at the owner's request.

## Goal

Let background cover letters run on Gemini's Flex PayGo tier: the same models and prompts at
half price, but slower. Make it a user setting in ⚙ Settings, so the user can choose cheap
letters or letters as fast as today. Then measure it on the dev split: cost, time, how often
Flex actually serves the call, and (judged by the owner with judge v1) that quality holds.

Why now: the Gemini trial ends 2026-12-30 and Flash prices double on 2027-01-01. After that,
every letter is paid for. Flex is the largest single cost lever in the plan (about -50%), and
it changes no prompt.

## Context (checked against the code, 2026-12-09)

**Where the money and time go now** (workflow, c22 runs `dev-wf-a/-b` plus the 2026-12-09
cost check `dev-wfc-a/-b`, 34 letters, `letter_lab.py cost-report`): $0.144 and 162 s a letter.

| Step | Tier, model | $ / letter | s / letter |
|---|---|---|---|
| generate_letter | strong, 3.1 Pro preview | 0.069 | 45 |
| revise_letter (0.53 a letter) | strong | 0.036 | 25 |
| check_claims (1.5 calls) | mid, 3.8 Flash | 0.026 | 56 |
| match_profile | mid | 0.012 | 32 |
| check_requirements | small, 3.1 Flash-Lite | 0.002 | 4 |

**Flex PayGo, from Google's page** (docs.cloud.google.com/vertex-ai/generative-ai/docs/flex-paygo,
"last updated 2026-12-09", read through a summary, not verbatim):
- 50% off Standard PayGo. Preview (pre-GA terms).
- Supported on the `global` endpoint only, for these models among others: gemini-3.1-pro-preview,
  gemini-3.8-flash, gemini-3.1-flash-lite (all three of the app's tiers). Gemini 4 models are
  **not** supported on Vertex (a forum report says the call returns 400).
- Flex only: send two headers, `X-Vertex-AI-LLM-Request-Type: shared` and
  `X-Vertex-AI-LLM-Shared-Request-Type: flex`. Sending only the second uses Provisioned
  Throughput first (the app has none).
- "Longer expected latency than Standard PayGo". The maximum request timeout is 30 minutes.
  The page does not say which error comes back when Flex capacity runs out.
- The response's `usage_metadata.traffic_type` says which tier served the call:
  `ON_DEMAND_FLEX` for Flex, `ON_DEMAND` for standard.
- The page says nothing about whether trial credits cover Flex.

**The installed SDK** (`google-genai` 2.8.0, checked): `GenerateContentConfig.http_options`
takes per-call `headers` and `timeout` (ms), and `usage_metadata.traffic_type` exists with
`ON_DEMAND_FLEX`. So Flex can be switched on per call, with no second client.

**The code today:**
- All Gemini calls go through `_generate_gemini` in app/llm/client.py. It uses one cached
  `genai.Client` on `GOOGLE_CLOUD_LOCATION` (default `global`), with no request timeout. It
  retries 429s and transient 5xx (3 retries, backoff up to 70 s; over 300 s is
  `DailyQuotaError`).
- `_record_usage` writes one `llm_usage` row a call. `cost_usd` comes from
  `estimate_cost_usd(model, usage)` at `PRICES`. Nothing records which tier served a call.
- Letters start in two places in app/llm/letter/production.py:
  - `run_work` is background work from the idle loop (pipeline, resume, one-shot).
  - `generate_for` runs when the user clicks Rewrite or Write a letter (worker.py:138).
  Both run on `worker._bg_executor`, one letter at a time.
- Letter preferences live in app/preferences.py (`letter_settings`). ⚙ Settings toggles are in
  extension/sidebar_personalise.js (for example `availability_checks_enabled`) and are saved
  through `PreferencesUpdate` in app/api/profile.py.
- Eval runs: `letter_lab.py run` saves `_run_settings()` (models, thinking, commit) in run.json.
  A checkpoint has `cost_usd` (the logged `cost_usd`) and `cost_today` (recomputed from tokens at
  today's `PRICES`, in scripts/eval_checkpoints.py `cost_at`). `cost_today` knows nothing about
  a discount.

## Decisions (mine, made autonomously; the owner can change any of them)

1. **What uses Flex:** every Gemini call made inside a **background** letter. That covers
   analyze_job, match_profile, generate, revise, the checks, side outputs and one-shot letters.
   Scoring (quick screen, extract, match) stays on standard: it is cheap (small tier), and new
   jobs should be scored fast.
2. **The setting:** a new preference `letter_flex_enabled` (bool), shown in ⚙ Settings as
   "Cheaper background letters (half price, slower)". It defaults to **off** until the
   experiment's verdict. Turning it on by default is decided after the result (OPEN, step 8).
3. **Clicked letters are always standard.** Rewrite and Write a letter (`generate_for`) never
   use Flex, because the user is waiting. Background letters follow the setting.
4. **How it is switched on:** a context in client.py (`with client.flex_calls():`, held in a
   `contextvars.ContextVar`, so it stays on its own thread). `production.run_work` enters it
   when the setting is on. Tool code does not change. Inside the context, `_generate_gemini`
   adds the two Flex headers and a timeout to the call's `http_options`. It does so only when
   the provider is Gemini on Vertex, the location is `global`, and the model is on a Flex list
   in client.py (the three tier models above). Otherwise the call goes standard and logs why,
   once.
5. **When Flex can't serve:** a Flex call gets a 10-minute timeout (30 minutes, Google's maximum,
   since the owner's change of 2026-12-09 below). On a 429, a 5xx or a
   timeout, it is **retried once on standard** at once, with no backoff and no Flex retry
   loop, so a letter never stalls on Flex capacity. Every fallback is logged as a WARNING and
   recorded (decision 6). How often it happens is one of the experiment's results.
6. **Honest cost:** a new nullable column `llm_usage.service_tier` (`standard` / `flex`), set
   from the response's `traffic_type` (what Google says served the call, not what was asked).
   A Flex-served call is costed at `PRICES × FLEX_DISCOUNT` (0.5, one constant in client.py).
   The budget guard reads `cost_usd`, so it is right automatically. This needs an Alembic
   migration and a line in docs/database-schema.md. No FK, and old rows stay NULL (= standard).
7. **Eval harness:** `letter_lab.py run --flex` runs a whole eval run inside `flex_calls()`.
   run.json saves `service_tier` with the other settings, and checkpoints and `compare` show
   it. `cost_today` and `cost-report` apply the discount per usage row from `service_tier`.
   `cost-report` also gains a "served by Flex" share.

## Constraints

- No prompt, model, thinking level or step order changes. Flex must be the only difference
  from c22.
- The default stays standard (setting off) until the owner decides, so main behaves exactly
  as today after the merge.
- Real-server caution: run_api.py reloads on every edit, so the code stays importable
  throughout. The new preference defaults off, so a running real server spends nothing new.
- No paid call in pytest (stub provider and fake clients only).
- Judge v1 frozen; test split closed; no checkpoint ids clash (main's checkpoints.jsonl ends at
  c23, so this is **c24**).
- Seek policy untouched (no extension network change; the toggle is one more preference).
- Spend: the owner's go-ahead (2026-12-09) covers the smoke test (cents) and one dev-split run
  (about $1.25 if Flex bills as stated, $2.50 if not). Cap for this task: **$4** of Gemini.

## Steps

0. **Baseline:** full `python -m pytest`, record the count.
1. **client.py and migration** (free): `flex_calls()`, `FLEX_MODELS`, `FLEX_DISCOUNT`, headers
   and timeout per call, the one standard fallback, `traffic_type` → `service_tier`, the cost
   factor. Alembic migration for `llm_usage.service_tier`; schema doc. Tests with a fake genai
   client: headers sent only inside the context and only for listed models on `global`; the
   fallback on 429, 5xx and timeout; the cost halves only when the response says
   `ON_DEMAND_FLEX`; the context does not leak across threads.
2. **Setting and production** (free): `letter_flex_enabled` in preferences, `letter_settings`
   and `PreferencesUpdate`; `run_work` enters `flex_calls()` when it is on, `generate_for`
   never does; the ⚙ Settings toggle. Tests: the preference round-trip and validation; flex on
   for background, off for clicked (stub provider, record the context); the sidebar toggle
   saves (the existing Settings e2e, extended).
3. **Eval harness** (free): `run --flex`, `service_tier` in run.json and checkpoint settings,
   the discount in `cost_today` and `cost-report`, the Flex share. Tests.
4. **Smoke test** (paid, cents): `scripts/check_llm.py --flex`, one call per tier on Flex,
   printing `traffic_type`, seconds and the logged cost. It confirms the headers are accepted,
   all three models serve on Flex, and the row is costed at half.
5. **Arm run** (paid, about $1.25): `letter_lab.py run --set v2 --split dev --engine workflow
   --flex`, in two halves like c22 (`dev-flex-a` 9 ads, `dev-flex-b` 8 ads), two at a time.
   Then pack the Opus panels `flex-a-1` / `flex-b-1` for the owner.
6. **Owner judges** with judge v1 (Claude usage, whenever convenient). Then: `checkpoint
   --experiment E2 --gate v1 --verdict ... --rule ...` (c24, parent c22), `compare c22 c24`,
   `history`.
7. **Billing check** (owner, about a day after step 5, because Cloud Billing lags): the
   project's billing report shows the Flex SKUs at about half the standard rate, and says
   whether trial credits paid for them.
8. **Decide the default** (owner, OPEN): keep the setting off by default, or turn it on for
   background letters before the trial ends. Then a pull request `flex-paygo` → main.

**Rule, written before any result** (against c22, with no same-day control, as for c23: Flex
changes the price, not the letter):
- (a) cost per letter (logged, Flex-aware) **≤ $0.086**, which is 60% of c22's $0.144 and
  allows some fallbacks;
- (b) **≥ 80%** of the run's Gemini calls served by Flex (`service_tier`);
- (c) all 17 letters return a draft, and no run fails because of Flex;
- (d) ~~seconds per letter **≤ 600** (c22: 163)~~ **reported, not a pass/fail line** (owner,
  2026-12-09, mid-run; see the Decision log);
- (e) gate v1 shows no WARN on points (lines 2, 3) or untrue. Same model and prompt, so this
  should hold; a WARN would mean something else changed.

Passes when (a), (b), (c) and (e) hold. **Kept** means the code merges with the setting. Whether it is on by
default is step 8. If (a) or (b) fails because Flex is often unavailable, the code can still
merge (the setting off costs nothing), with a note.

## Done when

- [x] Baseline pytest count recorded (step 0).
- [x] Steps 1–3 built; the **entire** pytest suite passes; new tests cover each step; no
      existing test weakened (none deleted, skipped, xfailed or loosened; every changed test
      listed here with its reason).
- [x] `python scripts/js_globals.py --check` passes (new sidebar code).
- [x] Smoke test shows `ON_DEMAND_FLEX` on all three tiers (or the plan is revised).
- [x] Arm run written, panels packed; spend within $4.
- [x] Owner has judged; checkpoint c24 recorded with its verdict; compare and history written.
- [ ] Billing check done (owner): moved to the open manual checks below.
- [x] Default decided (off for now, owner 2026-12-10); PROGRESS.md entry; CLAUDE.md Now updated; merged to main.

## Open manual checks (the owner drives them, at the end)

- [ ] ⚙ Settings shows the new toggle; flipping it persists after a reload.
- [ ] With the toggle on in the test environment, a background letter's `llm_usage` rows show
      `service_tier = flex`; a Rewrite click shows `standard`.
- [ ] Cloud Billing: the Flex SKUs and their rate (step 7).

## Decision log

### 2026-12-09 — plan

- Owner: explore Flex PayGo for after the trial, as an optional user setting so letters can
  still be made instantly; implement it on a branch, run it, and judge the run when it is back.
  The owner reads this plan before any code is written.
- Flex is not batch: each call answers in the same request, just more slowly. The run should
  take an hour or two, not 24 hours. Billing, though, shows up about a day later (step 7).
- Unverified, to settle in step 4: which error Flex returns when it has no capacity (the
  fallback treats 429, 5xx and a timeout alike), and whether trial credits cover Flex.

### 2026-12-09 — steps 0–3 built

- **Step 0:** baseline `python -m pytest` = **2456 passed** (main at 5b55705).
- **Step 1 (client.py):** `flex_calls(enabled=True)` is a context manager over a `ContextVar`;
  `flex_wanted()` reads it. Inside it `_generate_gemini` sends `FLEX_HEADERS` (both headers) and
  `FLEX_TIMEOUT_MS` (10 min) on a *copy* of the call's config (`http_options`; the SDK merges the
  headers with the client's, checked in google-genai 2.8.0), only when `_flex_skip_reason` is None:
  Gemini on Vertex, `global`, model in `FLEX_MODELS`. Otherwise it goes standard and logs the
  reason once per reason. The service tier rides on `Usage.service_tier` (from `traffic_type`:
  anything with FLEX = `flex`, any other value = `standard`, none = NULL), so `_record_usage` and
  `estimate_cost_usd` (× `FLEX_DISCOUNT` for `flex`) needed no new plumbing.
- **Fallback detail (decision 5 made concrete):** the Flex attempt is made once; on a 429 (even one
  with a long retry delay: Flex capacity is not the standard quota, so it never raises
  `DailyQuotaError`), a 5xx / dropped connection, or a timeout, the call goes straight to the usual
  standard path, which keeps its own 429/5xx backoff. A 400 on Flex is raised, not retried (it means
  a configuration error the smoke test should show). `client.flex_fallbacks()` counts fallbacks since
  start-up; `letter_lab run --flex` saves the per-letter count as `flex_fallbacks`.
- **Migration** `a5c2e8f1d407`: `llm_usage.service_tier` TEXT NULL; schema doc updated.
- **Step 2:** `letter_flex_enabled` (default false) in `DEFAULTS`, `PreferencesUpdate` and
  `letter_settings()["flex"]` (only a stored `true` turns it on). `run_work` wraps its work in
  `flex_calls(settings["flex"])`, so the idle loop's letters, resumed runs and the Overview's band
  letters follow the setting; `generate_for` wraps its work in `flex_calls(False)`, so a click is
  standard even if a caller asked for Flex. ⚙ Settings: "Cheaper background letters (half price,
  slower)" under Cover letters, with an (i) note; off by default (`TOGGLES_OFF_BY_DEFAULT`).
- **Step 3:** `run --flex`; run.json `service_tier` (`flex` / `standard`; a resume that changes it
  records `standard+flex`), and per letter `flex_calls` (rows Flex served) and `flex_fallbacks`.
  Checkpoints: `settings.service_tier` (allowlisted, `standard` / `flex`), `by_task.<task>.flex`
  (calls and tokens of the Flex-served calls, only when there were some), `cost_today` bills that
  part at `eval_checkpoints.FLEX_DISCOUNT` (a mirror of the client's, pinned equal by a test: the
  module imports no app code). Run halves must agree on `service_tier`. `compare` lists a
  `service_tier` change and shows a "service tier" row with the Flex-served share, only when either
  side involves Flex, so the older reports stay byte for byte the same. `cost-report` gains a
  "Served by Flex" column and line. `check_llm.py --flex` is the step 4 smoke test.
- **Tests:** new tests/test_flex_paygo.py (51 tests: headers, eligibility, the fallback on 429 / 5xx /
  timeout, no fallback on 400, cost and logged rows, the thread boundary, the setting and its API
  round-trip, background vs clicked for pipeline and one-shot, the checkpoint fields, the cost
  discount, halves, `_usage_rows` on an old eval.db, and `run --flex` through the CLI on the stub).
  tests/e2e/settings_e2e.py extended (the toggle starts off, saves both ways, survives a reload):
  50/50. `js_globals.py --check` OK.
- **Changed tests** (none deleted, skipped or loosened; each now also checks the new field):
  - tests/test_eval_checkpoints.py `test_allowlist_is_pinned`: `SETTINGS_KEYS` gains `service_tier`,
    and `TASK_FLEX_KEYS` is pinned. The test's own rule: a field is added on purpose, with it.
  - tests/test_letter_agent.py `test_run_cost_counts_only_its_own_run...`: `_run_cost`'s exact dict
    gains `flex_calls: 0`.
  - tests/test_letter_phase8_api.py `TestLetterSettings.test_defaults`: the exact dict gains
    `flex: False`.
  - tests/fixtures/openapi.json regenerated (the documented way): +11 lines, the new
    `letter_flex_enabled` body field only. The route table is unchanged.
- The stub provider's log entries gain `"flex"` (whether the call was inside `flex_calls()`), which
  the production and `run --flex` tests read.
- Full suite after steps 1–3: **2507 passed** (2456 + 51 new).

### 2026-12-09 — step 4: smoke test

- `check_llm.py --flex` (logged to the test DB, app.db): **all three tiers served by Flex**
  (`traffic_type` ON_DEMAND_FLEX), no fallback, each row costed at half:

  | Tier | Model | Served by | Seconds | Logged |
  |---|---|---|---|---|
  | small | gemini-3.1-flash-lite | flex | 41.5 | $0.000113 |
  | mid | gemini-3.8-flash | flex | 148.5 | $0.000179 |
  | strong | gemini-3.1-pro-preview | flex | 231.2 | $0.001190 |

- The headers are accepted and the models serve on Flex. The latency is the warning: a one-line
  prompt took 0.7 to 4 minutes, so the wait looks like queueing per call, not generation time. A
  letter makes about 9 calls in a row, so rule (d) (≤ 600 s a letter) may well fail. One sample is
  not a measurement; the dev run (step 5) measures it.
- A first attempt failed before its row was written: app.db had not been migrated to
  `a5c2e8f1d407` (CLAUDE.md: scripts need `alembic upgrade head` first). That one small-tier call
  (a fraction of a cent) is not in llm_usage. Migrated, then re-run as above.

### 2026-12-09 — owner, mid-run: time is reported, not a gate; Flex timeout 30 min

- While the arm run was going (about 9-18 min a letter so far, against c22's 2.7), the owner
  dropped rule (d): a version of the app where letters are started and collected a day later is
  valid, so what matters is that quality holds on Flex, not how long a letter takes. **Written
  after seeing partial timings**, so (d) is no longer a line the verdict rests on; the seconds are
  still reported in full. Rules (a), (b), (c) and (e) are unchanged.
- `FLEX_TIMEOUT_MS` 10 -> 30 min (Google's maximum), so a slow Flex call is waited for instead of
  being moved to standard. It does not reach the running halves (already loaded, commit 1a8e3c9,
  10 min); it made no difference there: the first 39 calls were all served by Flex, slowest 249 s,
  no fallback.

### 2026-12-09 20:24 — step 5 paused part-way (owner closing VS Code)

- Arm run `dev-flex-a` / `dev-flex-b` (commit 1a8e3c9, `--flex`), started about 19:13, two at a
  time. At 20:24: **13 of 17 letters written**, $1.065 logged (about $0.082 a letter against c22's
  $0.144), every call served by Flex so far, no fallback, no error.
  - `dev-flex-a`: 6 of 9 done. Still to write: seek-95220951, seek-95219353, seek-95256463.
  - `dev-flex-b`: 7 of 8 done. Still to write: seek-95140202.
- Closing VS Code likely kills the runs; a letter in progress is lost (its calls may still be
  billed). **To continue** (finished letters are skipped; a resumed half records its commit as
  `1a8e3c9+<head>`, the 30-min timeout being the only code difference). The resumed letters are
  written on a later day than the rest: note which in the results (run-day effect, judge-noise plan).

      python scripts/letter_lab.py run --set v2 --split dev --engine workflow --flex --label dev-flex-a --resume --only seek-94932262 seek-95220494 seek-95110025 seek-95085104 seek-94890841 seek-95205206 seek-95220951 seek-95219353 seek-95256463
      python scripts/letter_lab.py run --set v2 --split dev --engine workflow --flex --label dev-flex-b --resume --only seek-95158567 seek-95260505 seek-95100426 seek-95084704 seek-95191929 seek-95364016 seek-94904560 seek-95140202

- Then: `letter_lab.py cost-report --set v2 dev-flex-a dev-flex-b` (c22's is
  evals/results/v2/cost-dev-wf-a-vs-dev-wf-b.md, written today with the new Flex column),
  `grading_panel.py v2-pack flex-a-1 dev-flex-a` and `v2-pack flex-b-1 dev-flex-b`, and the
  results here.
- **20:25 — `dev-flex-b` finished** (all 8, so it needs no resume): $0.0676 and 444 s a letter,
  **40 of 40 calls served by Flex**, no fallback, no error, every letter passed its tool checks.
  Opus panel **`flex-b-1` packed** (8 packets). Only `dev-flex-a` (3 letters) is left to resume.

### 2026-12-10 — step 5 resumed

- When VS Code closed, `dev-flex-a` had 7 of 9 letters (seek-95220951 finished after the 20:24
  note). The 2 missing letters, **seek-95219353 and seek-95256463, are written on 2026-12-10**
  with `--resume` from HEAD 3e7ed22 (the 30-min timeout is the only code difference that reaches
  a letter). The other 15 were written on 2026-12-09.
- Both halves recorded commit `1a8e3c9-dirty`: the "dirty" was the then-untracked c22 cost
  report (evals/results), not code. After the resume `dev-flex-a` records
  `1a8e3c9-dirty+3e7ed22-dirty` (this entry was uncommitted while it ran), so `checkpoint` will refuse to join the halves (`join_run_halves`
  requires the same commit). To settle at step 6, before c24 is made.

### 2026-12-10 — step 5 finished: 17 of 17 letters, all on Flex

- `dev-flex-a` resume: both letters ok (796 s and 1,254 s), 0 errors, 0 fallbacks.
- **Both halves:** 17/17 letters, **103 of 103 calls served by Flex, 0 fallbacks to standard.**
- Cost report: evals/results/v2/cost-dev-flex-a-vs-dev-flex-b.md (c22's is
  cost-dev-wf-a-vs-dev-wf-b.md).

| Per letter (estimate) | c22 (standard) | Flex (E2) | Change |
|---|---|---|---|
| Half A (9) | $0.1696, 211 s | $0.0975, 636 s | −43%, 3.0× |
| Half B (8) | $0.1153, 109 s | $0.0676, 444 s | −41%, 4.1× |
| Dev split (17) | **$0.144, 163 s** | **$0.083, 546 s** | **−42%, 3.3×** |

- The saving is under 50% only because the letters took different paths (fewer revisions and
  claim checks on Flex half B, more on Flex half A); at equal tokens every call costs exactly half.
  Whether that path difference is writer noise or Flex is what the judging answers.
- Slowest letter 1,254 s (21 min); no single call reached the 30-min timeout.
- Spend for E2: about **$1.42** of letters (A $0.88, B $0.54) plus the smoke test's few cents,
  under the $4 cap. Cloud Billing is the authority (step 7).
- Panels packed: `flex-a-1` (9 packets) and `flex-b-1` (8). **Next: the owner judges both with
  judge v1**, then step 6 (settle the commit mismatch, checkpoint c24 against c22).

### 2026-12-10 — step 6: judged, checkpoint c24 (pass, kept)

- The owner asked me to run the judging ("go ahead and judge em"). Judge v1 (Opus, CLI 2.1.317,
  pin check passed) on `flex-a-1` and `flex-b-1`: grade A and B, check, disagreements,
  adjudicate, merge. One grader answer in `flex-a-1` came back in the wrong shape (a row
  missing) and a fresh judge redid it.
- **The commit mismatch** (entry above): `checkpoint` gained `--mixed-commits`. With it, halves
  may differ in commit only, and the joined run records every commit
  (`1a8e3c9-dirty+3e7ed22-dirty`), the way a resumed run already does. Without it the join still
  refuses (the existing test is unchanged). New tests in tests/test_eval_checkpoints.py: the
  join records every commit (unknown if any is unknown), a shared commit is unchanged, and the
  option relaxes no other field (thinking, engine, split, service_tier). No test changed.
- **c24** (E2, parent c22, ab-mean, gate v1): points **7.33** (half A 7.53, half B 6.95);
  c22 7.63. $0.0835 and 546 s a letter.

| Rule | Result |
|---|---|
| (a) cost ≤ $0.086 | $0.0835: **pass** |
| (b) ≥ 80% of calls on Flex | 103 of 103 (100%): **pass** |
| (c) 17 drafts, no run failed by Flex | 17/17, 0 fallbacks: **pass** |
| (d) seconds (reported) | 546 s vs 163 s (3.3×); slowest letter 21 min |
| (e) no WARN on points (lines 2, 3) or untrue | line 2 CHECK (−0.30), line 3 n/a, line 5 OK: **pass** |

- **Verdict: pass, kept** (the code merges; the setting stays off until step 8).
- Below two gate floors, explained in c24's note:
  - **F1:** one letter (seek-95100426) offers an internship as meeting a "2+ years" row. Grader A
    called it high, B low (mean 0.5). That is the writer's years slip, the failure c23 targeted;
    Flex serves the same model and prompt, so it is not the cause.
  - **F13:** one letter at 342 words (limit 340), writer variation.
- **CHECK on lines 2 and 6:**
  - Line 2: points −0.30 vs c22, between OK (−0.25) and WARN (−0.5). c22 was written another
    day, and c8 vs c7 showed a run-day effect of +0.70. Against the anchor c6 it is −0.01.
  - Line 6 (missed rows vs c6, +0.46): c22 already had +0.38.
  - The gate's answer to a CHECK is one extra writer draw of the arm (`--aa-of c24`). That is a
    paid run (about $1.40 of Gemini plus a judging), not in this task's go-ahead. It is left to the
    owner, and I don't recommend it. Flex changes the price, not the prompt, so a second draw would
    measure writer noise, not Flex.
- Files: evals/results/v2/compare-c22-c24.md, history.md (25 checkpoints).
- Next: step 7 (billing check, owner), step 8 (the default, owner).

### 2026-12-10 — step 8: the default (owner): off for now, on when the trial ends

- The owner: Flex PayGo is the setting for real letters and will be turned on when the Gemini
  trial ends (2026-12-30), but the extra time per letter (3.3×) isn't worth it while the trial
  pays. So `letter_flex_enabled` stays **off by default**; nothing in main changes until the
  owner flips it in ⚙ Settings.
- c24 stays in the kept chain as recorded (kept = the code is adopted, not the default).
  At the owner's request the history charts mark it. Main had meanwhile made the charts SVG
  (#16), so after merging main: a dashed purple line through c24's point on all three charts,
  "Flex PayGo used" at its top and the id in the same colour (`svg_chart(notes=...)`,
  `history_charts`), plus a line under the Trends heading saying why cost falls and seconds rise
  there. Without a Flex checkpoint the SVGs are byte for byte as before. Two new tests (a Flex
  checkpoint is marked; a chain without one has no marker and unchanged bytes). No test changed.
- Merged `flex-paygo` into main. Step 7 (billing) stays open as a manual check.

