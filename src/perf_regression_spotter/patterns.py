"""Pattern definitions for performance regression detection."""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Finding:
    pattern: str
    severity: int  # 1-10
    file: str
    line: int
    message: str
    snippet: str = ""

    def to_dict(self) -> dict:
        return {
            "pattern": self.pattern,
            "severity": self.severity,
            "file": self.file,
            "line": self.line,
            "message": self.message,
            "snippet": self.snippet,
        }


@dataclass
class Pattern:
    name: str
    severity: int
    description: str
    detect: Callable[[ast.AST, str, list[str]], list[Finding]]


def _get_source_line(lines: list[str], lineno: int) -> str:
    if 0 < lineno <= len(lines):
        return lines[lineno - 1].strip()
    return ""


def _is_in_loop(node: ast.AST, parents: dict[int, ast.AST]) -> bool:
    """Check if node is nested inside a for/while loop."""
    current = id(node)
    while current in parents:
        parent = parents[current]
        if isinstance(parent, (ast.For, ast.While)):
            return True
        current = id(parent)
    return False


def _build_parent_map(tree: ast.AST) -> dict[int, ast.AST]:
    parents: dict[int, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[id(child)] = node
    return parents


# ── Detector: N+1 queries in loops ─────────────────────────────

DB_CALL_ATTRS = {
    "execute", "fetchone", "fetchall", "fetchmany",
    "query", "filter", "filter_by", "get", "all", "first", "one",
    "find", "find_one", "find_many", "aggregate",
    "select", "insert", "update", "delete",
}


def detect_n_plus_one(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.For, ast.While)):
            continue
        for child in ast.walk(node):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Attribute):
                if child.func.attr in DB_CALL_ATTRS:
                    findings.append(Finding(
                        pattern="n-plus-one-query",
                        severity=8,
                        file=filename,
                        line=child.lineno,
                        message=f"Database call `{child.func.attr}()` inside loop — potential N+1 query",
                        snippet=_get_source_line(lines, child.lineno),
                    ))
    return findings


# ── Detector: unbounded queries (missing LIMIT) ────────────────

def detect_unbounded_query(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("all", "fetchall", "find"):
            # Check if .limit() is chained nearby or LIMIT in string args
            has_limit = False
            # Check string args for LIMIT clause
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    if "LIMIT" in arg.value.upper() or "limit" in arg.value:
                        has_limit = True
            if not has_limit:
                findings.append(Finding(
                    pattern="unbounded-query",
                    severity=6,
                    file=filename,
                    line=node.lineno,
                    message=f"Potentially unbounded query `{node.func.attr}()` — consider adding LIMIT/pagination",
                    snippet=_get_source_line(lines, node.lineno),
                ))
    return findings


# ── Detector: nested iteration ──────────────────────────────────

def detect_nested_iteration(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.For, ast.While)):
            continue
        for child in ast.walk(node):
            if child is node:
                continue
            if isinstance(child, (ast.For, ast.While)):
                # Check if inner loop iterates over a name (collection)
                if isinstance(child, ast.For) and isinstance(child.iter, ast.Name):
                    findings.append(Finding(
                        pattern="nested-iteration",
                        severity=5,
                        file=filename,
                        line=child.lineno,
                        message=f"Nested loop over `{child.iter.id}` — O(n*m) complexity, consider using a set/dict for lookup",
                        snippet=_get_source_line(lines, child.lineno),
                    ))
    return findings


# ── Detector: regex compile in hot path ─────────────────────────

