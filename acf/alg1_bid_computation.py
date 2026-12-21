"""Algorithm 1 (ACF): Bid Computation under the MRV auction model."""

import math
from typing import Tuple

from .models import Courier, Package, Parcel, Point


def dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _min_detour(courier: Courier, target_loc: Point) -> Tuple[float, float]:
    """Compute minimum detour distance and base route length for inserting target_loc."""
    if not courier.schedule:
        d = dist(courier.location, target_loc)
        return d, max(d, 1e-6)

    points = [courier.location] + [pt for pt, _t in courier.schedule]
    base_len = sum(dist(points[i], points[i + 1]) for i in range(len(points) - 1))
    base_len = max(base_len, 1e-6)

    best_detour = float("inf")
    for i in range(len(points) - 1):
        detour = dist(points[i], target_loc) + dist(target_loc, points[i + 1]) - dist(points[i], points[i + 1])
        if detour < best_detour:
            best_detour = detour
    # Also consider appending at the end
    end_detour = dist(points[-1], target_loc)
    best_detour = min(best_detour, end_detour)
    return max(0.0, best_detour), base_len


def compute_bid(courier: Courier, parcel: Parcel) -> float:
    """Compute bid(c, τ) for a single parcel.

    Returns math.inf if the courier cannot satisfy capacity or deadline constraints.
    """
    if parcel.weight >= courier.capacity:
        return math.inf

    travel_time = dist(courier.location, parcel.location) / max(courier.speed, 1e-6)
    if travel_time > parcel.deadline:
        return math.inf

    detour, base_len = _min_detour(courier, parcel.location)
    delta_w = (courier.capacity - parcel.weight) / max(courier.capacity, 1e-6)
    delta_d = detour / base_len
    return courier.r0 + (courier.alpha * (1.0 - delta_w) + courier.beta * delta_d) * courier.mu * parcel.fare


def compute_package_bid(courier: Courier, package: Package) -> float:
    """Compute bid(c, Γg) for a package of κ parcels (Equation 11 in ACF paper)."""
    if package.total_weight >= courier.capacity:
        return math.inf

    rep_loc = package.representative_location
    travel_time = dist(courier.location, rep_loc) / max(courier.speed, 1e-6)
    if travel_time > package.earliest_deadline:
        return math.inf

    detour, base_len = _min_detour(courier, rep_loc)
    kappa = len(package.parcels)
    delta_w = (courier.capacity - package.total_weight) / max(courier.capacity, 1e-6)
    delta_d = detour / base_len
    return kappa * courier.r0 + (courier.alpha * (1.0 - delta_w) + courier.beta * delta_d) * courier.mu * package.total_fare
