from math import inf


def bellman_ford(graph, source, allowed=None, edge_filter=lambda weight: True, with_predecessors=False):
    vertices = set(allowed if allowed is not None else graph.get_all_vertices())
    distances = {vertex: inf for vertex in vertices}
    predecessors = {}
    if source not in vertices:
        return (distances, predecessors) if with_predecessors else distances
    distances[source] = 0.0
    order = sorted(vertices, key=str)
    for _ in range(max(0, len(vertices) - 1)):
        changed = False
        for start in order:
            if distances[start] == inf:
                continue
            for end, weight in graph.get_edges(start):
                if end in vertices and edge_filter(weight) and distances[start] + weight < distances[end]:
                    distances[end] = distances[start] + weight
                    predecessors[end] = start
                    changed = True
        if not changed:
            break
    return (distances, predecessors) if with_predecessors else distances


def shortest_path(predecessors, source, target):
    """Reconstruye el camino que originó el costo, sin reinterpretar los saltos de BFS."""
    path = [target]
    while path[-1] != source and path[-1] in predecessors and len(path) <= len(predecessors) + 1:
        path.append(predecessors[path[-1]])
    return list(reversed(path)) if path[-1] == source else []
