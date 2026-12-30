from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from .registry import Registry

try:
    from openpyxl import load_workbook
except ImportError as exc:  # pragma: no cover - dependency is declared in pyproject.toml
    load_workbook = None


REGISTER_EXPORT_NAME = "registre_ticket_backlog_1_maroc.xlsx"


def build_updated_register_xlsx(
    registry: Registry,
    resource_rows: list[dict[str, Any]],
    csv_rows: list[dict[str, Any]],
    destination: str | Path,
) -> Path:
    """Create an updated XLSX copy; the original workbook is never modified."""
    if load_workbook is None:
        raise RuntimeError("openpyxl est nécessaire pour produire le classeur de registre.")
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook = load_workbook(
        io.BytesIO(Path(registry.source_workbook).read_bytes()),
        read_only=False,
        data_only=False,
    )
    try:
        resource_table = registry.resources
        resource_sheet = workbook[resource_table.name]
        resource_column_headers = ("Octets", "SHA-256", "Statut", "Précision")
        for item in resource_rows:
            row_number = int(item["row_number"])
            values = {
                "Octets": item.get("size_bytes"),
                "SHA-256": item.get("sha256") or None,
                "Statut": item.get("status", ""),
                "Précision": item.get("precision", ""),
            }
            for header in resource_column_headers:
                resource_sheet.cell(row_number, resource_table.column_number(header)).value = values[header]

        csv_table = registry.csv_formats
        csv_sheet = workbook[csv_table.name]
        for item in csv_rows:
            row_number = int(item["row_number"])
            values = {
                "Lignes hors en-tête": item.get("rows"),
                "Octets": item.get("size_bytes"),
                "Précision": item.get("precision", ""),
            }
            for header, value in values.items():
                csv_sheet.cell(row_number, csv_table.column_number(header)).value = value
        workbook.save(target)
    finally:
        workbook.close()
    return target
