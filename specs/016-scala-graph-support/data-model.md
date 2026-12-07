# Data Model: Scala Graph Support

Schema version stays `6.0.0`. Field rules below are the Scala additions. Existing node kinds, required metadata, and edge types remain valid when these fields are absent.

## Scala type entity

A `class` node.

| Field | Required | Rule |
|-------|----------|------|
| `name` | yes | Source name, including an operator identifier |
| `language` | yes | `scala` |
| `file` | yes | Project-relative path |
| `start_line` | yes | 1-based |
| `end_line` | when known | End of the definition |
| `scala_form` | yes for Scala types | Exactly `class`, `case class`, `trait`, `object`, or `enum` |
| `signature` | when captured | Declaration text. No `parameters` array on the type node |
| `snippet`, `snippet_truncated` | when snippets are on and the path is not secret | Same caps as other languages |

Identity: `{file}::class::{name}::{start_line}`. A class and a companion object are two nodes. They may share `name`. They do not share `scala_form` or `start_line`.

## Scala callable entity

A `function` or `method` node.

| Field | Required | Rule |
|-------|----------|------|
| `name` | yes | Function, method, `this`, enum case, or type name for the primary constructor |
| `language` | yes | `scala` |
| `file` | yes | Project-relative path |
| `start_line` | yes | 1-based |
| `qualified_name` | when it has a parent type | `{parent}.{name}` |
| `signature` | when captured | Declaration text, including type parameters |
| `parameters` | when the source has value parameters | Flat array. Empty array for a simple enum case |
| `return_type` | only when declared | Source text, collapsed |
| `snippet`, `snippet_truncated` | same rule as types | |

Identity: `{file}::{function\|method}::{name}::{start_line}`.

Kind assignment:

- Top-level function → `function`
- Function inside a type, extension, or given method → `method`
- Primary constructor, `def this`, and enum case → `method`

## Parameter

One object in `parameters`, source order across lists.

| Field | Required | Rule |
|-------|----------|------|
| `name` | yes | Non-empty string |
| `type` | only when declared | Collapsed source text, including a by-name `=>` |
| `kind` | yes | `positional`, `rest`, or `implicit` |
| `required` | yes | `false` when a default is written; otherwise `true` |
| `parameter_list` | yes on Scala parameters | Integer ≥ 1. First source parameter list is 1 |

`parameter_list` may be absent on non-Scala parameters. A present value must be an integer ≥ 1. Kind `implicit` is valid only as that role string. Existing kinds `positional`, `named`, `rest`, and `keywords` stay valid.

## Edges

All new Scala edges use provenance `extracted`.

| Type | From | To | When |
|------|------|----|------|
| `defines` | File, or owning type | Entity | Every extracted entity. A method also gets `defines` from its parent type when that type was extracted |
| `imports` | Importing file | In-project file or entity | Exactly one candidate |
| `calls` | Enclosing callable, else the file | In-project callable | The source writes the callee name and exactly one candidate matches |
| `extends` | Child type node | Parent type node | Exactly one in-project type matches that parent name |

`extends` does not require `confidence` or `evidence`. `implements` is not written for Scala parents. A wildcard import does not create an edge per member. A value, variable, or type alias produces no node and no edge.

## Not stored

- `val`, `var`, `lazy val`, type aliases, given values, anonymous functions, anonymous givens
- `.sbt` files as Scala
- Compiler-inferred implicit arguments
- Nested parameter-list objects
- A second schema version

## Validation

- `scala_form`, when present, is one of the five strings above and only on a `class` node whose `language` is `scala`.
- `extends` provenance is `extracted`.
- A parameter with kind `implicit` or a `parameter_list` field still has `name`, `kind`, and `required`.
- Graphs that omit `scala_form`, `parameter_list`, and `extends` remain valid.
- `schema_version` remains `6.0.0`.

## State

No lifecycle. Re-index overwrites the graph file with the current index command's overwrite behavior. AST cache entries from parser version `tree-sitter-v2` are not read after the bump to `tree-sitter-v3`.
