from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_backoff_s: float = 0.2
    backoff_coefficient: float = 2.0


def run_with_retries(
    fn: Callable[[], Any],
    *,
    policy: RetryPolicy = RetryPolicy(),
) -> Any:
    last_exc: Exception | None = None
    delay = policy.initial_backoff_s
    for attempt in range(1, policy.max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            if attempt < policy.max_attempts:
                time.sleep(delay)
                delay *= policy.backoff_coefficient
    assert last_exc is not None
    raise last_exc


def execute_bounded_parallel(
    items: list[Any],
    worker_fn: Callable[[Any], dict[str, Any]],
    *,
    max_concurrency: int = 4,
) -> list[dict[str, Any]]:
    """Temporal-style bounded-parallelism activity fan-out with isolated per-source error handling."""
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, max_concurrency)) as pool:
        futs = {pool.submit(worker_fn, item): item for item in items}
        for fut in as_completed(futs):
            try:
                results.append(fut.result())
            except Exception as exc:  # pragma: no cover - worker_fn already isolates errors
                item = futs[fut]
                results.append(
                    {
                        "source_id": item.get("source_id", "unknown"),
                        "state": "échouée",
                        "error_reason": str(exc),
                    }
                )
    return results
