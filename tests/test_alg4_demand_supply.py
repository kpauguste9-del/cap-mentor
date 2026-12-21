"""Tests de fiabilité pour l'Algorithme 4 : Demand and supply calculation."""

import unittest

from trust_sc import Executor, Requester, Task, calculate_demand_and_supply


class TestAlgorithm4DemandSupply(unittest.TestCase):
    def test_paper_worked_example_rscz(self):
        """Exemple exact de l'article : RSCZ au prix d'équilibre pL = 9."""
        r2 = Requester("r2", [
            Task("t2_1", "r2", (0, 0), 15),
            Task("t2_2", "r2", (0, 0), 10),
            Task("t2_3", "r2", (0, 0), 6),
        ])
        r4 = Requester("r4", [
            Task("t4_1", "r4", (0, 0), 5),
            Task("t4_2", "r4", (0, 0), 4),
            Task("t4_3", "r4", (0, 0), 7),
        ])
        e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})

        res = calculate_demand_and_supply([e12], [r2, r4], price=9.0)

        # At pL = 9: dr(R) = 2 (t2_1: 15, t2_2: 10), se(R) = 3 (t4_2: 9, t2_2: 6, t4_3: 4)
        self.assertEqual(res.total_demand, 2)
        self.assertEqual(res.total_supply, 3)
        self.assertEqual([r.requester_id for r in res.active_requesters], ["r2"])
        self.assertEqual([e.executor_id for e in res.active_executors], ["e12"])

    def test_paper_worked_example_lscz(self):
        """Exemple exact de l'article : LSCZ au prix d'équilibre pR = 6."""
        r1 = Requester("r1", [
            Task("t1_1", "r1", (0, 0), 12),
            Task("t1_2", "r1", (0, 0), 9),
            Task("t1_3", "r1", (0, 0), 5),
        ])
        r3 = Requester("r3", [
            Task("t3_1", "r3", (0, 0), 10),
            Task("t3_2", "r3", (0, 0), 12),
            Task("t3_3", "r3", (0, 0), 4),
        ])
        e4 = Executor("e4", preferences={"t1_1": 10, "t3_1": 9, "t3_3": 9})
        e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})

        res = calculate_demand_and_supply([e4, e11], [r1, r3], price=6.0)

        # At pR = 6: dr(L) = 4, se(L) = 1
        self.assertEqual(res.total_demand, 4)
        self.assertEqual(res.total_supply, 1)
        self.assertEqual([r.requester_id for r in res.active_requesters], ["r1", "r3"])
        self.assertEqual([e.executor_id for e in res.active_executors], ["e11"])


if __name__ == "__main__":
    unittest.main()
