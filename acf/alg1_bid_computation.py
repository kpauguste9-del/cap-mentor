"""Algorithm 1 (ACF): Bid Computation under the MRV auction model (Section 3.2 & 4.1).

Implements:
  - Eq. (1): bid(c, τ) for sum(τ) == 1 and sum(τ) >= 2
  - Eq. (2): Δw_τ = 1 - w_τ / w̄_c
  - Eq. (3): Δd_τ = min_{1 <= i <= |S_c|-1} (1 - π(l_i, l_{i+1}) / (π(l_i, l_τ) + π(l_τ, l_{i+1})))
  - Eq. (4): pay(c_win, τ) = second-lowest bid when |C_τ| > 1
  - Eq. (11): bid(c, Γ^g) for a package of κ parcels
  - Theorem 2: upper bound on social welfare loss of PBO
  - TS-Tree integration for sub-schedule pruning (Algorithm 1, lines 3-5)
"""

import math
from typing import List, Optional, Sequence, Tuple

from .models import Courier, Package, Parcel, Point
from .ts_tree import TSTree


def dist(a: Point, b: Point) -> float:
    """Shortest path distance π(a, b) (Euclidean distance in 2D space)."""
    return math.hypot(b[0] - a[0], b[1] - a[1])


def single_bidder_bid(r0: float, mu: float, fare: float) -> float:
    """Eq. (1) when sum(τ) == 1: bid(c, τ) = r_0 + μ * f_τ."""
    return r0 + mu * fare


def compute_weight_ratio(parcel_weight: float, remaining_capacity: float) -> float:
    """Eq. (2): Δw_τ = 1 - w_τ / w̄_c."""
    if remaining_capacity <= 0:
        return math.inf
    return 1.0 - (parcel_weight / remaining_capacity)


def compute_detour_ratio(p_prev: Point, p_next: Point, p_target: Point) -> float:
    """Eq. (3) term: 1 - π(l_i, l_{i+1}) / (π(l_i, l_τ) + π(l_τ, l_{i+1}))."""
    base = dist(p_prev, p_next)
    via = dist(p_prev, p_target) + dist(p_target, p_next)
    if via <= 1e-12:
        return 0.0
    return max(0.0, 1.0 - base / via)


def _check_insertion_feasibility(
    courier: Courier,
    insert_points: Sequence[Tuple[Point, float]],
    insert_after_idx: int,
    current_time: float = 0.0,
) -> bool:
    """Check Definition 4 deadline constraints after inserting points after raw index i.

    raw = [(courier.location, courier.deadline)] + list(courier.schedule)
    """
    speed = max(courier.speed, 1e-9)
    raw: List[Tuple[Point, float]] = [(courier.location, courier.deadline)] + list(courier.schedule)
    new_route = raw[: insert_after_idx + 1] + list(insert_points) + raw[insert_after_idx + 1 :]

    t = current_time
    for k in range(1, len(new_route)):
        t += dist(new_route[k - 1][0], new_route[k][0]) / speed
        if t > new_route[k][1] + 1e-9:
            return False

    if math.isfinite(courier.deadline):
        t_return = t + dist(new_route[-1][0], courier.station_location) / speed
        if t_return > courier.deadline + 1e-9:
            return False

    return True


