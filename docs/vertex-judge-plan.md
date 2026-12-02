# Vertex judge plan (branch `vertex-judge-test`)

Status: v0.3 (2026-12-02), approved by the owner.

**Where we are (2026-12-02):**
- Step 0 and step 1 DONE: the `vertex` backend is built and tested (suite 2330 passed), committed on
  `vertex-judge-test`.
- Step 2 (smoke test) BLOCKED on Google quota: the project's Opus-family quota
  (`anthropic-claude-opus`, requests/min) is 0. The increase to 10 was denied on 2026-12-02 ("new
  project: wait 48h or more billing history"). $0 spent so far.
- **Next:** the owner resubmits the quota request on or after **2026-12-04**. Once it's approved:
  `v2-run vt-smoke --backend vertex --only seek-94890841 --graders A --jobs 1 --max-usd 2` (the panel is
  already packed), then steps 3–6. If refused again: the Anthropic API directly (same model, real
  money) or stay on v1.
- Meanwhile, experiments keep using judge v1 on the CLI and the c6 baseline.

## Goal

Judge letters with Claude Opus on Vertex AI instead of through the Claude CLI, so judging no longer
uses up the owner's Claude subscription sessions (one full judging takes about half a session today).
That frees the subscription for development during the coming weeks of letter experiments.

The result is a **new frozen judge** (working name `v1-vertex`) with its own baseline, so later
experiments are compared against that baseline.

## Context (checked against the code on 2026-12-02)

- `scripts/grading_panel.py v2-run` fills a panel's `answers/<grader>/<lid>.json`, one fresh judge
  per file, through `BACKENDS = {"claude-cli": run_claude_cli}` (line 1363; Vertex was marked "stage 8
  step 9" and skipped on 2026-11-05). A backend is `fn(prompt, schema) -> (answer, facts)`; every
  other step (`v2-check`, `v2-merge`, `checkpoint`) reads the files and doesn't care how they were made.
- One prompt builder, `judge_prompt()`: the standard, the worked examples (leave-one-out), the packet,
  then the task. The system prompt is `JUDGE_SYSTEM`. The answer shape is `grade_schema()`.
  `run_claude_cli` sends `claude -p --model claude-opus-5-5 --effort high --tools "" --system-prompt
  JUDGE_SYSTEM --json-schema <schema>`.
- `judge_version()` records backend, model, effort, cli_version and the hashes of the standard,
  instructions and examples. `v2-run --judge v1` refuses any difference from
  `evals/results/v2/judge-v1.json` (backend `claude-cli`), so **a Vertex judging can never be "v1"**.
- `letter_lab.py checkpoint` already takes `--frozen-judge <name>` and checks every record against
  `judge-<name>.json`. `compare` refuses across judges. The history report already has a line for
  `vertex` judgings (`VERTEX_LINE`, eval_checkpoints.py:1173). So a second frozen judge needs no
  checkpoint-code change.
- The baseline c6 is run `dev-agent-v1`, 17 dev letters, estimator `ab-mean` (graders A and B,
  **no adjudication**), 3 judgings. One judging = **34 judge calls**.
- **Measured cost** (the CLI reports each call's API-equivalent cost in `notional_usd`): about
  **$0.26–0.51 per call**, so **$11–19 per full judging** (rep-1 $18.3 with adjudications, v1-dev $18.6).
  A prompt is ~98k characters (~25k tokens): the standard 36k characters, examples 47k, packet ~15k.
  An answer is ~18k characters (~5k tokens), plus thinking. Output and thinking are most of the cost.
  (The October estimate of ~$7 a judging was too low.)
- The `anthropic` SDK is **not installed** (google-genai only). Vertex auth is ADC, the same as Gemini,
  with `GOOGLE_CLOUD_PROJECT` from .env.
- Opus 5.5 on the API: thinking is always on (adaptive). Effort is `output_config.effort`; **its
  default is `medium`, so `high` must be set** to match v1. Structured outputs (`output_config.format`,
  json_schema), effort and prompt caching are all available on Vertex. Model id on Vertex:
  `claude-opus-5-5`, region `global`. First-party list price $4 / $20 per 1M tokens. **The Vertex price
  is not confirmed** (the pricing page wouldn't load here).

## Constraints (what not to touch)

- Judge v1, `judge-v1.json`, the standard, the worked examples and `JUDGE_SYSTEM` / `JUDGE_TASKS` stay
  exactly as they are. The Vertex judge uses the **same text**, so its instructions and examples hashes
  match v1's. Only the backend changes.
- The `claude-cli` backend keeps working unchanged. Its tests stay as they are.
- c6 stays the v1 baseline. Nothing is rewritten in `checkpoints.jsonl`; new checkpoints are only added.
- The test split stays closed: only dev letters are judged.
- The judge still never gets the repo: Vertex sees only the prompt, like the CLI judge.
- No refusal fallback to another model: a judge answered by any model other than `claude-opus-5-5` is
  a different judge. (The Claude docs suggest a fallback model by default; it is off here on purpose.
  A refusal counts as a failed judge, and a fresh one is tried, as today.)
- No app code changes: the judge is eval tooling, outside `app/llm/client.py`, like the CLI judge.
- Public repo: answer files, panels and prompts stay in gitignored `evals/panels/` / `evals/work/`.
  Only `judge-v1-vertex.json` (hashes only) and code/docs get committed. The GCP project id stays in .env.
- Every paid call needs the owner's go-ahead (CLAUDE.md "Now").

## Decisions for the owner

1. **Spend tracking and cap.** AGREED (owner, 2026-12-02), cap default **$30**: keep judge spend **out of** the app's `llm_usage`.
   Putting it there would count toward the app's $5/day cap, so one judging would block the live
   letter pipeline for the day, and toward the $200 total. Instead: each answer file records its tokens
   and `usd` (as `notional_usd` does today); `v2-run` prints the running total; and `--max-usd` (default
   $30) stops starting new judges once the run reaches it. The alternative is routing it through
   client.py, as the 2026-10-28 note planned, plus raising the daily cap.
2. **Prompt caching.** AGREED: yes. Send the same text as separate blocks (standard |
   examples | the rest), with cache breakpoints after the standard and after the examples. The model
   reads the same words. It saves about $0.07 per call (~$2.50 a judging). The examples differ for the 8
   calibration-half letters (leave-one-out), so those only reuse the cached standard.
3. **Name.** AGREED: `v1-vertex` (same standard and examples as v1, other backend).
4. **Do the trial credits cover Claude?** UNKNOWN. Step 2 settles it. If they don't, steps 3–5 cost real
   money (~$40–50). AGREED: after step 2, the owner checks Cloud Billing (credits applied to the
   Claude line) before step 3. Billing can lag by up to a day.
5. **Pass bar for keeping it.** AGREED (explained to the owner 2026-12-02): the same bars v1 passed in stage 8 (`v2-agreement`
   pass_bar against the owner's labels), reported for the calibration half and the check half separately.
   It is a new judge on the same instructions, so it gets measured, not tuned. If it fails, we stop and
   look; we don't edit the standard (v1 rules).

## Steps

### Step 0. Baseline test count. Free. DONE 2026-12-02
Full suite before any code: **2310 passed** (110 s), on the branch with the uncommitted judge-noise
changes carried over from main.

### Step 1. Build the `vertex` backend. Free (code + tests with a fake client). DONE 2026-12-02
**Result:** `anthropic` 2.16.0 (+ docstring_parser, opentelemetry-api) in requirements.txt / the lock.
grading_panel.py: `run_vertex`, `prompt_blocks`, `vertex_cost`, `JUDGE_PRICES`, `Budget` + `--max-usd`
(default $30, vertex only), `backend_version` (vertex: `anthropic 2.16.0`), and `StopRun` (a usage limit,
a refused request (400/401/403/404, missing ADC/project) or the cap stops the run; 429/5xx/network after
the SDK's retries, a refusal, max_tokens or another model's answer → a fresh judge). eval_noise.py reads
`usd` where the CLI wrote `notional_usd`. Full suite **2330 passed** (2310 + 20 new: 19 in
test_grading_panel_v2.py, 1 in test_eval_noise.py). No existing test changed, skipped or loosened.

- `anthropic[vertex]` added to requirements.txt and requirements-lock.txt (exact version).
- `run_vertex(prompt, schema)` in grading_panel.py: `AnthropicVertex(project_id=GOOGLE_CLOUD_PROJECT,
  region=JUDGE_VERTEX_REGION or "global")`, `system=JUDGE_SYSTEM`, the prompt as one user message (as
  blocks if decision 2 is yes), `output_config={"effort": "high", "format": {"type": "json_schema",
  "schema": schema}}`, streamed (`max_tokens` 64000, `get_final_message()`).
- Checks: `stop_reason` must be `end_turn` (refusal, max_tokens → `JudgeError`, a fresh judge);
  `response.model` must be `claude-opus-5-5`; the JSON must parse. Rate limits: the SDK's own retries,
  then `JudgeError`. A quota or permission error stops the run, like `UsageLimit`.
- Facts saved in the answer's judge block: seconds, tokens (input, cache read, cache write, output),
  `usd`, request id. `cli_version` for vertex = the SDK version (`anthropic-sdk X.Y.Z`), so an SDK
  upgrade shows as drift.
- `JUDGE_PRICES` for the judge model (one place, from the Vertex pricing page, date noted).
- `--max-usd` (decision 1, default $30). `BACKENDS["vertex"] = run_vertex`.
- Tests: a fake client checks the request (model, effort high, schema, system prompt, the prompt text
  unchanged), refusal / max_tokens / wrong model → JudgeError, cost sums, the `--max-usd` stop,
  `judge_version` for vertex, and that claude-cli is unchanged.

### Step 2. Smoke test: ONE judge call. **PAID, about $0.50.**
`v2-run vt-smoke --backend vertex --only <one dev key> --graders A` on a new panel of dev-agent-v1.
Confirms: Opus is enabled for the project, the answer validates (`v2-check`), the logged tokens and cost
are sensible, and caching works (a second call isn't needed: the cache write shows on the first).
Then the owner checks billing (decision 4).

### Step 3. Three full judgings of the baseline letters. **PAID, about $11–15 each, $35–45 total.**
Panels `vt-rep-1`, `vt-rep-2`, `vt-rep-3`: dev-agent-v1, 17 letters × A and B, `v2-merge
--estimator ab-mean`. One at a time; stop if anything looks off after the first.

### Step 4. Measure it. Free.
- `v2-agreement` of each judging against the owner's labels (points-labels-dev-agent-v1, answer key v2),
  per half, against the step-5 bar.
- `letter_lab.py noise --set v2 dev-agent-v1` over the three: is its noise like v1's (≤1.5 points a letter)?
- A side-by-side table: v1 (c6) vs v1-vertex mean and per-letter points. For information only: they are
  different judges.

- **Equivalence with v1** (owner, 2026-12-02: wants the two backends easy to swap if they judge alike).
  Both are judged 3 times on the same 17 letters (c6 for v1, step 3 for Vertex). They count as
  equivalent if (a) both pass the step-5 agreement bars, and (b) the gap between their 3-judging
  split means is no bigger than the gap between two judgings by the same judge (from the noise
  report). Per-letter gaps are listed too, for reading, not gated. The exact number is set from the
  noise report before the comparison is looked at.

### Step 5. Freeze and new baseline. Free, owner decides.
If it passes: `evals/results/v2/judge-v1-vertex.json` (version hashes, the three runs, the note), then
`letter_lab.py checkpoint --set v2 dev-agent-v1 --judge vt-rep-1 --judge vt-rep-2 --judge vt-rep-3
--frozen-judge v1-vertex --experiment baseline --kept` → the new Vertex baseline (c7). Update CLAUDE.md
(the eval/judge rules: which judge to use when, the deadline) and PROGRESS.md.

### Step 6. Make the two judges swappable. Free (code), only if step 4 finds them equivalent and the owner agrees.
- `judge-v1-vertex.json` gets `"equivalent_to": "v1"` with the step-4 numbers.
- `compare` accepts a v1 checkpoint against a v1-vertex one (either way round) when one judge's file
  names the other as equivalent, and prints a line saying the two were judged on different backends.
  It still refuses any other pair of judges. Tests for both.
- CLAUDE.md: the backend can be picked per run (e.g. Vertex until 2026-12-30, the CLI after).
If they are not equivalent, they stay separate judges: pick one for a series of experiments and keep it.

## Done when

- [x] Step 0 baseline count recorded; the ENTIRE suite passes after the code (no paid call in any test).
- [x] New tests for the vertex backend (step 1 list); no existing test weakened (none deleted, skipped,
      xfailed or loosened; any changed test listed here with its reason).
- [x] `v2-run --backend vertex` writes answer files that `v2-check`, `v2-merge` and `checkpoint` read
      unchanged; each records tokens and USD; `--max-usd` stops a run.
- [ ] Smoke test passed and billing checked (credits or real money known).
- [ ] Three judgings done, agreement and noise reported here, the owner's decision recorded.
- [ ] If kept: `judge-v1-vertex.json` committed, baseline checkpoint added, CLAUDE.md + PROGRESS.md updated.
- [ ] Equivalence with v1 decided (step 4); if equivalent, step 6 done.
- [ ] `git diff --cached` checked for private data before each commit (the hooks also run).

## Manual checks (the owner)

- [ ] Vertex pricing page: Opus 5.5 input / output / cache prices on the global endpoint (for `JUDGE_PRICES`).
- [ ] Model Garden: Claude Opus 5.5 enabled for the project (step 2 fails clearly if not).
- [ ] Quotas (IAM & Admin → Quotas & System Limits, service Vertex AI, base model `anthropic-claude-opus`,
      region global): `global_online_prediction_requests_per_base_model` was exceeded on the first call
      (2026-12-02), so it is probably 0. Request about 10 requests/min, and check the input/output
      tokens-per-minute quotas for the same model (a run at --jobs 3 needs about 75k input tokens/min).
- [ ] Cloud Billing after step 2: did the trial credits cover the Claude line?

## Deadline

Vertex judging on trial credits must be done before **2026-12-30**. After that every judging is paid in
real money (~$11–15 each). Before then: decide whether to keep judging on Vertex after the trial, or go
back to v1 on the CLI (their scores don't compare, so switching back means using the c6 baseline again).

## Decision log

- 2026-12-02: plan drafted (branch `vertex-judge-test`). Cost re-estimated from the CLI's own
  `notional_usd`: $11–19 per judging, not ~$7.
- 2026-12-02: **plan approved** (owner). Decisions 1–5 as recommended, with the `--max-usd` default
  raised to $30.
- 2026-12-02: **step 1 done** (code + 20 tests, suite 2330). Next: the paid smoke test, with the owner's go-ahead.
- 2026-12-02: **swappable judges** (owner): equivalence check added to step 4, step 6 added. Go-ahead for the smoke test (step 2).
- 2026-12-02: **smoke test attempt 1: blocked by quota, $0 spent.** Panel `vt-smoke` (dev-agent-v1,
  seek-94890841, grader A). Vertex answered 429 "Quota exceeded for
  aiplatform.googleapis.com/global_online_prediction_requests_per_base_model with base model:
  anthropic-claude-opus. Please submit a quota increase request." on every try (SDK retries + a fresh
  judge), so the project's Opus quota looks like 0. The run's version line matched v1's hashes
  (standard a1b0d9de, instructions 2ddb9aa8, examples f78725e7): the judge text is identical. Next: the
  owner checks and requests the quota (manual checks), then the same command again.
- 2026-12-02: **smoke test attempt 2: same 429 quota error, $0 spent**, after the owner enabled an API
  and found Opus 5.5 in Model Garden (its page: Opus 5.5 shares the Opus-family quota,
  `anthropic-claude-opus`). The Cloud Quotas API still answered "not enabled" for 10 minutes, so the
  quota value couldn't be read from here. Waiting on the owner's quota increase request.
- 2026-12-02: **quota increase denied** (Opus family requests/min, 0 → 10): "If this is a new project
  please wait 48h until you resubmit the request or until your Billing account has additional history."
  Checked: the judge's project (.env) is the one the request was made on. (The local ADC login's quota
  project is a different one, which is why the Cloud Quotas API looked disabled; it doesn't affect
  Vertex calls.) Next: resubmit on or after **2026-12-04**; experiments keep using judge v1 on the CLI
  meanwhile. If refused again: the Anthropic API directly (same model, real money) or stay on v1.
- 2026-12-02: **quota denied again** (owner). Vertex Opus is parked: the code stays, and it can be tried
  again if a quota is granted later. Experiments move to a Gemini 4 Neon judge on the trial credits
  (docs/neon-judge-plan.md), with v1 on the CLI for checkpoints.
