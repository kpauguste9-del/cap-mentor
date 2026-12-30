from __future__ import annotations

import ipaddress
from pathlib import PurePosixPath
from urllib.parse import urlsplit


class UnsafeSourceError(ValueError):
    """A registry URL or archive path is not safe to use."""


def safe_relative_path(raw_path: str) -> PurePosixPath:
    value = (raw_path or "").strip()
    if not value or "\x00" in value or "\\" in value:
        raise UnsafeSourceError(f"Chemin de fichier invalide: {raw_path!r}")
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise UnsafeSourceError(f"Chemin relatif refusé: {raw_path!r}")
    if any(":" in part for part in path.parts):
        raise UnsafeSourceError(f"Chemin avec préfixe de volume/flux refusé: {raw_path!r}")
    return path


def validate_https_url(url: str) -> str:
    """Accept HTTPS URLs and reject credentials, local names, and non-public IP literals."""
    raw = (url or "").strip()
    try:
        parts = urlsplit(raw)
        hostname = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise UnsafeSourceError(f"URL mal formée: {raw!r}") from exc

    if parts.scheme.lower() != "https" or not hostname:
        raise UnsafeSourceError("Seules les URL HTTPS absolues sont autorisées.")
    if parts.username is not None or parts.password is not None:
        raise UnsafeSourceError("Les identifiants intégrés dans une URL sont refusés.")
    if port not in (None, 443):
        raise UnsafeSourceError("Un port HTTPS non standard est refusé.")

    host = hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal")):
        raise UnsafeSourceError("Nom d’hôte local ou interne refusé.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise UnsafeSourceError("Adresse IP non publique refusée.")

    return raw
