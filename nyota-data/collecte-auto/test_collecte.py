from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from adapters import RawArtifact
from nyota_cli import main as nyota_main
from orchestrator import RetryPolicy
from pipeline import run_backfill, run_sync


SAMPLE_CATALOG = [
    {
        "source_id": "src_hcp",
        "short_name": "hcp",
        "group": "inflation",
        "distribution_id": "dist_hcp_ipc_xlsx_0001",
        "url": "https://www.hcp.ma/ipc.xlsx",
        "format": "XLSX",
        "autorise_pour_collecte": True,
    },
    {
        "source_id": "src_bam",
        "short_name": "bam",
        "group": "change",
        "distribution_id": "dist_bam_change_api_0001",
        "url": "https://api.centralbankofmorocco.ma/rates",
        "format": "API",
        "autorise_pour_collecte": True,
    },
    {
        "source_id": "src_unvalidated",
        "short_name": "unval",
        "group": "inflation",
        "distribution_id": "dist_unval_0001",
        "url": "https://example.org/unval.csv",
        "format": "CSV",
        "autorise_pour_collecte": False,
    },
]


def _fake_adapter(source: dict) -> RawArtifact:
    payload = f"data:{source['source_id']}".encode("utf-8")
    return RawArtifact(
        source_id=source["source_id"],
        url=source["url"],
        fmt=source["format"],
        payload=payload,
        sha256=hashlib.sha256(payload).hexdigest(),
        http_status=200,
        content_type="application/octet-stream",
    )


class CollecteAutoTests(unittest.TestCase):
    def test_sync_single_source_and_idempotent_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            r1 = run_sync(SAMPLE_CATALOG, selector="hcp", work_dir=work, run_id="run_1", adapter_override=_fake_adapter)
            self.assertEqual(r1["total_targets"], 1)
            self.assertEqual(r1["reussies"], 1)
            v1 = r1["results"][0]["version_id"]
            pub = json.loads((work / "artifacts" / "published" / "src_hcp" / "latest.json").read_text(encoding="utf-8"))
            self.assertEqual(pub["version_id"], v1)
            self.assertEqual(pub["run_id"], "run_1")

            # Replay same payload -> idempotent hit, no new version
            r2 = run_sync(SAMPLE_CATALOG, selector="hcp", work_dir=work, run_id="run_2", adapter_override=_fake_adapter)
            self.assertTrue(r2["results"][0]["idempotent_hit"])
            self.assertEqual(r2["results"][0]["version_id"], v1)

    def test_group_sync_ignores_unvalidated_and_isolates_failures(self) -> None:
        def flaky_adapter(source: dict) -> RawArtifact:
            if source["short_name"] == "bam":
                raise RuntimeError("Timeout BAM")
            return _fake_adapter(source)

        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            res = run_sync(SAMPLE_CATALOG, selector="all", work_dir=work, run_id="run_all", adapter_override=flaky_adapter)
            # Only 2 authorized sources (unvalidated excluded)
            self.assertEqual(res["total_targets"], 2)
            self.assertEqual(res["reussies"], 1)
            self.assertEqual(res["echouees"], 1)
            failed = [x for x in res["results"] if x["state"] == "échouée"][0]
            self.assertIn("Timeout BAM", failed["error_reason"])
            self.assertTrue(failed["replay_token"].startswith("replay:"))

    def test_backfill_month_range_and_dry_run_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            bf = run_backfill(
                SAMPLE_CATALOG,
                selector="bam",
                date_from="2020-01",
                date_to="2026-12",
                work_dir=work,
                dry_run=True,
            )
            self.assertEqual(bf["months_count"], 84)
            self.assertEqual(bf["total_tasks"], 84)
            self.assertFalse((work / "artifacts").exists())

            code = nyota_main(["data", "sync", "--source", "all", "--dry-run", "--work-dir", str(work)])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
