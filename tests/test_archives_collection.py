from __future__ import annotations

import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from maroc_data_pipeline.archives import ArchiveError, build_zip, extract_baseline_zip, inventory_tree
from maroc_data_pipeline.collection import collect_direct_resources
from maroc_data_pipeline.constants import ARCHIVE_NAMES, RESOURCE_SHEET
from maroc_data_pipeline.downloader import DownloadResult, HttpDownloader
from maroc_data_pipeline.registry import Registry, Table


class NeverDownload(HttpDownloader):
    def download(self, url: str, destination: str | Path):  # type: ignore[override]
        raise AssertionError("Le mode hors ligne ne doit appeler aucun téléchargeur.")


class FixedDownloader:
    def __init__(self, body: bytes | None, error: str = "simulated HTTP failure") -> None:
        self.body = body
        self.error = error
        self.calls: list[str] = []

    def download(self, url: str, destination: str | Path) -> DownloadResult:
        self.calls.append(url)
        if self.body is None:
            return DownloadResult(url, url, False, 503, "", 0, "", "", self.error)
        path = Path(destination)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.body)
        return DownloadResult(
            url,
            url,
            True,
            200,
            "text/csv",
            len(self.body),
            hashlib.sha256(self.body).hexdigest(),
            str(path),
            "",
        )


