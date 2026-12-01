from contextlib import asynccontextmanager
from collections import OrderedDict
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from typing import Literal
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.database import connection, fetch_all, fetch_one, initialize_schema
from app.graph_views import accounts as graph_accounts, account_genres, account_network, account_recommendation_paths, movie_network, overview
from app.importer import import_movielens
from app import lab as algorithm_lab
from app.lab import layout as lab_layout
from app.movies import get_movie, search_movies
from app.recommendations import RecommendationEngine
from app.schemas import Credentials, RatingInput, Registration, TagInput
from app.security import current_user_id, csrf_token, password_hash, password_matches, validate_csrf
from app.tmdb import details as tmdb_details

engine = RecommendationEngine()
lab_runs = OrderedDict()


class LabRunInput(BaseModel):
    mode: Literal["demo", "real"] = "demo"
    recommendation_type: Literal["keyword", "genre", "community", "preparation"] = "keyword"
    seed_movie_id: int | None = None
    keyword_id: int | None = None
    limit: int = Field(default=10, ge=1, le=10)
    trace_level: Literal["summary", "detailed", "advanced"] = "detailed"
    variant: Literal["original", "restricted"] = "restricted"
    min_rating: float = Field(default=4.0, ge=0.5, le=5)
    min_common: int = Field(default=2, ge=1, le=10)
    min_internal: int = Field(default=3, ge=1, le=20)
    target: int = Field(default=1, ge=1, le=4)


class LabLayoutNode(BaseModel):
    id: str
    label: str
    type: str = ""
    source: bool = False
    level: int | None = None
    x: float | None = None
    y: float | None = None


class LabLayoutEdge(BaseModel):
    source: str
    target: str
    label: str | None = None


class LabLayoutGraph(BaseModel):
    key: str
    engine: Literal["dot", "neato", "fdp", "sfdp"] = "neato"
    rankdir: Literal["LR", "TB"] | None = None
    directed: bool = False
    detail: bool = False
    detail_label: str | None = None
    height: float | None = None
    nodes: list[LabLayoutNode] = Field(default_factory=list, max_length=16)
    edges: list[LabLayoutEdge] = Field(default_factory=list, max_length=80)


class LabLayoutInput(BaseModel):
    graphs: list[LabLayoutGraph] = Field(default_factory=list, max_length=12)


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_schema()
    imported = import_movielens()
    if imported.get("skipped"):
        print("MovieLens ya importado; se omite la carga CSV.")
    else:
        print(f"MovieLens importado: {imported}")
    engine.precompute(settings.min_common_movies, settings.target_communities,
                      settings.min_recommendation_rating, settings.min_internal_common,
                      settings.min_shared_genres)
    print(f"Grafos listos; {len(set(engine.community_by_user.values()))} comunidades globales.")
    yield


app = FastAPI(title="BuscaPeli API", version="2.0.0", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, session_cookie="JSESSIONID",
                   same_site="lax", https_only=settings.cookie_secure, max_age=60 * 60 * 24 * 14)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_credentials=True, allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                   allow_headers=["Content-Type", "X-XSRF-TOKEN"])


@app.get("/api/v1/health")
def health():
    counts = fetch_one("SELECT (SELECT count(*) FROM movies) AS movies, (SELECT count(*) FROM dataset_ratings) AS ratings")
    return {"status": "ok", **counts}


@app.get("/api/v1/auth/csrf")
def get_csrf(request: Request):
    return {"token": csrf_token(request)}


@app.post("/api/v1/auth/register")
def register(body: Registration, request: Request, _: None = Depends(validate_csrf)):
    user_id = uuid4()
    try:
        with connection() as conn:
            conn.execute("INSERT INTO app_users(user_id,email,display_name,password_hash) VALUES (%s,%s,%s,%s)",
                         (user_id, body.email, body.name, password_hash(body.password)))
    except Exception as error:
        if getattr(error, "sqlstate", None) == "23505":
            raise HTTPException(status_code=409, detail="Ese correo ya está registrado") from error
        raise
    csrf = request.session.get("csrf_token")
    request.session.clear()
    request.session.update({"user_id": str(user_id), "display_name": body.name})
    if csrf:
        request.session["csrf_token"] = csrf
    return {"id": str(user_id), "email": body.email, "name": body.name}


