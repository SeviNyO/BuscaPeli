from collections import deque
from itertools import islice


class Graph:
    def __init__(self):
        self.vertices = []
        self.label_to_vertex = {}
        self.adjacency = []

    def add_vertex(self, label):
        if label not in self.label_to_vertex:
            self.label_to_vertex[label] = len(self.vertices)
            self.vertices.append(label)
            self.adjacency.append({})

    def add_edge(self, start, end, weight=None, bidirectional=False):
        self.add_vertex(start)
        self.add_vertex(end)
        self.adjacency[self.label_to_vertex[start]][end] = weight
        if bidirectional:
            self.adjacency[self.label_to_vertex[end]][start] = weight

    def get_weight(self, start, end):
        index = self.label_to_vertex.get(start)
        return self.adjacency[index].get(end) if index is not None else None

    def get_edges(self, vertex):
        index = self.label_to_vertex.get(vertex)
        return list(self.adjacency[index].items()) if index is not None else []

    def get_neighbours(self, vertex):
        return [neighbour for neighbour, _ in self.get_edges(vertex)]

    def get_all_edges(self):
        return [(start, end, weight) for i, start in enumerate(self.vertices)
                for end, weight in self.adjacency[i].items()]

    def get_all_vertices(self):
        return list(self.vertices)

    def copy(self):
        return {vertex: [dict(self.adjacency[i]), False] for i, vertex in enumerate(self.vertices)}


def bfs(graph: Graph, source, max_depth=None, edge_filter=lambda weight: True, vertex_filter=None, trace=None):
    if source not in graph.label_to_vertex:
        return {}, {}
    distance = {source: 0}
    parent = {source: None}
    queue = deque([source])
    def compact_state():
        return {"queue": list(islice(queue, 3)), "queue_total": len(queue),
                "distances_total": len(distance)}
    if trace is not None:
        trace.record("bfs", "initialize", {"source": source, "max_depth": max_depth},
                     {"queue": list(queue), "distances": dict(distance), "parents": dict(parent)})
    while queue:
        current = queue.popleft()
        if trace is not None:
            trace.record("bfs", "dequeue", {"node": current},
                         {"queue": list(queue), "current": current,
                          "distances": dict(distance), "parents": dict(parent)})
        if max_depth is not None and distance[current] >= max_depth:
            if trace is not None:
                trace.record("bfs", "depth_limit", {"node": current, "depth": distance[current]})
            continue
        for neighbour, weight in graph.get_edges(current):
            if trace is not None:
                trace.record("bfs", "inspect_edge", {"from": current, "to": neighbour, "weight": weight},
                             compact_state())
            if neighbour in distance:
                if trace is not None:
                    trace.record("bfs", "already_visited",
                                  {"from": current, "node": neighbour, "depth": distance[neighbour],
                                   "weight": weight}, compact_state())
                continue
            if not edge_filter(weight):
                if trace is not None:
                    trace.record("bfs", "reject_edge", {"from": current, "to": neighbour,
                                                        "weight": weight, "reason": "edge_filter"},
                                 compact_state())
                continue
            if vertex_filter is not None and not vertex_filter(neighbour):
                if trace is not None:
                    trace.record("bfs", "reject_edge", {"from": current, "to": neighbour,
                                                        "weight": weight, "reason": "vertex_filter"},
                                 compact_state())
                continue
            distance[neighbour] = distance[current] + 1
            parent[neighbour] = current
            queue.append(neighbour)
            if trace is not None:
                trace.record("bfs", "discover_vertex",
                              {"node": neighbour, "parent": current, "depth": distance[neighbour],
                               "weight": weight},
                             {"queue": list(queue), "current": current,
                              "distances": dict(distance), "parents": dict(parent)})
    if trace is not None:
        trace.record("bfs", "finish", {"visited": len(distance),
                                       "depth_two_movies": sum(depth == 2 and isinstance(node, tuple)
                                                              and node[0] == "movie"
                                                              for node, depth in distance.items())},
                     {"queue": [], "distances": dict(distance), "parents": dict(parent)})
    return distance, parent
