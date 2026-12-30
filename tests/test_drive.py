from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, call, patch

from google.auth.exceptions import DefaultCredentialsError

from maroc_data_pipeline.constants import ARCHIVE_NAMES, DRIVE_SCOPE, SHEETS_SCOPE
from maroc_data_pipeline.cli import main
from maroc_data_pipeline.drive import DriveError, GoogleWorkspace, create_google_services
from maroc_data_pipeline.registry import Registry, Table


class FakeRequest:
    def __init__(self, callback):
        self.callback = callback

    def execute(self):
        return self.callback()


class FakeValues:
    def __init__(self, state):
        self.state = state

    def batchUpdate(self, **kwargs):
        self.state["body"] = kwargs["body"]
        return FakeRequest(lambda: {"totalUpdatedCells": 1})


class FakeSheets:
    def __init__(self):
        self.state = {}

    def spreadsheets(self):
        return self

    def values(self):
        return FakeValues(self.state)


class GoogleCheckCliTests(unittest.TestCase):
    def test_check_google_is_read_only_and_reports_access(self) -> None:
        workspace = Mock()
        report = {"writes_performed": False, "spreadsheet": {"can_edit": True}}
        workspace.check_access.return_value = report

        with patch(
            "maroc_data_pipeline.cli.GoogleWorkspace.from_environment",
            return_value=workspace,
        ) as from_environment:
            output = StringIO()
            with redirect_stdout(output):
                exit_code = main(["--check-google"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(output.getvalue()), {"google_access_check": report})
        from_environment.assert_called_once()
        workspace.check_access.assert_called_once_with()


class GoogleAuthenticationTests(unittest.TestCase):
    def test_uses_application_default_credentials_for_runner_identity(self) -> None:
        credentials = object()
        with patch.dict(os.environ, {}, clear=True):
            with patch("google.auth.default", return_value=(credentials, "project-id")) as load_default:
                with patch(
                    "googleapiclient.discovery.build",
                    side_effect=["drive-client", "sheets-client"],
                ) as build:
                    services = create_google_services()

        self.assertEqual(services, ("drive-client", "sheets-client"))
        load_default.assert_called_once_with(scopes=[DRIVE_SCOPE, SHEETS_SCOPE])
        self.assertEqual(
            build.call_args_list,
            [
                call("drive", "v3", credentials=credentials, cache_discovery=False),
                call("sheets", "v4", credentials=credentials, cache_discovery=False),
            ],
        )

    def test_loads_inline_google_credentials_without_logging_them(self) -> None:
        credentials_info = {"type": "service_account", "project_id": "test-project"}
        credentials = object()
        with patch.dict(
            os.environ,
            {"GOOGLE_SERVICE_ACCOUNT_JSON": json.dumps(credentials_info)},
            clear=True,
        ):
            with patch(
                "google.auth.load_credentials_from_dict",
                return_value=(credentials, "test-project"),
            ) as load_inline:
                with patch(
                    "googleapiclient.discovery.build",
                    side_effect=["drive-client", "sheets-client"],
                ):
                    services = create_google_services()

        self.assertEqual(services, ("drive-client", "sheets-client"))
        load_inline.assert_called_once_with(credentials_info, scopes=[DRIVE_SCOPE, SHEETS_SCOPE])

    def test_missing_application_default_credentials_fail_with_setup_hint(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with patch(
                "google.auth.default",
                side_effect=DefaultCredentialsError("no ADC configured"),
            ):
                with self.assertRaisesRegex(DriveError, "GOOGLE_APPLICATION_CREDENTIALS"):
                    create_google_services()


class DriveIdempotenceTests(unittest.TestCase):
    def _workspace(self, matches: list[dict[str, str]]) -> GoogleWorkspace:
        workspace = GoogleWorkspace(object(), object(), spreadsheet_id="sheet", folder_id="folder")
        workspace._find_files = lambda name: matches  # type: ignore[method-assign]
        return workspace

    def test_read_only_access_preflight_checks_publish_capabilities(self) -> None:
        drive = Mock()
        drive.files.return_value.get.side_effect = [
            FakeRequest(
                lambda: {
                    "id": "folder",
                    "name": "Ticket Backlog #1",
                    "mimeType": "application/vnd.google-apps.folder",
                    "capabilities": {"canAddChildren": True},
                }
            ),
            FakeRequest(
                lambda: {
                    "id": "sheet",
                    "name": "Registre",
                    "mimeType": "application/vnd.google-apps.spreadsheet",
                    "capabilities": {"canEdit": True},
                }
            ),
        ]
        sheets = Mock()
        sheets.spreadsheets.return_value.get.return_value = FakeRequest(
            lambda: {
                "spreadsheetId": "sheet",
                "properties": {"title": "Registre économique"},
                "sheets": [{"properties": {"sheetId": 0, "title": "Ressources"}}],
            }
        )
        workspace = GoogleWorkspace(drive, sheets, spreadsheet_id="sheet", folder_id="folder")
        workspace._find_files = lambda name: [
            {"id": f"archive-{name}", "capabilities": {"canEdit": True}}
        ]  # type: ignore[method-assign]

        report = workspace.check_access()

        self.assertTrue(report["drive_folder"]["can_add_children"])
        self.assertTrue(report["spreadsheet"]["can_edit"])
        self.assertEqual(len(report["current_archives"]), len(ARCHIVE_NAMES))
        self.assertFalse(report["writes_performed"])
        drive.files.return_value.get.assert_any_call(
            fileId="folder",
            supportsAllDrives=True,
            fields="id,name,mimeType,capabilities(canAddChildren)",
        )
        sheets.spreadsheets.return_value.get.assert_called_once()

    def test_identical_dated_archive_is_not_uploaded_twice(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "archive.zip"
            body = b"immutable archive bytes"
            path.write_bytes(body)
            digest = hashlib.md5(usedforsecurity=False)
            digest.update(body)
            workspace = self._workspace(
                [{"id": "drive-file-1", "size": str(len(body)), "md5Checksum": digest.hexdigest()}]
            )

            result = workspace.upload_or_update(
                path,
                "archive_20261216T053000Z.zip",
                mime_type="application/zip",
                create_only=True,
            )

            self.assertEqual(result.file_id, "drive-file-1")
            self.assertIn("idempotente", result.action)
            self.assertEqual(result.size_bytes, len(body))

    def test_conflicting_dated_archive_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "archive.zip"
            path.write_bytes(b"new archive bytes")
            workspace = self._workspace(
                [{"id": "drive-file-1", "size": "9", "md5Checksum": "not-the-same"}]
            )

            with self.assertRaisesRegex(DriveError, "contenu différent"):
                workspace.upload_or_update(
                    path,
                    "archive_20261216T053000Z.zip",
                    mime_type="application/zip",
                    create_only=True,
                )

    def test_ambiguous_duplicate_drive_names_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "archive.zip"
            path.write_bytes(b"archive bytes")
            workspace = self._workspace(
                [
                    {"id": "drive-file-1", "size": "13", "md5Checksum": "same"},
                    {"id": "drive-file-2", "size": "13", "md5Checksum": "same"},
                ]
            )

            with self.assertRaisesRegex(DriveError, "Plusieurs fichiers"):
                workspace.upload_or_update(
                    path,
                    "archive_20261216T053000Z.zip",
                    mime_type="application/zip",
                    create_only=True,
                )

    def test_duplicate_current_drive_names_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "current.zip"
            path.write_bytes(b"current archive")
            workspace = self._workspace(
                [
                    {"id": "drive-file-1", "size": "15"},
                    {"id": "drive-file-2", "size": "15"},
                ]
            )

            with self.assertRaisesRegex(DriveError, "nom courant"):
                workspace.upload_or_update(path, "current.zip", mime_type="application/zip")

    def test_sheet_update_preserves_blank_rows_between_records(self) -> None:
        resource_table = Table(
            name="Ressources",
            headers=("Octets", "SHA-256", "Statut", "Précision"),
            records=(
                {"Octets": "", "SHA-256": "", "Statut": "", "Précision": ""},
                {"Octets": "", "SHA-256": "", "Statut": "", "Précision": ""},
            ),
            row_numbers=(5, 7),
            header_row=4,
        )
        csv_table = Table(
            name="CSV & formats",
            headers=("Lignes hors en-tête", "Octets", "Précision"),
            records=(
                {"Lignes hors en-tête": "", "Octets": "", "Précision": ""},
                {"Lignes hors en-tête": "", "Octets": "", "Précision": ""},
            ),
            row_numbers=(5, 7),
            header_row=4,
        )
        registry = Registry(
            tables={"Ressources": resource_table, "CSV & formats": csv_table},
            source_workbook=Path("unused.xlsx"),
        )
        sheets = FakeSheets()
        workspace = GoogleWorkspace(object(), sheets, spreadsheet_id="sheet", folder_id="folder")

        workspace.update_register_values(
            registry,
            [
                {"row_number": 5, "size_bytes": 11, "sha256": "a", "status": "ok-5", "precision": "p5"},
                {"row_number": 7, "size_bytes": 33, "sha256": "c", "status": "ok-7", "precision": "p7"},
            ],
            [
                {"row_number": 5, "rows": 1, "size_bytes": 11, "precision": "csv5"},
                {"row_number": 7, "rows": 3, "size_bytes": 33, "precision": "csv7"},
            ],
            "2026-12-16T05:30:00Z",
        )

        ranges = {item["range"]: item["values"] for item in sheets.state["body"]["data"]}
        self.assertEqual(ranges["'Ressources'!A5:A7"], [[11], [""], [33]])
        self.assertEqual(ranges["'Ressources'!C5:C7"], [["ok-5"], [""], ["ok-7"]])
        self.assertEqual(ranges["'CSV & formats'!A5:A7"], [[1], [""], [3]])


if __name__ == "__main__":
    unittest.main()
