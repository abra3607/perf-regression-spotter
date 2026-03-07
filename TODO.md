# TD Review: perf-regression-spotter

## Test Coverage Gaps
- [ ] **test_cli.py**: No CLI integration tests. Add tests for: main() with valid dir, non-existent dir, --range param, --format json, --exit-code flag.
- [ ] **test_report.py**: No report rendering tests. Add tests for: render_table output, render_json output, empty findings.
- [ ] **test_git.py**: No git module tests. Add tests for: get_changed_python_files with mocked subprocess, get_all_python_files with tmp_path, handling of .venv/__pycache__ exclusion.

## Notes
- git.py: Uses list-based subprocess args (no shell injection risk). Good.
- patterns.py: All AST-based detectors look correct. No division-by-zero risks.
- analyzer.py: Handles SyntaxError gracefully. Good.
