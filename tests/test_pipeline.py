from __future__ import annotations

import csv
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook, load_workbook

from maroc_data_pipeline.constants import ARCHIVE_NAMES
from maroc_data_pipeline.pipeline import PipelineConfig, run_pipeline


class PipelineTests(unittest.TestCase):
    def _make_hcp_source(self, path: Path) -> None:
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["Indice des prix à la consommation (Base 100 2017)"])
        sheet.append(["Villes", "Divisions et groupes de produits", "2025", "2024"])
        sheet.append(["National", "(GR) GENERAL", 119.6, 118.7])
        sheet.append(["National", "(01) PRODUITS ALIMENTAIRES", 130.3, 129.2])
        workbook.save(path)
        workbook.close()

    def _make_registry(self, path: Path) -> None:
        workbook = Workbook()
        source_sheet = workbook.active
        source_sheet.title = "Registre"
        source_sheet.append(["Registre de test"])
        source_sheet.append([])
        source_sheet.append([])
        source_sheet.append(
            [
                "ID",
                "URL principale",
                "Source / publication",
                "Lien alternatif / repli",
                "Lien CSV / export",
            ]
        )
        source_sheet.append(
            ["SRC-1", "https://example.org", "Source officielle", "", ""]
        )

        catalog = workbook.create_sheet("Jeux data.gov.ma")
        catalog.append(["Catalogue de test"])
        catalog.append([])
        catalog.append([])
        catalog.append(["Slug", "ID CKAN", "Page CKAN"])
        catalog.append(["jeu-test", "CKAN-1", "https://example.org/jeu-test"])

        resources = workbook.create_sheet("Ressources")
        resources.append(["Ressources de test"])
        resources.append([])
        resources.append([])
        resources.append(
            [
                "Tâche",
                "Producteur",
                "Jeu / code",
                "Titre",
                "Ressource",
                "Format",
                "Accès / méthode",
                "URL source",
                "Fichier",
                "Octets",
                "SHA-256",
                "Statut",
                "Archive",
                "Précision",
            ]
        )
        resources.append(
            [
                "Ticket 1",
                "Test",
                "source-test",
                "Jeu de test",
                "CSV direct",
                "CSV",
                "Téléchargement direct",
                "https://example.org/direct.csv",
                "data/direct.csv",
                15,
                "oldsha",
                "Déjà présent",
                ARCHIVE_NAMES[0],
                "Fichier source",
            ]
        )
        resources.append(
            [
                "Ticket 1",
                "HCP",
                "data_i3981",
                "IPC annuel",
                "Classeur officiel",
                "XLSX",
                "Extraction XLSX officiel",
                "https://example.org/hcp.xlsx",
                "data_i3981/i_i3981_data.xlsx",
                0,
                "",
                "Référencé",
                ARCHIVE_NAMES[0],
                "Source native du dérivé",
            ]
        )

        csv_formats = workbook.create_sheet("CSV & formats")
        csv_formats.append(["Formats de test"])
        csv_formats.append([])
        csv_formats.append([])
        csv_formats.append(
            [
                "Fichier",
                "Nature",
                "Lignes hors en-tête",
                "Octets",
                "Chemin dans archive",
                "URL source",
                "Archive",
                "Précision",
            ]
        )
        csv_formats.append(
            [
                "hcp_ipc_annuel.csv",
                "Dérivé",
                0,
                0,
                "csv/hcp_ipc_annuel.csv",
                "https://example.org/hcp.xlsx",
                ARCHIVE_NAMES[1],
                "Test de conversion HCP",
            ]
        )
        workbook.save(path)
        workbook.close()

    def test_offline_end_to_end_builds_current_and_dated_archives(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            baseline_dir = root / "baselines"
            baseline_dir.mkdir()
            registry_path = root / "registry-export"
            self._make_registry(registry_path)

            hcp_path = root / "hcp_source.xlsx"
            self._make_hcp_source(hcp_path)
            for archive_name in ARCHIVE_NAMES:
                archive_path = baseline_dir / archive_name
                with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    if archive_name == ARCHIVE_NAMES[0]:
                        archive.writestr("data/direct.csv", b"date;value\r\n2025;9\r\n")
                        archive.write(hcp_path, "data_i3981/i_i3981_data.xlsx")

            run_at = datetime(2026, 12, 16, 5, 30, tzinfo=timezone.utc)
            output_dir = root / "run_output"
            result = run_pipeline(
                PipelineConfig(
                    output_dir=output_dir,
                    registry_xlsx=registry_path,
                    baseline_dir=baseline_dir,
                    offline=True,
                    run_at=run_at,
                )
            )

            self.assertEqual(result.run_at_utc, "2026-12-16T05:30:00Z")
            self.assertEqual(result.summary["telechargements_directs_tentes"], 0)
            self.assertEqual(result.summary["telechargements_directs_non_tentes"], 1)
            self.assertEqual(result.summary["derivations_reussies"], 1)
            self.assertFalse(result.summary["publication_drive"])
            self.assertTrue(result.summary["mode_hors_ligne"])

            self.assertEqual(set(result.current_archives), set(ARCHIVE_NAMES))
            self.assertEqual(len(result.dated_archives), len(ARCHIVE_NAMES))
            self.assertTrue(result.archive_checksums_path.is_file())
            self.assertTrue(result.artifacts["rapport_run.json"].is_file())
            self.assertTrue(result.artifacts["registre_ticket_backlog_1_maroc.xlsx"].is_file())

            with zipfile.ZipFile(result.current_archives[ARCHIVE_NAMES[0]]) as archive:
                self.assertIsNone(archive.testzip())
                self.assertIn("data/direct.csv", archive.namelist())
                self.assertIn("livrables/manifeste_integrite.csv", archive.namelist())
            with zipfile.ZipFile(result.current_archives[ARCHIVE_NAMES[1]]) as archive:
                self.assertIsNone(archive.testzip())
                csv_bytes = archive.read("csv/hcp_ipc_annuel.csv")
            rows = list(csv.DictReader(csv_bytes.decode("utf-8-sig").splitlines(), delimiter=";"))
            self.assertEqual(len(rows), 4)
            self.assertEqual({row["periode"] for row in rows}, {"2025", "2024"})

            dated = next(iter(result.dated_archives.values()))
            self.assertIn("20261216T053000Z", dated.name)
            workbook = load_workbook(result.artifacts["registre_ticket_backlog_1_maroc.xlsx"], data_only=True)
            try:
                resources = workbook["Ressources"]
                self.assertTrue(str(resources.cell(5, 12).value).startswith("Non tenté"))
                self.assertEqual(resources.cell(5, 10).value, len(b"date;value\r\n2025;9\r\n"))
            finally:
                workbook.close()


if __name__ == "__main__":
    unittest.main()
