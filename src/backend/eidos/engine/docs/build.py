"""Which documents a code base gets, and what each is built from."""

from __future__ import annotations

from typing import Any

from eidos.engine.docs.generator import (
    generate_architecture,
    generate_flow_doc,
    generate_module_doc,
    generate_readme,
    generate_runbook,
)
from eidos.engine.docs.models import DocType, GeneratedDocument
from eidos.engine.graph.graph_builder import CodeGraph

_MAX_FLOWS = 10


def assemble(
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    summaries: list[dict[str, Any]],
) -> dict[str, Any]:
    """Everything the generators need, from stored or freshly analysed symbols and edges."""
    # Build modules from symbols (group by namespace)
    ns_symbols: dict[str, list[dict[str, Any]]] = {}
    ns_files: dict[str, set[str]] = {}
    for s in symbols:
        ns = str(s.get("namespace", ""))
        if not ns:
            continue
        ns_symbols.setdefault(ns, []).append(s)
        ns_files.setdefault(ns, set()).add(str(s.get("file_path", "")))

    # Build module dependency map from edges
    ns_deps: dict[str, set[str]] = {}
    for e in edges:
        src_ns = _find_namespace(symbols, e.get("source_fq_name", ""))
        tgt_ns = _find_namespace(symbols, e.get("target_fq_name", ""))
        if src_ns and tgt_ns and src_ns != tgt_ns:
            ns_deps.setdefault(src_ns, set()).add(tgt_ns)

    modules = [
        {
            "name": ns,
            "symbol_count": len(syms),
            "file_count": len(ns_files.get(ns, set())),
            "files": sorted(ns_files.get(ns, set())),
            "dependencies": sorted(ns_deps.get(ns, set())),
        }
        for ns, syms in sorted(ns_symbols.items())
    ]

    # Entry points (from summaries or symbols with specific patterns)
    entry_points = _detect_entry_points(symbols, edges)

    # Metrics (top hotspots by fan-in)
    metrics = _compute_simple_metrics(symbols, edges)

    return {
        "symbols": symbols,
        "edges": edges,
        "modules": modules,
        "summaries": summaries,
        "entry_points": entry_points,
        "metrics": metrics,
    }


def _detect_entry_points(
    symbols: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Detect entry points from symbols."""
    eps: list[dict[str, Any]] = []
    for s in symbols:
        name_lower = s.get("name", "").lower()
        fq = s.get("fq_name", "")
        kind = s.get("kind", "")

        is_controller = "controller" in fq.lower() and kind == "method"
        is_main = name_lower in ("main", "program", "startup")
        has_route_attr = "httpget" in s.get("modifiers", "").lower() or (
            "httppost" in s.get("modifiers", "").lower()
        )

        if is_controller or is_main or has_route_attr:
            ep_kind = "controller_action" if is_controller else "entry_point"
            eps.append(
                {
                    "symbol_fq_name": fq,
                    "kind": ep_kind,
                    "file_path": s.get("file_path", ""),
                    "line": s.get("start_line", 0),
                    "route": "",
                }
            )
    return eps


def _compute_simple_metrics(
    symbols: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Compute simple metrics for hotspot detection."""
    from collections import Counter

    fan_in = Counter(e.get("target_fq_name", "") for e in edges if e.get("edge_type") == "calls")
    fan_out = Counter(e.get("source_fq_name", "") for e in edges if e.get("edge_type") == "calls")

    metrics = []
    for s in symbols:
        fq = s.get("fq_name", "")
        loc = max((s.get("end_line", 0) - s.get("start_line", 0)), 0)
        fi = fan_in.get(fq, 0)
        fo = fan_out.get(fq, 0)
        if fi >= 3 or fo >= 3 or loc >= 30:
            metrics.append(
                {
                    "fq_name": fq,
                    "kind": s.get("kind", ""),
                    "lines_of_code": loc,
                    "fan_in": fi,
                    "fan_out": fo,
                }
            )

    metrics.sort(key=lambda m: m["fan_in"], reverse=True)
    return metrics[:20]


def _find_namespace(symbols: list[dict[str, Any]], fq_name: str) -> str:
    """Find the namespace for a fully-qualified name."""
    for s in symbols:
        if s.get("fq_name") == fq_name:
            return str(s.get("namespace", ""))
    return ""


def data_of(graph: CodeGraph) -> dict[str, Any]:
    """The same, for a folder that was just analysed."""
    symbols = [
        {
            "fq_name": s.fq_name,
            "kind": s.kind.value,
            "name": s.name,
            "file_path": s.file_path,
            "start_line": s.start_line,
            "end_line": s.end_line,
            "namespace": s.namespace,
            "parent_fq_name": s.parent_fq_name,
            "signature": s.signature,
            "modifiers": ",".join(s.modifiers),
            "return_type": s.return_type,
        }
        for s in graph.symbols.values()
    ]
    edges = [
        {
            "source_fq_name": e.source_fq_name,
            "target_fq_name": e.target_fq_name,
            "edge_type": e.edge_type.value,
            "file_path": e.file_path,
            "line": e.line,
        }
        for e in graph.edges
    ]
    return assemble(symbols, edges, [])


def build_one(
    doc_type: DocType, snapshot_id: str, data: dict[str, Any], scope_id: str = ""
) -> GeneratedDocument | None:
    """One document; None if there is nothing of that kind or name."""
    if doc_type == DocType.README:
        return generate_readme(snapshot_id=snapshot_id, **data)
    if doc_type == DocType.ARCHITECTURE:
        return generate_architecture(snapshot_id=snapshot_id, **data)
    if doc_type == DocType.RUNBOOK:
        return generate_runbook(snapshot_id=snapshot_id, **data)
    if doc_type == DocType.FLOW:
        return generate_flow_doc(
            snapshot_id=snapshot_id,
            entry_fq_name=scope_id,
            symbols=data["symbols"],
            edges=data["edges"],
            summaries=data["summaries"],
        )
    if doc_type == DocType.MODULE:
        module = next((m for m in data["modules"] if m.get("name") == scope_id), None)
        if module is None:
            return None
        return generate_module_doc(
            snapshot_id=snapshot_id,
            module_name=scope_id,
            symbols=data["symbols"],
            edges=data["edges"],
            summaries=data["summaries"],
            files=module.get("files", []),
            dependencies=module.get("dependencies", []),
        )
    return None


def build_all(snapshot_id: str, data: dict[str, Any]) -> list[GeneratedDocument]:
    """README, architecture, one page per module and per main flow, and a runbook."""
    wanted = [(DocType.README, ""), (DocType.ARCHITECTURE, "")]
    wanted += [(DocType.MODULE, m["name"]) for m in data["modules"] if m.get("name")]
    wanted += [
        (DocType.FLOW, e["symbol_fq_name"])
        for e in data["entry_points"][:_MAX_FLOWS]
        if e.get("symbol_fq_name")
    ]
    wanted.append((DocType.RUNBOOK, ""))
    documents = (build_one(kind, snapshot_id, data, scope) for kind, scope in wanted)
    return [document for document in documents if document is not None]
