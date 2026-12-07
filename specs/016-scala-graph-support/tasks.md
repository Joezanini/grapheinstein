---
description: "Task list for Scala graph support"
---

# Tasks: Scala Graph Support

**Input**: Design documents from `/specs/016-scala-graph-support/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The constitution requires tests when graph schema, provenance, or CLI language contracts change. Quickstart validates `tests/unit/test_scala_parser.py`.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project (Grapheinstein default)**: `src/grapheinstein/`, `tests/` at repository root

## Grapheinstein Task Categories *(when applicable)*

- **Ingest/parsers**: `tree-sitter-scala` registry, query, and extract (`core/parsers/`)
- **Graph**: optional `scala_form` and `parameter_list`; edge type `extends` with provenance `extracted`; schema stays `6.0.0` (`core/graph.py`)
- **Extract**: rule-based Scala entities only; no compiler and no inferred implicit calls
- **Query**: path weight for `extends` (`core/path.py`); explain/query need no new command
- **Config/cache**: AST cache version `tree-sitter-v3` (`core/parsers/resolve.py`)
- **Contracts/tests**: `tests/unit/test_scala_parser.py` and `tests/fixtures/scala_project/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the Scala grammar wheel and the product version

- [X] T001 Add `tree-sitter-scala` to `pyproject.toml`, set the package version to `0.5.0` in `pyproject.toml` and `src/grapheinstein/__init__.py`, and pin a 0.24+ wheel whose `language()` loads under the repo's `tree-sitter>=0.23` (start at 0.26.x; do not vendor the grammar)

**Checkpoint**: `import tree_sitter_scala` succeeds in the dev environment and `grapheinstein.__version__` is `0.5.0`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Language id, graph contract, and cache identity shared by every story

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 [P] Register language id `scala` in `CANONICAL_LANGUAGES`, map `.scala` and `.sc` in `EXTENSION_MAP`, and load `tree_sitter_scala.language()` inside `_load_language` in `src/grapheinstein/core/parsers/registry.py` (local import, with a comment that the grammar loads only when Scala is parsed). Do not map `.sbt`
- [X] T003 [P] In `src/grapheinstein/core/graph.py`, add `extends` to `CODE_EDGE_TYPES` with provenance `extracted` only, add `implicit` to `_PARAMETER_KINDS`, accept optional class metadata `scala_form` (`class`, `case class`, `trait`, `object`, `enum`), accept optional parameter field `parameter_list` (integer ≥ 1), and add a `scala_form` argument on `add_code_entity`. Leave `SCHEMA_VERSION` at `6.0.0`. Do not require the new keys
- [X] T004 [P] Set `TYPE_BASE["extends"]` to `1.0` in `src/grapheinstein/core/path.py`
- [X] T005 [P] Add optional `scala_form` on `CodeEntity` and an empty `parents` list on `ExtractResult` in `src/grapheinstein/core/parsers/extract.py`
- [X] T006 Pass `scala_form` through `apply_entities` in `src/grapheinstein/core/parsers/resolve.py`, bump `_AST_PARSER_VERSION` to `tree-sitter-v3`, and extend `apply_edges` so it can write `extends` edges once parent facts exist

**Checkpoint**: `scala` is a legal language id, a graph with no Scala keys still validates, and AST cache entries from `tree-sitter-v2` are not reused

---

## Phase 3: User Story 1 - Index a Scala Project into a Lursa-Ready Graph (Priority: P1) 🎯 MVP

**Goal**: `.scala` files yield `class`, `function`, and `method` nodes with `scala_form` on types, distinct companion objects, constructors, and no entities for values, variables, or type aliases

**Independent Test**: `pytest tests/unit/test_scala_parser.py -q -k entities`

### Tests for User Story 1

- [X] T007 [US1] Add a failing entities test and fixture sources in `tests/unit/test_scala_parser.py` and `tests/fixtures/scala_project/` for one class, case class, trait, object, enum, top-level function, method, primary constructor, companion object, simple enum case, parameter-bearing enum case, and a file that also has a named `val`, `var`, and type alias

### Implementation for User Story 1

- [X] T008 [US1] Add a Scala query in `src/grapheinstein/core/parsers/queries/__init__.py` for `class_definition`, `trait_definition`, `object_definition`, `enum_definition`, `function_definition`, `function_declaration`, `class_parameters`, `simple_enum_case`, and `full_enum_case`
- [X] T009 [US1] Map those captures in `src/grapheinstein/core/parsers/extract.py` to `class` / `function` / `method` entities: `scala_form` is `class`, `case class` (a `class_definition` with the `case` keyword), `trait`, `object`, or `enum`; top-level defs are functions; defs inside a type are methods; `class_parameters` become one method named as the type; `full_enum_case` and `simple_enum_case` are methods (simple cases have an empty parameter list); `def this` is a method named `this`; skip `val_definition`, `var_definition`, `type_definition`, and given values
- [X] T010 [US1] Write those entities and `defines` edges from the file and owning type in `src/grapheinstein/core/parsers/resolve.py`, using ids `{file}::{kind}::{name}::{start_line}` so a companion object stays a second `class` node

