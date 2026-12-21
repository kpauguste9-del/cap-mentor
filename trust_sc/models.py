"""Data models for the TRUST-SC three-tier spatial crowdsourcing framework."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


Point = Tuple[float, float]


@dataclass(frozen=True)
class Task:
    """A location-based task published by a requester."""

    task_id: str
    requester_id: str
    location: Point
    valuation: float  # Requester's bid / maximum willing-to-pay for this task


@dataclass
class Requester:
    """A task requester holding one or more heterogeneous tasks."""

    requester_id: str
    tasks: List[Task] = field(default_factory=list)


@dataclass
class Executor:
    """A task executor with optional location and preference bundle with costs."""

    executor_id: str
    location: Optional[Point] = None
    # Ordered list of (task_id, ask_cost) representing the executor's preferred bundle
    preferences: Dict[str, float] = field(default_factory=dict)


@dataclass
class Cluster:
    """A spatial cluster of tasks with its centroid."""

    cluster_id: int
    centroid: Point
    tasks: List[Task] = field(default_factory=list)


@dataclass
class AuctionResult:
    """Result of the winner determination and payment stage (Algorithm 5)."""

    winning_requester_tasks: List[Task]
    winning_executor_tasks: List[Tuple[str, str, float]]  # (executor_id, task_id, ask_cost)
    clearing_price: float
    requester_utilities: Dict[str, float] = field(default_factory=dict)
    executor_utilities: Dict[str, float] = field(default_factory=dict)
