from dataclasses import dataclass

from app.algorithms.ufds import UFDS


@dataclass(frozen=True)
class Edge:
    start: object
    end: object
    weight: float


def kruskal(vertices, edges, target_components=1, trace=None):
    sets = UFDS(vertices, trace=trace)
    accepted = []
    for edge in sorted(edges, key=lambda item: (item.weight, str(item.start), str(item.end))):
        if sets.components <= target_components:
            break
        if trace is not None:
            trace.record("kruskal", "inspect_edge", {"from": edge.start, "to": edge.end,
                                                    "weight": edge.weight})
        if sets.union(edge.start, edge.end):
            accepted.append(edge)
        elif trace is not None:
            trace.record("kruskal", "cycle_rejected", {"from": edge.start, "to": edge.end})
    if trace is not None:
        trace.record("kruskal", "finish", {"components": sets.components,
                                         "reason": "target" if sets.components <= target_components
                                         else "exhausted"})
    return accepted, sets.groups()