@app.post("/api/v1/auth/login")
def login(body: Credentials, request: Request, _: None = Depends(validate_csrf)):
    user = fetch_one("SELECT user_id,email,display_name,password_hash FROM app_users WHERE email=%s", (body.email,))
    if not user or not password_matches(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    csrf = request.session.get("csrf_token")
    request.session.clear()
    request.session.update({"user_id": str(user["user_id"]), "display_name": user["display_name"]})
    if csrf:
        request.session["csrf_token"] = csrf
    return {"id": str(user["user_id"]), "email": user["email"], "name": user["display_name"]}


@app.post("/api/v1/auth/logout")
def logout(request: Request, _: None = Depends(validate_csrf)):
    csrf = request.session.get("csrf_token")
    request.session.clear()
    if csrf:
        request.session["csrf_token"] = csrf
    return {"status": "ok"}


@app.get("/api/v1/auth/me")
def session_info(request: Request):
    user_id = request.session.get("user_id")
    if not user_id:
        return {"authenticated": False}
    user = fetch_one("SELECT email,display_name FROM app_users WHERE user_id=%s", (UUID(user_id),))
    if not user:
        request.session.clear()
        return {"authenticated": False}
    return {"authenticated": True, "id": user_id, "name": user["display_name"], "email": user["email"]}


@app.get("/api/v1/movies")
def movies(search: str | None = None, genre: str | None = None, sort: str = "title",
           page: int = Query(1, ge=1), pageSize: int = Query(20, ge=1, le=100),
           minRatings: int = Query(1, ge=1), year: int | None = None):
    if sort not in {"title", "popular", "top_rated"}:
        raise HTTPException(status_code=400, detail="sort inválido")
    return search_movies(search, genre, sort, page, pageSize, minRatings, year)


@app.get("/api/v1/movies/popular")
def popular(limit: int = Query(20, ge=1, le=100)):
    return search_movies(sort="popular", page_size=limit)


@app.get("/api/v1/movies/top-rated")
def top_rated(limit: int = Query(20, ge=1, le=100), minRatings: int = Query(20, ge=1)):
    return search_movies(sort="top_rated", page_size=limit, min_ratings=minRatings)


@app.get("/api/v1/movies/{movie_id}/details")
def movie_details(movie_id: int):
    movie = get_movie(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return tmdb_details(movie)


@app.get("/api/v1/movies/{movie_id}/poster")
def movie_poster(movie_id: int):
    movie = get_movie(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    if movie["tmdb_id"] is None:
        raise HTTPException(status_code=404, detail="La película no tiene tmdbId asociado")
    data = tmdb_details(movie)
    return {"movie_id": movie_id, "tmdb_id": movie["tmdb_id"], "poster_url": data.get("poster_url", "")}


@app.get("/api/v1/movies/{movie_id}")
def movie_by_id(movie_id: int):
    movie = get_movie(movie_id)
    if not movie:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return movie


@app.get("/api/v1/recommendations/movies/{movie_id}/by-genre")
def recommendations_by_genre(movie_id: int, limit: int = Query(12, ge=0, le=100)):
    result = engine.by_genre(movie_id, limit)
    if result is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return result


@app.get("/api/v1/recommendations/movies/{movie_id}/by-keyword")
def recommendations_by_keyword(movie_id: int, limit: int = Query(10, ge=0, le=100),
                               keywordId: int | None = None):
    result = engine.by_keyword(movie_id, limit, keywordId)
    if result is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return result


@app.get("/api/v1/recommendations/movies/{movie_id}/by-community")
def recommendations_by_community(movie_id: int, limit: int = Query(10, ge=0, le=100),
                                  minRating: float = Query(4.0, ge=0.5, le=5)):
    result = engine.by_community(movie_id, limit, minRating)
    if result is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return result


@app.get("/api/v1/recommendations/movies/{movie_id}")
def recommendations(movie_id: int, limit: int = Query(12, ge=0, le=100), minRating: float = Query(4.0, ge=0.5, le=5)):
    result = engine.collaborative(movie_id, limit, minRating)
    if result is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return result


@app.get("/api/v1/recommendations/me")
def my_recommendations(limit: int = Query(20, ge=0, le=100), user_id: UUID = Depends(current_user_id)):
    return engine.personalized(user_id, limit)


@app.get("/api/v1/recommendations/me/by-genre")
def my_genre_recommendations(limit: int = Query(20, ge=0, le=100), genre: str | None = None,
                             user_id: UUID = Depends(current_user_id)):
    return engine.personalized_by_genre(user_id, limit, genre)


@app.get("/api/v1/lab/configuration")
def lab_configuration():
    return algorithm_lab.configuration(engine)


@app.get("/api/v1/lab/statistics")
def lab_statistics():
    return algorithm_lab.statistics(engine)


@app.get("/api/v1/lab/examples")
def lab_examples():
    return [{"movie_id": movie_id, "title": name,
             "synthetic": True} for name, movie_id in algorithm_lab.DEMO_IDS.items()]


@app.get("/api/v1/lab/graph")
def lab_graph(kind: Literal["user-movie", "user-user", "movie-genre", "movie-keyword"],
              mode: Literal["demo", "real"] = "demo", movie_id: int | None = None):
    if mode == "demo":
        lab, movies, rows = algorithm_lab.demo_engine()
        if movie_id is not None and movie_id not in movies:
            raise HTTPException(status_code=404, detail="Película de demostración no encontrada")
        return algorithm_lab.graph_data(lab, kind, mode, movie_id, movies, rows)
    if movie_id is not None and get_movie(movie_id) is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return algorithm_lab.graph_data(engine, kind, mode, movie_id)


@app.post("/api/v1/lab/run")
def lab_run(payload: LabRunInput, request: Request):
    validate_csrf(request)
    if payload.mode == "real" and payload.recommendation_type == "preparation" and payload.variant != "restricted":
        raise HTTPException(status_code=400, detail="La comparación original solo está habilitada en demostración")
    try:
        output = algorithm_lab.run(
            engine, payload.mode, payload.recommendation_type, payload.seed_movie_id,
            payload.limit, payload.keyword_id, payload.trace_level, payload.variant,
            payload.min_rating, payload.min_common, payload.min_internal, payload.target)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    run_id = str(uuid4())
    output["run_id"] = run_id
    lab_runs[run_id] = output
    while len(lab_runs) > 8:
        lab_runs.popitem(last=False)
    return output


@app.post("/api/v1/lab/layout")
def lab_layout_run(payload: LabLayoutInput, request: Request):
    validate_csrf(request)
    layouts = {}
    for item in payload.graphs:
        layouts[item.key] = lab_layout.build_svg(item.model_dump())
    return {"layouts": layouts}


@app.get("/api/v1/lab/runs/{run_id}")
def lab_saved_run(run_id: UUID):
    result = lab_runs.get(str(run_id))
    if result is None:
        raise HTTPException(status_code=404, detail="Ejecución no disponible en este proceso")
    return result


@app.get("/api/v1/lab/runs/{run_id}/events")
def lab_run_events(run_id: UUID, offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)):
    result = lab_runs.get(str(run_id))
    if result is None:
        raise HTTPException(status_code=404, detail="Ejecución no disponible en este proceso")
    events = result["trace"]["events"]
    return {"items": events[offset:offset + limit], "captured": len(events),
            "total_operations": result["trace"]["total_operations"],
            "partial": result["trace"]["partial"]}


@app.get("/api/v1/graphs/overview")
def graph_overview(type: str = Query("user-movie", pattern="^(user-movie|movie-genre)$")):
    return overview(type)


@app.get("/api/v1/graphs/accounts")
def list_graph_accounts(search: str = Query("", max_length=120), page: int = Query(1, ge=1),
                        pageSize: int = Query(20, ge=1, le=100)):
    return graph_accounts(search, page, pageSize)


@app.get("/api/v1/graphs/accounts/{user_id}/network")
def graph_account_network(user_id: UUID, limit: int = Query(50, ge=1, le=150),
                          minRating: float = Query(4, ge=0.5, le=5)):
    result = account_network(user_id, limit, minRating)
    if result is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return result


@app.get("/api/v1/graphs/accounts/{user_id}/recommendation-paths")
def graph_account_recommendations(user_id: UUID, limit: int = Query(8, ge=1, le=20)):
    result = account_recommendation_paths(user_id, limit, engine)
    if result is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return result


@app.get("/api/v1/graphs/accounts/{user_id}/genres")
def graph_account_genres(user_id: UUID, genre: str | None = None, limit: int = Query(20, ge=0, le=100)):
    result = account_genres(user_id, limit, engine, genre)
    if result is None:
        raise HTTPException(status_code=404, detail="Cuenta no encontrada")
    return result


@app.get("/api/v1/graphs/movies/{movie_id}/network")
def graph_movie_network(movie_id: int, type: str = Query("collaborative", pattern="^(collaborative|genre)$"),
                        limit: int = Query(12, ge=0, le=30)):
    result = movie_network(movie_id, type, limit, engine)
    if result is None:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return result


def _user_movie_rows(table: str, user_id: UUID, extra_rating=False):
    if table not in {"user_ratings", "favorites", "watchlist"}:
        raise ValueError("Tabla de lista no permitida")
    source = "user_ratings ur" if table == "user_ratings" else f"{table} f"
    owner = "ur.user_id" if table == "user_ratings" else "f.user_id"
    sort_time = "ur.updated_at" if table == "user_ratings" else "f.created_at"
    rating_col = ",ur.rating AS user_rating" if table == "user_ratings" else ""
    group_rating = ",ur.rating" if table == "user_ratings" else ""
    sql = f"""
        SELECT m.movie_id,m.title,m.tmdb_id,m.imdb_id{rating_col},COALESCE(AVG(dr.rating),0) AS average_rating,
               COUNT(DISTINCT dr.user_id) AS rating_count,COALESCE(array_agg(DISTINCT g.genre)
               FILTER (WHERE g.genre IS NOT NULL),'{{}}') AS genres
        FROM {source} JOIN movies m USING(movie_id)
        LEFT JOIN dataset_ratings dr ON dr.movie_id=m.movie_id LEFT JOIN movie_genres g ON g.movie_id=m.movie_id
        WHERE {owner}=%s GROUP BY m.movie_id,m.title,m.tmdb_id,m.imdb_id{group_rating}
        ORDER BY max({sort_time}) DESC
    """
    from app.movies import movie_row
    return [movie_row(row) for row in fetch_all(sql, (user_id,))]


@app.get("/api/v1/me/ratings")
def get_ratings(user_id: UUID = Depends(current_user_id)):
    return _user_movie_rows("user_ratings", user_id, True)


@app.put("/api/v1/me/ratings")
def set_rating(body: RatingInput, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        exists = conn.execute("SELECT 1 FROM movies WHERE movie_id=%s", (body.movie_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Película inexistente")
        conn.execute("""INSERT INTO user_ratings(user_id,movie_id,rating) VALUES (%s,%s,%s)
                      ON CONFLICT(user_id,movie_id) DO UPDATE SET rating=EXCLUDED.rating,updated_at=now()""",
                     (user_id, body.movie_id, body.rating))
    return {"movie_id": body.movie_id, "rating": body.rating}


@app.delete("/api/v1/me/ratings/{movie_id}")
def delete_rating(movie_id: int, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("DELETE FROM user_ratings WHERE user_id=%s AND movie_id=%s", (user_id, movie_id))
    return {"movie_id": movie_id, "deleted": True}


@app.get("/api/v1/me/favorites")
def favorites(user_id: UUID = Depends(current_user_id)):
    return _user_movie_rows("favorites", user_id)


@app.post("/api/v1/me/favorites/{movie_id}")
def add_favorite(movie_id: int, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("INSERT INTO favorites(user_id,movie_id) SELECT %s,movie_id FROM movies WHERE movie_id=%s ON CONFLICT DO NOTHING", (user_id, movie_id))
    return {"movie_id": movie_id, "saved": True}


@app.delete("/api/v1/me/favorites/{movie_id}")
def delete_favorite(movie_id: int, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("DELETE FROM favorites WHERE user_id=%s AND movie_id=%s", (user_id, movie_id))
    return {"movie_id": movie_id, "saved": False}


@app.get("/api/v1/me/watchlist")
def watchlist(user_id: UUID = Depends(current_user_id)):
    return _user_movie_rows("watchlist", user_id)


@app.post("/api/v1/me/watchlist/{movie_id}")
def add_watchlist(movie_id: int, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("INSERT INTO watchlist(user_id,movie_id) SELECT %s,movie_id FROM movies WHERE movie_id=%s ON CONFLICT DO NOTHING", (user_id, movie_id))
    return {"movie_id": movie_id, "saved": True}


@app.delete("/api/v1/me/watchlist/{movie_id}")
def delete_watchlist(movie_id: int, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("DELETE FROM watchlist WHERE user_id=%s AND movie_id=%s", (user_id, movie_id))
    return {"movie_id": movie_id, "saved": False}


@app.get("/api/v1/me/tags")
def get_tags(user_id: UUID = Depends(current_user_id)):
    return fetch_all("SELECT movie_id,tag FROM user_tags WHERE user_id=%s ORDER BY created_at DESC", (user_id,))


@app.post("/api/v1/me/tags/{movie_id}")
def add_tag(movie_id: int, body: TagInput, user_id: UUID = Depends(current_user_id), _: None = Depends(validate_csrf)):
    with connection() as conn:
        conn.execute("INSERT INTO user_tags(user_id,movie_id,tag) SELECT %s,movie_id,%s FROM movies WHERE movie_id=%s ON CONFLICT DO NOTHING",
                     (user_id, body.tag, movie_id))
    return {"movie_id": movie_id, "tag": body.tag}
