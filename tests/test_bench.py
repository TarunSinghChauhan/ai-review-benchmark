import unittest

from bench import reviewers as R
from bench.core import kappa, load_cases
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


    def test_linters_run_if_installed(self):
        from bench import linters
        for name in linters.available():
            self.assertIn(name, self.res)
            self.assertEqual(self.res[name]["c07_clean_loop"]["fp"], 0, name)


if __name__ == "__main__":
    unittest.main()
