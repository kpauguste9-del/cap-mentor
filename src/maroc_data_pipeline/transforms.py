from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

from openpyxl import load_workbook

from .archives import sha256_file
from .constants import ARCHIVE_NAMES
from .registry import Registry, Table, cell_text
from .security import safe_relative_path


@dataclass(frozen=True)
class TransformResult:
    filename: str
    archive: str
    output_path: str
    source_url: str
    transformation: str
    success: bool
    rows: int
    size_bytes: int
    sha256: str
    error: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TransformSpec:
    kind: str
    source_code: str = ""
    frequency: str = ""
    base: str = ""
    series_filter: tuple[str, ...] = ()
    geography_filter: tuple[str, ...] = ()


HCP_SPECS: dict[str, TransformSpec] = {
    "hcp_ipc_annuel.csv": TransformSpec("hcp_wide", "data_i3981", "Annuelle", "Base 100 2017"),
    "hcp_ipc_mensuel.csv": TransformSpec("hcp_wide", "data_i4166", "Mensuelle", "Base 100 2017"),
    "hcp_ipc_alimentation_carburants_national_mensuel.csv": TransformSpec(
        "hcp_wide",
        "data_i4166",
        "Mensuelle",
        "Base 100 2017",
        (
            "(GR) GENERAL",
            "(01) PRODUITS ALIMENTAIRES ET BOISSONS NON ALCOOLISÉES",
            "(0722) CARBURANTS ET LUBRIFIANTS POUR VEHICULES DE TOURISME",
        ),
        ("National",),
    ),
    "hcp_ipp_mensuel.csv": TransformSpec("hcp_wide", "data_i4167", "Mensuelle", "Base 100 2018"),
    "hcp_ipp_mensuel_base2010.csv": TransformSpec("hcp_wide", "data_i3670", "Mensuelle", "Base 100 2010"),
    "hcp_ipp_annuel_base2010.csv": TransformSpec("hcp_wide", "data_i1418", "Annuelle", "Base 100 2010"),
    "hcp_cout_vie_historique.csv": TransformSpec("hcp_wide", "data_i2148", "Annuelle", "Base 100 1972–73"),
    "agriculture_production_vegetale_2010_2022.csv": TransformSpec(
        "agriculture_table", "production-vegetale-2010-2022"
    ),
    "agriculture_cheptel_2010_2021.csv": TransformSpec("agriculture_table", "cheptel-2010-2021"),
}

FAOSTAT_SPECS: dict[str, tuple[str, str]] = {
    "fao_faostat_maroc_indices_prix_consommation.csv": (
        "catalogue/faostat_CP.zip",
        "ConsumerPriceIndices_E_All_Data_(Normalized).csv",
    ),
    "fao_faostat_maroc_prix_producteurs.csv": (
        "catalogue/faostat_PP.zip",
        "Prices_E_All_Data_(Normalized).csv",
    ),
    "fao_faostat_maroc_engrais_produits.csv": (
        "catalogue/faostat_RFB.zip",
        "Inputs_FertilizersProduct_E_All_Data_(Normalized).csv",
    ),
    "fao_faostat_maroc_engrais_nutriments.csv": (
        "catalogue/faostat_RFN.zip",
        "Inputs_FertilizersNutrient_E_All_Data_(Normalized).csv",
    ),
}

COMTRADE_NAME = re.compile(r"^un_comtrade_maroc_\d{4}_\d+\.csv$", re.IGNORECASE)
WORLD_BANK_CSV = "worldbank_maroc_indicateurs.csv"
WORLD_BANK_HEADERS = (
    "indicateur",
    "indicateur_libelle",
    "pays",
    "code_pays",
    "annee",
    "valeur",
    "unite",
    "source",
    "url",
)


class TransformError(ValueError):
    """An explicitly configured conversion cannot be completed safely."""


