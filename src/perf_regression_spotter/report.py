"""Output formatting: Rich table and JSON."""
from __future__ import annotations

import json
import sys
from typing import TextIO

from rich.console import Console
from rich.table import Table

from .patterns import Finding


SEVERITY_COLORS = {
    range(8, 11): "bold red",
    range(6, 8): "red",
    range(4, 6): "yellow",
    range(1, 4): "cyan",
}


def _severity_color(severity: int) -> str:
    for r, color in SEVERITY_COLORS.items():
        if severity in r:
            return color
    return "white"


def _severity_label(severity: int) -> str:
    if severity >= 8:
        return "CRITICAL"
    if severity >= 6:
        return "HIGH"
    if severity >= 4:
        return "MEDIUM"
    return "LOW"


def render_table(findings: list[Finding], out: TextIO = sys.stdout) -> None:
    console = Console(file=out)

    if not findings:
        console.print("[green]No performance regressions detected.[/green]")
        return

    table = Table(title="Performance Regression Report", show_lines=True)
    table.add_column("Sev", justify="center", width=4)
    table.add_column("Level", justify="center")
    table.add_column("Pattern", style="bold")
    table.add_column("File")
    table.add_column("Line", justify="right")
    table.add_column("Message")

    for f in sorted(findings, key=lambda x: x.severity, reverse=True):
        color = _severity_color(f.severity)
        table.add_row(
            f"[{color}]{f.severity}[/{color}]",
            f"[{color}]{_severity_label(f.severity)}[/{color}]",
            f.pattern,
            f.file,
            str(f.line),
            f.message,
        )

    console.print(table)

    total = len(findings)
    critical = sum(1 for f in findings if f.severity >= 8)
    high = sum(1 for f in findings if 6 <= f.severity < 8)
    console.print(f"\n[bold]{total}[/bold] potential regressions found. ", end="")
    if critical or high:
        console.print(f"[red]{critical} critical, {high} high severity.[/red]")
    else:
        console.print("[yellow]Review medium/low findings for optimization opportunities.[/yellow]")


def render_json(findings: list[Finding], out: TextIO = sys.stdout) -> str:
    report = {
        "total": len(findings),
        "critical": sum(1 for f in findings if f.severity >= 8),
        "high": sum(1 for f in findings if 6 <= f.severity < 8),
        "medium": sum(1 for f in findings if 4 <= f.severity < 6),
        "low": sum(1 for f in findings if f.severity < 4),
        "findings": [f.to_dict() for f in sorted(findings, key=lambda x: x.severity, reverse=True)],
    }
    output = json.dumps(report, indent=2)
    out.write(output + "\n")
    return output
