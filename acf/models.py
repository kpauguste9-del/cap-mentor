"""Data models and utility definitions for the ACF problem (Li et al., IEEE TMC 2022)."""

import math
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

Point = Tuple[float, float]


@dataclass(frozen=True)
class DropOffParcel:
    """Definition 2 (Drop-off parcel): λ = ⟨l_λ, t_λ, w_λ⟩."""

    parcel_id: str
    location: Point
    deadline: float
    weight: float


@dataclass(frozen=True)
class Parcel:
    """Definition 1 (Pick-up parcel): τ = ⟨l_τ, t_τ, w_τ, f_τ⟩."""

    parcel_id: str
    location: Point
    weight: float
    deadline: float
    fare: float


@dataclass
class Courier:
    """Definition 3 (Courier): c = ⟨l_c, w_c, t_c, α_c, β_c, Λ_c, Γ_c⟩."""

    courier_id: str
    location: Point
    capacity: float  # Maximum / current unoccupied capacity w_c
    schedule: List[Tuple[Point, float]] = field(default_factory=list)  # S_c: (location, deadline)
    alpha: float = 0.5  # Preference coefficient α_c on capacity unoccupied ratio Δw_τ
    beta: float = 0.5  # Preference coefficient β_c on detour ratio Δd_τ (α_c + β_c = 1)
    r0: float = 1.0  # Base revenue r_0
    mu: float = 0.2  # Sharing rate μ
    speed: float = 1.0  # Travel speed (distance / time unit)
    deadline: float = math.inf  # Returning-to-station deadline t_c
    hub_location: Optional[Point] = None  # Station location l_h (defaults to initial location)
    drop_off_parcels: List[DropOffParcel] = field(default_factory=list)  # Λ_c
    pick_up_parcels: List[Parcel] = field(default_factory=list)  # Γ_c

    @property
    def station_location(self) -> Point:
        return self.hub_location if self.hub_location is not None else self.location


@dataclass
class Package:
    """A group Γ^g of nearby pick-up parcels packed together in PBO (Algorithm 4)."""

    package_id: str
    parcels: List[Parcel]

    @property
    def kappa(self) -> int:
        return len(self.parcels)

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
    """A winning courier-to-parcel (or package) assignment under MRV auction."""

    courier_id: str
    target_id: str  # parcel_id or package_id
    winning_bid: float
    payment: float  # Second-lowest bid (Eq. 4) or r_0 + μ f_τ when sum(τ) == 1 (Eq. 1)
    fare: float = 0.0  # f_τ or f_{Γ^g}
    round_number: int = 1
    num_parcels: int = 1  # 1 for single parcel, κ for package

    @property
    def courier_utility(self) -> float:
        """Definition 6, Eq. (5): u_c(c_win, τ) = pay(c_win, τ) - bid(c_win, τ)."""
        return self.payment - self.winning_bid

    @property
    def platform_utility(self) -> float:
        """Definition 7, Eq. (6): u_p(c_win, τ) = f_τ - pay(c_win, τ)."""
        return self.fare - self.payment


def compute_social_welfare(assignments: Sequence[Assignment]) -> float:
    """Definition 8, Eq. (7): U(C, Γ) = Σ (u_p + u_c) = Σ (f_τ - bid(c_win, τ))."""
    return sum(a.fare - a.winning_bid for a in assignments)


def compute_completion_ratio(assignments: Sequence[Assignment], total_parcels: int) -> float:
    """Completion ratio CR = served pick-up parcels / total pick-up parcels."""
    if total_parcels <= 0:
        return 0.0
    served = sum(a.num_parcels for a in assignments)
    return served / total_parcels
