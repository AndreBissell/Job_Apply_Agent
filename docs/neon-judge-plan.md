# Neon judge plan (branch `vertex-judge-test`)

Status: v0.2 (2026-12-02), approved by the owner (decisions 1–7 AGREED as recommended).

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
- **Cost estimate.** v1's prompt is ~25k tokens and its answer ~5k tokens plus thinking. Input and the
  answer are about $0.15 a call at Neon's reported prices; thinking is the part that varies.
  - At HIGH: about **$0.30–0.40 per call, $10–14 per judging** (34 calls).
  - At MEDIUM: a guess of **$6–9 per judging**.
  - Neon's real thinking length at each level is unknown until the smoke test.
- **The credits pay for both judging and letter writing.** A dev writer run (17 letters) is about $4.
  With $150 for Neon, about $60–70 is left for writer runs (~15 runs).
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
   US$210–220 of credits. That leaves about $60–70 for writer runs on the same credits.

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

### Step 3. Smoke test: two judge calls, MEDIUM and HIGH. PAID, about $0.70.
`v2-run neon-smoke-med --backend gemini --thinking medium --only seek-94890841 --graders A --jobs 1
--max-usd 2`, then the same at `--thinking high` on a second panel (`neon-smoke-high`). Both are new
panels of dev-agent-v1, same letter.
- Confirms each answer validates (`v2-check`) and the tokens and cost are sensible.
- Shows thinking tokens, cost and seconds at each level. Those numbers replace the estimates in Context.
- The owner confirms decision 2 with them, then checks Cloud Billing: the calls show against the credits.

### Step 4. Calibration: three judgings of the baseline letters. PAID, about $6–9 each at MEDIUM ($20–30 total), $10–14 each at HIGH.
Panels `neon-rep-1..3`: dev-agent-v1, 17 letters × graders A and B, `v2-merge --estimator ab-mean` (as
c6), at the level decision 2 fixed. One at a time; stop and look if the first seems off. If MEDIUM
fails the step-5 bar, the agreed retry at HIGH is `neon-high-rep-1..3`.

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
- [ ] Three calibration judgings done, the step-5 numbers here, the owner's decision recorded.
- [ ] If kept: `judge-neon-v1.json` committed, Neon baseline checkpoint added, CLAUDE.md + PROGRESS.md
      updated with the working rhythm.
- [ ] End-of-trial Opus judging done and compared with c6.
- [ ] `git diff --cached` checked for private data before each commit (the hooks also run).

## Manual checks (the owner)

- [ ] Google's Vertex pricing page: Gemini 4 Neon input / output / cached prices on the global endpoint
      (for `JUDGE_PRICES`; the $3 / $15 / $0.15 above are from news sites).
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
