# Changelog

All notable changes to grapheinstein will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.0] - 2026-12-07

### Added
- Scala language support for `.scala` and `.sc` sources: classes, case classes, traits, objects, enums, functions, methods, constructors, and enum cases
- Optional class metadata `scala_form` (`class`, `case class`, `trait`, `object`, `enum`)
- Optional parameter field `parameter_list` (1-based list number) and parameter kind `implicit` for Scala `implicit` and `using` clauses
- Extracted `extends` edges from a child type to each uniquely matched parent type

### Changed
- Package version is 0.5.0. Graph `schema_version` stays `6.0.0`. The new keys and the `extends` edge are optional, so previously indexed graphs remain valid
- AST cache identity is `tree-sitter-v3`, so cached parses from earlier versions are rebuilt

## [0.4.0] - 2026-10-23

### Added
- Optional signatures and source snippets on function, method, and class nodes for Python, JavaScript, TypeScript, and Dart (`signature`, `parameters`, `return_type`, `snippet`, `snippet_truncated`, and `signature_truncated` when the signature payload is cut)
- Config keys `snippets`, `snippet_max_lines`, and `snippet_max_bytes`, and index flags `--no-snippets`, `--snippet-max-lines`, and `--snippet-max-bytes` (defaults 40 lines and 2048 bytes; higher values are rejected)
- Snippet capture skips secret-pattern file names (`.env`, `.env.*`, names containing `secret`, `credential`, or `password`, `.pem`, `.key`, and `id_rsa`)

### Changed
- Package version is 0.4.0. Graph `schema_version` stays `6.0.0`; the new node fields are optional, so previously indexed graphs remain valid

## [0.3.0] - 2026-10-15

### Added
- Dart language support: classes, mixins, extensions, enums, functions, methods, constructors, imports/exports, and part files
- Monorepo subfolder indexing: index any subdirectory of a repository (e.g., `packages/my_package/` in a Flutter monorepo)
- Dart repos are no longer rejected as mostly non-code when Dart is enabled in languages

### Changed
- `tree-sitter-dart>=0.1` is now a required dependency

## [0.2.2] - 2026-09-14

### Added
- Structured `<output>.failure.json` sidecar with exit_code, error_category, message, and failure_details
- Stable large-repo preflight failure codes with metrics vs thresholds and suggested flags
- Operator guidance in `docs/large-repo-catalog-guidance.md`

## [Unreleased]

### Added
- Structured failure output via `<output>.failure.json` sidecar files for machine-readable error reporting
- Detailed failure information for large-repo preflight rejections including:
  - Stable failure codes (e.g., `large_repo_preflight_max_non_code_share`)
  - Actual metrics vs thresholds (non_code_share, estimated_scan_ops, etc.)
  - Context-aware suggested flags (e.g., `--code-only`)
- Error category tagging for all CLI failures (large_repo, timeout, config, io_error, etc.)
- Documentation for library catalog indexing with large-repo threshold recommendations

### Changed
- `LargeRepoError` now includes structured `failure_details` dictionary
- CLI `_fail` function accepts optional output path and failure details for structured output
- All index error handlers now write structured failure info when available

## [0.2.1] - 2026-09-13

### Added
- Warning when indexing produces an empty graph (only root directory, no files)
- Warning when graph has files but no extracted entities (all parse failures)
- Warning when parse skip ratio exceeds 50% of files
- Timeout warning when 80% of timeout budget is consumed
- Categorized error messages in CLI (Configuration, I/O, Graph validation, etc.)
- Troubleshooting section in README with common failure scenarios
- Integration and unit tests for empty/sparse graph detection
- Better error context in exception messages (includes exception type for unexpected errors)
- `GRAPHEINSTEIN_DEBUG_LOG` environment variable for debugging silent failures
- Explicit stderr flushing to ensure errors are captured even if process is killed
- At-exit handler to flush stderr before process termination

### Changed
- CLI error handling now distinguishes transient errors (I/O) from permanent errors (config, validation)
- Error messages now indicate error category to help with debugging and retry logic
- Timeout check now stores budget for warning calculation
- Error handler has fallback to raw stderr if Rich formatting fails

### Fixed
- Improved visibility of parse failures and empty graph scenarios
- Better error messages for operators running grapheinstein in automated environments (CI, Librarian)
- Stderr flushing race condition that could cause empty stderr in subprocess calls
- Error handling robustness - now has fallback if Rich fails

## [0.2.0] - (Previous release)
- Schema version 6.0.0
- Initial public release with core indexing, explain, path, and query features