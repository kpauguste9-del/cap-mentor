"""Tests de conformité complets de l'implémentation ACF par rapport à l'article
Li et al., IEEE Transactions on Mobile Computing, 2022 (DOI 10.1109/TMC.2022.3219881).
"""

import math
import random
import unittest

from acf import (
    Courier,
    Package,
    Parcel,
    TILIndex,
    TSTree,
    alns_assign,
    compute_bid,
    compute_completion_ratio,
    compute_detour_ratio,
    compute_package_bid,
    compute_social_welfare,
    compute_weight_ratio,
    dist,
    greedy_assign,
    mra_assign,
    mra_assign_with_stats,
    pack_parcels,
    pbo_assign,
    sidf_star_assign,
    single_bidder_bid,
    social_welfare_loss_bound,
)


def _generate_instance(n_parcels: int = 30, m_couriers: int = 12, seed: int = 42):
    rng = random.Random(seed)
    couriers = [
        Courier(
            courier_id=f"c{i}",
            location=(rng.uniform(0, 10), rng.uniform(0, 10)),
            capacity=rng.uniform(15, 30),
            schedule=[
                ((rng.uniform(0, 10), rng.uniform(0, 10)), rng.uniform(15, 45))
                for _ in range(4)
            ],
            alpha=round(rng.uniform(0.1, 0.9), 2),
            r0=1.0,
            mu=0.2,
            deadline=60.0,
            hub_location=(5.0, 5.0),
        )
        for i in range(m_couriers)
    ]
    for c in couriers:
        c.beta = round(1.0 - c.alpha, 2)

    parcels = [
        Parcel(
            parcel_id=f"p{j}",
            location=(rng.uniform(0, 10), rng.uniform(0, 10)),
            weight=rng.uniform(1, 5),
            deadline=rng.uniform(15, 45),
            fare=rng.uniform(5, 20),
        )
        for j in range(n_parcels)
    ]
    return couriers, parcels


class TestACFEquationsAndStructures(unittest.TestCase):
    def test_eq1_single_bidder_paper_example(self):
        """Page 4, Eq. (1): f_τ=20, r_0=2, μ=0.2 -> bid = 6.0."""
        self.assertAlmostEqual(single_bidder_bid(r0=2.0, mu=0.2, fare=20.0), 6.0)

        c = Courier("c1", location=(0, 0), capacity=10.0, r0=2.0, mu=0.2)
        p = Parcel("t1", location=(1, 0), weight=2.0, deadline=10.0, fare=20.0)
        res = greedy_assign([c], [p])
        self.assertEqual(len(res), 1)
        self.assertAlmostEqual(res[0].winning_bid, 6.0)
        self.assertAlmostEqual(res[0].payment, 6.0)
        self.assertAlmostEqual(res[0].courier_utility, 0.0)
        self.assertAlmostEqual(res[0].platform_utility, 14.0)

    def test_eq2_weight_ratio_direction(self):
        """Page 5, Eq. (2): Δw_τ = 1 - w_τ / w̄_c (colis plus lourd => enchère plus basse)."""
        self.assertAlmostEqual(compute_weight_ratio(8.0, 10.0), 0.2)
        self.assertAlmostEqual(compute_weight_ratio(2.0, 10.0), 0.8)

        c = Courier("c1", (0, 0), capacity=10.0, schedule=[((4, 0), 20.0)], alpha=1.0, beta=0.0, r0=1.0, mu=0.2)
        light = Parcel("p_light", (2, 0), weight=2.0, deadline=20.0, fare=10.0)
        heavy = Parcel("p_heavy", (2, 0), weight=8.0, deadline=20.0, fare=10.0)
        self.assertLess(compute_bid(c, heavy), compute_bid(c, light))

    def test_eq3_detour_ratio_exact(self):
        """Page 5, Eq. (3): Δd_τ = 1 - π(l_i, l_{i+1}) / (π(l_i, l_τ) + π(l_τ, l_{i+1}))."""
        # On the straight segment (0,0)->(4,0), point (2,0) gives zero detour
        self.assertAlmostEqual(compute_detour_ratio((0, 0), (4, 0), (2, 0)), 0.0)
        # Triangle (0,0)-(3,4)-(6,0): base=6, via=5+5=10 -> Δd = 1 - 6/10 = 0.4
        self.assertAlmostEqual(compute_detour_ratio((0, 0), (6, 0), (3, 4)), 0.4)

    def test_example1_mrv_utilities_and_social_welfare(self):
        """Page 5, Example 1 & Eq. (4)-(7): winner = lowest bid, payment = 2nd lowest."""
        # Construct 3 couriers with different capacities so bids are strictly ordered
        c1 = Courier("c1", (0, 0), capacity=5.0, schedule=[((4, 0), 20.0)], alpha=1.0, beta=0.0, r0=1.0, mu=0.2)
        c2 = Courier("c2", (0, 0), capacity=10.0, schedule=[((4, 0), 20.0)], alpha=1.0, beta=0.0, r0=1.0, mu=0.2)
        c3 = Courier("c3", (0, 0), capacity=20.0, schedule=[((4, 0), 20.0)], alpha=1.0, beta=0.0, r0=1.0, mu=0.2)
        p = Parcel("tau", (2, 0), weight=5.0, deadline=20.0, fare=20.0)

        b1, b2, b3 = compute_bid(c1, p), compute_bid(c2, p), compute_bid(c3, p)
        self.assertTrue(b1 < b2 < b3)

        res = greedy_assign([c1, c2, c3], [p])
        self.assertEqual(res[0].courier_id, "c1")
        self.assertAlmostEqual(res[0].winning_bid, b1)
        self.assertAlmostEqual(res[0].payment, b2)
        self.assertAlmostEqual(res[0].courier_utility, b2 - b1)
        self.assertAlmostEqual(res[0].platform_utility, 20.0 - b2)
        self.assertAlmostEqual(compute_social_welfare(res), 20.0 - b1)

    def test_ts_tree_matches_bruteforce_bid(self):
        """TS-Tree pruned bid computation must match brute-force insertion."""
        couriers, parcels = _generate_instance(n_parcels=25, m_couriers=8, seed=7)
        for c in couriers:
            tree = TSTree.from_courier(c)
            for p in parcels:
                b_tree = compute_bid(c, p, ts_tree=tree, use_ts_tree=True)
                b_brute = compute_bid(c, p, use_ts_tree=False)
                if math.isfinite(b_brute):
                    self.assertAlmostEqual(b_tree, b_brute, places=9)
                else:
                    self.assertFalse(math.isfinite(b_tree))

    def test_til_index_never_drops_feasible_pairs(self):
        """TIL index pruning (Def. 10, Eq. 8-9) must retain all truly feasible pairs."""
        couriers, parcels = _generate_instance(n_parcels=30, m_couriers=10, seed=11)
        til = TILIndex(cell_size=2.0)
        til.build(couriers, parcels=parcels)
        candidates = set(til.query_all_pairs(parcels, couriers))

        for c in couriers:
            for p in parcels:
                if math.isfinite(compute_bid(c, p)):
                    self.assertIn((c.courier_id, p.parcel_id), candidates)


