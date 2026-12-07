"""Scala source becomes the same graph.json contract the other languages use."""

import json
from pathlib import Path

from grapheinstein.api import index

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "scala_project"


def _graph(tmp_path: Path, **kwargs) -> dict:
    out = tmp_path / "graph.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    index(FIXTURE, output=out, enrich_llm=False, include_docs=False, **kwargs)
    return json.loads(out.read_text())


def _code_nodes(data: dict) -> list[dict]:
    return [node for node in data["nodes"] if node.get("type") in {"class", "function", "method"}]


def _meta(node: dict) -> dict:
    return node.get("metadata") or {}


def _named(data: dict, kind: str, name: str) -> list[dict]:
    return [
        node
        for node in _code_nodes(data)
        if node.get("type") == kind and _meta(node).get("name") == name
    ]


def _edges(data: dict, edge_type: str) -> list[dict]:
    return [link for link in data["links"] if link.get("type") == edge_type]


def test_entities_scala_forms_and_skipped_bindings(tmp_path: Path):
    data = _graph(tmp_path, languages="scala")
    assert data["schema_version"] == "6.0.0"

    forms = {
        (_meta(node).get("name"), _meta(node).get("scala_form"), _meta(node).get("start_line"))
        for node in _named(data, "class", "Plain")
    }
    assert ("Plain", "class", 1) in forms
    assert ("Plain", "object", 9) in forms
    assert _meta(_named(data, "class", "Box")[0]).get("scala_form") == "case class"
    assert _meta(_named(data, "class", "Widget")[0]).get("scala_form") == "trait"
    assert _meta(_named(data, "class", "App")[0]).get("scala_form") == "object"
    assert _meta(_named(data, "class", "Color")[0]).get("scala_form") == "enum"

    assert _named(data, "function", "topLevel")
    assert _named(data, "method", "greet")
    assert _named(data, "method", "this")
    assert _named(data, "method", "hello")
    assert _named(data, "method", "shout")
    assert _named(data, "method", "cmp")

    red = _named(data, "method", "Red")[0]
    assert _meta(red).get("parameters") == []
    green = _meta(_named(data, "method", "Green")[0])
    assert green["parameters"][0]["name"] == "code"

    constructor = _named(data, "method", "Plain")[0]
    assert _meta(constructor)["parameters"][0]["name"] == "name"
    assert "parameters" not in _meta(_named(data, "class", "Box")[0])

    names = {_meta(node).get("name") for node in _code_nodes(data)}
    assert "keptValue" not in names
    assert "keptVar" not in names
    assert "Alias" not in names
    assert "ord" not in names

    by_id = {node["id"]: node for node in data["nodes"]}
    helper_id = _named(data, "method", "helper")[0]["id"]
    owners = [
        by_id[link["source"]]
        for link in _edges(data, "defines")
        if link["target"] == helper_id and by_id[link["source"]].get("type") == "class"
    ]
    assert len(owners) == 1
    assert _meta(owners[0]).get("scala_form") == "object"
    assert all(link.get("provenance") == "extracted" for link in _edges(data, "defines"))


def test_relations_imports_calls_and_extends(tmp_path: Path):
    data = _graph(tmp_path, languages="scala")
    by_id = {node["id"]: node for node in data["nodes"]}

    imports = _edges(data, "imports")
    assert len(imports) == 1
    assert imports[0]["provenance"] == "extracted"
    assert _meta(by_id[imports[0]["target"]]).get("name") == "Widget"

    calls = _edges(data, "calls")
    assert len(calls) == 1
    assert calls[0]["provenance"] == "extracted"
    assert _meta(by_id[calls[0]["source"]]).get("name") == "run"
    assert _meta(by_id[calls[0]["target"]]).get("name") == "greet"

    extends = _edges(data, "extends")
    pairs = {
        (
            _meta(by_id[link["source"]]).get("name"),
            _meta(by_id[link["target"]]).get("name"),
            link["provenance"],
        )
        for link in extends
    }
    assert ("Child", "Widget", "extracted") in pairs
    assert ("Child", "Marker", "extracted") in pairs
    assert ("Plain", "Widget", "extracted") in pairs
    assert _edges(data, "implements") == []


def test_signatures_parameter_lists_and_snippets(tmp_path: Path):
    data = _graph(tmp_path, languages="scala")
    multi = _meta(_named(data, "function", "multi")[0])
    params = multi["parameters"]
    assert [item["parameter_list"] for item in params] == [1, 1, 2, 3]
    assert params[1]["name"] == "b" and params[1]["required"] is False
    assert params[2]["kind"] == "implicit" and params[2]["name"] == "ctx"
    assert params[3]["kind"] == "rest" and params[3]["name"] == "items"
    assert multi["return_type"] == "Boolean"
    assert "Ord[Int]" in multi["signature"]

    bare = _meta(_named(data, "function", "bare")[0])
    assert "return_type" not in bare

    by_name = _meta(_named(data, "function", "byName")[0])
    assert by_name["parameters"][0]["type"] == "=> Int"

    identity = _meta(_named(data, "function", "id")[0])
    assert "[A]" in identity["signature"]
    assert [item["name"] for item in identity["parameters"]] == ["value"]

    long_form = _meta(_named(data, "class", "LongForm")[0])
    assert long_form["snippet_truncated"] is True
    assert long_form["snippet"].count("\n") + 1 <= 40

    secret = _meta(_named(data, "function", "token")[0])
    assert "signature" in secret
    assert "snippet" not in secret

    quiet = _graph(tmp_path / "quiet", languages="scala", snippets=False)
    quiet_multi = _meta(_named(quiet, "function", "multi")[0])
    assert "signature" in quiet_multi
    assert "snippet" not in quiet_multi


def test_recovery_partial_files_scripts_and_ignores(tmp_path: Path):
    data = _graph(tmp_path, languages="scala")
    names = {_meta(node).get("name") for node in _code_nodes(data)}
    files = {node["id"] for node in data["nodes"] if node.get("type") == "file"}

    assert "inner" in names
    assert "scriptFn" in names
    assert "kept" in names
    assert "notScala" not in names
    assert "skippedFn" not in names
    assert any(file_id.endswith("broken.scala") for file_id in files)
    assert not any(
        _meta(node).get("file", "").endswith("broken.scala") for node in _code_nodes(data)
    )
    assert not any(file_id.endswith("Skip.scala") for file_id in files)
    assert any(file_id.endswith("build.sbt") for file_id in files)
