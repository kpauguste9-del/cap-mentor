"""Tests de fiabilité de bout en bout du pipeline complet TRUST-SC (Algorithmes 1 à 5)."""

import random
import unittest

from trust_sc import Executor, Requester, Task, run_trust_sc


class TestTrustSCPipelineReliability(unittest.TestCase):
    def _generate_scenario(self, n_requesters=12, n_executors=12, seed=42):
        rng = random.Random(seed)
        requesters = []
        all_task_ids = []
        for i in range(1, n_requesters + 1):
            rid = f"r{i}"
            tasks = []
            for j in range(1, 3):
                tid = f"t{i}_{j}"
                all_task_ids.append(tid)
                loc = (rng.uniform(0, 10), rng.uniform(0, 10))
                val = round(rng.uniform(5, 20), 1)
                tasks.append(Task(tid, rid, loc, val))
            requesters.append(Requester(rid, tasks))

        executors = []
        quality = {}
        for i in range(1, n_executors + 1):
            eid = f"e{i}"
            chosen = rng.sample(all_task_ids, k=min(4, len(all_task_ids)))
            prefs = {tid: round(rng.uniform(2, 15), 1) for tid in chosen}
            executors.append(Executor(eid, preferences=prefs))
            quality[eid] = round(rng.uniform(0.1, 1.0), 3)

        return requesters, executors, quality

    def test_individual_rationality_across_seeds(self):
        """Vérifie la rationalité individuelle (utilité >= 0) sur 5 graines aléatoires."""
        for seed in (1, 7, 42, 99, 2026):
            requesters, executors, quality = self._generate_scenario(seed=seed)
            outcomes = run_trust_sc(
                requesters,
                executors,
                k_clusters=3,
                qtsem_group_size=4,
                epsilon=1.0,
                true_quality=quality,
                seed=seed,
            )
            self.assertEqual(len(outcomes), 3)
            for out in outcomes:
                for auc in (out.auction_left, out.auction_right):
                    # Même nombre d'unités demandeurs et exécutants retenues
                    self.assertEqual(
                        len(auc.winning_requester_tasks),
                        len(auc.winning_executor_tasks),
                    )
                    # Aucune utilité négative (rationalité individuelle)
                    for u in auc.requester_utilities.values():
                        self.assertGreaterEqual(u, -1e-9)
                    for u in auc.executor_utilities.values():
                        self.assertGreaterEqual(u, -1e-9)


if __name__ == "__main__":
    unittest.main()
