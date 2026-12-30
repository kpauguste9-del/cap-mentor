from __future__ import annotations

import hashlib
import json
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .constants import ARCHIVE_NAMES, DRIVE_SCOPE, SHEETS_SCOPE
from .registry import Registry, Table


class DriveError(RuntimeError):
    """Google Drive or Sheets access failed."""


@dataclass(frozen=True)
class UploadedFile:
    name: str
    file_id: str
    action: str
    size_bytes: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "file_id": self.file_id,
            "action": self.action,
            "size_bytes": self.size_bytes,
        }


def create_google_services() -> tuple[Any, Any]:
    """Create Drive and Sheets clients from inline credentials or Google ADC."""
    credentials_json = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON", "").strip()

    try:
        import google.auth
        from googleapiclient.discovery import build

        scopes = [DRIVE_SCOPE, SHEETS_SCOPE]
        if credentials_json:
            credentials_info = json.loads(credentials_json)
            credentials, _ = google.auth.load_credentials_from_dict(
                credentials_info,
                scopes=scopes,
            )
        else:
            # ADC supports GOOGLE_APPLICATION_CREDENTIALS, workload identity, and
            # service identities attached to the selected runtime.
            credentials, _ = google.auth.default(scopes=scopes)
        drive_service = build("drive", "v3", credentials=credentials, cache_discovery=False)
        sheets_service = build("sheets", "v4", credentials=credentials, cache_discovery=False)
        return drive_service, sheets_service
    except Exception as exc:
        raise DriveError(
            "Initialisation Google API impossible. Configurer GOOGLE_SERVICE_ACCOUNT_JSON, "
            "GOOGLE_APPLICATION_CREDENTIALS ou les identifiants ADC du runner; "
            f"détail: {exc}"
        ) from exc