class ArchiveAndCollectionTests(unittest.TestCase):
    def test_rejects_zip_path_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            archive_path = root / "unsafe.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.writestr("../escape.txt", "no")
            with self.assertRaises(ArchiveError):
                extract_baseline_zip(archive_path, root / "extracted")
            self.assertFalse((root / "escape.txt").exists())

    def test_build_zip_and_inventory_are_deterministic_and_hashed(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "source"
            (source / "données").mkdir(parents=True)
            target = source / "données" / "prix.csv"
            target.write_bytes(b"periode;valeur\r\n2026-01;1\r\n")
            archive_path = build_zip(source, root / "result.zip")

            with zipfile.ZipFile(archive_path) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), ["données/prix.csv"])
            inventory = inventory_tree(source)
            self.assertEqual(len(inventory), 1)
            self.assertEqual(inventory[0].sha256, hashlib.sha256(target.read_bytes()).hexdigest())

    def test_offline_collection_preserves_previous_file_without_http(self) -> None:
        record = {
            "Accès / méthode": "Téléchargement direct",
            "Fichier": "data/series.csv",
            "Archive": ARCHIVE_NAMES[0],
            "URL source": "https://example.org/series.csv",
        }
        table = Table(
            name=RESOURCE_SHEET,
            headers=tuple(record),
            records=(record,),
            row_numbers=(5,),
            header_row=4,
        )
        registry = Registry(tables={RESOURCE_SHEET: table}, source_workbook=Path("unused.xlsx"))
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_root = Path(temp_dir) / "archive"
            previous = archive_root / "data" / "series.csv"
            previous.parent.mkdir(parents=True)
            previous.write_bytes(b"old;value\r\n2025;7\r\n")
            roots = {ARCHIVE_NAMES[0]: archive_root}

            outcomes, results = collect_direct_resources(
                registry,
                roots,
                NeverDownload(),
                Path(temp_dir) / "cache",
                offline=True,
            )

            self.assertEqual(results, {})
            self.assertEqual(len(outcomes), 1)
            self.assertTrue(outcomes[0].status.startswith("Non tenté"))
            self.assertTrue(outcomes[0].retained_previous)
            self.assertFalse(outcomes[0].attempted)
            self.assertEqual(outcomes[0].size_bytes, len(previous.read_bytes()))
            self.assertEqual(outcomes[0].sha256, hashlib.sha256(previous.read_bytes()).hexdigest())

    def test_successful_download_replaces_file_and_records_checksum(self) -> None:
        record = {
            "Accès / méthode": "Téléchargement direct",
            "Fichier": "data/series.csv",
            "Archive": ARCHIVE_NAMES[0],
            "URL source": "https://example.org/series.csv",
        }
        table = Table(
            name=RESOURCE_SHEET,
            headers=tuple(record),
            records=(record,),
            row_numbers=(5,),
            header_row=4,
        )
        registry = Registry(tables={RESOURCE_SHEET: table}, source_workbook=Path("unused.xlsx"))
        new_body = b"period;value\r\n2026-01;12\r\n"
        downloader = FixedDownloader(new_body)
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_root = Path(temp_dir) / "archive"
            previous = archive_root / "data" / "series.csv"
            previous.parent.mkdir(parents=True)
            previous.write_bytes(b"old values")

            outcomes, results = collect_direct_resources(
                registry,
                {ARCHIVE_NAMES[0]: archive_root},
                downloader,  # type: ignore[arg-type]
                Path(temp_dir) / "cache",
                max_workers=1,
            )

            self.assertEqual(len(downloader.calls), 1)
            self.assertTrue(results[5].success)
            self.assertEqual(previous.read_bytes(), new_body)
            self.assertEqual(outcomes[0].status, "Téléchargé")
            self.assertTrue(outcomes[0].attempted)
            self.assertEqual(outcomes[0].sha256, hashlib.sha256(new_body).hexdigest())
            self.assertFalse(outcomes[0].retained_previous)

    def test_failed_download_keeps_previous_file_and_its_hash(self) -> None:
        record = {
            "Accès / méthode": "Téléchargement direct",
            "Fichier": "data/series.csv",
            "Archive": ARCHIVE_NAMES[0],
            "URL source": "https://example.org/series.csv",
        }
        table = Table(
            name=RESOURCE_SHEET,
            headers=tuple(record),
            records=(record,),
            row_numbers=(5,),
            header_row=4,
        )
        registry = Registry(tables={RESOURCE_SHEET: table}, source_workbook=Path("unused.xlsx"))
        downloader = FixedDownloader(None)
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_root = Path(temp_dir) / "archive"
            previous = archive_root / "data" / "series.csv"
            previous.parent.mkdir(parents=True)
            previous_bytes = b"old;value\r\n2025;7\r\n"
            previous.write_bytes(previous_bytes)

            outcomes, results = collect_direct_resources(
                registry,
                {ARCHIVE_NAMES[0]: archive_root},
                downloader,  # type: ignore[arg-type]
                Path(temp_dir) / "cache",
                max_workers=1,
            )

            self.assertFalse(results[5].success)
            self.assertEqual(previous.read_bytes(), previous_bytes)
            self.assertTrue(outcomes[0].status.startswith("Bloqué"))
            self.assertTrue(outcomes[0].retained_previous)
            self.assertEqual(outcomes[0].sha256, hashlib.sha256(previous_bytes).hexdigest())

    def test_unsafe_url_does_not_hide_existing_baseline(self) -> None:
        record = {
            "Accès / méthode": "Téléchargement direct",
            "Fichier": "data/series.csv",
            "Archive": ARCHIVE_NAMES[0],
            "URL source": "http://example.org/series.csv",
        }
        table = Table(
            name=RESOURCE_SHEET,
            headers=tuple(record),
            records=(record,),
            row_numbers=(5,),
            header_row=4,
        )
        registry = Registry(tables={RESOURCE_SHEET: table}, source_workbook=Path("unused.xlsx"))
        with tempfile.TemporaryDirectory() as temp_dir:
            archive_root = Path(temp_dir) / "archive"
            previous = archive_root / "data" / "series.csv"
            previous.parent.mkdir(parents=True)
            previous.write_bytes(b"old;value\r\n2025;7\r\n")
            outcomes, _ = collect_direct_resources(
                registry,
                {ARCHIVE_NAMES[0]: archive_root},
                NeverDownload(),
                Path(temp_dir) / "cache",
                offline=True,
            )

            self.assertEqual(len(outcomes), 1)
            self.assertTrue(outcomes[0].status.startswith("Bloqué"))
            self.assertTrue(outcomes[0].retained_previous)
            self.assertFalse(outcomes[0].attempted)
            self.assertEqual(outcomes[0].size_bytes, len(previous.read_bytes()))
            self.assertEqual(outcomes[0].sha256, hashlib.sha256(previous.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
