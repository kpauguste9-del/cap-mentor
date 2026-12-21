"""Benchmark expérimental des algorithmes ACF (Greedy, MRA, PBO)
pour vérifier empiriquement leurs complexités O(...).

Exécuter avec :
    python3 benchmark_acf.py
"""

import math
import random
import time
from pathlib import Path

import matplotlib.pyplot as plt

from acf import Courier, Parcel, greedy_assign, mra_assign, pbo_assign


def generate_instance(n_parcels: int, m_couriers: int = 30, seed: int = 42):
    rng = random.Random(seed)
    couriers = [
        Courier(
            courier_id=f"c{i}",
            location=(rng.uniform(0, 10), rng.uniform(0, 10)),
            capacity=rng.uniform(15, 30),
            schedule=[
                ((rng.uniform(0, 10), rng.uniform(0, 10)), rng.uniform(5, 25))
                for _ in range(5)
            ],
        )
        for i in range(m_couriers)
    ]
    parcels = [
        Parcel(
            parcel_id=f"p{j}",
            location=(rng.uniform(0, 10), rng.uniform(0, 10)),
            weight=rng.uniform(1, 3),
            deadline=rng.uniform(10, 40),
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
    pkg_counts = []

    print(f"Benchmark ACF (m = {m_fixed} coursiers fixés) :\n")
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
        pkg_counts.append(len(pkgs))
        print(f"{n:>5} | {tg:>12.3f} | {tm:>10.3f} | {tp:>10.3f} | {len(pkgs):>5}")

    print("\nPentes empiriques log-log (exposant k dans O(n^k)) :")
    print(f"  - Greedy : k ≈ {log_log_slope(ns, t_greedy):.2f} (théorie : ~1.0 à m fixé)")
    print(f"  - MRA    : k ≈ {log_log_slope(ns, t_mra):.2f} (pire cas théorique : ~2.0+)")
    print(f"  - PBO    : k ≈ {log_log_slope(ns, t_pbo):.2f} (dépend de |ΓG|)")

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
