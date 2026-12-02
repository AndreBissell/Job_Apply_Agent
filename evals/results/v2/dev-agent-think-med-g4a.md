# Letter eval (v2): dev-agent-think-med-g4a

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-02T18:52:24. Split `dev`. 9 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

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
| 6. Cost per letter | $0.169 | $0.185 |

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
| C3 ad echo (6+ word runs) | 4% | 5% |
| C3 profile copy (8+ word runs) | 7% | 10% |
| C3 writing-sample copy (6+ word runs) | 2% | 3% |
| C5 style warnings per letter | 0.0 | 0.2 |
| C5b stock-phrase hits per letter | 7.8 (1/4 over the owner's sounds_ai limit) | 8.2 (3/9 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 2/4 | 5/9 |
| C6 seconds per letter | 226 | 236 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **58** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-94890841` | 4 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 7% | 2% | 0 | 7 | 82% | $0.247 |
| `seek-94932262` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 9% | 2% | 0 | 11 | 77% | $0.219 |
| `seek-95110025` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 7% | 6% | 3% | 0 | 5 | 90% | $0.093 |
| `seek-95219353` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 8% | 2% | 0 | 8 | 88% | $0.117 |
| `seek-95085104` | 4 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 12% | 3% | 2% | 0 | 7 | 85% | $0.306 |
| `seek-95205206` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 6% | 6% | 5% | 1 | 7 | 85% | $0.105 |
| `seek-95220494` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 17% | 2% | 0 | 10 | 65% | $0.095 |
| `seek-95220951` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 18% | 4% | 0 | 11 | 65% | $0.366 |
| `seek-95256463` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 17% | 6% | 1 | 8 | 85% | $0.116 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med-g4a\report-detail.md` (gitignored).
