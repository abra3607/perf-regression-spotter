"""Integration tests for the analysis pipeline."""
from __future__ import annotations

from pathlib import Path

from perf_regression_spotter.analyzer import analyze_source, analyze_files
from perf_regression_spotter.git import ChangedFile


FIXTURES = Path(__file__).parent / "fixtures"


def test_analyze_source_n_plus_one():
    src = (FIXTURES / "n_plus_one.py").read_text()
    findings = analyze_source(src, "n_plus_one.py")
    assert any(f.pattern == "n-plus-one-query" for f in findings)


def test_analyze_source_sync_in_async():
    src = (FIXTURES / "sync_in_async.py").read_text()
    findings = analyze_source(src, "sync_in_async.py")
    assert any(f.pattern == "sync-io-in-async" for f in findings)


def test_analyze_source_returns_sorted_by_severity():
    src = (FIXTURES / "sync_in_async.py").read_text()
    findings = analyze_source(src, "sync_in_async.py")
    severities = [f.severity for f in findings]
    assert severities == sorted(severities, reverse=True)


def test_analyze_source_syntax_error():
    findings = analyze_source("def broken(:", "bad.py")
    assert findings == []


def test_analyze_files_multiple():
    files = [
        ChangedFile(path=FIXTURES / "n_plus_one.py", source=(FIXTURES / "n_plus_one.py").read_text()),
        ChangedFile(path=FIXTURES / "regex_in_loop.py", source=(FIXTURES / "regex_in_loop.py").read_text()),
    ]
    findings = analyze_files(files)
    patterns = {f.pattern for f in findings}
    assert "n-plus-one-query" in patterns
    assert "regex-in-loop" in patterns


def test_analyze_clean_code_minimal_findings():
    src = (FIXTURES / "clean_code.py").read_text()
    findings = analyze_source(src, "clean_code.py")
    # The clean code fixture might flag .all() as unbounded — that's ok
    # But should NOT have n+1, regex-in-loop, string-concat, sync-io, or missing-limit
    bad_patterns = {"n-plus-one-query", "regex-in-loop", "string-concat-in-loop",
                    "sync-io-in-async", "missing-limit-sql"}
    found_bad = {f.pattern for f in findings} & bad_patterns
    assert not found_bad, f"Clean code should not trigger: {found_bad}"


def test_analyze_json_output():
    """Test that findings serialize to JSON correctly."""
    src = (FIXTURES / "n_plus_one.py").read_text()
    findings = analyze_source(src, "n_plus_one.py")
    assert len(findings) > 0
    d = findings[0].to_dict()
    assert "pattern" in d
    assert "severity" in d
    assert "line" in d
    assert "message" in d
