from uuid import UUID

from app.database import fetch_all, fetch_one
from app.movies import all_movies, get_movie


def _movie(movie):
    return {"id": f"movie:{movie['movie_id']}", "type": "movie", "label": movie["title"],
            "movie_id": movie["movie_id"], "genres": movie["genres"]}


def _edge(source, target, rating=None, origin=None):
    result = {"source": source, "target": target}
    if rating is not None:
        result.update(rating=float(rating), origin=origin)
    return result


def overview(kind):
    movies = all_movies()
    nodes = [_movie(movie) for movie in movies]
    if kind == "movie-genre":
        genres = sorted({genre for movie in movies for genre in movie["genres"]})
        nodes.extend({"id": f"genre:{genre}", "type": "genre", "label": genre} for genre in genres)
        examples = sorted(movies, key=lambda movie: (-movie["rating_count"], movie["movie_id"]))[:8]
        edges = [_edge(f"movie:{movie['movie_id']}", f"genre:{genre}")
                 for movie in examples for genre in movie["genres"]]
        return {"nodes": nodes, "edges": edges,
                "total_edges": sum(len(movie["genres"]) for movie in movies), "sampled": True,
                "counts": {"movies": len(movies), "genres": len(genres)}}

    users = fetch_all("SELECT user_id FROM dataset_users ORDER BY user_id")
    accounts = fetch_all("SELECT user_id,display_name FROM app_users ORDER BY created_at,user_id")
    nodes.extend({"id": f"dataset-user:{row['user_id']}", "type": "dataset-user",
                   "label": f"Usuario {row['user_id']}"} for row in users)
    nodes.extend({"id": f"account:{row['user_id']}", "type": "account", "label": row["display_name"]}
                 for row in accounts)
    # Muestra con caminos reales película → usuario → película, no aristas aisladas sin contexto.
    popular_ids = [movie["movie_id"] for movie in sorted(
        movies, key=lambda movie: (-movie["rating_count"], movie["movie_id"]))[:5]]
    sample_users = fetch_all("""SELECT user_id FROM dataset_ratings WHERE movie_id=ANY(%s)
        AND rating>=4 GROUP BY user_id ORDER BY count(*) DESC,user_id LIMIT 5""", (popular_ids,))
    sample = fetch_all("""SELECT user_id,movie_id,rating FROM dataset_ratings
        WHERE user_id=ANY(%s) AND movie_id=ANY(%s) AND rating>=4""",
                       ([row["user_id"] for row in sample_users], popular_ids))
    # Las cuentas no son una muestra de una película: cada película que les gustó
    # debe aparecer conectada, incluso si no figura entre las populares del CSV.
    account_sample = fetch_all("""SELECT user_id,movie_id,rating FROM user_ratings
        WHERE rating >= 4 ORDER BY user_id,movie_id""")
    edges = [_edge(f"dataset-user:{r['user_id']}", f"movie:{r['movie_id']}", r["rating"], "movielens")
             for r in sample]
    edges.extend(_edge(f"account:{r['user_id']}", f"movie:{r['movie_id']}", r["rating"], "account")
                 for r in account_sample)
    totals = fetch_one("""SELECT (SELECT count(*) FROM dataset_ratings) AS dataset,
        (SELECT count(*) FROM user_ratings) AS accounts""")
    return {"nodes": nodes, "edges": edges, "total_edges": totals["dataset"] + totals["accounts"],
            "sampled": True, "counts": {"movies": len(movies), "dataset_users": len(users),
                                         "accounts": len(accounts)}}


