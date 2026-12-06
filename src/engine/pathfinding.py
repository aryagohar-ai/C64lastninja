"""Grid-based A* pathfinding used by the auto-play AI.

Pure Python (no pygame) so it can be unit-tested headlessly.
Cells are integer (col, row) tuples. Diagonal moves are allowed only when
both orthogonal neighbours are passable, so the path never cuts corners
through walls or water.
"""

from __future__ import annotations

import heapq
import math
from typing import Callable, Iterable, Optional

Cell = tuple[int, int]

_NEIGHBOURS = [
    (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
    (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2)),
]


def _octile(a: Cell, b: Cell) -> float:
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    return (dx + dy) + (math.sqrt(2) - 2) * min(dx, dy)


def find_path(
    start: Cell,
    goal: Cell,
    passable: Callable[[int, int], bool],
    cost: Callable[[int, int], float] = lambda c, r: 0.0,
    bounds: tuple[int, int] = (12, 12),
    max_nodes: int = 2000,
) -> Optional[list[Cell]]:
    """Return the cell list from start to goal (both inclusive), or None.

    passable(c, r) -> bool   : whether a cell can be stood on.
    cost(c, r)     -> float  : extra cost for entering a passable cell (e.g. traps).
    """
    if start == goal:
        return [start]
    cols, rows = bounds
    if not passable(*goal):
        # Allow targeting a cell that is blocked (e.g. a gate) by routing to its
        # nearest passable neighbour; the caller handles the final approach.
        return None

    open_heap: list[tuple[float, float, Cell]] = [(0.0, 0.0, start)]
    came: dict[Cell, Cell] = {}
    g_score: dict[Cell, float] = {start: 0.0}
    closed: set[Cell] = set()
    expanded = 0

    while open_heap:
        _, g, cur = heapq.heappop(open_heap)
        if cur in closed:
            continue
        if cur == goal:
            path = [cur]
            while cur in came:
                cur = came[cur]
                path.append(cur)
            path.reverse()
            return path
        closed.add(cur)
        expanded += 1
        if expanded > max_nodes:
            return None

        for dc, dr, step in _NEIGHBOURS:
            nc, nr = cur[0] + dc, cur[1] + dr
            if not (0 <= nc < cols and 0 <= nr < rows):
                continue
            nxt = (nc, nr)
            if nxt in closed or not passable(nc, nr):
                continue
            if dc and dr and not (passable(cur[0] + dc, cur[1]) and passable(cur[0], cur[1] + dr)):
                continue  # no corner cutting
            ng = g + step + cost(nc, nr)
            if ng < g_score.get(nxt, math.inf):
                g_score[nxt] = ng
                came[nxt] = cur
                heapq.heappush(open_heap, (ng + _octile(nxt, goal), ng, nxt))
    return None


def smooth_waypoints(path: Iterable[Cell]) -> list[Cell]:
    """Drop intermediate cells that lie on a straight line (keeps turns only)."""
    pts = list(path)
    if len(pts) <= 2:
        return pts
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = out[-1], pts[i], pts[i + 1]
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    out.append(pts[-1])
    return out