class TestACFAlgorithm3Example2(unittest.TestCase):
    def test_example2_figure5_exact_matching_and_deferral(self):
        """Page 8, Example 2 & Figure 5: exact 3-round bid matrices."""
        c1 = Courier("c1", (0, 0), capacity=2.0, r0=1.0, mu=0.2)
        c2 = Courier("c2", (0, 0), capacity=3.0, r0=1.0, mu=0.2)
        parcels = [Parcel(f"t{i}", (0, 0), weight=1.0, deadline=100.0, fare=6.0) for i in range(1, 7)]

        def fig5_bids(round_idx, _cids, _pids):
            if round_idx == 1:
                return {
                    ("c1", "t1"): 2.33, ("c1", "t2"): 3.62, ("c1", "t3"): 2.78,
                    ("c1", "t4"): 3.84, ("c1", "t5"): 2.62, ("c1", "t6"): 3.61,
                    ("c2", "t2"): 3.32, ("c2", "t3"): 2.91, ("c2", "t4"): 2.93,
                    ("c2", "t5"): 2.51, ("c2", "t6"): 2.21,
                }
            if round_idx == 2:
                return {
                    ("c1", "t2"): 3.31, ("c1", "t3"): 2.64, ("c1", "t4"): 3.73, ("c1", "t5"): 2.92,
                    ("c2", "t2"): 3.52, ("c2", "t3"): 2.61, ("c2", "t4"): 2.66, ("c2", "t5"): 2.57,
                }
            if round_idx == 3:
                return {
                    ("c1", "t2"): 3.31, ("c1", "t3"): 2.64, ("c1", "t4"): 3.73,
                    ("c2", "t2"): 3.47, ("c2", "t3"): 2.51, ("c2", "t4"): 2.61,
                }
            return {}

        stats = mra_assign_with_stats([c1, c2], parcels, bid_matrix_provider=fig5_bids)
        matched = {(a.courier_id, a.target_id): a.winning_bid for a in stats.assignments}

        # Exact final matching from Example 2 (p. 8): t4 unassigned (no capacity left)
        self.assertEqual(set(matched.keys()), {("c2", "t6"), ("c1", "t1"), ("c2", "t5"), ("c2", "t3"), ("c1", "t2")})
        self.assertNotIn("t4", {a.target_id for a in stats.assignments})

        # Verify Round 1 exact winners
        r1 = {(a.courier_id, a.target_id) for a in stats.rounds_history[0]}
        self.assertEqual(r1, {("c2", "t6"), ("c1", "t1")})

        # Verify t3 was DEFERRED out of Round 2 (because 2.64 > 2.61) and assigned to c2 in Round 3!
        r2 = {(a.courier_id, a.target_id) for a in stats.rounds_history[1]}
        self.assertNotIn(("c1", "t3"), r2)
        self.assertIn(("c2", "t5"), r2)

        r3 = {(a.courier_id, a.target_id) for a in stats.rounds_history[2]}
        self.assertIn(("c2", "t3"), r3)
        self.assertAlmostEqual(matched[("c2", "t3")], 2.51)
        self.assertAlmostEqual(matched[("c1", "t2")], 3.31)


