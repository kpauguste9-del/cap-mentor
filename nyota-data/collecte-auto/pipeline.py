from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

# Reuse common ingestion contract from nyota-data/contrat-ingestion
CONTRAT_DIR = Path(__file__).resolve().parent.parent / "contrat-ingestion"
if str(CONTRAT_DIR) not in sys.path:
    sys.path.insert(0, str(CONTRAT_DIR))

from contract import (  # noqa: E402
    CollectionRun,
    CollectionState,
    ProvenanceRecord,
    QualityRules,
    SourceFormat,
    make_version_id,
)

from adapters import RawArtifact, get_adapter  # noqa: E402
from orchestrator import RetryPolicy, execute_bounded_parallel, run_with_retries  # noqa: E402


def _month_range(start_ym: str, end_ym: str) -> list[str]:
    sy, sm = map(int, start_ym.split("-"))
    ey, em = map(int, end_ym.split("-"))
    if (sy, sm) > (ey, em):
        raise ValueError(f"Plage invalide: {start_ym} > {end_ym}")
    months: list[str] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def select_sources(catalog: list[dict[str, Any]], selector: str) -> list[dict[str, Any]]:
    sel = selector.strip().lower()
    qualified = [s for s in catalog if s.get("autorise_pour_collecte") is True]
    if sel == "all":
        return qualified
    return [
        s
        for s in qualified
        if s.get("source_id", "").lower() == sel
        or s.get("group", "").lower() == sel
        or s.get("short_name", "").lower() == sel
    ]


