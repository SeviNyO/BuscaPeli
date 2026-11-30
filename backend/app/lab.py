"""Laboratorio: ejecuta las implementaciones de producción con trazas opcionales."""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from itertools import combinations
from time import perf_counter

from app.algorithms.graph import Graph
from app.config import settings
from app.database import fetch_all, fetch_one
from app.keywords import KeywordIndex
from app.lab_trace import LabTrace
from app.movies import all_movies, get_movie
from app.recommendations import RecommendationEngine

DEMO_RATINGS = {
    "Toy Story": {"A": 5, "C": 4, "D": 2},
    "Shrek": {"A": 5, "B": 5, "C": 2},
    "Cars": {"A": 4, "B": 5, "D": 2},
    "Monsters Inc.": {"A": 5, "B": 4},
    "Matrix": {"A": 2, "B": 4, "C": 5, "D": 5},
    "Batman": {"B": 3, "C": 5, "D": 4},
    "Avengers": {"A": 3, "B": 4, "C": 5, "D": 5},
    "Interstellar": {"C": 5, "D": 5},
}
DEMO_GENRES = {
    "Toy Story": ["Animation", "Children", "Comedy"],
    "Shrek": ["Animation", "Children", "Comedy"],
    "Cars": ["Animation", "Children", "Comedy"],
    "Monsters Inc.": ["Animation", "Children", "Comedy"],
    "Matrix": ["Action", "Sci-Fi"],
    "Batman": ["Action", "Crime"],
    "Avengers": ["Action", "Sci-Fi"],
    "Interstellar": ["Drama", "Sci-Fi"],
    "World War Z": ["Action", "Horror"],
    "28 Days Later": ["Horror", "Sci-Fi"],
    "Zombieland": ["Comedy", "Horror"],
    "Train to Busan": ["Action", "Horror"],
    "Contagion": ["Drama", "Thriller"],
    "Fight Club": ["Drama"],
    "Inception": ["Action", "Sci-Fi"],
}
DEMO_WORDS = {
    "World War Z": [(1, "zombie"), (2, "zombie apocalypse"), (3, "virus"), (4, "based on novel or book")],
    "28 Days Later": [(1, "zombie"), (2, "zombie apocalypse"), (3, "virus")],
    "Zombieland": [(1, "zombie"), (2, "zombie apocalypse")],
    "Train to Busan": [(1, "zombie")],
    "Contagion": [(3, "virus"), (5, "epidemic")],
    "Fight Club": [(4, "based on novel or book")],
    "Inception": [(6, "dream")],
}
DEMO_IDS = {name: index + 1 for index, name in enumerate(DEMO_GENRES)}


def demo_engine():
    engine = RecommendationEngine()
    movies = {}
    rows = []
    for name, genres in DEMO_GENRES.items():
        movie_id = DEMO_IDS[name]
        votes = list(DEMO_RATINGS.get(name, {}).values())
        movies[movie_id] = {"movie_id": movie_id, "title": name, "genres": genres,
                            "rating_count": len(votes), "average_rating": sum(votes) / len(votes) if votes else 0}
        engine.genres_by_movie[movie_id] = set(genres)
        for genre in genres:
            engine.movie_genre.add_edge(("movie", movie_id), ("genre", genre), 1, True)
        for user, rating in DEMO_RATINGS.get(name, {}).items():
            engine.user_movie.add_edge(("movie", movie_id), ("user", user), 5.5 - rating, True)
            rows.append({"user_id": user, "movie_id": movie_id, "rating": rating})
    engine.keywords = KeywordIndex(records={
        str(DEMO_IDS[name]): words for name, words in DEMO_WORDS.items()})
    communities, members = engine._communities(2, 1, 4, 3, users=["A", "B", "C", "D"], ratings=rows)
    engine.community_by_user, engine.members_by_community = communities, members
    return engine, movies, rows


def similarity_sample(users, rows, minimum=2):
    graph = Graph()
    viewers = defaultdict(set)
    for row in rows:
        if float(row["rating"]) >= 4:
            viewers[row["movie_id"]].add(row["user_id"])
    common = Counter(pair for people in viewers.values() for pair in combinations(sorted(people), 2))
    for user in users:
        graph.add_vertex(("user", user))
    for (a, b), count in sorted(common.items()):
        if count >= minimum:
            graph.add_edge(("user", a), ("user", b), 1 / count, True)
    return graph, common


