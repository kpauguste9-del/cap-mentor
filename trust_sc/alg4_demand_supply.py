"""Algorithm 4: Demand and supply calculation (eR, rR, pL).

Computes active demand of task requesters and active supply of task executors
in one sub-zone (e.g., RSCZ) using the equilibrium price determined in the
opposite sub-zone (e.g., pL from LSCZ).
"""

from dataclasses import dataclass
from typing import List, Sequence

from .alg3_splitting_equilibrium import executor_supply_at_price, requester_demand_at_price
from .models import Executor, Requester


@dataclass
class DemandSupplyResult:
    """Output of Algorithm 4."""

    total_demand: int
    total_supply: int
    active_requesters: List[Requester]  # r̃R
    active_executors: List[Executor]  # ẽR
    price: float


def calculate_demand_and_supply(
    executors: Sequence[Executor],
    requesters: Sequence[Requester],
    price: float,
) -> DemandSupplyResult:
    """Run Algorithm 4: Demand and supply calculation (eR, rR, pL).

    Args:
        executors: Executors in the target sub-zone (e.g., eR).
        requesters: Requesters in the target sub-zone (e.g., rR).
        price: Equilibrium price from the opposite sub-zone (e.g., pL).

    Returns:
        DemandSupplyResult with total demand dr(R), total supply se(R),
        active requesters r̃R, and active executors ẽR.
    """
    active_requesters: List[Requester] = []
    total_demand = 0

    # Lines 1-7: compute demand of each requester at price pL
    for req in requesters:
        d_i = requester_demand_at_price(req, price)
        if d_i > 0:
            active_requesters.append(req)
            total_demand += d_i

    active_executors: List[Executor] = []
    total_supply = 0

    # Lines 8-14: compute supply of each executor at price pL
    for exc in executors:
        s_i = executor_supply_at_price(exc, price)
        if s_i > 0:
            active_executors.append(exc)
            total_supply += s_i

    # Line 15: return total demand and total supply
    return DemandSupplyResult(
        total_demand=total_demand,
        total_supply=total_supply,
        active_requesters=active_requesters,
        active_executors=active_executors,
        price=price,
    )