def collect_one_source(
    source: dict[str, Any],
    *,
    work_dir: Path,
    run_id: str,
    dry_run: bool = False,
    period: str | None = None,
    adapter_override: Callable[[dict[str, Any]], RawArtifact] | None = None,
    retry_policy: RetryPolicy = RetryPolicy(),
) -> dict[str, Any]:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    source_id = source["source_id"]
    dist_id = source["distribution_id"]
    index_path = work_dir / "state" / "versions_index.json"
    index_path.parent.mkdir(parents=True, exist_ok=True)
    versions_index: dict[str, dict[str, Any]] = (
        json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
    )
    prev_entry = versions_index.get(dist_id)
    prev_version_id = prev_entry.get("version_id") if prev_entry else None

    if dry_run:
        return {
            "run_id": run_id,
            "source_id": source_id,
            "distribution_id": dist_id,
            "period": period,
            "state": CollectionState.PLANIFIEE.value,
            "dry_run": True,
            "previous_version_id": prev_version_id,
        }

    try:
        adapter = get_adapter(source["format"])
        raw: RawArtifact = run_with_retries(
            lambda: adapter_override(source) if adapter_override else adapter.fetch(source),
            policy=retry_policy,
        )
    except Exception as exc:
        run_obj = CollectionRun(
            run_id=run_id,
            distribution_id=dist_id,
            state=CollectionState.ECHOUEE,
            previous_version_id=prev_version_id,
            error_reason=str(exc)[:300],
            replay_token=f"replay:{source_id}:{period or 'latest'}",
        )
        run_obj.validate()
        return {
            "run_id": run_id,
            "source_id": source_id,
            "distribution_id": dist_id,
            "period": period,
            "state": run_obj.state.value,
            "error_reason": run_obj.error_reason,
            "replay_token": run_obj.replay_token,
            "previous_version_id": prev_version_id,
        }

    # Idempotence: if same SHA-256 already collected for this distribution, do NOT create a duplicate version
    if prev_entry and prev_entry.get("sha256") == raw.sha256:
        return {
            "run_id": run_id,
            "source_id": source_id,
            "distribution_id": dist_id,
            "period": period,
            "state": CollectionState.REUSSIE.value,
            "version_id": prev_version_id,
            "idempotent_hit": True,
            "sha256": raw.sha256,
        }

    version_id = make_version_id(dist_id, now_utc, raw.sha256)

    # 1. Immutable raw artifact (write-once)
    raw_dir = work_dir / "artifacts" / "raw" / source_id / version_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / f"payload.{source['format'].lower()}"
    if not raw_file.exists():
        raw_file.write_bytes(raw.payload)

    # 2. Normalized artifact + Quality check
    norm_dir = work_dir / "artifacts" / "normalized" / source_id
    norm_dir.mkdir(parents=True, exist_ok=True)
    norm_record = {
        "source_id": source_id,
        "distribution_id": dist_id,
        "version_id": version_id,
        "run_id": run_id,
        "period": period or "latest",
        "sha256": raw.sha256,
        "size_bytes": len(raw.payload),
    }
    QualityRules(min_rows=1, required_columns=("source_id", "version_id", "run_id")).validate_payload(
        row_count=1, columns=set(norm_record.keys()), null_rate=0.0
    )
    (norm_dir / f"{version_id}.json").write_text(
        json.dumps(norm_record, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 3. Published artifact (linked to version_id and run_id)
    pub_dir = work_dir / "artifacts" / "published" / source_id
    pub_dir.mkdir(parents=True, exist_ok=True)
    (pub_dir / "latest.json").write_text(
        json.dumps(norm_record, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    prov = ProvenanceRecord(
        url=raw.url,
        date_utc=now_utc,
        empreinte_sha256=raw.sha256,
        parseur=f"{source['format'].lower()}_adapter_v1",
        transformation="normalize_v1",
        preuve=f"HTTP {raw.http_status} | raw={raw_file.name}",
    )
    run_obj = CollectionRun(
        run_id=run_id,
        distribution_id=dist_id,
        state=CollectionState.REUSSIE,
        version_id=version_id,
        previous_version_id=prev_version_id,
        provenance=prov,
    )
    run_obj.validate()

    versions_index[dist_id] = {"version_id": version_id, "sha256": raw.sha256, "updated_at_utc": now_utc}
    index_path.write_text(json.dumps(versions_index, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "run_id": run_id,
        "source_id": source_id,
        "distribution_id": dist_id,
        "period": period,
        "state": run_obj.state.value,
        "version_id": version_id,
        "previous_version_id": prev_version_id,
        "idempotent_hit": False,
        "sha256": raw.sha256,
    }


def run_sync(
    catalog: list[dict[str, Any]],
    *,
    selector: str,
    work_dir: Path,
    dry_run: bool = False,
    max_concurrency: int = 4,
    run_id: str | None = None,
    adapter_override: Callable[[dict[str, Any]], RawArtifact] | None = None,
) -> dict[str, Any]:
    rid = run_id or f"run_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    targets = select_sources(catalog, selector)
    results = execute_bounded_parallel(
        targets,
        lambda src: collect_one_source(
            src, work_dir=work_dir, run_id=rid, dry_run=dry_run, adapter_override=adapter_override
        ),
        max_concurrency=max_concurrency,
    )
    summary = {
        "run_id": rid,
        "selector": selector,
        "dry_run": dry_run,
        "total_targets": len(targets),
        "reussies": sum(1 for r in results if r["state"] == CollectionState.REUSSIE.value),
        "echouees": sum(1 for r in results if r["state"] == CollectionState.ECHOUEE.value),
        "planifiees": sum(1 for r in results if r["state"] == CollectionState.PLANIFIEE.value),
        "results": results,
    }
    if not dry_run:
        runs_dir = work_dir / "runs"
        runs_dir.mkdir(parents=True, exist_ok=True)
        (runs_dir / f"{rid}.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return summary


def run_backfill(
    catalog: list[dict[str, Any]],
    *,
    selector: str,
    date_from: str,
    date_to: str,
    work_dir: Path,
    dry_run: bool = False,
    max_concurrency: int = 4,
    adapter_override: Callable[[dict[str, Any]], RawArtifact] | None = None,
) -> dict[str, Any]:
    months = _month_range(date_from, date_to)
    targets = select_sources(catalog, selector)
    rid = f"backfill_{selector}_{date_from}_{date_to}"
    tasks = [{"source": src, "period": m} for src in targets for m in months]
    results = execute_bounded_parallel(
        tasks,
        lambda t: collect_one_source(
            t["source"],
            work_dir=work_dir,
            run_id=rid,
            dry_run=dry_run,
            period=t["period"],
            adapter_override=adapter_override,
        ),
        max_concurrency=max_concurrency,
    )
    return {
        "run_id": rid,
        "selector": selector,
        "from": date_from,
        "to": date_to,
        "months_count": len(months),
        "total_tasks": len(tasks),
        "dry_run": dry_run,
        "results": results,
    }
