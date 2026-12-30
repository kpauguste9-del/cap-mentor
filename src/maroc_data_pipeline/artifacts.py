from __future__ import annotations

import csv
import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

from .archives import inventory_tree, sha256_file
from .collection import ResourceOutcome
from .constants import ARCHIVE_NAMES, AUTOMATION_NOTE_MARKER
from .registry import Registry, Table
from .security import safe_relative_path
from .transforms import TransformResult


@dataclass(frozen=True)
class PreparedArtifacts:
    files: dict[str, Path]
    resource_rows: list[dict[str, Any]]
    csv_rows: list[dict[str, Any]]
    source_coverage_rows: list[dict[str, str]]
    blocked_rows: list[dict[str, str]]
    summary: dict[str, Any]


def _note_with_status(original: str, run_at: str, status: str, detail: str = "") -> str:
    base = (original or "").split(AUTOMATION_NOTE_MARKER, 1)[0].rstrip()
    suffix = f"{AUTOMATION_NOTE_MARKER} {run_at} — {status}"
    if detail:
        suffix += f" — {detail[:450]}"
    return f"{base}{suffix}"


def _get_file(archive_roots: dict[str, Path], archive: str, relative: str) -> Path | None:
    if archive not in archive_roots or not relative:
        return None
    try:
        safe = safe_relative_path(relative)
        path = archive_roots[archive].joinpath(*safe.parts)
        path.resolve().relative_to(archive_roots[archive].resolve())
    except (ValueError, OSError):
        return None
    return path


