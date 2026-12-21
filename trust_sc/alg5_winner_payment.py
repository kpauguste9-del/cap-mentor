"""Algorithm 5: Winner determination and payment (dr(R), se(R), eR, rR, pL).

Handles the three possible market-clearing cases in the target sub-zone:
  Case 1: dr(R) == se(R)  (exact balance)
  Case 2: dr(R) > se(R)   (excess demand — ration requesters via queue)
  Case 3: dr(R) < se(R)   (excess supply — ration executors via queue)

Computes winning requester tasks rW, winning executor tasks eW, clearing price p,
and individual utilities (guaranteeing individual rationality: u >= 0).
"""

from collections import deque
from typing import Dict, List, Sequence, Tuple

from .models import AuctionResult, Executor, Requester, Task


def winner_determination_and_payment(
    demand: int,
    supply: int,
    executors: Sequence[Executor],
    requesters: Sequence[Requester],
    clearing_price: float,
) -> AuctionResult:
    """Run Algorithm 5: Winner determination and payment.

    Args:
        demand: Total demand dr(R) computed by Algorithm 4 at clearing_price.
        supply: Total supply se(R) computed by Algorithm 4 at clearing_price.
        executors: Active/zone executors eR.
        requesters: Active/zone requesters rR.
        clearing_price: Opposite sub-zone equilibrium price (e.g., pL).

    Returns:
        AuctionResult containing rW, eW, clearing_price, and agent utilities.
    """
    r_win: List[Task] = []
    e_win: List[Tuple[str, str, float]] = []

    if demand == supply:
        # Lines 1-7: Exact balance — include all feasible tasks from all agents
        for req in requesters:
            for task in req.tasks:
                if task.valuation >= clearing_price:
                    r_win.append(task)
        for exc in executors:
            for task_id, cost in exc.preferences.items():
                if cost <= clearing_price:
                    e_win.append((exc.executor_id, task_id, cost))

    elif demand > supply:
        # Lines 8-20: Excess demand — dequeue requesters until supply units filled
        req_queue: deque[Requester] = deque(requesters)
        while req_queue and len(r_win) < supply:
            req = req_queue.popleft()
            for task in req.tasks:
                if task.valuation >= clearing_price and len(r_win) < supply:
                    r_win.append(task)

        # Lines 18-20: All feasible executor tasks win
        for exc in executors:
            for task_id, cost in exc.preferences.items():
                if cost <= clearing_price:
                    e_win.append((exc.executor_id, task_id, cost))

    else:
        # Lines 21-34: Excess supply — dequeue executors until demand units filled
        exc_queue: deque[Executor] = deque(executors)
        while exc_queue and len(e_win) < demand:
            exc = exc_queue.popleft()
            for task_id, cost in exc.preferences.items():
                if cost <= clearing_price and len(e_win) < demand:
                    e_win.append((exc.executor_id, task_id, cost))

        # Lines 31-33: All feasible requester tasks win
        for req in requesters:
            for task in req.tasks:
                if task.valuation >= clearing_price:
                    r_win.append(task)

    # Compute individual utilities at clearing_price
    req_utilities: Dict[str, float] = {}
    for task in r_win:
        req_utilities[task.requester_id] = req_utilities.get(task.requester_id, 0.0) + (
            task.valuation - clearing_price
        )

    exc_utilities: Dict[str, float] = {}
    for exc_id, _task_id, cost in e_win:
        exc_utilities[exc_id] = exc_utilities.get(exc_id, 0.0) + (clearing_price - cost)

    # Line 35: return rW, eW, and clearing price pL
    return AuctionResult(
        winning_requester_tasks=r_win,
        winning_executor_tasks=e_win,
        clearing_price=clearing_price,
        requester_utilities=req_utilities,
        executor_utilities=exc_utilities,
    )
