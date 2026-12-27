"""Benchmark expérimental complet des algorithmes ACF (Li et al., IEEE TMC 2022) :
  - Complexité empirique (Greedy, MRA, PBO)
  - Comparaison avec les baselines SIDF* et ALNS sur CR (%), SW ($) et BT (ms)
  - Effet du seuil de packing δ (analogue Tableau 3 de l'article)
  - Coût mémoire / mise à jour de l'index TIL (analogue Tableau 4 de l'article)

Exécuter avec :
    python3 benchmark_acf.py
"""

import math
import random
import time
from pathlib import Path

import matplotlib.pyplot as plt

from acf import (
    Courier,
    Parcel,
    alns_assign,
    compute_completion_ratio,
    compute_social_welfare,
    greedy_assign,
    mra_assign,
    mra_assign_with_stats,
    pbo_assign,
    sidf_star_assign,
)


def generate_instance(n_parcels: int, m_couriers: int = 30, seed: int = 42):
    rng = random.Random(seed)
    couriers = [
        Courier(
            courier_id=f"c{i}",
            location=(rng.uniform(0, 10), rng.uniform(0, 10)),
            capacity=rng.uniform(25, 50),
            schedule=[
                ((rng.uniform(0, 10), rng.uniform(0, 10)), rng.uniform(15, 50))
                for _ in range(5)
            ],
            alpha=round(rng.uniform(0.1, 0.9), 2),
            r0=1.0,
            mu=0.2,
            deadline=80.0,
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
            deadline=rng.uniform(15, 50),
            fare=rng.uniform(5, 20),
        )
        for j in range(n_parcels)
    ]
    return couriers, parcels


def log_log_slope(xs, ys):
    """Pente de régression linéaire en échelle log-log (exposant empirique de O(n^k))."""
    lx = [math.log(x) for x in xs]
    ly = [math.log(max(y, 1e-9)) for y in ys]
    mx = sum(lx) / len(lx)
    my = sum(ly) / len(ly)
    num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    den = sum((a - mx) ** 2 for a in lx)
    return num / den if den > 0 else 0.0