def detect_regex_in_loop(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    parents = _build_parent_map(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        is_re_call = False
        if isinstance(node.func, ast.Attribute):
            if node.func.attr in ("compile", "match", "search", "findall", "sub", "fullmatch"):
                if isinstance(node.func.value, ast.Name) and node.func.value.id == "re":
                    is_re_call = True
        if is_re_call and _is_in_loop(node, parents):
            findings.append(Finding(
                pattern="regex-in-loop",
                severity=5,
                file=filename,
                line=node.lineno,
                message=f"Regex `re.{node.func.attr}()` called inside loop — compile pattern outside loop",
                snippet=_get_source_line(lines, node.lineno),
            ))
    return findings


# ── Detector: string concat in loop ─────────────────────────────

def detect_string_concat_in_loop(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.For, ast.While)):
            continue
        for child in ast.walk(node):
            # x += "..." or x = x + "..."
            if isinstance(child, ast.AugAssign) and isinstance(child.op, ast.Add):
                if isinstance(child.value, ast.Constant) and isinstance(child.value.value, str):
                    findings.append(Finding(
                        pattern="string-concat-in-loop",
                        severity=4,
                        file=filename,
                        line=child.lineno,
                        message="String concatenation with `+=` inside loop — use list + join instead",
                        snippet=_get_source_line(lines, child.lineno),
                    ))
                elif isinstance(child.value, (ast.Name, ast.Call, ast.JoinedStr, ast.BinOp)):
                    # Could be string concat — flag if target looks like a string accumulator
                    findings.append(Finding(
                        pattern="string-concat-in-loop",
                        severity=3,
                        file=filename,
                        line=child.lineno,
                        message="Possible string concatenation with `+=` inside loop — consider list + join",
                        snippet=_get_source_line(lines, child.lineno),
                    ))
    return findings


# ── Detector: sync I/O in async function ────────────────────────

SYNC_IO_FUNCS = {"open", "input", "print"}
SYNC_IO_ATTRS = {
    "read", "write", "readline", "readlines", "seek",
    "urlopen", "urlretrieve",
    "get", "post", "put", "delete", "patch", "head",  # requests.*
    "connect", "send", "recv", "sendall",  # socket
    "sleep",  # time.sleep
}


def detect_sync_io_in_async(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.AsyncFunctionDef):
            continue
        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue
            # time.sleep()
            if (isinstance(child.func, ast.Attribute)
                    and child.func.attr == "sleep"
                    and isinstance(child.func.value, ast.Name)
                    and child.func.value.id == "time"):
                findings.append(Finding(
                    pattern="sync-io-in-async",
                    severity=7,
                    file=filename,
                    line=child.lineno,
                    message="`time.sleep()` in async function — use `await asyncio.sleep()` instead",
                    snippet=_get_source_line(lines, child.lineno),
                ))
            # open() builtin
            elif isinstance(child.func, ast.Name) and child.func.id == "open":
                findings.append(Finding(
                    pattern="sync-io-in-async",
                    severity=6,
                    file=filename,
                    line=child.lineno,
                    message="`open()` in async function — use `aiofiles.open()` or run in executor",
                    snippet=_get_source_line(lines, child.lineno),
                ))
            # requests.get/post/etc
            elif (isinstance(child.func, ast.Attribute)
                    and child.func.attr in ("get", "post", "put", "delete", "patch")
                    and isinstance(child.func.value, ast.Name)
                    and child.func.value.id == "requests"):
                findings.append(Finding(
                    pattern="sync-io-in-async",
                    severity=7,
                    file=filename,
                    line=child.lineno,
                    message=f"`requests.{child.func.attr}()` in async function — use httpx or aiohttp",
                    snippet=_get_source_line(lines, child.lineno),
                ))
    return findings


# ── Detector: missing LIMIT in raw SQL ──────────────────────────

def detect_missing_limit_sql(tree: ast.AST, filename: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("execute", "executemany"):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    sql = arg.value.upper()
                    if "SELECT" in sql and "LIMIT" not in sql and "COUNT" not in sql:
                        findings.append(Finding(
                            pattern="missing-limit-sql",
                            severity=5,
                            file=filename,
                            line=node.lineno,
                            message="SELECT query without LIMIT clause — may return unbounded results",
                            snippet=_get_source_line(lines, node.lineno),
                        ))
    return findings


# ── Pattern registry ────────────────────────────────────────────

PATTERNS: list[Pattern] = [
    Pattern("n-plus-one-query", 8, "Database call inside loop (N+1 query pattern)", detect_n_plus_one),
    Pattern("unbounded-query", 6, "Query without pagination or LIMIT", detect_unbounded_query),
    Pattern("nested-iteration", 5, "Nested loop over collections (O(n*m))", detect_nested_iteration),
    Pattern("regex-in-loop", 5, "Regex compilation/matching inside loop", detect_regex_in_loop),
    Pattern("string-concat-in-loop", 4, "String concatenation inside loop", detect_string_concat_in_loop),
    Pattern("sync-io-in-async", 7, "Synchronous I/O inside async function", detect_sync_io_in_async),
    Pattern("missing-limit-sql", 5, "SQL SELECT without LIMIT clause", detect_missing_limit_sql),
]
