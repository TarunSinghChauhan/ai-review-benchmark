"""Reviewers. Each is review(source: str) -> list[Finding]. No reviewer sees ground truth."""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import urllib.request
from pathlib import Path

from .core import Finding, ROOT


def ast_lint(src: str) -> list:
    out, lines = [], src.split("\n")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            a = node.args
            pos = a.posonlyargs + a.args
            pairs = list(zip(pos[len(pos) - len(a.defaults):], a.defaults))
            pairs += [(k, d) for k, d in zip(a.kwonlyargs, a.kw_defaults) if d is not None]
            for arg, d in pairs:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    seg, ln = ast.get_source_segment(src, d), d.lineno
                    rep = None
                    if node.lineno == ln and node.body[0].lineno > ln:
                        new = lines[ln - 1].replace(f"={seg}", "=None", 1).replace(f"= {seg}", "= None", 1)
                        ind = " " * node.body[0].col_offset
                        rep = new + "\n" + ind + f"{arg.arg} = {seg} if {arg.arg} is None else {arg.arg}"
                    out.append(Finding(ln, f"Mutable default for '{arg.arg}' is shared across calls", rep))
        elif isinstance(node, ast.Compare):
            for op, c in zip(node.ops, node.comparators):
                if (isinstance(op, (ast.Is, ast.IsNot)) and isinstance(c, ast.Constant)
                        and isinstance(c.value, (str, bytes, int, float)) and not isinstance(c.value, bool)):
                    l = lines[node.lineno - 1]
                    new = l.replace(" is not ", " != ", 1) if isinstance(op, ast.IsNot) else l.replace(" is ", " == ", 1)
                    out.append(Finding(node.lineno, "Identity comparison with a literal; use ==", new))
        elif isinstance(node, ast.ExceptHandler):
            if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                p = node.body[0]
                out.append(Finding(p.lineno, "Exception swallowed silently", " " * p.col_offset + "raise"))
    return out


RULES = [
    (r"range\(len\(", "Index loop; prefer direct iteration"),
    (r"range\(1,", "Loop starts at 1; possible off-by-one"),
    (r"\bis\s+[\"'\d]", "'is' against a literal"),
    (r"//", "Floor division truncates; intended?"),
    (r"[^/]/[^/]", "Division: check zero divisor and int/float semantics"),
    (r"=\s*(\[\]|\{\})", "Possible mutable default or shared state"),
]


def regex_heuristic(src: str) -> list:
    """Deliberately noisy: flags smells, never proposes fixes."""
    out = []
    for i, l in enumerate(src.split("\n"), 1):
        for pat, msg in RULES:
            if re.search(pat, l):
                out.append(Finding(i, msg))
                break
    return out


PROMPT = ("You review Python code. Report only real bugs. Reply with JSON only: a list of "
          '{"line": int, "message": str, "replacement": str|null}. "replacement" is the full '
          "corrected text of that line (may contain \\n for extra lines) or null. [] if no bugs.\n\n")


def parse_findings(text: str) -> list:
    try:
        data = json.loads(text[text.index("["): text.rindex("]") + 1])
        return [Finding(int(d["line"]), str(d.get("message", "")), d.get("replacement")) for d in data]
    except (ValueError, KeyError, TypeError):
        return []


def llm_reviewer(src: str) -> list:
    """Optional. Needs ANTHROPIC_API_KEY. Responses are cached in results/llm_cache for replay."""
    model = os.environ.get("REVIEW_MODEL", "claude-sonnet-5-5")
    numbered = "\n".join(f"{i}: {l}" for i, l in enumerate(src.split("\n"), 1))
    prompt = PROMPT + numbered
    cache = ROOT / "results" / "llm_cache" / (hashlib.sha256((model + prompt).encode()).hexdigest() + ".json")
    if cache.exists():
        return parse_findings(json.loads(cache.read_text())["text"])
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": model, "max_tokens": 1000, "temperature": 0,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"content-type": "application/json", "anthropic-version": "2023-06-01",
                 "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
    text = json.load(urllib.request.urlopen(req, timeout=60))["content"][0]["text"]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"model": model, "text": text}))
    return parse_findings(text)
