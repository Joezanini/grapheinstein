# Contract: Scala additions to graph.json (schema_version 6.0.0)

**Feature**: `016-scala-graph-support`  
**Schema**: `6.0.0` (unchanged)  
**Compatibility**: Graphs from before this feature stay valid. They have no `scala_form`, no `parameter_list`, and no `extends` edges. This version accepts those additions. Required node fields and provenance values do not change.

## Type node

```json
{
  "id": "src/User.scala::class::User::1",
  "type": "class",
  "metadata": {
    "name": "User",
    "language": "scala",
    "file": "src/User.scala",
    "start_line": 1,
    "end_line": 12,
    "scala_form": "case class",
    "signature": "case class User(name: String, age: Int = 0)",
    "snippet": "case class User(name: String, age: Int = 0)",
    "snippet_truncated": false
  }
}
```

`scala_form` is `class`, `case class`, `trait`, `object`, or `enum`. Type nodes do not include `parameters`.

A companion object is a second `class` node with `scala_form` `object` and a different `start_line`.

## Callable node

```json
{
  "id": "src/Greeter.scala::method::hello::4",
  "type": "method",
  "metadata": {
    "name": "hello",
    "language": "scala",
    "file": "src/Greeter.scala",
    "start_line": 4,
    "qualified_name": "Greeter.hello",
    "signature": "def hello(name: String)(using Context): Unit",
    "parameters": [
      {"name": "name", "type": "String", "kind": "positional", "required": true, "parameter_list": 1},
      {"name": "ctx", "type": "Context", "kind": "implicit", "required": true, "parameter_list": 2}
    ],
    "return_type": "Unit"
  }
}
```

`parameter_list` is 1-based and follows source order. Kind `rest` is a repeated parameter. Kind `implicit` covers both an `implicit` parameter list and a `using` clause. `type` and `return_type` are omitted when the source does not declare them.

A primary constructor and a parameter-bearing enum case are `method` nodes. A simple enum case is a `method` node with `"parameters": []`.

## Extends edge

```json
{
  "source": "src/Admin.scala::class::Admin::1",
  "target": "src/User.scala::class::User::1",
  "type": "extends",
  "provenance": "extracted"
}
```

Direction is child → parent. `provenance` is `extracted`. This edge is not `implements` and does not carry `confidence` or `evidence`. An in-project `with` parent uses the same edge type.

`defines`, `imports`, and `calls` are unchanged and stay `extracted`.

## Readers

- MUST keep accepting `schema_version` `6.0.0`.
- MUST NOT require `scala_form`, `parameter_list`, or `extends`.
- MUST accept parameter kind `implicit` and edge type `extends` when present.
- MUST NOT treat an `extends` edge as `implements`.
