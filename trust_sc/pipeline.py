"""Full 3-tier TRUST-SC pipeline combining Algorithms 1–5."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence

from .alg1_cluster_formation import cluster_formation
from .alg2_qtsem import QTSEMResult, qtsem
from .alg3_splitting_equilibrium import splitting_and_equilibrium_price
from .alg4_demand_supply import DemandSupplyResult, calculate_demand_and_supply
from .alg5_winner_payment import winner_determination_and_payment
from .models import AuctionResult, Cluster, Executor, Requester


@dataclass
class ClusterAuctionOutcome:
    """Complete TRUST-SC outcome for a single spatial cluster."""

    cluster: Cluster
    qtsem_result: QTSEMResult
    p_left: float
    p_right: float
    ds_right: DemandSupplyResult
    ds_left: DemandSupplyResult
    auction_right: AuctionResult
    auction_left: AuctionResult


def run_trust_sc(
    requesters: Sequence[Requester],
    executors: Sequence[Executor],
    k_clusters: int,
    qtsem_group_size: int = 4,
    epsilon: float = 1.0,
    true_quality: Optional[Dict[str, float]] = None,
    seed: Optional[int] = 42,
) -> List[ClusterAuctionOutcome]:
    """Execute the full three-tier TRUST-SC framework.

    Tier 1: Algorithm 1 — Cluster formation (r, k, ℓ)
    Tier 2: Algorithm 2 — QTSEM (e) per cluster
    Tier 3: Algorithms 3, 4, 5 — Splitting, equilibrium price, demand/supply, winner & payment
    """
    # Tier 1: Spatial clustering
    clusters = cluster_formation(requesters, k=k_clusters, seed=seed)
    executor_map = {e.executor_id: e for e in executors}
    outcomes: List[ClusterAuctionOutcome] = []

    for cluster in clusters:
        # Build cluster-scoped requesters containing only tasks in this cluster
        req_tasks: Dict[str, List] = {}
        for task in cluster.tasks:
            req_tasks.setdefault(task.requester_id, []).append(task)
        cluster_requesters = [
            Requester(requester_id=rid, tasks=tlist) for rid, tlist in req_tasks.items()
        ]

        # Tier 2: Quality task executor selection
        exec_ids = [e.executor_id for e in executors]
        q_res = qtsem(
            exec_ids,
            group_size=qtsem_group_size,
            true_quality=true_quality,
            seed=seed,
        )
        quality_executors = [executor_map[eid] for eid in q_res.winners]

        # Tier 3a: Splitting and equilibrium price determination
        split_eq = splitting_and_equilibrium_price(
            cluster_requesters, quality_executors, epsilon=epsilon, seed=seed
        )
        part = split_eq["split"]
        p_left = split_eq["p_left"]
        p_right = split_eq["p_right"]

        # Tier 3b: Cross-zone demand & supply calculation (Algorithm 4)
        ds_right = calculate_demand_and_supply(part.e_right, part.r_right, p_left)
        ds_left = calculate_demand_and_supply(part.e_left, part.r_left, p_right)

        # Tier 3c: Winner determination and payment (Algorithm 5)
        auc_right = winner_determination_and_payment(
            ds_right.total_demand,
            ds_right.total_supply,
            ds_right.active_executors,
            ds_right.active_requesters,
            p_left,
        )
        auc_left = winner_determination_and_payment(
            ds_left.total_demand,
            ds_left.total_supply,
            ds_left.active_executors,
            ds_left.active_requesters,
            p_right,
        )

        outcomes.append(
            ClusterAuctionOutcome(
                cluster=cluster,
                qtsem_result=q_res,
                p_left=p_left,
                p_right=p_right,
                ds_right=ds_right,
                ds_left=ds_left,
                auction_right=auc_right,
                auction_left=auc_left,
            )
        )

    return outcomes
