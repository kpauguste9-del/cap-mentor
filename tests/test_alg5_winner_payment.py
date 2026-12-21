"""Tests de fiabilité pour l'Algorithme 5 : Winner determination and payment."""

import unittest

from trust_sc import Executor, Requester, Task, winner_determination_and_payment


class TestAlgorithm5WinnerPayment(unittest.TestCase):
    def test_case3_excess_supply_paper_example(self):
        """Cas 3 (dr(R) < se(R)) : RSCZ à pL = 9, dr = 2, se = 3."""
        r2 = Requester("r2", [
            Task("t2_1", "r2", (0, 0), 15),
            Task("t2_2", "r2", (0, 0), 10),
            Task("t2_3", "r2", (0, 0), 6),
        ])
        e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})

        res = winner_determination_and_payment(
            demand=2, supply=3, executors=[e12], requesters=[r2], clearing_price=9.0
        )

        self.assertEqual(res.clearing_price, 9.0)
        self.assertEqual(len(res.winning_requester_tasks), 2)
        self.assertEqual(len(res.winning_executor_tasks), 2)
        # Rationalité individuelle : toutes les utilités >= 0
        for u in res.requester_utilities.values():
            self.assertGreaterEqual(u, 0.0)
        for u in res.executor_utilities.values():
            self.assertGreaterEqual(u, 0.0)

    def test_case2_excess_demand(self):
        """Cas 2 (dr > se) : rationnement des demandeurs."""
        r1 = Requester("r1", [
            Task("t1_1", "r1", (0, 0), 12),
            Task("t1_2", "r1", (0, 0), 9),
        ])
        r3 = Requester("r3", [
            Task("t3_1", "r3", (0, 0), 10),
            Task("t3_2", "r3", (0, 0), 12),
        ])
        e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})

        res = winner_determination_and_payment(
            demand=4, supply=1, executors=[e11], requesters=[r1, r3], clearing_price=6.0
        )

        self.assertEqual(len(res.winning_requester_tasks), 1)
        self.assertEqual(len(res.winning_executor_tasks), 1)
        self.assertEqual(res.winning_requester_tasks[0].task_id, "t1_1")
        self.assertEqual(res.winning_executor_tasks[0], ("e11", "t4_1", 4))
        self.assertEqual(res.requester_utilities["r1"], 6.0)
        self.assertEqual(res.executor_utilities["e11"], 2.0)

    def test_case1_exact_balance(self):
        """Cas 1 (dr == se) : équilibre exact."""
        r1 = Requester("r1", [Task("t1", "r1", (0, 0), 10)])
        e1 = Executor("e1", preferences={"t1": 5})

        res = winner_determination_and_payment(
            demand=1, supply=1, executors=[e1], requesters=[r1], clearing_price=7.0
        )

        self.assertEqual(len(res.winning_requester_tasks), 1)
        self.assertEqual(len(res.winning_executor_tasks), 1)
        self.assertEqual(res.requester_utilities["r1"], 3.0)
        self.assertEqual(res.executor_utilities["e1"], 2.0)


if __name__ == "__main__":
    unittest.main()
