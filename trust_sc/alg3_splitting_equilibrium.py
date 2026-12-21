"""Algorithm 3: Splitting and equilibrium price determination (r, e).

Randomly partitions requesters and executors into two independent sub-zones:
  - LSCZ (Left Spatial Crowdsourcing Zone)
  - RSCZ (Right Spatial Crowdsourcing Zone)
with probability 1/2 each, then iteratively increments price p by ε to find
the equilibrium price where total demand equals total supply.
"""

import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from .models import Executor, Requester


@dataclass
class SplitResult:
    """Partition of requesters and executors into LSCZ and RSCZ."""

    r_left: List[Requester]
    e_left: List[Executor]
    r_right: List[Requester]
    e_right: List[Executor]


@dataclass
class EquilibriumResult:
    """Result of equilibrium price search in one sub-zone."""

    equilibrium_price: float
    demand: int
    supply: int
    exact_match: bool
    history: List[Tuple[float, int, int]]  # list of (price, demand, supply)


def requester_demand_at_price(requester: Requester, price: float) -> int:
    """Number of tasks a requester wants executed at market price p (valuation >= p)."""
    return sum(1 for t in requester.tasks if t.valuation >= price)


def executor_supply_at_price(executor: Executor, price: float) -> int:
    """Number of preferred tasks an executor is willing to execute at price p (cost <= p)."""
    return sum(1 for _task_id, cost in executor.preferences.items() if cost <= price)


def split_market(
    requesters: Sequence[Requester],
    executors: Sequence[Executor],
    seed: Optional[int] = None,
) -> SplitResult:
    """Lines 1-2: Independently assign each requester and executor to LSCZ or RSCZ with prob 1/2."""
    rng = random.Random(seed)
    r_left, r_right = [], []
    e_left, e_right = [], []

    for r in requesters:
        if rng.random() < 0.5:
            r_left.append(r)
        else:
            r_right.append(r)

    for e in executors:
        if rng.random() < 0.5:
            e_left.append(e)
        else:
            e_right.append(e)

    return SplitResult(r_left=r_left, e_left=e_left, r_right=r_right, e_right=e_right)


def find_equilibrium_price(
    requesters: Sequence[Requester],
    executors: Sequence[Executor],
    epsilon: float = 3.0,
    max_price: Optional[float] = None,
) -> EquilibriumResult:
    """Lines 3-16: Iteratively increment price p by epsilon until demand == supply.

    If discrete step epsilon skips exact equality (demand drops below supply),
    returns the last price where |demand - supply| is minimal and marks exact_match=False.
    """
    if epsilon <= 0:
        raise ValueError("epsilon must be strictly positive.")

    if max_price is None:
        all_vals = [t.valuation for r in requesters for t in r.tasks]
        all_costs = [c for e in executors for c in e.preferences.values()]
        max_price = max(all_vals + all_costs, default=0.0) + epsilon

    # Line 3: initialize p = 0, supply = 0, demand = inf
    p = 0.0
    history: List[Tuple[float, int, int]] = []
    best_entry: Optional[Tuple[float, int, int]] = None
    best_gap = float("inf")

    # Lines 4-14: increment price by epsilon until demand == supply
    while p <= max_price + 1e-12:
        total_demand = sum(requester_demand_at_price(r, p) for r in requesters)
        total_supply = sum(executor_supply_at_price(e, p) for e in executors)
        history.append((p, total_demand, total_supply))

        gap = abs(total_demand - total_supply)
        if gap < best_gap:
            best_gap = gap
            best_entry = (p, total_demand, total_supply)

        if total_demand == total_supply:
            return EquilibriumResult(
                equilibrium_price=p,
                demand=total_demand,
                supply=total_supply,
                exact_match=True,
                history=history,
            )

        # Since demand is non-increasing and supply is non-decreasing in p,
        # once total_supply > total_demand no higher price can equalize them.
        if total_supply > total_demand:
            break

        p = round(p + epsilon, 10)

    if best_entry is None:
        return EquilibriumResult(
            equilibrium_price=0.0, demand=0, supply=0, exact_match=True, history=history
        )
    bp, bd, bs = best_entry
    return EquilibriumResult(
        equilibrium_price=bp,
        demand=bd,
        supply=bs,
        exact_match=(bd == bs),
        history=history,
    )


def splitting_and_equilibrium_price(
    requesters: Sequence[Requester],
    executors: Sequence[Executor],
    epsilon: float = 3.0,
    seed: Optional[int] = None,
    split: Optional[SplitResult] = None,
) -> Dict[str, object]:
    """Run Algorithm 3 end-to-end: split into LSCZ/RSCZ and compute pL and pR."""
    part = split if split is not None else split_market(requesters, executors, seed=seed)
    eq_left = find_equilibrium_price(part.r_left, part.e_left, epsilon=epsilon)
    eq_right = find_equilibrium_price(part.r_right, part.e_right, epsilon=epsilon)
    return {
        "split": part,
        "left": eq_left,
        "right": eq_right,
        "p_left": eq_left.equilibrium_price,
        "p_right": eq_right.equilibrium_price,
    }
