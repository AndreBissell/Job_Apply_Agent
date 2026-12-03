# Same-day baseline draw (c6 and c7 settings written fresh on one day)

**Put off:** 2026-12-03, after quality-gate plan step 2 (checkpoint c8). **Optional** (owner: not now).
**Waiting on:** the owner's go-ahead for the spend: about $4.40 (c6 settings) + about $3.50 (c7
settings) Gemini, plus 68 judge calls. Gemini trial credits end 2026-12-30.

## Why

Step 2 repeated c7 with the same code and settings. The repeat (c8) scored **+0.70** above c7
(p 0.016), wrote 1.3 times the drafts and took +153 s a letter. That is either a poor c7 draw or a
**run-day effect**: the preview model or the API behaving differently from one day to the next.
Pairing by ad doesn't cancel a day effect. Separately, all E4 arms were compared with one c6 draw,
so c6 may have been lucky on missed rows (quality-gate plan §1.5).

## What it would show

1. **Does the day matter?** If a fresh c7-settings draw lands near c8 rather than c7, the day moved
   the scores. Then every experiment must run its control on the same day as its arm.
2. **Was c6 lucky on missed rows?** If a fresh c6 draw misses about as many important rows as
   c7 + c8 (pooled 18.75, against c6's 11.5), the "medium thinking misses more rows" finding goes
   away, and line 6's CHECK with it.

## How

- Write both on the same day, as parallel halves like c7 (`letter_lab.py run --set v2 --split dev
  --engine agent --label ... --only <half keys>`). Use c6's settings (strong thinking `high`) and
  c7's (`GEMINI_THINKING_STRONG=medium`). Use code 4488136's `app/` for c7; c6's writer is commit
  b423842 (check `git diff` on `app/` first).
- Judge each once, A + B, judge v1, `--estimator ab-mean`. Checkpoint with `--aa-of c6` and
  `--aa-of c7`, `--not-kept`, `--gate v1`.
- Compare the pools; read missed important rows and points.

## Cheaper alternative

Skip it, and run the control on the same day as the arm in the next experiment. That covers the
day effect at no extra cost, but leaves the c6 question open.
