"""Algorithm 4 (ACF): Packing-Based Optimization (PBO)."""

import math
from typing import Dict, List, Sequence, Tuple

from .alg1_bid_computation import compute_package_bid, dist
from .models import Assignment, Courier, Package, Parcel


def pack_parcels(parcels: Sequence[Parcel], delta: float = 1.5) -> List[Package]:
    """Group nearby parcels into packages using distance threshold δ (Equation 10)."""
    packages: List[Package] = []
    for parcel in parcels:
        placed = False
        for pkg in packages:
            if dist(pkg.representative_location, parcel.location) <= delta:
                pkg.parcels.append(parcel)
                placed = True
                break
        if not placed:
            packages.append(Package(package_id=f"pkg_{len(packages)+1}", parcels=[parcel]))
    return packages


def pbo_assign(
    couriers: Sequence[Courier],
    parcels: Sequence[Parcel],
    delta: float = 1.5,
) -> Tuple[List[Assignment], List[Package]]:
    """Pack nearby parcels and run MRA-style assignment over packages."""
    packages = pack_parcels(parcels, delta=delta)
    capacities: Dict[str, float] = {c.courier_id: c.capacity for c in couriers}
    remaining_pkgs = {pkg.package_id: pkg for pkg in packages}

    edges: List[Tuple[float, str, str]] = []
    for pkg in packages:
        for courier in couriers:
            bid = compute_package_bid(courier, pkg)
            if math.isfinite(bid):
                edges.append((bid, courier.courier_id, pkg.package_id))

    assignments: List[Assignment] = []
    while remaining_pkgs and edges:
        edges.sort(key=lambda e: e[0])
        assigned_couriers = set()
        assigned_pkgs_round = set()

        bids_by_pkg: Dict[str, List[float]] = {}
        for bid, _cid, gid in edges:
            bids_by_pkg.setdefault(gid, []).append(bid)

        for bid, cid, gid in edges:
            if gid in assigned_pkgs_round or cid in assigned_couriers:
                continue
            pkg = remaining_pkgs.get(gid)
            if pkg is None or pkg.total_weight >= capacities[cid]:
                continue

            pkg_bids = bids_by_pkg[gid]
            payment = pkg_bids[1] if len(pkg_bids) > 1 else bid
            assignments.append(Assignment(courier_id=cid, target_id=gid, winning_bid=bid, payment=payment))
            capacities[cid] -= pkg.total_weight
            assigned_couriers.add(cid)
            assigned_pkgs_round.add(gid)
            remaining_pkgs.pop(gid, None)

        if not assigned_pkgs_round:
            break

        edges = [
            (bid, cid, gid)
            for bid, cid, gid in edges
            if gid in remaining_pkgs and remaining_pkgs[gid].total_weight < capacities[cid]
        ]

    return assignments, packages
