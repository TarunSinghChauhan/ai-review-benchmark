"""Real-world linters wrapped as reviewers. Skipped automatically if not installed.

Rule sets are bug-focused on purpose: style rules (docstrings, magic numbers) would
land on bug lines by accident and inflate "located" for the wrong reason.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from .core import Finding

RUFF_SELECT = "F,B,PLE,PLW,S110"          # pyflakes, bugbear, pylint errors/warnings, try-except-pass
PYLINT_ENABLE = "E,W,R0123"                # errors, warnings, literal-comparison


def installed(mod: str) -> bool:
    return importlib.util.find_spec(mod) is not None


def _run(cmd: list, src: str) -> str:
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "solution.py").write_text(src)
        r = subprocess.run(cmd + ["solution.py"], cwd=t, capture_output=True, text=True, timeout=60)
        return r.stdout


def ruff_reviewer(src: str) -> list:
    out = _run([sys.executable, "-m", "ruff", "check", "--output-format=json", "--no-cache",
                "--isolated", f"--select={RUFF_SELECT}"], src)
    try:
        return [Finding(d["location"]["row"], f"{d['code']}: {d['message']}") for d in json.loads(out or "[]")]
    except (ValueError, KeyError):
        return []


def pylint_reviewer(src: str) -> list:
    out = _run([sys.executable, "-m", "pylint", "--output-format=json", "--disable=all",
                f"--enable={PYLINT_ENABLE}", "--persistent=n"], src)
    try:
        return [Finding(d["line"], f"{d['message-id']}: {d['message']}") for d in json.loads(out or "[]")]
    except (ValueError, KeyError):
        return []


def available() -> dict:
    r = {}
    if installed("ruff"):
        r["ruff"] = ruff_reviewer
    if installed("pylint"):
        r["pylint"] = pylint_reviewer
    return r
