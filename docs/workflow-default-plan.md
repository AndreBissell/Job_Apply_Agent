# Workflow as the default letter engine — plan

Branch `workflow-base` (from main, 2026-12-08): main plus five fixes carried over from
`revision-optimisation-2` (code and tests only), then this switch. It goes to main through a
pull request.

## Goal

Make the fixed workflow the default cover-letter engine instead of the agent, and record the
switch as a judged checkpoint (D-A) in the same kept chain as every earlier experiment, so
the history shows what it changed in points, cost and time.

## Context

- Decision D-A of docs/agent-optimisation-plan.md (§5, §10): the agent took the fixed
  workflow's path on 46 of 47 letters. Its orchestrator turns cost about $0.016 a letter now
  ($0.032 from 2027, when Flash prices double) and about 128 s, and decide nothing the code
  doesn't already know.
- The Gemini trial ends 2026-12-30. After it, every letter is paid for, so cost per letter
  matters more than the agent experience the agent default was kept for (2026-10-03).
- Both engines share every tool and guardrail (app/llm/letter/tools/, guardrails.py) and the
  thinking levels per tier (client.py), so every tool-level optimisation so far carries over.
  Only orchestrator changes are agent-only.
- The eval harness never reads the default: a run names its engine (`letter_lab.py run
  --engine agent|workflow`). The switch shows in the numbers only through a workflow run.
- Neither the real nor the test profile stores `letter_engine`, so the new default applies
  as soon as the server runs this code.
- Same-day control: `dev-main-a/-b`, written 2026-12-08 by the `revision-optimisation-2`
  task (the agent on main's letter code, worktree `rev2-control` at 6b28130; the c16 halves,
  9 + 8 ads). This branch's letter code is the same, apart from check_requirements accepting
  lettered row ids (R1b), which main's rows never use. So a workflow run written the same
  day differs from that control in the engine only.

## Constraints

- Every paid run needs the owner's go-ahead (2026-12-08: one dev-split workflow run, about
  $4 of Gemini).
