import unittest
from unittest.mock import patch
from uuid import uuid4

from app.algorithms.graph import Graph
from app.recommendations import RecommendationEngine


class GenreRecommendationTests(unittest.TestCase):
    def test_combines_all_liked_movies_and_excludes_every_rated_movie(self):
        engine = RecommendationEngine()
        engine.movie_genre = Graph()
        movies = [
            {"movie_id": 1, "title": "Primera", "genres": ["Comedy"], "average_rating": 4.0},
            {"movie_id": 2, "title": "Segunda", "genres": ["Drama"], "average_rating": 4.0},
            {"movie_id": 3, "title": "Comedia", "genres": ["Comedy"], "average_rating": 3.8},
            {"movie_id": 4, "title": "Drama", "genres": ["Drama"], "average_rating": 4.2},
            {"movie_id": 5, "title": "Vista", "genres": ["Comedy", "Drama"], "average_rating": 5.0},
        ]
        for movie in movies:
            for genre in movie["genres"]:
                engine.movie_genre.add_edge(("movie", movie["movie_id"]), ("genre", genre), 1, True)
        ratings = [{"movie_id": 1, "rating": 5}, {"movie_id": 2, "rating": 4},
                   {"movie_id": 5, "rating": 2}]
        with patch("app.recommendations.fetch_all", return_value=ratings), \
                patch("app.recommendations.all_movies", return_value=movies):
            result = engine.personalized_by_genre(uuid4())
            self.assertEqual(result["available_genres"], ["Comedy", "Drama"])
            self.assertEqual({item["movie"]["movie_id"] for item in result["items"]}, {3, 4})
            self.assertEqual(result["items"][0]["movie"]["movie_id"], 3)
            filtered = engine.personalized_by_genre(uuid4(), genre="Drama")
            self.assertEqual([item["movie"]["movie_id"] for item in filtered["items"]], [4])


if __name__ == "__main__":
    unittest.main()