def _atomic_transform_output(target: Path, transform: Callable[[Path], Any]) -> Any:
    """Replace a derived file only after a complete conversion has succeeded."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    if partial.exists():
        partial.unlink()
    try:
        result = transform(partial)
        if not partial.is_file() or partial.stat().st_size == 0:
            raise TransformError(f"La transformation n’a pas produit de fichier exploitable: {target.name}")
        partial.replace(target)
        return result
    finally:
        if partial.exists():
            partial.unlink()


def _normalise(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold().strip()


def _as_csv_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return cell_text(value)


def _month_period(label: str) -> str:
    normal = _normalise(label).replace(".", " ").replace("_", " ")
    match = re.search(r"([a-z]+)[\s/-]*(20\d{2})", normal)
    if not match:
        raise TransformError(f"Période mensuelle non reconnue: {label!r}")
    month_label, year = match.groups()
    month_prefixes = {
        1: ("janv", "janvier", "jan"),
        2: ("fevr", "fevrier", "fev", "feb"),
        3: ("mars", "mar"),
        4: ("avr", "avril", "apr"),
        5: ("mai", "may"),
        6: ("juin", "jun"),
        7: ("juill", "juillet", "juil", "jul"),
        8: ("aout", "aou", "aug"),
        9: ("septembre", "sept", "sep"),
        10: ("octobre", "oct"),
        11: ("novembre", "nov"),
        12: ("decembre", "dec", "decem"),
    }
    for month, prefixes in month_prefixes.items():
        if any(month_label.startswith(prefix) for prefix in prefixes):
            return f"{year}-{month:02d}"
    raise TransformError(f"Mois non reconnu dans la période: {label!r}")


def _year_period(label: Any) -> str:
    value = cell_text(label).strip()
    match = re.search(r"(?:19|20)\d{2}", value)
    if not match:
        raise TransformError(f"Période annuelle non reconnue: {label!r}")
    return match.group(0)


def _find_resource_source(resources: Table, source_code: str) -> dict[str, str]:
    matches = [
        record
        for record in resources.records
        if record.get("Jeu / code", "").strip().casefold() == source_code.casefold()
        and record.get("Archive", "") in ARCHIVE_NAMES
        and record.get("Fichier", "").lower().endswith((".xlsx", ".xlsm", ".xls"))
    ]
    if not matches:
        raise TransformError(f"Classeur natif absent du registre pour {source_code!r}.")
    # The source register keeps data and metadata files separately; prefer the data workbook.
    data_matches = [
        item for item in matches
        if "_data." in Path(item["Fichier"]).name.casefold()
        or "production-vegetale" in Path(item["Fichier"]).name.casefold()
        or "cheptel" in Path(item["Fichier"]).name.casefold()
    ]
    if data_matches:
        matches = data_matches
    return matches[0]


def _archive_file(archive_roots: dict[str, Path], archive_name: str, relative: str) -> Path:
    if archive_name not in archive_roots:
        raise TransformError(f"Archive inconnue dans le registre: {archive_name!r}")
    safe = safe_relative_path(relative)
    return archive_roots[archive_name].joinpath(*safe.parts)


def _write_csv(path: Path, headers: Iterable[str], rows: Iterable[Iterable[Any]], *, bom: bool = True) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoding = "utf-8-sig" if bom else "utf-8"
    count = 0
    with path.open("w", encoding=encoding, newline="") as stream:
        writer = csv.writer(stream, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(list(headers))
        for row in rows:
            writer.writerow([_as_csv_value(value) for value in row])
            count += 1
    return count


def _transform_hcp_wide(
    source_path: Path,
    output_path: Path,
    spec: TransformSpec,
    source_url: str,
) -> int:
    if not source_path.is_file():
        raise TransformError(f"Classeur HCP introuvable: {source_path.as_posix()}")
    try:
        workbook = load_workbook(io.BytesIO(source_path.read_bytes()), read_only=True, data_only=True)
    except Exception as exc:
        raise TransformError(f"Classeur HCP invalide: {exc}") from exc

    headers = ("geographie", "serie", "periode", "frequence", "valeur", "unite", "base", "source", "url")
    allowed = set(spec.series_filter)
    try:
        worksheet = workbook[workbook.sheetnames[0]]
        iterator = worksheet.iter_rows(values_only=True)
        title_row = next(iterator, ())
        column_header_row = next(iterator, ())
        column_headers = [cell_text(item).strip() for item in column_header_row]
        while column_headers and not column_headers[-1]:
            column_headers.pop()
        if len(column_headers) < 2:
            raise TransformError("Le classeur HCP ne contient pas de ligne d’en-tête exploitable.")

        first_header = _normalise(column_headers[0])
        two_label_columns = first_header in {"ville", "villes", "geographie", "geographic", "area"}
        dimensions = 2 if two_label_columns else 1
        if len(column_headers) <= dimensions:
            raise TransformError("Le classeur HCP ne contient pas de périodes après les libellés.")
        periods = column_headers[dimensions:]
        if spec.frequency == "Mensuelle":
            periods = [_month_period(value) for value in periods]
        else:
            periods = [_year_period(value) for value in periods]

        def observations() -> Iterable[tuple[Any, ...]]:
            for row in iterator:
                values = list(row[: len(column_headers)])
                values.extend([None] * (len(column_headers) - len(values)))
                labels = values[:dimensions]
                if not any(value not in (None, "") for value in labels):
                    continue
                if dimensions == 2:
                    geography, series = cell_text(labels[0]).strip(), cell_text(labels[1]).strip()
                else:
                    geography, series = "National", cell_text(labels[0]).strip()
                if spec.geography_filter and geography not in spec.geography_filter:
                    continue
                if allowed and series not in allowed:
                    continue
                for period, value in zip(periods, values[dimensions:]):
                    if value is None or value == "":
                        continue
                    yield (
                        geography,
                        series,
                        period,
                        spec.frequency,
                        value,
                        "Indice",
                        spec.base,
                        "HCP via data.gov.ma",
                        source_url,
                    )

        count = _write_csv(output_path, headers, observations(), bom=True)
        if not count:
            raise TransformError("La conversion HCP n’a produit aucune valeur non vide.")
        return count
    finally:
        workbook.close()


def _transform_agriculture_table(source_path: Path, output_path: Path) -> int:
    if not source_path.is_file():
        raise TransformError(f"Classeur agricole introuvable: {source_path.as_posix()}")
    try:
        workbook = load_workbook(io.BytesIO(source_path.read_bytes()), read_only=True, data_only=True)
    except Exception as exc:
        raise TransformError(f"Classeur agricole invalide: {exc}") from exc
    try:
        worksheet = workbook[workbook.sheetnames[0]]
        iterator = worksheet.iter_rows(values_only=True)
        header = next(iterator, None)
        if not header:
            raise TransformError("Le classeur agricole est vide.")
        headers = [cell_text(item).strip() for item in header]
        if not any(headers):
            raise TransformError("Le classeur agricole ne contient pas d’en-tête.")
        rows = []
        for row in iterator:
            values = list(row[: len(headers)])
            values.extend([None] * (len(headers) - len(values)))
            if any(value not in (None, "") for value in values):
                rows.append(values)
        return _write_csv(output_path, headers, rows, bom=True)
    finally:
        workbook.close()


def _transform_faostat_zip(source_path: Path, member_name: str, output_path: Path) -> int:
    if not source_path.is_file():
        raise TransformError(f"ZIP FAOSTAT natif absent: {source_path.as_posix()}")
    try:
        with zipfile.ZipFile(source_path) as archive:
            candidate = next(
                (name for name in archive.namelist() if Path(name).name.casefold() == member_name.casefold()),
                None,
            )
            if candidate is None:
                raise TransformError(f"CSV FAOSTAT attendu absent du ZIP: {member_name}")
            with archive.open(candidate) as binary_stream:
                text_stream = io.TextIOWrapper(binary_stream, encoding="utf-8-sig", newline="")
                reader = csv.DictReader(text_stream, delimiter=",")
                if not reader.fieldnames or "Area" not in reader.fieldnames:
                    raise TransformError("Le CSV FAOSTAT ne contient pas la colonne Area attendue.")
                headers = list(reader.fieldnames)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                count = 0
                with output_path.open("w", encoding="utf-8-sig", newline="") as output_stream:
                    writer = csv.DictWriter(
                        output_stream,
                        fieldnames=headers,
                        delimiter=";",
                        lineterminator="\r\n",
                        extrasaction="ignore",
                    )
                    writer.writeheader()
                    for row in reader:
                        if row.get("Area", "").strip().casefold() == "morocco":
                            writer.writerow(row)
                            count += 1
                if count == 0:
                    raise TransformError("Le filtre FAOSTAT n’a renvoyé aucune ligne pour Morocco.")
                return count
    except (OSError, zipfile.BadZipFile, csv.Error, UnicodeError) as exc:
        if isinstance(exc, TransformError):
            raise
        raise TransformError(f"Lecture du ZIP/CSV FAOSTAT impossible: {exc}") from exc


def _world_bank_records(source_path: Path) -> list[dict[str, Any]]:
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TransformError(f"Réponse World Bank JSON invalide ({source_path.name}): {exc}") from exc
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        raise TransformError(f"Structure de réponse World Bank inattendue: {source_path.name}")
    return [item for item in payload[1] if isinstance(item, dict)]


def _transform_world_bank(
    resources: Table,
    archive_roots: dict[str, Path],
    output_path: Path,
    *,
    prior_output_path: Path | None = None,
) -> tuple[int, list[str]]:
    source_rows = [
        resource
        for resource in resources.records
        if resource.get("Archive") == "03_institutions_international.zip"
        and Path(resource.get("Fichier", "")).name.casefold().startswith("worldbank_maroc_")
        and Path(resource.get("Fichier", "")).suffix.casefold() == ".json"
    ]
    if not source_rows:
        raise TransformError("Aucune réponse JSON WDI nationale n’est inscrite dans Ressources.")

    output_rows: list[tuple[Any, ...]] = []
    urls: list[str] = []
    preserved_units: dict[str, str] = {}
    previous_csv = prior_output_path or output_path
    if previous_csv.is_file():
        try:
            with previous_csv.open("r", encoding="utf-8-sig", newline="") as prior_stream:
                prior_reader = csv.DictReader(prior_stream, delimiter=";")
                for prior in prior_reader:
                    code = prior.get("indicateur", "")
                    unit = prior.get("unite", "")
                    if code and unit:
                        preserved_units.setdefault(code, unit)
        except (OSError, UnicodeError, csv.Error):
            # The API's own unit field remains the fallback if the prior derivative is unreadable.
            preserved_units = {}
    for source in source_rows:
        relative = source.get("Fichier", "")
        source_path = _archive_file(archive_roots, source["Archive"], relative)
        source_url = source.get("URL source", "")
        urls.append(source_url)
        for item in _world_bank_records(source_path):
            indicator = item.get("indicator") or {}
            country = item.get("country") or {}
            value = item.get("value")
            if value is None:
                continue
            output_rows.append(
                (
                    indicator.get("id", ""),
                    indicator.get("value", ""),
                    country.get("value", "Maroc"),
                    item.get("countryiso3code", "MAR"),
                    item.get("date", ""),
                    value,
                    item.get("unit", "") or preserved_units.get(indicator.get("id", ""), ""),
                    "Banque mondiale WDI",
                    source_url,
                )
            )
    if not output_rows:
        raise TransformError("Les réponses WDI ne contiennent aucune observation numérique.")
    return _write_csv(output_path, WORLD_BANK_HEADERS, output_rows, bom=True), urls


def _transform_comtrade(resources: Table, archive_roots: dict[str, Path], output_row: dict[str, str], output_path: Path) -> tuple[int, str]:
    source_url = output_row.get("URL source", "")
    candidates = [
        item
        for item in resources.records
        if item.get("Archive") == "03_institutions_international.zip"
        and Path(item.get("Fichier", "")).suffix.casefold() == ".json"
        and item.get("URL source", "") == source_url
        and Path(item.get("Fichier", "")).name.casefold().startswith("un_comtrade_maroc_")
    ]
    if not candidates:
        raise TransformError(f"Réponse JSON UN Comtrade absente pour {output_row.get('Fichier', '')}.")
    source_path = _archive_file(archive_roots, candidates[0]["Archive"], candidates[0]["Fichier"])
    try:
        payload = json.loads(source_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TransformError(f"Réponse UN Comtrade JSON invalide: {exc}") from exc
    if payload.get("error"):
        raise TransformError(f"UN Comtrade a renvoyé une erreur: {str(payload['error'])[:300]}")
    data = payload.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise TransformError("Réponse UN Comtrade sans tableau data exploitable.")
    fields = list(data[0].keys())
    rows = [[item.get(field) for field in fields] for item in data if isinstance(item, dict)]
    return _write_csv(output_path, fields, rows, bom=False), candidates[0].get("URL source", "")


def _record_output_path(record: dict[str, str], archive_roots: dict[str, Path]) -> Path:
    archive_name = record.get("Archive", "")
    relative = record.get("Chemin dans archive", "")
    if not relative:
        raise TransformError(f"Chemin de sortie absent pour {record.get('Fichier', '')!r}.")
    return _archive_file(archive_roots, archive_name, relative)


def generate_derived_csvs(
    registry: Registry,
    archive_roots: dict[str, Path],
) -> tuple[list[TransformResult], list[dict[str, str]]]:
    """Regenerate only the explicitly documented deterministic conversions."""
    resources = registry.resources
    csv_table = registry.csv_formats
    results: list[TransformResult] = []
    not_automated: list[dict[str, str]] = []

    for record in csv_table.records:
        filename = Path(record.get("Fichier", "")).name
        nature = record.get("Nature", "").casefold()
        target_archive = record.get("Archive", "")
        relative_output = record.get("Chemin dans archive", "")
        source_url = record.get("URL source", "")
        if not filename.lower().endswith(".csv"):
            continue

        spec = HCP_SPECS.get(filename)
        if spec is not None:
            try:
                source_record = _find_resource_source(resources, spec.source_code)
                source_path = _archive_file(
                    archive_roots,
                    source_record["Archive"],
                    source_record["Fichier"],
                )
                target = _record_output_path(record, archive_roots)
                if spec.kind == "hcp_wide":
                    rows = _atomic_transform_output(
                        target,
                        lambda temporary: _transform_hcp_wide(
                            source_path, temporary, spec, source_url
                        ),
                    )
                    method = f"Extraction XLSX officielle ({spec.source_code})"
                else:
                    rows = _atomic_transform_output(
                        target,
                        lambda temporary: _transform_agriculture_table(source_path, temporary),
                    )
                    method = f"Extraction Excel officielle ({spec.source_code})"
                size, digest = sha256_file(target)
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, method, True, rows, size, digest, "")
                )
            except Exception as exc:
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, spec.kind, False, 0, 0, "", str(exc)[:700])
                )
            continue

        faostat_spec = FAOSTAT_SPECS.get(filename)
        if faostat_spec is not None:
            input_relative, member_name = faostat_spec
            try:
                source_path = _archive_file(archive_roots, "03_institutions_international.zip", input_relative)
                target = _record_output_path(record, archive_roots)
                rows = _atomic_transform_output(
                    target,
                    lambda temporary: _transform_faostat_zip(source_path, member_name, temporary),
                )
                size, digest = sha256_file(target)
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, "Filtrage Maroc du ZIP FAOSTAT officiel", True, rows, size, digest, "")
                )
            except Exception as exc:
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, "Filtrage Maroc du ZIP FAOSTAT officiel", False, 0, 0, "", str(exc)[:700])
                )
            continue

        if filename == WORLD_BANK_CSV:
            try:
                target = _record_output_path(record, archive_roots)
                rows, urls = _atomic_transform_output(
                    target,
                    lambda temporary: _transform_world_bank(
                        resources,
                        archive_roots,
                        temporary,
                        prior_output_path=target,
                    ),
                )
                size, digest = sha256_file(target)
                results.append(
                    TransformResult(filename, target_archive, relative_output, ";".join(sorted(set(urls))), "Dérivation des réponses API World Bank WDI", True, rows, size, digest, "")
                )
            except Exception as exc:
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, "Dérivation des réponses API World Bank WDI", False, 0, 0, "", str(exc)[:700])
                )
            continue

        if COMTRADE_NAME.fullmatch(filename):
            try:
                target = _record_output_path(record, archive_roots)
                rows, used_url = _atomic_transform_output(
                    target,
                    lambda temporary: _transform_comtrade(resources, archive_roots, record, temporary),
                )
                size, digest = sha256_file(target)
                results.append(
                    TransformResult(filename, target_archive, relative_output, used_url, "Dérivation de la réponse JSON UN Comtrade", True, rows, size, digest, "")
                )
            except Exception as exc:
                results.append(
                    TransformResult(filename, target_archive, relative_output, source_url, "Dérivation de la réponse JSON UN Comtrade", False, 0, 0, "", str(exc)[:700])
                )
            continue

        if "transcription" in nature:
            explanation = "Transcription manuelle: aucun remplacement automatique des valeurs."
        elif "dérivé" in nature:
            explanation = "Transformation déterministe non configurée pour ce fichier."
        else:
            continue
        not_automated.append(
            {
                "filename": filename,
                "archive": target_archive,
                "output_path": relative_output,
                "source_url": source_url,
                "nature": record.get("Nature", ""),
                "reason": explanation,
            }
        )

    return results, not_automated
