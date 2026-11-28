# AI Review Benchmark

Runs several code reviewers on the same cases and checks, with code, what each caught or missed.

## Reproduce
    pip install ruff pylint   # optional real-linter reviewers
    make repro            # tests + benchmark, stdlib only, deterministic
    ANTHROPIC_API_KEY=... python3 -m bench.run   # adds the optional `llm` reviewer

Outputs: `results/RESULTS.md`, `results/results.json`. LLM responses are cached in
`results/llm_cache/`, so a committed run replays offline.

## How a case is verified
Each `cases/<id>/` has `solution.py` (the code under review), `test_case.py` (hidden from reviewers),
and `meta.json` (bug lines + reference fix). `bench.run` first checks that the buggy code fails its
test and the reference fix passes. Reviewers only see `solution.py`.

- **located**: a finding lands on a ground-truth bug line.
- **verified**: the reviewer's own line patch makes the hidden test pass (behavioural check).
- **precision / FP**: findings off the bug lines; one clean case exposes noisy reviewers.
- **agreement**: Cohen's kappa on caught-vectors, Jaccard on flagged lines.

## Reviewers
`null` (floor), `oracle` (ceiling), `regex_heuristic` (noisy smells), `ast_lint` (precise rules),
`ruff` and `pylint` (real linters, bug-focused rule sets in `bench/linters.py`, auto-skipped if not installed),
`llm` (optional). Add one: write `review(source) -> list[Finding]` in `bench/reviewers.py` and register it in `bench/run.py`.

## Add a case
Create `cases/cNN_name/` with the three files; single-line fixes keep line numbers stable.

## Limits
Eight small single-function cases: a reproducible harness, not a statistically strong benchmark.
Next step is mining real PRs with failing-then-passing tests.

## Proofline
See `PROOFLINE_NOTES.md`.
