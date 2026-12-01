"""
test_pipeline.py

Unit tests for the baseline and proposed algorithms in methods.py.
Run with:  python -m unittest test_pipeline -v
"""

import random
import unittest

from cmpsc202.project2.Project_2_Team_G.src.methods import (
    INVALID,
    analyze_pipeline,
    analyze_pipeline_baseline,
    build_pipeline_baseline,
    build_pipeline_efficient,
)

ANALYZERS = [
    ("baseline", analyze_pipeline_baseline),
    ("proposed", analyze_pipeline),
]
BUILDERS = [
    ("baseline", build_pipeline_baseline),
    ("proposed", build_pipeline_efficient),
]


def assert_valid_critical_path(test, n, durations, edges, time, path):
    """A returned path must be a real path whose durations sum to `time`."""
    edge_set = set(edges)
    test.assertTrue(len(path) > 0)
    test.assertEqual(len(path), len(set(path)), "path repeats a vertex")
    for a, b in zip(path, path[1:]):
        test.assertIn((a, b), edge_set, f"({a},{b}) is not an edge")
    test.assertEqual(sum(durations[v] for v in path), time)
    # A critical path must start at a service with no dependencies.
    has_incoming = {v for (_, v) in edges}
    test.assertNotIn(path[0], has_incoming)


def random_dag(n, p, rng, max_duration=20):
    """Random DAG: edge i -> j (i < j) with probability p."""
    durations = [rng.randint(0, max_duration) for _ in range(n)]
    edges = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < p]
    return durations, edges


class TestAnalyze(unittest.TestCase):
    """Cycle detection, build time, and critical path for both algorithms."""

    def run_both(self, n, durations, edges):
        return [(name, fn(n, durations, edges)) for name, fn in ANALYZERS]

    def test_empty_graph(self):
        for name, result in self.run_both(0, [], []):
            self.assertEqual(result, (0, []), name)

    def test_single_service(self):
        for name, result in self.run_both(1, [7], []):
            self.assertEqual(result, (7, [0]), name)

    def test_chain(self):
        # 0 -> 1 -> 2 -> 3, everything is sequential
        durations, edges = [2, 3, 4, 5], [(0, 1), (1, 2), (2, 3)]
        for name, result in self.run_both(4, durations, edges):
            self.assertEqual(result, (14, [0, 1, 2, 3]), name)

    def test_no_edges_builds_in_parallel(self):
        # Independent services build at once; time is the largest duration.
        durations = [3, 9, 4]
        for name, (time, path) in self.run_both(3, durations, []):
            self.assertEqual(time, 9, name)
            self.assertEqual(path, [1], name)

    def test_diamond_picks_longer_branch(self):
        #     1 (10)
        #    /      \
        # 0 (1)      3 (1)
        #    \      /
        #     2 (2)
        durations = [1, 10, 2, 1]
        edges = [(0, 1), (0, 2), (1, 3), (2, 3)]
        for name, result in self.run_both(4, durations, edges):
            self.assertEqual(result, (12, [0, 1, 3]), name)

    def test_disconnected_components(self):
        # Component A: 0 -> 1 (total 5); component B: 2 -> 3 (total 11)
        durations = [2, 3, 5, 6]
        edges = [(0, 1), (2, 3)]
        for name, result in self.run_both(4, durations, edges):
            self.assertEqual(result, (11, [2, 3]), name)

    def test_zero_duration_services(self):
        durations = [0, 0, 0]
        edges = [(0, 1), (1, 2)]
        for name, (time, path) in self.run_both(3, durations, edges):
            self.assertEqual(time, 0, name)
            assert_valid_critical_path(self, 3, durations, edges, time, path)

    def test_ties_return_a_valid_longest_path(self):
        # Two equally long branches; either path is acceptable.
        durations = [1, 5, 5, 1]
        edges = [(0, 1), (0, 2), (1, 3), (2, 3)]
        for name, (time, path) in self.run_both(4, durations, edges):
            self.assertEqual(time, 7, name)
            assert_valid_critical_path(self, 4, durations, edges, time, path)

    def test_duplicate_edges_are_harmless(self):
        durations = [2, 3]
        edges = [(0, 1), (0, 1)]
        for name, result in self.run_both(2, durations, edges):
            self.assertEqual(result, (5, [0, 1]), name)

    def test_self_loop_is_a_cycle(self):
        for name, result in self.run_both(2, [1, 1], [(0, 0), (0, 1)]):
            self.assertEqual(result, INVALID, name)

    def test_two_cycle(self):
        for name, result in self.run_both(2, [1, 1], [(0, 1), (1, 0)]):
            self.assertEqual(result, INVALID, name)

    def test_long_cycle(self):
        edges = [(0, 1), (1, 2), (2, 3), (3, 1)]  # cycle among 1, 2, 3
        for name, result in self.run_both(4, [1, 1, 1, 1], edges):
            self.assertEqual(result, INVALID, name)

    def test_cycle_in_one_component_invalidates_everything(self):
        edges = [(0, 1), (2, 3), (3, 2)]
        for name, result in self.run_both(4, [1, 1, 1, 1], edges):
            self.assertEqual(result, INVALID, name)

    def test_fully_cyclic_graph_has_no_sources(self):
        edges = [(0, 1), (1, 2), (2, 0)]
        for name, result in self.run_both(3, [1, 1, 1], edges):
            self.assertEqual(result, INVALID, name)


