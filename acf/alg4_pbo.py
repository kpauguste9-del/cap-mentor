"""Algorithm 4 (ACF): Packing-Based Optimization (PBO) (Section 4.2.3, Eq. 10-11, p. 9)."""

import copy
import math
import time
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .alg1_bid_computation import compute_package_bid_with_insertion, dist
from .models import Assignment, Courier, Package, Parcel
from .til_index import TILIndex
from .ts_tree import TSTree


def pack_parcels(parcels: Sequence[Parcel], delta: float = 1.5) -> List[Package]:
    """Pack parcels into packages Γ^G using pairwise distance condition Eq. (10):

    π(l_{τ_i}, l_{τ_j}) <= δ for all τ_i != τ_j in the same package Γ^g.
    """
    packages: List[Package] = []
    for parcel in parcels:
        placed = False
        for pkg in packages:
            if all(dist(existing.location, parcel.location) <= delta + 1e-12 for existing in pkg.parcels):
                pkg.parcels.append(parcel)
                placed = True
                break
        if not placed:
            packages.append(Package(package_id=f"pkg_{len(packages) + 1}", parcels=[parcel]))
    return packages


def pbo_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    delta: float = 1.5,
    current_time: float = 0.0,
    use_til: bool = True,
    use_ts_tree: bool = True,
    cell_size: float = 2.0,
) -> Tuple[List[Assignment], List[Package]]:
    """Run Algorithm 4 (PBO): pairwise packing + TIL + MRA loop with bid recomputation."""
    # Lines 2-9: build package set Γ^G using Eq. (10)
    packages = pack_parcels(parcels, delta=delta)
    pkg_map: Dict[str, Package] = {pkg.package_id: pkg for pkg in packages}
    remaining_pkgs: Set[str] = set(pkg_map.keys())

    working: Dict[str, Courier] = {c.courier_id: copy.deepcopy(c) for c in couriers}
    trees: Dict[str, TSTree] = {
        cid: TSTree.from_courier(c, current_time=current_time) for cid, c in working.items()
    }

    # Line 10: TIL index over package representative locations
    til: Optional[TILIndex] = None
    target_cells = None
    if use_til:
        til = TILIndex(cell_size=cell_size)
        pseudo_parcels = [
            Parcel(pkg.package_id, pkg.representative_location, pkg.total_weight, pkg.earliest_deadline, pkg.total_fare)
            for pkg in packages
        ]
        target_cells = {til.cell_of(p.location) for p in pseudo_parcels}
        til.build(list(working.values()), parcels=pseudo_parcels, current_time=current_time)
        candidate_pairs = til.query_all_pairs(pseudo_parcels, list(working.values()), current_time=current_time)
    else:
        candidate_pairs = [(c.courier_id, pkg.package_id) for pkg in packages for c in working.values()]

    # Lines 11-14: compute package bids (Eq. 11) and build bipartite graph G
    graph: Dict[Tuple[str, str], Tuple[float, Optional[int]]] = {}
    for cid, gid in candidate_pairs:
        bid, insert_idx = compute_package_bid_with_insertion(
            working[cid],
            pkg_map[gid],
            ts_tree=trees[cid],
            current_time=current_time,
            use_ts_tree=use_ts_tree,
        )
        if math.isfinite(bid) and insert_idx is not None:
            graph[(cid, gid)] = (bid, insert_idx)

    assignments: List[Assignment] = []
    round_idx = 0

    # Lines 15-23: MRA loop over packages
    while graph and remaining_pkgs:
        round_idx += 1

        bids_by_pkg: Dict[str, List[Tuple[float, str]]] = {}
        for (cid, gid), (bid, _ins) in graph.items():
            bids_by_pkg.setdefault(gid, []).append((bid, cid))
        for gid in bids_by_pkg:
            bids_by_pkg[gid].sort(key=lambda x: (x[0], x[1]))

        sorted_entries = sorted(
            ((bid, cid, gid, ins) for (cid, gid), (bid, ins) in graph.items()),
            key=lambda x: (x[0], x[2], x[1]),
        )

        used_couriers_round: Set[str] = set()
        assigned_pkgs_round: Set[str] = set()
        chosen_insertions: Dict[str, Tuple[Package, int]] = {}

        for bid, cid, gid, ins_idx in sorted_entries:
            if gid in assigned_pkgs_round or cid in used_couriers_round:
                continue

            pkg_bids = bids_by_pkg[gid]
            lowest_bid = pkg_bids[0][0]
            # Line 19: only assign if e.bid(c, Γ^g) is the lowest bid for e.Γ^g in G
            if bid > lowest_bid + 1e-12:
                continue

            pkg = pkg_map[gid]
            winner = working[cid]
            if len(pkg_bids) == 1:
                std_rev = pkg.kappa * winner.r0 + winner.mu * pkg.total_fare
                winning_bid = std_rev
                payment = std_rev
            else:
                winning_bid = bid
                payment = pkg_bids[1][0]

            assignments.append(
                Assignment(
                    courier_id=cid,
                    target_id=gid,
                    winning_bid=winning_bid,
                    payment=payment,
                    fare=pkg.total_fare,
                    round_number=round_idx,
                    num_parcels=pkg.kappa,
                )
            )
            assigned_pkgs_round.add(gid)
            used_couriers_round.add(cid)
            chosen_insertions[cid] = (pkg, ins_idx if ins_idx is not None else 0)

        if not assigned_pkgs_round:
            break

        remaining_pkgs -= assigned_pkgs_round

        # Line 23: update winning couriers' capacity, schedule, TS-Tree, TIL, and recompute bids
        for cid in used_couriers_round:
            pkg, ins_idx = chosen_insertions[cid]
            winner = working[cid]
            winner.capacity -= pkg.total_weight
            winner.pick_up_parcels.extend(pkg.parcels)
            for offset, p in enumerate(pkg.parcels):
                winner.schedule.insert(ins_idx + offset, (p.location, p.deadline))
            trees[cid] = TSTree.from_courier(winner, current_time=current_time)
            if til is not None:
                til.update_courier(winner, current_time=current_time, candidate_cells=target_cells)

        if not remaining_pkgs:
            break

        new_graph: Dict[Tuple[str, str], Tuple[float, Optional[int]]] = {
            (cid, gid): val
            for (cid, gid), val in graph.items()
            if gid in remaining_pkgs and cid not in used_couriers_round
        }
        for cid in used_couriers_round:
            courier = working[cid]
            if courier.capacity <= 1e-9:
                continue
            for gid in remaining_pkgs:
                pkg = pkg_map[gid]
                if til is not None:
                    cands = til.query_candidates(
                        pkg.representative_location,
                        pkg.earliest_deadline,
                        {cid: courier},
                        current_time=current_time,
                    )
                    if cid not in cands:
                        continue
                bid, insert_idx = compute_package_bid_with_insertion(
                    courier,
                    pkg,
                    ts_tree=trees[cid],
                    current_time=current_time,
                    use_ts_tree=use_ts_tree,
                )
                if math.isfinite(bid) and insert_idx is not None:
                    new_graph[(cid, gid)] = (bid, insert_idx)
        graph = new_graph

    return assignments, packages
