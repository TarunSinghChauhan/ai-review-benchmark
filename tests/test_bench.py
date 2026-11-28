import unittest

from bench import reviewers as R
from bench.core import Finding, kappa, load_cases
from bench.run import aggregate, build_reviewers, evaluate, sanity


class Bench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_cases()
        sanity(cls.cases)
        cls.res = evaluate(cls.cases, build_reviewers(cls.cases))
        cls.agg = aggregate(cls.cases, cls.res)

    def test_null_catches_nothing(self):
        self.assertEqual(self.agg["null"]["recall_located"], 0)

    def test_oracle_is_upper_bound(self):
        self.assertEqual(self.agg["oracle"]["recall_verified"], 1.0)
        self.assertEqual(self.agg["oracle"]["false_positive_lines"], 0)

    def test_ast_lint_beats_regex_on_precision(self):
        self.assertGreater(self.agg["ast_lint"]["precision"], self.agg["regex_heuristic"]["precision"])

    def test_bad_patch_is_not_verified(self):
        from bench.core import Finding, score_case
        c = next(c for c in self.cases if c.id == "c03_boundary")
        r = score_case(c, [Finding(2, "wrong fix", "    return age > 19")])
        self.assertTrue(r["located"] and not r["verified"])

    def test_parse_findings(self):
        out = R.parse_findings('Sure:\n[{"line": 3, "message": "m", "replacement": null}]')
        self.assertEqual(out[0].line, 3)
        self.assertEqual(R.parse_findings("no json"), [])

    def test_kappa(self):
        self.assertEqual(kappa([1, 0, 1, 0], [1, 0, 1, 0]), 1.0)


    def test_linters_catch_known_bugs_and_stay_quiet_on_clean(self):
        from bench import linters
        names = list(linters.available())
        if not names:
            self.skipTest("ruff/pylint not installed")
        for name in names:
            r = self.res[name]
            self.assertEqual(r["c07_clean_loop"]["fp"], 0, name)
            # A reviewer that always returns [] must fail here.
            for case_id in ("c02_mutable_default", "c04_swallowed_exception", "c06_is_literal"):
                self.assertTrue(r[case_id]["located"], f"{name} missed {case_id}")

    def test_linter_failure_is_an_error_not_an_empty_list(self):
        import sys
        from bench import linters
        # Non-zero exit WITH valid, non-empty stdout: only the exit-code check can catch this.
        crash = [sys.executable, "-c", "import sys; print('[]'); sys.exit(2)"]
        with self.assertRaises(linters.LinterError) as cm:
            linters._run("mytool", crash, "", lambda rc: rc >= 2)
        self.assertIn("mytool", str(cm.exception))
        self.assertIn("[]", str(cm.exception))      # stdout is kept when stderr is empty
        # An exit code the tool uses for "findings present" is not a failure.
        findings = [sys.executable, "-c", "import sys; print('[]'); sys.exit(1)"]
        self.assertEqual(linters._run("mytool", findings, "", lambda rc: rc >= 2).strip(), "[]")
        with self.assertRaises(linters.LinterError):          # exit 0 but no output
            linters._run("mytool", [sys.executable, "-c", "pass"], "", lambda rc: False)
        for bad in ("not json", "{}", '""', "null", "42"):    # anything that is not a JSON list
            with self.assertRaises(linters.LinterError, msg=bad):
                linters._parse(bad, lambda d: 1, "c", "m", "x")
        self.assertEqual(linters._parse("[]", lambda d: 1, "c", "m", "x"), [])
        got = linters._parse('[{"line": 3, "code": "X1", "message": "m"}]', lambda d: d["line"], "code", "message", "x")
        self.assertEqual(got, [Finding(3, "X1: m")])          # non-empty list is parsed correctly
        with self.assertRaises(linters.LinterError):          # a list item missing a key
            linters._parse('[{"line": 3}]', lambda d: d["line"], "code", "message", "x")


if __name__ == "__main__":
    unittest.main()
