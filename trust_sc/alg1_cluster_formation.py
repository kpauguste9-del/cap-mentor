"""Algorithm 1: Cluster formation (r, k, ℓ).

Groups location-based tasks into k spatial clusters using iterative centroid-based
clustering (k-means with Euclidean distance).
"""

import math
import random
from typing import List, Optional, Sequence

from .models import Cluster, Point, Requester, Task


def euclidean_distance(p1: Point, p2: Point) -> float:
    """Compute the Euclidean distance between two 2D points."""
    return math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)


def compute_centroid(points: Sequence[Point]) -> Point:
    """Compute the arithmetic mean centroid of a non-empty sequence of 2D points."""
    if not points:
        raise ValueError("Cannot compute centroid of an empty list of points.")
    n = len(points)
    return (
        sum(p[0] for p in points) / n,
        sum(p[1] for p in points) / n,
    )


def cluster_formation(
    requesters: Sequence[Requester],
    k: int,
    initial_centroids: Optional[Sequence[Point]] = None,
    seed: Optional[int] = None,
    max_iterations: int = 1000,
    tol: float = 1e-9,
) -> List[Cluster]:
    """Run Algorithm 1: Cluster formation (r, k, ℓ).

    Args:
        requesters: Set of task requesters r, each holding location-based tasks.
        k: Number of spatial clusters to form.
        initial_centroids: Optional explicit initial centroids (useful for deterministic testing).
        seed: Optional random seed for reproducible initial centroid selection.
        max_iterations: Safety cap on iterations.
        tol: Convergence tolerance on centroid movement.

    Returns:
        List of k Cluster objects containing assigned tasks and final centroids.
    """
    all_tasks: List[Task] = [t for req in requesters for t in req.tasks]
    if k <= 0:
        raise ValueError("Number of clusters k must be positive.")
    if k > len(all_tasks):
        raise ValueError(f"k ({k}) cannot exceed total number of tasks ({len(all_tasks)}).")

    all_locations: List[Point] = [t.location for t in all_tasks]

    # Lines 1-5: initialize k cluster centers
    if initial_centroids is not None:
        if len(initial_centroids) != k:
            raise ValueError(f"Expected {k} initial centroids, got {len(initial_centroids)}.")
        centroids: List[Point] = [tuple(c) for c in initial_centroids]  # type: ignore[misc]
    else:
        rng = random.Random(seed)
        unique_locations = list(dict.fromkeys(all_locations))
        if len(unique_locations) >= k:
            centroids = rng.sample(unique_locations, k)
        else:
            centroids = rng.sample(all_locations, k)

    clusters: List[List[Task]] = [[] for _ in range(k)]

    # Lines 6-25: iterate until cluster assignments / centroids stabilize
    for _ in range(max_iterations):
        # Line 7: reset clusters
        new_clusters: List[List[Task]] = [[] for _ in range(k)]

        # Lines 8-16: assign each task of each requester to its nearest centroid
        for req in requesters:
            for task in req.tasks:
                distances = [euclidean_distance(task.location, c) for c in centroids]
                nearest_idx = min(range(k), key=lambda idx: distances[idx])
                new_clusters[nearest_idx].append(task)

        # Lines 17-23: recompute centroids
        new_centroids: List[Point] = []
        for idx in range(k):
            if new_clusters[idx]:
                new_centroids.append(compute_centroid([t.location for t in new_clusters[idx]]))
            else:
                # Keep previous centroid if cluster became empty
                new_centroids.append(centroids[idx])

        # Convergence check (no change in centroids within tol)
        moved = any(
            euclidean_distance(old_c, new_c) > tol
            for old_c, new_c in zip(centroids, new_centroids)
        )
        clusters = new_clusters
        centroids = new_centroids
        if not moved:
            break

    # Line 26: return formed clusters
    return [
        Cluster(cluster_id=i + 1, centroid=centroids[i], tasks=clusters[i])
        for i in range(k)
    ]
