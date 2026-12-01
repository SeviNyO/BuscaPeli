"""Índice bipartito de palabras clave TMDB, exclusivamente desde datos locales."""
import json
from pathlib import Path

from app.algorithms.graph import Graph, bfs
from app.algorithms.greedy import greedy_top_n
from app.algorithms.merge_sort import merge_sort


DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "movie_keywords.json"


class KeywordIndex:
    def __init__(self, path=DATA_FILE, records=None):
        if records is None:
            records = json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).is_file() else {}
        self.graph = Graph()
        self.by_movie = {}
        self.names = {}
        frequencies = {}
        for movie_id, keywords in records.items():
            ids = set()
            for keyword_id, name in keywords:
                keyword_id = int(keyword_id)
                ids.add(keyword_id)
                self.names[keyword_id] = name
            self.by_movie[int(movie_id)] = ids
            for keyword_id in ids:
                frequencies[keyword_id] = frequencies.get(keyword_id, 0) + 1
        # Las etiquetas ubicuas no describen el tema: se omiten solo del
        # grafo de similitud, sin alterar los metadatos originales.
        cutoff = max(10, len(self.by_movie) // 10)
        self.frequencies = frequencies
        self.frequency_cutoff = cutoff
        self.informative = {key for key, count in frequencies.items() if count <= cutoff}
        for movie_id, ids in self.by_movie.items():
            for keyword_id in ids & self.informative:
                self.graph.add_edge(("movie", movie_id), ("keyword", keyword_id), 1, True)

    def topics(self, movie_id):
        """Temas reales de la semilla que participan en el grafo local."""
        return [{"id": key, "name": self.names[key]} for key in
                sorted(self.by_movie.get(movie_id, set()) & self.informative,
                       key=lambda key: (self.names[key].casefold(), key))]

    def recommend(self, movie_id, movies, limit=10, keyword_id=None):
        seed = self.by_movie.get(movie_id, set()) & self.informative
        if not seed or (keyword_id is not None and keyword_id not in seed):
            return [], 0
        distances, _ = bfs(
            self.graph, ("movie", movie_id), 2,
            vertex_filter=(lambda node: node[0] != "keyword" or node[1] == keyword_id)
            if keyword_id is not None else None)
        ranked = []
        for node, depth in distances.items():
            if node[0] != "movie" or depth != 2 or node[1] == movie_id or node[1] not in movies:
                continue
            shared = seed & self.by_movie.get(node[1], set())
            if shared and (keyword_id is None or keyword_id in shared):
                ranked.append({
                    "movie": movies[node[1]],
                    "shared_keywords": [self.names[key] for key in sorted(shared)],
                    "keyword_score": len(shared),
                    "reason": "shared_keywords",
                })
        ranked = merge_sort(ranked, key=lambda item: (
            -item["keyword_score"], -item["movie"]["rating_count"],
            -item["movie"]["average_rating"], item["movie"]["title"].casefold(),
            item["movie"]["movie_id"]))
        return greedy_top_n(ranked, limit), len(ranked)
