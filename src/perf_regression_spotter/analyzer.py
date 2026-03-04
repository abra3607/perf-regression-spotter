"""AST-based analysis engine — walks files and applies pattern detectors."""
from __future__ import annotations

import ast
from pathlib import Path

from .git import ChangedFile
from .patterns import PATTERNS, Finding


def analyze_source(source: str, filename: str) -> list[Finding]:
    """Parse source code and run all pattern detectors."""
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError:
        return []

    lines = source.splitlines()
    findings: list[Finding] = []
    for pattern in PATTERNS:
        findings.extend(pattern.detect(tree, filename, lines))
    return sorted(findings, key=lambda f: f.severity, reverse=True)


def analyze_files(files: list[ChangedFile]) -> list[Finding]:
    """Analyze a list of changed files."""
    all_findings: list[Finding] = []
    for cf in files:
        all_findings.extend(analyze_source(cf.source, str(cf.path)))
    return sorted(all_findings, key=lambda f: f.severity, reverse=True)


def analyze_path(target: Path, commit_range: str | None = None) -> list[Finding]:
    """High-level entry: resolve files then analyze."""
    from .git import get_all_python_files, get_changed_python_files

    git_dir = target / ".git"
    if git_dir.is_dir() and commit_range:
        files = get_changed_python_files(target, commit_range)
    elif git_dir.is_dir():
        try:
            files = get_changed_python_files(target)
        except Exception:
            files = get_all_python_files(target)
    else:
        files = get_all_python_files(target)

    return analyze_files(files)
