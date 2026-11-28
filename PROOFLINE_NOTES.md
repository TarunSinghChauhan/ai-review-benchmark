# Proofline on this repo

Review of PR #1 (commit bd038d9): 2 warnings, both used.

| Feedback item | Used? | What I changed |
|---|---|---|
| `_run` in bench/linters.py discards exit status and stderr, so a failed linter looks like "no findings" | Yes | `_run` now checks exit codes (per-linter rules) and empty output, and raises `LinterError` with stderr. Parse errors raise too. |
| `test_linters_run_if_installed` only checks registration and no false positives on the clean case | Yes | Test now asserts each linter locates three known bugs; added a test that a crashing linter raises. Verified an always-empty reviewer now fails it. |
