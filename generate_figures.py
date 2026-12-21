"""Génère les figures de vérification visuelle des 5 algorithmes TRUST-SC.

Exécuter avec :
    python3 generate_figures.py

Les images sont enregistrées dans le dossier `figures/`.
"""

from pathlib import Path

import matplotlib.pyplot as plt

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

OUT_DIR = Path("figures")
OUT_DIR.mkdir(exist_ok=True)


def fig1_cluster_formation():
    """Reproduit la Fig. 2 de l'article : points -> centroïdes initiaux -> clusters finaux."""
    requesters = [
        Requester("r1", [Task("t1_1", "r1", (4, 1), 10), Task("t1_2", "r1", (3, 3), 10)]),
        Requester("r2", [Task("t2_1", "r2", (3, 2), 10), Task("t2_2", "r2", (2, 2), 10)]),
        Requester("r3", [Task("t3_1", "r3", (1, 5), 10), Task("t3_2", "r3", (2, 3), 10), Task("t3_3", "r3", (1, 1), 10)]),
        Requester("r4", [Task("t4_1", "r4", (3, 5), 10), Task("t4_2", "r4", (4, 2), 10)]),
        Requester("r5", [Task("t5_1", "r5", (5, 3), 10)]),
    ]
    all_tasks = [t for r in requesters for t in r.tasks]
    initial_centroids = [(4, 1), (1, 5), (5, 3)]
    clusters = cluster_formation(requesters, k=3, initial_centroids=initial_centroids)

    colors = ["#1f77b4", "#2ca02c", "#d62728"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))

    # Panel 1: Raw task locations
    ax = axes[0]
    ax.scatter([t.location[0] for t in all_tasks], [t.location[1] for t in all_tasks], s=90, color="#555555")
    for t in all_tasks:
        ax.annotate(f"({t.location[0]},{t.location[1]})", t.location, textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.set_title("1. Positions des tâches")

    # Panel 2: Initial centroids
    ax = axes[1]
    ax.scatter([t.location[0] for t in all_tasks], [t.location[1] for t in all_tasks], s=90, color="#aaaaaa")
    for i, c in enumerate(initial_centroids):
        ax.scatter(c[0], c[1], s=220, marker="X", color=colors[i], edgecolor="black", label=f"Centroïde {i+1} ({c[0]},{c[1]})")
    ax.set_title("2. Centroïdes initiaux")
    ax.legend(fontsize=8, loc="lower left")

    # Panel 3: Final converged clusters
    ax = axes[2]
    for i, cluster in enumerate(clusters):
        xs = [t.location[0] for t in cluster.tasks]
        ys = [t.location[1] for t in cluster.tasks]
        ax.scatter(xs, ys, s=100, color=colors[i], label=f"Cluster {cluster.cluster_id}")
        ax.scatter(
            cluster.centroid[0], cluster.centroid[1],
            s=240, marker="*", color=colors[i], edgecolor="black",
            label=f"C{cluster.cluster_id} ({cluster.centroid[0]:.2f}, {cluster.centroid[1]:.2f})",
        )
    ax.set_title("3. Clusters finaux (convergés)")
    ax.legend(fontsize=7.5, loc="lower left")

    for ax in axes:
        ax.set_xlim(0, 6)
        ax.set_ylim(0, 6)
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.grid(True, linestyle="--", alpha=0.4)

    fig.suptitle("Algorithme 1 — Cluster Formation (k = 3)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    path = OUT_DIR / "fig1_cluster_formation.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig2_qtsem_voting():
    """Visualise les votes par round de QTSEM (Algorithme 2), y compris le départage du round 3."""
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

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for idx, r in enumerate(res.rounds_history):
        ax = axes[idx]
        cands = r["candidates"]
        v1 = [r["vote_history"][0].get(c, 0) for c in cands]
        x = range(len(cands))
        if len(r["vote_history"]) > 1:
            v2 = [r["vote_history"][1].get(c, 0) for c in cands]
            w = 0.35
            ax.bar([i - w / 2 for i in x], v1, width=w, label="1re préférence (égalité)", color="#7faed9")
            ax.bar([i + w / 2 for i in x], v2, width=w, label="2e préférence (départage)", color="#2ca02c")
            ax.legend(fontsize=8)
        else:
            bar_colors = ["#2ca02c" if c == r["winner"] else "#7faed9" for c in cands]
            ax.bar(x, v1, color=bar_colors)
        ax.set_xticks(list(x))
        ax.set_xticklabels(cands)
        ax.set_ylim(0, 6)
        ax.set_ylabel("Nombre de votes")
        ax.set_title(f"Round {r['round']} — Vainqueur : {r['winner']}")
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle(f"Algorithme 2 — QTSEM (Exécutants sélectionnés : {res.winners})", fontsize=13, fontweight="bold")
    fig.tight_layout()
    path = OUT_DIR / "fig2_qtsem_voting.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig3_equilibrium_price():
    """Courbes Demande vs Offre en LSCZ (Algorithme 3) et intersection à pL = 9."""
    r1 = Requester("r1", [Task("t1_1", "r1", (0, 0), 12), Task("t1_2", "r1", (0, 0), 9), Task("t1_3", "r1", (0, 0), 5)])
    r2 = Requester("r2", [Task("t2_1", "r2", (0, 0), 15), Task("t2_2", "r2", (0, 0), 10), Task("t2_3", "r2", (0, 0), 6)])
    r3 = Requester("r3", [Task("t3_1", "r3", (0, 0), 10), Task("t3_2", "r3", (0, 0), 12), Task("t3_3", "r3", (0, 0), 4)])
    r4 = Requester("r4", [Task("t4_1", "r4", (0, 0), 5), Task("t4_2", "r4", (0, 0), 4), Task("t4_3", "r4", (0, 0), 7)])
    e4 = Executor("e4", preferences={"t1_1": 10, "t3_1": 9, "t3_3": 9})
    e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})
    e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})

    split = SplitResult(r_left=[r1, r3], e_left=[e4, e11], r_right=[r2, r4], e_right=[e12])
    eq = splitting_and_equilibrium_price([r1, r2, r3, r4], [e4, e11, e12], epsilon=3.0, split=split)
    prices = [p for p, _, _ in eq["left"].history]
    demands = [d for _, d, _ in eq["left"].history]
    supplies = [s for _, _, s in eq["left"].history]

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(prices, demands, marker="o", linewidth=2.2, label="Demande dr(L)")
    ax.plot(prices, supplies, marker="s", linewidth=2.2, label="Offre se(L)")
    ax.axvline(eq["p_left"], color="#2ca02c", linestyle="--", label=f"Équilibre pL = {eq['p_left']}")
    ax.scatter([eq["p_left"]], [eq["left"].demand], s=140, color="#2ca02c", zorder=5)
    ax.set_xlabel("Prix p")
    ax.set_ylabel("Nombre d'unités (tâches)")
    ax.set_title("Algorithme 3 — Détermination du prix d'équilibre (LSCZ)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend()

    fig.tight_layout()
    path = OUT_DIR / "fig3_equilibrium_price.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def fig4_demand_supply_and_utilities():
    """Visualise Algorithme 4 (demande/offre par zone) et Algorithme 5 (utilités)."""
    r1 = Requester("r1", [Task("t1_1", "r1", (0, 0), 12), Task("t1_2", "r1", (0, 0), 9), Task("t1_3", "r1", (0, 0), 5)])
    r2 = Requester("r2", [Task("t2_1", "r2", (0, 0), 15), Task("t2_2", "r2", (0, 0), 10), Task("t2_3", "r2", (0, 0), 6)])
    r3 = Requester("r3", [Task("t3_1", "r3", (0, 0), 10), Task("t3_2", "r3", (0, 0), 12), Task("t3_3", "r3", (0, 0), 4)])
    r4 = Requester("r4", [Task("t4_1", "r4", (0, 0), 5), Task("t4_2", "r4", (0, 0), 4), Task("t4_3", "r4", (0, 0), 7)])
    e4 = Executor("e4", preferences={"t1_1": 10, "t3_1": 9, "t3_3": 9})
    e11 = Executor("e11", preferences={"t4_1": 4, "t2_3": 8})
    e12 = Executor("e12", preferences={"t2_1": 10, "t4_2": 9, "t2_2": 6, "t4_3": 4})

    ds_r = calculate_demand_and_supply([e12], [r2, r4], price=9.0)
    ds_l = calculate_demand_and_supply([e4, e11], [r1, r3], price=6.0)
    auc_r = winner_determination_and_payment(
        ds_r.total_demand, ds_r.total_supply, ds_r.active_executors, ds_r.active_requesters, 9.0
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    # Panel 1: Demand & Supply per zone (Algorithm 4)
    ax = axes[0]
    zones = ["RSCZ (pL=9)", "LSCZ (pR=6)"]
    demands = [ds_r.total_demand, ds_l.total_demand]
    supplies = [ds_r.total_supply, ds_l.total_supply]
    x = [0, 1]
    w = 0.32
    ax.bar([i - w / 2 for i in x], demands, width=w, label="Demande dr", color="#1f77b4")
    ax.bar([i + w / 2 for i in x], supplies, width=w, label="Offre se", color="#ff7f0e")
    ax.set_xticks(x)
    ax.set_xticklabels(zones)
    ax.set_ylabel("Unités")
    ax.set_title("Algorithme 4 — Demande et Offre par zone")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 2: Final utilities in RSCZ (Algorithm 5)
    ax = axes[1]
    labels = list(auc_r.requester_utilities.keys()) + list(auc_r.executor_utilities.keys())
    values = list(auc_r.requester_utilities.values()) + list(auc_r.executor_utilities.values())
    bar_colors = ["#2ca02c" for _ in values]
    ax.bar(labels, values, color=bar_colors)
    ax.axhline(0, color="black", linewidth=1)
    ax.set_ylabel("Utilité (≥ 0 : rationalité individuelle)")
    ax.set_title("Algorithme 5 — Utilités finales (RSCZ, pL = 9)")
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.tight_layout()
    path = OUT_DIR / "fig4_demand_supply_and_utilities.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


if __name__ == "__main__":
    paths = [
        fig1_cluster_formation(),
        fig2_qtsem_voting(),
        fig3_equilibrium_price(),
        fig4_demand_supply_and_utilities(),
    ]
    print("Figures générées avec succès :")
    for p in paths:
        print(f"  - {p}")
