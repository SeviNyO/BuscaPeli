import unittest
from unittest.mock import patch
from uuid import uuid4

from app.algorithms.bellman_ford import bellman_ford, shortest_path
from app.algorithms.graph import Graph, bfs
from app.graph_views import account_recommendation_paths
from app.recommendations import RecommendationEngine


class RecommendationPathTests(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()
        for movie, user, rating in [(1, 1, 5), (2, 1, 5), (2, 2, 5),
                                    (3, 2, 5), (1, 2, 3)]:
            self.graph.add_edge(("movie", movie), ("user", user), 5.5 - rating, True)

    def test_bfs_finds_candidate_in_two_hops_but_bellman_ford_uses_cheaper_four_hops(self):
        start, end = ("movie", 1), ("movie", 3)
        distances, _ = bfs(self.graph, start, 2, lambda weight: weight <= 2.5)
        self.assertEqual(distances[end], 2)
        costs, parents = bellman_ford(self.graph, start, set(distances),
                                      lambda weight: weight <= 2.5, with_predecessors=True)
        self.assertEqual(costs[end], 2)
        self.assertEqual(shortest_path(parents, start, end),
                         [("movie", 1), ("user", 1), ("movie", 2), ("user", 2), ("movie", 3)])
        self.assertEqual(shortest_path(parents, start, ("movie", 999)), [])

    def test_account_graph_contains_real_rating_for_every_step_and_recommended_movie(self):
        account_id = uuid4()
        movies = [{"movie_id": movie_id, "title": f"Película {movie_id}", "genres": []}
                  for movie_id in (1, 2, 3)]
        path = [("movie", 1), ("user", 1), ("movie", 2), ("user", 2), ("movie", 3)]

        class Engine:
            min_rating = 4
            user_movie = self.graph

            def personalized(self, user_id, limit):
                return {"items": [{"movie": movies[2], "affinity_cost": 2.0,
                                   "recommended_by_users": 2, "seed_movie_id": 1,
                                   "affinity_path": path}]}

        with patch("app.graph_views._account", return_value={"display_name": "Cuenta"}), \
                patch("app.graph_views.fetch_all", return_value=[{"movie_id": 1, "rating": 5}]), \
                patch("app.graph_views.all_movies", return_value=movies):
            result = account_recommendation_paths(account_id, 5, Engine())
        selected = result["recommendations"][0]
        self.assertEqual(selected["path"][0], f"account:{account_id}")
        self.assertEqual(selected["path"][-1], "movie:3")
        self.assertEqual([node["label"] for node in result["nodes"] if node["type"] == "dataset-user"],
                         ["Usuario 1", "Usuario 2"])
        self.assertTrue(any(node.get("recommended") for node in result["nodes"] if node["id"] == "movie:3"))
        for left, right in zip(selected["path"], selected["path"][1:]):
            edge = next(edge for edge in result["edges"] if {edge["source"], edge["target"]} == {left, right})
            if edge["origin"] == "movielens":
                self.assertEqual(edge["rating"] + edge["cost"], 5.5)
        self.assertEqual(sum(edge["cost"] for edge in result["edges"] if "cost" in edge), 2.0)

    def test_personalized_excludes_movies_already_rated_even_if_disliked(self):
        engine = RecommendationEngine()

        def rows(sql, params):
            if "rating >=" in sql:
                return [{"movie_id": 1}]
            return [{"movie_id": 1}, {"movie_id": 3}]

        with patch("app.recommendations.fetch_all", side_effect=rows), \
                patch.object(engine, "collaborative", return_value={"items": [
                    {"movie": {"movie_id": 2, "title": "Nueva"}, "affinity_cost": 2,
                     "recommended_by_users": 1, "affinity_path": []},
                    {"movie": {"movie_id": 3, "title": "Ya vista"}, "affinity_cost": 1,
                     "recommended_by_users": 1, "affinity_path": []},
                ]}):
            result = engine.personalized(uuid4(), 5)
        self.assertEqual([item["movie"]["movie_id"] for item in result["items"]], [2])
        self.assertEqual(result["items"][0]["seed_movie_id"], 1)


if __name__ == "__main__":
    unittest.main()
