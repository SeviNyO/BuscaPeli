"""Laboratorio: ejecuta las implementaciones de producción con trazas opcionales."""
import ast
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from itertools import combinations
from time import perf_counter

from app.lab.algorithms.graph import Graph, bfs
from app.config import settings
from app.database import fetch_all, fetch_one
from app.lab.keywords import KeywordIndex
from app.lab.trace import LabTrace
from app.movies import all_movies, get_movie
from app.lab.engine import RecommendationEngine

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


KEYWORD_LESSON = ("friendship", "toy comes to life", "3d animation",
                  "buddy", "rivalry", "new toy")
GENRE_LESSON = ("Animation", "Children", "Comedy", "Adventure", "Fantasy")


def _preferred(items, preferred, limit):
    """Conserva el orden didáctico pedido y completa con los datos reales."""
    ordered = [item for name in preferred for item in items
               if str(item[1]).casefold() == name.casefold()]
    ordered += [item for item in items if item not in ordered]
    return ordered[:limit]


def _induced(original, selected):
    sample = Graph()
    for vertex in selected:
        sample.add_vertex(vertex)
    for vertex in sample.vertices:
        for neighbor, weight in original.get_edges(vertex):
            if neighbor in selected:
                sample.add_edge(vertex, neighbor, weight)
    return sample


def _keyword_lesson(engine, movie_id, result):
    graph = engine.keywords.graph
    source = ("movie", movie_id)
    keywords = [(key, engine.keywords.names[key]) for key in
                engine.keywords.by_movie.get(movie_id, set()) & engine.keywords.informative]
    chosen = [key for key, _ in _preferred(keywords, KEYWORD_LESSON, 3)]
    item_ids = [item["movie"]["movie_id"] for item in result.get("items", [])]
    candidates = [movie for movie in item_ids
                  if movie != movie_id and engine.keywords.by_movie.get(movie, set()) & set(chosen)][:3]
    if len(candidates) < 2:
        for key in chosen:
            for neighbor, _ in graph.get_edges(("keyword", key)):
                if neighbor[0] == "movie" and neighbor[1] != movie_id \
                        and neighbor[1] not in candidates:
                    candidates.append(neighbor[1])
                if len(candidates) >= 3:
                    break
    selected = {source, *[("keyword", key) for key in chosen],
                *[("movie", movie) for movie in candidates]}
    return _induced(graph, selected), chosen, candidates, 2


def _genre_lesson(engine, movie_id, result):
    graph = engine.movie_genre
    source = ("movie", movie_id)
    genres = [(name, name) for name in engine.genres_by_movie.get(movie_id, set())
              if name != "IMAX"]
    chosen = [name for _, name in _preferred(genres, GENRE_LESSON, 3)]
    item_ids = [item["movie"]["movie_id"] for item in result.get("items", [])]
    candidates = [movie for movie in item_ids if movie != movie_id and
                  engine.genres_by_movie.get(movie, set()) & set(chosen)][:3]
    if len(candidates) < 2:
        for name in chosen:
            for neighbor, _ in graph.get_edges(("genre", name)):
                if neighbor[0] == "movie" and neighbor[1] != movie_id \
                        and neighbor[1] not in candidates:
                    candidates.append(neighbor[1])
                if len(candidates) >= 3:
                    break
    selected = {source, *[("genre", name) for name in chosen],
                *[("movie", movie) for movie in candidates]}
    return _induced(graph, selected), chosen, candidates, 2


def _fan_lesson(engine, movie_id, fans, movies, depth):
    source = ("movie", movie_id)
    selected = {source, *[("user", fan) for fan in fans],
                *[("movie", movie) for movie in movies]}
    return _induced(engine.user_movie, selected)


