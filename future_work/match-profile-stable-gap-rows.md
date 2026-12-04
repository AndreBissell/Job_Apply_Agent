# match_profile: the rows it calls backed that the answer key calls gaps

**What it is.** E1 (docs/missed-req-optimise-plan.md steps 1–2) measured `match_profile` against
the answer key on the 17 dev ads. Wrong gaps (key-backed rows called gaps) turned out rare: about
1 a run. The other direction is stable: **G**, key gaps the tool marks backed, is 14.5 a run, and
**9 rows are G in all 4 runs**, almost all marked *partial*. Neither the `explain` prompt nor
`control` moves them.

**Why it was put off (2026-12-03).** E1 was about wrong gaps, and its G-route needed a gain of 4
or more, which `explain` didn't give (0). Whether those 9 rows show the tool over-crediting or the
key being strict is a separate question, and the answer changes what to fix: the prompt, or the
answer key (owner's call, a new key version).

**How to look (free).** For each of the 9 rows, put the tool's evidence pointers beside the key's
reason (`evals/results/v2/match-score/e1-control-*.json` has the row ids;
`evals/work/v2/runs/match-score-*/rows.json` has the notes, gitignored, real ad text, so never
committed). The owner decides row by row: tool right (re-key) or key right (a prompt rule, as a
general failure with invented examples). A partial row that is really a gap matters because the
writer may then cover it as experience, which the judge counts as untrue or a stretch.
