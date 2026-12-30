from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook, load_workbook

from maroc_data_pipeline.registry import load_registry_xlsx
from maroc_data_pipeline.transforms import (
    TransformSpec,
    _atomic_transform_output,
    _month_period,
    _transform_hcp_wide,
)
from maroc_data_pipeline.workbook import build_updated_register_xlsx


class RegistryAndTransformTests(unittest.TestCase):
    def _make_registry_workbook(self, path: Path) -> None:
        workbook = Workbook()
        source_sheet = workbook.active
        source_sheet.title = "Registre"
        source_sheet.append(["Registre de test"])
        source_sheet.append([])
        source_sheet.append([])
        source_sheet.append(["ID", "URL principale", "Source / publication"])
        source_sheet.append(["SRC-1", "https://example.org", "Source de test"])

        catalog = workbook.create_sheet("Jeux data.gov.ma")
        catalog.append(["Catalogue"])
        catalog.append([])
        catalog.append([])
        catalog.append(["Slug", "ID CKAN", "Page CKAN"])
        catalog.append(["jeu-test", "CKAN-1", "https://example.org/jeu-test"])

        resources = workbook.create_sheet("Ressources")
        resources.append(["Ressources"])
        resources.append([])
        resources.append([])
        resources.append(
            ["URL source", "Fichier", "Archive", "Statut", "Octets", "SHA-256", "Précision"]
        )
        resources.append(
            ["https://example.org/file.csv", "file.csv", "01_data_gov_maroc.zip", "Ancien", 10, "oldhash", "note"]
        )

        csv_formats = workbook.create_sheet("CSV & formats")
        csv_formats.append(["Formats"])
        csv_formats.append([])
        csv_formats.append([])
        csv_formats.append(
            ["Fichier", "Nature", "Chemin dans archive", "URL source", "Lignes hors en-tête", "Octets", "Précision"]
        )
        csv_formats.append(["file.csv", "Natif", "file.csv", "https://example.org/file.csv", 1, 10, "note"])
        workbook.save(path)
        workbook.close()

    def test_loads_extensionless_google_drive_export(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "register-export"
            self._make_registry_workbook(path)
            registry = load_registry_xlsx(path)
            self.assertEqual(len(registry.sources.records), 1)
            self.assertEqual(len(registry.resources.records), 1)
            self.assertEqual(registry.resources.row_numbers, (5,))
            self.assertEqual(registry.resources.records[0]["Fichier"], "file.csv")

    def test_updated_workbook_changes_only_owned_tracking_cells(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "register-export"
            self._make_registry_workbook(source)
            registry = load_registry_xlsx(source)
            resources = [
                {
                    "row_number": 5,
                    "size_bytes": 42,
                    "sha256": "a" * 64,
                    "status": "Téléchargé",
                    "precision": "note actualisée",
                }
            ]
            csv_rows = [{"row_number": 5, "rows": 7, "size_bytes": 42, "precision": "csv actualisé"}]
            destination = build_updated_register_xlsx(registry, resources, csv_rows, root / "updated.xlsx")
            workbook = load_workbook(destination, data_only=True)
            try:
                sheet = workbook["Ressources"]
                self.assertEqual(sheet.cell(5, 4).value, "Téléchargé")
                self.assertEqual(sheet.cell(5, 5).value, 42)
                self.assertEqual(sheet.cell(5, 6).value, "a" * 64)
                self.assertEqual(sheet.cell(5, 7).value, "note actualisée")
                self.assertEqual(sheet.cell(5, 1).value, "https://example.org/file.csv")
                csv_sheet = workbook["CSV & formats"]
                self.assertEqual(csv_sheet.cell(5, 5).value, 7)
                self.assertEqual(csv_sheet.cell(5, 6).value, 42)
            finally:
                workbook.close()

    def test_failed_transform_keeps_previous_csv_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "derived.csv"
            target.write_bytes(b"previous;valid\r\n1;2\r\n")

            def fail_after_partial_write(partial: Path) -> int:
                partial.write_bytes(b"partial;invalid\r\n")
                raise ValueError("synthetic conversion error")

            with self.assertRaisesRegex(ValueError, "synthetic conversion error"):
                _atomic_transform_output(target, fail_after_partial_write)

            self.assertEqual(target.read_bytes(), b"previous;valid\r\n1;2\r\n")
            self.assertFalse(Path(str(target) + ".part").exists())

    def test_hcp_wide_conversion_respects_filter_and_normalizes_period(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "hcp.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(["Indice des prix"])
            sheet.append(["Villes", "Divisions et groupes", "2025", "2024"])
            sheet.append(["National", "Série A", 120.5, 110])
            sheet.append(["National", "Série B", 130, 125])
            sheet.append(["Casablanca", "Série A", 150, 140])
            workbook.save(source)
            workbook.close()

            output = root / "converted.csv"
            spec = TransformSpec(
                "hcp_wide",
                "data_i3981",
                "Annuelle",
                "Base 100 2017",
                ("Série A",),
                ("National",),
            )
            count = _transform_hcp_wide(source, output, spec, "https://example.org/source.xlsx")
            with output.open("r", encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter=";"))

            self.assertEqual(count, 2)
            self.assertEqual([row["periode"] for row in rows], ["2025", "2024"])
            self.assertEqual({row["serie"] for row in rows}, {"Série A"})
            self.assertEqual(rows[0]["valeur"], "120.5")
            self.assertEqual(_month_period("Févr-2026"), "2026-02")
            self.assertEqual(_month_period("Août-2026"), "2026-08")


if __name__ == "__main__":
    unittest.main()
