from __future__ import annotations

import unittest

from maroc_data_pipeline.security import UnsafeSourceError, safe_relative_path, validate_https_url


class SecurityTests(unittest.TestCase):
    def test_accepts_safe_relative_path(self) -> None:
        self.assertEqual(safe_relative_path("données/prix mensuels.csv").as_posix(), "données/prix mensuels.csv")

    def test_rejects_unsafe_relative_paths(self) -> None:
        for value in ("", ".", "../secret.csv", "a/../../secret.csv", "/tmp/file.csv", r"a\\b.csv", "C:/secret.csv", "a/stream:name.csv"):
            with self.subTest(value=value), self.assertRaises(UnsafeSourceError):
                safe_relative_path(value)

    def test_accepts_public_https_url(self) -> None:
        self.assertEqual(validate_https_url("https://example.org/file.csv?version=2"), "https://example.org/file.csv?version=2")

    def test_rejects_non_public_or_ambiguous_urls(self) -> None:
        for value in (
            "http://example.org/file.csv",
            "https://localhost/data.csv",
            "https://127.0.0.1/data.csv",
            "https://192.168.1.10/data.csv",
            "https://example.org:8443/file.csv",
            "https://user:password@example.org/file.csv",
            "not-a-url",
        ):
            with self.subTest(value=value), self.assertRaises(UnsafeSourceError):
                validate_https_url(value)


if __name__ == "__main__":
    unittest.main()
