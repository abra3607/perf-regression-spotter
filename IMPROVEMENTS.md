# Cross-Project Improvement Roadmap

Prioritized improvement ideas for the analysis tools suite (11 projects sharing a common architecture).

## Priority 1: Bug Fixes

### 1.1 Wrong main() return types

pii-scanner (src/pii_scanner/cli.py:11) and semantic-diff (src/semantic_diff/cli.py:74) declare main() returning None but the convention across all other projects is returning int with exit-code semantics. pii-scanner even calls sys.exit(1) internally, making the annotation a lie. semantic-diff has no exit-code logic at all and always exits 0 regardless of findings.

schema-evolution-advisor (src/schema_evolution_advisor/cli.py:11) returns int correctly but is missing the argv parameter (def main() vs the standard def main(argv=None)), making it untestable without monkeypatching sys.argv.

Fix: Align all three to def main(argv=None) returning int.

### 1.2 Missing --exit-code CLI flag

semantic-diff and roadmap-entropy are missing the --exit-code flag that all other 9 projects implement. This flag is critical for CI integration (non-zero exit when findings exceed a threshold).

- semantic-diff: flag completely absent, no exit-code logic
- roadmap-entropy: returns int from main() but has no --exit-code argparse flag (dest fmt instead of output_format is also inconsistent)

Fix: Add --exit-code with threshold logic matching the established pattern.

## Priority 2: Extract Shared CLI Toolkit

### 2.1 Argparse boilerplate (~95% identical across 10 projects)

Every project independently defines:
- ArgumentParser with prog, description
- --format with choices table/json, dest=output_format (except roadmap-entropy which uses dest=fmt)
- --exit-code flag with threshold semantics
- Positional path argument(s)
- main() function wiring: parse, analyze, render, exit-code check

A shared analysis_toolkit package could provide a base CLI class that handles all common arguments, leaving each project to define only its specific flags.

Impact: ~60 lines of boilerplate removed per project. Bug fixes (like the --exit-code issues above) would be fixed once.

### 2.2 Format dispatch logic

Every project has nearly identical format dispatch: check output_format, call render_json or render_table. This should be a single shared function.

## Priority 3: Standardize JSON Output Envelope

Two patterns exist across projects:

Wrapped (majority, correct): total count + findings array + summary object
- bus-factor-analyzer, dep-risk-scanner, pii-scanner, perf-regression-spotter, knowledge-silo-detector, roadmap-entropy, test-flakiness-analyzer

Bare array (inconsistent): just an array of finding objects
- doc-drift-detector (report.py:47-60)
- schema-evolution-advisor (report.py:57-70)

Bare arrays break forward compatibility (cannot add metadata without breaking consumers) and are harder to introspect. Standardize on the wrapped format with at minimum findings array and summary object.

## Priority 4: Extract Rich Table Rendering Base

RISK_COLORS / SEVERITY_COLORS dictionaries are copy-pasted across 8 projects with minor variations:

- bus-factor-analyzer: RISK_COLORS with CRITICAL=bold red, HIGH=red, MEDIUM=yellow, LOW=green
- dep-risk-scanner: RISK_COLORS adds OK=green, LOW=cyan
- knowledge-silo-detector: RISK_COLORS with LOW=cyan variant
- pii-scanner: SEVERITY_COLORS (same structure, different name)
- doc-drift-detector: SEVERITY_COLORS (same structure, different name)
- perf-regression-spotter: SEVERITY_COLORS with range-based lookup (unique)
- roadmap-entropy: RISK_COLORS with lowercase keys (low, moderate, high, critical)
- schema-evolution-advisor: RISK_COLORS with domain-specific keys (safe, cautious, dangerous)

A shared module should provide:
- Canonical SEVERITY_COLORS with case-insensitive lookup
- SummaryTable base class handling Rich table creation, column definitions, and severity-colored output
- Shared summary footer rendering (total counts, severity breakdown)

## Priority 5: Add CI/CD

Zero projects have GitHub Actions workflows, pre-commit configs, or linting configuration.

Recommended baseline (add to all projects via shared template):
- pytest with coverage
- ruff lint + format check
- mypy strict mode

Plus a shared pre-commit config with ruff and mypy hooks.

Given the high code similarity, a single reusable workflow referenced via uses: would be ideal.

## Priority 6: Merge event-taxonomy Feature Branch

All meaningful code in event-taxonomy lives on the event-taxonomy/normalize-schema branch. The main branch is essentially empty. This should be merged or the branch should become the new main.

## Priority 7: Meta-Orchestrator

A CLI tool that runs all analysis tools against a target repo and produces a unified report. This becomes practical after Priority 2 (shared toolkit) standardizes the interfaces.

Each tool would be a plugin with a standard analyze(path) -> Report interface.

## Priority 8: Add Type Checking

No project has mypy or pyright configuration. Adding mypy strict mode to each pyproject.toml would have caught the return-type bugs in Priority 1 automatically.

Recommended: add to CI (Priority 5) and fix all existing type errors in a single pass.

---

## Effort Estimates

| Priority | Effort | Impact | Dependencies |
|----------|--------|--------|-------------|
| P1: Bug fixes | Small (1-2h) | High (correctness) | None |
| P2: Shared CLI toolkit | Medium (1-2d) | High (maintainability) | None |
| P3: JSON envelope | Small (2-3h) | Medium (API consistency) | None |
| P4: Rich rendering base | Medium (1d) | Medium (DRY) | P2 ideally |
| P5: CI/CD | Medium (1d) | High (quality gates) | P8 ideally |
| P6: event-taxonomy merge | Small (30min) | Low (unblocks that project) | None |
| P7: Meta-orchestrator | Large (3-5d) | High (user value) | P2, P3 |
| P8: Type checking | Medium (1d) | High (prevents bugs) | None |
