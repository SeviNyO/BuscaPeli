import unittest
from unittest.mock import patch

from app.algorithms.graph import Graph
from app.recommendations import RecommendationEngine


MOVIE_GENRES = {
    "Toy Story": {"g1", "g2", "g3", "g4", "g5"},
    "Shrek": {"g1", "g2", "g3", "g4", "g5"},
    "Cars": {"g1", "g2", "g3"},
    "Monsters Inc.": {"g1", "g2", "g3", "g4", "g5"},
    "Matrix": {"m1", "m2", "m3", "m4", "m5"},
    "Batman": {"b1", "b2", "b3", "b4", "b5"},
    "Avengers": {"g1", "a1"},
    "Interstellar": {"g1", "i1"},
    "Sin Fans": {"z1"},
}

RATINGS = [
    ("A", "Toy Story", 5), ("C", "Toy Story", 4), ("D", "Toy Story", 2),
    ("A", "Shrek", 5), ("B", "Shrek", 5), ("C", "Shrek", 2),
    ("A", "Cars", 4), ("B", "Cars", 5), ("D", "Cars", 2),
    ("A", "Monsters Inc.", 5), ("B", "Monsters Inc.", 4),
    ("A", "Matrix", 2), ("B", "Matrix", 4), ("C", "Matrix", 5), ("D", "Matrix", 5),
    ("B", "Batman", 3), ("C", "Batman", 5), ("D", "Batman", 4),
    ("A", "Avengers", 3), ("B", "Avengers", 4), ("C", "Avengers", 5), ("D", "Avengers", 5),
    ("C", "Interstellar", 5), ("D", "Interstellar", 5),
]

PEER_RATINGS = [
    {"user_id": "A", "movie_id": "Shrek", "rating": 5},
    {"user_id": "B", "movie_id": "Shrek", "rating": 5},
    {"user_id": "A", "movie_id": "Cars", "rating": 4},
    {"user_id": "B", "movie_id": "Cars", "rating": 5},
    {"user_id": "A", "movie_id": "Monsters Inc.", "rating": 5},
    {"user_id": "B", "movie_id": "Monsters Inc.", "rating": 4},
]