def _best_insertion_single(
    courier: Courier,
    parcel: Parcel,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    use_ts_tree: bool = True,
) -> Tuple[float, Optional[int]]:
    """Find minimum Δd_τ (Eq. 3) and best insertion index in courier.schedule."""
    speed = max(courier.speed, 1e-9)
    raw: List[Tuple[Point, float]] = [(courier.location, courier.deadline)] + list(courier.schedule)

    # Empty schedule: only one insertion point (index 0)
    if len(raw) == 1:
        arrival = current_time + dist(courier.location, parcel.location) / speed
        if arrival > parcel.deadline + 1e-9:
            return math.inf, None
        if math.isfinite(courier.deadline):
            if arrival + dist(parcel.location, courier.station_location) / speed > courier.deadline + 1e-9:
                return math.inf, None
        return 0.0, 0

    # Algorithm 1, lines 3-4: use TS-Tree to obtain affected sub-schedule S_c'
    candidate_indices: List[int]
    if use_ts_tree:
        tree = ts_tree if ts_tree is not None else TSTree.from_courier(courier, current_time=current_time)
        xi_tau = tree.compute_arrival_interval(
            courier, parcel.location, parcel.deadline, current_time=current_time
        )
        if xi_tau[0] > xi_tau[1] + 1e-9:
            return math.inf, None
        candidate_indices = [idx for idx in tree.get_parcels(xi_tau) if idx < len(raw) - 1]
        if not candidate_indices:
            candidate_indices = list(range(len(raw) - 1))
    else:
        candidate_indices = list(range(len(raw) - 1))

    best_delta_d = math.inf
    best_insert_idx: Optional[int] = None

    # Eq. (3): check consecutive pairs (l_i, l_{i+1}) for i in S_c'
    for i in candidate_indices:
        if not _check_insertion_feasibility(
            courier, [(parcel.location, parcel.deadline)], i, current_time=current_time
        ):
            continue
        dd = compute_detour_ratio(raw[i][0], raw[i + 1][0], parcel.location)
        if dd < best_delta_d:
            best_delta_d = dd
            best_insert_idx = i  # index in courier.schedule where parcel is inserted

    # Fallback: check full schedule if TS-Tree pruned all feasible slots
    if best_insert_idx is None and use_ts_tree and len(candidate_indices) < len(raw) - 1:
        for i in range(len(raw) - 1):
            if i in candidate_indices:
                continue
            if not _check_insertion_feasibility(
                courier, [(parcel.location, parcel.deadline)], i, current_time=current_time
            ):
                continue
            dd = compute_detour_ratio(raw[i][0], raw[i + 1][0], parcel.location)
            if dd < best_delta_d:
                best_delta_d = dd
                best_insert_idx = i

    return best_delta_d, best_insert_idx


def _best_insertion_package(
    courier: Courier,
    package: Package,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    use_ts_tree: bool = True,
) -> Tuple[float, Optional[int]]:
    """Insert an arbitrary route through the κ parcels of package Γ^g (Section 4.2.3)."""
    speed = max(courier.speed, 1e-9)
    raw: List[Tuple[Point, float]] = [(courier.location, courier.deadline)] + list(courier.schedule)
    pkg_points = [(p.location, p.deadline) for p in package.parcels]

    # Internal route length between the κ parcels in given (arbitrary) order
    internal_len = sum(
        dist(package.parcels[k].location, package.parcels[k + 1].location)
        for k in range(len(package.parcels) - 1)
    )
    first_loc = package.parcels[0].location
    last_loc = package.parcels[-1].location

    if len(raw) == 1:
        if not _check_insertion_feasibility(courier, pkg_points, 0, current_time=current_time):
            return math.inf, None
        return 0.0, 0

    candidate_indices: List[int]
    if use_ts_tree:
        tree = ts_tree if ts_tree is not None else TSTree.from_courier(courier, current_time=current_time)
        rep = package.representative_location
        xi_tau = tree.compute_arrival_interval(
            courier, rep, package.earliest_deadline, current_time=current_time
        )
        candidate_indices = [idx for idx in tree.get_parcels(xi_tau) if idx < len(raw) - 1]
        if not candidate_indices:
            candidate_indices = list(range(len(raw) - 1))
    else:
        candidate_indices = list(range(len(raw) - 1))

    best_delta_d = math.inf
    best_insert_idx: Optional[int] = None

    def _eval_slot(i: int) -> None:
        nonlocal best_delta_d, best_insert_idx
        if not _check_insertion_feasibility(courier, pkg_points, i, current_time=current_time):
            return
        base = dist(raw[i][0], raw[i + 1][0])
        via = dist(raw[i][0], first_loc) + internal_len + dist(last_loc, raw[i + 1][0])
        dd = 0.0 if via <= 1e-12 else max(0.0, 1.0 - base / via)
        if dd < best_delta_d:
            best_delta_d = dd
            best_insert_idx = i

    for i in candidate_indices:
        _eval_slot(i)

    if best_insert_idx is None and use_ts_tree and len(candidate_indices) < len(raw) - 1:
        for i in range(len(raw) - 1):
            if i not in candidate_indices:
                _eval_slot(i)

    return best_delta_d, best_insert_idx


