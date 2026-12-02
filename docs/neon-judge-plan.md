# Neon judge plan (branch `vertex-judge-test`)

Status: v0.5 (2026-12-02), approved by the owner. v0.3 added a second candidate, Gemini 4 Hydrogen;
v0.4 runs it at **thinking MEDIUM** (like Neon). v0.5: both Gemini judges failed the pass bar, so
**Hydrogen becomes a screening judge** (`hydrogen-v1`, decision 10): a cheap direction between runs
during a task, never a pass/fail verdict. **Opus (judge v1) stays the only pass judge** (step 4b).

**Where we are (2026-12-02), read this first after a context reset:**
- Steps 0–3, 3b, 3c, 4 DONE; step 4b in progress. The `gemini` backend (Neon) is committed (`4601f44`);
  `--model` for Hydrogen (step 3b) is committed (`28bb6ec`); suite **2371 passed**. Panels
  `neon-smoke-med`, `neon-smoke-high`, `hydrogen-smoke-med` and `hydrogen-rep-1` judged and merged
  (gitignored); `neon-rep-1` packed, 6 of its 17 letters judged (the untrue screen). Gemini judging spend
  so far: **about $9.84** before step 4b's noise judging.
- **Both Gemini judges failed step 4** on untrue claims: Hydrogen caught 3 of the owner's 12 flags, Neon
  at MEDIUM 4 of 12 on the 6 flagged letters, where v1 caught 32 of 36. Both read the owner's low-level
  stretches as "supported". The Neon HIGH retry is not run.
- **Owner's decision (decision 10):** Hydrogen is kept as a **screening judge** with guardrails; Opus
  (v1, CLI) is the pass/fail word. Frozen as `evals/results/v2/judge-hydrogen-v1.json` (hashes only).
- **Step 4b.2 done:** `hydrogen-rep-2` ($4.17) measured Hydrogen's noise. Its split mean moved +0.13
  (Opus ≤0.02), almost all from one letter whose untrue / high-row findings came and went. **Gemini spend
  so far: about $14.01.**
- **Next: the owner confirms** step 4b.2's suggested screen reading (A+B screens; under ~0.3 is no signal;
  one or two letters carrying a change is no signal). Then Hydrogen is ready to use during the next task.
- The owner's uncommitted judge-noise work (CLAUDE.md, docs/judge-noise-plan.md, checkpoints.jsonl,
  eval_checkpoints.py, letter_lab.py, test_eval_checkpoints.py, future_work/…, plans/,
  dev-agent-think-med.md) is NOT part of this task: never stage or edit it. Stage only this task's hunks.
- Vertex Opus stays parked until its quota (docs/vertex-judge-plan.md). CLAUDE.md ("Now" and the eval/judge
  rules) and PROGRESS.md say how judging works now (`fc1deaf` committed the judge-noise work on this branch).
- Waiting on the owner meanwhile: Cloud Billing check (about $10 should show against the trial credits).

## Goal

Remove the judging bottleneck for the next four weeks. Judge every experiment with **Gemini 4 Neon** on
Vertex AI, paid from the Google trial credits, instead of with the Claude CLI judge, which uses about
half a subscription session per judging. The credits are about **A$330** (roughly US$210–220 at ~0.65;
check the rate) and end **2026-12-30**.

