"""Per-file Tree-sitter extraction of code entities and import/call facts."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from loguru import logger
from tree_sitter import Node, Query, QueryCursor

from grapheinstein.core.parsers.queries import get_query
from grapheinstein.core.parsers.registry import get_parser_for_file
from grapheinstein.core.parsers.signatures import SnippetSettings, attach_signature


@dataclass
class CodeEntity:
    kind: str  # function | class | method
    name: str
    start_line: int
    end_line: int | None = None
    parent_class: str | None = None
    signature: str | None = None
    parameters: list[dict[str, Any]] | None = None
    return_type: str | None = None
    signature_truncated: bool = False
    snippet: str | None = None
    snippet_truncated: bool = False
    scala_form: str | None = None


@dataclass
class ImportFact:
    module: str | None = None
    names: list[str] = field(default_factory=list)
    is_relative: bool = False
    raw: str = ""


@dataclass
class CallFact:
    name: str
    start_line: int
    enclosing: str | None = None  # entity id hint: kind:name:line of enclosing fn/method


@dataclass
class ParentFact:
    """An extends/with parent written on a Scala type."""

    child_name: str
    child_line: int
    parent_name: str


@dataclass
class ExtractResult:
    entities: list[CodeEntity] = field(default_factory=list)
    imports: list[ImportFact] = field(default_factory=list)
    calls: list[CallFact] = field(default_factory=list)
    parents: list[ParentFact] = field(default_factory=list)
    skipped: bool = False
    skip_reason: str | None = None


def _node_text(node: Node, source: bytes) -> str:
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _line(node: Node) -> int:
    return node.start_point[0] + 1


def _find_enclosing_callable(node: Node, source: bytes) -> str | None:
    current = node.parent
    while current is not None:
        if current.type in {
            "function_definition",
            "function_declaration",
            "function_item",
            "method_definition",
            "method_declaration",
        }:
            name_node = current.child_by_field_name("name")
            if name_node is None:
                for child in current.children:
                    if child.type in {"identifier", "property_identifier", "field_identifier"}:
                        name_node = child
                        break
            if name_node is not None:
                kind = "method" if "method" in current.type else "function"
                return f"{kind}:{_node_text(name_node, source)}:{_line(current)}"
        current = current.parent
    return None


def _parse_python_import(node: Node, source: bytes) -> ImportFact:
    text = _node_text(node, source)
    fact = ImportFact(raw=text)
    if node.type == "import_from_statement":
        module_node = node.child_by_field_name("module_name")
        if module_node is not None:
            fact.module = _node_text(module_node, source)
            fact.is_relative = fact.module.startswith(".")
        names: list[str] = []
        for child in node.children:
            if child.type == "dotted_name" and module_node is not None and child.id == module_node.id:
                continue
            if child.type in {"dotted_name", "identifier"}:
                names.append(_node_text(child, source))
            elif child.type == "aliased_import":
                name = child.child_by_field_name("name")
                if name is not None:
                    names.append(_node_text(name, source))
        # Filter module duplicates
        if fact.module and names and names[0] == fact.module:
            names = names[1:]
        fact.names = names
    elif node.type == "import_statement":
        names = []
        for child in node.children:
            if child.type == "dotted_name":
                names.append(_node_text(child, source))
            elif child.type == "aliased_import":
                name = child.child_by_field_name("name")
                if name is not None:
                    names.append(_node_text(name, source))
        if names:
            fact.module = names[0]
            fact.names = names
    return fact


def _parse_generic_import(node: Node, source: bytes) -> ImportFact:
    text = _node_text(node, source).strip()
    fact = ImportFact(raw=text)
    # JS/TS: import x from './mod'
    if " from " in text:
        after = text.split(" from ", 1)[1].strip().rstrip(";").strip().strip("'\"")
        fact.module = after
        fact.is_relative = after.startswith(".")
    elif text.startswith("import "):
        # Go/Java style — take last path segment-ish
        rest = text[len("import ") :].strip().rstrip(";").strip().strip('"')
        fact.module = rest.strip('"').strip("'")
    elif text.startswith("#include"):
        include = text.split(None, 1)[-1].strip().strip("<>\"")
        fact.module = include
    elif text.startswith("use "):
        fact.module = text[4:].rstrip(";").strip()
    return fact


def _covering_def(def_nodes: list[Node] | None, name_node: Node) -> Node | None:
    for def_node in def_nodes or []:
        if def_node.start_byte <= name_node.start_byte <= def_node.end_byte:
            return def_node
    return None


def _capture_signature(
    entity: CodeEntity,
    def_node: Node | None,
    source: bytes,
    language_id: str,
    settings: SnippetSettings,
    file_id: str,
) -> None:
    attach_signature(
        entity,
        def_node,
        source,
        language_id,
        settings,
        file_id=file_id,
    )


_SCALA_TYPE_CAPTURES = {
    "type.def": "class",
    "trait.def": "trait",
    "object.def": "object",
    "enum.def": "enum",
}
_NAME_NODE_TYPES = frozenset({"identifier", "operator_identifier"})
_TYPE_NODE_TYPES = frozenset(
    {
        "class_definition",
        "trait_definition",
        "object_definition",
        "enum_definition",
    }
)


def _scala_name(node: Node, source: bytes) -> str | None:
    named = node.child_by_field_name("name")
    if named is not None and named.type in _NAME_NODE_TYPES:
        return _node_text(named, source)
    for child in node.children:
        if child.type in _NAME_NODE_TYPES:
            return _node_text(child, source)
    return None


def _innermost_span(
    spans: list[tuple[int, int, str, int]],
    start: int,
) -> tuple[int, int, str, int] | None:
    containing = [span for span in spans if span[0] <= start <= span[1]]
    if not containing:
        return None
    return min(containing, key=lambda span: span[1] - span[0])


def _inside_extension(node: Node) -> bool:
    current = node.parent
    while current is not None:
        if current.type == "extension_definition":
            return True
        if current.type in _TYPE_NODE_TYPES:
            return False
        current = current.parent
    return False


def _scala_call_name(node: Node, source: bytes) -> str | None:
    if node.child_count == 0:
        return None
    target = node.child(0)
    if target is None:
        return None
    if target.type == "field_expression":
        names = [child for child in target.children if child.type in _NAME_NODE_TYPES]
        if not names:
            return None
        return _node_text(names[-1], source)
    if target.type in _NAME_NODE_TYPES:
        return _node_text(target, source)
    return None


def _scala_import_names(node: Node, source: bytes) -> list[str]:
    """Simple names a Scala import actually writes. Wildcards contribute nothing."""
    selectors = [
        child for child in node.children if child.type in {"namespace_selectors", "namespace_wildcard"}
    ]
    if selectors:
        names: list[str] = []
        for child in node.children:
            if child.type != "namespace_selectors":
                continue
            for item in child.children:
                if item.type in _NAME_NODE_TYPES:
                    names.append(_node_text(item, source))
                elif item.type == "arrow_renamed_identifier":
                    originals = [part for part in item.children if part.type in _NAME_NODE_TYPES]
                    if originals:
                        names.append(_node_text(originals[0], source))
        return [name for name in names if name != "_"]
    idents = [child for child in node.children if child.type in _NAME_NODE_TYPES]
    if not idents:
        return []
    return [_node_text(idents[-1], source)]


def _scala_parent_names(clause: Node, source: bytes) -> list[str]:
    names: list[str] = []
    for child in clause.children:
        if child.type in {"type_identifier", "identifier"}:
            names.append(_node_text(child, source))
        elif child.type == "generic_type":
            for part in child.children:
                if part.type in {"type_identifier", "identifier"}:
                    names.append(_node_text(part, source))
                    break
    return names


def _owning_type(node: Node) -> Node | None:
    current = node.parent
    while current is not None:
        if current.type in _TYPE_NODE_TYPES:
            return current
        current = current.parent
    return None


def _extract_scala(
    result: ExtractResult,
    matches: list[tuple[int, dict[str, list[Node]]]],
    source: bytes,
    settings: SnippetSettings,
    file_id: str,
) -> None:
    type_spans: list[tuple[int, int, str, int]] = []
    type_nodes: list[tuple[Node, str, str]] = []
    callables: list[tuple[Node, str]] = []

    for _index, captures in matches:
        for capture, form in _SCALA_TYPE_CAPTURES.items():
            for node in captures.get(capture) or []:
                name = None
                name_nodes = captures.get(capture.replace(".def", ".name")) or []
                for name_node in name_nodes:
                    if node.start_byte <= name_node.start_byte <= node.end_byte:
                        name = _node_text(name_node, source)
                        break
                if name is None:
                    name = _scala_name(node, source)
                if not name:
                    continue
                actual = form
                if form == "class" and any(child.type == "case" for child in node.children):
                    actual = "case class"
                entity = CodeEntity(
                    kind="class",
                    name=name,
                    start_line=_line(node),
                    end_line=node.end_point[0] + 1,
                    scala_form=actual,
                )
                _capture_signature(entity, node, source, "scala", settings, file_id)
                entity.parameters = None
                result.entities.append(entity)
                type_spans.append((node.start_byte, node.end_byte, name, entity.start_line))
                type_nodes.append((node, name, actual))

        for capture in ("function.def", "case.def", "case.full", "given.def"):
            for node in captures.get(capture) or []:
                if capture == "given.def" and not any(
                    child.type == "parameters" for child in node.children
                ):
                    continue
                if capture == "function.def" and node.parent is not None and node.parent.type == "given_definition":
                    continue
                callables.append((node, capture))

    call_nodes: list[tuple[str, int, int]] = []
    for _index, captures in matches:
        for node in captures.get("import") or []:
            result.imports.append(
                ImportFact(raw=_node_text(node, source).strip(), names=_scala_import_names(node, source))
            )
        for node in captures.get("call") or []:
            name = _scala_call_name(node, source)
            if name:
                call_nodes.append((name, _line(node), node.start_byte))
        for node in captures.get("extends") or []:
            owner = _owning_type(node)
            if owner is None:
                continue
            child = _scala_name(owner, source)
            if not child:
                continue
            for parent in _scala_parent_names(node, source):
                result.parents.append(
                    ParentFact(child_name=child, child_line=_line(owner), parent_name=parent)
                )

    callable_spans: list[tuple[int, int, str, str, int]] = []
    for node, capture in callables:
        name = _scala_name(node, source)
        if name is None:
            continue
        span = _innermost_span(type_spans, node.start_byte)
        kind = "function"
        parent = None
        if (
            capture == "given.def"
            or capture.startswith("case")
            or span is not None
            or _inside_extension(node)
        ):
            kind = "method"
        if span is not None and not _inside_extension(node):
            parent = span[2]
        entity = CodeEntity(
            kind=kind,
            name=name,
            start_line=_line(node),
            end_line=node.end_point[0] + 1,
            parent_class=parent,
        )
        if capture == "case.def":
            entity.parameters = []
        _capture_signature(entity, node, source, "scala", settings, file_id)
        if capture == "case.def" and entity.parameters is None:
            entity.parameters = []
        result.entities.append(entity)
        callable_spans.append((node.start_byte, node.end_byte, kind, name, entity.start_line))

    for node, name, _form in type_nodes:
        if not any(child.type == "class_parameters" for child in node.children):
            continue
        params_node = next(child for child in node.children if child.type == "class_parameters")
        parent = name
        entity = CodeEntity(
            kind="method",
            name=name,
            start_line=_line(params_node),
            end_line=params_node.end_point[0] + 1,
            parent_class=parent,
        )
        _capture_signature(entity, node, source, "scala", settings, file_id)
        result.entities.append(entity)
        callable_spans.append((node.start_byte, node.end_byte, "method", name, entity.start_line))

    seen: set[tuple[str, str, int]] = set()
    deduped: list[CodeEntity] = []
    for entity in result.entities:
        key = (entity.kind, entity.name, entity.start_line)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(entity)
    result.entities = deduped

    for name, line, start_byte in call_nodes:
        containing = [
            item for item in callable_spans if item[0] <= start_byte <= item[1]
        ]
        enclosing = None
        if containing:
            host = min(containing, key=lambda item: item[1] - item[0])
            enclosing = f"{host[2]}:{host[3]}:{host[4]}"
        result.calls.append(CallFact(name=name, start_line=line, enclosing=enclosing))


def extract_file(
    file_path: Path,
    language_id: str,
    *,
    file_id: str,
    snippet_settings: SnippetSettings | None = None,
) -> ExtractResult:
    """Extract entities/facts from one source file. Never raises for parse issues."""
    settings = snippet_settings or SnippetSettings()
    result = ExtractResult()
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        logger.warning("Skipping unreadable file {}: {}", file_id, exc)
        result.skipped = True
        result.skip_reason = str(exc)
        return result

    try:
        source = raw.decode("utf-8")
    except UnicodeDecodeError:
        logger.warning("Skipping non-UTF-8 file {} for structure extraction", file_id)
        result.skipped = True
        result.skip_reason = "utf-8 decode failed"
        return result

    source_bytes = source.encode("utf-8")
    query_src = get_query(language_id)
    if not query_src.strip():
        return result

    try:
        parser, language = get_parser_for_file(language_id, file_path)
        tree = parser.parse(source_bytes)
        query = Query(language, query_src)
        cursor = QueryCursor(query)
        matches = cursor.matches(tree.root_node)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Structure extract failed for {}: {}", file_id, exc)
        result.skipped = True
        result.skip_reason = str(exc)
        return result

    # Tree-sitter is error-tolerant; flag files with parse errors for skip accounting
    # but still keep any entities that were confidently extracted.
    if tree.root_node.has_error:
        logger.warning(
            "Parse errors in {}; extracting best-effort structure",
            file_id,
        )
        result.skip_reason = "parse errors"

    if language_id == "scala":
        _extract_scala(result, list(matches), source_bytes, settings, file_id)
        return result

    # Track class ranges for method parent association
    class_spans: list[tuple[int, int, str]] = []

    for _pattern_index, captures in matches:
        if "class.name" in captures:
            for node in captures["class.name"]:
                name = _node_text(node, source_bytes)
                start = _line(node)
                # Prefer @class.def for end if present
                end = None
                def_nodes = captures.get("class.def") or []
                for d in def_nodes:
                    if d.start_byte <= node.start_byte <= d.end_byte:
                        end = d.end_point[0] + 1
                        class_spans.append((d.start_byte, d.end_byte, name))
                        break
                entity = CodeEntity(kind="class", name=name, start_line=start, end_line=end)
                _capture_signature(
                    entity,
                    _covering_def(def_nodes, node),
                    source_bytes,
                    language_id,
                    settings,
                    file_id,
                )
                result.entities.append(entity)

        if "function.name" in captures:
            for node in captures["function.name"]:
                # Skip if this function is nested as method capture in same match
                if "method.name" in captures:
                    continue
                name = _node_text(node, source_bytes)
                start = _line(node)
                end = None
                for d in captures.get("function.def") or []:
                    if d.start_byte <= node.start_byte <= d.end_byte:
                        end = d.end_point[0] + 1
                        break
                # Detect method via parent class span
                parent = None
                kind = "function"
                for start_b, end_b, cname in class_spans:
                    # Will fill on second pass if needed
                    _ = (start_b, end_b, cname)
                entity = CodeEntity(
                    kind=kind, name=name, start_line=start, end_line=end, parent_class=parent
                )
                _capture_signature(
                    entity,
                    _covering_def(captures.get("function.def"), node),
                    source_bytes,
                    language_id,
                    settings,
                    file_id,
                )
                result.entities.append(entity)

        if "method.name" in captures:
            for node in captures["method.name"]:
                name = _node_text(node, source_bytes)
                start = _line(node)
                end = None
                for d in captures.get("method.def") or []:
                    if d.start_byte <= node.start_byte <= d.end_byte:
                        end = d.end_point[0] + 1
                        break
                parent = None
                for start_b, end_b, cname in class_spans:
                    if start_b <= node.start_byte <= end_b:
                        parent = cname
                        break
                entity = CodeEntity(
                    kind="method",
                    name=name,
                    start_line=start,
                    end_line=end,
                    parent_class=parent,
                )
                _capture_signature(
                    entity,
                    _covering_def(captures.get("method.def"), node),
                    source_bytes,
                    language_id,
                    settings,
                    file_id,
                )
                result.entities.append(entity)

        if "import" in captures:
            for node in captures["import"]:
                if language_id == "python":
                    result.imports.append(_parse_python_import(node, source_bytes))
                else:
                    result.imports.append(_parse_generic_import(node, source_bytes))

        call_nodes = []
        if "call.name" in captures:
            call_nodes.extend(("name", n) for n in captures["call.name"])
        if "call.attr" in captures:
            call_nodes.extend(("attr", n) for n in captures["call.attr"])
        for _kind, node in call_nodes:
            name = _node_text(node, source_bytes)
            result.calls.append(
                CallFact(
                    name=name,
                    start_line=_line(node),
                    enclosing=_find_enclosing_callable(node, source_bytes),
                )
            )

    # Second pass: mark functions that fall inside class spans as methods (Python nested query may miss)
    if class_spans:
        revised: list[CodeEntity] = []
        for ent in result.entities:
            if ent.kind == "function":
                # Find byte position approximately via line — re-check against class entities
                for other in result.entities:
                    if other.kind == "class" and other.end_line and other.start_line <= ent.start_line <= other.end_line:
                        ent = replace(ent, kind="method", parent_class=other.name)
                        break
            revised.append(ent)
        # Dedupe method duplicates
        seen: set[tuple[str, str, int]] = set()
        deduped: list[CodeEntity] = []
        for ent in revised:
            key = (ent.kind, ent.name, ent.start_line)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(ent)
        result.entities = deduped

    return result