**Checkpoint**: The entities test passes. `schema_version` is `6.0.0`. The val, var, and type alias names are absent

---

## Phase 4: User Story 2 - Follow Scala Imports, Calls, and Type Parents (Priority: P1)

**Goal**: In-project imports, calls, and parent types become extracted edges. Parents use `extends`, never `implements`

**Independent Test**: `pytest tests/unit/test_scala_parser.py -q -k relations`

### Tests for User Story 2

- [X] T011 [US2] Add a failing relations test and fixture files in `tests/unit/test_scala_parser.py` and `tests/fixtures/scala_project/` with one in-project import, one in-project call, one `extends` or `with` parent, one external name, and one wildcard import

### Implementation for User Story 2

- [X] T012 [US2] Capture `import_declaration`, `call_expression`, and `extends_clause` in the Scala query in `src/grapheinstein/core/parsers/queries/__init__.py`
- [X] T013 [US2] Record import, call, and parent facts in `src/grapheinstein/core/parsers/extract.py`. A trailing `_` wildcard must not fan out to every member. Do not invent calls for implicit arguments that are not written
- [X] T014 [US2] In `src/grapheinstein/core/parsers/resolve.py`, link an import or call only when exactly one in-project candidate matches, and write `extends` from the child type to each uniquely matched parent name in the clause (including each name in `A with B`) with provenance `extracted`

**Checkpoint**: The relations test passes. External and ambiguous targets add no edge. No `implements` edge is written

---

## Phase 5: User Story 3 - Cite Scala Callables with Signatures and Short Excerpts (Priority: P1)

**Goal**: Functions, methods, and constructors carry one flat parameter array with a 1-based `parameter_list`, and snippets follow the existing caps and secret-file rule

**Independent Test**: `pytest tests/unit/test_scala_parser.py -q -k signatures`

### Tests for User Story 3

- [X] T015 [US3] Add failing signature and snippet tests in `tests/unit/test_scala_parser.py` and `tests/fixtures/scala_project/` for two parameter lists, a default, a repeated parameter, an `implicit` or `using` parameter, a declared return type, a missing return type, a short excerpt, an excerpt over 40 lines or 2048 bytes, snippets disabled, and a secret-pattern file name such as `credentials.scala`

### Implementation for User Story 3

- [X] T016 [US3] Add Scala to `SIGNATURE_LANGUAGES` and parse parameter lists in `src/grapheinstein/core/parsers/signatures.py`: one flat `parameters` array in source order; `parameter_list` starts at 1; kind is `positional`, `rest` for a repeated parameter, or `implicit` for an `implicit` or `using` clause; `required` is false when a default is written; declared types are source text with collapsed whitespace, including by-name `=>`; type parameters stay in `signature` and are not value parameters; `return_type` is set only when declared
- [X] T017 [US3] Attach that signature from the definition node in `src/grapheinstein/core/parsers/extract.py`. Type nodes get declaration `signature` and a snippet, and they do not get `parameters`. Reuse the existing snippet caps, off switch, and secret-path skip

**Checkpoint**: The signatures test passes. Disabling snippets removes excerpts and leaves signatures. The secret-pattern file has no snippet

---

## Phase 6: User Story 4 - Choose Scala among the Other Languages (Priority: P2)

**Goal**: Scala is in the default language set, can be selected alone or with Java, and an unknown language name fails the run

**Independent Test**: `pytest tests/unit/test_scala_parser.py -q -k languages`

### Tests for User Story 4

- [X] T018 [P] [US4] Add language-selection tests in `tests/unit/test_scala_languages.py` that index a mixed Java-and-Scala fixture three ways: default languages, `languages="scala"`, and `languages=["java", "scala"]`, and assert an unknown name such as `scala3` raises the existing language error and writes no success graph

### Implementation for User Story 4

- [X] T019 [US4] Keep `scala` in the default language tuple and in the unknown-language error text in `src/grapheinstein/core/parsers/registry.py`. In `src/grapheinstein/utils.py` and `src/grapheinstein/cli.py`, do not hardcode a language list that omits `scala`; keep using `DEFAULT_LANGUAGES` and the existing `--languages` option

**Checkpoint**: The languages test passes. Scala-only indexing leaves Java files as file nodes. A project with no Scala files keeps its previous code-entity names

---

## Phase 7: User Story 5 - Keep a Usable Graph When Scala Sources Are Messy (Priority: P2)

**Goal**: Brace syntax and Scala 3 indentation both contribute entities. A partly understood file keeps what was read. An unreadable file adds no code entities. `.sc` is Scala. `.sbt` is not. Ignored paths contribute nothing

**Independent Test**: `pytest tests/unit/test_scala_parser.py -q -k recovery`

### Tests for User Story 5