class TestACFAlgorithm4PBOAndTheorems(unittest.TestCase):
    def test_eq10_pairwise_packing_condition(self):
        """Page 9, Eq. (10): all pairs within any package must satisfy π(l_i, l_j) <= δ."""
        _, parcels = _generate_instance(n_parcels=40, m_couriers=10, seed=19)
        delta = 2.0
        packages = pack_parcels(parcels, delta=delta)
        for pkg in packages:
            for i in range(len(pkg.parcels)):
                for j in range(i + 1, len(pkg.parcels)):
                    self.assertLessEqual(dist(pkg.parcels[i].location, pkg.parcels[j].location), delta + 1e-9)

    def test_theorem2_social_welfare_loss_bound(self):
        """Page 9, Theorem 2: (β_c * μ * f_{Γ^g} / φ) * (κ + 1) * δ."""
        bound = social_welfare_loss_bound(beta_c=0.5, mu=0.2, total_fare=30.0, kappa=3, delta=2.0, phi=4.0)
        self.assertAlmostEqual(bound, (0.5 * 0.2 * 30.0 / 4.0) * 4 * 2.0)

    def test_eq11_package_bid_formula(self):
        """Page 9, Eq. (11): κ * r_0 + (α_c Δw + β_c Δd) μ f_{Γ^g}."""
        c = Courier("c1", (0, 0), capacity=10.0, schedule=[((10, 0), 50.0)], alpha=0.6, beta=0.4, r0=1.0, mu=0.2)
        p1 = Parcel("p1", (2, 0), weight=2.0, deadline=50.0, fare=10.0)
        p2 = Parcel("p2", (4, 0), weight=3.0, deadline=50.0, fare=15.0)
        pkg = Package("pkg1", [p1, p2])
        # Both on straight line (0,0)->(10,0) => Δd = 0, Δw = 1 - 5/10 = 0.5
        expected = 2 * 1.0 + (0.6 * 0.5 + 0.4 * 0.0) * 0.2 * 25.0
        self.assertAlmostEqual(compute_package_bid(c, pkg), expected)

    def test_theorems_3_and_4_auction_properties(self):
        """Individual rationality (u_c >= 0) & budget balance (u_p >= 0) across algorithms."""
        for seed in (1, 7, 42):
            couriers, parcels = _generate_instance(n_parcels=25, m_couriers=10, seed=seed)
            for alg_name, res in [
                ("Greedy", greedy_assign(couriers, parcels)),
                ("MRA", mra_assign(couriers, parcels)),
                ("PBO", pbo_assign(couriers, parcels, delta=1.5)[0]),
            ]:
                for a in res:
                    self.assertGreaterEqual(a.courier_utility, -1e-9, f"{alg_name} IR violated")
                    self.assertGreaterEqual(a.platform_utility, -1e-9, f"{alg_name} BB violated")

    def test_truthfulness_under_mrv_single_parcel(self):
        """Theorem 3 (truthfulness): misreporting preference α_c cannot increase utility."""
        c_true = Courier("c1", (0, 0), capacity=10.0, schedule=[((6, 0), 30.0)], alpha=0.8, beta=0.2, r0=1.0, mu=0.2)
        c2 = Courier("c2", (0, 0), capacity=12.0, schedule=[((6, 0), 30.0)], alpha=0.5, beta=0.5, r0=1.0, mu=0.2)
        p = Parcel("p1", (3, 1), weight=6.0, deadline=30.0, fare=20.0)

        true_bid = compute_bid(c_true, p)
        res_truth = greedy_assign([c_true, c2], [p])
        u_truth = res_truth[0].payment - true_bid if res_truth[0].courier_id == "c1" else 0.0

        for fake_alpha in (0.0, 0.2, 0.4, 0.6, 1.0):
            c_fake = Courier("c1", (0, 0), capacity=10.0, schedule=[((6, 0), 30.0)],
                             alpha=fake_alpha, beta=1.0 - fake_alpha, r0=1.0, mu=0.2)
            res_fake = greedy_assign([c_fake, c2], [p])
            # True utility evaluated against c_true's TRUE bid
            u_fake = res_fake[0].payment - true_bid if res_fake[0].courier_id == "c1" else 0.0
            self.assertLessEqual(u_fake, u_truth + 1e-9)

    def test_baselines_run_and_compare(self):
        """Verify SIDF* and ALNS run cleanly and compute CR / SW."""
        couriers, parcels = _generate_instance(n_parcels=25, m_couriers=10, seed=42)
        r_mra = mra_assign(couriers, parcels)
        r_sidf = sidf_star_assign(couriers, parcels)
        r_alns = alns_assign(couriers, parcels, iterations=5, seed=42)

        self.assertGreater(compute_completion_ratio(r_mra, len(parcels)), 0.0)
        self.assertGreater(compute_social_welfare(r_sidf), 0.0)
        self.assertGreaterEqual(compute_social_welfare(r_alns), compute_social_welfare(r_mra) - 1e-9)


if __name__ == "__main__":
    unittest.main()
