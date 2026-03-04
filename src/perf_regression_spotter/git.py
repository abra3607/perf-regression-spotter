"""Extract changed Python files from git history."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ChangedFile:
    path: Path
    source: str


def get_changed_python_files(
    repo_path: Path,
    commit_range: str | None = None,
) -> list[ChangedFile]:
    """Return Python files changed in the given commit range (or working tree)."""
    repo = str(repo_path)
    if commit_range:
        cmd = ["git", "-C", repo, "diff", "--name-only", "--diff-filter=ACMR", commit_range, "--", "*.py"]
    else:
        cmd = ["git", "-C", repo, "diff", "--name-only", "--diff-filter=ACMR", "HEAD~1", "--", "*.py"]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError:
        return []

    files: list[ChangedFile] = []
    for line in result.stdout.strip().splitlines():
        fpath = repo_path / line
        if fpath.exists() and fpath.suffix == ".py":
            files.append(ChangedFile(path=fpath, source=fpath.read_text()))
    return files


def get_all_python_files(repo_path: Path) -> list[ChangedFile]:
    """Return all Python files in a directory (non-git fallback)."""
    files: list[ChangedFile] = []
    for fpath in sorted(repo_path.rglob("*.py")):
        if ".venv" in fpath.parts or "__pycache__" in fpath.parts:
            continue
        try:
            files.append(ChangedFile(path=fpath, source=fpath.read_text()))
        except (OSError, UnicodeDecodeError):
            continue
    return files
