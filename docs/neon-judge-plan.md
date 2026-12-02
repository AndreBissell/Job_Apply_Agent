# Neon judge plan (branch `vertex-judge-test`)

Status: DRAFT v0.1 (2026-12-02), for the owner's review.

## Goal

Remove the judging bottleneck for the next four weeks. Judge every experiment with **Gemini 4 Neon** on
Vertex AI, paid from the Google trial credits (about $350 left, ending **2026-12-30**), instead of with
the Claude CLI judge, which uses about half a subscription session per judging.

The owner's split (2026-12-02):
- **Neon = task-to-task feedback.** Every experiment gets a Neon judging.
- **Opus (judge v1, CLI) = checkpoint feedback.** After each complete implementation, one Opus judging
  confirms it against the c6 baseline.
- After the trial, the agent is judged by Opus again to see how far it moved from c6.

Neon is a **new, separate frozen judge** (working name `neon-v1`). It never replaces v1, and its scores
are never compared with v1's.

## Context (checked 2026-12-02)

- **The model.** Gemini 4 Neon, released 2026-11-18, model id `gemini-4-neon`. Google calls it a fast
  reasoning model, between Gemini 4 Hydrogen and Carbon.
  - Reported price (news and blog sites, not yet Google's own page): $3 per 1M input tokens, $15 per 1M
    output tokens (thinking included), $0.15 per 1M cached input. Opus 5.5 is $4 / $20.
  - `thinking_level` LOW / MEDIUM / HIGH (the default) / XHIGH, a 1M-token context, and up to 65,536
    thinking + output tokens per answer.
  - Benchmarks: ahead of Opus 5.5 on Artificial Analysis's intelligence index (61 vs 59). No published
    test of it as a writing judge.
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
- **Cost estimate.** v1's prompt is ~25k tokens and its answer ~5k tokens plus thinking. At Neon's
  reported prices that is about **$0.30–0.40 per call, $10–14 per judging** (34 calls). Neon's real
  thinking length is unknown until the smoke test.
- **The credits pay for both judging and letter writing.** A dev writer run (17 letters) is about $4,
  so an experiment costs about $14–18 with its Neon judging.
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
- No fallback model: an answer from any model other than `gemini-4-neon` is a failed judge, and a fresh
  one is tried.
- No app code changes. The judge is eval tooling, outside `app/llm/client.py`, and its spend stays out
  of `llm_usage` (as agreed for Vertex: otherwise one judging would hit the app's $5/day cap).
- Public repo: panels, answers and prompts stay in gitignored `evals/panels/` and `evals/work/`. Only
  `judge-neon-v1.json` (hashes only), code and docs get committed. The GCP project id stays in .env.
- Every paid run needs the owner's go-ahead.

## Decisions for the owner

1. **Name.** Recommended: `neon-v1` (file `evals/results/v2/judge-neon-v1.json`, backend `gemini`).
2. **Thinking level.** Recommended: **HIGH**. It is Neon's default and matches v1's `effort high`.
   XHIGH would cost more and wouldn't be tried later as a fix: the level is fixed before calibration.
3. **Caching.** Recommended: **implicit caching only**. Gemini caches repeated prompt starts by itself,
   so this needs no code; each answer file records the cached token count. Explicit context caches add
   storage costs and code for a saving of about $0.07 a call.
4. **Pass bar.** Recommended: the same as for v1 and the Vertex judge. v1's stage-8 `v2-agreement`
   bars against the owner's labels, per half. Neon gets measured, not tuned: if it fails, we drop it
   and stay on v1. Its letter-by-letter match with Opus is reported for the owner to read; it doesn't
   decide pass or fail.
5. **Neon judgings per experiment.** Recommended: **one**. A second one is run only when the result is
   within the noise of the keep line (a close call), to avoid keeping noise.
6. **When Neon and Opus disagree.** Recommended: **Opus wins.** If Neon said "keep" and the Opus
   checkpoint says it's no better than c6, the change isn't kept, and the disagreement is logged here.
   Two disagreements in a row means we stop trusting Neon and look at why.
7. **Spend ceiling.** Recommended: `--max-usd` stays at $30 per run, plus a running total kept in this
   plan's Decision log. Recommended ceiling for all Neon judging: **$200**, which leaves room for writer
   runs on the same credits.

## Steps

### Step 0. Access probe. PAID, about $0.003. DONE 2026-12-02
See Context. Neon answers on the judge's project with structured JSON at thinking HIGH.

### Step 1. Baseline test count. Free.
Run the full suite before any code and record the count.

### Step 2. Build the `gemini` backend. Free (code + tests with a fake client).
- `run_gemini(prompt, schema)` in grading_panel.py. It uses google-genai (already installed).
  - Client: `genai.Client(vertexai=True, project=GOOGLE_CLOUD_PROJECT, location=JUDGE_GEMINI_LOCATION
    or "global")`.
  - Request: `system_instruction=JUDGE_SYSTEM`, the prompt unchanged as the user content,
    `response_mime_type="application/json"`, `response_json_schema=schema`,
    `thinking_level=HIGH`, `max_output_tokens=65536`, no temperature (Google's advice for Gemini 3+).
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
  - The request shape: same text, system prompt, schema, thinking HIGH.
  - Each bad answer → JudgeError with its cost counted.
  - Each SDK error → StopRun or not.
  - Cost per token kind; the spend cap.
  - A gemini judging is never v1 or v1-vertex, but can itself be frozen.
  - claude-cli and vertex unchanged.

### Step 3. Smoke test: one judge call. PAID, about $0.40.
`v2-run neon-smoke --backend gemini --only seek-94890841 --graders A --jobs 1 --max-usd 2` on a new
panel of dev-agent-v1. It confirms the answer validates (`v2-check`), the tokens and cost are sensible,
and shows Neon's real thinking length. That number replaces the estimate in Context. Then the owner
checks Cloud Billing: the call shows against the credits.

### Step 4. Calibration: three judgings of the baseline letters. PAID, about $10–14 each, $30–45 total.
Panels `neon-rep-1..3`: dev-agent-v1, 17 letters × graders A and B, `v2-merge --estimator ab-mean` (as
c6). One at a time; stop and look if the first seems off.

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
- Owner decides what happens after: Neon at real money (~$10–14 a judging) or back to v1 only.

## Done when

- [x] Access probe passed (step 0).
- [ ] Step 1 baseline count recorded; the ENTIRE suite passes after the code (no paid call in any test).
- [ ] New tests for the gemini backend (step 2 list); no existing test weakened (none deleted, skipped,
      xfailed or loosened; any changed test listed here with its reason).
- [ ] Smoke test passed; billing shows it against the credits.
- [ ] Three calibration judgings done, the step-5 numbers here, the owner's decision recorded.
- [ ] If kept: `judge-neon-v1.json` committed, Neon baseline checkpoint added, CLAUDE.md + PROGRESS.md
      updated with the working rhythm.
- [ ] End-of-trial Opus judging done and compared with c6.
- [ ] `git diff --cached` checked for private data before each commit (the hooks also run).

## Manual checks (the owner)

- [ ] Google's Vertex pricing page: Gemini 4 Neon input / output / cached prices on the global endpoint
      (for `JUDGE_PRICES`; the $3 / $15 / $0.15 above are from news sites).
- [ ] Cloud Billing after the smoke test: Neon is paid from the trial credits, and how much credit is left.
- [ ] Optionally, a budget alert on the billing account at about $300, so the credits can't be passed
      without notice.

## Deadline

The credits end **2026-12-30**. Neon judging after that is real money (~$10–14 a judging). The Claude
CLI judge (v1) has no deadline.

## Decision log

- 2026-12-02: idea (owner): the Vertex Opus quota was denied again, so judge experiments with Gemini 4
  Neon on the trial credits for the next four weeks, keep v1 (Opus, CLI) for checkpoint feedback after
  each complete implementation, and judge with Opus again at the end.
- 2026-12-02: **access probe passed** (step 0): `gemini-4-neon` answers on the judge's project, about
  $0.003. Plan drafted (v0.1) for the owner's review.
