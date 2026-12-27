"""Time-bounded Inverted List (TIL) index (Section 4.2.2, Fig. 4 & 6, Def. 10, Eq. 8-9)."""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .models import Courier, Parcel, Point

GridCell = Tuple[int, int]


def _dist(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


@dataclass(frozen=True)
class TILEntry:
    """Entry stored in a TIL grid cell: (courier_id, t_g-, t_g+)."""

    courier_id: str
    t_earliest: float  # Eq. (8): t_c^{g-} = t_n + t_min(l_c, g)
    t_latest: float  # Eq. (9): t_c^{g+} = t_c - t_min(l_h, g)


class TILIndex:
    """Grid-based Time-bounded Inverted List mapping grid cells to reachable couriers."""

    def __init__(self, cell_size: float = 2.0) -> None:
        if cell_size <= 0:
            raise ValueError("cell_size must be strictly positive.")
        self.cell_size = cell_size
        self.cells: Dict[GridCell, Dict[str, TILEntry]] = {}
        self.courier_cells: Dict[str, Set[GridCell]] = {}

    def cell_of(self, point: Point) -> GridCell:
        return (math.floor(point[0] / self.cell_size), math.floor(point[1] / self.cell_size))

    def _cell_min_dist(self, point: Point, cell: GridCell) -> float:
        """Minimum Euclidean distance from a point to any point inside a grid cell."""
        x0 = cell[0] * self.cell_size
        x1 = x0 + self.cell_size
        y0 = cell[1] * self.cell_size
        y1 = y0 + self.cell_size
        dx = max(x0 - point[0], 0.0, point[0] - x1)
        dy = max(y0 - point[1], 0.0, point[1] - y1)
        return math.hypot(dx, dy)

    def _reachable_cells_for_courier(
        self,
        courier: Courier,
        current_time: float = 0.0,
        candidate_cells: Optional[Set[GridCell]] = None,
    ) -> Dict[GridCell, TILEntry]:
        """Compute Definition 10 reachable area Π_c and time intervals Ω_c^g (Eq. 8-9)."""
        speed = max(courier.speed, 1e-9)
        entries: Dict[GridCell, TILEntry] = {}

        if not math.isfinite(courier.deadline):
            # When returning deadline t_c is unbounded, index all relevant cells
            target_cells = candidate_cells if candidate_cells is not None else {self.cell_of(courier.location)}
            for cell in target_cells:
                t_earliest = current_time + self._cell_min_dist(courier.location, cell) / speed
                entries[cell] = TILEntry(courier.courier_id, t_earliest, math.inf)
            return entries

        remaining_time = courier.deadline - current_time
        if remaining_time < 0:
            return entries
        max_radius = remaining_time * speed

        if candidate_cells is not None:
            for cell in candidate_cells:
                t_earliest = current_time + self._cell_min_dist(courier.location, cell) / speed
                t_latest = courier.deadline - self._cell_min_dist(courier.station_location, cell) / speed
                if t_earliest <= t_latest:
                    entries[cell] = TILEntry(courier.courier_id, t_earliest, t_latest)
            return entries

        # Enumerate cells within the disk around each schedule point (Fig. 6)
        anchors: List[Point] = [courier.location] + [pt for pt, _ in courier.schedule]
        r_cells = math.ceil(max_radius / self.cell_size)
        seen: Set[GridCell] = set()
        for pt in anchors:
            cx, cy = self.cell_of(pt)
            for gx in range(cx - r_cells, cx + r_cells + 1):
                for gy in range(cy - r_cells, cy + r_cells + 1):
                    cell = (gx, gy)
                    if cell in seen:
                        continue
                    seen.add(cell)
                    if self._cell_min_dist(pt, cell) <= max_radius:
                        t_earliest = current_time + self._cell_min_dist(courier.location, cell) / speed
                        t_latest = courier.deadline - self._cell_min_dist(courier.station_location, cell) / speed
                        if t_earliest <= t_latest:
                            entries[cell] = TILEntry(courier.courier_id, t_earliest, t_latest)
        return entries

    def build(
        self,
        couriers: Sequence[Courier],
        parcels: Optional[Sequence[Parcel]] = None,
        current_time: float = 0.0,
    ) -> None:
        """Build the TIL index for a set of couriers (optionally restricted to parcel cells)."""
        self.cells.clear()
        self.courier_cells.clear()
        target_cells = {self.cell_of(p.location) for p in parcels} if parcels is not None else None
        for courier in couriers:
            self.update_courier(courier, current_time=current_time, candidate_cells=target_cells)

    def update_courier(
        self,
        courier: Courier,
        current_time: float = 0.0,
        candidate_cells: Optional[Set[GridCell]] = None,
    ) -> None:
        """Update a courier's reachable area in the TIL index (e.g., after winning a parcel)."""
        self.remove_courier(courier.courier_id)
        entries = self._reachable_cells_for_courier(
            courier, current_time=current_time, candidate_cells=candidate_cells
        )
        self.courier_cells[courier.courier_id] = set(entries.keys())
        for cell, entry in entries.items():
            self.cells.setdefault(cell, {})[courier.courier_id] = entry

    def remove_courier(self, courier_id: str, cell: Optional[GridCell] = None) -> None:
        """Remove a courier from a specific grid cell or from all cells in the TIL index."""
        if cell is not None:
            bucket = self.cells.get(cell)
            if bucket is not None:
                bucket.pop(courier_id, None)
                if not bucket:
                    self.cells.pop(cell, None)
            if courier_id in self.courier_cells:
                self.courier_cells[courier_id].discard(cell)
            return

        for c in self.courier_cells.pop(courier_id, set()):
            bucket = self.cells.get(c)
            if bucket is not None:
                bucket.pop(courier_id, None)
                if not bucket:
                    self.cells.pop(c, None)

    def query_candidates(
        self,
        location: Point,
        deadline: float,
        couriers_by_id: Dict[str, Courier],
        current_time: float = 0.0,
    ) -> List[str]:
        """Return courier IDs whose TIL time interval Ω_c^g overlaps [t_τ^-, t_τ]."""
        cell = self.cell_of(location)
        bucket = self.cells.get(cell)
        if not bucket:
            return []

        # Earliest pick-up time t_τ^- = t_n + min_{c'} dist(l_{c'}, l_τ) / speed_{c'}
        t_tau_earliest = min(
            (
                current_time + _dist(c.location, location) / max(c.speed, 1e-9)
                for c in couriers_by_id.values()
            ),
            default=current_time,
        )
        if t_tau_earliest > deadline:
            return []

        candidates: List[str] = []
        for cid, entry in bucket.items():
            # Interval overlap: [entry.t_earliest, entry.t_latest] ∩ [t_tau_earliest, deadline] != ∅
            if entry.t_earliest <= deadline and entry.t_latest >= t_tau_earliest:
                candidates.append(cid)
        return candidates

    def query_all_pairs(
        self,
        parcels: Sequence[Parcel],
        couriers: Sequence[Courier],
        current_time: float = 0.0,
    ) -> List[Tuple[str, str]]:
        """Find all candidate (courier_id, parcel_id) pairs M' via the TIL index."""
        couriers_by_id = {c.courier_id: c for c in couriers}
        pairs: List[Tuple[str, str]] = []
        for parcel in parcels:
            for cid in self.query_candidates(
                parcel.location, parcel.deadline, couriers_by_id, current_time=current_time
            ):
                pairs.append((cid, parcel.parcel_id))
        return pairs

    def entry_count(self) -> int:
        """Total number of indexed (cell, courier) entries (proxy for memory cost, Table 4)."""
        return sum(len(bucket) for bucket in self.cells.values())

    def estimated_memory_bytes(self) -> int:
        """Rough memory estimate in bytes for the TIL structure (Table 4)."""
        return self.entry_count() * 64 + len(self.cells) * 48
