from __future__ import annotations

import hashlib
import shutil
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .archives import sha256_file
from .constants import ARCHIVE_NAMES
from .downloader import DownloadResult, HttpDownloader
from .registry import Registry
from .security import UnsafeSourceError, safe_relative_path, validate_https_url


def _normalise(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold().strip()


def is_downloadable_registry_resource(record: dict[str, str]) -> bool:
    """Download native source bytes; derived CSVs are produced by explicit converters."""
    method = _normalise(record.get("Accès / méthode", ""))
    filename = Path(record.get("Fichier", "")).name.casefold()
    if method == "telechargement direct":
        return True
    return method.startswith("api / csv derive") and filename.endswith(".json")


@dataclass(frozen=True)
class ResourceOutcome:
    row_number: int
    filename: str
    archive: str
    relative_path: str
    url: str
    status: str
    http_status: int | None
    size_bytes: int
    sha256: str
    error: str
    retained_previous: bool
    attempted: bool = True

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _url_cache_name(url: str, suffix: str) -> str:
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return key + (suffix if suffix.startswith(".") else ".bin")


def _target_path(archive_roots: dict[str, Path], archive: str, relative: str) -> Path:
    if archive not in archive_roots or archive not in ARCHIVE_NAMES:
        raise UnsafeSourceError(f"Nom d’archive non autorisé: {archive!r}")
    safe = safe_relative_path(relative)
    return archive_roots[archive].joinpath(*safe.parts)


def _previous_file_metadata(
    archive_roots: dict[str, Path], archive: str, relative: str
) -> tuple[Path | None, int, str]:
    try:
        path = _target_path(archive_roots, archive, relative)
    except UnsafeSourceError:
        return None, 0, ""
    if not path.is_file():
        return path, 0, ""
    size, digest = sha256_file(path)
    return path, size, digest


def _atomic_copy(source: str | Path, destination: str | Path) -> None:
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    try:
        shutil.copyfile(source, partial)
        partial.replace(target)
    finally:
        if partial.exists():
            partial.unlink()


def collect_direct_resources(
    registry: Registry,
    archive_roots: dict[str, Path],
    downloader: HttpDownloader,
    cache_dir: str | Path,
    *,
    max_workers: int = 4,
    offline: bool = False,
) -> tuple[list[ResourceOutcome], dict[int, DownloadResult]]:
    """Fetch all direct native resources from the Ressources tab, preserving old files on failure."""
    cache_root = Path(cache_dir)
    cache_root.mkdir(parents=True, exist_ok=True)
    resources = registry.resources

    targets: list[dict[str, Any]] = []
    for index, record in enumerate(resources.records):
        if not is_downloadable_registry_resource(record):
            continue
        url = record.get("URL source", "").strip()
        relative = record.get("Fichier", "").strip()
        archive = record.get("Archive", "").strip()
        row_number = resources.row_numbers[index]
        try:
            safe_url = validate_https_url(url)
            safe_relative_path(relative)
            _target_path(archive_roots, archive, relative)
        except UnsafeSourceError as exc:
            targets.append(
                {
                    "index": index,
                    "row_number": row_number,
                    "record": record,
                    "unsafe_error": str(exc),
                    "url": url,
                    "archive": archive,
                    "relative": relative,
                }
            )
            continue
        targets.append(
            {
                "index": index,
                "row_number": row_number,
                "record": record,
                "unsafe_error": "",
                "url": safe_url,
                "archive": archive,
                "relative": relative,
            }
        )

    if offline:
        offline_outcomes: list[ResourceOutcome] = []
        for target in targets:
            record = target["record"]
            filename = Path(target["relative"]).name if target["relative"] else Path(record.get("Fichier", "")).name
            previous_path, size, digest = _previous_file_metadata(
                archive_roots, target["archive"], target["relative"]
            )
            retained = bool(previous_path and previous_path.is_file())
            if target["unsafe_error"]:
                status = (
                    "Bloqué — version précédente conservée"
                    if retained
                    else "Bloqué — aucun fichier disponible"
                )
                offline_outcomes.append(
                    ResourceOutcome(
                        target["row_number"], filename, target["archive"], target["relative"], target["url"],
                        status, None, size, digest, target["unsafe_error"], retained, False,
                    )
                )
                continue
            if retained:
                status = "Non tenté — mode hors ligne; version précédente conservée"
            else:
                status = "Non tenté — mode hors ligne; aucun fichier disponible"
            offline_outcomes.append(
                ResourceOutcome(
                    target["row_number"], filename, target["archive"], target["relative"], target["url"],
                    status, None, size, digest, "Aucune requête HTTP exécutée (mode hors ligne).", retained, False,
                )
            )
        offline_outcomes.sort(key=lambda item: item.row_number)
        return offline_outcomes, {}

    # One network request per distinct source URL; every mapped native path still gets its own copy.
    unique_urls: dict[str, str] = {}
    for target in targets:
        if target["unsafe_error"]:
            continue
        suffix = Path(target["relative"]).suffix or ".bin"
        unique_urls.setdefault(target["url"], suffix)

    results_by_url: dict[str, DownloadResult] = {}
    if unique_urls:
        with ThreadPoolExecutor(max_workers=max(1, max_workers)) as executor:
            future_to_url = {
                executor.submit(
                    downloader.download,
                    url,
                    cache_root / _url_cache_name(url, suffix),
                ): url
                for url, suffix in unique_urls.items()
            }
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    results_by_url[url] = future.result()
                except Exception as exc:
                    results_by_url[url] = DownloadResult(
                        url=url,
                        final_url=url,
                        success=False,
                        status_code=None,
                        content_type="",
                        size_bytes=0,
                        sha256="",
                        local_path="",
                        error=str(exc)[:700],
                    )

    # Resolve duplicate workbook paths. A path is replaced only when all successful
    # sources for it agree byte-for-byte; otherwise the previous version stays in place.
    by_path: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for target in targets:
        if not target["unsafe_error"]:
            by_path.setdefault((target["archive"], target["relative"]), []).append(target)

    path_success: dict[tuple[str, str], bool] = {}
    path_result: dict[tuple[str, str], DownloadResult | None] = {}
    path_error: dict[tuple[str, str], str] = {}
    for key, path_targets in by_path.items():
        successful = [
            results_by_url[target["url"]]
            for target in path_targets
            if results_by_url.get(target["url"]) and results_by_url[target["url"]].success
        ]
        hashes = {result.sha256 for result in successful}
        if len(hashes) > 1:
            path_success[key] = False
            path_result[key] = None
            path_error[key] = "Conflit: plusieurs URL du registre renvoient des octets différents pour le même chemin."
            continue
        if not successful:
            path_success[key] = False
            path_result[key] = None
            errors = [
                results_by_url[target["url"]].error
                for target in path_targets
                if target["url"] in results_by_url and results_by_url[target["url"]].error
            ]
            path_error[key] = "; ".join(dict.fromkeys(errors))[:700] or "Aucune URL source n’a abouti."
            continue
        chosen = successful[0]
        path_success[key] = True
        path_result[key] = chosen
        path_error[key] = ""
        target_file = _target_path(archive_roots, key[0], key[1])
        _atomic_copy(chosen.local_path, target_file)

    outcomes: list[ResourceOutcome] = []
    outcome_by_row: dict[int, DownloadResult] = {}
    for target in targets:
        record = target["record"]
        filename = Path(target["relative"]).name if target["relative"] else Path(record.get("Fichier", "")).name
        row_number = target["row_number"]
        archive = target["archive"]
        relative = target["relative"]
        url = target["url"]
        if target["unsafe_error"]:
            previous_path, previous_size, previous_hash = _previous_file_metadata(
                archive_roots, archive, relative
            )
            previous_exists = bool(previous_path and previous_path.is_file())
            outcome = ResourceOutcome(
                row_number,
                filename,
                archive,
                relative,
                url,
                "Bloqué — version précédente conservée" if previous_exists else "Bloqué — aucun fichier disponible",
                None,
                previous_size,
                previous_hash,
                target["unsafe_error"],
                previous_exists,
                False,
            )
            outcomes.append(outcome)
            continue

        download_result = results_by_url.get(url)
        outcome_by_row[row_number] = download_result if download_result else DownloadResult(
            url=url, final_url=url, success=False, status_code=None, content_type="",
            size_bytes=0, sha256="", local_path="", error="Résultat HTTP absent.",
        )
        key = (archive, relative)
        previous_path = _target_path(archive_roots, archive, relative)
        if path_success.get(key):
            result = path_result[key]
            assert result is not None
            if download_result and download_result.success:
                status = "Téléchargé"
                error = ""
            else:
                status = "URL alternative bloquée — chemin alimenté par un doublon"
                error = download_result.error if download_result else "Échec de l’URL propre à cette ligne."
            outcome = ResourceOutcome(
                row_number, filename, archive, relative, url, status,
                download_result.status_code if download_result else result.status_code,
                result.size_bytes, result.sha256, error, False,
            )
        else:
            previous_exists = previous_path.is_file()
            previous_size, previous_hash = (0, "")
            if previous_exists:
                previous_size, previous_hash = sha256_file(previous_path)
            failure_status = download_result.status_code if download_result else None
            error = path_error.get(key, "Échec de téléchargement.")
            outcome = ResourceOutcome(
                row_number,
                filename,
                archive,
                relative,
                url,
                "Bloqué — version précédente conservée" if previous_exists else "Bloqué — aucun fichier disponible",
                failure_status,
                previous_size,
                previous_hash,
                error,
                previous_exists,
            )
        outcomes.append(outcome)

    outcomes.sort(key=lambda item: item.row_number)
    return outcomes, outcome_by_row
