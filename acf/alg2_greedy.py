"""Algorithm 2 (ACF): Greedy Assignment with MRV second-price payment."""

import math
from typing import Dict, List, Sequence

from .alg1_bid_computation import compute_bid
from .models import Assignment, Courier, Parcel


def greedy_assign(couriers: Sequence[Courier], parcels: Sequence[Parcel]) -> List[Assignment]:
    """Assign each pick-up parcel greedily to the lowest-bidding feasible courier.

    Complexity: O(m * n * bid_cost)
    """
    capacities: Dict[str, float] = {c.courier_id: c.capacity for c in couriers}
    assignments: List[Assignment] = []

    for parcel in parcels:
        best_bid = math.inf
        second_bid = math.inf
        best_courier = None

        for courier in couriers:
            orig_cap = courier.capacity
            courier.capacity = capacities[courier.courier_id]
            bid = compute_bid(courier, parcel)
            courier.capacity = orig_cap

            if bid < best_bid:
                second_bid = best_bid
                best_bid = bid
                best_courier = courier
            elif bid < second_bid:
                second_bid = bid

        if best_courier is not None and math.isfinite(best_bid):
            payment = second_bid if math.isfinite(second_bid) else best_bid
            assignments.append(
                Assignment(
                    courier_id=best_courier.courier_id,
                    target_id=parcel.parcel_id,
                    winning_bid=best_bid,
                    payment=payment,
                )
            )
            capacities[best_courier.courier_id] -= parcel.weight

    return assignments
