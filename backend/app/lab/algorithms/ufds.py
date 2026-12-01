class UFDS:
    def __init__(self, elements, trace=None):
        self.parent = list(range(elements)) if isinstance(elements, int) else {item: item for item in elements}
        self.rank = [0] * elements if isinstance(elements, int) else {item: 0 for item in elements}
        self.components = elements if isinstance(elements, int) else len(self.parent)
        self.trace = trace
        if trace is not None:
            trace.record("ufds", "initialize_components", {"components": self.components},
                         {"parent": dict(enumerate(self.parent)) if isinstance(self.parent, list)
                          else dict(self.parent), "rank": dict(enumerate(self.rank))
                          if isinstance(self.rank, list) else dict(self.rank)})

    def find(self, item):
        parent = self.parent[item]
        if self.trace is not None:
            self.trace.record("ufds", "find_root", {"item": item, "parent": parent})
        if parent != item:
            self.parent[item] = self.find(parent)
            if self.trace is not None and self.parent[item] != parent:
                self.trace.record("ufds", "path_compression",
                                  {"item": item, "old_parent": parent, "new_parent": self.parent[item]})
        return self.parent[item]

    def union(self, first, second):
        root_first, root_second = self.find(first), self.find(second)
        if root_first == root_second:
            return False
        if self.rank[root_first] < self.rank[root_second]:
            root_first, root_second = root_second, root_first
        self.parent[root_second] = root_first
        if self.rank[root_first] == self.rank[root_second]:
            self.rank[root_first] += 1
            if self.trace is not None:
                self.trace.record("ufds", "rank_updated",
                                  {"root": root_first, "rank": self.rank[root_first]})
        self.components -= 1
        if self.trace is not None:
            self.trace.record("ufds", "union", {"first": first, "second": second,
                                               "root": root_first, "rank": self.rank[root_first],
                                               "components": self.components},
                              {"parent": dict(enumerate(self.parent)) if isinstance(self.parent, list)
                               else dict(self.parent), "rank": dict(enumerate(self.rank))
                               if isinstance(self.rank, list) else dict(self.rank)})
        return True

    def groups(self):
        result = {}
        for item in self.parent:
            result.setdefault(self.find(item), set()).add(item)
        return list(result.values())
