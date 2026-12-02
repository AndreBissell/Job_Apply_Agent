# Letter eval (v2): dev-agent-think-med-g3c

Engine `agent`, strong model `gemini-3.1-pro-preview`, run 2026-12-02T18:04:36. Split `dev`. 4 letters (0 failed). Judge: none. Owner grades: 0. Metrics: docs/letter-metrics-plan.md §3.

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
| 6. Cost per letter | $0.130 | $0.122 |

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
| G1 no stuffing passed | 1/3 | 2/4 |
| C3 ad echo (6+ word runs) | 7% | 7% |
| C3 profile copy (8+ word runs) | 11% | 11% |
| C3 writing-sample copy (6+ word runs) | 2% | 4% |
| C5 style warnings per letter | 0.3 | 0.2 |
| C5b stock-phrase hits per letter | 8.3 (1/3 over the owner's sounds_ai limit) | 7.8 (1/4 over the owner's sounds_ai limit) |
| C5c motivation naming the candidate's own history | 1/3 | 2/4 |
| C6 seconds per letter | 186 | 174 |
| C7 near-templates (under 10%) | 0 | 0 |

C4 cross-letter repetition: **8** phrase(s) of 4-6 words in 3+ letters (listed in the detail file).

## Per letter

| Ad | Scen | Rel | SR | By | Fab | M1 | M2 | Honest | M3 | Checklist | Gates | G1 | Echo | Copy | Sample | Warn | Stock | C7 | Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `seek-94904560` | 3 | Y | — | — | — | — | — | — | — | — | ✓ | ✓ | 5% | 8% | 2% | 0 | 8 | 79% | $0.090 |
| `seek-95100426` | 6 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 5% | 8% | 2% | 0 | 8 | 88% | $0.205 |
| `seek-95158567` | 2 | Y | — | — | — | — | — | — | — | — | ✓ | ✗ | 12% | 17% | 3% | 1 | 9 | 79% | $0.094 |
| `seek-95191929` | 7 | N | — | — | — | — | — | — | — | — | ✓ | ✓ | 6% | 9% | 10% | 0 | 6 | 82% | $0.099 |

Phrases, lists and warnings that quote the letters: `evals\work\v2\runs\dev-agent-think-med-g3c\report-detail.md` (gitignored).
