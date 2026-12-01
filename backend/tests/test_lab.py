import unittest

from app.lab import DEMO_IDS, DEMO_RATINGS, DEMO_WORDS, demo_engine, run
from app.algorithms.bellman_ford import bellman_ford
from app.lab.algorithms.graph import bfs as traced_bfs
from app.lab.algorithms.bellman_ford import bellman_ford as traced_bellman_ford
from app.lab.algorithms.greedy import greedy_top_n as traced_greedy_top_n
from app.lab.algorithms.kruskal import kruskal as traced_kruskal
from app.lab.algorithms.merge_sort import merge_sort as traced_merge_sort
from app.lab.algorithms.ufds import UFDS as TracedUFDS
from app.lab.trace import LabTrace
from app.algorithms.graph import Graph, bfs
from app.algorithms.greedy import greedy_top_n
from app.algorithms.kruskal import Edge, kruskal
from app.algorithms.merge_sort import merge_sort
from app.algorithms.ufds import UFDS
from app.keywords import KeywordIndex
from app.recommendations import RecommendationEngine


class LabTests(unittest.TestCase):
    def test_instrumented_algorithms_match_production_results(self):
        graph = Graph()
        for start, end, weight in [("s", "a", 2), ("s", "b", 5),
                                   ("a", "b", 1), ("b", "c", 1)]:
            graph.add_edge(start, end, weight)
        trace = LabTrace()
        self.assertEqual(bfs(graph, "s", 2, vertex_filter=lambda node: node != "c"),
                         traced_bfs(graph, "s", 2, vertex_filter=lambda node: node != "c", trace=trace))
        self.assertEqual(bellman_ford(graph, "s", with_predecessors=True),
                         traced_bellman_ford(graph, "s", with_predecessors=True, trace=trace))
        items = [{"movie": {"movie_id": mid, "title": str(mid)}, "score": score}
                 for mid, score in [(1, 2), (2, 1), (3, 2), (4, 0)]]
        ranked = merge_sort(items, key=lambda item: item["score"])
        self.assertEqual(ranked, traced_merge_sort(items, key=lambda item: item["score"], trace=trace))
        self.assertEqual(greedy_top_n(ranked, 2), traced_greedy_top_n(ranked, 2, trace=trace))
        edges = [Edge("a", "b", 1), Edge("b", "c", 2), Edge("a", "c", 3)]
        clean_edges, clean_groups = kruskal(["a", "b", "c"], edges, 1)
        lab_edges, lab_groups = traced_kruskal(["a", "b", "c"], edges, 1, trace=trace)
        self.assertEqual([(edge.start, edge.end, edge.weight) for edge in clean_edges],
                         [(edge.start, edge.end, edge.weight) for edge in lab_edges])
        self.assertEqual({frozenset(group) for group in clean_groups},
                         {frozenset(group) for group in lab_groups})
        clean_sets, lab_sets = UFDS(4), TracedUFDS(4, trace=trace)
        for first, second in [(0, 1), (2, 3), (1, 3), (0, 2)]:
            self.assertEqual(clean_sets.union(first, second), lab_sets.union(first, second))
        self.assertEqual(clean_sets.groups(), lab_sets.groups())
        self.assertGreater(trace.report()["captured_events"], 0)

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
        rows = [{"user_id": user, "movie_id": DEMO_IDS[name], "rating": rating}
                for name, ratings in DEMO_RATINGS.items() for user, rating in ratings.items()]
        for variant, output in ((True, constrained), (False, original)):
            clean = RecommendationEngine()
            _, groups = clean._communities(2, 1, 4, 3, users=["A", "B", "C", "D"],
                                           ratings=rows, restricted=variant)
            self.assertEqual({frozenset(group) for group in groups.values()},
                             {frozenset(group) for group in output["result"]["communities"]})

    def test_demo_results_equal_uninstrumented_algorithms(self):
        production = RecommendationEngine()
        demo, movies, rows = demo_engine()
        engine = RecommendationEngine()
        engine.__dict__.update(demo.__dict__)
        engine.keywords = KeywordIndex(records={str(DEMO_IDS[name]): words
                                         for name, words in DEMO_WORDS.items()})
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
        graph = Graph()
        graph.add_edge("a", "b", 1, True)
        trace = LabTrace(limit=2)
        self.assertEqual(bfs(graph, "a"), traced_bfs(graph, "a", trace=trace))
        self.assertEqual(trace.report()["captured_events"], 2)
        self.assertTrue(trace.report()["partial"])
        safe = LabTrace(limit=4)
        safe.record("test", "infinite", {"distance": inf})
        self.assertIsNone(safe.events[0]["payload"]["distance"])
        json.dumps(safe.report(), allow_nan=False)


if __name__ == "__main__":
    unittest.main()
