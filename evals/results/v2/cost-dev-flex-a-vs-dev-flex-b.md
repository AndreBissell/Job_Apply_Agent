# Where the money and time go

Per task, averaged per letter, from `llm_usage` (every Gemini call: tokens, estimated cost, call time) and `letter_run_steps` (each tool's time, including code-only work). Cost is the estimate from `client.PRICES`, a call Flex PayGo served at `client.FLEX_DISCOUNT` of it; Cloud Billing is the authority. Thinking tokens bill at the output price.

## `dev-flex-a` (9 letters)

| Task | Model | Calls / letter | Input tok / call | Output tok / call | Thinking tok / call | $ / letter | Share of cost | Seconds / call | Seconds / letter | Served by Flex |
|---|---|---|---|---|---|---|---|---|---|---|
| revise_letter | gemini-3.1-pro-preview (strong) | 1.0 | 8,660 | 1,071 | 3,729 | $0.0369 | 38% | 133.4 | 133.4 | 100% |
| generate_letter | gemini-3.1-pro-preview (strong) | 1.0 | 7,597 | 1,073 | 3,461 | $0.0348 | 36% | 146.2 | 146.2 | 100% |
| check_claims | gemini-3.8-flash (mid) | 2.0 | 4,337 | 1,639 | 2,343 | $0.0182 | 19% | 92.6 | 185.2 | 100% |
| match_profile | gemini-3.8-flash (mid) | 1.0 | 2,522 | 810 | 2,127 | $0.0065 | 7% | 95.6 | 95.6 | 100% |
| check_requirements | gemini-3.1-flash-lite (small) | 2.0 | 982 | 533 | 108 | $0.0012 | 1% | 36.8 | 73.7 | 100% |

| Per letter | |
|---|---|
| Total cost | $0.0975 |
| Served by Flex PayGo | 63 of 63 calls (100%) |
| Wall-clock time | 636s |
| Inside Gemini calls | 634s (100%) |
| Inside tool steps (LLM + code) | 635s; style_lint (code only) 3 ms per call |
| Orchestrator calls | none (fixed order) |
| Everything else (DB writes, throttle waits) | 0s |

## `dev-flex-b` (8 letters)

| Task | Model | Calls / letter | Input tok / call | Output tok / call | Thinking tok / call | $ / letter | Share of cost | Seconds / call | Seconds / letter | Served by Flex |
|---|---|---|---|---|---|---|---|---|---|---|
| generate_letter | gemini-3.1-pro-preview (strong) | 1.0 | 7,455 | 915 | 4,026 | $0.0371 | 55% | 132.8 | 132.8 | 100% |
| revise_letter | gemini-3.1-pro-preview (strong) | 0.4 | 8,471 | 977 | 3,001 | $0.0121 | 18% | 135.2 | 50.7 | 100% |
| check_claims | gemini-3.8-flash (mid) | 1.4 | 4,236 | 1,579 | 1,772 | $0.0108 | 16% | 29.5 | 40.5 | 100% |
| match_profile | gemini-3.8-flash (mid) | 1.0 | 2,447 | 664 | 2,512 | $0.0069 | 10% | 116.4 | 116.4 | 100% |
| check_requirements | gemini-3.1-flash-lite (small) | 1.2 | 914 | 458 | 112 | $0.0007 | 1% | 82.5 | 103.1 | 100% |

| Per letter | |
|---|---|
| Total cost | $0.0676 |
| Served by Flex PayGo | 40 of 40 calls (100%) |
| Wall-clock time | 444s |
| Inside Gemini calls | 444s (100%) |
| Inside tool steps (LLM + code) | 444s; style_lint (code only) 5 ms per call |
| Orchestrator calls | none (fixed order) |
| Everything else (DB writes, throttle waits) | 0s |