class HybridRecommendationTests(unittest.TestCase):
    def setUp(self):
        self.engine = RecommendationEngine()
        self.engine.min_rating = 4.0
        self.engine.min_shared_genres = 2
        self.engine.community_by_user = {"A": 0, "B": 0, "C": 1, "D": 1}
        self.engine.members_by_community = {0: {"A", "B"}, 1: {"C", "D"}}
        self.engine.genres_by_movie = {movie: set(genres) for movie, genres in MOVIE_GENRES.items()}
        self.movies = [
            {"movie_id": movie, "title": movie, "genres": sorted(genres),
             "average_rating": 4.0, "rating_count": 1}
            for movie, genres in MOVIE_GENRES.items()
        ]
        self.engine.user_movie = Graph()
        for user, movie, rating in RATINGS:
            self.engine.user_movie.add_edge(("movie", movie), ("user", user), 5.5 - rating, True)
        self.engine.movie_genre = Graph()
        for movie, genres in MOVIE_GENRES.items():
            for genre in genres:
                self.engine.movie_genre.add_edge(("movie", movie), ("genre", genre), 1, True)

    def _fake_get_movie(self, movie_id):
        return next((movie for movie in self.movies if movie["movie_id"] == movie_id), None)

    def _run(self, limit):
        with patch("app.recommendations.get_movie", side_effect=self._fake_get_movie), \
                patch("app.recommendations.all_movies", return_value=self.movies), \
                patch("app.recommendations.fetch_all", return_value=PEER_RATINGS):
            return self.engine.collaborative("Toy Story", limit=limit)

    def test_integral_flow_matches_expected_example(self):
        result = self._run(limit=3)
        titles = [item["movie"]["title"] for item in result["items"]]
        self.assertEqual(titles, ["Monsters Inc.", "Shrek", "Cars"])
        self.assertEqual([item["affinity_cost"] for item in result["items"]], [1.0, 1.0, 2.0])
        self.assertEqual([item["recommended_by_users"] for item in result["items"]], [2, 2, 2])
        self.assertEqual([item["shared_genres"] for item in result["items"]],
                         [["g1", "g2", "g3", "g4", "g5"],
                          ["g1", "g2", "g3", "g4", "g5"],
                          ["g1", "g2", "g3"]])
        self.assertEqual(result["community_id"], 0)
        self.assertEqual(result["communities_used"], 1)
        self.assertEqual(result["stats"]["seed_users"], 2)
        self.assertEqual(result["stats"]["communities_reached"], 2)
        self.assertEqual(result["stats"]["community_size"], 2)
        self.assertEqual(result["stats"]["selected_fans"], 1)
        self.assertEqual(result["stats"]["collaborative_candidates"], 3)
        self.assertEqual(result["stats"]["final_candidates"], 3)
        self.assertEqual(result["stats"]["bellman_vertices"], 6)
        self.assertEqual(result["stats"]["bellman_edges"], 14)
        monsters = result["items"][0]
        self.assertEqual(monsters["affinity_path"],
                         [("movie", "Toy Story"), ("user", "A"), ("movie", "Monsters Inc.")])

    def test_greedy_returns_first_two(self):
        result = self._run(limit=2)
        self.assertEqual([item["movie"]["title"] for item in result["items"]],
                         ["Monsters Inc.", "Shrek"])

    def test_peer_without_seed_rating_participates_in_paths(self):
        # B no calificó Toy Story, pero sí Shrek/Cars/Monsters; entra al subgrafo
        # mediante la comunidad dominante y puede aportar caminos y votos.
        result = self._run(limit=3)
        self.assertEqual(result["stats"]["community_size"], 2)
        cars = next(item for item in result["items"] if item["movie"]["title"] == "Cars")
        self.assertEqual(cars["affinity_cost"], 2.0)
        self.assertEqual(cars["recommended_by_users"], 2)

    def test_adaptive_min_shared_genres(self):
        engine = RecommendationEngine()
        engine.min_shared_genres = 2
        engine.genres_by_movie = {"Solo": {"g1"}, "Uno": {"g1"}, "Dos": {"g2"}}
        engine.movie_genre = Graph()
        for movie, genres in engine.genres_by_movie.items():
            for genre in genres:
                engine.movie_genre.add_edge(("movie", movie), ("genre", genre), 1, True)
        final, genre_candidates, shared, minimum = engine._filter_genre_candidates(
            "Solo", {"g1"}, {"Uno", "Dos"})
        self.assertEqual(minimum, 1)
        self.assertEqual(final, {"Uno"})
        self.assertEqual(genre_candidates, {"Uno"})
        self.assertEqual(shared, {"Uno": {"g1"}})

        final, genre_candidates, shared, minimum = engine._filter_genre_candidates(
            "SinGenero", set(), {"Uno"})
        self.assertEqual(minimum, 0)
        self.assertEqual(final, {"Uno"})
        self.assertEqual(genre_candidates, set())
        self.assertEqual(shared, {"Uno": set()})

    def test_rejects_candidate_below_shared_genre_minimum(self):
        engine = RecommendationEngine()
        engine.min_shared_genres = 2
        engine.genres_by_movie = {"Seed": {"g1", "g2"}, "Candidata": {"g1"}}
        engine.movie_genre = Graph()
        for movie, genres in engine.genres_by_movie.items():
            for genre in genres:
                engine.movie_genre.add_edge(("movie", movie), ("genre", genre), 1, True)
        final, _, _, minimum = engine._filter_genre_candidates(
            "Seed", {"g1", "g2"}, {"Candidata"})
        self.assertEqual(minimum, 2)
        self.assertEqual(final, set())

    def test_dominant_community_uses_support_then_community_id(self):
        engine = RecommendationEngine()
        engine.user_movie = Graph()
        engine.user_movie.add_edge(("movie", "Toy Story"), ("user", "A"), 0.5, True)
        engine.user_movie.add_edge(("movie", "Toy Story"), ("user", "C"), 0.5, True)
        engine.community_by_user = {"A": 0, "C": 1}
        engine.members_by_community = {0: {"A"}, 1: {"C"}}
        self.assertEqual(engine._select_dominant_community({"A", "C"}, "Toy Story"), 0)

        engine.user_movie.add_edge(("movie", "Toy Story"), ("user", "D"), 1.5, True)
        engine.community_by_user["D"] = 1
        engine.members_by_community[1].add("D")
        # Comunidad 0: A=5 (5). Comunidad 1: C=5 + D=4 (9).
        self.assertEqual(engine._select_dominant_community({"A", "C", "D"}, "Toy Story"), 1)

    def test_internal_similarity_rejects_incompatible_groups(self):
        common = {("A", "B"): 5, ("C", "D"): 4, ("A", "C"): 1}
        self.assertTrue(RecommendationEngine._can_merge({"A", "B"}, {"C", "D"}, common, 3) is False)
        self.assertTrue(RecommendationEngine._can_merge({"A"}, {"B"}, common, 3) is True)

    def test_constrained_kruskal_builds_expected_communities(self):
        ratings = [
            ("A", "Toy Story", 5), ("C", "Toy Story", 4), ("D", "Toy Story", 2),
            ("A", "Shrek", 5), ("B", "Shrek", 5), ("C", "Shrek", 2),
            ("A", "Cars", 4), ("B", "Cars", 5), ("D", "Cars", 2),
            ("A", "Monsters Inc.", 5), ("B", "Monsters Inc.", 4),
            ("A", "Matrix", 2), ("B", "Matrix", 4), ("C", "Matrix", 5), ("D", "Matrix", 5),
            ("B", "Batman", 3), ("C", "Batman", 5), ("D", "Batman", 4),
            ("A", "Avengers", 3), ("B", "Avengers", 4), ("C", "Avengers", 5), ("D", "Avengers", 5),
            ("C", "Interstellar", 5), ("D", "Interstellar", 5),
        ]

        def fake_rows(sql, params=()):
            if "FROM dataset_users" in sql:
                return [{"user_id": user} for user in ("A", "B", "C", "D")]
            return [{"user_id": user, "movie_id": movie}
                    for user, movie, rating in ratings if rating >= params[0]]

        engine = RecommendationEngine()
        with patch("app.recommendations.fetch_all", side_effect=fake_rows):
            communities, members = engine._communities(
                min_common=2, target_communities=1, min_rating=4.0,
                min_internal_common=3)
        self.assertEqual({frozenset(group) for group in members.values()},
                         {frozenset({"A", "B"}), frozenset({"C", "D"})})
        self.assertEqual(communities["A"], communities["B"])
        self.assertEqual(communities["C"], communities["D"])
        self.assertNotEqual(communities["A"], communities["C"])
        self.assertEqual(engine.accepted_similarity_edges, 2)
        self.assertGreater(engine.rejected_internal_edges, 0)

    def test_no_fans_returns_informative_empty_result(self):
        result = self._run_for_movie("Sin Fans")
        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 0)
        self.assertIn("note", result)

    def _run_for_movie(self, movie_id):
        with patch("app.recommendations.get_movie", side_effect=self._fake_get_movie), \
                patch("app.recommendations.all_movies", return_value=self.movies), \
                patch("app.recommendations.fetch_all", return_value=PEER_RATINGS):
            return self.engine.collaborative(movie_id, limit=3)


if __name__ == "__main__":
    unittest.main()
