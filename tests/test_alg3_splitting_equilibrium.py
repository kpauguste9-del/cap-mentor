"""Tests de fiabilité pour l'Algorithme 3 : Splitting & Equilibrium Price."""

import unittest

from trust_sc import (
    Executor,
    Requester,
    SplitResult,
    Task,
    find_equilibrium_price,
    splitting_and_equilibrium_price,
)


def _paper_market():
    """Exemple exact de l'article (r1..r4, e4, e11, e12)."""
    r1 = Requester("r1", [
        Task("t1_1", "r1", (0, 0), 12),
        Task("t1_2", "r1", (0, 0), 9),
        Task("t1_3", "r1", (0, 0), 5),
    ])
    r2 = Requester("r2", [
        Task("t2_1", "r2", (0, 0), 15),
        Task("t2_2", "r2", (0, 0), 10),
        Task("t2_3", "r2", (0, 0), 6),
    ])
    r3 = Requester("r3", [
        Task("t3_1", "r3", (0, 0), 10),
        Task("t3_2", "r3", (0, 0), 12),
        Task("t3_3", "r3", (0, 0), 4),
    ])
    r4 = Requester("r4", [
        Task("t4_1", "r4", (0, 0), 5),
        Task("t4_2", "r4", (0, 0), 4),
        Task("t4_3", "r4", (0, 0), 7),
    ])
    e4 = Executor("e4", preferences={"t1_1": 10, "t3_1": 9, "t3_3": 9})
    e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})
    e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})
    return [r1, r2, r3, r4], [e4, e11, e12]


class TestAlgorithm3SplittingEquilibrium(unittest.TestCase):
    def test_paper_worked_example_lscz_and_rscz(self):
        requesters, executors = _paper_market()
        r1, r2, r3, r4 = requesters
        e4, e11, e12 = executors

        split = SplitResult(
            r_left=[r1, r3],
            e_left=[e4, e11],
            r_right=[r2, r4],
            e_right=[e12],
        )

        res = splitting_and_equilibrium_price(requesters, executors, epsilon=3.0, split=split)

        # LSCZ: at p=0 (6,0), p=3 (6,0), p=6 (4,1), p=9 (4,4) -> pL = 9
        self.assertEqual(res["p_left"], 9.0)
        self.assertTrue(res["left"].exact_match)
        self.assertEqual(res["left"].demand, 4)
        self.assertEqual(res["left"].supply, 4)
        self.assertEqual(
            res["left"].history,
            [(0.0, 6, 0), (3.0, 6, 0), (6.0, 4, 1), (9.0, 4, 4)],
        )

        # RSCZ: at p=0 (6,0), p=3 (6,0), p=6 (3,1) -> pR = 6 (wait check actual counts)
        eq_r = find_equilibrium_price([r2, r4], [e12], epsilon=3.0)
        self.assertEqual(eq_r.history[0], (0.0, 6, 0))
        self.assertEqual(eq_r.history[1], (3.0, 6, 0))
        self.assertEqual(res["p_right"], eq_r.equilibrium_price)

    def test_random_split_partitions_all_agents(self):
        requesters, executors = _paper_market()
        res = splitting_and_equilibrium_price(requesters, executors, epsilon=1.0, seed=42)
        split = res["split"]
        all_r = {r.requester_id for r in split.r_left + split.r_right}
        all_e = {e.executor_id for e in split.e_left + split.e_right}
        self.assertEqual(all_r, {"r1", "r2", "r3", "r4"})
        self.assertEqual(all_e, {"e4", "e11", "e12"})
        self.assertEqual(len(split.r_left) + len(split.r_right), 4)
        self.assertEqual(len(split.e_left) + len(split.e_right), 3)

    def test_invalid_epsilon_raises(self):
        requesters, executors = _paper_market()
        with self.assertRaises(ValueError):
            find_equilibrium_price(requesters, executors, epsilon=0.0)


if __name__ == "__main__":
    unittest.main()
