"""Scala joins the default language set and can be selected on its own."""

import json
from pathlib import Path

import pytest

from grapheinstein.api import index
from grapheinstein.core.parsers.registry import (
    CANONICAL_LANGUAGES,
    DEFAULT_LANGUAGES,
    LanguageError,
    validate_languages,
)
from grapheinstein.utils import ConfigError

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "scala_project"


def _names(tmp_path: Path, languages) -> set[str]:
    out = tmp_path / "graph.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    index(FIXTURE, output=out, languages=languages, enrich_llm=False, include_docs=False)
    data = json.loads(out.read_text())
    return {
        (node.get("metadata") or {}).get("name")
        for node in data["nodes"]
        if node.get("type") in {"class", "function", "method"}
    }


def test_languages_selection_and_unknown_name(tmp_path: Path):
    assert "scala" in CANONICAL_LANGUAGES
    assert "scala" in DEFAULT_LANGUAGES

    default_names = _names(tmp_path / "default", None)
    scala_names = _names(tmp_path / "scala", "scala")
    both_names = _names(tmp_path / "both", ["java", "scala"])

    assert "Plain" in default_names and "JavaWidget" in default_names
    assert "Plain" in scala_names and "JavaWidget" not in scala_names
    assert "Plain" in both_names and "JavaWidget" in both_names

    with pytest.raises(LanguageError, match="scala3"):
        validate_languages(["scala3"])

    missing = tmp_path / "missing" / "graph.json"
    with pytest.raises(ConfigError, match="scala3"):
        index(FIXTURE, output=missing, languages="scala3", enrich_llm=False)
    assert not missing.exists()
