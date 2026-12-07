# Research: Scala Graph Support

## R1 — Grammar

**Decision**: Depend on PyPI `tree-sitter-scala` (0.26.x, currently 0.26.14) and load it with `Language(tree_sitter_scala.language())`, the same call shape as Dart.

**Rationale**: The grammar is the official `tree-sitter/tree-sitter-scala` package. It covers Scala 2 brace syntax and Scala 3 significant indentation (`template_body` is either braces or `:` plus indent). It ships as a wheel, so indexing stays offline after install. Node names the extractor needs are already in that grammar: `class_definition`, `trait_definition`, `object_definition`, `enum_definition`, `function_definition`, `function_declaration`, `class_parameters`, `parameters`, `extends_clause`, `import_declaration`, `call_expression`, `extension_definition`, `given_definition`, `simple_enum_case`, `full_enum_case`.

**Alternatives considered**: A Scala compiler or SemanticDB was rejected because the spec forbids a compiler and inferred implicit resolution. Hand-rolled regex was rejected because indentation-sensitive Scala 3 will not stay accurate. Vendoring the C grammar was rejected while a wheel exists.

**Check during implementation**: Import `tree_sitter_scala` against the repo's `tree-sitter>=0.23`. If 0.26.x fails that load, pin the newest 0.24+ wheel that does. Do not vendor.

## R2 — Schema version

**Decision**: Keep `schema_version` `6.0.0`. Bump the product to `0.5.0`.

**Rationale**: The loader accepts only `6.0.0`. Existing Lursa graphs are `6.0.0`. The spec says old graphs stay valid and a Scala graph uses the same load path. New facts are additive: optional `scala_form`, optional `parameter_list`, allowed parameter kind `implicit`, and edge type `extends` with provenance `extracted`. This version's validator allows them. Older grapheinstein builds reject a graph that contains an unknown edge type or parameter kind rather than dropping or relabeling it.

**Alternatives considered**: `schema_version` `7.0.0` was rejected because every current graph would fail to load. Accepting both 6 and 7 was rejected as a migration feature outside this spec.

## R3 — Type form

**Decision**: Scala types are `class` nodes. Metadata `scala_form` is exactly one of `class`, `case class`, `trait`, `object`, `enum`.

**Rationale**: Clarification keeps today's entity kinds. A companion object and its class share a simple name, differ by `scala_form`, and differ by starting line, so `code_entity_id` (file, kind, name, line) keeps them distinct. A case class is a `class_definition` whose declaration includes the `case` keyword.

**Alternatives considered**: New node types for trait, object, enum, and case class were rejected in clarification. Leaving the form only inside `signature` text was rejected because tests need a structured label.

## R4 — Parameters

**Decision**: One `parameters` array in source order. Each Scala parameter includes `parameter_list` (1-based, in the order `parameters` nodes appear on that definition). Kind is `positional`, `rest` (a repeated `*` parameter), or `implicit` (a parameter in an `implicit` or `using` clause). `required` is false when the source writes a default. Declared types are source text with line breaks and repeated spaces collapsed. By-name `=>` stays inside `type`. Type-parameter lists are part of `signature` and are not value parameters. Return type is set only when the source declares one.

**Rationale**: Clarification keeps the flat array Lursa already reads and adds a list number instead of nested groups. `implicit` is a new allowed kind because folding those parameters into `positional` would tell an agent to pass compiler-supplied arguments.

**Alternatives considered**: Nested `parameter_lists` only, or storing both shapes, were rejected in clarification.

## R5 — Parent edges

**Decision**: Edge type `extends`, provenance `extracted`, direction child type → parent type. One edge per simple parent name in an `extends_clause` (including each name in an `A with B` clause) that matches exactly one in-project `class` node. Do not emit `implements`. Add `extends: 1.0` to path type weights, beside `calls` and `imports`.

**Rationale**: The spec requires a typed extracted parent link and forbids the inferred `implements` relationship. Unique in-project match is the same omission rule already used for calls. Path search should treat the link as a direct structural step.

**Alternatives considered**: Reusing `references` hides the relationship from an agent. Two edge types (`extends` and `with`) split one clause without a spec requirement.

## R6 — What becomes an entity

**Decision**:

| Source | Graph |
|--------|--------|
| `class_definition` | `class` node, `scala_form` `class` or `case class` |
| `trait_definition` | `class` node, `scala_form` `trait` |
| `object_definition` | `class` node, `scala_form` `object` |
| `enum_definition` | `class` node, `scala_form` `enum` |
| Top-level `function_definition` / `function_declaration` | `function` node |
| `function_definition` inside a type or `extension_definition` | `method` node; extension receiver remains in the signature text |
| `class_parameters` on a type | one `method` node named as the type, parameters from those lists |
| `def this` | `method` node named `this` |
| `full_enum_case` | `method` node (constructor) with that case's parameters |
| `simple_enum_case` | `method` node with an empty `parameters` array |
| `given_definition` that contains a named function | that function, as a method |
| `val_definition`, `var_definition`, `type_definition`, given value with no function | no entity |
| Anonymous function, anonymous given | no entity |

**Rationale**: Clarification limits entities to types, functions, methods, and constructors. A simple enum case is still findable by name, mapped onto `method` so no new node kind is required. Given values are values and are skipped.

**Alternatives considered**: Extracting every `val` was rejected in clarification. Omitting simple enum cases was rejected by the spec's "findable by name" rule.

## R7 — Imports, calls, and wildcards

**Decision**: Reuse unique-target resolution. An `import_declaration` links the file to an in-project entity or file only when one candidate matches. A trailing `_` wildcard does not fan out to every member. A `call_expression` links the enclosing callable (or the file) to a callee only when one in-project entity has that written name. Implicit arguments that are not written are not calls.

**Rationale**: The spec prefers a missing edge over a guessed one. Wildcard fan-out would invent links the source does not name.

**Alternatives considered**: Linking every member of a wildcard import was rejected as guessed structure.

## R8 — Partial files

**Decision**: Tree-sitter's error-tolerant tree is kept. Captured types and callables are written even when the root has an error. The unrecognized region adds no entity. The file is marked skipped for the existing incomplete-extraction summary (`skip_reason` set) without discarding those entities. A file whose tree yields no captures contributes no code entities. Either case still finishes the index. `.sbt` is absent from the extension map.

**Rationale**: Clarification says a partly understood file keeps what was understood, and a file that cannot be parsed adds nothing. The current extractor already records parse errors without aborting the run.

**Alternatives considered**: Dropping the whole file on any error node was the rejected clarification option.

## R9 — Signatures, snippets, cache

**Decision**: Scala joins `SIGNATURE_LANGUAGES`. Snippet limits, the off switch, and the secret-path rule are unchanged. Class, trait, object, and enum nodes get declaration `signature` and a snippet, and they do not get `parameters`. Bump `_AST_PARSER_VERSION` from `tree-sitter-v2` to `tree-sitter-v3`.

**Rationale**: Snippet policy already lives in one place. A cache bump stops old pickles, which lack `scala_form` and parent facts, from being reused after the extractor changes.

**Alternatives considered**: A Scala-specific snippet path was rejected because the caps and secret rule are product-wide.
