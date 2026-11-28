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


class LinterError(RuntimeError):
    """A linter crashed or produced unusable output. Never treat this as 'no findings'."""


def _run(name: str, cmd: list, src: str, failed) -> str:
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "solution.py").write_text(src)
        r = subprocess.run(cmd + ["solution.py"], cwd=t, capture_output=True, text=True, timeout=60)
    # Both linters print a JSON list (even "[]") on success, so empty stdout means it did not run.
    if failed(r.returncode) or not r.stdout.strip():
        detail = r.stderr.strip() or r.stdout.strip()[:200] or "no output"
        raise LinterError(f"{name} failed (exit {r.returncode}): {detail}")
    return r.stdout


def _parse(out: str, line_of, code_key: str, msg_key: str, name: str) -> list:
    try:
        data = json.loads(out)
        if not isinstance(data, list):          # {} or "" must not read as "zero findings"
            raise TypeError(f"expected a JSON list, got {type(data).__name__}")
        return [Finding(line_of(d), f"{d[code_key]}: {d[msg_key]}") for d in data]
    except (ValueError, KeyError, TypeError) as e:
        raise LinterError(f"{name}: unparseable output ({e})")


def ruff_reviewer(src: str) -> list:
    # ruff exits 0 (clean) or 1 (violations); 2+ means it could not run.
    out = _run("ruff", [sys.executable, "-m", "ruff", "check", "--output-format=json", "--no-cache",
                "--isolated", f"--select={RUFF_SELECT}"], src, lambda rc: rc >= 2 or rc < 0)
    return _parse(out, lambda d: d["location"]["row"], "code", "message", "ruff")


def pylint_reviewer(src: str) -> list:
    # pylint exit code is a bitmask: 1 = fatal, 32 = usage error. 2/4/8/16 just mean messages were found.
    out = _run("pylint", [sys.executable, "-m", "pylint", "--output-format=json", "--disable=all",
                f"--enable={PYLINT_ENABLE}", "--persistent=n"], src, lambda rc: rc < 0 or bool(rc & (1 | 32)))
    return _parse(out, lambda d: d["line"], "message-id", "message", "pylint")


def available() -> dict:
    r = {}
    if installed("ruff"):
        r["ruff"] = ruff_reviewer
    if installed("pylint"):
        r["pylint"] = pylint_reviewer
    return r
