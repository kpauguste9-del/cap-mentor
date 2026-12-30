from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

from openpyxl import load_workbook

from .constants import (
    CSV_SHEET,
    DATA_GOV_CATALOG_SHEET,
    RESOURCE_SHEET,
    SHEET_HEADER_SCAN_ROWS,
    SOURCE_REGISTER_SHEET,
)


class RegistryError(ValueError):
    """The workbook does not match the documented source-register layout."""


def cell_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


@dataclass(frozen=True)
class Table:
    name: str
    headers: tuple[str, ...]
    records: tuple[dict[str, str], ...]
    row_numbers: tuple[int, ...]
    header_row: int

    @property
    def data_start_row(self) -> int:
        return self.header_row + 1

    def column_number(self, header: str) -> int:
        """Return the one-based worksheet column number for a header."""
        try:
            return self.headers.index(header) + 1
        except ValueError as exc:
            raise RegistryError(f"Colonne absente de l’onglet {self.name!r}: {header!r}") from exc


@dataclass(frozen=True)
class Registry:
    tables: dict[str, Table]
    source_workbook: Path

    def table(self, name: str) -> Table:
        try:
            return self.tables[name]
        except KeyError as exc:
            raise RegistryError(f"Onglet requis absent: {name!r}") from exc

    @property
    def sources(self) -> Table:
        return self.table(SOURCE_REGISTER_SHEET)

    @property
    def resources(self) -> Table:
        return self.table(RESOURCE_SHEET)

    @property
    def csv_formats(self) -> Table:
        return self.table(CSV_SHEET)


def _find_header_row(
    worksheet: Any,
    required_headers: Iterable[str],
    scan_rows: int = SHEET_HEADER_SCAN_ROWS,
) -> tuple[int, tuple[str, ...]]:
    required = {name.strip().casefold() for name in required_headers}
    for row_number, row in enumerate(
        worksheet.iter_rows(min_row=1, max_row=scan_rows, values_only=True), start=1
    ):
        headers = tuple(cell_text(value).strip() for value in row)
        normalized = {value.casefold() for value in headers if value}
        if required.issubset(normalized):
            # Drop trailing empty header cells without changing any real column positions.
            while headers and not headers[-1]:
                headers = headers[:-1]
            if len(set(headers)) != len(headers):
                raise RegistryError(f"En-têtes dupliqués dans l’onglet {worksheet.title!r}.")
            return row_number, headers
    raise RegistryError(
        f"En-têtes {sorted(required_headers)!r} introuvables dans l’onglet "
        f"{worksheet.title!r} (lignes examinées: 1–{scan_rows})."
    )


def _read_table(worksheet: Any, required_headers: Iterable[str]) -> Table:
    header_row, headers = _find_header_row(worksheet, required_headers)
    records: list[dict[str, str]] = []
    row_numbers: list[int] = []

    for row_number, row in enumerate(
        worksheet.iter_rows(min_row=header_row + 1, values_only=True),
        start=header_row + 1,
    ):
        values = list(row[: len(headers)])
        if not any(value is not None and cell_text(value) != "" for value in values):
            continue
        values.extend([None] * (len(headers) - len(values)))
        records.append({header: cell_text(value) for header, value in zip(headers, values)})
        row_numbers.append(row_number)

    return Table(
        name=worksheet.title,
        headers=headers,
        records=tuple(records),
        row_numbers=tuple(row_numbers),
        header_row=header_row,
    )


def load_registry_xlsx(path: str | Path) -> Registry:
    """Read the current six-tab source register export without changing it."""
    workbook_path = Path(path)
    if not workbook_path.is_file():
        raise RegistryError(f"Classeur de registre introuvable: {workbook_path}")

    try:
        # openpyxl requires a known suffix for paths, while Drive exports in this workspace
        # may be stored extensionless. BytesIO lets the file signature determine the format.
        workbook = load_workbook(io.BytesIO(workbook_path.read_bytes()), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl raises several format-specific exceptions.
        raise RegistryError(f"Impossible de lire le classeur {workbook_path}: {exc}") from exc

    requirements = {
        SOURCE_REGISTER_SHEET: {"ID", "URL principale", "Source / publication"},
        DATA_GOV_CATALOG_SHEET: {"Slug", "ID CKAN", "Page CKAN"},
        RESOURCE_SHEET: {"URL source", "Fichier", "Archive", "Statut"},
        CSV_SHEET: {"Fichier", "Nature", "Chemin dans archive", "URL source"},
    }
    tables: dict[str, Table] = {}
    try:
        for name, required in requirements.items():
            if name not in workbook.sheetnames:
                raise RegistryError(f"Onglet requis absent: {name!r}")
            tables[name] = _read_table(workbook[name], required)
    finally:
        workbook.close()

    if not tables[RESOURCE_SHEET].records:
        raise RegistryError("L’onglet Ressources ne contient aucune ressource exploitable.")
    return Registry(tables=tables, source_workbook=workbook_path)