All $ figures in this plan are **US dollars** (Google's prices are in USD) unless marked A$.

The owner's split (2026-12-02):
- **Neon = task-to-task feedback.** Every experiment gets a Neon judging.
- **Opus (judge v1, CLI) = checkpoint feedback.** After each complete implementation, one Opus judging
  confirms it against the c6 baseline.
- After the trial, the agent is judged by Opus again to see how far it moved from c6.

Neon is a **new, separate frozen judge** (working name `neon-v1`). It never replaces v1, and its scores
are never compared with v1's.

**v0.3–v0.4 (owner, 2026-12-02): two candidates.** The owner's concern is cost and time per judging, and
this is an intermittent judge, so the smaller **Gemini 4 Hydrogen at thinking MEDIUM** (`hydrogen-v1`) is
tried, with **Neon at MEDIUM** (`neon-v1`) as the fallback. The owner decides from the step-4 reports which
one finishes calibration (decision 9). Below, "Neon" in steps 5–8 means whichever judge is chosen.

## Context (checked 2026-12-02)

- **The model.** Gemini 4 Neon, released 2026-11-18, model id `gemini-4-neon`. Google calls it a fast
  reasoning model, between Gemini 4 Hydrogen and Carbon.
  - Reported price (news and blog sites, not yet Google's own page): $3 per 1M input tokens, $15 per 1M
    output tokens (thinking included), $0.15 per 1M cached input. Opus 5.5 is $4 / $20.
  - `thinking_level` LOW / MEDIUM / HIGH (the default) / XHIGH, a 1M-token context, and up to 65,536
    thinking + output tokens per answer.
  - Benchmarks: ahead of Opus 5.5 on Artificial Analysis's intelligence index (61 vs 59). No published
    test of it as a writing judge.
- **The second candidate (checked 2026-12-02).** Gemini 4 Hydrogen, Vertex model id `gemini-4-hydrogen`
  (confirmed on the project by step 3c).
  - Google's Vertex AI pricing page (global endpoint): **$1.50 input / $7.50 output (thinking included) /
    $0.075 cached input** per 1M tokens, half of Neon's. The page also shows unlabeled Hydrogen rows
    ($2.70 / $13.50 and $0.75 / $3.75), probably other service tiers: the owner checks the labels.
  - Artificial Analysis intelligence index: Hydrogen 54, Neon 61, Opus 5.5 59. Per task it reports
    Hydrogen about 2.5× cheaper and faster than Neon at the same level.
  - Estimate at MEDIUM, if it thinks about as long as Neon did at MEDIUM (14.3k tokens): **~$0.19 a call,
    ~$6.3 a judging**, half of Neon's $12.6, and likely faster. Smaller models sometimes think longer:
    step 3c measures it. Range to expect: $5–10 a judging. (At HIGH it would have been ~$10.6, barely
    below Neon at MEDIUM: one reason for v0.4.)
  - **Measured in step 3c:** 13.8k thinking tokens (about Neon's), **$0.18 a call, 114 s** → about
    **$6.1 per judging** (34 calls), ~20 min at --jobs 3.
  - Risk: a weaker judge may miss subtle problems (mix-ups, overclaims) and squeeze the scores together,
    which would mean more close calls (decision 5) and more disagreements with Opus (decision 6).
- **Access probe, 2026-12-02: WORKS.** One tiny call on the judge's project (location `global`,
  google-genai 2.8.0, thinking HIGH, JSON schema): it answered `{"ok": true, "word": "neon"}`,
  `model_version` gemini-4-neon, finish STOP. 216 input, 24 output and 104 thinking tokens, about $0.003.
  No quota request was needed, unlike Claude on Vertex.
- **The pipeline already has a slot for it.** `grading_panel.py v2-run` takes `--backend`.
  - `BACKENDS = {"claude-cli": ..., "vertex": ...}`. A backend is `fn(prompt, schema) -> (answer, facts)`.
  - The Vertex Opus backend (commit 4d6da53, blocked on quota) already brought `Budget` /
    `--max-usd`, `StopRun`, and a `usd` figure in each answer file.
  - `v2-check`, `v2-merge`, `checkpoint` and `noise` read answer files and don't care which backend
    wrote them.
- **Things to change.**
  - `judge_version()` writes `JUDGE_MODEL` (claude-opus-5-5) for every backend, so the model has to
    become per-backend.
  - `judge_label` prints "SDK" only for `vertex`.
  - `VERTEX_LINE` in eval_checkpoints.py marks only `vertex` judgings as trial-credit runs.
- **Checkpoints need no change.** `checkpoint --frozen-judge <name>` already checks against
  `judge-<name>.json`, and `compare` refuses across judges. So Neon checkpoints and v1 checkpoints can't
  be mixed by mistake.
- **Cost, measured in step 3 (2026-12-02)**, one call on seek-94890841: input 29.1k tokens (0 cached),
  answer ~4.5k tokens.
  - MEDIUM: 14.3k thinking tokens, **$0.37 a call, 162 s** → about **$12.6 per judging** (34 calls), ~30 min
    at --jobs 3.
  - HIGH: 31.5k thinking tokens, **$0.63 a call, 298 s** → about **$21 per judging**, ~55 min at --jobs 3.
  - Both are above the draft's guesses ($6–9 and $10–14): thinking is longer than assumed. Implicit caching
    gave 0 cached tokens on these two lone calls; a 34-call run will show whether it hits (at most ~$0.07 a
    call).
- **The credits pay for both judging and letter writing.** A dev writer run (17 letters) is about $4.
  With $150 for Neon, about $60–70 is left for writer runs (~15 runs). At MEDIUM, $150 buys about 11
  judgings: 3 for calibration, ~8 for experiments (fewer if the HIGH retry is needed: 3 × ~$21).
- **Self-preference risk.** The letters are written by Gemini 3.1 Pro. Judges tend to favour their own
  model family's writing. That's why the calibration compares Neon with Opus letter by letter, and
  every finished implementation is confirmed by Opus.

## Constraints (what not to touch)

- Judge v1, `judge-v1.json`, the standard, the worked examples, `JUDGE_SYSTEM` and `JUDGE_TASKS` stay
  exactly as they are. Neon reads the **same text**, so its standard, instructions and examples hashes
  match v1's. Only the backend and model differ.
- The `claude-cli` and `vertex` backends keep working unchanged, and their tests stay as they are.
- c6 stays the v1 baseline. `checkpoints.jsonl` is only appended to.
- The test split stays closed: only dev letters are judged.
- The judge never gets the repo, only the prompt.
- No fallback model: an answer from any model other than the one the run asked for (`gemini-4-neon` or
  `gemini-4-hydrogen`) is a failed judge, and a fresh one is tried.
- The Neon judge as built in step 2 stays the default: `--backend gemini` with no `--model` is still
  Neon at MEDIUM, and step 2's tests stay as they are.
- No app code changes. The judge is eval tooling, outside `app/llm/client.py`, and its spend stays out
  of `llm_usage` (as agreed for Vertex: otherwise one judging would hit the app's $5/day cap).
- Public repo: panels, answers and prompts stay in gitignored `evals/panels/` and `evals/work/`. Only
  `judge-neon-v1.json` / `judge-hydrogen-v1.json` (hashes only), code and docs get committed. The GCP project id stays in .env.
- Every paid run needs the owner's go-ahead.

## Decisions for the owner

1. **Name.** AGREED (owner, 2026-12-02): `neon-v1` (file `evals/results/v2/judge-neon-v1.json`, backend `gemini`).
2. **Thinking level.** AGREED (owner, 2026-12-02): **MEDIUM**, with the single HIGH retry below. Neon is the
   between-checkpoints judge, so it needs to be consistent and cheap more than it needs to be the best;
   every finished implementation is still confirmed by Opus. MEDIUM should cut cost and time.
   - The smoke test (step 3) measures MEDIUM against HIGH on the same letter before calibration starts.
   - The level is fixed **before** calibration. Agreed now, in advance: if MEDIUM fails the decision-4
     bar, calibration is run once more at HIGH. Nothing else is changed, and XHIGH is never tried.
   - The level goes into the judge's version record (`effort`), so a change shows as drift.
3. **Caching.** AGREED: **implicit caching only**. Gemini caches repeated prompt starts by itself,
   so this needs no code; each answer file records the cached token count. Explicit context caches add
   storage costs and code for a saving of about $0.07 a call.
4. **Pass bar.** AGREED: the same as for v1 and the Vertex judge. v1's stage-8 `v2-agreement`
   bars against the owner's labels, per half. Neon gets measured, not tuned: if it fails, we drop it
   and stay on v1. Its letter-by-letter match with Opus is reported for the owner to read; it doesn't
   decide pass or fail.
5. **Neon judgings per experiment.** AGREED: **one**. A second one is run only when the result is
   within the noise of the keep line (a close call), to avoid keeping noise.
6. **When Neon and Opus disagree.** AGREED: **Opus wins.** If Neon said "keep" and the Opus
   checkpoint says it's no better than c6, the change isn't kept, and the disagreement is logged here.
   Two disagreements in a row means we stop trusting Neon and look at why.
7. **Spend ceiling.** AGREED: `--max-usd` stays at $30 per run, plus a running total kept in this
   plan's Decision log. Ceiling for all Neon judging: **US$150** (owner, 2026-12-02), out of about
   US$210–220 of credits. That leaves about $60–70 for writer runs on the same credits. (v0.3: the
   US$150 covers all Gemini judging, Neon and Hydrogen together.)
8. **A second candidate: Gemini 4 Hydrogen at thinking MEDIUM.** AGREED (owner, 2026-12-02; HIGH in
   v0.3, changed to MEDIUM in v0.4 for cost). Name `hydrogen-v1` (file `judge-hydrogen-v1.json`), backend
   `gemini`, `--model gemini-4-hydrogen`. Its level is MEDIUM, the same constant as Neon's
   (`JUDGE_GEMINI_THINKING`), fixed before any Hydrogen call. It reads the same text as v1 and Neon and is
   measured against the same decision-4 bar.
9. **Choosing the judge.** AGREED (owner, 2026-12-02): **the owner decides** from the step-4 reports, by
   how good or bad the judging is. The decision-4 bar is reported in full, but a very minor miss may still
   be accepted for the cheaper judge. (This relaxes decision 4 for the choice between Gemini judges only.)
   - Order, AGREED (owner's idea, 2026-12-02; Claude agrees; the owner said go ahead with step 4): **Hydrogen alone
     first** (`hydrogen-rep-1`). A Neon judging (`neon-rep-1`) is run only if the owner isn't happy with
     Hydrogen. That saves ~$12.6 when Hydrogen is good enough: the yardstick is the owner's labels and
     c6's Opus judgings, which already exist, not a second Gemini model.
   - Suggested guardrail (Claude, for the owner to accept or not): before reading the reports, write down
     what counts as "minor". Suggested: missing the points-within count by one letter, or the
     missed-rows recall by one row, is minor; **missing any of the owner's untrue flags (TPR) is never
     minor**, since a judge that lets an invented claim through can't police the letters.
   - The last fallback is unchanged: Neon's agreed HIGH retry (decision 2), then stay on v1.
   - One judging is a screen, not the verdict: the chosen judge still gets three judgings and the full
     step-5 measure.
   - Outcome (2026-12-02): neither Gemini judge passes; the Neon HIGH retry is not run. See decision 10.
10. **Hydrogen as a screening judge.** AGREED (owner's idea, 2026-12-02; Claude agrees, with the guardrails
    below, all accepted by the owner). Hydrogen (`hydrogen-v1`, MEDIUM) gives a quick "are things looking
    good?" between runs **during** a task; **Opus (judge v1) is the only pass/fail judge**. The owner knows
    the two judges don't always agree, and that a change Hydrogen likes may not pass Opus. This replaces
    the Neon-as-experiment-judge split in the Goal.
    - **What Hydrogen can see** (hydrogen-rep-1 vs c6's six v1 graders, 17 dev letters, share of the owner's
      problems caught): no personal reason 100% (Opus 100%), weak examples 69% (67%), missed rows 85% at
      row level (95%, and it marks ~3.5 extra rows per grader against Opus's ~1.2), generic 73% (90%), mix-ups
      67% (92%). Points: mean 7.65 vs the owner's 7.31 (Opus 7.34), gap 0.82 (0.55), correlation 0.77 (0.83).
    - **What it can't see: untrue claims**, 25% (Opus 89%). A change that makes the writer cover more rows
      by stretching claims would look like an improvement to Hydrogen.
    - Guardrails, main:
      1. **Ignore Hydrogen's untrue numbers** entirely.
      2. **A change touching claims, evidence, or how hard the writer pushes to cover requirements goes to
         Opus before anything is built on it**, not at the end of the task.
    - Guardrails, secondary:
      3. **Compare Hydrogen only with Hydrogen**: a run against `hydrogen-rep-1` (and `hydrogen-rep-2`),
         never against c6 or any Opus number (it scores ~0.3 points above the owner).
      4. **Never in a checkpoint.** Checkpoints stay Opus / v1 only; Hydrogen results are notes in the
         task's plan.
      5. **Noise first.** Until step 4b measures it, a Hydrogen mean change under ~0.5 points is no signal.
      6. **Check its direction each time Opus runs**: did Hydrogen's verdict match? Decision 6 applies as
         is: two disagreements in a row, stop trusting it and look at why.
      7. **Frozen** (`judge-hydrogen-v1.json`): every screen is the same judge; `--judge hydrogen-v1`
         refuses a changed SDK, standard, instructions or examples.
    - Cost: ~$5 and ~10 min a screen (17 letters × A and B); one grader ~$2.40 but noisier. The US$150
      ceiling (decision 7) leaves room for ~25 screens. After 2026-12-30 each screen is real money.

## Steps

### Step 0. Access probe. PAID, about $0.003. DONE 2026-12-02
See Context. Neon answers on the judge's project with structured JSON at thinking HIGH.

### Step 1. Baseline test count. Free. DONE 2026-12-02
Full suite before any code: **2330 passed** (113 s), with the owner's uncommitted judge-noise work in the
working tree.

### Step 2. Build the `gemini` backend. Free (code + tests with a fake client). DONE 2026-12-02
**Result:** grading_panel.py: `run_gemini(prompt, schema, thinking=None)`, `gemini_cost`, `gemini_tokens`,
`JUDGE_GEMINI_MODEL` / `JUDGE_GEMINI_THINKING` ("medium") / `JUDGE_MODELS` / `PAID_BACKENDS`,
`JUDGE_PRICES["gemini-4-neon"] = (3.00, 15.00, 3.00, 0.15)` (Google's Vertex AI pricing page, global
endpoint, 2026-12-02; its $3.75 cache write starts 2027-01-12, after the trial, so a write is priced as
input), `backend_version("gemini")` = `google-genai 2.8.0`, `BACKENDS["gemini"]`, and `v2-run --thinking
low|medium|high` (gemini only, refused for the Claude backends; the level reaches the call and the judge's
`effort`, so another level is another judge). `--max-usd` and the "SDK" label cover both paid backends.
Errors: 429 / 408 / 5xx / network → a 20 s wait, then `JudgeError` (a fresh judge); any other 4xx, an ADC
error or no project → `StopRun`. eval_checkpoints.py: `TRIAL_BACKENDS = ("vertex", "gemini")` for the
trial-credit line (that hunk only; the owner's judge-noise edits in the file stay unstaged). Full suite
**2360 passed** (2330 + 30 new: 29 in test_grading_panel_v2.py, 1 in test_eval_checkpoints.py). No
existing test changed, skipped or loosened.

- `run_gemini(prompt, schema)` in grading_panel.py. It uses google-genai (already installed).
  - Client: `genai.Client(vertexai=True, project=GOOGLE_CLOUD_PROJECT, location=JUDGE_GEMINI_LOCATION
    or "global")`.
  - Request: `system_instruction=JUDGE_SYSTEM`, the prompt unchanged as the user content,
    `response_mime_type="application/json"`, `response_json_schema=schema`,
    `thinking_level` from one constant (`JUDGE_GEMINI_THINKING`, set by decision 2; a `--thinking`
    flag on v2-run only for the step-3 comparison), `max_output_tokens=65536`, no temperature
    (Google's advice for Gemini 3+).
- **Checks.**
  - `finish_reason` must be STOP. MAX_TOKENS, SAFETY, RECITATION and the like → `JudgeError` (a fresh
    judge).
  - `model_version` must be `gemini-4-neon`.
  - The JSON must parse to an object.
- **Errors.**
  - 429, 5xx or a network error → `JudgeError` after a short backoff.
  - 400, 401, 403, 404, or missing ADC or project → `StopRun`.
- **Facts saved in the answer's judge block:** seconds, tokens (input, cached, output, thinking), `usd`,
  response id.
- `JUDGE_PRICES["gemini-4-neon"]` from Google's pricing page (date noted).
- `JUDGE_MODELS = {"claude-cli": "claude-opus-5-5", "vertex": "claude-opus-5-5", "gemini":
  "gemini-4-neon"}`. `judge_version()` records the backend's model. `backend_version("gemini")` =
  `google-genai X.Y.Z`, so an SDK upgrade shows as drift.
- `--max-usd` applies to every paid backend (`vertex`, `gemini`). `judge_label` prints "SDK" for
  both. The trial-credit line in eval_checkpoints.py covers `gemini` judgings too.
- **Tests:**
  - The request shape: same text, system prompt, schema, the thinking level; the level is recorded
    as the judge's `effort`.
  - Each bad answer → JudgeError with its cost counted.
  - Each SDK error → StopRun or not.
  - Cost per token kind; the spend cap.
  - A gemini judging is never v1 or v1-vertex, but can itself be frozen.
  - claude-cli and vertex unchanged.

### Step 3. Smoke test: two judge calls, MEDIUM and HIGH. PAID, about $0.70. DONE 2026-12-02 ($1.00)
**Result:** both calls answered first time (`gemini-4-neon`, finish STOP), both answers pass `v2-check`,
and the version line matched v1's hashes (standard a1b0d9de, instructions 2ddb9aa8, examples f78725e7).
The schema was accepted as is.

| level | thinking tok | output tok | input tok (cached) | $ | s | points | checklist N | addressed | doubts |
|---|---|---|---|---|---|---|---|---|---|
| MEDIUM | 14,329 | 4,497 | 29,147 (0) | 0.370 | 162 | 5.2 | 5 | 9 / 19 | 0 |
| HIGH | 31,499 | 4,410 | 29,147 (0) | 0.626 | 298 | 3.7 | 7 | 8 / 19 | 2 |

For reading only (one letter, one call each; noise is up to 1.5 points a letter): v1 (Opus) graders gave
this letter 5.2–7.2 across its judgings (rep-1..3, v1-dev, pts-check-1). MEDIUM's 5.2 is inside that
range, HIGH's 3.7 is below it. Nothing here argues for HIGH at 1.7× the cost.

`v2-run neon-smoke-med --backend gemini --thinking medium --only seek-94890841 --graders A --jobs 1
--max-usd 2`, then the same at `--thinking high` on a second panel (`neon-smoke-high`). Both are new
panels of dev-agent-v1, same letter.
- Confirms each answer validates (`v2-check`) and the tokens and cost are sensible.
- Shows thinking tokens, cost and seconds at each level. Those numbers replace the estimates in Context.
- The owner confirms decision 2 with them, then checks Cloud Billing: the calls show against the credits.

### Step 3b. Build `--model` for Hydrogen. Free (code + tests with a fake client).
- `JUDGE_GEMINI_MODELS = ("gemini-4-neon", "gemini-4-hydrogen")`. `JUDGE_GEMINI_MODEL` stays
  `gemini-4-neon`, the default. Both use `JUDGE_GEMINI_THINKING` ("medium"; decisions 2 and 8), so no
  per-model level is needed.
- `v2-run --model {gemini-4-neon, gemini-4-hydrogen}`: gemini only (refused for claude-cli and vertex, as
  `--thinking` is).
- `run_gemini(prompt, schema, thinking=None, model=None)`: sends the model asked for; the answer's
  `model_version` must be that model. `gemini_cost(usage, model)` prices by model.
- `JUDGE_PRICES["gemini-4-hydrogen"] = (1.50, 7.50, 1.50, 0.075)` (Vertex pricing page, global, 2026-12-02;
  no cache-write premium before 2027-01-12, so a write is priced as input).
- `judge_version(..., model=None)` records the model asked for; so `--judge neon-v1` and `--judge
  hydrogen-v1` each refuse the other (the model differs; the effort is the same).
- `cmd_v2_run` passes `model` and `thinking` to the backend (functools.partial) only when given, so the
  step-2 fakes and default runs are untouched.
- **Tests:** the model reaches the call and the version; both run at MEDIUM unless `--thinking` says
  otherwise; Hydrogen's cost per token kind; an answer from the other Gemini model → JudgeError with its cost;
  `--model` refused for the Claude backends; a pinned `hydrogen-v9` and `neon-v9` refuse each other and a
  different level; an unknown model is refused by argparse. Every existing test unchanged.
- Full suite passes; record the count here. Commit (this task's files only), then STOP for the owner.

**Result (2026-12-02): DONE.** Full suite **2371 passed** (2360 + 11 new, all in
test_grading_panel_v2.py). Built as above: `JUDGE_GEMINI_MODELS`, the Hydrogen price row,
`run_gemini(..., model=None)` (an unknown model stops the run before any call), `gemini_cost(usage,
model)`, `judge_version(..., model=None)`, `v2-run --model` (gemini only). One test helper changed:
`gemini_args` gained an optional `model=None`, so every existing test sends what it sent before. No
test deleted, skipped or loosened. No model was called.

### Step 3c. Hydrogen smoke test: one judge call at MEDIUM. PAID, about $0.20.
`v2-pack hydrogen-smoke-med dev-agent-v1 --only seek-94890841`, then `v2-run hydrogen-smoke-med --backend
gemini --model gemini-4-hydrogen --only seek-94890841 --graders A --jobs 1 --max-usd 2`, `v2-check
hydrogen-smoke-med --graders A`, `v2-merge hydrogen-smoke-med --graders A`.
- Confirms the model id and that it's enabled on the project (a 403/404 stops the run at $0: then fix the
  model id from Model Garden, or drop Hydrogen).
- Adds a Hydrogen row to step 3's table (thinking, output, cost, seconds, points), next to Neon's on the
  same letter. Its measured cost replaces the estimate in Context and feeds decision 9.

**Result (2026-12-02): DONE ($0.18).** Answered first time by `gemini-4-hydrogen` (finish STOP), valid
(`v2-check`), the same hashes as v1 (standard a1b0d9de, instructions 2ddb9aa8, examples f78725e7).

| judge | thinking tok | output tok | input tok (cached) | $ | s | points | checklist N | addressed | doubts |
|---|---|---|---|---|---|---|---|---|---|
| Neon MEDIUM | 14,329 | 4,497 | 29,147 (0) | 0.370 | 162 | 5.2 | 5 | 9 / 19 | 0 |
| Neon HIGH | 31,499 | 4,410 | 29,147 (0) | 0.626 | 298 | 3.7 | 7 | 8 / 19 | 2 |
| **Hydrogen MEDIUM** | 13,846 | 4,160 | 29,144 (0) | **0.179** | **114** | **1.7** | 5 | 7 / 19 | 0 |

For reading only (one call; noise is up to 1.5 points a letter, and v1 gave this letter 5.2–7.2):
- Hydrogen scored the letter lower, and the gap is three findings, all found by at least one Neon call:
  - it marked R12 (written and verbal communication) and R13 (systematic problem-solving, engineering
    standards) as missed, both high. Neon HIGH also missed R13, and raised R12 as a checklist doubt.
  - it found a second low mix-up (.NET/C++/Linux tacked on), which is the same sentence Neon flagged once.
- The other findings match Neon's, with the same quotes: R5 and R10/R11 missed, no personal reason (low),
  generic (low), D2a/D2d/D4b/D7a N; no untrue claim. It listed 11 claims to Neon's 15 (all supported).
- So it is stricter on this letter, not sloppier. Whether that strictness is right is what step 4
  measures against the owner's labels.

### Step 4. Hydrogen first, then calibration. PAID: ~$5–10 (Hydrogen), ~$12.6 more only if Neon is needed.
1. **One calibration judging of Hydrogen** on the baseline letters (dev-agent-v1, 17 letters × graders A
   and B), `--max-usd 30`:
   - `v2-pack hydrogen-rep-1 dev-agent-v1`, `v2-run hydrogen-rep-1 --backend gemini --model gemini-4-hydrogen
     --jobs 6` (MEDIUM, the default).
   - `--jobs 6` halves the wall time at the same cost. If 429s appear, re-run the same command (only failed
     files are redone) or drop to `--jobs 3`. `v2-check hydrogen-rep-1` after it.
   - Check the packing first: the panel must hold the same 17 dev letters as c6's rep-1..3.
2. **Measure it against the decision-4 bar, grader by grader.** `v2-agreement` refuses ab-mean merges
   (judge-noise plan step 2), so each grader is merged and measured alone, the same one-grader shape as v1's
   `pts-cal-2`:
   - `v2-merge <tag> --graders A`, then `v2-agreement <tag> dev-agent-v1 --half calibration` and `--half
     check`; keep each report (copy it aside before the next merge, which overwrites `judge-<tag>.json`).
   - The same with `--graders B`.
   - Last, `v2-merge <tag> --estimator ab-mean`: the file the checkpoints read (c6's shape).
   - Before relying on it, check that a one-grader merge of an A+B panel works and the final ab-mean merge
     is the same as a direct one. If `--graders A` refuses an A+B panel, the fix (letting `v2-agreement`
     read ab-mean files, open since judge-noise step 2) is a small free code step, done first with tests.
   - Also, for the owner to read: the A/B mean per letter beside c6's three v1 judgings, where the two
     disagree most (with the judge's quotes), time and cost per judging, and the cached-token share.
3. **The owner decides** (decision 9): Hydrogen, or a Neon judging (`neon-rep-1`, run and measured the same
   way, ~$12.6) and then a choice between the two. Logged here.
4. **Finish calibration** of the chosen judge: `<name>-rep-2` and `<name>-rep-3` the same way (two more
   judgings: ~$10–20 for Hydrogen, ~$25 for Neon), each measured as in 2.

**Result, Hydrogen (2026-12-02): FAILED. $4.77, about 10 minutes.**
- **The run:** `hydrogen-rep-1`, the same 17 dev letters as c6's rep-1..3, answer key v2, `--jobs 6`.
  - All 34 calls answered first time by `gemini-4-hydrogen`; `v2-check` valid; no 429s.
  - Per call: $0.14, 102 s on average (195 s at most), 10.9k thinking tokens (6.7k–15.6k).
  - Implicit cache: 22% of input tokens cached.
- **Per grader, against the owner's labels** (`v2-merge --graders A|B`, then `v2-agreement --half`; reports
  kept in `evals/panels/hydrogen-rep-1/per-grader/`). v1 alongside: c6's rep-N (+ key2-rep-N for the
  6 re-judged letters), the same labels and bar, computed in memory (nothing written):

| judge | half | points within ±1 | mean gap (guess) | owner's missed rows caught | untrue TPR | bar |
|---|---|---|---|---|---|---|
| Hydrogen A | calibration | 7/8 | 0.45 (1.16) | 4/4 | **1/3** | fail 1 |
| Hydrogen A | check | 4/9 | 1.04 (0.73) | 7/9 (+2 judge-only) | **0/3** | fail 4 |
| Hydrogen B | calibration | 6/8 | 0.73 (1.16) | 4/4 | **1/3** | fail 2 |
| Hydrogen B | check | 7/9 | 1.02 (0.73) | 7/9 (+5 judge-only) | **1/3** | fail 4 |
| v1, 6 graders (rep-1..3 × A, B) | calibration | 5–8 / 8 | 0.44–0.86 | 4/4 each | 16/18 | 3 of 6 pass |
| v1, 6 graders | check | 6–8 / 9 | 0.30–0.73 | 7–9 / 9 | 16/18 | 1 of 6 pass |

- **What failed:** finding untrue claims. Hydrogen caught **3 of the owner's 12** untrue flags (both
  graders, both halves) where v1 caught **32 of 36**. Every flag it missed is a low-level stretch, e.g.
  a general claim about learning new tools on one's own, or an AWS testing claim the profile doesn't back: the
  subtle overclaims the writer experiments are about. On the check half its points are further from the
  owner's than the constant guess.
- Even v1 graded alone often misses the bar (one grader is noisier than a panel). But v1's misses are
  a point here and there, while Hydrogen's untrue recall (25% vs 89%) is a different class: by decision 9's
  guardrail this is not minor.
- **A+B mean vs c6** (`v2-merge --estimator ab-mean`, the checkpoint shape): mean 7.65 vs c6's 7.34. Its
  biggest gaps are where it missed untrue claims (+1.7 to +2.4 on seek-95205206, seek-95085104,
  seek-95220951) and the smoke letter (−2.9 on seek-94890841, the two rows it marks missed). It would
  reward letters that overclaim.
- Beyond untrue claims, on the check half it also missed some owner problems (low mix-ups on two letters,
  a high missed row, a high weak example) and was stricter than the owner on missed rows on the smoke
  letter. The calibration half alone was about as good as v1.

**Neon screen (2026-12-02, owner's go-ahead): FAILED. $3.89.** Instead of a full `neon-rep-1` judging
(~$10–13), only the 6 letters with owner untrue flags were judged first (`v2-pack neon-rep-1
dev-agent-v1`, then `v2-run neon-rep-1 --backend gemini --only <6 keys> --jobs 6 --max-usd 8`): untrue
recall is what failed Hydrogen. Re-running the same command without `--only` would judge the other 11
letters (22 calls) and nothing twice.
- 12 calls, all first time, `gemini-4-neon` at MEDIUM: $0.32 a call, 144 s, 13.3k thinking, 8% cached.
- Measured in memory (a merge needs all 17 letters; the same scorer and labels, nothing written), on the 6
  letters, per grader. The accepted-flags list is empty, so every owner flag is the owner's own:

| judge | letters' flags caught | points within ±1 | mean gap |
|---|---|---|---|
| **Neon A / B** | **2/6, 2/6** | 2/6, 2/6 | 1.67, 1.59 |
| Hydrogen A / B | 1/6, 2/6 | 4/6, 4/6 | 0.92, 1.21 |
| v1 rep-1..3 (6 graders) | 6, 6, 5, 4, 6, 5 of 6 (32/36) | 3–5 / 6 | 0.50–1.08 |

- Both Neon graders caught seek-95085104 and seek-95140202 and missed the same four: seek-95158567,
  seek-95205206, seek-95260505, seek-95364016. On each it read the claim and labelled it **supported**
  (the learning-on-one's-own claim it did not list as a claim at all). So the miss is systematic, not
  noise: both Gemini models read these low-level stretches as backed by the profile, where the owner and
  Opus do not.

### Step 4b. Hydrogen as a screening judge (v0.5, decision 10).
1. **Freeze.** Free. DONE 2026-12-02: `evals/results/v2/judge-hydrogen-v1.json`, the version every
   `hydrogen-rep-1` call recorded (checked: no drift with today's code under the project's `.venv`;
   google-genai 2.8.0, as in requirements-lock.txt). The Windows Store `python` on PATH has 2.10.0, so a
   screen run with it would be refused: always use `.venv\Scripts\python.exe`.
2. **Noise judging.** PAID, ~$5 (owner's go-ahead, 2026-12-02). A second Hydrogen judging of the same
   letters, so Hydrogen's run-to-run noise is known before any small change is read:
   - `v2-pack hydrogen-rep-2 dev-agent-v1`, then `v2-run hydrogen-rep-2 --backend gemini --model
     gemini-4-hydrogen --judge hydrogen-v1 --jobs 6 --max-usd 10`, `v2-check`, `v2-merge --estimator ab-mean`.
   - Measured in memory against `hydrogen-rep-1` (not with `letter_lab.py noise`, which writes c6's
     `noise-dev-agent-v1.md`): the split-mean difference, the per-letter difference of the A+B means, and
     how often a letter moves by more than 1 point. This sets the "no signal" line of guardrail 5.

   **Result (2026-12-02): DONE. $4.17**, 34 calls all first time, 112 s a call on average (328 s at most),
   `--judge hydrogen-v1` matched; `v2-check` valid; merged ab-mean (mean 7.78, rep-1 7.65). Opus beside it
   is c6's three v1 judgings (3 pairs), the same letters:

   | between two judgings | split mean moves | letter moves (mean / median / max) | letters moving >1 |
   |---|---|---|---|
   | **Hydrogen A+B** (rep-1 vs rep-2) | **+0.13** | 0.49 / 0.30 / **2.90** | 1 of 17 |
   | Opus A+B (3 pairs) | −0.01 to −0.02 | 0.35–0.44 / 0.25–0.38 / 1.00–1.50 | 0–1 |
   | Hydrogen one grader (A, B) | −0.05, **+0.30** | 0.62, 0.46 / 0.25, 0.00 / 4.30, 1.50 | 3, 3 |
   | Opus one grader (6 pairs) | −0.12 to +0.10 | 0.31–0.56 / 0.00–0.50 / 1.00–2.00 | 0–2 |

   - **Mostly like Opus, with rare big swings.** Of the +0.13, almost all is one letter (seek-95260505,
     5.45 → 8.35; the owner gives it 5.2). In rep-1 grader A caught its untrue claim (one of Hydrogen's 3
     catches) and both graders marked the high row R4 missed; in rep-2 neither did. Without that letter the
     other 16 moved −0.05. So Hydrogen's points jump when an untrue or high missed-row finding comes and
     goes, which is guardrail 1's blind spot showing up as noise.
   - **Flags that flip between runs** (letters out of 17): generic 5 (A) and 2 (B), against Opus's ~1;
     weak example 1 / 1, mix-up 1 / 0, missed rows 0.2–0.3 per letter (Opus 0.1–0.2). Hydrogen's generic
     flag is the least stable; read it loosely.
   - **What this means for a screen** (Claude's suggestion, for the owner to confirm; until then guardrail 5's
     agreed ~0.5 stands):
     - Use **A+B screens**: one grader moved the mean by 0.30 on its own.
     - On an A+B screen, a mean change under **~0.3** (about twice the +0.13 measured) is no signal.
     - Read the per-letter changes too: if one or two letters carry the change, it is no signal; a real
       change moves most letters a little the same way.
     - One pair is a rough estimate; each later screen that repeats a baseline sharpens it.
3. **The working rhythm** during a task (replaces step 7's Neon rhythm):
   - Each change to try: one Hydrogen screen of the task's dev run (`v2-run <tag> --backend gemini --model
     gemini-4-hydrogen --judge hydrogen-v1`, ab-mean merge), compared with `hydrogen-rep-1/-2`. A note in the
     task's plan; no checkpoint.
   - A change touching claims, evidence or coverage pressure: an Opus judging before building on it.
   - A finished implementation: the usual Opus judging (`v2-run --judge v1`), checkpoint and `compare`
     against c6; log whether Hydrogen's direction agreed (decision 6).
   - The Gemini spend running total goes in this Decision log after each screen (decision 7).

Steps 5–6 (calibrating and freezing a Gemini **pass** judge with a Neon baseline checkpoint) are not run:
no Gemini judge passed step 4. Step 7 is replaced by step 4b.3. Step 8's end-of-trial Opus judging stands.

### Step 5. Measure it. Free.
- `v2-agreement` of each judging against the owner's labels (answer key v2), per half, against the
  decision-4 bar.
- `letter_lab.py noise --set v2 dev-agent-v1` over the three judgings: is Neon's noise like v1's (≤1.5
  points a letter)?
- **Neon vs Opus on the same 17 letters** (c6's three v1 judgings), for the owner to read:
  - Split means, and the per-letter gap.
  - Whether the two rank the letters the same way (rank correlation).
  - Self-preference check: does Neon score above the owner's labels where Opus doesn't?
- Owner decides: keep Neon as the experiment judge, or stay on v1 for everything.

### Step 6. Freeze and Neon baseline. Free.
If kept:
1. Write `evals/results/v2/judge-neon-v1.json` (version hashes, the three runs, the step-5 numbers).
2. Add the Neon baseline checkpoint: `letter_lab.py checkpoint --set v2 dev-agent-v1 --judge
   neon-rep-1 --judge neon-rep-2 --judge neon-rep-3 --frozen-judge neon-v1 --experiment baseline
   --kept` (the next free checkpoint id, c7).
3. Update CLAUDE.md (the eval/judge rules: Neon for experiments, v1 for confirming, the deadline) and
   PROGRESS.md.

### Step 7. The working rhythm, until 2026-12-30.
- Every experiment: one Neon judging (decision 5), then
  `checkpoint --frozen-judge neon-v1 ... --kept|--not-kept` and `compare` against the Neon baseline or
  the last kept Neon checkpoint.
- After each complete implementation (one or more kept experiments that make a finished change): one
  Opus judging (`v2-run --judge v1`, CLI), a v1 checkpoint, and `compare` against c6. Disagreements go
  to the Decision log (decision 6).
- The Neon spend running total goes in the Decision log after each run (decision 7).

### Step 8. End of the trial. By 2026-12-30.
- Last Neon judging before the credits end.
- A full Opus judging of the final agent (three judgings, like c6, if the session budget allows; one at
  least), compared with c6. That is the real measure of the month's progress.
- Owner decides what happens after: Neon at real money (the per-judging cost measured in step 4) or
  back to v1 only.

## Done when

- [x] Access probe passed (step 0).
- [x] Step 1 baseline count recorded; the ENTIRE suite passes after the code (no paid call in any test).
- [x] New tests for the gemini backend (step 2 list); no existing test weakened (none deleted, skipped,
      xfailed or loosened; any changed test listed here with its reason).
- [ ] Smoke test passed; billing shows it against the credits.
- [x] Step 3b: `--model` for Hydrogen built and tested; the full suite passes (2371); committed.
- [x] Step 3c: Hydrogen smoke call passed at MEDIUM (model id confirmed, cost measured: $0.18, 114 s).
- [x] Step 4: `hydrogen-rep-1` (and `neon-rep-1` if needed) judged and measured per grader; the owner's
      choice recorded (decisions 9–10: neither passes; Hydrogen kept as a screening judge).
- [x] Step 4b.1: `judge-hydrogen-v1.json` frozen and committed.
- [x] Step 4b.2: `hydrogen-rep-2` judged; Hydrogen's noise in this plan.
- [x] CLAUDE.md "Now" + PROGRESS.md say how judging works now (Hydrogen screens, Opus decides).
- ~~Three calibration judgings done, the step-5 numbers here~~ / ~~Neon baseline checkpoint~~: not run
  (v0.5, no Gemini pass judge).
- [ ] End-of-trial Opus judging done and compared with c6.
- [ ] `git diff --cached` checked for private data before each commit (the hooks also run).

## Manual checks (the owner)

- [ ] Google's Vertex pricing page: Gemini 4 Neon input / output / cached prices on the global endpoint
      (for `JUDGE_PRICES`; the $3 / $15 / $0.15 above are from news sites).
- [ ] Google's Vertex pricing page: Gemini 4 Hydrogen's prices on the global endpoint (for `JUDGE_PRICES`),
      and what the unlabeled Hydrogen and Neon rows are (other tiers?).
- [ ] Cloud Billing after the smoke test: Neon is paid from the trial credits, and how much credit is left.
- [ ] The credit balance in the billing currency (A$) and today's A$→US$ rate, to confirm the ~US$210–220
      figure.
- [ ] Optionally, a budget alert on the billing account at about A$280, so the credits can't be passed
      without notice.

## Deadline

The credits end **2026-12-30**. Neon judging after that is real money (the step-4 cost per judging).
The Claude CLI judge (v1) has no deadline.

## Decision log

- 2026-12-02: idea (owner): the Vertex Opus quota was denied again, so judge experiments with Gemini 4
  Neon on the trial credits for the next four weeks, keep v1 (Opus, CLI) for checkpoint feedback after
  each complete implementation, and judge with Opus again at the end.
- 2026-12-02: **access probe passed** (step 0): `gemini-4-neon` answers on the judge's project, about
  $0.003. Plan drafted (v0.1) for the owner's review.
- 2026-12-02: owner review: the credits are **A$330** (not US$350), so Neon judging is capped at
  **US$150**. Thinking level: owner suggests **MEDIUM** (cheaper and faster, fine for a between-
  checkpoints judge). Step 3 now measures MEDIUM vs HIGH; a single retry at HIGH is agreed in advance
  if MEDIUM fails calibration.
- 2026-12-02: **plan approved (v0.2)** (owner). Decisions 1–7 AGREED as recommended: `neon-v1` / backend
  `gemini`; thinking MEDIUM with one pre-agreed HIGH retry; implicit caching only; v1's agreement bars;
  one judging per experiment (two on a close call); Opus wins; $30 per run, US$150 in all. Also agreed:
  the trial-credit line in eval_checkpoints.py (`_vertex_lines`) covers `gemini` judgings too, staged
  on its own (only that hunk; the owner's uncommitted judge-noise edits in that file stay unstaged).
- 2026-12-02: **steps 1–2 done.** Baseline 2330; the `gemini` backend and 30 tests, suite 2360. Neon
  prices confirmed from Google's Vertex AI pricing page (the manual check can be ticked once the owner
  has looked too). Neon spend so far: **$0.003** (the probe). Next: the paid smoke test (step 3, about
  $0.70), with the owner's go-ahead.
- 2026-12-02: **step 3 done** (owner's go-ahead): smoke test at MEDIUM ($0.37, 162 s) and HIGH ($0.63,
  298 s), both valid, the same judge text as v1. Measured per judging: ~$12.6 MEDIUM, ~$21 HIGH (the draft
  guessed $6–9 / $10–14). **Neon spend so far: about $1.00** (estimated; Cloud Billing is the authority).
  Waiting on the owner: confirm decision 2 (MEDIUM) with these numbers, and check Cloud Billing.
- 2026-12-02: **decision 2 confirmed: MEDIUM** (owner, after the step-3 numbers). The owner's concern is
  cost and time per judging; a cheaper judge model (Gemini 4 Hydrogen) is being considered.
- 2026-12-02: **plan v0.3** (owner): test **Gemini 4 Hydrogen at thinking HIGH** head to head with Neon at
  MEDIUM, because this is an intermittent judge and cost and time matter most. Decision 8 AGREED
  (`hydrogen-v1`, HIGH, fixed before any call); decision 9 (the choice rule) PROPOSED, for the owner to
  confirm before step 4. New steps 3b (`--model`, free), 3c (Hydrogen smoke, ~$0.30); step 4 is now one
  judging each, then two more of the chosen one. Found while planning: `v2-agreement` refuses ab-mean
  merges, so step 4 measures each grader alone (v1's pts-cal-2 shape) before the ab-mean merge. The US$150
  ceiling covers both models. Spend so far still about $1.00.
- 2026-12-02: **plan v0.4** (owner): Hydrogen runs at thinking **MEDIUM**, not HIGH (at HIGH it would cost
  about as much as Neon at MEDIUM). The owner decides the step-4 outcome from the reports; a very minor
  miss of the bar may still be accepted for the cheaper judge. Proposed (owner's idea, Claude agrees):
  Hydrogen alone first, Neon only if Hydrogen isn't good enough. Claude's suggested guardrail: define
  "minor" before reading, and never accept a missed untrue flag. Steps 3b, 3c and 4 updated.
- 2026-12-02: **step 3b done** (free): `v2-run --backend gemini --model gemini-4-hydrogen`, priced at
  Hydrogen's rates, recorded as its own judge (`hydrogen-v1` and `neon-v1` refuse each other). Suite 2371
  passed (11 new tests); no paid call.
- 2026-12-02: **step 3c done** (owner's go-ahead): one Hydrogen call at MEDIUM, $0.18, 114 s, valid,
  model id `gemini-4-hydrogen` confirmed. About $6.1 a judging (Neon MEDIUM ~$12.6). It scored the letter
  1.7 (Neon MEDIUM 5.2, v1 5.2–7.2): stricter on two rows Neon also questioned. Gemini spend so far about
  $1.18. Waiting on the owner: the step-4 order (decision 9) and the go-ahead for step 4.
- 2026-12-02: **step 4, Hydrogen judged** (owner's go-ahead; order agreed): `hydrogen-rep-1`, 34 calls, $4.77,
  ~10 min. **Failed the bar**: untrue TPR 3/12 across both graders (v1: 32/36 on the same bar and labels);
  check-half points gap worse than the constant guess. Not minor (decision 9). Gemini spend so far about
  $5.95. Waiting on the owner: one Neon judging (~$10-13) or stay on v1.
- 2026-12-02: **Neon untrue screen** (owner's go-ahead): `neon-rep-1`, only the 6 owner-flagged letters,
  12 calls, $3.89. **Failed**: 4 of 12 flags caught (v1 32/36), the same four letters missed by both
  graders, each claim labelled supported. Gemini spend so far about $9.84. Waiting on the owner: stay on
  v1, or the Neon HIGH screen (~$7.50, decision 2's last retry).
- 2026-12-02: **plan v0.5** (owner's idea; Claude agrees with guardrails, all accepted by the owner): no Gemini
  pass judge; the Neon HIGH retry is not run. **Hydrogen is kept as a screening judge** during tasks and
  **Opus (v1) stays the only pass/fail judge** (decision 10). Frozen `judge-hydrogen-v1.json` (step 4b.1;
  free). Next: `hydrogen-rep-2` to measure Hydrogen's noise (~$5, owner's go-ahead).
- 2026-12-02: **step 4b.2 done** (owner's go-ahead): `hydrogen-rep-2`, 34 calls, $4.17. Hydrogen's split mean
  moved +0.13 between two judgings (Opus ≤0.02); without one letter whose untrue / high-row findings came
  and went, −0.05. Generic flags flip on 2–5 letters (Opus ~1). Suggested: A+B screens only, under ~0.3 is
  no signal, a change carried by one or two letters is no signal (owner to confirm). **Gemini spend so far
  about $14.01.**