class TestBonus(unittest.TestCase):
    """Best single edge to remove."""

    def run_both(self, n, durations, edges):
        return [(name, fn(n, durations, edges)) for name, fn in BUILDERS]

    def test_empty_graph(self):
        for name, result in self.run_both(0, [], []):
            self.assertEqual(result, (0, [], None), name)

    def test_no_edges_means_no_edge_to_remove(self):
        for name, (time, _, edge) in self.run_both(3, [1, 2, 3], []):
            self.assertEqual(time, 3, name)
            self.assertIsNone(edge, name)

    def test_chain_removal_splits_the_chain(self):
        # 0(4) -> 1(4) -> 2(4): removing either edge cuts 12 down to 8.
        # The first edge in input order is kept on ties.
        durations, edges = [4, 4, 4], [(0, 1), (1, 2)]
        for name, (time, _, edge) in self.run_both(3, durations, edges):
            self.assertEqual(time, 12, name)
            self.assertEqual(edge, (0, 1), name)

    def test_redundant_edge_is_not_chosen(self):
        # Critical path is 0 -> 1 -> 2 (total 12). The shortcut 0 -> 2 is not
        # on it, so removing it saves nothing, while removing (1, 2) does.
        durations = [2, 8, 2]
        edges = [(0, 1), (1, 2), (0, 2)]
        for name, (time, _, edge) in self.run_both(3, durations, edges):
            self.assertEqual(time, 12, name)
            self.assertIn(edge, [(0, 1), (1, 2)], name)

    def test_no_single_edge_helps(self):
        # Two parallel critical paths: removing one edge leaves the other.
        durations = [1, 5, 5, 1]
        edges = [(0, 1), (0, 2), (1, 3), (2, 3)]
        for name, (time, _, edge) in self.run_both(4, durations, edges):
            self.assertEqual(time, 7, name)
            self.assertIsNone(edge, name)

    def test_cycle_returns_invalid(self):
        for name, result in self.run_both(2, [1, 1], [(0, 1), (1, 0)]):
            self.assertEqual(result, INVALID, name)


class TestCrossValidation(unittest.TestCase):
    """Both algorithms must agree on many random graphs."""

    def test_random_dags_agree(self):
        rng = random.Random(12345)
        for trial in range(300):
            n = rng.randint(1, 12)
            p = rng.choice([0.1, 0.3, 0.6, 1.0])
            durations, edges = random_dag(n, p, rng)

            base = analyze_pipeline_baseline(n, durations, edges)
            fast = analyze_pipeline(n, durations, edges)
            self.assertEqual(base[0], fast[0], f"trial {trial}")
            assert_valid_critical_path(self, n, durations, edges, *base)
            assert_valid_critical_path(self, n, durations, edges, *fast)

            base_b = build_pipeline_baseline(n, durations, edges)
            fast_b = build_pipeline_efficient(n, durations, edges)
            self.assertEqual(base_b[0], fast_b[0], f"trial {trial}")
            self.assertEqual(base_b[2], fast_b[2], f"trial {trial}")

    def test_random_graphs_with_cycles_agree(self):
        rng = random.Random(777)
        for trial in range(300):
            n = rng.randint(2, 8)
            durations = [rng.randint(1, 10) for _ in range(n)]
            edges = [
                (u, v)
                for u in range(n)
                for v in range(n)
                if rng.random() < 0.2
            ]
            base = analyze_pipeline_baseline(n, durations, edges)
            fast = analyze_pipeline(n, durations, edges)
            self.assertEqual(base == INVALID, fast == INVALID, f"trial {trial}")
            if base != INVALID:
                self.assertEqual(base[0], fast[0], f"trial {trial}")

    def test_bonus_saves_the_reported_amount(self):
        rng = random.Random(2024)
        for trial in range(100):
            n = rng.randint(2, 10)
            durations, edges = random_dag(n, 0.4, rng)
            time, _, edge = build_pipeline_efficient(n, durations, edges)
            if edge is None:
                # No edge reduces the time: verify by trying all of them.
                for e in edges:
                    new_time, _ = analyze_pipeline(n, durations, edges, e)
                    self.assertEqual(new_time, time)
            else:
                new_time, _ = analyze_pipeline(n, durations, edges, edge)
                self.assertLess(new_time, time)
                # And it really is the best single removal.
                for e in edges:
                    other, _ = analyze_pipeline(n, durations, edges, e)
                    self.assertGreaterEqual(other, new_time)


class TestScale(unittest.TestCase):
    def test_large_chain_does_not_overflow_the_stack(self):
        n = 5000
        durations = [1] * n
        edges = [(i, i + 1) for i in range(n - 1)]
        time, path = analyze_pipeline(n, durations, edges)
        self.assertEqual(time, n)
        self.assertEqual(path, list(range(n)))

    def test_large_chain_with_cycle_detected_by_baseline_check(self):
        # Baseline cycle check is iterative, so a long cycle is fine.
        n = 5000
        edges = [(i, i + 1) for i in range(n - 1)] + [(n - 1, 0)]
        self.assertEqual(analyze_pipeline_baseline(n, [1] * n, edges), INVALID)


if __name__ == "__main__":
    unittest.main()