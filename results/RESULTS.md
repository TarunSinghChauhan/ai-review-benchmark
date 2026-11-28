# Results

V = bug located and the reviewer's own patch passes the hidden test; L = located only; - = missed; FP = false positive on the clean case.

| reviewer | recall (located) | recall (verified) | precision | FP lines | findings |
|---|---|---|---|---|---|
| null | 0.00 | 0.00 | n/a | 0 | 0 |
| oracle | 1.00 | 1.00 | 1.00 | 0 | 7 |
| regex_heuristic | 0.57 | 0.00 | 0.67 | 2 | 6 |
| ast_lint | 0.43 | 0.43 | 1.00 | 0 | 3 |
| ruff | 0.43 | 0.00 | 1.00 | 0 | 3 |
| pylint | 0.43 | 0.00 | 1.00 | 0 | 3 |

| case | category | null | oracle | regex_heuristic | ast_lint | ruff | pylint |
|---|---|---|---|---|---|---|---|
| c01_off_by_one | off-by-one | - | V | L | - | - | - |
| c02_mutable_default | mutable-default | - | V | L | V | L | L |
| c03_boundary | boundary | - | V | - | - | - | - |
| c04_swallowed_exception | error-handling | - | V | - | V | L | L |
| c05_none_handling | null-handling | - | V | - | - | - | - |
| c06_is_literal | identity-vs-equality | - | V | L | V | L | L |
| c07_clean_loop | clean | ok | ok | FP x1 | ok | ok | ok |
| c08_int_division | arithmetic | - | V | L | - | - | - |

## Agreement (excluding null/oracle)

| pair | kappa (caught) | Jaccard (flagged lines) |
|---|---|---|
| regex_heuristic vs ast_lint | 0.16 | 0.29 |
| regex_heuristic vs ruff | 0.16 | 0.29 |
| regex_heuristic vs pylint | 0.16 | 0.29 |
| ast_lint vs ruff | 1.00 | 0.50 |
| ast_lint vs pylint | 1.00 | 0.50 |
| ruff vs pylint | 1.00 | 1.00 |
