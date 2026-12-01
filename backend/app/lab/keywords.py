"""Instrumentación de las recomendaciones por palabras clave."""
from app.keywords import KeywordIndex as CoreKeywordIndex
from app.lab.algorithms.graph import bfs
from app.lab.algorithms.greedy import greedy_top_n
from app.lab.algorithms.merge_sort import merge_sort


class KeywordIndex(CoreKeywordIndex):

    def recommend(self, movie_id, movies, limit=10, keyword_id=None, trace=None):
        seed = self.by_movie.get(movie_id, set()) & self.informative
        if trace is not None:
            trace.stage = "keyword_filter"
            trace.record("keyword", "filter_candidates",
                         {"available": len(self.by_movie.get(movie_id, set())),
                          "informative": len(seed), "excluded": len(self.by_movie.get(movie_id, set()) - seed),
                          "selected_keyword": keyword_id})
        if not seed or (keyword_id is not None and keyword_id not in seed):
            return [], 0
        if trace is not None:
            trace.stage = "keyword_bfs"
        distances, _ = bfs(
            self.graph, ("movie", movie_id), 2,
            vertex_filter=(lambda node: node[0] != "keyword" or node[1] == keyword_id)
            if keyword_id is not None else None, trace=trace)
        ranked = []
        for node, depth in distances.items():
            if node[0] != "movie" or depth != 2 or node[1] == movie_id or node[1] not in movies:
                continue
            shared = seed & self.by_movie.get(node[1], set())
            if trace is not None:
                trace.stage = "keyword_intersection"
                trace.record("keyword", "count_shared_keywords",
                             {"movie_id": node[1], "shared": sorted(shared),
                              "count": len(shared), "selected": keyword_id})
            if shared and (keyword_id is None or keyword_id in shared):
                ranked.append({
                    "movie": movies[node[1]],
                    "shared_keywords": [self.names[key] for key in sorted(shared)],
                    "keyword_score": len(shared),
                    "reason": "shared_keywords",
                })
        if trace is not None:
            trace.stage = "keyword_sort"
            trace.record("merge_sort", "input",
                         {"movie_ids": [item["movie"]["movie_id"] for item in ranked[:12]],
                          "preview": [{"movie_id": item["movie"]["movie_id"],
                                       "title": item["movie"]["title"],
                                       "values": [item["keyword_score"], item["movie"]["rating_count"],
                                                  item["movie"]["average_rating"]]}
                                      for item in ranked[:12]],
                          "total": len(ranked)})
        ranked = merge_sort(ranked, key=lambda item: (
            -item["keyword_score"], -item["movie"]["rating_count"],
            -item["movie"]["average_rating"], item["movie"]["title"].casefold(),
            item["movie"]["movie_id"]), trace=trace)
        if trace is not None:
            trace.stage = "keyword_top"
            trace.record("keyword", "ranked", {"movie_ids": [item["movie"]["movie_id"] for item in ranked[:40]],
                                               "total": len(ranked), "partial": len(ranked) > 40})
        return greedy_top_n(ranked, limit, trace=trace), len(ranked)