def bfs_simulations(engine, trace, movie_id, result):
    """Recorridos didácticos sobre subgrafos inducidos de conexiones reales.

    Cada etapa usa exactamente las mismas películas que después aparecen en la
    intersección o en el filtro de candidatas: el dibujo no cambia de elenco.
    """
    source = ("movie", movie_id)
    lessons = {}
    if movie_id in engine.keywords.by_movie:
        graph, chosen, candidates, depth = _keyword_lesson(engine, movie_id, result)
        lessons["keyword_bfs"] = (graph, depth, chosen, candidates)
    if movie_id in engine.genres_by_movie:
        graph, chosen, candidates, depth = _genre_lesson(engine, movie_id, result)
        lessons["genre_bfs"] = (graph, depth, chosen, candidates)

    events = [item for item in trace.events if item["stage"] == "direct_fans"]
    direct = [tuple(item["payload"]["node"]) for item in events
              if item["type"] == "discover_vertex" and item["payload"]["depth"] == 1][:3]
    if direct:
        lessons["direct_fans"] = (_fan_lesson(engine, movie_id, [node[1] for node in direct], [], 1),
                                  1, [node[1] for node in direct], [])

    events = [item for item in trace.events if item["stage"] == "restricted_bfs"]
    filter_event = next((item["payload"] for item in events
                         if item["type"] == "filter_candidates"), {})
    fans = [fan for fan in filter_event.get("selected_fans", [])][:3]
    if fans:
        candidates = []
        for item in result.get("items", []):
            movie = item["movie"]["movie_id"]
            if movie == movie_id:
                continue
            if any(engine.user_movie.get_weight(("user", fan), ("movie", movie)) is not None
                   and engine.user_movie.get_weight(("user", fan), ("movie", movie)) <= 1.5
                   for fan in fans):
                candidates.append(movie)
            if len(candidates) >= 3:
                break
        if len(candidates) < 2:
            for movie in filter_event.get("accepted_sample", []):
                if movie != movie_id and movie not in candidates:
                    candidates.append(movie)
                if len(candidates) >= 3:
                    break
        lessons["restricted_bfs"] = (_fan_lesson(engine, movie_id, fans, candidates, 2),
                                     2, fans, candidates)

    simulations = {}
    for stage, (sample, depth, first_layer, second_layer) in lessons.items():
        lesson = LabTrace(limit=300)
        lesson.stage = stage
        allowed = None
        if stage == "restricted_bfs":
            allowed = lambda vertex: vertex[0] == "movie" or vertex[1] in set(first_layer)
        edge_filter = (lambda weight: weight <= 1.5) if stage in {"direct_fans", "restricted_bfs"} \
            else (lambda weight: True)
        bfs(sample, source, depth, edge_filter, allowed, lesson)
        priority = ([("keyword", key) for key in first_layer]
                    if stage == "keyword_bfs" else
                    [("genre", name) for name in first_layer]
                    if stage == "genre_bfs" else
                    [("user", fan) for fan in first_layer])
        simulations[stage] = {"events": lesson.events,
                              "graph": sample_graph(sample, source,
                                  {movie["movie_id"]: movie for movie in all_movies()},
                                  engine.keywords.names if stage == "keyword_bfs" else None,
                                  max_nodes=8, max_edges=12,
                                  priority_nodes=[*priority,
                                      *[("movie", movie) for movie in second_layer]])}
    return simulations