def main():
    ns = [25, 50, 100, 150, 200]
    m_fixed = 30
    t_greedy, t_mra, t_pbo = [], [], []

    print(f"1) Benchmark complexité ACF (m = {m_fixed} coursiers fixés) :\n")
    print(f"{'n':>5} | {'Greedy (ms)':>12} | {'MRA (ms)':>10} | {'PBO (ms)':>10} | {'|ΓG|':>5}")
    print("-" * 55)

    for n in ns:
        couriers, parcels = generate_instance(n, m_couriers=m_fixed)

        t0 = time.perf_counter()
        greedy_assign(couriers, parcels)
        tg = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        mra_assign(couriers, parcels)
        tm = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        _, pkgs = pbo_assign(couriers, parcels, delta=1.8)
        tp = (time.perf_counter() - t0) * 1000

        t_greedy.append(tg)
        t_mra.append(tm)
        t_pbo.append(tp)
        print(f"{n:>5} | {tg:>12.3f} | {tm:>10.3f} | {tp:>10.3f} | {len(pkgs):>5}")

    print("\nPentes empiriques log-log (exposant k dans O(n^k)) :")
    print(f"  - Greedy : k ≈ {log_log_slope(ns, t_greedy):.2f} (théorie : ~1.0 à m fixé)")
    print(f"  - MRA    : k ≈ {log_log_slope(ns, t_mra):.2f} (avec recalcul + report)")
    print(f"  - PBO    : k ≈ {log_log_slope(ns, t_pbo):.2f} (dépend de |ΓG|)")

    # 2) Comparaison CR, SW, BT avec baselines (n=100, m=30)
    print("\n2) Comparaison des algorithmes (n = 100 colis, m = 30 coursiers) :\n")
    couriers, parcels = generate_instance(100, m_couriers=30, seed=42)
    rows = []
    for name, fn in [
        ("SIDF*", lambda: sidf_star_assign(couriers, parcels)),
        ("Greedy", lambda: greedy_assign(couriers, parcels)),
        ("MRA", lambda: mra_assign(couriers, parcels)),
        ("PBO (δ=1.8)", lambda: pbo_assign(couriers, parcels, delta=1.8)[0]),
        ("ALNS", lambda: alns_assign(couriers, parcels, iterations=10, seed=42)),
    ]:
        t0 = time.perf_counter()
        res = fn()
        bt = (time.perf_counter() - t0) * 1000
        cr = compute_completion_ratio(res, len(parcels)) * 100
        sw = compute_social_welfare(res)
        rows.append((name, cr, sw, bt))

    print(f"{'Algorithme':<14} | {'CR (%)':>8} | {'SW ($)':>10} | {'BT (ms)':>10}")
    print("-" * 52)
    for name, cr, sw, bt in rows:
        print(f"{name:<14} | {cr:>8.2f} | {sw:>10.2f} | {bt:>10.3f}")

    # 3) Effet du seuil de packing δ (analogue Tableau 3)
    print("\n3) Effet du seuil de packing δ sur PBO (analogue Tableau 3) :\n")
    print(f"{'δ':>6} | {'|ΓG|':>5} | {'CR (%)':>8} | {'SW ($)':>10} | {'BT (ms)':>10}")
    print("-" * 50)
    for d in (0.5, 1.0, 1.8, 3.0, 5.0):
        t0 = time.perf_counter()
        res, pkgs = pbo_assign(couriers, parcels, delta=d)
        bt = (time.perf_counter() - t0) * 1000
        cr = compute_completion_ratio(res, len(parcels)) * 100
        sw = compute_social_welfare(res)
        print(f"{d:>6.1f} | {len(pkgs):>5} | {cr:>8.2f} | {sw:>10.2f} | {bt:>10.3f}")

    # 4) Performance de l'index TIL (analogue Tableau 4)
    stats = mra_assign_with_stats(couriers, parcels, use_til=True)
    print("\n4) Index TIL (n = 100, m = 30) :")
    print(f"  - Paires candidates initiales : {stats.candidate_pairs_initial} / {len(couriers) * len(parcels)}")
    print(f"  - Mémoire estimée TIL         : {stats.til_memory_bytes / 1024:.2f} KB")
    print(f"  - Coût cumulé maj TIL         : {stats.til_update_time_ms:.3f} ms")

    Path("figures").mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    ax = axes[0]
    ax.plot(ns, t_greedy, marker="o", label="Greedy (Alg. 2)")
    ax.plot(ns, t_mra, marker="s", label="MRA (Alg. 3)")
    ax.plot(ns, t_pbo, marker="^", label="PBO δ=1.8 (Alg. 4)")
    ax.set_xlabel("Nombre de colis n")
    ax.set_ylabel("Temps d'exécution (ms)")
    ax.set_title("Temps réel vs n (m = 30)")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend()

    ax = axes[1]
    ax.loglog(ns, t_greedy, marker="o", label=f"Greedy (pente ≈ {log_log_slope(ns, t_greedy):.2f})")
    ax.loglog(ns, t_mra, marker="s", label=f"MRA (pente ≈ {log_log_slope(ns, t_mra):.2f})")
    ax.loglog(ns, t_pbo, marker="^", label=f"PBO (pente ≈ {log_log_slope(ns, t_pbo):.2f})")
    ax.set_xlabel("log(n)")
    ax.set_ylabel("log(temps ms)")
    ax.set_title("Vérification O(...) en échelle log-log")
    ax.grid(True, which="both", linestyle="--", alpha=0.4)
    ax.legend()

    fig.suptitle("ACF — Vérification empirique des complexités O(...)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    out_path = Path("figures/acf_complexity_benchmark.png")
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"\nGraphique sauvegardé : {out_path}")


if __name__ == "__main__":
    main()
