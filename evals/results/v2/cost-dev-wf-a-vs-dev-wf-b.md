# Where the money and time go

Per task, averaged per letter, from `llm_usage` (every Gemini call: tokens, estimated cost, call time) and `letter_run_steps` (each tool's time, including code-only work). Cost is the estimate from `client.PRICES`, a call Flex PayGo served at `client.FLEX_DISCOUNT` of it; Cloud Billing is the authority. Thinking tokens bill at the output price.

## `dev-wf-a` (9 letters)

| Task | Model | Calls / letter | Input tok / call | Output tok / call | Thinking tok / call | $ / letter | Share of cost | Seconds / call | Seconds / letter | Served by Flex |
|---|---|---|---|---|---|---|---|---|---|---|
| generate_letter | gemini-3.1-pro-preview (strong) | 1.0 | 7,506 | 938 | 3,567 | $0.0691 | 41% | 42.9 | 42.9 | 0% |
| revise_letter | gemini-3.1-pro-preview (strong) | 0.7 | 8,469 | 1,029 | 4,437 | $0.0550 | 32% | 54.3 | 36.2 | 0% |
| check_claims | gemini-3.8-flash (mid) | 1.7 | 4,161 | 1,733 | 2,622 | $0.0324 | 19% | 57.3 | 95.5 | 0% |
| match_profile | gemini-3.8-flash (mid) | 1.0 | 2,522 | 883 | 1,580 | $0.0111 | 7% | 31.8 | 31.8 | 0% |
| check_requirements | gemini-3.1-flash-lite (small) | 1.7 | 943 | 495 | 107 | $0.0019 | 1% | 2.6 | 4.3 | 0% |

| Per letter | |
|---|---|
| Total cost | $0.1696 |
| Served by Flex PayGo | 0 of 54 calls (0%) |
| Wall-clock time | 211s |
| Inside Gemini calls | 211s (100%) |
| Inside tool steps (LLM + code) | 211s; style_lint (code only) 6 ms per call |
| Orchestrator calls | none (fixed order) |
| Everything else (DB writes, throttle waits) | 0s |

## `dev-wf-b` (8 letters)

| Task | Model | Calls / letter | Input tok / call | Output tok / call | Thinking tok / call | $ / letter | Share of cost | Seconds / call | Seconds / letter | Served by Flex |
|---|---|---|---|---|---|---|---|---|---|---|
| generate_letter | gemini-3.1-pro-preview (strong) | 1.0 | 7,431 | 852 | 3,698 | $0.0695 | 60% | 47.2 | 47.2 | 0% |
| check_claims | gemini-3.8-flash (mid) | 1.2 | 4,137 | 1,351 | 1,833 | $0.0188 | 16% | 19.3 | 24.2 | 0% |
| revise_letter | gemini-3.1-pro-preview (strong) | 0.2 | 7,760 | 787 | 2,810 | $0.0147 | 13% | 41.0 | 10.2 | 0% |
| match_profile | gemini-3.8-flash (mid) | 1.0 | 2,447 | 682 | 1,821 | $0.0112 | 10% | 24.1 | 24.1 | 0% |
| check_requirements | gemini-3.1-flash-lite (small) | 1.1 | 879 | 419 | 106 | $0.0011 | 1% | 2.7 | 3.1 | 0% |

| Per letter | |
|---|---|
| Total cost | $0.1153 |
| Served by Flex PayGo | 0 of 37 calls (0%) |
| Wall-clock time | 109s |
| Inside Gemini calls | 109s (100%) |
| Inside tool steps (LLM + code) | 109s; style_lint (code only) 2 ms per call |
| Orchestrator calls | none (fixed order) |
| Everything else (DB writes, throttle waits) | 0s |

