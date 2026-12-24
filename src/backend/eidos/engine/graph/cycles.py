"""Cycles in "who uses whom", for modules and for functions alike.

Nothing here depends on the order of the input, so the same code always gives the same answer.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Collection, Iterator, Mapping

Uses = Mapping[str, Collection[str]]


def knots(uses: Uses) -> list[list[str]]:
    """The groups of two or more that all reach each other."""
    search = _Knots(uses)
    for root in sorted(uses):
        search.walk_from(root)
    return sorted(group for group in search.groups if len(group) > 1)


class _Knots:
    """Tarjan's algorithm without recursion: a chain of calls can be longer than Python's stack."""

    def __init__(self, uses: Uses) -> None:
        self.groups: list[list[str]] = []
        self._uses = uses
        self._index: dict[str, int] = {}
        # the earliest node each one is known to reach
        self._low: dict[str, int] = {}
        # in no finished group yet, in the order met
        self._open: dict[str, None] = {}
        self._path: list[tuple[str, Iterator[str]]] = []

    def walk_from(self, root: str) -> None:
        self._visit(root)
        while self._path:
            node, following = self._path[-1]
            target = next(following, None)
            if target is None:
                self._leave(node)
            elif target in self._open:
                self._low[node] = min(self._low[node], self._index[target])
            else:
                self._visit(target)

    def _visit(self, node: str) -> None:
        if node in self._index:
            return
        self._index[node] = self._low[node] = len(self._index)
        self._open[node] = None
        self._path.append((node, iter(sorted(self._uses.get(node, ())))))

    def _leave(self, node: str) -> None:
        self._path.pop()
        if self._path:
            before = self._path[-1][0]
            self._low[before] = min(self._low[before], self._low[node])
        if self._low[node] == self._index[node]:
            self.groups.append(self._close(node))

    def _close(self, first: str) -> list[str]:
        """Everything met since `first` is one finished group."""
        group = []
        while first in self._open:
            group.append(self._open.popitem()[0])
        return sorted(group)


def shortest_cycle(start: str, uses: Uses, within: Collection[str]) -> list[str]:
    """The shortest way from `start` back to itself, through members of its knot."""
    came_from = {start: start}
    waiting = deque([start])
    while waiting:
        node = waiting.popleft()
        if node != start and start in uses.get(node, ()):
            return [*_way(node, came_from), start]
        for target in sorted(uses.get(node, ())):
            if target in within and target not in came_from:
                came_from[target] = node
                waiting.append(target)
    return []


def _way(node: str, came_from: dict[str, str]) -> list[str]:
    """How the search got to `node`, from where it started."""
    way = [node]
    while came_from[way[-1]] != way[-1]:
        way.append(came_from[way[-1]])
    return way[::-1]


def cycles_through_all(uses: Uses) -> list[list[str]]:
    """Short cycles that together pass through every member of every knot, each `a -> .. -> a`."""
    cycles: list[list[str]] = []
    for knot in knots(uses):
        shown: set[str] = set()
        for member in knot:
            if member not in shown:
                cycle = _from_smallest(shortest_cycle(member, uses, set(knot)))
                shown.update(cycle)
                cycles.append(cycle)
    return cycles


def _from_smallest(cycle: list[str]) -> list[str]:
    ring = cycle[:-1]
    at = ring.index(min(ring))
    return [*ring[at:], *ring[:at], ring[at]]
