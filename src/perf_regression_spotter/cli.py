"""CLI entry point for perf-regression-spotter."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .analyzer import analyze_path
from .report import render_json, render_table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="perf-regression",
        description="Detect potential performance regressions in Python code",
    )
    parser.add_argument("target", nargs="?", default=".", help="Repository or directory to scan")
    parser.add_argument("--range", dest="commit_range", help="Git commit range to diff (e.g. main..HEAD)")
    parser.add_argument("--format", choices=["table", "json"], default="table", help="Output format")
    parser.add_argument("--exit-code", action="store_true", help="Exit with code 1 if high/critical findings")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"Error: {target} is not a directory", file=sys.stderr)
        return 2

    findings = analyze_path(target, args.commit_range)

    if args.format == "json":
        render_json(findings)
    else:
        render_table(findings)

    if args.exit_code:
        has_critical = any(f.severity >= 6 for f in findings)
        return 1 if has_critical else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
