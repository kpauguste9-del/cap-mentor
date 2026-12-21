"""Démonstration détaillée pas à pas des 5 algorithmes TRUST-SC.

Exécuter avec :
    python3 demo.py
"""

from trust_sc import (
    Executor,
    Requester,
    SplitResult,
    Task,
    VotingRound,
    calculate_demand_and_supply,
    cluster_formation,
    qtsem,
    splitting_and_equilibrium_price,
    winner_determination_and_payment,
)


def demo_alg1():
    print("=" * 65)
    print("ALGORITHME 1 : Cluster formation (r, k, ℓ)")
    print("=" * 65)
    requesters = [
        Requester("r1", [Task("t1_1", "r1", (4, 1), 10), Task("t1_2", "r1", (3, 3), 10)]),
        Requester("r2", [Task("t2_1", "r2", (3, 2), 10), Task("t2_2", "r2", (2, 2), 10)]),
        Requester("r3", [Task("t3_1", "r3", (1, 5), 10), Task("t3_2", "r3", (2, 3), 10), Task("t3_3", "r3", (1, 1), 10)]),
        Requester("r4", [Task("t4_1", "r4", (3, 5), 10), Task("t4_2", "r4", (4, 2), 10)]),
        Requester("r5", [Task("t5_1", "r5", (5, 3), 10)]),
    ]
    initial_centroids = [(4, 1), (1, 5), (5, 3)]
    print(f"Centroïdes initiaux : {initial_centroids}\n")
    clusters = cluster_formation(requesters, k=3, initial_centroids=initial_centroids)
    for c in clusters:
        locs = [t.location for t in c.tasks]
        print(f"  Cluster {c.cluster_id} | centroïde = ({c.centroid[0]:.2f}, {c.centroid[1]:.2f}) | points = {locs}")
    print()


def demo_alg2():
    print("=" * 65)
    print("ALGORITHME 2 : QTSEM (sélection des exécutants de qualité)")
    print("=" * 65)
    executors = [f"e{i}" for i in range(1, 13)]
    rounds = [
        VotingRound(
            candidates=["e3", "e7", "e4", "e2"],
            preferences={
                "e1": ["e4", "e3", "e7", "e2"], "e5": ["e3", "e2", "e4", "e7"],
                "e6": ["e4", "e3", "e7", "e2"], "e8": ["e4", "e3", "e2", "e7"],
                "e9": ["e3", "e7", "e4", "e2"], "e10": ["e4", "e3", "e2", "e7"],
                "e11": ["e4", "e2", "e3", "e7"], "e12": ["e7", "e4", "e2", "e3"],
            },
        ),
        VotingRound(
            candidates=["e9", "e8", "e10", "e11"],
            preferences={
                "e1": ["e9", "e11", "e8", "e10"], "e2": ["e11", "e9", "e8", "e10"],
                "e3": ["e11", "e8", "e10", "e9"], "e4": ["e9", "e10", "e8", "e11"],
                "e5": ["e8", "e11", "e10", "e9"], "e6": ["e11", "e9", "e10", "e8"],
                "e7": ["e9", "e10", "e8", "e11"], "e12": ["e11", "e8", "e10", "e9"],
            },
        ),
        VotingRound(
            candidates=["e1", "e5", "e12", "e6"],
            preferences={
                "e2": ["e12", "e6", "e5", "e1"], "e3": ["e12", "e1", "e5", "e6"],
                "e4": ["e6", "e5", "e12", "e1"], "e7": ["e5", "e12", "e1", "e6"],
                "e8": ["e6", "e12", "e1", "e5"], "e9": ["e1", "e6", "e5", "e12"],
                "e10": ["e5", "e12", "e6", "e1"], "e11": ["e1", "e12", "e5", "e6"],
            },
        ),
    ]
    res = qtsem(executors, predefined_rounds=rounds)
    for r in res.rounds_history:
        print(f"  Round {r['round']} | candidats = {r['candidates']}")
        for idx, votes in enumerate(r["vote_history"], start=1):
            print(f"    Préférence n°{idx} -> votes : {votes}")
        print(f"    => Vainqueur : {r['winner']} (résolu au rang {r['resolved_at_rank']})\n")
    print(f"  Exécutants de qualité sélectionnés : {res.winners}\n")