- The agent stays selectable (`letter_engine: agent`) and keeps working.
- Checkpoint ids are line positions in evals/results/v2/checkpoints.jsonl. Main's file stops
  at c8; c9-c19 (and tonight's) live only on the experiment branches. This branch adds no
  checkpoint until it holds `revision-optimisation-2`'s file, or the ids clash.
- Judge v1 is frozen; the test split stays closed.

## Done when

- `DEFAULT_LETTER_ENGINE` and `engines.DEFAULT_ENGINE` are `workflow`; tests and docs say so;
  the full pytest passes.
- The history report shows each checkpoint's engine once the chain holds more than one.
- The workflow arm is written, judged with judge v1, recorded as checkpoint D-A with its
  verdict, and compared with the same-day control.
- A pull request `workflow-base` → main is open.

## Steps

1. **Code** (free): the default switch, the history's Engine column, tests, docs. Committed
   before the run, so the run records a clean commit.
2. **Arm run** (paid, about $4): `letter_lab.py run --set v2 --split dev --engine workflow`
   from this branch, in the control's two halves (`dev-wf-a` 9 ads, `dev-wf-b` 8 ads), on
   2026-12-08 after the four runs already going finish.
3. **Judge** (owner, Claude usage): pack and judge `wf-a-1` and `wf-b-1` with judge v1,
   alongside the `revision-optimisation-2` panels.
4. **Records:** copy `revision-optimisation-2`'s checkpoints.jsonl, compare reports and
   history.md here (after its own checkpoints are made), then `checkpoint --experiment D-A
   --gate v1 --verdict ... --rule ...`, `compare` against the control's checkpoint, `history`.
5. **Pull request** to main.

**Rule, written before any result:** passes when, against the same-day control, cost per
letter and seconds per letter are both lower, and the gate v1 scorecard has no WARN on points
(lines 2, 3) or untrue. Kept if it passes.

## Decision log

### 2026-12-08 — plan

- Owner: switch the default to the workflow on a new branch from main, carrying over the
  fixes worth keeping, and merge it through a pull request rather than straight into main.
- Owner's question: does a workflow checkpoint go in the same tables and charts? Yes: it is
  the same product writing the same letters, so it joins the kept chain as D-A (parent c7).
  The engine is already in each checkpoint's settings and `compare` lists it; the history
  tables gain an Engine column, shown only once the letters checkpoints use more than one
  engine, so the report reads the same until then.

### 2026-12-08 — step 1: code

- `DEFAULT_LETTER_ENGINE` and `engines.DEFAULT_ENGINE` are `workflow`. Tests that pinned the
  old default now pin the new one; tests that store a value to prove it persists now store
  `agent`, the non-default, so they still prove something.
- Found on the way: `test_run_letter_forwards_side_outputs_alongside_the_limits` stubbed only
  `agent.run_agent` and relied on the default engine. With the workflow as default it ran the
  real workflow and tried a real Gemini call (stopped only because this worktree had no .env;
  in the main checkout it would have been a paid call). It now names `engine="agent"`. The
  suite has no conftest guard against real model calls; one is worth adding later.
- Full pytest: 2456 passed.

### 2026-12-08 — step 2: arm run written (not judged)

- `dev-wf-a` (9 ads) and `dev-wf-b` (8 ads), commit f0241fb, written 14:36-15:08, after the
  control's halves finished; $2.45 in all. Opus panels `wf-a-1` and `wf-b-1` packed, not judged.
- Unjudged, against the same-day control `dev-main-a/-b` (the same 17 ads):

  | | Control (agent) | Workflow | Change |
  |---|---|---|---|
  | $ / letter | 0.196 | 0.144 | -0.052 (-27%) |
  | Seconds / letter | 300 | 163 | -137 |
  | Drafts / letter | 1.82 | 1.47 | -0.35 |
  | Clean letters | 17 | 16 | -1 |

- Reading it: the orchestrator alone was expected to save about $0.016. Most of the rest comes
  from fewer drafts, and drafts moved both ways ad by ad (3 ads gained a draft or more, 8
  lost one or more, 6 stayed), so that part is likely writer noise, not the engine. On one-draft
  letters the workflow is about $0.015 cheaper, which matches the expected saving.
- The seconds overstate the gain: the control's halves ran four at a time with 429 back-offs,
  the workflow's two at a time. Cost doesn't depend on that.
- The unclean letter (seek-95364016) hit the revision limit with a requirements row still
  failing; the agent wrote that ad clean in one draft. Judge it like any other letter.

### 2026-12-09 — steps 3-4: judged, checkpoint c22, passes, kept

- Opus (judge v1, ab-mean) judged `wf-a-1` and `wf-b-1` on 2026-12-08, with the control's
  panels; `revision-optimisation-2` then recorded the control as c20 (and its step 2b arm as
  c21, kept). Its checkpoint records c9-c21 were copied here first (commit before this one),
  so D-A is **c22**, parent c7 by name (c21's step 2b is not in this branch's code).
- `compare-c20-c22.md`, against the same-day control:

  | | c20 agent | c22 workflow | Change |
  |---|---|---|---|
  | Points | 7.71 | 7.63 | -0.09, within noise (T 0.56); 7 ads up, 8 down |
  | $ / letter | 0.196 | 0.144 | -$0.052, beyond noise |
  | Seconds / letter | 300 | 163 | -137, beyond noise |
  | Untrue (instances / letter) | 0.24 | 0.44 | +0.21, within noise; serious: 1 vs 0 |

- **Rule:** cost and seconds both lower ✓; no WARN on points (line 2 OK, -0.09; line 3 n/a)
  or untrue (line 5 OK) ✓. **Passes, kept.** One floor below: F10, 16 letters with no
  personal reason (limit 15; the control had 14, within noise). The note says why it is kept:
  a personal reason is the writer's job, not the engine's.
- Caveats: most of the cost gain is fewer drafts, which is likely writer noise (step 2); the
  engine's own saving is about $0.015 a letter. The seconds are inflated by the control
  running four halves at a time against the arm's two.
- After both branches merge, main runs the workflow with step 2b, a pair no checkpoint has
  measured together. Both changes are small and touch different parts (the engine's step
  order vs which rows are must-cover), so the next experiment's same-day control covers it.

### 2026-12-09 — step 2b tried on the workflow: checkpoint c23, fails, not kept

- Both c21 (step 2b on the agent) and c22 (the workflow) passed against c20, so the owner tried
  them together before main: the years rows (`299a824`, `252097b` from `revision-optimisation-2`)
  cherry-picked here as `dc7444a`, `8c8ae3d` (code and tests only). Both engines share the same
  tools and `guardrails`, so no engine code changed.
- To save Claude usage, no same-day judged control (owner): the arm was compared with c22, and the
  rule was written first: revisions and cost per letter not higher than c22, and no WARN on
  points or untrue. The arm (`dev-wfy-a/-b`) was judged in 10 panels as its letters finished
  (`v2-pack --only`), not in two halves at the end. A checkpoint joins any number of panels and
  refuses a gap or a letter judged twice.
- `compare-c22-c23.md`:

  | | c22 workflow | c23 workflow + years | Change |
  |---|---|---|---|
  | Points | 7.63 | 7.86 | +0.23, within noise; 11 ads up, 5 down |
  | $ / letter | 0.144 | 0.170 | +$0.026, within noise |
  | Seconds / letter | 163 | 219 | +56, beyond noise |
  | Revisions | 8 | 11 | +3 |
  | Untrue, points lost / letter | 0.44 | 0.32 | -0.12; serious: 1 vs 0 |

- The points gain sits on the ads with a years row (7 ads +0.47, others +0.06), most of it on
  the two years-only ads (+1.80, +2.23, each with fewer untrue claims). The one serious untrue
  claim is a stretch on a non-years row (writer variation).
- Was the cost the day? A same-day cost check, the workflow alone (`63801ce`, `dev-wfc-a/-b`,
  written, not judged, about $2.50): **$0.143, 163 s, 27 drafts**, the same as c22. So the
  rise is the change. Per letter, against that check: match_profile +$0.004 and +20 s (choosing
  the roles that count and splitting off the skill), generate +$0.005, revise +$0.012 (one more
  revision, more thinking), check_claims +$0.006 and +21 s (an unchanged step: partly chance).
- **Fails its rule, not kept** (owner). The years commits are reverted here, so this branch's
  code is c22's again and **c22 is the baseline** main gets. The years rows stay on
  `revision-optimisation-2`; a cheaper years-only version is in
  future_work/years-only-rows-cheaper.md.
