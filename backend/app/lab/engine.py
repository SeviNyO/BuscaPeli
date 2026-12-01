from collections import defaultdict
from itertools import combinations
from math import inf
from uuid import UUID

from app.lab.algorithms.bellman_ford import bellman_ford, shortest_path
from app.lab.algorithms.graph import Graph, bfs
from app.lab.algorithms.greedy import greedy_top_n
from app.lab.algorithms.kruskal import Edge
from app.lab.algorithms.merge_sort import merge_sort
from app.lab.algorithms.ufds import UFDS
from app.database import fetch_all
from app.movies import GENRES_EN, all_movies, get_movie, normalize, search_movies
from app.lab.keywords import KeywordIndex


class RecommendationEngine:
    def __init__(self):
        self.user_movie = Graph()
        self.movie_genre = Graph()
        self.keywords = KeywordIndex()
        self.genres_by_movie = {}
        self.community_by_user = {}
        self.members_by_community = {}
        self.min_rating = 4.0
        self.min_internal_common = 3
        self.min_shared_genres = 2
        self.similarity_edges = 0
        self.accepted_similarity_edges = 0
        self.rejected_internal_edges = 0
        self.accepted_edges = []

    def precompute(self, min_common: int, target_communities: int, min_rating: float,
                   min_internal_common: int = 3, min_shared_genres: int = 2):
        self.min_rating = min_rating
        self.min_internal_common = min_internal_common
        self.min_shared_genres = min_shared_genres
        self.user_movie = Graph()
        for row in fetch_all("SELECT user_id,movie_id,rating FROM dataset_ratings"):
            rating = float(row["rating"])
            self.user_movie.add_edge(("movie", row["movie_id"]), ("user", row["user_id"]), 5.5 - rating, True)
        self.movie_genre = Graph()
        self.genres_by_movie = defaultdict(set)
        for row in fetch_all("SELECT movie_id,genre FROM movie_genres"):
            if row["genre"] != "IMAX":
                self.movie_genre.add_edge(("movie", row["movie_id"]), ("genre", row["genre"]), 1, True)
            self.genres_by_movie[row["movie_id"]].add(row["genre"])
        self.community_by_user, self.members_by_community = self._communities(
            min_common, target_communities, min_rating, min_internal_common)

    @staticmethod
    def _canonical_pair(first, second):
        return (first, second) if first < second else (second, first)

    @classmethod
    def _can_merge(cls, group_a, group_b, common_movies, minimum, trace=None):
        """Todos los pares entre ambas comunidades deben compartir el mínimo interno."""
        small, big = (group_a, group_b) if len(group_a) <= len(group_b) else (group_b, group_a)
        for user_a in small:
            for user_b in big:
                if common_movies.get(cls._canonical_pair(user_a, user_b), 0) < minimum:
                    if trace is not None:
                        trace.record("kruskal", "check_internal_similarity",
                                     {"users": [user_a, user_b],
                                      "common": common_movies.get(cls._canonical_pair(user_a, user_b), 0),
                                      "minimum": minimum, "accepted": False})
                    return False
                if trace is not None:
                    trace.record("kruskal", "check_internal_similarity",
                                 {"users": [user_a, user_b],
                                  "common": common_movies.get(cls._canonical_pair(user_a, user_b), 0),
                                  "minimum": minimum, "accepted": True})
        return True

    def _communities(self, min_common, target_communities, min_rating, min_internal_common,
                     trace=None, users=None, ratings=None, restricted=True):
        users = users if users is not None else [row["user_id"] for row in fetch_all(
            "SELECT user_id FROM dataset_users ORDER BY user_id")]
        viewers_by_movie = defaultdict(list)
        positive_rows = ([row for row in ratings if float(row["rating"]) >= min_rating]
                         if ratings is not None else fetch_all(
                             "SELECT user_id,movie_id FROM dataset_ratings WHERE rating >= %s", (min_rating,)))
        for row in positive_rows:
            viewers_by_movie[row["movie_id"]].append(row["user_id"])
        # Se conservan también los pares con una sola película compartida: la validación
        # interna los necesita para rechazar uniones incompatibles (valor faltante = 0).
        common_movies = defaultdict(int)
        for viewers in viewers_by_movie.values():
            for first, second in combinations(sorted(set(viewers)), 2):
                common_movies[(first, second)] += 1
        user_nodes = [("user", user_id) for user_id in users]
        edges = [Edge(("user", first), ("user", second), 1 / shared)
                 for (first, second), shared in common_movies.items() if shared >= min_common]
        self.similarity_edges = len(edges)
        if trace is not None:
            self.edge_order_by_pair = {
                (edge.start[1], edge.end[1]): index for index, edge in enumerate(edges)}

        # Kruskal con restricción de similitud interna. UFDS evita ciclos y
        # members_by_root permite consultar integrantes sin recorrer todo el dataset.
        sets = UFDS(user_nodes, trace=trace)
        members_by_root = {("user", user_id): {user_id} for user_id in users}
        accepted = []
        rejected_internal = 0
        for edge in sorted(edges, key=lambda item: (item.weight, str(item.start), str(item.end))):
            if sets.components <= target_communities:
                break
            root_a = sets.find(edge.start)
            root_b = sets.find(edge.end)
            if root_a == root_b:
                if trace is not None:
                    trace.record("kruskal", "cycle_rejected",
                                 {"from": edge.start, "to": edge.end, "weight": edge.weight})
                continue
            group_a = members_by_root[root_a]
            group_b = members_by_root[root_b]
            if trace is not None:
                trace.record("kruskal", "inspect_edge",
                             {"from": edge.start, "to": edge.end, "weight": edge.weight,
                              "common": round(1 / edge.weight), "group_a": sorted(group_a),
                              "group_b": sorted(group_b)})
            if restricted and not self._can_merge(group_a, group_b, common_movies, min_internal_common, trace):
                rejected_internal += 1
                if trace is not None:
                    trace.record("kruskal", "similarity_rejected",
                                  {"from": edge.start, "to": edge.end, "weight": edge.weight,
                                   "common": round(1 / edge.weight), "components": sets.components,
                                   "roots": [root_a, root_b],
                                   "group_a": sorted(group_a)[:10], "group_b": sorted(group_b)[:10],
                                   "members_a": sorted(group_a), "members_b": sorted(group_b),
                                   "minimum": min_internal_common})
                continue
            previous = {
                "parent": [sets.parent[edge.start], sets.parent[edge.end]],
                "rank": [sets.rank[root_a], sets.rank[root_b]],
            } if trace is not None else None
            sets.union(edge.start, edge.end)
            if trace is not None:
                trace.record("kruskal", "union_decision", {
                    "from": edge.start, "to": edge.end,
                    "weight": edge.weight, "common": round(1 / edge.weight),
                    "original_index": self.edge_order_by_pair.get((edge.start[1], edge.end[1])),
                    "roots_before": [root_a, root_b],
                    "parents_before": previous["parent"],
                    "ranks_before": previous["rank"],
                    "parents_after": [sets.parent[edge.start], sets.parent[edge.end]],
                    "root_after": sets.find(edge.start),
                    "rank_after": sets.rank[sets.find(edge.start)],
                    "components": sets.components,
                })
            accepted.append(edge)
            new_root = sets.find(edge.start)
            merged = group_a | group_b
            members_by_root.pop(root_a, None)
            members_by_root.pop(root_b, None)
            members_by_root[new_root] = merged

        self.accepted_similarity_edges = len(accepted)
        self.accepted_edges = accepted
        self.rejected_internal_edges = rejected_internal
        if trace is not None:
            trace.record("kruskal", "finish",
                         {"components": sets.components, "accepted_edges": len(accepted),
                          "reason": "target" if sets.components <= target_communities else "exhausted"})

        grouped = {}
        for user_id in users:
            root = sets.find(("user", user_id))
            grouped.setdefault(root, set()).add(user_id)
        ordered = [grouped[root] for root in sorted(grouped, key=lambda root: min(grouped[root]))]
        community_by_user = {user_id: community_id
                             for community_id, group in enumerate(ordered)
                             for user_id in group}
        members_by_community = {community_id: group
                                for community_id, group in enumerate(ordered)}
        return community_by_user, members_by_community

    def _select_dominant_community(self, seed_users, seed_movie, trace=None):
        """Comunidad con mayor suma de ratings positivos hacia la película semilla."""
        support = defaultdict(float)
        fan_count = defaultdict(int)
        for user_id in seed_users:
            community_id = self.community_by_user.get(user_id)
            if community_id is None:
                continue
            weight = self.user_movie.get_weight(("user", user_id), ("movie", seed_movie))
            if weight is None:
                continue
            support[community_id] += 5.5 - weight
            fan_count[community_id] += 1
        if not support:
            return None
        if trace is not None:
            trace.record("collaborative", "community_support",
                         {"communities": [{"id": community_id, "rating_sum": round(total, 2),
                                           "fans": fan_count[community_id]}
                                          for community_id, total in sorted(support.items())]})
        return min(support, key=lambda community_id: (
            -support[community_id], -fan_count[community_id], community_id))

    def _empty_response(self, seed, note):
        return {"movie": seed, "items": [], "total": 0,
                "algorithm": ["BFS", "Kruskal", "UFDS", "Bellman-Ford", "Merge Sort", "Greedy Top-N"],
                "communities_used": 0, "note": note}

    def _affinity_subgraph(self, start, peers, candidates, max_weight):
        """Subgrafo permitido: semilla + comunidad dominante + candidatas finales."""
        subgraph = Graph()
        subgraph.add_vertex(start)
        for user_id in peers:
            subgraph.add_vertex(("user", user_id))
        for movie_id in candidates:
            subgraph.add_vertex(("movie", movie_id))
        for user_id in peers:
            weight = self.user_movie.get_weight(("user", user_id), start)
            if weight is not None and weight <= max_weight:
                subgraph.add_edge(start, ("user", user_id), weight, True)
            for movie_id in candidates:
                weight = self.user_movie.get_weight(("user", user_id), ("movie", movie_id))
                if weight is not None and weight <= max_weight:
                    subgraph.add_edge(("user", user_id), ("movie", movie_id), weight, True)
        return subgraph

    def _filter_genre_candidates(self, movie_id, seed_genres, collaborative_candidates):
        """Intersección colaborativa/genérica y mínimo adaptativo de géneros compartidos."""
        if not seed_genres:
            return (set(collaborative_candidates), set(),
                    {candidate: set() for candidate in collaborative_candidates}, 0)
        genre_distances, _ = bfs(self.movie_genre, ("movie", movie_id), 2)
        genre_candidates = {node[1] for node, depth in genre_distances.items()
                            if node[0] == "movie" and depth == 2 and node[1] != movie_id}
        minimum = min(self.min_shared_genres, len(seed_genres))
        final_candidates = set()
        shared_by_movie = {}
        for candidate in collaborative_candidates & genre_candidates:
            shared = seed_genres & (self.genres_by_movie.get(candidate, set()) - {"IMAX"})
            if len(shared) >= minimum:
                final_candidates.add(candidate)
                shared_by_movie[candidate] = shared
        return final_candidates, genre_candidates, shared_by_movie, minimum

    def collaborative(self, movie_id: int, limit: int = 12, threshold: float = 4.0,
                      filter_genres: bool = True, trace=None, seed=None, movies=None, peer_ratings=None):
        seed = seed if seed is not None else get_movie(movie_id)
        if seed is None:
            return None

        start = ("movie", movie_id)
        max_weight = 5.5 - threshold
        allowed_edge = lambda cost: cost <= max_weight
        if trace is not None:
            trace.stage = "direct_fans"

        # 1. Fans directos: BFS a profundidad 1.
        distances, _ = bfs(self.user_movie, start, 1, allowed_edge, trace=trace)
        seed_users = {node[1] for node, depth in distances.items()
                      if node[0] == "user" and depth == 1}
        if not seed_users:
            return self._empty_response(
                seed, f"Ningún usuario del dataset calificó esta película con {threshold} estrellas o más.")

        communities_reached = {self.community_by_user[user_id]
                                for user_id in seed_users if user_id in self.community_by_user}

        # 2. Comunidad dominante y peers.
        if trace is not None:
            trace.stage = "community_selection"
        community_id = self._select_dominant_community(seed_users, movie_id, trace)
        if trace is not None:
            trace.record("collaborative", "select_community",
                         {"community_id": community_id, "fans": sorted(seed_users),
                          "criterion": "sum_ratings"})
        if community_id is None:
            peers = set(seed_users)
            selected_fans = set(seed_users)
        else:
            peers = set(self.members_by_community.get(community_id, set()))
            selected_fans = seed_users & peers
            if not selected_fans:
                selected_fans = set(seed_users)

        # 3. Descubrimiento restringido: solo los fans de la comunidad seleccionada.
        allowed_vertex = lambda node: node[0] == "movie" or node[1] in selected_fans
        if trace is not None:
            trace.stage = "restricted_bfs"
            trace.record("collaborative", "filter_candidates",
                         {"selected_fans": sorted(selected_fans), "peers": len(peers),
                          "peers_sample": sorted(peers)[:12],
                          "excluded_fans": sorted(seed_users - selected_fans)[:12]})
        distances, _ = bfs(self.user_movie, start, 2, allowed_edge, allowed_vertex, trace=trace)
        collaborative_candidates = {node[1] for node, depth in distances.items()
                                    if node[0] == "movie" and depth == 2 and node[1] != movie_id}
        if not collaborative_candidates:
            return self._empty_response(
                seed, "La comunidad dominante no aportó películas candidatas para esta semilla.")

        # La ruta heredada conserva su filtro híbrido. V2 mantiene los
        # candidatos comunitarios sin depender de géneros o keywords.
        if filter_genres:
            seed_genres = self.genres_by_movie.get(movie_id, set()) - {"IMAX"}
            final_candidates, genre_candidates, shared_by_movie, minimum_shared = self._filter_genre_candidates(
                movie_id, seed_genres, collaborative_candidates)
        else:
            final_candidates = collaborative_candidates
            genre_candidates, shared_by_movie, minimum_shared = set(), {}, 0
        if trace is not None:
            trace.stage = "candidate_filter"
            trace.record("collaborative", "filter_candidates",
                         {"collaborative": len(collaborative_candidates),
                          "final": len(final_candidates), "genre_filter": filter_genres,
                          "genre_candidates": len(genre_candidates),
                          "minimum_shared": minimum_shared,
                          "accepted_sample": sorted(final_candidates)[:10],
                          "rejected_sample": sorted(collaborative_candidates - final_candidates)[:10],
                          "accepted_details": [
                              {"movie_id": candidate, "shared": sorted(shared_by_movie.get(candidate, set()))}
                              for candidate in sorted(final_candidates)[:5]],
                          "rejected_details": [
                              {"movie_id": candidate,
                               "shared": sorted(seed_genres &
                                                (self.genres_by_movie.get(candidate, set()) - {"IMAX"})),
                               "in_genre_graph": candidate in genre_candidates}
                              for candidate in sorted(collaborative_candidates - final_candidates)[:5]]
                          if filter_genres else []})

        if not final_candidates:
            return self._empty_response(
                seed, "No hay candidatas que cumplan el mínimo de géneros compartidos."
                if filter_genres else "No hay candidatas de esta comunidad.")

        # 5. Bellman-Ford sobre el subgrafo permitido.
        subgraph = self._affinity_subgraph(start, peers, final_candidates, max_weight)
        if trace is not None:
            trace.subgraph = subgraph
            trace.stage = "affinity"
            trace.record("collaborative", "build_subgraph",
                         {"vertices": len(subgraph.vertices),
                          "directed_edges": sum(map(len, subgraph.adjacency))})
        costs, predecessors = bellman_ford(
            subgraph, start, set(subgraph.get_all_vertices()), allowed_edge,
            with_predecessors=True, trace=trace)
        if trace is not None:
            trace.affinity_distances = costs

        # 6. Votos de los peers de la comunidad dominante.
        peer_ratings = (fetch_all(
            "SELECT user_id,movie_id,rating FROM dataset_ratings "
            "WHERE user_id = ANY(%s) AND movie_id = ANY(%s) AND rating >= %s",
            (list(peers), list(final_candidates), threshold))
            if peer_ratings is None else [row for row in peer_ratings if
                row["user_id"] in peers and row["movie_id"] in final_candidates
                and float(row["rating"]) >= threshold])
        by_candidate = defaultdict(list)
        voters_by_candidate = defaultdict(list) if trace is not None else None
        for row in peer_ratings:
            by_candidate[row["movie_id"]].append(float(row["rating"]))
            if voters_by_candidate is not None:
                voters_by_candidate[row["movie_id"]].append(row["user_id"])
        if trace is not None:
            trace.stage = "votes"
            for candidate in sorted(final_candidates):
                trace.record("collaborative", "count_votes",
                             {"movie_id": candidate, "votes": len(by_candidate[candidate]),
                              "voter_sample": sorted(voters_by_candidate[candidate])[:3],
                              "affinity_cost": costs.get(("movie", candidate), inf)})

        movies = movies if movies is not None else {movie["movie_id"]: movie for movie in all_movies()}
        results = []
        discarded_no_path = 0
        discarded_no_votes = 0
        for candidate in final_candidates:
            ratings = by_candidate.get(candidate, [])
            if not ratings:
                discarded_no_votes += 1
                continue
            cost = costs.get(("movie", candidate), inf)
            if cost == inf or candidate not in movies:
                discarded_no_path += 1
                continue
            results.append({
                "movie": movies[candidate],
                "recommendation_score": round(sum(ratings) / len(ratings), 3),
                "recommended_by_users": len(ratings),
                "affinity_cost": cost,
                "shared_genres": sorted(shared_by_movie.get(candidate, set())),
                "reason": "similar_users",
            })

        if not results:
            return self._empty_response(
                seed, "Ninguna candidata quedó con costo de afinidad y votos suficientes.")

        if trace is not None:
            trace.stage = "community_sort"
            trace.record("merge_sort", "input",
                         {"movie_ids": [item["movie"]["movie_id"] for item in results[:12]],
                          "preview": [{"movie_id": item["movie"]["movie_id"],
                                       "title": item["movie"]["title"],
                                       "values": [item["affinity_cost"], item["recommended_by_users"]]}
                                      for item in results[:12]],
                          "total": len(results)})
        ranked = merge_sort(results, key=lambda item: (
            item["affinity_cost"], -item["recommended_by_users"],
            item["movie"]["title"].casefold()), trace=trace)
        if trace is not None:
            trace.stage = "community_top"
            trace.record("collaborative", "ranked", {"movie_ids": [item["movie"]["movie_id"] for item in ranked[:40]],
                                                     "total": len(ranked), "partial": len(ranked) > 40})
        selected = greedy_top_n(ranked, limit, trace=trace)
        for item in selected:
            item["affinity_path"] = shortest_path(
                predecessors, start, ("movie", item["movie"]["movie_id"]))
        if trace is not None and selected:
            trace.path_costs = [costs[tuple(vertex)]
                                for vertex in selected[0]["affinity_path"]]

        return {
            "movie": seed,
            "items": selected,
            "total": len(ranked),
            "algorithm": ["BFS", "Kruskal", "UFDS", "Bellman-Ford", "Merge Sort", "Greedy Top-N"],
            "communities_used": 1 if community_id is not None else 0,
            "community_id": community_id,
            "stats": {
                "seed_users": len(seed_users),
                "communities_reached": len(communities_reached),
                "selected_community": community_id,
                "community_size": len(peers),
                "selected_fans": len(selected_fans),
                "collaborative_candidates": len(collaborative_candidates),
                "genre_candidates": len(genre_candidates),
                "final_candidates": len(final_candidates),
                "min_shared_genres": minimum_shared,
                "bellman_vertices": len(subgraph.get_all_vertices()),
                "bellman_edges": sum(len(edges) for edges in subgraph.adjacency),
                "discarded_no_path": discarded_no_path,
                "discarded_no_votes": discarded_no_votes,
            },
            "note": "Comunidad dominante elegida por respaldo de ratings; candidatas "
                    "restringidas a fans de esa comunidad e intersectadas por género."
                    if filter_genres else
                    "Comunidad dominante elegida por respaldo de ratings; candidatas "
                    "descubiertas exclusivamente por fans de esa comunidad.",
        }

    def by_community(self, movie_id: int, limit: int = 10, threshold: float = 4.0,
                     trace=None, **kwargs):
        return self.collaborative(movie_id, limit, threshold, filter_genres=False, trace=trace, **kwargs)

    def by_genre(self, movie_id: int, limit: int = 12, trace=None, seed=None, movies=None):
        seed = seed if seed is not None else get_movie(movie_id)
        if seed is None:
            return None
        if trace is not None:
            trace.stage = "genre_bfs"
        distances, _ = bfs(self.movie_genre, ("movie", movie_id), 2, trace=trace)
        movies = movies if movies is not None else {movie["movie_id"]: movie for movie in all_movies()}
        results = []
        for node, depth in distances.items():
            if node[0] != "movie" or depth != 2 or node[1] == movie_id or node[1] not in movies:
                continue
            candidate = movies[node[1]]
            shared = sorted((set(seed["genres"]) & set(candidate["genres"])) - {"IMAX"})
            if trace is not None:
                trace.stage = "genre_intersection"
                trace.record("genre", "count_shared_genres",
                             {"movie_id": node[1], "shared": shared, "count": len(shared)})
            if shared:
                results.append({"movie": candidate, "shared_genres": shared, "reason": "same_genre"})
        if trace is not None:
            trace.stage = "genre_sort"
            trace.record("merge_sort", "input",
                         {"movie_ids": [item["movie"]["movie_id"] for item in results[:12]],
                          "preview": [{"movie_id": item["movie"]["movie_id"],
                                       "title": item["movie"]["title"],
                                       "values": [len(item["shared_genres"]),
                                                  item["movie"]["average_rating"]]}
                                      for item in results[:12]],
                          "total": len(results)})
        ranked = merge_sort(results, key=lambda item: (-len(item["shared_genres"]),
                                                        -item["movie"]["average_rating"], item["movie"]["title"].casefold()), trace=trace)
        if trace is not None:
            trace.stage = "genre_top"
            trace.record("genre", "ranked", {"movie_ids": [item["movie"]["movie_id"] for item in ranked[:40]],
                                            "total": len(ranked), "partial": len(ranked) > 40})
        return {"movie": seed, "items": greedy_top_n(ranked, limit, trace=trace), "total": len(ranked),
                 "algorithm": ["BFS", "Merge Sort", "Greedy Top-N"]}

    def by_keyword(self, movie_id: int, limit: int = 10, keyword_id: int | None = None,
                   trace=None, seed=None, movies=None):
        seed = seed if seed is not None else get_movie(movie_id)
        if seed is None:
            return None
        items, total = self.keywords.recommend(
            movie_id, movies if movies is not None else
            {movie["movie_id"]: movie for movie in all_movies()}, limit, keyword_id, trace=trace)
        return {"movie": seed, "items": items, "total": total,
                "topics": self.keywords.topics(movie_id),
                "algorithm": ["BFS", "Merge Sort", "Greedy Top-N"],
                "note": "Keywords TMDB almacenadas localmente; sin consulta externa."
                if items else "No hay palabras clave compartidas disponibles para esta película."}

    def personalized(self, user_id: UUID, limit: int = 20):
        seeds = fetch_all("""
            SELECT movie_id FROM user_ratings WHERE user_id=%s AND rating >= %s
            ORDER BY rating DESC, updated_at DESC LIMIT 5
        """, (user_id, self.min_rating))
        if not seeds:
            return {"items": search_movies(sort="popular", page_size=limit)["items"], "total": 0, "cold_start": True}
        watched_ids = {row["movie_id"] for row in fetch_all(
            "SELECT movie_id FROM user_ratings WHERE user_id=%s", (user_id,))}
        best = {}
        for row in seeds:
            response = self.collaborative(row["movie_id"], max(limit, 20), self.min_rating)
            if not response:
                continue
            for item in response["items"]:
                movie_id = item["movie"]["movie_id"]
                if movie_id not in watched_ids and (movie_id not in best or item["affinity_cost"] < best[movie_id]["affinity_cost"]):
                    best[movie_id] = {**item, "seed_movie_id": row["movie_id"]}
        ranked = merge_sort(list(best.values()), key=lambda item: (
            item["affinity_cost"], -item["recommended_by_users"], item["movie"]["title"].casefold()))
        return {"items": greedy_top_n(ranked, limit), "total": len(ranked), "cold_start": False,
                "algorithm": ["BFS", "Kruskal", "UFDS", "Bellman-Ford", "Merge Sort", "Greedy Top-N"]}

    def personalized_by_genre(self, user_id: UUID, limit: int = 20, genre: str | None = None):
        ratings = fetch_all("SELECT movie_id,rating FROM user_ratings WHERE user_id=%s", (user_id,))
        movies = all_movies()
        by_id = {movie["movie_id"]: movie for movie in movies}
        watched = {row["movie_id"] for row in ratings}
        liked = [row for row in ratings if float(row["rating"]) >= self.min_rating]
        genre_weights = defaultdict(float)
        for row in liked:
            for name in set(by_id[row["movie_id"]]["genres"]) - {"IMAX"}:
                genre_weights[name] += float(row["rating"])
        selected = GENRES_EN.get(normalize(genre), genre) if genre else None
        available = sorted(genre_weights)
        if selected and selected not in genre_weights:
            return {"items": [], "total": 0, "available_genres": available,
                    "selected_genre": selected, "cold_start": not liked}
        reachable = set()
        for row in liked:
            if selected and selected not in (set(by_id[row["movie_id"]]["genres"]) - {"IMAX"}):
                continue
            distances, _ = bfs(self.movie_genre, ("movie", row["movie_id"]), 2)
            reachable.update(node[1] for node, depth in distances.items()
                             if depth == 2 and node[0] == "movie")
        results = []
        for movie in movies:
            if movie["movie_id"] in watched or movie["movie_id"] not in reachable:
                continue
            shared = sorted((set(movie["genres"]) - {"IMAX"}) &
                            ({selected} if selected else genre_weights.keys()))
            if shared:
                results.append({"movie": movie, "shared_genres": shared,
                                "genre_score": round(sum(genre_weights[name] for name in shared), 2),
                                "reason": "liked_genres"})
        ranked = merge_sort(results, key=lambda item: (-item["genre_score"],
                                                     -item["movie"]["average_rating"],
                                                     item["movie"]["title"].casefold()))
        return {"items": greedy_top_n(ranked, limit), "total": len(ranked),
                "available_genres": available, "selected_genre": selected,
                "cold_start": not liked, "algorithm": ["BFS", "Merge Sort", "Greedy Top-N"]}
