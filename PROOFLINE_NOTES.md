# Proofline on this repo

Review of PR #1 (commit bd038d9): 2 warnings, both used.

| Feedback item | Used? | What I changed |
|---|---|---|
| `_run` in bench/linters.py discards exit status and stderr, so a failed linter looks like "no findings" | Yes | `_run` now checks exit codes (per-linter rules) and empty output, and raises `LinterError` with stderr. Parse errors raise too. |
| `test_linters_run_if_installed` only checks registration and no false positives on the clean case | Yes | Test now asserts each linter locates three known bugs; added a test that a crashing linter raises. Verified an always-empty reviewer now fails it. |

## Second review (commit 22f7b16): 3 more warnings, all used

- `_parse` accepted non-list JSON (`{}`, `""`) as zero findings: now raises `LinterError`.
- `_run` assumed the tool name sits at `cmd[2]`: the name is now an explicit argument.
- The exit-status test used a command with empty stdout, so it passed even if the exit code were ignored: it now uses a non-zero exit with valid output, and I checked that it fails when `_run` ignores the exit code.

Fixed in d6fb682.

## Third review (commit 84e6862): 3 more warnings, all used

- `_run` dropped stdout when a tool failed with empty stderr: the error now includes it.
- The linter test looped over `available()` and could pass with no linters: it now skips explicitly.
- The parser tests never passed a non-empty list: added a valid-list case and a missing-key case.
