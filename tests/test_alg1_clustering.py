"""Tests de fiabilité pour l'Algorithme 1 : Cluster formation (r, k, ℓ)."""

import math
import unittest

from trust_sc import Requester, Task, cluster_formation, euclidean_distance


class TestAlgorithm1ClusterFormation(unittest.TestCase):
    def _paper_requesters(self):
        """Exemple exact de l'article (5 requesters, 10 tâches, k=3)."""
        return [
            Requester("r1", [
                Task("t1_1", "r1", (4, 1), 10),
                Task("t1_2", "r1", (3, 3), 10),
            ]),
            Requester("r2", [
                Task("t2_1", "r2", (3, 2), 10),
                Task("t2_2", "r2", (2, 2), 10),
            ]),
            Requester("r3", [
                Task("t3_1", "r3", (1, 5), 10),
                Task("t3_2", "r3", (2, 3), 10),
                Task("t3_3", "r3", (1, 1), 10),
            ]),
            Requester("r4", [
                Task("t4_1", "r4", (3, 5), 10),
                Task("t4_2", "r4", (4, 2), 10),
            ]),
            Requester("r5", [
                Task("t5_1", "r5", (5, 3), 10),
            ]),
        ]

    def test_paper_worked_example(self):
        requesters = self._paper_requesters()
        initial_centroids = [(4, 1), (1, 5), (5, 3)]
        clusters = cluster_formation(requesters, k=3, initial_centroids=initial_centroids)

        self.assertEqual(len(clusters), 3)

        # Remarque : dans l'itération 2 de l'exemple de l'article, (4,2) est en réalité
        # plus proche du centroïde 3 (4.0, 3.0) [d=1.0] que du centroïde 1 (2.8, 1.6) [d=1.265].
        # L'algorithme converge donc mathématiquement vers :
        # Cluster 1: {(4,1), (3,2), (2,2), (1,1)}, centroid (2.5, 1.5)
        c1_locs = {t.location for t in clusters[0].tasks}
        self.assertEqual(c1_locs, {(4, 1), (3, 2), (2, 2), (1, 1)})
        self.assertAlmostEqual(clusters[0].centroid[0], 2.5, places=6)
        self.assertAlmostEqual(clusters[0].centroid[1], 1.5, places=6)

        # Cluster 2: {(1,5), (2,3), (3,5)}, centroid (2.0, 4.3333...)
        c2_locs = {t.location for t in clusters[1].tasks}
        self.assertEqual(c2_locs, {(1, 5), (2, 3), (3, 5)})
        self.assertAlmostEqual(clusters[1].centroid[0], 2.0, places=6)
        self.assertAlmostEqual(clusters[1].centroid[1], 13 / 3, places=6)

        # Cluster 3: {(3,3), (4,2), (5,3)}, centroid (4.0, 2.6666...)
        c3_locs = {t.location for t in clusters[2].tasks}
        self.assertEqual(c3_locs, {(3, 3), (4, 2), (5, 3)})
        self.assertAlmostEqual(clusters[2].centroid[0], 4.0, places=6)
        self.assertAlmostEqual(clusters[2].centroid[1], 8 / 3, places=6)

    def test_all_tasks_assigned_exactly_once(self):
        requesters = self._paper_requesters()
        clusters = cluster_formation(requesters, k=3, seed=7)
        assigned_ids = [t.task_id for c in clusters for t in c.tasks]
        expected_ids = [t.task_id for r in requesters for t in r.tasks]
        self.assertEqual(sorted(assigned_ids), sorted(expected_ids))

    def test_reproducibility_with_seed(self):
        requesters = self._paper_requesters()
        c_a = cluster_formation(requesters, k=3, seed=123)
        c_b = cluster_formation(requesters, k=3, seed=123)
        self.assertEqual([c.centroid for c in c_a], [c.centroid for c in c_b])

    def test_invalid_k_raises(self):
        requesters = self._paper_requesters()
        with self.assertRaises(ValueError):
            cluster_formation(requesters, k=0)
        with self.assertRaises(ValueError):
            cluster_formation(requesters, k=99)

    def test_euclidean_distance(self):
        self.assertTrue(math.isclose(euclidean_distance((0, 0), (3, 4)), 5.0))


if __name__ == "__main__":
    unittest.main()
