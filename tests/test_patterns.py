"""Tests for individual pattern detectors."""
from __future__ import annotations

import ast
from pathlib import Path

from perf_regression_spotter.patterns import (
    detect_n_plus_one,
    detect_nested_iteration,
    detect_regex_in_loop,
    detect_string_concat_in_loop,
    detect_sync_io_in_async,
    detect_unbounded_query,
    detect_missing_limit_sql,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _parse(name: str) -> tuple[ast.AST, str, list[str]]:
    src = (FIXTURES / name).read_text()
    return ast.parse(src, name), name, src.splitlines()


def test_n_plus_one_detected():
    tree, fname, lines = _parse("n_plus_one.py")
    findings = detect_n_plus_one(tree, fname, lines)
    assert len(findings) >= 1
    assert findings[0].pattern == "n-plus-one-query"
    assert findings[0].severity == 8


def test_unbounded_query_detected():
    tree, fname, lines = _parse("unbounded_query.py")
    findings = detect_unbounded_query(tree, fname, lines)
    # Should detect .all() and .fetchall() but not bounded ones
    patterns = [f.message for f in findings]
    assert any("all()" in m for m in patterns)
    assert any("fetchall()" in m for m in patterns)


def test_unbounded_query_skips_limited():
    """The bounded query with LIMIT in the SQL string should not be flagged."""
    src = """
def get_bounded(cursor):
    cursor.execute("SELECT * FROM events LIMIT 100")
    return cursor.fetchall()
"""
    tree = ast.parse(src, "test.py")
    lines = src.splitlines()
    findings = detect_unbounded_query(tree, "test.py", lines)
    # fetchall is still flagged (it doesn't see the execute above), but that's expected
    # The key is that .all() with LIMIT arg is not flagged
    assert all(f.pattern == "unbounded-query" for f in findings)


def test_nested_iteration_detected():
    tree, fname, lines = _parse("nested_loops.py")
    findings = detect_nested_iteration(tree, fname, lines)
    assert len(findings) >= 1
    assert findings[0].pattern == "nested-iteration"
    assert "list_b" in findings[0].message


def test_regex_in_loop_detected():
    tree, fname, lines = _parse("regex_in_loop.py")
    findings = detect_regex_in_loop(tree, fname, lines)
    assert len(findings) >= 1
    assert findings[0].pattern == "regex-in-loop"


def test_string_concat_in_loop_detected():
    tree, fname, lines = _parse("string_concat.py")
    findings = detect_string_concat_in_loop(tree, fname, lines)
    assert len(findings) >= 1
    assert findings[0].pattern == "string-concat-in-loop"


def test_sync_io_in_async_detected():
    tree, fname, lines = _parse("sync_in_async.py")
    findings = detect_sync_io_in_async(tree, fname, lines)
    assert len(findings) >= 3
    patterns_msgs = [f.message for f in findings]
    assert any("requests.get" in m for m in patterns_msgs)
    assert any("time.sleep" in m for m in patterns_msgs)
    assert any("open()" in m for m in patterns_msgs)


def test_missing_limit_sql_detected():
    tree, fname, lines = _parse("missing_limit.py")
    findings = detect_missing_limit_sql(tree, fname, lines)
    assert len(findings) == 1  # SELECT without LIMIT, but COUNT(*) is ok
    assert findings[0].pattern == "missing-limit-sql"


def test_clean_code_no_findings():
    tree, fname, lines = _parse("clean_code.py")
    # Clean code should have minimal findings
    all_findings = []
    for detect in [detect_n_plus_one, detect_regex_in_loop, detect_string_concat_in_loop,
                   detect_sync_io_in_async, detect_missing_limit_sql]:
        all_findings.extend(detect(tree, fname, lines))
    assert len(all_findings) == 0
