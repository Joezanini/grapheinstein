# Implementation Plan: Scala Graph Support

**Branch**: `016-scala-graph-support` | **Date**: 2026-12-07 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/016-scala-graph-support/spec.md`

**Note**: This plan is produced by `/speckit-plan`. Design details live in `research.md`, `data-model.md`, `contracts/`, and `quickstart.md`.

## Summary

Index `.scala` and `.sc` files into the existing project graph so Lursa can load a Scala project the same way it loads any other grapheinstein graph. Types stay `class` nodes and carry `scala_form` (`class`, `case class`, `trait`, `object`, `enum`). Functions stay `function` nodes. Methods, constructors, extension methods, and enum cases stay `method` nodes. Parameters stay one flat array with a 1-based `parameter_list`, and implicit or `using` parameters use kind `implicit`. In-project parents become an extracted `extends` edge, never `implements`. Values, variables, type aliases, and given values are not entities. A file that only partly parses keeps the entities that were read. Graph `schema_version` stays `6.0.0`. Product version becomes `0.5.0`.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: `tree-sitter` (already required) and `tree-sitter-scala` (PyPI `tree-sitter-scala` 0.26.x, grammar `tree-sitter/tree-sitter-scala`, Scala 2 brace syntax and Scala 3 significant indentation). Typer, NetworkX, and PyYAML stay as they are. See [research.md](./research.md).

**Storage**: Portable `graph.json` at schema `6.0.0`. New optional metadata: `scala_form` on Scala type nodes, `parameter_list` on Scala parameters, parameter kind `implicit`. New extracted edge type `extends`. No new config file and no new cache directory. AST cache version bumps so old pickles are not reused.

**Testing**: pytest. One Scala unit module for forms, companions, signatures, `extends` / `imports` / `calls`, skipped bindings, `.sc`, ignored `.sbt`, partial parse, and secret-file snippets. One graph-load check that `schema_version` stays `6.0.0` and a pre-feature graph still loads. Default language list includes `scala`.

**Target Platform**: Local CLI on macOS / Linux (Windows best-effort via pathlib). Fully offline. No Scala compiler.

**Project Type**: Installable CLI package. Extend the language registry, Tree-sitter query, signature capture, and graph edge set. Index, explain, path, and query keep their current commands.

**Performance Goals**: Scala files take the same single parse already used for other languages. Spec target: 200 non-ignored Scala files indexed in under 3 minutes on a developer laptop, offline, excluding install time.

**Constraints**: Local-first. No network and no Scala compiler. `.sbt` is not Scala. Unknown language names still fail the run. Snippet caps, the off switch, and the secret-path rule stay as they are. Implicit arguments that are not written in source are not calls. External or ambiguous targets get no edge.

**Scale/Scope**: One new language id, `scala`. Other languages keep their current entities. No new CLI flag.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*
*Source: `.specify/memory/constitution.md` (Grapheinstein)*

### Pre-research (Phase 0 entry)

| Gate | Status | Notes |
|------|--------|-------|
| Local-first | PASS | Parse local source only. Ignore rules and file-size skip stay. No cloud API and no compiler download. |
| CLI-first parity | PASS | `scala` joins the existing language list used by the CLI, `api.index`, and serve `POST /index`. No forked query path. |
| Provenance graph | PASS | New `extends` edges are `extracted`. `implements` stays inferred-only and is not used for Scala parents. |
| Multi-modal scope | PASS | Scala source only (`.scala`, `.sc`). Docs, PDF, image, media, SQL, and shell are unchanged. |
| Incremental simplicity | PASS | Same Tree-sitter extract path as Dart. No compiler, SemanticDB, or second graph format. |
| Schema/contract | PASS | Required fields stay. `schema_version` stays `6.0.0` so existing graphs and the Lursa load path keep working. Additive edge type, parameter kind, and optional keys are documented in `contracts/graph-json.md`. See Complexity Tracking. |

### Post-design (Phase 1 exit)

| Gate | Status | Notes |
|------|--------|-------|
| Local-first | PASS | Research R1 pins a bundled grammar wheel. Quickstart uses a local fixture only. |
| CLI-first parity | PASS | [contracts/cli.md](./contracts/cli.md) and [contracts/python-api.md](./contracts/python-api.md). |
| Provenance graph | PASS | `extends` is `extracted` and is a different type from `implements`. Imports and calls stay `extracted`. |
| Multi-modal scope | PASS | Extension map is `.scala` and `.sc` only. |
| Incremental simplicity | PASS | No new service or database. Complexity Tracking records the schema-version choice. |
| Schema/contract | PASS | Loader still accepts `6.0.0` only. Old graphs omit the new keys and still validate. This version accepts `extends`, `implicit`, `scala_form`, and `parameter_list`. |

## Project Structure

### Documentation (this feature)

```text
specs/016-scala-graph-support/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── graph-json.md
│   ├── cli.md
│   └── python-api.md
└── tasks.md             # /speckit-tasks — not created here
```

### Source Code (repository root)

```text
src/grapheinstein/
├── __init__.py                 # __version__ = 0.5.0
├── core/
│   ├── graph.py                # CODE_EDGE_TYPES += extends; parameter kind implicit; optional scala_form and parameter_list
│   ├── path.py                 # TYPE_BASE["extends"] = 1.0
│   └── parsers/
│       ├── registry.py         # language id scala; .scala and .sc
│       ├── queries/__init__.py # Scala query
│       ├── extract.py          # scala_form, parents, partial-tree keep
│       ├── signatures.py       # Scala parameter lists, implicit, constructors
│       └── resolve.py          # extends edges; AST cache version bump
└── (cli.py, api.py, serve unchanged except the language list they already read)

tests/
├── unit/test_scala_parser.py
└── fixtures/scala_project/

README.md                       # supported-language list and a short Scala section
docs/agent-integration.md       # scala_form, parameter_list, implicit, extends
CHANGELOG.md                    # 0.5.0
pyproject.toml                  # version 0.5.0; tree-sitter-scala dependency
```

**Structure Decision**: Single Python CLI package. Scala is another Tree-sitter language beside Dart. The grammar import stays inside `_load_language`, with a comment that it is local so the wheel loads only when Scala is parsed. That matches the registry's existing per-language loads.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Graph schema stays `6.0.0` while adding edge type `extends`, parameter kind `implicit`, and optional keys `scala_form` and `parameter_list` | The loader rejects every `schema_version` other than `6.0.0`, and Lursa already loads `6.0.0` graphs. The spec requires old graphs to stay valid and new Scala graphs to use that same load path. | Writing `7.0.0` would make this loader reject every existing graph. A second accepted version would be a migration feature the spec does not ask for. Older grapheinstein builds reject unknown edge types and unknown parameter kinds instead of misreading them. |

## Agent context

This repository has no `.specify/scripts/bash/update-agent-context.sh` and no `AGENTS.md`. Operator and agent-facing context for this feature is `README.md` and `docs/agent-integration.md`, updated in implementation. The plan phase does not invent that script.
