"""Baseline algorithms compared in Section 5.1 of the ACF paper:

- SIDF* [43]: assigns each parcel to the feasible courier with the shortest incurred detour distance.
- ALNS [24]: Adaptive Large Neighborhood Search iteratively destroying and repairing part of the
  MRA matching to escape local optima and improve total social welfare.
"""

import copy
import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

from .alg1_bid_computation import _best_insertion_single, compute_bid_with_insertion, dist
from .alg3_mra import mra_assign
from .models import Assignment, Courier, Parcel, compute_social_welfare


def sidf_star_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    current_time: float = 0.0,
) -> List[Assignment]:
    """SIDF* baseline: assign each parcel to the feasible courier with minimum detour distance."""
    working: Dict[str, Courier] = {c.courier_id: copy.deepcopy(c) for c in couriers}
    assignments: List[Assignment] = []

    for parcel in parcels:
        best_detour = math.inf
        best_cid: Optional[str] = None
        best_insert_idx: Optional[int] = None

        for cid, courier in working.items():
            if parcel.weight > courier.capacity + 1e-9:
                continue
            _dd, ins_idx = _best_insertion_single(
                courier, parcel, current_time=current_time, use_ts_tree=False
            )
            if ins_idx is None:
                continue
            raw = [courier.location] + [pt for pt, _ in courier.schedule]
            if len(raw) == 1:
                incurred = dist(courier.location, parcel.location)
            else:
                incurred = (
                    dist(raw[ins_idx], parcel.location)
                    + dist(parcel.location, raw[ins_idx + 1])
                    - dist(raw[ins_idx], raw[ins_idx + 1])
                )
            if incurred < best_detour:
                best_detour = incurred
                best_cid = cid
                best_insert_idx = ins_idx

        if best_cid is not None and best_insert_idx is not None:
            winner = working[best_cid]
            bid, _ = compute_bid_with_insertion(
                winner, parcel, current_time=current_time, use_ts_tree=False
            )
            assignments.append(
                Assignment(
                    courier_id=best_cid,
                    target_id=parcel.parcel_id,
                    winning_bid=bid,
                    payment=bid,
                    fare=parcel.fare,
                    round_number=1,
                    num_parcels=1,
                )
            )
            winner.capacity -= parcel.weight
            winner.pick_up_parcels.append(parcel)
            winner.schedule.insert(best_insert_idx, (parcel.location, parcel.deadline))

    return assignments


def alns_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    iterations: int = 10,
    destroy_ratio: float = 0.25,
    seed: Optional[int] = 42,
    current_time: float = 0.0,
) -> List[Assignment]:
    """ALNS baseline: start from MRA, repeatedly destroy/repair a fraction of assignments."""
    rng = random.Random(seed)
    best_assignments = mra_assign(couriers, parcels, current_time=current_time, use_til=False)
    best_sw = compute_social_welfare(best_assignments)

    parcel_map = {p.parcel_id: p for p in parcels}
    current_assignments = list(best_assignments)

    for _ in range(iterations):
        if len(current_assignments) <= 1:
            break
        k_destroy = max(1, int(len(current_assignments) * destroy_ratio))
        destroyed_indices = set(rng.sample(range(len(current_assignments)), k_destroy))
        kept = [a for i, a in enumerate(current_assignments) if i not in destroyed_indices]

        # Rebuild state from kept assignments
        working: Dict[str, Courier] = {c.courier_id: copy.deepcopy(c) for c in couriers}
        assigned_pids = set()
        for a in kept:
            p = parcel_map[a.target_id]
            c = working[a.courier_id]
            _bid, ins = compute_bid_with_insertion(c, p, current_time=current_time, use_ts_tree=False)
            if ins is not None:
                c.capacity -= p.weight
                c.pick_up_parcels.append(p)
                c.schedule.insert(ins, (p.location, p.deadline))
            assigned_pids.add(p.parcel_id)

        unassigned = [p for p in parcels if p.parcel_id not in assigned_pids]
        repaired = mra_assign(list(working.values()), unassigned, current_time=current_time, use_til=False)
        candidate = kept + repaired
        cand_sw = compute_social_welfare(candidate)

        if cand_sw > best_sw + 1e-9:
            best_assignments = candidate
            best_sw = cand_sw
            current_assignments = candidate

    return best_assignments
