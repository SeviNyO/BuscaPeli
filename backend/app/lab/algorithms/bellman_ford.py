from math import inf


def bellman_ford(graph, source, allowed=None, edge_filter=lambda weight: True, with_predecessors=False, trace=None):
    vertices = set(allowed if allowed is not None else graph.get_all_vertices())
    distances = {vertex: inf for vertex in vertices}
    predecessors = {}
    if source not in vertices:
        return (distances, predecessors) if with_predecessors else distances
    distances[source] = 0.0
    order = sorted(vertices, key=str)
    if trace is not None:
        trace.record("bellman_ford", "initialize", {"source": source, "vertices": len(vertices)},
                     {"distances": dict(distances), "predecessors": {}})
    for index in range(max(0, len(vertices) - 1)):
        changed = False
        if trace is not None:
            trace.record("bellman_ford", "start_pass", {"pass": index + 1, "maximum": len(vertices) - 1})
        for start in order:
            if distances[start] == inf:
                continue
            for end, weight in graph.get_edges(start):
                if trace is not None and end in vertices and edge_filter(weight):
                    trace.record("bellman_ford", "inspect_edge",
                                 {"from": start, "to": end, "weight": weight,
                                  "from_distance": distances[start], "old_distance": distances[end],
                                  "proposed": distances[start] + weight, "pass": index + 1})
                if end in vertices and edge_filter(weight) and distances[start] + weight < distances[end]:
                    old_distance = distances[end]
                    distances[end] = distances[start] + weight
                    predecessors[end] = start
                    changed = True
                    if trace is not None:
                        trace.record("bellman_ford", "relaxation_success",
                                      {"from": start, "to": end, "weight": weight,
                                       "old_distance": old_distance, "new_distance": distances[end],
                                       "from_distance": distances[start],
                                       "pass": index + 1},
                                     {"distances": dict(distances), "predecessors": dict(predecessors)})
                elif trace is not None and end in vertices and edge_filter(weight):
                    trace.record("bellman_ford", "relaxation_rejected",
                                  {"from": start, "to": end, "weight": weight, "pass": index + 1,
                                   "from_distance": distances[start], "old_distance": distances[end],
                                   "proposed": distances[start] + weight})
        if trace is not None:
            trace.record("bellman_ford", "end_pass", {"pass": index + 1, "changed": changed})
        if not changed:
            if trace is not None:
                trace.record("bellman_ford", "early_stop", {"pass": index + 1})
            break
    if trace is not None:
        trace.record("bellman_ford", "finish", {"vertices": len(vertices)},
                     {"distances": dict(distances), "predecessors": dict(predecessors)})
    return (distances, predecessors) if with_predecessors else distances


def shortest_path(predecessors, source, target):
    """Reconstruye el camino que originó el costo, sin reinterpretar los saltos de BFS."""
    path = [target]
    while path[-1] != source and path[-1] in predecessors and len(path) <= len(predecessors) + 1:
        path.append(predecessors[path[-1]])
    return list(reversed(path)) if path[-1] == source else []