def demo_alg3_4_5():
    r1 = Requester("r1", [Task("t1_1", "r1", (0, 0), 12), Task("t1_2", "r1", (0, 0), 9), Task("t1_3", "r1", (0, 0), 5)])
    r2 = Requester("r2", [Task("t2_1", "r2", (0, 0), 15), Task("t2_2", "r2", (0, 0), 10), Task("t2_3", "r2", (0, 0), 6)])
    r3 = Requester("r3", [Task("t3_1", "r3", (0, 0), 10), Task("t3_2", "r3", (0, 0), 12), Task("t3_3", "r3", (0, 0), 4)])
    r4 = Requester("r4", [Task("t4_1", "r4", (0, 0), 5), Task("t4_2", "r4", (0, 0), 4), Task("t4_3", "r4", (0, 0), 7)])
    e4 = Executor("e4", preferences={"t1_1": 10, "t3_1": 9, "t3_3": 9})
    e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})
    e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})

    print("=" * 65)
    print("ALGORITHME 3 : Splitting et prix d'équilibre (LSCZ / RSCZ)")
    print("=" * 65)
    split = SplitResult(r_left=[r1, r3], e_left=[e4, e11], r_right=[r2, r4], e_right=[e12])
    eq = splitting_and_equilibrium_price([r1, r2, r3, r4], [e4, e11, e12], epsilon=3.0, split=split)
    print("  Historique LSCZ (prix, demande, offre) :")
    for p, d, s in eq["left"].history:
        print(f"    p = {p:4.1f} | demande = {d} | offre = {s}")
    print(f"  => Prix d'équilibre LSCZ : pL = {eq['p_left']}\n")
    print(f"  => Prix d'équilibre RSCZ : pR = {eq['p_right']}\n")

    print("=" * 65)
    print("ALGORITHME 4 : Calcul de la demande et de l'offre")
    print("=" * 65)
    ds_r = calculate_demand_and_supply([e12], [r2, r4], price=eq["p_left"])
    print(f"  RSCZ au prix pL={eq['p_left']} -> dr(R)={ds_r.total_demand}, se(R)={ds_r.total_supply}")
    print(f"    demandeurs actifs : {[r.requester_id for r in ds_r.active_requesters]}")
    print(f"    exécutants actifs : {[e.executor_id for e in ds_r.active_executors]}\n")

    ds_l = calculate_demand_and_supply([e4, e11], [r1, r3], price=6.0)
    print(f"  LSCZ au prix pR=6.0 -> dr(L)={ds_l.total_demand}, se(L)={ds_l.total_supply}")
    print(f"    demandeurs actifs : {[r.requester_id for r in ds_l.active_requesters]}")
    print(f"    exécutants actifs : {[e.executor_id for e in ds_l.active_executors]}\n")

    print("=" * 65)
    print("ALGORITHME 5 : Détermination des gagnants et paiement")
    print("=" * 65)
    auc_r = winner_determination_and_payment(
        ds_r.total_demand, ds_r.total_supply, ds_r.active_executors, ds_r.active_requesters, eq["p_left"]
    )
    print(f"  RSCZ (prix d'échange pL = {auc_r.clearing_price}) :")
    print(f"    Tâches gagnantes (demandeurs) : {[t.task_id for t in auc_r.winning_requester_tasks]}")
    print(f"    Tâches gagnantes (exécutants) : {auc_r.winning_executor_tasks}")
    print(f"    Utilités demandeurs : {auc_r.requester_utilities}")
    print(f"    Utilités exécutants : {auc_r.executor_utilities}\n")


if __name__ == "__main__":
    demo_alg1()
    demo_alg2()
    demo_alg3_4_5()
