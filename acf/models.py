"""Data models for the ACF (Auction-based Crowdsourced First and Last Mile) problem."""

from dataclasses import dataclass, field
from typing import List, Tuple

Point = Tuple[float, float]


@dataclass(frozen=True)
class Parcel:
    """A pick-up parcel submitted by a customer."""

    parcel_id: str
    location: Point
    weight: float
    deadline: float
    fare: float


@dataclass
class Courier:
    """A courier currently delivering drop-off parcels along a schedule Sc."""

    courier_id: str
    location: Point
    capacity: float  # Remaining unoccupied capacity wc
    schedule: List[Tuple[Point, float]] = field(default_factory=list)  # (location, arrival_time)
    alpha: float = 0.5  # Weight on unoccupied capacity ratio
    beta: float = 0.5  # Weight on detour ratio
    r0: float = 1.0  # Base pick-up cost
    mu: float = 1.0  # Scaling factor relative to fare
    speed: float = 1.0


@dataclass
class Package:
    """A group of nearby parcels packed together in PBO (Algorithm 4)."""

    package_id: str
    parcels: List[Parcel]

    @property
    def total_weight(self) -> float:
        return sum(p.weight for p in self.parcels)

    @property
    def total_fare(self) -> float:
        return sum(p.fare for p in self.parcels)

    @property
    def representative_location(self) -> Point:
        n = len(self.parcels)
        return (
            sum(p.location[0] for p in self.parcels) / n,
            sum(p.location[1] for p in self.parcels) / n,
        )

    @property
    def earliest_deadline(self) -> float:
        return min(p.deadline for p in self.parcels)


@dataclass(frozen=True)
class Assignment:
    """A winning courier-to-parcel (or package) assignment with Vickrey payment."""

    courier_id: str
    target_id: str  # parcel_id or package_id
    winning_bid: float
    payment: float  # Second-lowest bid (MRV / Vickrey payment)
