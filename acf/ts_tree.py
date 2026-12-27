"""Time-aware Segment Tree (TS-Tree) for fast bid computation (Section 4.1, Fig. 2).

Each internal node e stores a time interval ξ_e = [ξ_e^-, ξ_e^+], representing the union
of feasible time intervals of all child schedule stops. Leaves correspond to consecutive
schedule stops so GetParcels(ξ_τ, S_c, tr) retrieves the minimal overlapping sub-schedule S_c'.
"""

import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from .models import Courier, Point


def _dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


@dataclass
class ScheduleStop:
    """A single point along courier schedule S_c with feasible time window [earliest, latest]."""

    index: int
    location: Point
    deadline: float
    earliest: float
    latest: float


@dataclass
class _TSTreeNode:
    xi_min: float
    xi_max: float
    left: Optional["_TSTreeNode"] = None
    right: Optional["_TSTreeNode"] = None
    stop_indices: List[int] = field(default_factory=list)


def compute_schedule_time_windows(
    courier: Courier,
    current_time: float = 0.0,
) -> List[ScheduleStop]:
    """Compute earliest arrival and latest feasible departure time for each stop in S_c.

    Stop 0 is the courier's current location at current_time; stops 1..k are courier.schedule.
    """
    speed = max(courier.speed, 1e-9)
    raw: List[Tuple[Point, float]] = [(courier.location, courier.deadline)] + list(courier.schedule)
    n = len(raw)

    # Forward pass: earliest arrival times
    earliest = [current_time] * n
    for i in range(1, n):
        travel = _dist(raw[i - 1][0], raw[i][0]) / speed
        earliest[i] = earliest[i - 1] + travel

    # Backward pass: latest feasible departure/arrival times
    latest = [raw[i][1] for i in range(n)]
    if math.isfinite(courier.deadline) and n >= 1:
        return_time = _dist(raw[-1][0], courier.station_location) / speed
        latest[-1] = min(latest[-1], courier.deadline - return_time)
    for i in range(n - 2, -1, -1):
        travel = _dist(raw[i][0], raw[i + 1][0]) / speed
        latest[i] = min(latest[i], latest[i + 1] - travel)

    return [
        ScheduleStop(
            index=i,
            location=raw[i][0],
            deadline=raw[i][1],
            earliest=earliest[i],
            latest=latest[i],
        )
        for i in range(n)
    ]


class TSTree:
    """Binary time-aware segment tree built over a courier's schedule S_c."""

    def __init__(self, stops: List[ScheduleStop]) -> None:
        self.stops: List[ScheduleStop] = stops
        self.root: Optional[_TSTreeNode] = self._build(0, len(stops) - 1) if stops else None

    @classmethod
    def from_courier(cls, courier: Courier, current_time: float = 0.0) -> "TSTree":
        stops = compute_schedule_time_windows(courier, current_time=current_time)
        return cls(stops)

    def _build(self, lo: int, hi: int) -> _TSTreeNode:
        if lo == hi:
            stop = self.stops[lo]
            # An insertion slot starting at stop lo spans up to next stop if available
            xi_min = stop.earliest
            xi_max = stop.latest
            if lo + 1 < len(self.stops):
                xi_max = max(xi_max, self.stops[lo + 1].latest)
            return _TSTreeNode(xi_min=xi_min, xi_max=xi_max, stop_indices=[lo])

        mid = (lo + hi) // 2
        left = self._build(lo, mid)
        right = self._build(mid + 1, hi)
        return _TSTreeNode(
            xi_min=min(left.xi_min, right.xi_min),
            xi_max=max(left.xi_max, right.xi_max),
            left=left,
            right=right,
        )

    def get_parcels(self, xi_tau: Tuple[float, float]) -> List[int]:
        """Retrieve candidate stop indices whose time intervals overlap ξ_τ (top-down)."""
        if self.root is None:
            return []
        lo, hi = xi_tau
        out: List[int] = []
        self._query(self.root, lo, hi, out)
        return sorted(out)

    def _query(self, node: _TSTreeNode, lo: float, hi: float, out: List[int]) -> None:
        # Interval overlap check: [node.xi_min, node.xi_max] ∩ [lo, hi] != ∅
        if node.xi_max < lo or node.xi_min > hi:
            return
        if node.left is None and node.right is None:
            out.extend(node.stop_indices)
            return
        if node.left is not None:
            self._query(node.left, lo, hi, out)
        if node.right is not None:
            self._query(node.right, lo, hi, out)

    def compute_arrival_interval(
        self,
        courier: Courier,
        target_loc: Point,
        target_deadline: float,
        current_time: float = 0.0,
    ) -> Tuple[float, float]:
        """Dual-search style feasible arrival interval ξ_τ = [earliest, latest] at l_τ."""
        speed = max(courier.speed, 1e-9)
        earliest_arrival = current_time + _dist(courier.location, target_loc) / speed
        latest_arrival = target_deadline
        if math.isfinite(courier.deadline):
            back = _dist(target_loc, courier.station_location) / speed
            latest_arrival = min(latest_arrival, courier.deadline - back)
        return (earliest_arrival, latest_arrival)
