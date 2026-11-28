"""python -m bench.run  ->  results/results.json + results/RESULTS.md"""
from __future__ import annotations

import json
import os
from itertools import combinations

from . import linters
from . import reviewers as R
from .core import ROOT, Finding, apply_patch, jaccard, kappa, load_cases, passes, score_case

OUT = ROOT / "results"
BASELINES = {"null", "oracle"}


def sanity(cases):
    for c in cases:
        if c.fix:
            assert not passes(c.source, c), f"{c.id}: buggy code must fail its test"
            fixed = apply_patch(c.source, c.fix["line"], c.fix["replacement"])
            assert passes(fixed, c), f"{c.id}: reference fix must pass its test"
        else:
            assert passes(c.source, c), f"{c.id}: clean code must pass its test"


def make_oracle(cases):
    m = {c.source: [Finding(c.fix["line"], "oracle", c.fix["replacement"])] for c in cases if c.fix}
    return lambda src: m.get(src, [])


def build_reviewers(cases):
    r = {"null": lambda s: [], "oracle": make_oracle(cases),
         "regex_heuristic": R.regex_heuristic, "ast_lint": R.ast_lint}
    r.update(linters.available())
    if os.environ.get("ANTHROPIC_API_KEY"):
        r["llm"] = R.llm_reviewer
    return r


def evaluate(cases, reviewers):
    return {n: {c.id: score_case(c, fn(c.source)) for c in cases} for n, fn in reviewers.items()}


def aggregate(cases, res):
    bug = [c.id for c in cases if c.bug_lines]
    agg = {}
    for n, rows in res.items():
        n_f = sum(r["n_findings"] for r in rows.values())
        tp = sum(r["tp"] for r in rows.values())
        agg[n] = {"recall_located": sum(rows[i]["located"] for i in bug) / len(bug),
                  "recall_verified": sum(rows[i]["verified"] for i in bug) / len(bug),
                  "precision": tp / n_f if n_f else None,
                  "false_positive_lines": n_f - tp, "findings": n_f}
    return agg


def agreement(cases, res):
    bug = [c.id for c in cases if c.bug_lines]
    names = [n for n in res if n not in BASELINES]
    out = []
    for a, b in combinations(names, 2):
        flags = lambda n: {(c, f["line"]) for c, r in res[n].items() for f in r["findings"]}
        out.append({"pair": [a, b],
                    "kappa_caught": kappa([res[a][i]["caught"] for i in bug], [res[b][i]["caught"] for i in bug]),
                    "jaccard_flagged_lines": jaccard(flags(a), flags(b))})
    return out


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


def cell(case, r):
    if not case.bug_lines:
        return "ok" if r["n_findings"] == 0 else f"FP x{r['n_findings']}"
    return "V" if r["verified"] else "L" if r["located"] else "-"


def markdown(cases, res, agg, agr):
    L = ["# Results", "", "V = bug located and the reviewer's own patch passes the hidden test; "
         "L = located only; - = missed; FP = false positive on the clean case.", "",
         "| reviewer | recall (located) | recall (verified) | precision | FP lines | findings |", "|---|---|---|---|---|---|"]
    for n, a in agg.items():
        L.append(f"| {n} | {fmt(a['recall_located'])} | {fmt(a['recall_verified'])} | {fmt(a['precision'])} "
                 f"| {a['false_positive_lines']} | {a['findings']} |")
    L += ["", "| case | category | " + " | ".join(res) + " |", "|---|---|" + "---|" * len(res)]
    for c in cases:
        L.append(f"| {c.id} | {c.category} | " + " | ".join(cell(c, res[n][c.id]) for n in res) + " |")
    L += ["", "## Agreement (excluding null/oracle)", "", "| pair | kappa (caught) | Jaccard (flagged lines) |", "|---|---|---|"]
    L += [f"| {a['pair'][0]} vs {a['pair'][1]} | {fmt(a['kappa_caught'])} | {fmt(a['jaccard_flagged_lines'])} |" for a in agr]
    return "\n".join(L) + "\n"


def main():
    cases = load_cases()
    sanity(cases)
    res = evaluate(cases, build_reviewers(cases))
    agg, agr = aggregate(cases, res), agreement(cases, res)
    OUT.mkdir(exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"summary": agg, "agreement": agr, "per_case": res}, indent=2))
    md = markdown(cases, res, agg, agr)
    (OUT / "RESULTS.md").write_text(md)
    print(md)


if __name__ == "__main__":
    main()