def accounts(search, page, page_size):
    term = f"%{search.strip()}%"
    total = fetch_one("SELECT count(*) AS total FROM app_users WHERE display_name ILIKE %s", (term,))["total"]
    rows = fetch_all("""SELECT u.user_id,u.display_name,count(r.movie_id) AS rating_count
        FROM app_users u LEFT JOIN user_ratings r USING(user_id)
        WHERE u.display_name ILIKE %s GROUP BY u.user_id,u.display_name,u.created_at
        ORDER BY u.created_at,u.user_id LIMIT %s OFFSET %s""", (term, page_size, (page - 1) * page_size))
    return {"items": [{"id": str(row["user_id"]), "name": row["display_name"],
                       "rating_count": row["rating_count"]} for row in rows], "total": total, "page": page}


def _account(user_id):
    return fetch_one("SELECT user_id,display_name FROM app_users WHERE user_id=%s", (user_id,))


def account_network(user_id: UUID, limit: int, min_rating: float):
    account = _account(user_id)
    if account is None:
        return None
    ratings = fetch_all("""SELECT movie_id,rating FROM user_ratings WHERE user_id=%s AND rating >= %s
        ORDER BY rating DESC,updated_at DESC LIMIT %s""", (user_id, min_rating, limit))
    total = fetch_one("SELECT count(*) AS n FROM user_ratings WHERE user_id=%s AND rating >= %s",
                      (user_id, min_rating))["n"]
    center = f"account:{user_id}"
    nodes = [{"id": center, "type": "account", "label": account["display_name"]}]
    edges = []
    movie_ids = [row["movie_id"] for row in ratings]
    if not movie_ids:
        return {"nodes": nodes, "edges": edges, "total_rated": total, "truncated": False,
                "note": "Las cuentas registradas son una capa de exploración; las comunidades del recomendador usan MovieLens."}
    movie_map = {movie["movie_id"]: movie for movie in all_movies()}
    for row in ratings:
        nodes.append(_movie(movie_map[row["movie_id"]]))
        edges.append(_edge(center, f"movie:{row['movie_id']}", row["rating"], "account"))

    peers = fetch_all("""SELECT user_id,count(*) AS shared FROM dataset_ratings
        WHERE movie_id=ANY(%s) AND rating >= %s GROUP BY user_id ORDER BY shared DESC,user_id LIMIT 40""",
                      (movie_ids, min_rating))
    peer_ids = [row["user_id"] for row in peers]
    if peer_ids:
        nodes.extend({"id": f"dataset-user:{row['user_id']}", "type": "dataset-user",
                       "label": f"Usuario {row['user_id']}", "shared_movies": row["shared"]} for row in peers)
        rows = fetch_all("""SELECT user_id,movie_id,rating FROM dataset_ratings
            WHERE user_id=ANY(%s) AND movie_id=ANY(%s) AND rating >= %s""", (peer_ids, movie_ids, min_rating))
        edges.extend(_edge(f"dataset-user:{r['user_id']}", f"movie:{r['movie_id']}", r["rating"], "movielens")
                     for r in rows)
    others = fetch_all("""SELECT u.user_id,u.display_name,count(*) AS shared FROM user_ratings r
        JOIN app_users u USING(user_id) WHERE r.movie_id=ANY(%s) AND r.user_id<>%s AND r.rating >= %s
        GROUP BY u.user_id,u.display_name ORDER BY shared DESC,u.user_id LIMIT 20""",
                       (movie_ids, user_id, min_rating))
    other_ids = [row["user_id"] for row in others]
    if other_ids:
        nodes.extend({"id": f"account:{r['user_id']}", "type": "account", "label": r["display_name"],
                      "shared_movies": r["shared"]} for r in others)
        rows = fetch_all("""SELECT user_id,movie_id,rating FROM user_ratings WHERE user_id=ANY(%s)
            AND movie_id=ANY(%s) AND rating >= %s""", (other_ids, movie_ids, min_rating))
        edges.extend(_edge(f"account:{r['user_id']}", f"movie:{r['movie_id']}", r["rating"], "account")
                     for r in rows)
    return {"nodes": nodes, "edges": edges, "total_rated": total, "truncated": total > limit,
            "note": "Las cuentas registradas son una capa de exploración; las comunidades del recomendador usan MovieLens."}


