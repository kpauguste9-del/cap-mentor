from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class RawArtifact:
    source_id: str
    url: str
    fmt: str
    payload: bytes
    sha256: str
    http_status: int
    content_type: str


class SourceAdapter(Protocol):
    def fetch(self, source: dict[str, Any], *, timeout: float = 20.0) -> RawArtifact: ...


class BaseHttpAdapter:
    user_agent = "Nyota-Data-Collector/1.0 (+qualified-sources-only)"

    def _http_get(self, url: str, *, timeout: float) -> tuple[int, str, bytes]:
        req = Request(url, headers={"User-Agent": self.user_agent})
        with urlopen(req, timeout=timeout) as resp:  # nosec B310 - HTTPS validated by contract
            code = int(getattr(resp, "status", 200))
            ctype = resp.headers.get("Content-Type", "")
            data = resp.read()
            return code, ctype, data


class ApiJsonAdapter(BaseHttpAdapter):
    def fetch(self, source: dict[str, Any], *, timeout: float = 20.0) -> RawArtifact:
        url = source["url"]
        code, ctype, data = self._http_get(url, timeout=timeout)
        return RawArtifact(
            source_id=source["source_id"],
            url=url,
            fmt="API",
            payload=data,
            sha256=hashlib.sha256(data).hexdigest(),
            http_status=code,
            content_type=ctype,
        )


class TabularFileAdapter(BaseHttpAdapter):
    def fetch(self, source: dict[str, Any], *, timeout: float = 20.0) -> RawArtifact:
        url = source["url"]
        code, ctype, data = self._http_get(url, timeout=timeout)
        return RawArtifact(
            source_id=source["source_id"],
            url=url,
            fmt=source["format"],
            payload=data,
            sha256=hashlib.sha256(data).hexdigest(),
            http_status=code,
            content_type=ctype,
        )


class HtmlPdfAdapter(BaseHttpAdapter):
    def fetch(self, source: dict[str, Any], *, timeout: float = 20.0) -> RawArtifact:
        url = source["url"]
        code, ctype, data = self._http_get(url, timeout=timeout)
        return RawArtifact(
            source_id=source["source_id"],
            url=url,
            fmt=source["format"],
            payload=data,
            sha256=hashlib.sha256(data).hexdigest(),
            http_status=code,
            content_type=ctype,
        )


def get_adapter(fmt: str) -> SourceAdapter:
    f = fmt.upper()
    if f == "API":
        return ApiJsonAdapter()
    if f in {"CSV", "XLSX", "XLS", "XLSM"}:
        return TabularFileAdapter()
    if f in {"PDF", "HTML"}:
        return HtmlPdfAdapter()
    raise ValueError(f"Format non supporté: {fmt!r}")
