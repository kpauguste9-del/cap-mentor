from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .archives import build_zip, extract_baseline_zip, sha256_file
from .artifacts import include_register_export, prepare_artifacts
from .collection import ResourceOutcome, collect_direct_resources
from .constants import (
    ARCHIVE_NAMES,
    DEFAULT_DRIVE_FOLDER_ID,
    DEFAULT_MAX_DOWNLOAD_BYTES,
    DEFAULT_SPREADSHEET_ID,
)
from .downloader import HttpDownloader
from .drive import DriveError, GoogleWorkspace
from .registry import Registry, load_registry_xlsx
from .transforms import TransformResult, generate_derived_csvs
from .workbook import REGISTER_EXPORT_NAME, build_updated_register_xlsx


class PipelineError(RuntimeError):
    """A run cannot safely continue or publish a complete deliverable set."""


@dataclass(frozen=True)
class PipelineConfig:
    output_dir: Path
    registry_xlsx: Path | None = None
    baseline_dir: Path | None = None
    spreadsheet_id: str = DEFAULT_SPREADSHEET_ID
    drive_folder_id: str = DEFAULT_DRIVE_FOLDER_ID
    publish: bool = False
    dry_run: bool = False
    offline: bool = False
    allow_empty_baseline: bool = False
    max_workers: int = 4
    max_download_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES
    run_at: datetime | None = None


@dataclass(frozen=True)
class PipelineResult:
    run_at_utc: str
    summary: dict[str, Any]
    current_archives: dict[str, Path]
    dated_archives: dict[str, Path]
    artifacts: dict[str, Path]
    archive_checksums_path: Path
    uploads: tuple[dict[str, Any], ...]


def _utc_now(value: datetime | None) -> datetime:
    instant = value or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=timezone.utc)
    return instant.astimezone(timezone.utc).replace(microsecond=0)


def _format_run_at(instant: datetime) -> str:
    return instant.isoformat(timespec="seconds").replace("+00:00", "Z")


def _dated_archive_name(name: str, stamp: str) -> str:
    stem = name[:-4] if name.lower().endswith(".zip") else name
    return f"{stem}_{stamp}.zip"


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    if partial.exists():
        partial.unlink()
    try:
        shutil.copyfile(source, partial)
        partial.replace(destination)
    finally:
        if partial.exists():
            partial.unlink()


def _prepare_workspace(config: PipelineConfig) -> GoogleWorkspace | None:
    if config.dry_run or not config.publish:
        # A Drive connection is still required if the register or baselines are to be read there.
        if config.registry_xlsx and config.baseline_dir:
            return None
    if config.publish or not config.registry_xlsx or not config.baseline_dir:
        return GoogleWorkspace.from_environment(
            config.spreadsheet_id,
            config.drive_folder_id,
        )
    return None


def _load_registry(
    config: PipelineConfig,
    workspace: GoogleWorkspace | None,
    working_dir: Path,
) -> Registry:
    # When writing to the live sheet, always export that exact current sheet first.
    if workspace is not None and config.publish and not config.dry_run:
        exported = workspace.export_register(working_dir / "registre_source.xlsx")
        return load_registry_xlsx(exported)
    if config.registry_xlsx is not None:
        return load_registry_xlsx(config.registry_xlsx)
    if workspace is None:
        raise PipelineError("Un classeur local ou un accès Google Sheets est requis.")
    exported = workspace.export_register(working_dir / "registre_source.xlsx")
    return load_registry_xlsx(exported)


def _load_baselines(
    config: PipelineConfig,
    workspace: GoogleWorkspace | None,
    working_dir: Path,
) -> dict[str, Path]:
    roots: dict[str, Path] = {}
    for archive_name in ARCHIVE_NAMES:
        root = working_dir / "archives" / archive_name.removesuffix(".zip")
        root.mkdir(parents=True, exist_ok=True)
        baseline_path: Path | None = None
        use_live_drive_baseline = config.publish and not config.dry_run
        if config.baseline_dir is not None and not use_live_drive_baseline:
            candidate = config.baseline_dir / archive_name
            if candidate.is_file():
                baseline_path = candidate
        elif workspace is not None:
            drive_copy = working_dir / "baselines" / archive_name
            drive_copy.parent.mkdir(parents=True, exist_ok=True)
            baseline_path = workspace.download_current_archive(archive_name, drive_copy)
        if baseline_path is not None:
            extract_baseline_zip(baseline_path, root)
        elif not config.allow_empty_baseline:
            raise PipelineError(
                f"Archive de référence absente: {archive_name}. "
                "Utiliser le dossier Drive contenant les trois versions courantes, "
                "ou passer --allow-empty-baseline en connaissance de cause."
            )
        roots[archive_name] = root
    return roots