def account_recommendation_paths(user_id: UUID, limit: int, engine):
    account = _account(user_id)
    if account is None:
        return None
    center = f"account:{user_id}"
    nodes = {center: {"id": center, "type": "account", "label": account["display_name"]}}
    edges = {}
    seeds = fetch_all("""SELECT movie_id,rating FROM user_ratings WHERE user_id=%s AND rating >= %s
        ORDER BY rating DESC,updated_at DESC LIMIT 5""", (user_id, engine.min_rating))
    if not seeds:
        return {"nodes": list(nodes.values()), "edges": [], "recommendations": [], "seeds": [],
                "cold_start": True, "note": "Esta cuenta aún no tiene películas calificadas con 4 o más."}
    movies = {movie["movie_id"]: movie for movie in all_movies()}
    seed_ratings = {row["movie_id"]: float(row["rating"]) for row in seeds}
    for movie_id, rating in seed_ratings.items():
        node = _movie(movies[movie_id])
        nodes[node["id"]] = {**node, "seed": True}
        edges[(center, node["id"])] = _edge(center, node["id"], rating, "account")

    response = engine.personalized(user_id, limit)
    recommendations = []
    for item in response["items"]:
        path = [center]
        for kind, node_id in item["affinity_path"]:
            key = f"{'dataset-user' if kind == 'user' else 'movie'}:{node_id}"
            if kind == "user":
                nodes.setdefault(key, {"id": key, "type": "dataset-user", "label": f"Usuario {node_id}"})
            else:
                node = _movie(movies[node_id])
                nodes.setdefault(key, node)
            path.append(key)
        candidate_id = f"movie:{item['movie']['movie_id']}"
        if len(path) < 4 or path[-1] != candidate_id:
            raise RuntimeError("Bellman-Ford no devolvió un camino válido para la recomendación")
        nodes[candidate_id]["recommended"] = True
        for left, right in zip(path[1:], path[2:]):
            left_kind, left_id = left.split(":", 1)
            right_kind, right_id = right.split(":", 1)
            movie_id = int(left_id if left_kind == "movie" else right_id)
            dataset_id = int(left_id if left_kind == "dataset-user" else right_id)
            cost = engine.user_movie.get_weight(("movie", movie_id), ("user", dataset_id))
            if cost is None:
                raise RuntimeError("El camino de afinidad contiene una arista inexistente")
            edges.setdefault(tuple(sorted((left, right))),
                             {**_edge(left, right, 5.5 - cost, "movielens"), "cost": cost})
        recommendations.append({"movie": item["movie"], "movie_id": item["movie"]["movie_id"],
                                "affinity_cost": item["affinity_cost"],
                                "recommended_by_users": item["recommended_by_users"],
                                "seed_movie_id": item["seed_movie_id"], "path": path})
    return {"nodes": list(nodes.values()), "edges": list(edges.values()),
            "recommendations": recommendations,
            "seeds": [{"movie": movies[row["movie_id"]], "rating": seed_ratings[row["movie_id"]]}
                      for row in seeds], "cold_start": False,
            "note": "BFS busca candidatas desde cada película favorita; Bellman-Ford calcula el camino de afinidad que aparece al elegir una recomendación. Kruskal y UFDS forman comunidades globales del CSV."}


