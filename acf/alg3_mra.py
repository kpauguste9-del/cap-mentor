"""Algorithm 3 (ACF): Multi-Round Assignment (MRA) with TIL index & TS-Tree (p. 8)."""

import copy
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

from .alg1_bid_computation import compute_bid_with_insertion, single_bidder_bid
from .models import Assignment, Courier, Parcel
from .til_index import TILIndex
from .ts_tree import TSTree


@dataclass
class MRAStats:
    """Optional diagnostics returned by mra_assign_with_stats."""

    assignments: List[Assignment]
    rounds_history: List[List[Assignment]] = field(default_factory=list)
    til_memory_bytes: int = 0
    til_update_time_ms: float = 0.0
    candidate_pairs_initial: int = 0


def mra_assign_with_stats(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    current_time: float = 0.0,
    use_til: bool = True,
    use_ts_tree: bool = True,
    cell_size: float = 2.0,
    bid_matrix_provider: Optional[
        Callable[[int, Set[str], Set[str]], Dict[Tuple[str, str], float]]
    ] = None,
) -> MRAStats:
    """Run Algorithm 3 (MRA) faithfully following lines 1-16 (p. 8).

    Key properties matching the paper:
      - Line 2: candidate pairs M' obtained via TIL index (when use_til=True).
      - Line 11: an entry e is added to M ONLY IF e.bid(c, τ) is the lowest bid for e.τ in G;
        otherwise it is deferred to the next round (reproducing Example 2 / Fig. 5, Round 2!).
      - Line 15: after each round, bids for couriers who won a parcel are recomputed using
        their updated remaining capacity, schedule S_c, TS-Tree, and TIL index.
    """
    working: Dict[str, Courier] = {c.courier_id: copy.deepcopy(c) for c in couriers}
    parcel_map: Dict[str, Parcel] = {p.parcel_id: p for p in parcels}
    remaining_parcels: Set[str] = set(parcel_map.keys())
    trees: Dict[str, TSTree] = {
        cid: TSTree.from_courier(c, current_time=current_time) for cid, c in working.items()
    }

    til_update_ms = 0.0
    til: Optional[TILIndex] = None
    target_cells = None
    if use_til and bid_matrix_provider is None:
        t0 = time.perf_counter()
        til = TILIndex(cell_size=cell_size)
        target_cells = {til.cell_of(p.location) for p in parcels}
        til.build(list(working.values()), parcels=parcels, current_time=current_time)
        til_update_ms += (time.perf_counter() - t0) * 1000.0

    # Lines 2-6: construct bipartite graph G = {(cid, pid): (bid, insert_idx)}
    graph: Dict[Tuple[str, str], Tuple[float, Optional[int]]] = {}
    if bid_matrix_provider is not None:
        initial_matrix = bid_matrix_provider(1, set(working.keys()), set(remaining_parcels))
        for (cid, pid), bid in initial_matrix.items():
            if math.isfinite(bid):
                graph[(cid, pid)] = (bid, 0)
        initial_candidates = len(initial_matrix)
    else:
        if til is not None:
            candidate_pairs = til.query_all_pairs(parcels, list(working.values()), current_time=current_time)
        else:
            candidate_pairs = [(c.courier_id, p.parcel_id) for p in parcels for c in working.values()]
        initial_candidates = len(candidate_pairs)

        for cid, pid in candidate_pairs:
            bid, insert_idx = compute_bid_with_insertion(
                working[cid],
                parcel_map[pid],
                ts_tree=trees[cid],
                current_time=current_time,
                use_ts_tree=use_ts_tree,
            )
            if math.isfinite(bid) and insert_idx is not None:
                graph[(cid, pid)] = (bid, insert_idx)

    assignments: List[Assignment] = []
    rounds_history: List[List[Assignment]] = []
    round_idx = 0

    # Lines 7-15: multi-round assignment
    while graph and remaining_parcels:
        round_idx += 1

        # Precompute per-parcel sorted bids in G (for line 11 & Eq. 4 payment)
        bids_by_parcel: Dict[str, List[Tuple[float, str]]] = {}
        for (cid, pid), (bid, _ins) in graph.items():
            bids_by_parcel.setdefault(pid, []).append((bid, cid))
        for pid in bids_by_parcel:
            bids_by_parcel[pid].sort(key=lambda x: (x[0], x[1]))

        # Line 8: sort all entries of G in ascending order of bid(c, τ)
        sorted_entries = sorted(
            ((bid, cid, pid, ins) for (cid, pid), (bid, ins) in graph.items()),
            key=lambda x: (x[0], x[2], x[1]),
        )

        # Lines 9-14: inner loop over L
        used_couriers_round: Set[str] = set()
        assigned_parcels_round: Set[str] = set()
        round_assignments: List[Assignment] = []
        chosen_insertions: Dict[str, Tuple[Parcel, int]] = {}

        for bid, cid, pid, ins_idx in sorted_entries:
            if pid in assigned_parcels_round or cid in used_couriers_round:
                continue

            parcel_bids = bids_by_parcel[pid]
            lowest_bid = parcel_bids[0][0]

            # Line 11: ONLY assign if e.bid(c, τ) is the lowest bid for e.τ in G!
            if bid > lowest_bid + 1e-12:
                continue

            parcel = parcel_map[pid]
            winner = working[cid]
            if len(parcel_bids) == 1:
                std_rev = single_bidder_bid(winner.r0, winner.mu, parcel.fare)
                winning_bid = std_rev
                payment = std_rev
            else:
                winning_bid = bid
                payment = parcel_bids[1][0]

            asn = Assignment(
                courier_id=cid,
                target_id=pid,
                winning_bid=winning_bid,
                payment=payment,
                fare=parcel.fare,
                round_number=round_idx,
                num_parcels=1,
            )
            assignments.append(asn)
            round_assignments.append(asn)
            assigned_parcels_round.add(pid)
            used_couriers_round.add(cid)
            chosen_insertions[cid] = (parcel, ins_idx if ins_idx is not None else 0)

        if not round_assignments:
            break

        rounds_history.append(round_assignments)
        remaining_parcels -= assigned_parcels_round

        # Line 15: Update G based on M (remove assigned parcels & recompute bids of assigned couriers)
        for cid in used_couriers_round:
            parcel, ins_idx = chosen_insertions[cid]
            winner = working[cid]
            winner.capacity -= parcel.weight
            winner.pick_up_parcels.append(parcel)
            winner.schedule.insert(ins_idx, (parcel.location, parcel.deadline))
            trees[cid] = TSTree.from_courier(winner, current_time=current_time)
            if til is not None:
                t0 = time.perf_counter()
                til.update_courier(winner, current_time=current_time, candidate_cells=target_cells)
                til_update_ms += (time.perf_counter() - t0) * 1000.0

        if not remaining_parcels:
            break

        if bid_matrix_provider is not None:
            next_matrix = bid_matrix_provider(
                round_idx + 1, set(working.keys()), set(remaining_parcels)
            )
            graph = {
                (cid, pid): (bid, 0)
                for (cid, pid), bid in next_matrix.items()
                if pid in remaining_parcels and math.isfinite(bid)
            }
        else:
            # Remove assigned parcels and old edges of updated couriers
            new_graph: Dict[Tuple[str, str], Tuple[float, Optional[int]]] = {
                (cid, pid): val
                for (cid, pid), val in graph.items()
                if pid in remaining_parcels and cid not in used_couriers_round
            }
            # Recompute bids ONLY for couriers who received a parcel in this round
            for cid in used_couriers_round:
                courier = working[cid]
                if courier.capacity <= 1e-9:
                    continue
                for pid in remaining_parcels:
                    parcel = parcel_map[pid]
                    if til is not None:
                        cands = til.query_candidates(
                            parcel.location, parcel.deadline, {cid: courier}, current_time=current_time
                        )
                        if cid not in cands:
                            continue
                    bid, insert_idx = compute_bid_with_insertion(
                        courier,
                        parcel,
                        ts_tree=trees[cid],
                        current_time=current_time,
                        use_ts_tree=use_ts_tree,
                    )
                    if math.isfinite(bid) and insert_idx is not None:
                        new_graph[(cid, pid)] = (bid, insert_idx)
            graph = new_graph

    return MRAStats(
        assignments=assignments,
        rounds_history=rounds_history,
        til_memory_bytes=til.estimated_memory_bytes() if til is not None else 0,
        til_update_time_ms=til_update_ms,
        candidate_pairs_initial=initial_candidates,
    )


def mra_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    current_time: float = 0.0,
    use_til: bool = True,
    use_ts_tree: bool = True,
    cell_size: float = 2.0,
) -> List[Assignment]:
    """Run Algorithm 3 (MRA) and return the final assignment list M."""
    return mra_assign_with_stats(
        couriers,
        parcels,
        current_time=current_time,
        use_til=use_til,
        use_ts_tree=use_ts_tree,
        cell_size=cell_size,
    ).assignments
