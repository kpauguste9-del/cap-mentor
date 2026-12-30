from __future__ import annotations

import hashlib
import os
import shutil
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path

from .constants import MAX_ARCHIVE_ENTRIES, MAX_BASELINE_UNPACKED_BYTES
from .security import UnsafeSourceError, safe_relative_path


class ArchiveError(ValueError):
    """An input or output archive failed safety or integrity checks."""


@dataclass(frozen=True)
class FileInventoryItem:
    path: str
    size_bytes: int
    sha256: str


def sha256_file(path: str | Path) -> tuple[int, str]:
    file_path = Path(path)
    digest = hashlib.sha256()
    size = 0
    with file_path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def extract_baseline_zip(archive_path: str | Path, destination: str | Path) -> list[str]:
    """Safely extract a trusted current Drive archive, refusing traversal and ZIP bombs."""
    source = Path(archive_path)
    target_root = Path(destination)
    target_root.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []

    try:
        with zipfile.ZipFile(source) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise ArchiveError(f"Archive trop volumineuse en nombre d’entrées: {source.name}")
            total_size = 0
            checked: list[tuple[zipfile.ZipInfo, Path]] = []
            for info in entries:
                if info.is_dir():
                    continue
                try:
                    relative = safe_relative_path(info.filename)
                except UnsafeSourceError as exc:
                    raise ArchiveError(f"Chemin dangereux dans {source.name}: {info.filename!r}") from exc
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise ArchiveError(f"Lien symbolique refusé dans {source.name}: {info.filename!r}")
                total_size += info.file_size
                if total_size > MAX_BASELINE_UNPACKED_BYTES:
                    raise ArchiveError(f"Taille décompressée maximale dépassée dans {source.name}.")
                checked.append((info, target_root.joinpath(*relative.parts)))

            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise ArchiveError(f"Membre ZIP corrompu dans {source.name}: {corrupt_member[:180]}")

            for info, output_path in checked:
                output_path.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info, "r") as source_stream, output_path.open("wb") as output_stream:
                    shutil.copyfileobj(source_stream, output_stream, length=1024 * 1024)
                extracted.append(info.filename)
    except (OSError, zipfile.BadZipFile) as exc:
        if isinstance(exc, ArchiveError):
            raise
        raise ArchiveError(f"Impossible de lire l’archive {source}: {exc}") from exc

    return extracted


def build_zip(source_root: str | Path, output_path: str | Path) -> Path:
    """Create a checked ZIP from a staging tree using relative POSIX paths."""
    root = Path(source_root)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".part")
    if temporary.exists():
        temporary.unlink()

    files: list[tuple[str, Path]] = []
    for candidate in root.rglob("*"):
        if candidate.is_symlink():
            raise ArchiveError(f"Lien symbolique refusé dans l’arbre d’archive: {candidate}")
        if candidate.is_file():
            relative = candidate.relative_to(root).as_posix()
            try:
                safe_relative_path(relative)
            except UnsafeSourceError as exc:
                raise ArchiveError(f"Chemin de sortie dangereux: {relative!r}") from exc
            files.append((relative, candidate))
    if len(files) > MAX_ARCHIVE_ENTRIES:
        raise ArchiveError(f"Trop de fichiers pour l’archive: {len(files)}")

    try:
        with zipfile.ZipFile(
            temporary,
            mode="w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=6,
            allowZip64=True,
        ) as archive:
            for relative, file_path in sorted(files, key=lambda item: item[0].casefold()):
                archive.write(file_path, arcname=relative)
        with zipfile.ZipFile(temporary) as archive:
            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise ArchiveError(f"Archive créée mais corrompue: {corrupt_member[:180]}")
        os.replace(temporary, output)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise
    return output


def inventory_tree(source_root: str | Path) -> list[FileInventoryItem]:
    root = Path(source_root)
    items: list[FileInventoryItem] = []
    for file_path in sorted((p for p in root.rglob("*") if p.is_file()), key=lambda p: p.as_posix()):
        if file_path.is_symlink():
            raise ArchiveError(f"Lien symbolique refusé dans le manifeste: {file_path}")
        size, digest = sha256_file(file_path)
        items.append(
            FileInventoryItem(
                path=file_path.relative_to(root).as_posix(),
                size_bytes=size,
                sha256=digest,
            )
        )
    return items
