from __future__ import annotations

import hashlib
import io
import tempfile
import zipfile
import unittest
from pathlib import Path
from typing import Iterator

from maroc_data_pipeline.downloader import HttpDownloader


class FakeResponse:
    def __init__(self, status_code: int, content: bytes, headers: dict[str, str] | None = None) -> None:
        self.status_code = status_code
        self._content = content
        self.headers = headers or {}
        self.closed = False

    def iter_content(self, chunk_size: int) -> Iterator[bytes]:
        for offset in range(0, len(self._content), max(1, min(chunk_size, 7))):
            yield self._content[offset : offset + max(1, min(chunk_size, 7))]

    def close(self) -> None:
        self.closed = True


class FakeSession:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = responses
        self.calls: list[str] = []
        self.trust_env = True
        self.closed = False

    def get(self, url: str, **kwargs: object) -> FakeResponse:
        self.calls.append(url)
        return self.responses.pop(0)

    def close(self) -> None:
        self.closed = True


class DownloaderTests(unittest.TestCase):
    def test_streams_and_hashes_valid_file(self) -> None:
        body = b"date;value\r\n2026-01;1.25\r\n"
        session = FakeSession([FakeResponse(200, body, {"Content-Type": "text/csv"})])
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "series.csv"
            downloader = HttpDownloader(session_factory=lambda: session, retries=0, sleep=lambda _: None)
            result = downloader.download("https://example.org/series.csv", destination)

            self.assertTrue(result.success, result.error)
            self.assertEqual(destination.read_bytes(), body)
            self.assertEqual(result.size_bytes, len(body))
            self.assertEqual(result.sha256, hashlib.sha256(body).hexdigest())
            self.assertFalse(Path(str(destination) + ".part").exists())
            self.assertFalse(session.trust_env)
            self.assertTrue(session.closed)

    def test_rejects_html_and_preserves_previous_file(self) -> None:
        session = FakeSession([FakeResponse(200, b"<!doctype html><title>Access denied</title>")])
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "series.csv"
            destination.write_bytes(b"old;data\r\n1;2\r\n")
            downloader = HttpDownloader(session_factory=lambda: session, retries=0, sleep=lambda _: None)
            result = downloader.download("https://example.org/series.csv", destination)

            self.assertFalse(result.success)
            self.assertIn("HTML", result.error)
            self.assertEqual(destination.read_bytes(), b"old;data\r\n1;2\r\n")
            self.assertFalse(Path(str(destination) + ".part").exists())

    def test_refuses_insecure_redirect_without_following_it(self) -> None:
        session = FakeSession(
            [FakeResponse(302, b"", {"Location": "http://127.0.0.1/private"})]
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "series.csv"
            downloader = HttpDownloader(session_factory=lambda: session, retries=0, sleep=lambda _: None)
            result = downloader.download("https://example.org/series.csv", destination)

            self.assertFalse(result.success)
            self.assertEqual(session.calls, ["https://example.org/series.csv"])
            self.assertFalse(destination.exists())

    def test_enforces_stream_size_limit(self) -> None:
        session = FakeSession([FakeResponse(200, b"0123456789")])
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "series.csv"
            downloader = HttpDownloader(
                max_bytes=8,
                session_factory=lambda: session,
                retries=0,
                sleep=lambda _: None,
            )
            result = downloader.download("https://example.org/series.csv", destination)

            self.assertFalse(result.success)
            self.assertIn("limite", result.error.lower())
            self.assertFalse(destination.exists())

    def test_rejects_zip_with_traversal_member(self) -> None:
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, "w") as archive:
            archive.writestr("../escape.csv", "no")
        session = FakeSession([FakeResponse(200, payload.getvalue())])
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "bundle.zip"
            destination.write_bytes(b"previous archive")
            downloader = HttpDownloader(session_factory=lambda: session, retries=0, sleep=lambda _: None)
            result = downloader.download("https://example.org/bundle.zip", destination)

            self.assertFalse(result.success)
            self.assertEqual(destination.read_bytes(), b"previous archive")
            self.assertFalse(Path(str(destination) + ".part").exists())


if __name__ == "__main__":
    unittest.main()
