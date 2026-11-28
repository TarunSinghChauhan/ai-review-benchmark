"""Cases, patching, test execution and scoring."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "cases"


@dataclass(frozen=True)
class Finding:
    line: int                         # 1-based line in solution.py
    message: str
    replacement: Optional[str] = None  # text that replaces that line (may span lines)


@dataclass
class Case:
    id: str
    source: str
    bug_lines: list
    category: str
    fix: Optional[dict]
    path: Path


def load_cases(root: Path = CASES) -> list:
    out = []
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        meta = json.loads((d / "meta.json").read_text())
        out.append(Case(d.name, (d / "solution.py").read_text(), meta["bug_lines"],
                        meta["category"], meta.get("fix"), d))
    return out


def apply_patch(source: str, line: int, replacement: str) -> str:
    lines = source.split("\n")
    if not 1 <= line <= len(lines):
        return source
    lines[line - 1] = replacement
    return "\n".join(lines)


def passes(source: str, case: Case) -> bool:
    """Run the case's hidden test against `source`. Exit code 0 means pass."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "solution.py").write_text(source)
        shutil.copy(case.path / "test_case.py", t / "test_case.py")
        try:
            r = subprocess.run([sys.executable, "-W", "ignore", "test_case.py"],
                               cwd=t, capture_output=True, timeout=10)
        except subprocess.TimeoutExpired:
            return False
        return r.returncode == 0


def score_case(case: Case, findings: list) -> dict:
    uniq = {}
    for f in findings:                       # one finding per line
        uniq.setdefault(f.line, f)
    findings = list(uniq.values())
    is_bug = bool(case.bug_lines)
    tp = [f for f in findings if f.line in case.bug_lines]
    located = is_bug and bool(tp)
    # Behavioural check: does the reviewer's own patch make the hidden test pass?
    verified = is_bug and any(
        f.replacement is not None and passes(apply_patch(case.source, f.line, f.replacement), case)
        for f in findings)
    return {"located": located, "verified": verified, "caught": located or verified,
            "n_findings": len(findings), "tp": len(tp), "fp": len(findings) - len(tp),
            "findings": [asdict(f) for f in findings]}


def jaccard(a: set, b: set) -> Optional[float]:
    return len(a & b) / len(a | b) if (a | b) else None


def kappa(a: list, b: list) -> Optional[float]:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    if pe == 1:
        return 1.0 if po == 1 else None
    return (po - pe) / (1 - pe)
