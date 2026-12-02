# Letter eval (v2): dev-agent-think-med-g4b

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-02T18:52:44. Split `dev`. 8 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

Relevant = the owner would apply (Would apply = Y). Send-readiness is the owner's grade where there is one, else the judge's. Rates are shares of letters; M1, honest coverage and the checklist are per-letter means.

## Headline

| Measure | Relevant ads (6) | All ads (8) |
|---|---|---|
| 1. Send-readiness, mean 1-4 | — (owner 0, judge 0) | — (owner 0, judge 0) |
| &nbsp;&nbsp;&nbsp;send-ready rate (3 or 4) | — | — |
| &nbsp;&nbsp;&nbsp;judge points, mean 0-10 | — (0 judged) | — (0 judged) |
| 2. Fabrication-free rate | — of 0 judged | — of 0 judged |
| 3. Must-cover recall (M1) | — | — |
| 4. Honest coverage | — | — |
| 5. Recruiter checklist (custom 2:1 generic) | — (custom —, generic —) | — (custom —, generic —) |
| 6. Cost per letter | $0.134 | $0.124 |

## Diagnostics (explain a headline move; never optimised alone)

| Measure | Relevant ads (6) | All ads (8) |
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
| Code gates (5 rubric items) passed | 6/6 | 8/8 |
| G1 no stuffing passed | 3/6 | 5/8 |
| C3 ad echo (6+ word runs) | 6% | 6% |
| C3 profile copy (8+ word runs) | 13% | 13% |
| C3 writing-sample copy (6+ word runs) | 3% | 4% |
| C5 style warnings per letter | 0.5 | 0.5 |
| C5b stock-phrase hits per letter | 5.0 (0/6 over the owner's sounds_ai limit) | 4.8 (0/8 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 1/6 | 1/8 |
| C6 seconds per letter | 181 | 170 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **31** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-94904560` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 5% | 28% | 2% | 0 | 7 | 86% | $0.086 |
| `seek-95084704` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 2% | 2% | 2% | 0 | 5 | 83% | $0.090 |
| `seek-95100426` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 0% | 3% | 6% | 2 | 5 | 80% | $0.190 |
| `seek-95140202` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 6% | 3% | 4% | 1 | 3 | 83% | $0.234 |
| `seek-95158567` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 11% | 15% | 4% | 0 | 6 | 87% | $0.107 |
| `seek-95260505` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 10% | 30% | 2% | 0 | 4 | 80% | $0.100 |
| `seek-95191929` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 9% | 12% | 5% | 1 | 5 | 81% | $0.103 |
| `seek-95364016` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 2% | 7% | 4% | 0 | 3 | 83% | $0.084 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med-g4b\report-detail.md` (gitignored).
