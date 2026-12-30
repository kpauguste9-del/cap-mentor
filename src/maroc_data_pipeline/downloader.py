from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import time
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin, urlsplit

import requests

from .constants import DEFAULT_MAX_DOWNLOAD_BYTES, MAX_ARCHIVE_ENTRIES, MAX_BASELINE_UNPACKED_BYTES
from .security import UnsafeSourceError, safe_relative_path, validate_https_url

REDIRECT_CODES = {301, 302, 303, 307, 308}
RETRYABLE_CODES = {408, 425, 429, 500, 502, 503, 504}
OLE_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")


@dataclass(frozen=True)
class DownloadResult:
    url: str
    final_url: str
    success: bool
    status_code: int | None
    content_type: str
    size_bytes: int
    sha256: str
    local_path: str
    error: str

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


class DownloadFailure(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def _public_error(message: str) -> str:
    # Keep source error details useful without echoing a potentially long query string.
    return re.sub(r"https://[^\s\"']+", "[URL source]", message)[:700]


def _is_html(path: Path) -> bool:
    with path.open("rb") as stream:
        head = stream.read(2048).lstrip(b"\xef\xbb\xbf\x00\t\r\n ").lower()
    return head.startswith((b"<!doctype html", b"<html", b"<head", b"<body"))


def _validate_zip(path: Path) -> None:
    if not zipfile.is_zipfile(path):
        raise DownloadFailure("Le contenu reçu n’est pas une archive ZIP valide.")
    total_uncompressed = 0
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        if len(infos) > MAX_ARCHIVE_ENTRIES:
            raise DownloadFailure("Archive refusée: trop d’entrées.")
        for info in infos:
            member = info.filename
            # Validate member paths before CRC reads or extraction.
            if not member or "\\" in member or "\x00" in member:
                raise DownloadFailure("Archive refusée: chemin de membre invalide.")
            try:
                safe_relative_path(member.rstrip("/"))
            except UnsafeSourceError as exc:
                raise DownloadFailure("Archive refusée: chemin de membre non relatif ou invalide.") from exc
            mode = (info.external_attr >> 16) & 0xFFFF
            if stat.S_ISLNK(mode):
                raise DownloadFailure("Archive refusée: lien symbolique détecté.")
            total_uncompressed += info.file_size
            if total_uncompressed > MAX_BASELINE_UNPACKED_BYTES:
                raise DownloadFailure("Archive refusée: taille décompressée supérieure à la limite.")
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise DownloadFailure(f"Archive ZIP corrompue: {corrupt_member[:180]}")


def validate_downloaded_file(path: Path, *, expected_suffix: str | None = None) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise DownloadFailure("Le serveur a renvoyé un fichier vide.")
    # The download target is a .part file during validation, so use the requested suffix.
    suffix = (expected_suffix or path.suffix).lower()
    if _is_html(path) and suffix not in {".html", ".htm"}:
        raise DownloadFailure("Réponse HTML à la place du fichier demandé.")

    with path.open("rb") as stream:
        head = stream.read(16)

    if suffix == ".zip":
        _validate_zip(path)
    elif suffix in {".xlsx", ".xlsm"}:
        _validate_zip(path)
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                raise DownloadFailure("Le classeur reçu ne contient pas la structure XLSX attendue.")
    elif suffix == ".xls":
        if head.startswith(b"PK"):
            _validate_zip(path)
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
                if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
                    raise DownloadFailure("Le fichier .xls présenté comme OOXML ne contient pas de classeur valide.")
        elif not head.startswith(OLE_SIGNATURE):
            raise DownloadFailure("Le fichier n’est ni un classeur XLS ni un classeur OOXML valide.")
    elif suffix == ".pdf" and not head.startswith(b"%PDF-"):
        raise DownloadFailure("Le fichier reçu ne possède pas la signature PDF attendue.")
    elif suffix == ".json":
        if path.stat().st_size > 50 * 1024 * 1024:
            raise DownloadFailure("Réponse JSON supérieure à la limite de validation (50 Mio).")
        try:
            with path.open("r", encoding="utf-8-sig") as stream:
                json.load(stream)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DownloadFailure(f"Réponse JSON invalide: {exc}") from exc


def _file_hash(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


class HttpDownloader:
    """Streaming HTTPS downloader with redirect checks, size limits and integrity checks."""

    def __init__(
        self,
        *,
        max_bytes: int = DEFAULT_MAX_DOWNLOAD_BYTES,
        connect_timeout: float = 15,
        read_timeout: float = 90,
        max_redirects: int = 5,
        retries: int = 2,
        user_agent: str = "Maroc-Economic-Data-Pipeline/0.1 (+source-integrity-collector)",
        session_factory: Callable[[], requests.Session] = requests.Session,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.max_bytes = max_bytes
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.max_redirects = max_redirects
        self.retries = retries
        self.user_agent = user_agent
        self.session_factory = session_factory
        self.sleep = sleep

    def download(self, url: str, destination: str | Path) -> DownloadResult:
        target_url = validate_https_url(url)
        dest = Path(destination)
        dest.parent.mkdir(parents=True, exist_ok=True)
        partial = dest.with_name(dest.name + ".part")
        if partial.exists():
            partial.unlink()

        status_code: int | None = None
        final_url = target_url
        content_type = ""
        last_error = ""

        for attempt in range(self.retries + 1):
            try:
                status_code, final_url, content_type = self._stream_to_file(target_url, partial)
                validate_downloaded_file(partial, expected_suffix=dest.suffix)
                size, checksum = _file_hash(partial)
                os.replace(partial, dest)
                return DownloadResult(
                    url=target_url,
                    final_url=final_url,
                    success=True,
                    status_code=status_code,
                    content_type=content_type,
                    size_bytes=size,
                    sha256=checksum,
                    local_path=str(dest),
                    error="",
                )
            except DownloadFailure as exc:
                status_code = exc.status_code or status_code
                last_error = str(exc)
                if status_code not in RETRYABLE_CODES or attempt >= self.retries:
                    break
            except (requests.RequestException, OSError, UnsafeSourceError) as exc:
                last_error = str(exc)
                if attempt >= self.retries:
                    break
            finally:
                if partial.exists():
                    partial.unlink()
            self.sleep(0.5 * (2**attempt))

        return DownloadResult(
            url=target_url,
            final_url=final_url,
            success=False,
            status_code=status_code,
            content_type=content_type,
            size_bytes=0,
            sha256="",
            local_path="",
            error=_public_error(last_error or "Échec de téléchargement sans détail."),
        )

    def _stream_to_file(self, initial_url: str, partial: Path) -> tuple[int, str, str]:
        current_url = initial_url
        session = self.session_factory()
        # Never send ambient cookies or credentials to public data hosts.
        if hasattr(session, "trust_env"):
            session.trust_env = False
        try:
            for redirect_count in range(self.max_redirects + 1):
                validate_https_url(current_url)
                response = session.get(
                    current_url,
                    headers={"User-Agent": self.user_agent, "Accept": "*/*"},
                    stream=True,
                    allow_redirects=False,
                    timeout=(self.connect_timeout, self.read_timeout),
                )
                try:
                    code = int(response.status_code)
                    if code in REDIRECT_CODES:
                        location = response.headers.get("Location")
                        if not location:
                            raise DownloadFailure("Redirection HTTP sans en-tête Location.", code)
                        if redirect_count >= self.max_redirects:
                            raise DownloadFailure("Trop de redirections HTTP.", code)
                        current_url = validate_https_url(urljoin(current_url, location))
                        continue
                    if code not in range(200, 300):
                        raise DownloadFailure(f"Réponse HTTP {code}.", code)

                    content_type = response.headers.get("Content-Type", "")
                    declared_length = response.headers.get("Content-Length")
                    if declared_length:
                        try:
                            if int(declared_length) > self.max_bytes:
                                raise DownloadFailure("Fichier supérieur à la limite de téléchargement.", code)
                        except ValueError:
                            pass

                    written = 0
                    with partial.open("wb") as output:
                        for chunk in response.iter_content(chunk_size=1024 * 128):
                            if not chunk:
                                continue
                            written += len(chunk)
                            if written > self.max_bytes:
                                raise DownloadFailure("Fichier supérieur à la limite de téléchargement.", code)
                            output.write(chunk)
                    return code, current_url, content_type
                finally:
                    response.close()
        finally:
            session.close()
        raise DownloadFailure("Aucune réponse HTTP exploitable.")