def _csv_data_row_count(path: Path) -> int:
    if not path.is_file() or path.stat().st_size == 0:
        return 0
    sample = path.read_bytes()[:65536]
    delimiter = ";"
    try:
        dialect = csv.Sniffer().sniff(sample.decode("utf-8-sig", errors="replace"), delimiters=";,\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        pass
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as stream:
                count = sum(1 for _ in csv.reader(stream, delimiter=delimiter))
            return max(0, count - 1)
        except UnicodeDecodeError:
            continue
    return 0


def _write_csv(path: Path, headers: Iterable[str], rows: Iterable[Iterable[Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(list(headers))
        for row in rows:
            writer.writerow(["" if value is None else str(value) for value in row])


def _table_rows(table: Table, records: list[dict[str, Any]]) -> list[list[Any]]:
    return [[record.get(header, "") for header in table.headers] for record in records]


def _file_metadata(path: Path | None) -> tuple[int, str]:
    if path is None or not path.is_file():
        return 0, ""
    return sha256_file(path)


def _resource_status_maps(
    resources: Table,
    direct_outcomes: list[ResourceOutcome],
    transforms: list[TransformResult],
    not_automated: list[dict[str, str]],
    archive_roots: dict[str, Path],
    run_at: str,
) -> tuple[list[dict[str, Any]], dict[tuple[str, str], dict[str, Any]]]:
    direct_by_row = {outcome.row_number: outcome for outcome in direct_outcomes}
    transform_by_path = {
        (result.archive, result.output_path): result for result in transforms
    }
    manual_by_path = {
        (item.get("archive", ""), item.get("output_path", "")): item for item in not_automated
    }
    updated: list[dict[str, Any]] = []
    by_path: dict[tuple[str, str], dict[str, Any]] = {}

    for row_number, original in zip(resources.row_numbers, resources.records):
        record = dict(original)
        archive = record.get("Archive", "")
        relative = record.get("Fichier", "")
        path = _get_file(archive_roots, archive, relative)
        transform = transform_by_path.get((archive, relative))
        manual = manual_by_path.get((archive, relative))
        direct = direct_by_row.get(row_number)
        detail = ""
        retained_previous = False

        http_status: int | None = None
        if direct is not None:
            status = direct.status
            size_bytes = direct.size_bytes
            digest = direct.sha256
            detail = direct.error
            retained_previous = direct.retained_previous
            http_status = direct.http_status
        elif transform is not None:
            if transform.success:
                status = "Dérivé actualisé"
                size_bytes, digest = transform.size_bytes, transform.sha256
                detail = transform.transformation
            else:
                retained_previous = bool(path and path.is_file())
                status = (
                    "Dérivé bloqué — version précédente conservée"
                    if retained_previous
                    else "Dérivé bloqué — aucun fichier disponible"
                )
                size_bytes, digest = _file_metadata(path)
                detail = transform.error
        elif manual is not None:
            retained_previous = bool(path and path.is_file())
            status = (
                "Transcription non actualisée — version précédente conservée"
                if retained_previous
                else "Transcription requise — aucun fichier conservé"
            )
            size_bytes, digest = _file_metadata(path)
            detail = manual.get("reason", "")
        elif "dérivé" in record.get("Statut", "").casefold() or "transcription" in record.get("Statut", "").casefold():
            retained_previous = bool(path and path.is_file())
            status = (
                "Dérivé non actualisé — transformation non configurée"
                if retained_previous
                else "Dérivé non disponible — transformation non configurée"
            )
            size_bytes, digest = _file_metadata(path)
            detail = "Pas de conversion automatique déclarée pour cette ressource."
        else:
            retained_previous = bool(path and path.is_file())
            status = (
                "Conservé — aucune URL de téléchargement automatique"
                if retained_previous
                else "Référencé — aucune URL téléchargeable configurée"
            )
            size_bytes, digest = _file_metadata(path)

        record["row_number"] = row_number
        record["size_bytes"] = size_bytes
        record["sha256"] = digest
        record["status"] = status
        record["precision"] = _note_with_status(
            original.get("Précision", ""), run_at, status, detail
        )
        record["retained_previous"] = retained_previous
        record["http_status"] = http_status
        updated.append(record)
        by_path[(archive, relative)] = record

    return updated, by_path


def _csv_status_maps(
    csv_table: Table,
    resource_by_path: dict[tuple[str, str], dict[str, Any]],
    transforms: list[TransformResult],
    not_automated: list[dict[str, str]],
    archive_roots: dict[str, Path],
    run_at: str,
) -> list[dict[str, Any]]:
    transform_by_path = {(item.archive, item.output_path): item for item in transforms}
    manual_by_path = {(item.get("archive", ""), item.get("output_path", "")): item for item in not_automated}
    rows: list[dict[str, Any]] = []

    for row_number, original in zip(csv_table.row_numbers, csv_table.records):
        record = dict(original)
        archive = record.get("Archive", "")
        relative = record.get("Chemin dans archive", "")
        path = _get_file(archive_roots, archive, relative)
        transform = transform_by_path.get((archive, relative))
        manual = manual_by_path.get((archive, relative))
        resource = resource_by_path.get((archive, relative))

        if transform is not None:
            if transform.success:
                status = "Dérivé actualisé"
                detail = transform.transformation
                byte_count = transform.size_bytes
                digest = transform.sha256
                line_count = transform.rows
            else:
                status = (
                    "Dérivé bloqué — version précédente conservée"
                    if path and path.is_file()
                    else "Dérivé bloqué — aucun fichier disponible"
                )
                detail = transform.error
                byte_count, digest = _file_metadata(path)
                line_count = _csv_data_row_count(path) if path and path.is_file() else 0
        elif manual is not None:
            status = (
                "Transcription non actualisée — version précédente conservée"
                if path and path.is_file()
                else "Transcription requise — aucun fichier conservé"
            )
            detail = manual.get("reason", "")
            byte_count, digest = _file_metadata(path)
            line_count = _csv_data_row_count(path) if path and path.is_file() else 0
        elif resource is not None:
            status = resource["status"]
            detail = ""
            byte_count, digest = resource["size_bytes"], resource["sha256"]
            line_count = _csv_data_row_count(path) if path and path.is_file() else 0
        elif path and path.is_file():
            status = "Conservé depuis la version précédente — aucune actualisation directe"
            detail = ""
            byte_count, digest = _file_metadata(path)
            line_count = _csv_data_row_count(path)
        else:
            status = "Bloqué — fichier absent"
            detail = "Aucun fichier trouvé dans l’archive courante."
            byte_count, digest, line_count = 0, "", 0

        record["row_number"] = row_number
        record["rows"] = line_count
        record["size_bytes"] = byte_count
        record["sha256"] = digest
        record["update_status"] = status
        record["precision"] = _note_with_status(
            original.get("Précision", ""), run_at, status, detail
        )
        rows.append(record)
    return rows


def _source_coverage_rows(
    sources: Table,
    resource_records: tuple[dict[str, str], ...],
) -> list[dict[str, str]]:
    resource_urls = {
        record.get("URL source", "").strip()
        for record in resource_records
        if record.get("URL source", "").strip()
    }
    coverage: list[dict[str, str]] = []
    url_fields = ("URL principale", "Lien alternatif / repli", "Lien CSV / export")
    for original in sources.records:
        record = dict(original)
        matched = list(dict.fromkeys(
            original.get(field, "").strip()
            for field in url_fields
            if original.get(field, "").strip() in resource_urls
        ))
        match_count = sum(
            1
            for resource in resource_records
            if resource.get("URL source", "").strip() in matched
        )
        record["Correspondance URL exacte"] = " | ".join(matched)
        record["Nombre de ressources à URL exacte"] = str(match_count)
        record["Couverture automatique"] = (
            "URL exacte présente dans l’onglet Ressources"
            if matched
            else "Référence conservée — aucun URL exact lié; aucune correspondance inférée"
        )
        coverage.append(record)
    return coverage


def _blocked_rows(
    resource_rows: list[dict[str, Any]],
    csv_rows: list[dict[str, Any]],
    transforms: list[TransformResult],
    not_automated: list[dict[str, str]],
) -> list[dict[str, str]]:
    blocked: list[dict[str, str]] = []
    for row in resource_rows:
        status = str(row.get("status", ""))
        if "bloqué" in status.casefold() or "non actualisé" in status.casefold() or "requise" in status.casefold():
            blocked.append(
                {
                    "Catégorie": "Ressource",
                    "Identifiant": str(row.get("row_number", "")),
                    "Fichier": str(row.get("Fichier", "")),
                    "Archive": str(row.get("Archive", "")),
                    "URL source": str(row.get("URL source", "")),
                    "Statut": status,
                    "HTTP": str(row.get("http_status") or ""),
                    "Octets conservés": str(row.get("size_bytes", "")),
                    "SHA-256 conservé": str(row.get("sha256", "")),
                    "Détail": str(row.get("precision", "")),
                }
            )
    for item in transforms:
        if not item.success:
            blocked.append(
                {
                    "Catégorie": "Transformation",
                    "Identifiant": "",
                    "Fichier": item.output_path,
                    "Archive": item.archive,
                    "URL source": item.source_url,
                    "Statut": "Transformation non exécutée",
                    "HTTP": "",
                    "Octets conservés": "",
                    "SHA-256 conservé": "",
                    "Détail": item.error,
                }
            )
    for item in not_automated:
        blocked.append(
            {
                "Catégorie": "Non automatisé",
                "Identifiant": "",
                "Fichier": item.get("output_path", ""),
                "Archive": item.get("archive", ""),
                "URL source": item.get("source_url", ""),
                "Statut": "Aucune mise à jour automatique",
                "HTTP": "",
                "Octets conservés": "",
                "SHA-256 conservé": "",
                "Détail": item.get("reason", ""),
            }
        )
    return blocked


def _summary(
    registry: Registry,
    direct_outcomes: list[ResourceOutcome],
    transforms: list[TransformResult],
    not_automated: list[dict[str, str]],
    resource_rows: list[dict[str, Any]],
    csv_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    direct_success = sum(1 for item in direct_outcomes if item.status == "Téléchargé")
    direct_blocked = sum(1 for item in direct_outcomes if item.status.startswith("Bloqué"))
    transformed = sum(1 for item in transforms if item.success)
    transform_failed = sum(1 for item in transforms if not item.success)
    sources_matched = sum(
        1
        for source in registry.sources.records
        if any(
            source.get(field, "").strip()
            and any(source.get(field, "").strip() == r.get("URL source", "").strip() for r in registry.resources.records)
            for field in ("URL principale", "Lien alternatif / repli", "Lien CSV / export")
        )
    )
    not_attempted = sum(1 for item in direct_outcomes if not item.attempted)
    attempted = len(direct_outcomes) - not_attempted
    return {
        "sources_registre": len(registry.sources.records),
        "jeux_data_gov_ma_retenus": len(registry.table("Jeux data.gov.ma").records),
        "ressources_registre": len(registry.resources.records),
        "csv_repertories": len(registry.csv_formats.records),
        "telechargements_directs_tentes": attempted,
        "telechargements_directs_non_tentes": not_attempted,
        "telechargements_directs_reussis": direct_success,
        "telechargements_directs_bloques": direct_blocked,
        "derivations_reussies": transformed,
        "derivations_en_echec": transform_failed,
        "transcriptions_ou_derives_non_automatises": len(not_automated),
        "ressources_avec_version_precedente": sum(1 for row in resource_rows if row.get("retained_previous")),
        "csv_avec_fichier": sum(1 for row in csv_rows if row.get("size_bytes", 0)),
        "sources_avec_url_exacte_dans_ressources": sources_matched,
        "collecte_exhaustive": False,
    }


def _guide_text(
    run_at: str,
    summary: dict[str, Any],
    blocked_rows: list[dict[str, str]],
    not_automated: list[dict[str, str]],
    dated_archive_names: list[str],
) -> str:
    failure_lines = []
    for item in blocked_rows[:40]:
        path = item.get("Fichier", "")
        status = item.get("Statut", "")
        detail = item.get("Détail", "")
        failure_lines.append(f"- `{path}` — {status}. {detail}")
    if len(blocked_rows) > 40:
        failure_lines.append(f"- … {len(blocked_rows) - 40} autres entrées dans `sources_bloquees.csv`." )
    if not failure_lines:
        failure_lines = ["- Aucun blocage ni conversion en attente détecté dans les ressources suivies."]

    manual_lines = [
        f"- `{item.get('output_path', '')}` — {item.get('reason', '')}"
        for item in not_automated[:40]
    ] or ["- Aucune transcription manuelle recensée."]

    counts = "\n".join(f"- **{key.replace('_', ' ')}** : {value}" for key, value in summary.items())
    archives = "\n".join(f"- `{name}`" for name in dated_archive_names)
    return f"""# Guide d’exécution — données économiques du Maroc

Dernière exécution UTC : **{run_at}**.

## Périmètre et règles

- Le classeur de référence contient {summary['sources_registre']} sources; la collecte exploite les ressources détaillées de l’onglet **Ressources** et n’est pas exhaustive.
- Les fichiers natifs sont conservés. Les CSV natifs, dérivés et transcriptions sont distingués; aucune valeur manquante n’est inventée.
- Les données marocaines officielles, les séries internationales (FAO, Banque mondiale, ONU) et les indicateurs mondiaux/proxies restent identifiés séparément. Un indice mondial ou une série de commerce extérieur ne remplace pas un prix marocain domestique.
- Quand une URL échoue, la réponse est signalée. Si un fichier antérieur existe, il est conservé uniquement avec un statut explicite de version précédente.
- Les transformations automatiques sont limitées aux conversions déclarées dans le code (HCP/Excel, FAOSTAT/ZIP filtré Maroc, World Bank/WDI JSON et UN Comtrade/JSON). Les CSV transcrits manuellement ne sont pas actualisés automatiquement.

## Résumé de l’exécution

{counts}

## Sources bloquées ou traitements à vérifier

{chr(10).join(failure_lines)}

## Transcriptions et conversions non automatisées

{chr(10).join(manual_lines)}

## Archives datées produites

{archives}

## Fichiers de suivi

- `registre_ticket_backlog_1_maroc.xlsx` : classeur de référence avec les statuts, tailles et empreintes actualisés.
- `registre_sources.csv` : instantané des 81 sources du registre.
- `registre_ressources.csv` : ressources et statuts de téléchargement, octets et empreintes.
- `registre_csv_formats.csv` : nature, lignes, taille, empreinte et statut des CSV.
- `couverture_sources.csv` : correspondances d’URL exactes uniquement; aucune correspondance n’est inférée.
- `sources_bloquees.csv` : erreurs HTTP, conversions en échec et éléments non automatisés.
- `manifeste_integrite.csv` : taille et SHA-256 des fichiers des trois archives (le manifeste ne s’auto-référence pas).

Le runner de planification n’est pas encore choisi ni authentifié; aucune exécution hebdomadaire n’est active. Après ce choix, planifier la commande CLI de publication et vérifier les droits Google Drive/Sheets avant le premier cycle automatisé.
"""


def _write_report(path: Path, run_at: str, summary: dict[str, Any], blocked_rows: list[dict[str, str]], dated_archives: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "run_at_utc": run_at,
        "summary": summary,
        "dated_archives": dated_archives,
        "blocked_or_manual_entries": len(blocked_rows),
        "collection_exhaustive": False,
        "provenance_policy": "Valeurs non inventées; fichiers natifs conservés; transformations déclarées et traçables.",
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _manifest_rows(
    archive_roots: dict[str, Path],
    resource_rows: list[dict[str, Any]],
    csv_rows: list[dict[str, Any]],
) -> list[list[str]]:
    metadata: dict[tuple[str, str], dict[str, str]] = {}
    for row in resource_rows:
        key = (str(row.get("Archive", "")), str(row.get("Fichier", "")))
        metadata[key] = {
            "source_url": str(row.get("URL source", "")),
            "nature": str(row.get("Accès / méthode", "Natif")),
            "status": str(row.get("status", "")),
        }
    for row in csv_rows:
        key = (str(row.get("Archive", "")), str(row.get("Chemin dans archive", "")))
        existing = metadata.get(key, {})
        metadata[key] = {
            "source_url": existing.get("source_url") or str(row.get("URL source", "")),
            "nature": str(row.get("Nature", existing.get("nature", "CSV"))),
            "status": str(row.get("update_status", existing.get("status", ""))),
        }

    rows: list[list[str]] = []
    for archive_name in ARCHIVE_NAMES:
        for item in inventory_tree(archive_roots[archive_name]):
            details = metadata.get((archive_name, item.path), {})
            nature = details.get("nature", "Archive précédente non suivie par ressource")
            status = details.get("status", "Conservé depuis l’archive précédente")
            if item.path.startswith("livrables/"):
                nature = "Livrable généré"
                status = "Généré par l’exécution courante"
            rows.append(
                [
                    archive_name,
                    item.path,
                    str(item.size_bytes),
                    item.sha256,
                    nature,
                    details.get("source_url", ""),
                    status,
                ]
            )
    return rows


def include_register_export(
    *,
    workbook_path: str | Path,
    artifacts: PreparedArtifacts,
    archive_roots: dict[str, Path],
    resource_rows: list[dict[str, Any]],
    csv_rows: list[dict[str, Any]],
) -> None:
    """Include the updated XLSX snapshot, then refresh the manifest over all contents."""
    source = Path(workbook_path)
    destination = artifacts.files["guide_execution.md"].parent / "registre_ticket_backlog_1_maroc.xlsx"
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.resolve() != destination.resolve():
        shutil.copyfile(source, destination)
    for archive_root in archive_roots.values():
        target = archive_root / "livrables" / destination.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(destination, target)
        prior_manifest = archive_root / "livrables" / "manifeste_integrite.csv"
        if prior_manifest.exists():
            prior_manifest.unlink()

    manifest_path = artifacts.files["manifeste_integrite.csv"]
    manifest_headers = (
        "Archive",
        "Chemin interne",
        "Octets",
        "SHA-256",
        "Nature",
        "URL source",
        "Statut",
    )
    _write_csv(
        manifest_path,
        manifest_headers,
        _manifest_rows(archive_roots, resource_rows, csv_rows),
    )
    for archive_root in archive_roots.values():
        shutil.copyfile(manifest_path, archive_root / "livrables" / manifest_path.name)
    artifacts.files["registre_ticket_backlog_1_maroc.xlsx"] = destination


def prepare_artifacts(
    *,
    registry: Registry,
    archive_roots: dict[str, Path],
    direct_outcomes: list[ResourceOutcome],
    transforms: list[TransformResult],
    not_automated: list[dict[str, str]],
    output_dir: str | Path,
    run_at: str,
    dated_archive_names: list[str],
) -> PreparedArtifacts:
    output_root = Path(output_dir)
    livrables = output_root / "livrables"
    livrables.mkdir(parents=True, exist_ok=True)

    resource_rows, resource_by_path = _resource_status_maps(
        registry.resources,
        direct_outcomes,
        transforms,
        not_automated,
        archive_roots,
        run_at,
    )
    csv_rows = _csv_status_maps(
        registry.csv_formats,
        resource_by_path,
        transforms,
        not_automated,
        archive_roots,
        run_at,
    )
    coverage_rows = _source_coverage_rows(registry.sources, registry.resources.records)
    blocked_rows = _blocked_rows(resource_rows, csv_rows, transforms, not_automated)
    summary = _summary(registry, direct_outcomes, transforms, not_automated, resource_rows, csv_rows)

    source_path = livrables / "registre_sources.csv"
    _write_csv(source_path, registry.sources.headers, _table_rows(registry.sources, list(registry.sources.records)))

    resources_path = livrables / "registre_ressources.csv"
    resource_headers = list(registry.resources.headers) + ["Statut actualisation", "Dernière tentative UTC"]
    resource_output_rows = []
    for row in resource_rows:
        original_values = [row.get(header, "") for header in registry.resources.headers]
        original_values[registry.resources.headers.index("Octets")] = row.get("size_bytes", "")
        original_values[registry.resources.headers.index("SHA-256")] = row.get("sha256", "")
        original_values[registry.resources.headers.index("Statut")] = row.get("status", "")
        original_values[registry.resources.headers.index("Précision")] = row.get("precision", "")
        resource_output_rows.append(original_values + [row.get("status", ""), run_at])
    _write_csv(resources_path, resource_headers, resource_output_rows)

    csv_path = livrables / "registre_csv_formats.csv"
    csv_headers = list(registry.csv_formats.headers) + ["SHA-256", "Statut actualisation", "Dernière tentative UTC"]
    csv_output_rows = []
    for row in csv_rows:
        original_values = [row.get(header, "") for header in registry.csv_formats.headers]
        original_values[registry.csv_formats.headers.index("Lignes hors en-tête")] = row.get("rows", "")
        original_values[registry.csv_formats.headers.index("Octets")] = row.get("size_bytes", "")
        original_values[registry.csv_formats.headers.index("Précision")] = row.get("precision", "")
        csv_output_rows.append(
            original_values + [row.get("sha256", ""), row.get("update_status", ""), run_at]
        )
    _write_csv(csv_path, csv_headers, csv_output_rows)

    coverage_path = livrables / "couverture_sources.csv"
    coverage_headers = list(registry.sources.headers) + [
        "Correspondance URL exacte",
        "Nombre de ressources à URL exacte",
        "Couverture automatique",
    ]
    _write_csv(
        coverage_path,
        coverage_headers,
        [[row.get(header, "") for header in coverage_headers] for row in coverage_rows],
    )

    blocked_path = livrables / "sources_bloquees.csv"
    blocked_headers = (
        "Catégorie",
        "Identifiant",
        "Fichier",
        "Archive",
        "URL source",
        "Statut",
        "HTTP",
        "Octets conservés",
        "SHA-256 conservé",
        "Détail",
    )
    _write_csv(blocked_path, blocked_headers, [[row.get(header, "") for header in blocked_headers] for row in blocked_rows])

    report_path = livrables / "rapport_run.json"
    _write_report(report_path, run_at, summary, blocked_rows, dated_archive_names)
    guide_path = livrables / "guide_execution.md"
    guide_path.write_text(
        _guide_text(run_at, summary, blocked_rows, not_automated, dated_archive_names),
        encoding="utf-8",
    )

    # Mirror current deliverables into every archive, while retaining all source bytes.
    for archive_root in archive_roots.values():
        destination = archive_root / "livrables"
        destination.mkdir(parents=True, exist_ok=True)
        for source in (source_path, resources_path, csv_path, coverage_path, blocked_path, report_path, guide_path):
            shutil.copyfile(source, destination / source.name)

    manifest_path = livrables / "manifeste_integrite.csv"
    # Avoid counting a previous manifest as though its old hash were still current.
    for archive_root in archive_roots.values():
        previous_manifest = archive_root / "livrables" / manifest_path.name
        if previous_manifest.exists():
            previous_manifest.unlink()
    manifest_headers = (
        "Archive",
        "Chemin interne",
        "Octets",
        "SHA-256",
        "Nature",
        "URL source",
        "Statut",
    )
    _write_csv(
        manifest_path,
        manifest_headers,
        _manifest_rows(archive_roots, resource_rows, csv_rows),
    )
    for archive_root in archive_roots.values():
        shutil.copyfile(manifest_path, archive_root / "livrables" / manifest_path.name)

    files = {
        "registre_sources.csv": source_path,
        "registre_ressources.csv": resources_path,
        "registre_csv_formats.csv": csv_path,
        "couverture_sources.csv": coverage_path,
        "sources_bloquees.csv": blocked_path,
        "manifeste_integrite.csv": manifest_path,
        "guide_execution.md": guide_path,
        "rapport_run.json": report_path,
    }
    return PreparedArtifacts(files, resource_rows, csv_rows, coverage_rows, blocked_rows, summary)
