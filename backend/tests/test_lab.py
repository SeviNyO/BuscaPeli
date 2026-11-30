import unittest

from app.lab import DEMO_IDS, demo_engine, run
from app.lab_trace import LabTrace
from app.recommendations import RecommendationEngine


class LabTests(unittest.TestCase):
    def test_demo_kruskal_preserves_restricted_communities(self):
        engine = RecommendationEngine()
        constrained = run(engine, "demo", "preparation", target=1, variant="restricted")
        original = run(engine, "demo", "preparation", target=1, variant="original")
        self.assertEqual({frozenset(group) for group in constrained["result"]["communities"]},
                         {frozenset({"A", "B"}), frozenset({"C", "D"})})
        self.assertEqual(len(original["result"]["communities"]), 1)
        self.assertTrue(any(event["type"] == "similarity_rejected"
                            for event in constrained["trace"]["events"]))
        self.assertTrue(any(event["type"] == "union"
                            for event in constrained["trace"]["events"]))

    def test_demo_results_equal_uninstrumented_algorithms(self):
        production = RecommendationEngine()
        engine, movies, rows = demo_engine()
        for kind, seed in (("keyword", "World War Z"), ("genre", "Toy Story"),
                           ("community", "Toy Story")):
            movie_id = DEMO_IDS[seed]
            if kind == "community":
                expected = engine.by_community(movie_id, 3, seed=movies[movie_id],
                    movies=movies, peer_ratings=rows)
            elif kind == "genre":
                expected = engine.by_genre(movie_id, 3, seed=movies[movie_id], movies=movies)
            else:
                expected = engine.by_keyword(movie_id, 3, seed=movies[movie_id], movies=movies)
            observed = run(production, "demo", kind, movie_id, 3)
            self.assertEqual(observed["result"], expected)
            self.assertEqual(observed["trace"]["partial"], False)
            self.assertGreater(len(observed["trace"]["events"]), 0)
            self.assertLessEqual(observed["graph"]["visible_vertices"], 10)
        self.assertEqual([item["movie"]["title"] for item in
                          run(production, "demo", "community", DEMO_IDS["Toy Story"], 2)["result"]["items"]],
                         ["Monsters Inc.", "Shrek"])

    def test_trace_is_bounded_and_json_safe(self):
        import json
        from math import inf
        from app.algorithms.graph import Graph, bfs
        graph = Graph()
        graph.add_edge("a", "b", 1, True)
        trace = LabTrace(limit=2)
        self.assertEqual(bfs(graph, "a")[0], bfs(graph, "a", trace=trace)[0])
        self.assertEqual(trace.report()["captured_events"], 2)
        self.assertTrue(trace.report()["partial"])
        safe = LabTrace(limit=4)
        safe.record("test", "infinite", {"distance": inf})
        self.assertIsNone(safe.events[0]["payload"]["distance"])
        json.dumps(safe.report(), allow_nan=False)


if __name__ == "__main__":
    unittest.main()
