# Letter eval (v2): dev-agent-think-med-g3b

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-02T18:04:16. Split `dev`. 4 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

Relevant = the owner would apply (Would apply = Y). Send-readiness is the owner's grade where there is one, else the judge's. Rates are shares of letters; M1, honest coverage and the checklist are per-letter means.

## Headline

| Measure | Relevant ads (3) | All ads (4) |
|---|---|---|
| 1. Send-readiness, mean 1-4 | — (owner 0, judge 0) | — (owner 0, judge 0) |
| &nbsp;&nbsp;&nbsp;send-ready rate (3 or 4) | — | — |
| &nbsp;&nbsp;&nbsp;judge points, mean 0-10 | — (0 judged) | — (0 judged) |
| 2. Fabrication-free rate | — of 0 judged | — of 0 judged |
| 3. Must-cover recall (M1) | — | — |
| 4. Honest coverage | — | — |
| 5. Recruiter checklist (custom 2:1 generic) | — (custom —, generic —) | — (custom —, generic —) |
| 6. Cost per letter | $0.102 | $0.101 |

## Diagnostics (explain a headline move; never optimised alone)

| Measure | Relevant ads (3) | All ads (4) |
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
| Code gates (5 rubric items) passed | 3/3 | 4/4 |
| G1 no stuffing passed | 2/3 | 3/4 |
| C3 ad echo (6+ word runs) | 7% | 6% |
| C3 profile copy (8+ word runs) | 26% | 25% |
| C3 writing-sample copy (6+ word runs) | 2% | 3% |
| C5 style warnings per letter | 0.7 | 0.8 |
| C5b stock-phrase hits per letter | 9.3 (3/3 over the owner's sounds_ai limit) | 9.0 (3/4 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 0/3 | 1/4 |
| C6 seconds per letter | 145 | 142 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **12** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-95084704` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 2% | 32% | 0% | 2 | 10 | 84% | $0.116 |
| `seek-95140202` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 9% | 29% | 2% | 0 | 9 | 87% | $0.089 |
| `seek-95260505` | 1 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 9% | 16% | 4% | 0 | 9 | 84% | $0.101 |
| `seek-95364016` | 1 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 3% | 21% | 6% | 1 | 8 | 87% | $0.099 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med-g3b\report-detail.md` (gitignored).