- [X] T020 [US5] Add failing recovery tests and fixture files in `tests/unit/test_scala_parser.py` and `tests/fixtures/scala_project/` for one brace-syntax file, one significant-indentation file, one unreadable `.scala` file, one file with an understood method plus one construct the grammar rejects, one `.sc` function, one `.sbt` file, and one Scala path excluded by ignore rules

### Implementation for User Story 5

- [X] T021 [US5] In `src/grapheinstein/core/parsers/extract.py`, keep captured Scala entities when the tree has an error, set `skip_reason` to `parse errors` without setting `skipped`, and when parsing or the query throws set `skipped` and return no entities. Leave `.sbt` unmapped in `src/grapheinstein/core/parsers/registry.py` so it never enters this path
- [X] T022 [US5] Keep the existing skip count and warning in `src/grapheinstein/core/parsers/resolve.py` so a partly read or skipped Scala file is visible in the index summary without aborting the run

**Checkpoint**: The recovery test passes. The indentation file and the `.sc` function contribute entities. The unreadable file and the ignored path do not. The mixed file keeps the understood method

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Docs and the quickstart validation pass

- [X] T023 [P] List Scala in the supported languages and add a short Scala section in `README.md`
- [X] T024 [P] Add a `0.5.0` entry in `CHANGELOG.md` for Scala entities, `scala_form`, `parameter_list`, kind `implicit`, and extracted `extends`, noting schema `6.0.0` is unchanged
- [X] T025 [P] Document `scala_form`, `parameter_list`, kind `implicit`, and edge type `extends` in `docs/agent-integration.md`
- [X] T026 Run the validation steps in `specs/016-scala-graph-support/quickstart.md`, including `pytest tests/unit/test_scala_parser.py tests/unit/test_scala_languages.py` and an explain call for the planted method

**Checkpoint**: Quickstart expectations hold, including a non-Scala fixture that still produces the same code-entity names

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on T001. Blocks every user story
- **User Story 1 (Phase 3)**: Depends on Phase 2. No dependency on later stories
- **User Story 2 (Phase 4)**: Depends on Phase 2 and on User Story 1 entities
- **User Story 3 (Phase 5)**: Depends on Phase 2 and on User Story 1 entities. Does not require User Story 2
- **User Story 4 (Phase 6)**: Depends on Phase 2. The mixed-language index assertion is meaningful after User Story 1 extraction exists
- **User Story 5 (Phase 7)**: Depends on Phase 2 and on User Story 1 extraction
- **Polish (Phase 8)**: Depends on the stories you intend to ship

### User Story Dependencies

- **User Story 1 (P1)**: First increment. MVP
- **User Story 2 (P1)**: Uses the type and callable nodes from User Story 1
- **User Story 3 (P1)**: Uses the same nodes. Can follow User Story 1 before User Story 2
- **User Story 4 (P2)**: Language gate is in the registry from Phase 2. Selection tests need extraction from User Story 1
- **User Story 5 (P2)**: Best-effort parse and `.sc` coverage need the User Story 1 query

### Within Each User Story

- Write the story test so it fails, then implement until it passes
- Query captures before extract mapping
- Extract facts before resolve writes nodes and edges

### Parallel Opportunities

- T002, T003, T004, and T005 touch different files and can run together after T001
- T006 waits for T003 and T005
- T018 can be written alongside T015 because it uses `tests/unit/test_scala_languages.py` rather than `tests/unit/test_scala_parser.py`
- T023, T024, and T025 touch different docs and can run together
- User Story 2 and User Story 3 both edit `extract.py` and should not run in parallel

---

## Parallel Example: Foundational

```bash
# After T001, different files:
Task: "T002 Register scala in src/grapheinstein/core/parsers/registry.py"
Task: "T003 Extend the graph contract in src/grapheinstein/core/graph.py"
Task: "T004 Set extends path weight in src/grapheinstein/core/path.py"
Task: "T005 Add scala_form and parents on the extract types in src/grapheinstein/core/parsers/extract.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 and Phase 2
2. Complete Phase 3 (T007 through T010)
3. Stop and run `pytest tests/unit/test_scala_parser.py -q -k entities`
4. A Scala fixture then has citable type and callable nodes on schema `6.0.0`

### Incremental Delivery

1. Setup and foundational work
2. User Story 1: entities and forms
3. User Story 2: imports, calls, and `extends`
4. User Story 3: signatures and snippets
5. User Story 4: language selection
6. User Story 5: partial files, `.sc`, and ignore rules
7. Polish and the quickstart commands

### Parallel Team Strategy

1. One person finishes T001, then the team splits T002–T005
2. After T006 and User Story 1, one person can take User Story 3 (signatures) only after User Story 2 has finished with `extract.py`, or the same person continues in order
3. Docs tasks T023–T025 can start once the field names are stable

---

## Notes

- [P] tasks use different files and do not depend on an unfinished task
- Schema stays `6.0.0`. Do not write `implements` for Scala parents
- Do not extract vals, vars, type aliases, given values, or unwritten implicit arguments
- Commit after each task or logical group
- Stop at any checkpoint and run that story's independent test
