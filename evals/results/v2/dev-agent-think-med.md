# Letter eval (v2): dev-agent-think-med

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-01T16:13:48. Split `dev`. 17 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

Relevant = the owner would apply (Would apply = Y). Send-readiness is the owner's grade where there is one, else the judge's. Rates are shares of letters; M1, honest coverage and the checklist are per-letter means.

## Headline

| Measure | Relevant ads (10) | All ads (17) |
|---|---|---|
| 1. Send-readiness, mean 1-4 | — (owner 0, judge 0) | — (owner 0, judge 0) |
| &nbsp;&nbsp;&nbsp;send-ready rate (3 or 4) | — | — |
| &nbsp;&nbsp;&nbsp;judge points, mean 0-10 | — (0 judged) | — (0 judged) |
| 2. Fabrication-free rate | — of 0 judged | — of 0 judged |
| 3. Must-cover recall (M1) | — | — |
| 4. Honest coverage | — | — |
| 5. Recruiter checklist (custom 2:1 generic) | — (custom —, generic —) | — (custom —, generic —) |
| 6. Cost per letter | $0.159 | $0.162 |

## Diagnostics (explain a headline move; never optimised alone)

| Measure | Relevant ads (10) | All ads (17) |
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
| Code gates (5 rubric items) passed | 10/10 | 17/17 |
| G1 no stuffing passed | 8/10 | 15/17 |
| C3 ad echo (6+ word runs) | 2% | 2% |
| C3 profile copy (8+ word runs) | 13% | 13% |
| C3 writing-sample copy (6+ word runs) | 3% | 3% |
| C5 style warnings per letter | 0.3 | 0.2 |
| C5b stock-phrase hits per letter | 9.5 (6/10 over the owner's sounds_ai limit) | 8.6 (8/17 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 3/10 | 6/17 |
| C6 seconds per letter | 217 | 215 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **101** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-94890841` | 4 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 5% | 4% | 0 | 8 | 81% | $0.208 |
| `seek-94904560` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 7% | 3% | 0 | 7 | 82% | $0.085 |
| `seek-94932262` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 0% | 12% | 4% | 1 | 14 | 79% | $0.125 |
| `seek-95084704` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 5% | 11% | 0% | 1 | 10 | 82% | $0.182 |
| `seek-95100426` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 0% | 31% | 0% | 0 | 14 | 79% | $0.102 |
| `seek-95110025` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 14% | 4% | 0 | 10 | 78% | $0.195 |
| `seek-95140202` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 15% | 8% | 1 | 6 | 77% | $0.117 |
| `seek-95158567` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 5% | 12% | 0% | 0 | 10 | 79% | $0.177 |
| `seek-95219353` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 0% | 3% | 0 | 6 | 85% | $0.202 |
| `seek-95260505` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 0% | 23% | 2% | 0 | 10 | 78% | $0.196 |
| `seek-95085104` | 4 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 14% | 3% | 0 | 10 | 77% | $0.118 |
| `seek-95191929` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 11% | 9% | 0 | 7 | 85% | $0.104 |
| `seek-95205206` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 4% | 14% | 2% | 0 | 8 | 87% | $0.101 |
| `seek-95220494` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 0% | 28% | 0% | 0 | 10 | 80% | $0.348 |
| `seek-95220951` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 0% | 0% | 5% | 0 | 7 | 85% | $0.285 |
| `seek-95256463` | 3 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 3% | 9% | 2% | 0 | 5 | 80% | $0.120 |
| `seek-95364016` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 24% | 2% | 0 | 5 | 84% | $0.093 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med\report-detail.md` (gitignored).
