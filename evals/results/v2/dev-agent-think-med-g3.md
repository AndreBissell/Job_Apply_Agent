# Letter eval (v2): dev-agent-think-med-g3

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-02T17:10:12. Split `dev`. 9 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

Relevant = the owner would apply (Would apply = Y). Send-readiness is the owner's grade where there is one, else the judge's. Rates are shares of letters; M1, honest coverage and the checklist are per-letter means.

## Headline

| Measure | Relevant ads (4) | All ads (9) |
|---|---|---|
| 1. Send-readiness, mean 1-4 | — (owner 0, judge 0) | — (owner 0, judge 0) |
| &nbsp;&nbsp;&nbsp;send-ready rate (3 or 4) | — | — |
| &nbsp;&nbsp;&nbsp;judge points, mean 0-10 | — (0 judged) | — (0 judged) |
| 2. Fabrication-free rate | — of 0 judged | — of 0 judged |
| 3. Must-cover recall (M1) | — | — |
| 4. Honest coverage | — | — |
| 5. Recruiter checklist (custom 2:1 generic) | — (custom —, generic —) | — (custom —, generic —) |
| 6. Cost per letter | $0.232 | $0.215 |

## Diagnostics (explain a headline move; never optimised alone)

| Measure | Relevant ads (4) | All ads (9) |
|---|---|---|
| M2 weighted backed coverage | — | — |
| M3 best-evidence rate | — | — |
| M4 fabrications per letter (gap claims) | — (—) | — (—) |
| M4 stretches per letter | — | — |
| M4 claim precision | — | — |
| D2 checklist | — | — |
| D3 checklist | — | — |
| D4 checklist | — | — |
| D5 checklist | — | — |
| D6 checklist | — | — |
| D7 checklist | — | — |
| Code gates (5 rubric items) passed | 4/4 | 9/9 |
| G1 no stuffing passed | 4/4 | 9/9 |
| C3 ad echo (6+ word runs) | 12% | 9% |
| C3 profile copy (8+ word runs) | 12% | 13% |
| C3 writing-sample copy (6+ word runs) | 2% | 3% |
| C5 style warnings per letter | 0.2 | 0.2 |
| C5b stock-phrase hits per letter | 10.8 (3/4 over the owner's sounds_ai limit) | 9.4 (7/9 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 0/4 | 2/9 |
| C6 seconds per letter | 293 | 276 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **46** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-94890841` | 4 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 13% | 6% | 2% | 1 | 11 | 81% | $0.215 |
| `seek-94932262` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 8% | 17% | 0% | 0 | 15 | 81% | $0.204 |
| `seek-95110025` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 16% | 17% | 0% | 0 | 8 | 81% | $0.207 |
| `seek-95219353` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 12% | 8% | 5% | 0 | 9 | 74% | $0.301 |
| `seek-95085104` | 4 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 15% | 10% | 0% | 0 | 9 | 82% | $0.242 |
| `seek-95205206` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 3% | 4% | 2% | 0 | 3 | 88% | $0.089 |
| `seek-95220494` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 22% | 6% | 1 | 11 | 73% | $0.111 |
| `seek-95220951` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 15% | 6% | 0 | 9 | 73% | $0.352 |
| `seek-95256463` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 12% | 18% | 2% | 0 | 10 | 82% | $0.217 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med-g3\report-detail.md` (gitignored).
