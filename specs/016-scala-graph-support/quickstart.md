# Quickstart: Scala Graph Support

Validation guide for `016-scala-graph-support`. Contracts: [graph-json.md](./contracts/graph-json.md), [cli.md](./contracts/cli.md), [python-api.md](./contracts/python-api.md). Field rules: [data-model.md](./data-model.md).

## Prerequisites

- Python 3.11+
- Repo install: `pip install -e ".[dev]"`
- `tree-sitter-scala` installed with that package (see `pyproject.toml`)
- No Scala compiler and no network during the index run

## Fixture

`tests/fixtures/scala_project/` contains a small mixed tree:

- Brace-syntax and indentation-syntax files with one class, one case class, one trait, one object, one enum, one top-level function, one method, and one constructor
- A companion object that shares the class name
- A method with two parameter lists, a default, a repeated parameter, an implicit or `using` parameter, and a declared return type
- An in-project import, an in-project call, and an in-project `extends` or `with` parent
- A named `val`, `var`, and type alias that must not become entities
- A `.sc` file with a named function
- A `.sbt` file that must not be parsed as Scala
- One unreadable `.scala` file
- One file with an understood method plus one construct the grammar does not accept
- One secret-pattern file name (for example `credentials.scala`)

## Run

```bash
pip install -e ".[dev]"
pytest tests/unit/test_scala_parser.py -q

grapheinstein index tests/fixtures/scala_project --languages scala -o /tmp/scala-graph.json
grapheinstein explain "hello" -i /tmp/scala-graph.json --no-summary
```

Replace `hello` with the planted method name in the fixture.

Also index a non-Scala fixture that already passes and confirm the same code-entity names.

## Expected

- `schema_version` is `6.0.0`.
- Each planted type has the matching `scala_form`. The companion object is a second `class` node with `scala_form` `object`.
- The function node type is `function`. The method, constructor, and enum cases are `method`.
- The two-list method has one `parameters` array. List numbers are `1` then `2`. The repeated parameter is `rest`. The implicit or `using` parameter is `implicit`. The defaulted parameter has `required: false`.
- The in-project import, call, and parent each exist once, with provenance `extracted`. The parent edge type is `extends`, not `implements`.
- The planted `val`, `var`, and type alias are absent.
- The `.sc` function is present. The `.sbt` file adds no Scala entity.
- The unreadable file adds no code entity. The mixed file keeps the understood method.
- The secret-pattern file has a signature and no snippet.
- `explain` returns the planted method.
- `pytest` for the Scala module passes.
- A language name that is not in the supported list exits non-zero and writes no success graph.

## Docs check

After implementation, `README.md` lists Scala, `CHANGELOG.md` has `0.5.0`, and `docs/agent-integration.md` names `scala_form`, `parameter_list`, kind `implicit`, and edge type `extends`.