def sample_graph(graph, source=None, movies=None, keywords=None, max_nodes=24, max_edges=48,
                 totals=None):
    """Solo limita el dibujo, nunca el recorrido o los resultados del algoritmo."""
    movies = movies or {}
    keywords = keywords or {}
    if source not in graph.label_to_vertex:
        source = graph.vertices[0] if graph.vertices else None
    selected = [source] if source is not None else []
    seen = set(selected)
    if source is not None:
        first_layer = []
        for neighbor, _ in sorted(graph.get_edges(source), key=lambda item: str(item[0])):
            if neighbor not in seen and len(first_layer) < max(1, (max_nodes - 1) // 3):
                selected.append(neighbor)
                first_layer.append(neighbor)
                seen.add(neighbor)
        for node in first_layer:
            for neighbor, _ in sorted(graph.get_edges(node), key=lambda item: str(item[0])):
                if neighbor not in seen and len(selected) < max_nodes:
                    selected.append(neighbor)
                    seen.add(neighbor)
            if len(selected) >= max_nodes:
                break
    def key(node):
        return f"{node[0]}:{node[1]}"
    nodes = [{"id": key(node), "type": "dataset-user" if node[0] == "user" else node[0],
              "label": movies.get(node[1], {}).get("title", str(node[1])) if node[0] == "movie"
              else keywords.get(node[1], str(node[1])) if node[0] == "keyword"
              else str(node[1]), "source": node == source} for node in selected]
    edges = []
    for start in selected:
        for end, weight in graph.get_edges(start):
            if end not in seen or str(start) > str(end) or len(edges) >= max_edges:
                continue
            data = {"source": key(start), "target": key(end), "weight": weight}
            if {start[0], end[0]} == {"movie", "user"}:
                data["rating"] = 5.5 - weight
            edges.append(data)
    total_vertices = totals["vertices"] if totals else len(graph.vertices)
    total_directed = totals["directed_edges"] if totals else sum(map(len, graph.adjacency))
    return {"nodes": nodes, "edges": edges, "visible_vertices": len(nodes),
            "total_vertices": total_vertices, "visible_relations": len(edges),
            "total_directed_edges": total_directed,
            "total_relations": totals.get("relations") if totals else total_directed // 2,
            "sampled": len(nodes) < total_vertices or len(edges) * 2 < total_directed}


def graph_data(engine, kind, mode, movie_id=None, demo_movies=None, demo_rows=None):
    movies = demo_movies if mode == "demo" else {m["movie_id"]: m for m in all_movies()}
    bounds = {"max_nodes": 10, "max_edges": 18} if mode == "demo" else {}
    if kind == "movie-keyword":
        graph = engine.keywords.graph
        source = ("movie", movie_id) if movie_id else None
        result = sample_graph(graph, source, movies, engine.keywords.names, **bounds)
        result["topics"] = engine.keywords.topics(movie_id) if movie_id else []
        for node in result["nodes"]:
            if node["type"] == "keyword":
                node["frequency"] = engine.keywords.frequencies[int(node["id"].split(":")[1])]
        return result
    if kind == "movie-genre":
        graph = engine.movie_genre
        source = ("movie", movie_id) if movie_id else None
        return sample_graph(graph, source, movies, **bounds)
    if kind == "user-movie":
        graph = engine.user_movie
        source = ("movie", movie_id) if movie_id else None
        return sample_graph(graph, source, movies, **bounds)
    if mode == "demo":
        graph, common = similarity_sample(["A", "B", "C", "D"], demo_rows)
        result = sample_graph(graph, ("user", "A"), **bounds)
        result["common_movies"] = [{"users": [a, b], "count": common.get((a, b), 0)}
                                   for a, b in combinations("ABCD", 2)]
        return result
    # Muestra fiel de usuarios de la comunidad más grande. El grafo completo
    # usuario-usuario se calcula en Kruskal, pero no se conserva en memoria.
    group = max(engine.members_by_community.values(), key=len)
    users = sorted(group)[:8]
    rows = fetch_all("SELECT user_id,movie_id,rating FROM dataset_ratings WHERE user_id=ANY(%s)", (users,))
    graph, common = similarity_sample(users, rows, settings.min_common_movies)
    result = sample_graph(graph, ("user", users[0]), totals={
        "vertices": len(engine.community_by_user),
        "relations": engine.similarity_edges,
        "directed_edges": engine.similarity_edges * 2,
    })
    result["common_movies"] = [{"users": [a, b], "count": count}
                               for (a, b), count in sorted(common.items())]
    return result


def configuration(engine):
    return {"parameters": {"top_movies_limit": settings.top_movies_limit,
                            "min_user_ratings": settings.min_user_ratings,
                            "min_rating": settings.min_recommendation_rating,
                            "min_common_movies": settings.min_common_movies,
                            "min_internal_common": settings.min_internal_common,
                            "target_communities": settings.target_communities},
            "active_community_selection": "sum_ratings",
            "active_bellman_ford": "full_peers",
            "active_community_genre_filter": False,
            "keyword_frequency_cutoff": engine.keywords.frequency_cutoff,
            "communities": len(engine.members_by_community)}


@lru_cache(maxsize=1)
def raw_dataset_counts():
    paths = settings.dataset_dir.resolve()
    movies_path, ratings_path = paths / "movies.csv", paths / "ratings.csv"
    if not movies_path.is_file() or not ratings_path.is_file():
        return None
    with movies_path.open(encoding="utf-8-sig", newline="") as source:
        originals = sum(1 for _ in csv.DictReader(source))
    people, ratings = set(), 0
    with ratings_path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            ratings += 1
            people.add(row["userId"])
    return {"users": len(people), "movies": originals, "ratings": ratings}


def statistics(engine):
    filtered = fetch_one("""SELECT (SELECT count(*) FROM movies) AS movies,
        (SELECT count(*) FROM dataset_users) AS users,
        (SELECT count(*) FROM dataset_ratings) AS ratings,
        (SELECT count(*) FROM dataset_ratings WHERE rating >= %s) AS positive""",
                         (settings.min_recommendation_rating,))
    return {"raw_csv": raw_dataset_counts(), "filtered": dict(filtered),
            "communities": len(engine.members_by_community),
            "largest_community": max(map(len, engine.members_by_community.values()), default=0),
            "isolated_users": sum(len(group) == 1 for group in engine.members_by_community.values()),
            "similarity_relations": engine.similarity_edges,
            "user_movie_directed_edges": sum(map(len, engine.user_movie.adjacency)),
            "movie_genre_directed_edges": sum(map(len, engine.movie_genre.adjacency)),
            "movie_keyword_directed_edges": sum(map(len, engine.keywords.graph.adjacency))}


def run(engine, mode, kind, movie_id=None, limit=10, keyword_id=None, trace_level="detailed",
        variant="restricted", min_rating=4.0, min_common=2, min_internal=3, target=1):
    trace = LabTrace(limit=2500 if trace_level != "advanced" else 5000, level=trace_level)
    started = perf_counter()
    if mode == "demo":
        lab, movies, rows = demo_engine()
        movie_id = movie_id or DEMO_IDS["World War Z" if kind == "keyword" else "Toy Story"]
        if movie_id not in movies:
            raise ValueError("Película de demostración no encontrada")
    else:
        lab, movies, rows = engine, None, None
        if kind != "preparation" and (movie_id is None or get_movie(movie_id) is None):
            raise ValueError("Selecciona una película válida del catálogo")
    if kind == "preparation":
        if mode == "real":
            # Ejecución aislada completa: no se sobreescriben las comunidades
            # precalculadas que usa el recomendador en producción.
            lab = RecommendationEngine()
            a, b, c, d = (settings.min_common_movies, settings.target_communities,
                          settings.min_recommendation_rating, settings.min_internal_common)
        else:
            a, b, c, d = min_common, target, min_rating, min_internal
        trace.stage = "community_precomputation"
        communities, members = lab._communities(a, b, c, d, trace=trace,
            users=["A", "B", "C", "D"] if mode == "demo" else None,
            ratings=rows, restricted=variant == "restricted" if mode == "demo" else True)
        if mode == "real" and communities != engine.community_by_user:
            raise RuntimeError("Las comunidades recalculadas difieren de producción")
        result = {"communities": [sorted(group) for group in members.values()],
                  "accepted_edges": len(lab.accepted_edges),
                  "rejected_internal_edges": lab.rejected_internal_edges,
                  "production_unchanged": mode == "real"}
        graph = graph_data(lab, "user-user", mode, demo_movies=movies, demo_rows=rows) if mode == "demo" else graph_data(engine, "user-user", mode)
    else:
        kwargs = {"seed": movies[movie_id], "movies": movies} if mode == "demo" else {}
        if kind == "keyword":
            result = lab.by_keyword(movie_id, limit, keyword_id, trace=trace, **kwargs)
            graph = graph_data(lab, "movie-keyword", mode, movie_id, movies, rows)
        elif kind == "genre":
            result = lab.by_genre(movie_id, limit, trace=trace, **kwargs)
            graph = graph_data(lab, "movie-genre", mode, movie_id, movies, rows)
        else:
            result = lab.by_community(movie_id, limit, trace=trace,
                                      **({**kwargs, "peer_ratings": rows} if mode == "demo" else kwargs))
            graph = (sample_graph(trace.subgraph, ("movie", movie_id), movies,
                                  max_nodes=10 if mode == "demo" else 24,
                                  max_edges=18 if mode == "demo" else 48)
                     if hasattr(trace, "subgraph") else
                     graph_data(lab, "user-movie", mode, movie_id, movies, rows))
    return {"mode": mode, "type": kind, "seed_movie_id": movie_id,
            "dataset": "sintético — demostración" if mode == "demo" else "MovieLens filtrado + keywords TMDB locales",
            "configuration": configuration(engine), "graph": graph, "result": result,
            "trace": trace.report(), "elapsed_ms": round((perf_counter() - started) * 1000, 3),
            "elapsed_note": "Incluye instrumentación y preparación de la muestra; no es latencia de producción."}
