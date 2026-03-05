"""Backward-compatibility tests — pin the public API surface so breaking changes fail loudly."""
from __future__ import annotations

import subprocess
import sys

import pytest


class TestPublicAPIExports:
    """Every name in __all__ must be importable from the top-level package."""

    def test_all_names_importable(self):
        import perf_regression_spotter as pkg

        assert hasattr(pkg, "__all__")
        for name in pkg.__all__:
            assert hasattr(pkg, name), f"{name} listed in __all__ but not importable"

    def test_version_exists(self):
        import perf_regression_spotter as pkg

        assert hasattr(pkg, "__version__")
        assert isinstance(pkg.__version__, str)
        assert pkg.__version__ == "0.1.0"

    def test_expected_exports(self):
        import perf_regression_spotter as pkg

        expected = {"Finding", "Pattern", "PATTERNS", "analyze_source", "analyze_path", "ChangedFile"}
        assert set(pkg.__all__) == expected


class TestFindingSchema:
    """Pin Finding.to_dict() keys so JSON consumers don't silently break."""

    def test_to_dict_keys(self):
        from perf_regression_spotter import Finding

        f = Finding(
            pattern="test-pattern",
            severity=5,
            file="test.py",
            line=1,
            message="test message",
            snippet="x = 1",
        )
        d = f.to_dict()
        expected_keys = {"pattern", "severity", "file", "line", "message", "snippet"}
        assert set(d.keys()) == expected_keys

    def test_to_dict_values(self):
        from perf_regression_spotter import Finding

        f = Finding(
            pattern="test-pattern",
            severity=5,
            file="test.py",
            line=42,
            message="test message",
            snippet="x = 1",
        )
        d = f.to_dict()
        assert d["pattern"] == "test-pattern"
        assert d["severity"] == 5
        assert d["file"] == "test.py"
        assert d["line"] == 42


class TestJSONReportSchema:
    """Pin render_json() top-level keys."""

    def test_render_json_keys(self):
        import json
        from io import StringIO

        from perf_regression_spotter import Finding
        from perf_regression_spotter.report import render_json

        findings = [
            Finding(pattern="p", severity=9, file="f.py", line=1, message="m"),
            Finding(pattern="p", severity=3, file="f.py", line=2, message="m"),
        ]
        buf = StringIO()
        render_json(findings, out=buf)
        data = json.loads(buf.getvalue())
        expected_keys = {"total", "critical", "high", "medium", "low", "findings"}
        assert set(data.keys()) == expected_keys

    def test_render_json_counts(self):
        import json
        from io import StringIO

        from perf_regression_spotter import Finding
        from perf_regression_spotter.report import render_json

        findings = [
            Finding(pattern="p", severity=9, file="f.py", line=1, message="critical"),
            Finding(pattern="p", severity=7, file="f.py", line=2, message="high"),
            Finding(pattern="p", severity=5, file="f.py", line=3, message="medium"),
            Finding(pattern="p", severity=2, file="f.py", line=4, message="low"),
        ]
        buf = StringIO()
        render_json(findings, out=buf)
        data = json.loads(buf.getvalue())
        assert data["total"] == 4
        assert data["critical"] == 1
        assert data["high"] == 1
        assert data["medium"] == 1
        assert data["low"] == 1


class TestCLIInterface:
    """Pin CLI argument names so scripts depending on the interface don't break."""

    def test_help_contains_expected_args(self):
        result = subprocess.run(
            [sys.executable, "-m", "perf_regression_spotter.cli", "--help"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        help_text = result.stdout
        assert "target" in help_text
        assert "--range" in help_text
        assert "--format" in help_text
        assert "--exit-code" in help_text


class TestSeverityLabels:
    """Pin severity thresholds so report interpretation stays consistent."""

    def test_severity_thresholds(self):
        from perf_regression_spotter.report import _severity_label

        # CRITICAL: severity >= 8
        assert _severity_label(8) == "CRITICAL"
        assert _severity_label(9) == "CRITICAL"
        assert _severity_label(10) == "CRITICAL"

        # HIGH: 6 <= severity < 8
        assert _severity_label(6) == "HIGH"
        assert _severity_label(7) == "HIGH"

        # MEDIUM: 4 <= severity < 6
        assert _severity_label(4) == "MEDIUM"
        assert _severity_label(5) == "MEDIUM"

        # LOW: severity < 4
        assert _severity_label(1) == "LOW"
        assert _severity_label(2) == "LOW"
        assert _severity_label(3) == "LOW"
