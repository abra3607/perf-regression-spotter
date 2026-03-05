"""Performance regression spotter - detect common perf anti-patterns via AST analysis."""

__version__ = "0.1.0"

from .analyzer import analyze_path, analyze_source
from .git import ChangedFile
from .patterns import PATTERNS, Finding, Pattern

__all__ = [
    "Finding",
    "Pattern",
    "PATTERNS",
    "analyze_source",
    "analyze_path",
    "ChangedFile",
]
