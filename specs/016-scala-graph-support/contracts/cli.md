# Contract: CLI language list includes Scala

**Feature**: `016-scala-graph-support`  
**Commands**: `grapheinstein index`, and the default index path that accepts the same options

## Language id

`scala` is a supported language name. It is included when the user does not pass a language list.

| Invocation | Scala entities |
|------------|----------------|
| `grapheinstein index . -o graph.json` | Extracted from `.scala` and `.sc` when those files are discovered |
| `grapheinstein index . --languages scala -o graph.json` | Extracted only from `.scala` and `.sc`. Other source files stay file nodes |
| `grapheinstein index . --languages java,scala -o graph.json` | Java and Scala both contribute code entities |
| `grapheinstein index . --languages scala3 -o graph.json` | Non-zero exit, error names `scala3`, no success graph |

The same strings work in config key `languages`.

## Files

| Suffix | Result when `scala` is enabled |
|--------|--------------------------------|
| `.scala` | Scala structure extraction |
| `.sc` | Scala structure extraction |
| `.sbt` | Not Scala. No Scala entities |

Ignored paths and files over the existing size limit still contribute nothing.

## Unchanged

- No new flag and no new subcommand.
- Snippet flags `--no-snippets`, `--snippet-max-lines`, and `--snippet-max-bytes` apply to Scala entities.
- Human-readable progress and warnings stay on stderr. The graph file stays at the declared output path.
- `schema_version` written to `graph.json` is `6.0.0`.
- Explain, path, query, and visualize accept a graph that contains Scala nodes and `extends` edges.

## Version

Product version `0.5.0` in `pyproject.toml`, `grapheinstein.__version__`, and `CHANGELOG.md`.
