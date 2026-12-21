"""Algorithm 3 (ACF): Multi-Round Assignment (MRA)."""

import math
from typing import Dict, List, Sequence, Tuple

from .alg1_bid_computation import compute_bid
from .models import Assignment, Courier, Parcel


def mra_assign(couriers: Sequence[Courier], parcels: Sequence[Parcel]) -> List[Assignment]:
    """Assign parcels over multiple rounds using a sorted bipartite graph G of bids.

    Complexity: O(m * n * bid_cost + n * |L| * log|L|), where |L| <= m * n.
    """
    capacities: Dict[str, float] = {c.courier_id: c.capacity for c in couriers}
    remaining_parcels = {p.parcel_id: p for p in parcels}

    # Build bipartite graph G as list of (bid, courier_id, parcel_id)
    edges: List[Tuple[float, str, str]] = []
    for parcel in parcels:
        for courier in couriers:
            bid = compute_bid(courier, parcel)
            if math.isfinite(bid):
                edges.append((bid, courier.courier_id, parcel.parcel_id))

    assignments: List[Assignment] = []

    # Multi-round matching: each round assigns at most one parcel per available courier
    while remaining_parcels and edges:
        edges.sort(key=lambda e: e[0])
        assigned_couriers = set()
        assigned_parcels_round = set()
        next_edges: List[Tuple[float, str, str]] = []

        # Group second-best bids per parcel for Vickrey payment
        bids_by_parcel: Dict[str, List[float]] = {}
        for bid, _cid, pid in edges:
            bids_by_parcel.setdefault(pid, []).append(bid)

        for bid, cid, pid in edges:
            if pid in assigned_parcels_round or cid in assigned_couriers:
                continue
            parcel = remaining_parcels.get(pid)
            if parcel is None or parcel.weight >= capacities[cid]:
                continue

            parcel_bids = bids_by_parcel[pid]
            payment = parcel_bids[1] if len(parcel_bids) > 1 else bid
            assignments.append(Assignment(courier_id=cid, target_id=pid, winning_bid=bid, payment=payment))
            capacities[cid] -= parcel.weight
            assigned_couriers.add(cid)
            assigned_parcels_round.add(pid)
            remaining_parcels.pop(pid, None)

        if not assigned_parcels_round:
            break

        for bid, cid, pid in edges:
            if pid in remaining_parcels and remaining_parcels[pid].weight < capacities[cid]:
                next_edges.append((bid, cid, pid))
        edges = next_edges

    return assignments