def _write_archive_checksums(
    output_dir: Path,
    current_archives: dict[str, Path],
    dated_archives: dict[str, Path],
    run_at: str,
) -> Path:
    checksum_path = output_dir / "integrite_archives.json"
    entries: list[dict[str, Any]] = []
    for name, path in list(current_archives.items()) + list(dated_archives.items()):
        size, digest = sha256_file(path)
        entries.append(
            {
                "nom": name,
                "octets": size,
                "sha256": digest,
            }
        )
    checksum_path.write_text(
        json.dumps(
            {
                "run_at_utc": run_at,
                "archives": entries,
                "note": "Empreintes des ZIP publiés; elles ne sont pas incluses dans les ZIP pour éviter l’auto-référence.",
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return checksum_path


def run_pipeline(
    config: PipelineConfig,
    *,
    workspace: GoogleWorkspace | None = None,
    downloader: HttpDownloader | None = None,
) -> PipelineResult:
    output_dir = Path(config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    instant = _utc_now(config.run_at)
    run_at = _format_run_at(instant)
    stamp = instant.strftime("%Y%m%dT%H%M%SZ")

    if workspace is None:
        workspace = _prepare_workspace(config)
    if config.dry_run:
        publish = False
    else:
        publish = config.publish
    if publish and workspace is None:
        raise PipelineError("La publication a été demandée mais le connecteur Google n’est pas initialisé.")

    resource_outcomes: list[ResourceOutcome] = []
    transform_results: list[TransformResult] = []
    uploads: list[dict[str, Any]] = []
    current_archives: dict[str, Path] = {}
    dated_archives: dict[str, Path] = {}

    with tempfile.TemporaryDirectory(prefix="maroc-data-pipeline-") as temp_name:
        working_dir = Path(temp_name)
        try:
            registry = _load_registry(config, workspace, working_dir)
            archive_roots = _load_baselines(config, workspace, working_dir)
        except (DriveError, ValueError) as exc:
            raise PipelineError(str(exc)) from exc

        active_downloader = downloader or HttpDownloader(max_bytes=config.max_download_bytes)
        resource_outcomes, _ = collect_direct_resources(
            registry,
            archive_roots,
            active_downloader,
            working_dir / "download_cache",
            max_workers=config.max_workers,
            offline=config.offline,
        )
        transform_results, not_automated = generate_derived_csvs(registry, archive_roots)

        dated_names = [_dated_archive_name(name, stamp) for name in ARCHIVE_NAMES]
        artifacts = prepare_artifacts(
            registry=registry,
            archive_roots=archive_roots,
            direct_outcomes=resource_outcomes,
            transforms=transform_results,
            not_automated=not_automated,
            output_dir=output_dir,
            run_at=run_at,
            dated_archive_names=dated_names,
        )

        if workspace is not None and publish:
            try:
                workspace.update_register_values(
                    registry,
                    artifacts.resource_rows,
                    artifacts.csv_rows,
                    run_at,
                )
                register_export = workspace.export_register(
                    working_dir / "registre_export_actualise.xlsx"
                )
            except DriveError as exc:
                raise PipelineError(str(exc)) from exc
        else:
            register_export = build_updated_register_xlsx(
                registry,
                artifacts.resource_rows,
                artifacts.csv_rows,
                output_dir / "livrables" / REGISTER_EXPORT_NAME,
            )

        include_register_export(
            workbook_path=register_export,
            artifacts=artifacts,
            archive_roots=archive_roots,
            resource_rows=artifacts.resource_rows,
            csv_rows=artifacts.csv_rows,
        )

        for archive_name in ARCHIVE_NAMES:
            current_path = output_dir / "archives" / "courantes" / archive_name
            build_zip(archive_roots[archive_name], current_path)
            dated_name = _dated_archive_name(archive_name, stamp)
            dated_path = output_dir / "archives" / "datees" / dated_name
            dated_path.parent.mkdir(parents=True, exist_ok=True)
            if dated_path.is_file():
                if sha256_file(current_path) != sha256_file(dated_path):
                    raise PipelineError(
                        f"L’archive datée {dated_name!r} existe déjà avec un contenu différent; "
                        "les instantanés datés sont immuables."
                    )
            else:
                _atomic_copy(current_path, dated_path)
            current_archives[archive_name] = current_path
            dated_archives[dated_name] = dated_path

        archive_checksums_path = _write_archive_checksums(
            output_dir,
            current_archives,
            dated_archives,
            run_at,
        )
        artifacts.files["integrite_archives.json"] = archive_checksums_path

        if workspace is not None and publish:
            upload_artifacts = {
                name: path
                for name, path in artifacts.files.items()
                if name not in ARCHIVE_NAMES
            }
            try:
                uploaded = workspace.publish_run(
                    current_archives=current_archives,
                    dated_archives=dated_archives,
                    artifacts=upload_artifacts,
                )
                uploads = [item.as_dict() for item in uploaded]
            except DriveError as exc:
                raise PipelineError(str(exc)) from exc

        summary = dict(artifacts.summary)
        summary.update(
            {
                "run_at_utc": run_at,
                "archives_courantes": list(current_archives),
                "archives_datees": list(dated_archives),
                "publication_drive": bool(publish),
                "dry_run": bool(config.dry_run),
                "mode_hors_ligne": bool(config.offline),
            }
        )

    return PipelineResult(
        run_at_utc=run_at,
        summary=summary,
        current_archives=current_archives,
        dated_archives=dated_archives,
        artifacts=artifacts.files,
        archive_checksums_path=archive_checksums_path,
        uploads=tuple(uploads),
    )