class GoogleWorkspace:
    def __init__(
        self,
        drive_service: Any,
        sheets_service: Any,
        *,
        spreadsheet_id: str,
        folder_id: str,
    ) -> None:
        self.drive = drive_service
        self.sheets = sheets_service
        self.spreadsheet_id = spreadsheet_id
        self.folder_id = folder_id

    @classmethod
    def from_environment(cls, spreadsheet_id: str, folder_id: str) -> "GoogleWorkspace":
        drive_service, sheets_service = create_google_services()
        return cls(
            drive_service,
            sheets_service,
            spreadsheet_id=spreadsheet_id,
            folder_id=folder_id,
        )

    def _find_files(self, name: str) -> list[dict[str, Any]]:
        escaped = name.replace("\\", "\\\\").replace("'", "\\'")
        query = f"'{self.folder_id}' in parents and name = '{escaped}' and trashed = false"
        try:
            response = (
                self.drive.files()
                .list(
                    q=query,
                    orderBy="modifiedTime desc",
                    pageSize=100,
                    fields="files(id,name,mimeType,modifiedTime,size,parents,md5Checksum,capabilities(canEdit))",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )
        except Exception as exc:
            raise DriveError(f"Lecture Drive impossible pour le fichier {name!r}: {exc}") from exc
        return list(response.get("files", []))

    def check_access(self) -> dict[str, Any]:
        """Validate runtime credentials and the read/write capabilities needed by publish."""
        try:
            folder = (
                self.drive.files()
                .get(
                    fileId=self.folder_id,
                    supportsAllDrives=True,
                    fields="id,name,mimeType,capabilities(canAddChildren)",
                )
                .execute()
            )
            sheet_file = (
                self.drive.files()
                .get(
                    fileId=self.spreadsheet_id,
                    supportsAllDrives=True,
                    fields="id,name,mimeType,capabilities(canEdit)",
                )
                .execute()
            )
            spreadsheet = (
                self.sheets.spreadsheets()
                .get(
                    spreadsheetId=self.spreadsheet_id,
                    includeGridData=False,
                    fields="spreadsheetId,properties(title),sheets(properties(sheetId,title))",
                )
                .execute()
            )
        except Exception as exc:
            raise DriveError(f"Vérification d’accès Google impossible: {exc}") from exc

        if folder.get("mimeType") != "application/vnd.google-apps.folder":
            raise DriveError("L’identifiant Drive configuré ne désigne pas un dossier.")
        if not folder.get("capabilities", {}).get("canAddChildren", False):
            raise DriveError("Le compte Google peut lire le dossier, mais ne peut pas y créer de livrables.")
        if not sheet_file.get("capabilities", {}).get("canEdit", False):
            raise DriveError("Le compte Google peut lire le registre, mais ne peut pas le modifier.")
        if spreadsheet.get("spreadsheetId") != self.spreadsheet_id:
            raise DriveError("L’API Sheets n’a pas confirmé l’identifiant du registre configuré.")

        archive_checks: list[dict[str, str]] = []
        for name in ARCHIVE_NAMES:
            matches = self._find_files(name)
            if len(matches) != 1:
                raise DriveError(
                    f"Le contrôle d’accès attend une archive courante unique {name!r}; "
                    f"{len(matches)} trouvée(s)."
                )
            if not matches[0].get("capabilities", {}).get("canEdit", False):
                raise DriveError(f"Le compte Google ne peut pas remplacer l’archive courante {name!r}.")
            archive_checks.append({"name": name, "file_id": matches[0]["id"], "can_edit": "true"})

        return {
            "drive_folder": {
                "id": folder.get("id", self.folder_id),
                "name": folder.get("name", ""),
                "can_add_children": True,
            },
            "spreadsheet": {
                "id": self.spreadsheet_id,
                "title": spreadsheet.get("properties", {}).get("title", ""),
                "can_edit": True,
            },
            "current_archives": archive_checks,
            "writes_performed": False,
        }

    def _download_file_id(self, file_id: str, destination: str | Path) -> Path:
        try:
            from googleapiclient.http import MediaIoBaseDownload

            request = self.drive.files().get_media(fileId=file_id, supportsAllDrives=True)
            target = Path(destination)
            target.parent.mkdir(parents=True, exist_ok=True)
            partial = target.with_name(target.name + ".part")
            if partial.exists():
                partial.unlink()
            with partial.open("wb") as output:
                downloader = MediaIoBaseDownload(output, request, chunksize=1024 * 1024)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
            if partial.stat().st_size == 0:
                raise DriveError(f"Le fichier Drive {file_id} est vide.")
            partial.replace(target)
            return target
        except DriveError:
            raise
        except Exception as exc:
            raise DriveError(f"Téléchargement Drive impossible ({file_id}): {exc}") from exc

    def export_register(self, destination: str | Path) -> Path:
        try:
            from googleapiclient.http import MediaIoBaseDownload

            request = self.drive.files().export_media(
                fileId=self.spreadsheet_id,
                mimeType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            target = Path(destination)
            target.parent.mkdir(parents=True, exist_ok=True)
            partial = target.with_name(target.name + ".part")
            if partial.exists():
                partial.unlink()
            with partial.open("wb") as output:
                downloader = MediaIoBaseDownload(output, request, chunksize=1024 * 1024)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
            if partial.stat().st_size == 0:
                raise DriveError("L’export XLSX du registre Google Sheets est vide.")
            partial.replace(target)
            return target
        except DriveError:
            raise
        except Exception as exc:
            raise DriveError(f"Export Google Sheets impossible: {exc}") from exc

    def download_current_archive(self, name: str, destination: str | Path) -> Path:
        matches = self._find_files(name)
        if not matches:
            raise DriveError(
                f"Archive courante {name!r} absente du dossier Drive {self.folder_id}; "
                "le pipeline refuse de construire un paquet incomplet sans baseline."
            )
        if len(matches) != 1:
            raise DriveError(
                f"Plusieurs archives courantes portent le nom {name!r}; "
                "résoudre l’ambiguïté Drive avant la collecte."
            )
        return self._download_file_id(matches[0]["id"], destination)

    @staticmethod
    def _column_letters(column_number: int) -> str:
        result = ""
        number = column_number
        while number:
            number, remainder = divmod(number - 1, 26)
            result = chr(65 + remainder) + result
        return result

    @staticmethod
    def _stable_note(original: str, status: str, detail: str, run_at: str) -> str:
        from .constants import AUTOMATION_NOTE_MARKER

        base = original.split(AUTOMATION_NOTE_MARKER, 1)[0].rstrip()
        suffix = f"{AUTOMATION_NOTE_MARKER} {run_at} UTC — {status}"
        if detail:
            suffix += f" — {detail[:450]}"
        return f"{base}{suffix}"

    def update_register_values(
        self,
        registry: Registry,
        resource_rows: list[dict[str, Any]],
        csv_rows: list[dict[str, Any]],
        run_at: str,
    ) -> None:
        """Update only the status/integrity cells owned by this collector."""
        updates: list[dict[str, Any]] = []
        resources_table = registry.resources
        if len(resource_rows) != len(resources_table.records):
            raise DriveError("Nombre de lignes Ressources incohérent; écriture Sheets annulée.")

        resource_index = {row["row_number"]: row for row in resource_rows}
        csv_table = registry.csv_formats
        csv_index = {row["row_number"]: row for row in csv_rows}

        def sheet_value(row: dict[str, Any], key: str) -> Any:
            value = row.get(key, "")
            return "" if value is None else value

        columns_to_write = (
            ("Octets", "size_bytes"),
            ("SHA-256", "sha256"),
            ("Statut", "status"),
            ("Précision", "precision"),
        )
        if resources_table.row_numbers:
            start = min(resources_table.row_numbers)
            end = max(resources_table.row_numbers)
            for header, result_key in columns_to_write:
                column = self._column_letters(resources_table.column_number(header))
                values = [
                    [sheet_value(resource_index[row_number], result_key)]
                    if row_number in resource_index
                    else [""]
                    for row_number in range(start, end + 1)
                ]
                updates.append(
                    {
                        "range": f"'{resources_table.name}'!{column}{start}:{column}{end}",
                        "majorDimension": "ROWS",
                        "values": values,
                    }
                )

        if len(csv_rows) != len(csv_table.records):
            raise DriveError("Nombre de lignes CSV & formats incohérent; écriture Sheets annulée.")
        if csv_table.row_numbers:
            start = min(csv_table.row_numbers)
            end = max(csv_table.row_numbers)
            for header, result_key in (
                ("Lignes hors en-tête", "rows"),
                ("Octets", "size_bytes"),
                ("Précision", "precision"),
            ):
                column = self._column_letters(csv_table.column_number(header))
                values = [
                    [sheet_value(csv_index[row_number], result_key)]
                    if row_number in csv_index
                    else [""]
                    for row_number in range(start, end + 1)
                ]
                updates.append(
                    {
                        "range": f"'{csv_table.name}'!{column}{start}:{column}{end}",
                        "majorDimension": "ROWS",
                        "values": values,
                    }
                )

        try:
            if updates:
                self.sheets.spreadsheets().values().batchUpdate(
                    spreadsheetId=self.spreadsheet_id,
                    body={"valueInputOption": "RAW", "data": updates},
                ).execute()
        except Exception as exc:
            raise DriveError(f"Mise à jour des statuts dans Google Sheets impossible: {exc}") from exc

    def upload_or_update(
        self,
        source_path: str | Path,
        name: str,
        *,
        mime_type: str | None = None,
        create_only: bool = False,
    ) -> UploadedFile:
        path = Path(source_path)
        if not path.is_file():
            raise DriveError(f"Fichier à publier introuvable: {path}")
        size_bytes = path.stat().st_size
        if size_bytes <= 0:
            raise DriveError(f"Fichier à publier vide: {path}")
        if size_bytes > 100 * 1024 * 1024:
            raise DriveError(
                f"Fichier supérieur à la limite d’envoi Arena de 100 Mio: {name} ({size_bytes} octets)."
            )
        if mime_type is None:
            mime_type = mimetypes.guess_type(name)[0] or "application/octet-stream"

        try:
            matches = self._find_files(name)
            if not create_only and len(matches) > 1:
                raise DriveError(
                    f"Plusieurs fichiers Drive portent le nom courant {name!r}; "
                    "publication annulée plutôt que de mettre à jour un fichier ambigu."
                )
            if create_only and matches:
                if len(matches) != 1:
                    raise DriveError(
                        f"Plusieurs fichiers Drive portent le nom d’archive datée {name!r}; "
                        "publication immuable annulée."
                    )
                remote = matches[0]
                digest = hashlib.md5(usedforsecurity=False)  # Identity comparison only; Drive exposes MD5 for binary files.
                with path.open("rb") as source:
                    while block := source.read(1024 * 1024):
                        digest.update(block)
                if str(remote.get("size", "")) != str(size_bytes) or remote.get("md5Checksum") != digest.hexdigest():
                    raise DriveError(
                        f"L’archive datée {name!r} existe déjà avec un contenu différent; "
                        "aucun doublon ni remplacement n’a été publié."
                    )
                return UploadedFile(name, remote["id"], "déjà présent (publication idempotente)", size_bytes)

            from googleapiclient.http import MediaFileUpload

            media = MediaFileUpload(str(path), mimetype=mime_type, resumable=True)
            if matches:
                file_id = matches[0]["id"]
                result = (
                    self.drive.files()
                    .update(
                        fileId=file_id,
                        media_body=media,
                        supportsAllDrives=True,
                        fields="id,name,size,modifiedTime",
                    )
                    .execute()
                )
                return UploadedFile(name, result["id"], "mis à jour", size_bytes)

            result = (
                self.drive.files()
                .create(
                    body={"name": name, "mimeType": mime_type, "parents": [self.folder_id]},
                    media_body=media,
                    supportsAllDrives=True,
                    fields="id,name,size,modifiedTime",
                )
                .execute()
            )
            return UploadedFile(name, result["id"], "créé", size_bytes)
        except DriveError:
            raise
        except Exception as exc:
            raise DriveError(f"Publication Drive impossible pour {name!r}: {exc}") from exc

    def publish_run(
        self,
        *,
        current_archives: dict[str, Path],
        dated_archives: dict[str, Path],
        artifacts: dict[str, Path],
    ) -> list[UploadedFile]:
        uploaded: list[UploadedFile] = []
        for name, path in current_archives.items():
            uploaded.append(self.upload_or_update(path, name, mime_type="application/zip"))
        for name, path in dated_archives.items():
            uploaded.append(self.upload_or_update(path, name, mime_type="application/zip", create_only=True))
        for name, path in artifacts.items():
            content_type = mimetypes.guess_type(name)[0]
            if name.endswith(".md"):
                content_type = "text/markdown"
            uploaded.append(self.upload_or_update(path, name, mime_type=content_type))
        return uploaded