def sample_graph(graph, source=None, movies=None, keywords=None, max_nodes=24, max_edges=48,
                  totals=None, priority_nodes=None):
    """Solo limita el dibujo, nunca el recorrido o los resultados del algoritmo."""
    movies = movies or {}
    keywords = keywords or {}
    if source not in graph.label_to_vertex:
        source = graph.vertices[0] if graph.vertices else None
    selected = [source] if source is not None else []
    seen = set(selected)
    for node in priority_nodes or []:
        if node in graph.label_to_vertex and node not in seen and len(selected) < max_nodes:
            selected.append(node)
            seen.add(node)
    if source is not None:
        first_layer = []
        for neighbor, _ in sorted(graph.get_edges(source), key=lambda item: str(item[0])):
            if neighbor not in seen and len(selected) < max_nodes and len(first_layer) < max(1, (max_nodes - 1) // 3):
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
        return f"{'dataset-user' if node[0] == 'user' else node[0]}:{node[1]}"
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


def preparation_data(engine):
    """Datos de exposición: muestras y resúmenes, nunca grafos reducidos para recomendar."""
    sizes = sorted(((community_id, sorted(users)) for community_id, users
                    in engine.members_by_community.items()), key=lambda pair: (-len(pair[1]), pair[0]))
    return {"statistics": statistics(engine),
            "graphs": {kind: graph_data(engine, kind, "real")
                       for kind in ("user-user", "user-movie", "movie-genre", "movie-keyword")},
            "communities": [{"id": community_id, "size": len(users), "members": users[:12]}
                            for community_id, users in sizes]}


def run(engine, mode, kind, movie_id=None, limit=10, keyword_id=None, trace_level="detailed",
        variant="restricted", min_rating=4.0, min_common=2, min_internal=3, target=1):
    trace = LabTrace(limit=2500 if trace_level != "advanced" else 5000,
                     level=trace_level, stage_cap=130 if mode == "real" else None)
    started = perf_counter()
    if mode == "demo":
        lab, movies, rows = demo_engine()
        movie_id = movie_id or DEMO_IDS["World War Z" if kind == "keyword" else "Toy Story"]
        if movie_id not in movies:
            raise ValueError("Película de demostración no encontrada")
    else:
        # El motor en producción no contiene instrumentación; el laboratorio
        # reutiliza sus grafos y comunidades sin modificarlo.
        lab = RecommendationEngine()
        lab.__dict__.update(engine.__dict__)
        lab.keywords = KeywordIndex()
        movies, rows = None, None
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
        result = {"community_count": len(members), "accepted_edges": len(lab.accepted_edges),
                   "rejected_internal_edges": lab.rejected_internal_edges,
                   "production_unchanged": mode == "real"}
        if mode == "real":
            result["preparation"] = preparation_data(engine)
        else:
            result["communities"] = [sorted(group) for group in members.values()]
        graph = graph_data(lab, "user-user", mode, demo_movies=movies, demo_rows=rows) if mode == "demo" else None
        if mode == "real":
            # Escoger dos uniones y un rechazo observados durante la ejecución
            # completa. El dibujo se limita a sus usuarios, no el precálculo.
            unions = [event for event in trace.events if event["type"] == "union_decision"][:2]
            rejection = next((event for event in trace.events
                              if event["type"] == "similarity_rejected"
                              and (not unions or event["sequence"] > unions[-1]["sequence"])), None)
            failed_pair = None
            if rejection:
                previous = trace.events[:trace.events.index(rejection)]
                failed_pair = next((event["payload"] for event in reversed(previous)
                                    if event["type"] == "check_internal_similarity"
                                    and event["payload"]["accepted"] is False), None)
            decisions = unions + ([rejection] if rejection else [])
            sample_users = []
            for event in decisions:
                for node in (event["payload"].get("from", event["payload"].get("first")),
                             event["payload"].get("to", event["payload"].get("second"))):
                    if node and node[1] not in sample_users and len(sample_users) < 6:
                        sample_users.append(node[1])
            for user in failed_pair["users"] if failed_pair else []:
                if user not in sample_users and len(sample_users) < 6:
                    sample_users.append(user)
            for event in trace.events:
                if len(sample_users) >= 4:
                    break
                if event["type"] == "inspect_edge":
                    for node in (event["payload"]["from"], event["payload"]["to"]):
                        if node[1] not in sample_users:
                            sample_users.append(node[1])
            if sample_users:
                rows_sample = fetch_all(
                    "SELECT user_id,movie_id,rating FROM dataset_ratings WHERE user_id=ANY(%s)",
                    (sample_users,))
                sample, common = similarity_sample(sample_users, rows_sample, settings.min_common_movies)
                graph = sample_graph(sample, ("user", sample_users[0]), max_nodes=6, max_edges=15,
                                     totals={"vertices": len(engine.community_by_user),
                                             "relations": engine.similarity_edges,
                                             "directed_edges": engine.similarity_edges * 2},
                                     priority_nodes=[("user", user) for user in sample_users])
                graph["common_movies"] = [
                    {"users": [a, b], "count": count} for (a, b), count in sorted(common.items())
                    if a in sample_users and b in sample_users]
                result["preparation"]["graphs"]["user-user"] = graph
                ordered_edges = sorted(graph["edges"], key=lambda item:
                    lab.edge_order_by_pair.get(tuple(sorted((
                        int(item["source"].split(":")[1]), int(item["target"].split(":")[1])))), float("inf")))
                result["preparation"]["example"] = {
                    "unions": unions, "rejection": rejection,
                    "failed_pair": failed_pair,
                    "users": sample_users,
                    "final_groups": {str(user): engine.community_by_user[user] for user in sample_users},
                    "edges_original": ordered_edges,
                }
                simulation = RecommendationEngine()
                simulation_trace = LabTrace(limit=500)
                simulation_trace.stage = "kruskal"
                sim_groups, sim_members = simulation._communities(
                    a, 1, c, d, trace=simulation_trace, users=sorted(sample_users),
                    ratings=sorted(rows_sample, key=lambda row: (row["movie_id"], row["user_id"])),
                    restricted=True)
                decisions = []
                current_parent = {str(user): user for user in sample_users}
                current_rank = {str(user): 0 for user in sample_users}
                for event in simulation_trace.events:
                    if event["type"] == "union":
                        current_parent = {str(ast.literal_eval(key)[1]): value[1]
                                          for key, value in event["state"]["parent"].items()}
                        current_rank = {str(ast.literal_eval(key)[1]): value
                                        for key, value in event["state"]["rank"].items()}
                    if event["type"] not in {"union_decision", "similarity_rejected", "cycle_rejected"}:
                        continue
                    parent = dict(current_parent)
                    def root(user):
                        while parent[str(user)] != user:
                            user = parent[str(user)]
                        return user
                    decisions.append({"type": event["type"], "payload": event["payload"],
                                      "parent": parent, "rank": dict(current_rank),
                                      "roots": {str(user): root(user) for user in sample_users}})
                result["preparation"]["simulation"] = {
                    "users": sorted(sample_users), "events": simulation_trace.events,
                    "decisions": decisions,
                    "target": 1,
                    "groups": {str(user): group for user, group in sim_groups.items()},
                    "communities": len(sim_members),
                    "accepted": len(simulation.accepted_edges),
                    "edges": sorted(graph["edges"], key=lambda item: (
                        item["weight"], str(("user", int(item["source"].split(":")[1]))),
                        str(("user", int(item["target"].split(":")[1]))))),
                }
    else:
        kwargs = {"seed": movies[movie_id], "movies": movies} if mode == "demo" else {}
        if kind == "keyword":
            result = lab.by_keyword(movie_id, limit, keyword_id, trace=trace, **kwargs)
            if mode == "real":
                result["original_topics"] = [
                    {"id": key, "name": lab.keywords.names[key],
                     "frequency": lab.keywords.frequencies[key],
                     "useful": key in lab.keywords.informative}
                    for key in sorted(lab.keywords.by_movie.get(movie_id, set()))]
                result["intersection_sample"] = {
                    str(item["movie"]["movie_id"]): [
                        lab.keywords.names[key] for key in
                        sorted(lab.keywords.by_movie.get(item["movie"]["movie_id"], set()))]
                    for item in result["items"][:10]}
            graph = sample_graph(lab.keywords.graph, ("movie", movie_id),
                                 movies or {item["movie_id"]: item for item in all_movies()},
                                 lab.keywords.names, priority_nodes=[
                                     node for item in result["items"][:5]
                                     for node in [("keyword", key) for key in
                                                  lab.keywords.by_movie.get(item["movie"]["movie_id"], set()) &
                                                  lab.keywords.by_movie.get(movie_id, set())] +
                                                 [("movie", item["movie"]["movie_id"])]],
                                 max_nodes=10 if mode == "demo" else 24)
        elif kind == "genre":
            result = lab.by_genre(movie_id, limit, trace=trace, **kwargs)
            graph = sample_graph(lab.movie_genre, ("movie", movie_id),
                                 movies or {item["movie_id"]: item for item in all_movies()},
                                 priority_nodes=[
                                     node for item in result["items"][:5]
                                     for node in [("genre", name) for name in item["shared_genres"]] +
                                                 [("movie", item["movie"]["movie_id"])]],
                                 max_nodes=10 if mode == "demo" else 24)
        else:
            # La vista de Comunidad explica el recomendador colaborativo principal,
            # incluida su intersección de géneros, no la ruta V2 sin ese filtro.
            result = (lab.by_community(movie_id, limit, trace=trace,
                                       **{**kwargs, "peer_ratings": rows})
                      if mode == "demo" else
                      lab.collaborative(movie_id, limit, trace=trace, **kwargs))
            graph = (sample_graph(trace.subgraph, ("movie", movie_id), movies,
                                   priority_nodes=[tuple(node) for item in result["items"][:6]
                                                   for node in item.get("affinity_path", [])],
                                   max_nodes=10 if mode == "demo" else 24,
                                  max_edges=18 if mode == "demo" else 48)
                     if hasattr(trace, "subgraph") else
                     graph_data(lab, "user-movie", mode, movie_id, movies, rows))
    visible_ids, visible_keywords = set(), set()
    for event in trace.events:
        payload = event["payload"]
        for key in ("accepted_sample", "rejected_sample"):
            visible_ids.update(payload.get(key, []))
        for key in ("movie_ids", "left_ids", "right_ids"):
            visible_ids.update(movie_id for movie_id in payload.get(key, []) if movie_id is not None)
        for key in ("left_movie_id", "right_movie_id"):
            if payload.get(key) is not None:
                visible_ids.add(payload[key])
        if payload.get("movie_id") is not None:
            visible_ids.add(payload["movie_id"])
        for name in ("source", "from", "to", "node", "parent"):
            node = payload.get(name)
            if isinstance(node, list) and len(node) == 2 and node[0] == "movie":
                visible_ids.add(node[1])
            if isinstance(node, list) and len(node) == 2 and node[0] == "keyword":
                visible_keywords.add(node[1])
    if kind != "preparation":
        visible_ids.update(item["movie"]["movie_id"] for item in result["items"])
    if kind == "community" and mode == "real":
        result["community_members"] = {
            str(community_id): {"size": len(users), "sample": sorted(users)[:8]}
            for community_id, users in lab.members_by_community.items()}
    simulations = bfs_simulations(lab, trace, movie_id, result) \
        if mode == "real" and kind != "preparation" else {}
    for simulation in simulations.values():
        for vertex in simulation["graph"]["nodes"]:
            if vertex["type"] == "movie":
                visible_ids.add(int(vertex["id"].split(":")[1]))
            if vertex["type"] == "keyword":
                visible_keywords.add(int(vertex["id"].split(":")[1]))
    movie_names = (movies or {movie["movie_id"]: movie for movie in all_movies()}) if visible_ids else {}
    labels = {f"movie:{key}": movie_names[key]["title"] for key in visible_ids if key in movie_names}
    labels.update({f"keyword:{key}": lab.keywords.names[key]
                   for key in visible_keywords if key in lab.keywords.names})
    final_distances = {}
    if hasattr(trace, "affinity_distances"):
        for vertex in graph["nodes"]:
            kind_name, value = vertex["id"].split(":", 1)
            key = ("user" if kind_name == "dataset-user" else kind_name,
                   int(value) if value.isdigit() else value)
            distance = trace.affinity_distances.get(key)
            final_distances[vertex["id"]] = distance if distance is not None and distance != float("inf") else None
    return {"mode": mode, "type": kind, "seed_movie_id": movie_id,
              "path_costs": getattr(trace, "path_costs", []),
              "final_distances": final_distances,
              "simulations": simulations,
             "dataset": "sintético — demostración" if mode == "demo" else "MovieLens filtrado + keywords TMDB locales",
             "configuration": configuration(engine), "graph": graph, "node_labels": labels, "result": result,
            "trace": trace.report(), "elapsed_ms": round((perf_counter() - started) * 1000, 3),
            "elapsed_note": "Incluye instrumentación y preparación de la muestra; no es latencia de producción."}
