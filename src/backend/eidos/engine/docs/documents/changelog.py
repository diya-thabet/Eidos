"""What differs between two snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from eidos.engine.docs.documents.common import cite, listed
from eidos.engine.docs.models import DocSection, DocType, GeneratedDocument


@dataclass(frozen=True)
class Changes:
    """The symbols that came, went or changed their signature."""

    added: list[dict[str, Any]]
    removed: list[dict[str, Any]]
    modified: list[str]
    breaking: list[str]
    before: dict[str, str]
    after: dict[str, str]

    @property
    def counts(self) -> dict[str, int]:
        return {
            "added": len({_name(s) for s in self.added}),
            "removed": len({_name(s) for s in self.removed}),
            "modified": len(self.modified),
            "breaking": len(self.breaking),
        }


def _name(symbol: dict[str, Any]) -> str:
    return str(symbol.get("fq_name", ""))


def _signatures(symbols: list[dict[str, Any]]) -> dict[str, str]:
    return {_name(s): s.get("signature", "") for s in symbols}


def _compare(current: list[dict[str, Any]], previous: list[dict[str, Any]]) -> Changes:
    after, before = _signatures(current), _signatures(previous)
    removed = [s for s in previous if _name(s) not in after]
    return Changes(
        added=[s for s in current if _name(s) not in before],
        removed=removed,
        modified=sorted(n for n in after.keys() & before.keys() if before[n] != after[n]),
        breaking=[_name(s) for s in removed if "public" in s.get("modifiers", "")],
        before=before,
        after=after,
    )


def _summary(changes: Changes, snapshot_id: str, previous_id: str) -> DocSection:
    counts = changes.counts
    body = (
        f"Comparing snapshot `{snapshot_id}` vs `{previous_id}`:\n\n"
        f"- **{counts['added']}** symbols added\n"
        f"- **{counts['removed']}** symbols removed\n"
        f"- **{counts['modified']}** symbols modified\n"
        f"- **{counts['breaking']}** breaking changes"
    )
    return DocSection(heading="Change Summary", body=body)


def _added(changes: Changes) -> DocSection:
    shown = sorted(changes.added, key=_name)[:50]
    lines = [f"- `{_name(s)}` ({s.get('kind', '')})" for s in shown]
    return listed("Added", lines, "No new symbols.", [cite(s) for s in shown])


def _removed(changes: Changes) -> DocSection:
    shown = sorted(changes.removed, key=_name)[:50]
    lines = [f"- ~~`{_name(s)}`~~ ({s.get('kind', '')})" for s in shown]
    return listed("Removed", lines, "No symbols removed.")


def _modification(changes: Changes, name: str) -> str:
    before, after = changes.before.get(name, ""), changes.after.get(name, "")
    return f"- `{name}`\n  - Before: `{before}`\n  - After: `{after}`"


def _modified(changes: Changes) -> DocSection:
    lines = [_modification(changes, n) for n in changes.modified[:30]]
    return listed("Modified", lines, "No signature changes.")


def _breaking(changes: Changes) -> DocSection:
    lines = [f"- ~~`{n}`~~ (public symbol removed)" for n in sorted(changes.breaking)[:20]]
    if lines:
        lines = ["⚠️ The following public symbols were removed:", "", *lines]
    return listed("Breaking Changes", lines, "No breaking changes detected.")


def generate_changelog(
    snapshot_id: str,
    previous_snapshot_id: str,
    current_symbols: list[dict[str, Any]],
    previous_symbols: list[dict[str, Any]],
    current_edges: list[dict[str, Any]],
    previous_edges: list[dict[str, Any]],
) -> GeneratedDocument:
    """Generate a changelog comparing two snapshots."""
    changes = _compare(current_symbols, previous_symbols)
    counts = changes.counts
    return GeneratedDocument(
        doc_type=DocType.CHANGELOG,
        title="Changelog",
        snapshot_id=snapshot_id,
        scope_id=previous_snapshot_id,
        sections=[
            _summary(changes, snapshot_id, previous_snapshot_id),
            _added(changes),
            _removed(changes),
            _modified(changes),
            _breaking(changes),
        ],
        metadata={
            "previous_snapshot_id": previous_snapshot_id,
            "added_count": counts["added"],
            "removed_count": counts["removed"],
            "modified_count": counts["modified"],
            "breaking_count": counts["breaking"],
        },
    )