def account_genres(user_id: UUID, limit: int, engine, genre: str | None = None):
    account = _account(user_id)
    if account is None:
        return None
    rated = fetch_all("SELECT movie_id,rating FROM user_ratings WHERE user_id=%s AND rating >= 4", (user_id,))
    movies = all_movies()
    by_id = {movie["movie_id"]: movie for movie in movies}
    center = f"account:{user_id}"
    nodes = [{"id": center, "type": "account", "label": account["display_name"]}]
    edges = []
    result = engine.personalized_by_genre(user_id, limit, genre)
    genres = set(result["available_genres"])
    if genre and genre not in genres:
        return {"nodes": nodes, "edges": [], "available_genres": sorted(genres), "total": 0}
    chosen = {genre} if genre else genres
    for row in rated:
        movie = by_id[row["movie_id"]]
        if chosen.intersection(movie["genres"]):
            nodes.append(_movie(movie))
            edges.append(_edge(center, f"movie:{movie['movie_id']}", row["rating"], "account"))
    nodes.extend({"id": f"genre:{g}", "type": "genre", "label": g} for g in sorted(chosen))
    for row in rated:
        movie = by_id[row["movie_id"]]
        edges.extend(_edge(f"movie:{movie['movie_id']}", f"genre:{g}") for g in movie["genres"] if g in chosen)
    for item in result["items"]:
        movie = item["movie"]
        nodes.append({**_movie(movie), "recommended": True, "genre_score": item["genre_score"]})
        edges.extend(_edge(f"movie:{movie['movie_id']}", f"genre:{g}") for g in movie["genres"] if g in chosen)
    return {"nodes": nodes, "edges": edges, "available_genres": sorted(genres),
            "total": result["total"], "shown_candidates": len(result["items"])}


def movie_network(movie_id: int, kind: str, limit: int, engine):
    movie = get_movie(movie_id)
    if movie is None:
        return None
    result = engine.by_genre(movie_id, limit) if kind == "genre" else engine.collaborative(movie_id, limit)
    recommendations = result["items"]
    nodes = [_movie(movie)]
    edges = []
    if kind == "genre":
        genres = set(movie["genres"])
        nodes.extend({"id": f"genre:{g}", "type": "genre", "label": g} for g in sorted(genres))
        edges.extend(_edge(f"movie:{movie_id}", f"genre:{g}") for g in genres)
        for item in recommendations:
            candidate = item["movie"]
            nodes.append({**_movie(candidate), "recommended": True, "shared_genres": item["shared_genres"]})
            edges.extend(_edge(f"movie:{candidate['movie_id']}", f"genre:{g}") for g in item["shared_genres"])
    elif recommendations:
        candidate_ids = [item["movie"]["movie_id"] for item in recommendations]
        # Mostrar caminos reales de dos saltos; estos usuarios no representan todas las comunidades
        # que participaron en la puntuación del motor.
        viewers = fetch_all("""SELECT seed.user_id,count(*) AS shared FROM dataset_ratings seed
            JOIN dataset_ratings candidate USING(user_id)
            WHERE seed.movie_id=%s AND seed.rating>=4 AND candidate.movie_id=ANY(%s)
            AND candidate.rating>=4 GROUP BY seed.user_id ORDER BY shared DESC,seed.user_id LIMIT 40""",
                            (movie_id, candidate_ids))
        user_ids = [row["user_id"] for row in viewers]
        for item in recommendations:
            nodes.append({**_movie(item["movie"]), "recommended": True,
                          "affinity_cost": item["affinity_cost"]})
        if user_ids:
            nodes.extend({"id": f"dataset-user:{r['user_id']}", "type": "dataset-user",
                           "label": f"Usuario {r['user_id']}"} for r in viewers)
            rows = fetch_all("""SELECT user_id,movie_id,rating FROM dataset_ratings WHERE user_id=ANY(%s)
                AND movie_id=ANY(%s) AND rating>=4""", (user_ids, [movie_id, *candidate_ids]))
            edges.extend(_edge(f"dataset-user:{r['user_id']}", f"movie:{r['movie_id']}", r["rating"], "movielens")
                         for r in rows)
    return {"nodes": nodes, "edges": edges, "recommendations": recommendations,
            "algorithm": result["algorithm"], "total": result["total"],
            "note": "Se muestran caminos de dos saltos representativos, no todas las aristas usadas en el ranking."
            if kind == "collaborative" else "Cada camino une películas mediante un género compartido."}
