"""Algorithm 2 (ACF): Greedy Assignment with MRV payment (Eq. 1 & 4, p. 7)."""

import copy
import math
from typing import Dict, List, Optional, Sequence, Tuple

from .alg1_bid_computation import compute_bid_with_insertion, single_bidder_bid
from .models import Assignment, Courier, Parcel
from .ts_tree import TSTree


def greedy_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    current_time: float = 0.0,
    use_ts_tree: bool = True,
) -> List[Assignment]:
    """Run Algorithm 2: assign each pick-up parcel to the lowest-bidding feasible courier.

    Does not mutate the caller's Courier objects. Updates internal copies of remaining
    capacity, schedule S_c, and TS-Tree after each assignment.

    Complexity: O(m * n * (log|S_c| + |S_c'|))
    """
    working: Dict[str, Courier] = {c.courier_id: copy.deepcopy(c) for c in couriers}
    trees: Dict[str, TSTree] = {
        cid: TSTree.from_courier(c, current_time=current_time) for cid, c in working.items()
    }
    assignments: List[Assignment] = []

    for parcel in parcels:
        # Lines 3-7: compute bid(c, τ) for every feasible courier
        feasible: List[Tuple[float, str, Optional[int]]] = []
        for cid, courier in working.items():
            bid, insert_idx = compute_bid_with_insertion(
                courier,
                parcel,
                ts_tree=trees[cid],
                current_time=current_time,
                use_ts_tree=use_ts_tree,
            )
            if math.isfinite(bid) and insert_idx is not None:
                feasible.append((bid, cid, insert_idx))

        # Lines 8-10: select winner and MRV payment
        if feasible:
            feasible.sort(key=lambda item: (item[0], item[1]))
            best_bid, win_cid, win_insert_idx = feasible[0]
            winner = working[win_cid]

            if len(feasible) == 1:
                # Eq. (1): sum(τ) == 1 -> standard revenue r_0 + μ * f_τ
                std_rev = single_bidder_bid(winner.r0, winner.mu, parcel.fare)
                winning_bid = std_rev
                payment = std_rev
            else:
                # Eq. (4): pay(c_win, τ) = second-lowest bid
                winning_bid = best_bid
                payment = feasible[1][0]

            assignments.append(
                Assignment(
                    courier_id=win_cid,
                    target_id=parcel.parcel_id,
                    winning_bid=winning_bid,
                    payment=payment,
                    fare=parcel.fare,
                    round_number=1,
                    num_parcels=1,
                )
            )

            # Update winner's capacity, schedule, and TS-Tree
            winner.capacity -= parcel.weight
            winner.pick_up_parcels.append(parcel)
            winner.schedule.insert(win_insert_idx, (parcel.location, parcel.deadline))  # type: ignore[arg-type]
            trees[win_cid] = TSTree.from_courier(winner, current_time=current_time)

    return assignments
