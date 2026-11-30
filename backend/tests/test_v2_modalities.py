import unittest
from unittest.mock import patch

from app.keywords import KeywordIndex
from app.algorithms.graph import Graph
from app.recommendations import RecommendationEngine


def movie(movie_id, genres):
    return {"movie_id": movie_id, "title": str(movie_id), "genres": genres,
            "average_rating": 4.0, "rating_count": 10}


class V2Tests(unittest.TestCase):
    def test_keyword_ranking_is_independent_of_genres_and_votes(self):
        index = KeywordIndex(records={
            "1": [[1, "zombie"], [2, "outbreak"]],
            "2": [[1, "zombie"], [2, "outbreak"]],
            "3": [[1, "zombie"]],
            "4": [[4, "space"]],
        })
        catalog = {i: movie(i, ["Comedy"] if i != 1 else ["Horror"]) for i in range(1, 5)}
        items, total = index.recommend(1, catalog, 10)
        self.assertEqual([item["movie"]["movie_id"] for item in items], [2, 3])
        self.assertEqual(items[0]["shared_keywords"], ["zombie", "outbreak"])
        self.assertEqual(total, 2)
        self.assertEqual(index.recommend(4, catalog, 10)[0], [])
        self.assertEqual([topic["name"] for topic in index.topics(1)], ["outbreak", "zombie"])
        selected, count = index.recommend(1, catalog, 10, keyword_id=2)
        self.assertEqual([item["movie"]["movie_id"] for item in selected], [2])
        self.assertEqual(count, 1)
        self.assertEqual(index.recommend(1, catalog, 10, keyword_id=999), ([], 0))

    def test_genre_does_not_use_imax_as_similarity(self):
        engine = RecommendationEngine()
        engine.movie_genre = Graph()
        for mid, genre in [(1, "IMAX"), (2, "IMAX"), (1, "Action"), (3, "Action")]:
            if genre != "IMAX":
                engine.movie_genre.add_edge(("movie", mid), ("genre", genre), 1, True)
        catalog = [movie(1, ["Action", "IMAX"]), movie(2, ["IMAX"]), movie(3, ["Action"])]
        with patch("app.recommendations.get_movie", return_value=catalog[0]), \
                patch("app.recommendations.all_movies", return_value=catalog):
            result = engine.by_genre(1, 10)
        self.assertEqual([item["movie"]["movie_id"] for item in result["items"]], [3])
        self.assertEqual(result["items"][0]["shared_genres"], ["Action"])
        self.assertIn("IMAX", catalog[0]["genres"])

    def test_missing_keyword_seed_has_clear_empty_response(self):
        engine = RecommendationEngine()
        engine.keywords = KeywordIndex(records={})
        with patch("app.recommendations.get_movie", return_value=movie(1, ["Horror"])), \
                patch("app.recommendations.all_movies", return_value=[movie(1, ["Horror"])]):
            response = engine.by_keyword(1)
        self.assertEqual(response["items"], [])
        self.assertIn("No hay", response["note"])

    def test_community_does_not_require_shared_genres(self):
        engine = RecommendationEngine()
        engine.user_movie.add_edge(("movie", 1), ("user", "A"), 0.5, True)
        engine.user_movie.add_edge(("movie", 2), ("user", "A"), 0.5, True)
        engine.community_by_user = {"A": 0}
        engine.members_by_community = {0: {"A"}}
        engine.genres_by_movie = {1: {"Horror"}, 2: {"Comedy"}}
        catalog = [movie(1, ["Horror"]), movie(2, ["Comedy"])]
        with patch("app.recommendations.get_movie", return_value=catalog[0]), \
                patch("app.recommendations.all_movies", return_value=catalog), \
                patch("app.recommendations.fetch_all", return_value=[
                    {"user_id": "A", "movie_id": 2, "rating": 5}]):
            result = engine.by_community(1)
        self.assertEqual([item["movie"]["movie_id"] for item in result["items"]], [2])
        self.assertEqual(result["items"][0]["shared_genres"], [])


if __name__ == "__main__":
    unittest.main()