def compute_bid_with_insertion(
    courier: Courier,
    parcel: Parcel,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    single_bidder: bool = False,
    use_ts_tree: bool = True,
) -> Tuple[float, Optional[int]]:
    """Algorithm 1: Compute bid(c, τ) and return (bid, best_insertion_index)."""
    # Line 2: check capacity constraint (w_τ <= w̄_c, matching Def. 4 & Example 2) and time feasibility
    if parcel.weight > courier.capacity + 1e-9:
        return math.inf, None

    travel_time = dist(courier.location, parcel.location) / max(courier.speed, 1e-9)
    if current_time + travel_time > parcel.deadline + 1e-9:
        return math.inf, None

    # Lines 3-5: TS-Tree lookup and minimum Δd_τ insertion
    delta_d, insert_idx = _best_insertion_single(
        courier, parcel, ts_tree=ts_tree, current_time=current_time, use_ts_tree=use_ts_tree
    )
    if insert_idx is None:
        return math.inf, None

    # Line 6: Invoke Eq. (1)
    if single_bidder:
        return single_bidder_bid(courier.r0, courier.mu, parcel.fare), insert_idx

    delta_w = compute_weight_ratio(parcel.weight, courier.capacity)  # Eq. (2): 1 - w_τ / w̄_c
    bid = courier.r0 + (courier.alpha * delta_w + courier.beta * delta_d) * courier.mu * parcel.fare
    return bid, insert_idx


def compute_bid(
    courier: Courier,
    parcel: Parcel,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    single_bidder: bool = False,
    use_ts_tree: bool = True,
) -> float:
    """Algorithm 1: Compute bid(c, τ) under the MRV auction model (Eq. 1-3)."""
    bid, _ = compute_bid_with_insertion(
        courier,
        parcel,
        ts_tree=ts_tree,
        current_time=current_time,
        single_bidder=single_bidder,
        use_ts_tree=use_ts_tree,
    )
    return bid


def compute_package_bid_with_insertion(
    courier: Courier,
    package: Package,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    single_bidder: bool = False,
    use_ts_tree: bool = True,
) -> Tuple[float, Optional[int]]:
    """Compute bid(c, Γ^g) (Eq. 11) and best insertion index for a package."""
    if package.total_weight > courier.capacity + 1e-9:
        return math.inf, None

    delta_d, insert_idx = _best_insertion_package(
        courier, package, ts_tree=ts_tree, current_time=current_time, use_ts_tree=use_ts_tree
    )
    if insert_idx is None:
        return math.inf, None

    if single_bidder:
        return package.kappa * courier.r0 + courier.mu * package.total_fare, insert_idx

    delta_w = compute_weight_ratio(package.total_weight, courier.capacity)
    bid = (
        package.kappa * courier.r0
        + (courier.alpha * delta_w + courier.beta * delta_d) * courier.mu * package.total_fare
    )
    return bid, insert_idx


def compute_package_bid(
    courier: Courier,
    package: Package,
    ts_tree: Optional[TSTree] = None,
    current_time: float = 0.0,
    single_bidder: bool = False,
    use_ts_tree: bool = True,
) -> float:
    """Compute bid(c, Γ^g) for a package of κ parcels (Equation 11 in ACF paper)."""
    bid, _ = compute_package_bid_with_insertion(
        courier,
        package,
        ts_tree=ts_tree,
        current_time=current_time,
        single_bidder=single_bidder,
        use_ts_tree=use_ts_tree,
    )
    return bid


def social_welfare_loss_bound(
    beta_c: float,
    mu: float,
    total_fare: float,
    kappa: int,
    delta: float,
    phi: float,
) -> float:
    """Theorem 2: Upper bound on social welfare loss of PBO = (β_c * μ * f_{Γ^g} / φ) * (κ + 1) * δ."""
    if phi <= 0:
        raise ValueError("phi must be strictly positive.")
    return (beta_c * mu * total_fare / phi) * (kappa + 1) * delta
