# Contract: Python API language list includes Scala

**Feature**: `016-scala-graph-support`  
**Entry**: `grapheinstein.api.index`

## Call

```python
from grapheinstein.api import index

index("/path/to/project", output="graph.json", languages="scala")
index("/path/to/project", output="graph.json", languages=["java", "scala"])
index("/path/to/project", output="graph.json")  # scala included with the default set
```

`languages` accepts the same comma-separated string or sequence the CLI accepts. `scala` is valid. An unknown name raises the existing language error and does not write a success graph.

Serve `POST /index` passes `languages` through this function. No new field and no new route.

## Result

The written graph matches [graph-json.md](./graph-json.md). `schema_version` is `6.0.0`. Explain, path, and query read that file with their current functions; a planted Scala method name is reachable without a conversion step.

Snippet keyword arguments on `index` apply to Scala entities with the current defaults and limits.
