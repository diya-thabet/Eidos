"""Which modules depend on which, and on what outside."""

from __future__ import annotations

from collections import Counter
from typing import Any

from eidos.engine.docs.documents.common import listed
from eidos.engine.docs.models import DocSection, DocType, GeneratedDocument

Dependencies = dict[str, set[str]]


def _internal_dependencies(
    symbols: list[dict[str, Any]], edges: list[dict[str, Any]]
) -> Dependencies:
    namespace_of = {s.get("fq_name", ""): s.get("namespace", "") for s in symbols}
    dependencies: Dependencies = {}
    for e in edges:
        source = namespace_of.get(e.get("source_fq_name", ""), "")
        target = namespace_of.get(e.get("target_fq_name", ""), "")
        if "" not in (source, target) and source != target:
            dependencies.setdefault(source, set()).add(target)
    return dependencies


def _circular(dependencies: Dependencies) -> list[tuple[str, str]]:
    pairs = [
        (min(source, target), max(source, target))
        for source, targets in dependencies.items()
        for target in targets
        if source in dependencies.get(target, set())
    ]
    return list(dict.fromkeys(pairs))


def _external(modules: list[dict[str, Any]], edges: list[dict[str, Any]]) -> set[str]:
    known = {m.get("name", "") for m in modules}
    targets = (e.get("target_fq_name", "") for e in edges)
    roots = {t.split(".")[0] for t in targets if "." in t}
    return {root for root in roots if root and root not in known}


def _external_section(external: set[str]) -> DocSection:
    lines = [f"- `{dep}`" for dep in sorted(external)[:30]]
    return listed(
        "External Dependencies", lines, "No external dependencies detected from call graph."
    )


def _internal_section(dependencies: Dependencies) -> DocSection:
    lines = [
        f"- **`{source}`** depends on: {', '.join(f'`{t}`' for t in sorted(targets))}"
        for source, targets in sorted(dependencies.items())
    ]
    return listed("Internal Module Dependencies", lines, "No internal dependencies.")


def _circular_section(circular: list[tuple[str, str]]) -> DocSection:
    lines = [f"- `{a}` ↔ `{b}`" for a, b in circular]
    if lines:
        lines = ["⚠️ Circular dependencies detected:", "", *lines]
    return listed("Circular Dependencies", lines, "✅ No circular dependencies detected.")


def _metrics_section(dependencies: Dependencies) -> DocSection:
    dependents = Counter(t for targets in dependencies.values() for t in targets)
    busiest = sorted(dependencies.items(), key=lambda x: len(x[1]), reverse=True)[:15]
    lines = ["| Module | Dependencies | Dependents |", "|--------|-------------|------------|"]
    lines += [f"| `{ns}` | {len(deps)} | {dependents[ns]} |" for ns, deps in busiest]
    return listed("Dependency Metrics", lines, "")


def generate_dependency_map(
    snapshot_id: str,
    symbols: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    modules: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate a dependency map document."""
    dependencies = _internal_dependencies(symbols, edges)
    circular = _circular(dependencies)
    external = _external(modules, edges)
    internal_count = sum(len(targets) for targets in dependencies.values())
    overview = DocSection(
        heading="Dependency Overview",
        body=(
            f"**{len(modules)}** internal modules with "
            f"**{internal_count}** internal dependency edges.\n\n"
            f"**{len(external)}** external dependencies detected.\n"
            f"**{len(circular)}** circular dependencies."
        ),
    )
    return GeneratedDocument(
        doc_type=DocType.DEPENDENCY_MAP,
        title="Dependency Map",
        snapshot_id=snapshot_id,
        sections=[
            overview,
            _external_section(external),
            _internal_section(dependencies),
            _circular_section(circular),
            _metrics_section(dependencies),
        ],
        metadata={
            "internal_deps_count": internal_count,
            "external_deps_count": len(external),
            "circular_count": len(circular),
        },
    )
