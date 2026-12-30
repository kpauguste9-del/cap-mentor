from __future__ import annotations

import hashlib
import unittest

from contract import (
    CollectionRun,
    CollectionState,
    ContractValidationError,
    ProvenanceRecord,
    QualityRules,
    SchemaCompatibility,
    SourceFormat,
    SourceMetadata,
    SourceStatus,
    make_dataset_id,
    make_distribution_id,
    make_source_id,
    make_version_id,
)


class IngestionContractTests(unittest.TestCase):
    def test_stable_ids_and_non_overwriting_versions(self) -> None:
        src = make_source_id("HCP")
        ds = make_dataset_id(src, "ipc-base-2017")
        dist = make_distribution_id(ds, SourceFormat.XLSX, "https://data.gov.ma/ipc.xlsx")
        h1 = hashlib.sha256(b"v1").hexdigest()
        h2 = hashlib.sha256(b"v2").hexdigest()
        v1 = make_version_id(dist, "2026-12-30T19:00:00Z", h1)
        v2 = make_version_id(dist, "2026-12-30T20:00:00Z", h2)
        self.assertEqual(src, "src_hcp")
        self.assertTrue(ds.startswith("ds_hcp_"))
        self.assertTrue(dist.startswith("dist_hcp_"))
        self.assertNotEqual(v1, v2)

    def test_all_five_formats_supported_with_required_metadata(self) -> None:
        for fmt in (SourceFormat.API, SourceFormat.CSV, SourceFormat.XLSX, SourceFormat.PDF, SourceFormat.HTML):
            meta = SourceMetadata(
                source_id="src_hcp",
                dataset_id="ds_hcp_ipc",
                distribution_id=f"dist_hcp_ipc_{fmt.value.lower()}_12345678",
                producteur="HCP",
                url=f"https://www.hcp.ma/data.{fmt.value.lower()}",
                format=fmt,
                licence="ODbL",
                couverture="Maroc",
                fraicheur="2026-12",
                frequence="mensuelle",
                statut=SourceStatus.ACTIF,
            )
            meta.validate()

    def test_missing_metadata_or_http_url_rejected(self) -> None:
        bad = SourceMetadata(
            source_id="src_hcp",
            dataset_id="ds_hcp_ipc",
            distribution_id="dist_hcp_ipc_csv_12345678",
            producteur="HCP",
            url="http://www.hcp.ma/data.csv",
            format=SourceFormat.CSV,
            licence="",
            couverture="Maroc",
            fraicheur="2026-12",
            frequence="mensuelle",
            statut=SourceStatus.ACTIF,
        )
        with self.assertRaises(ContractValidationError):
            bad.validate()

    def test_partial_or_failed_run_must_be_explainable_and_replayable(self) -> None:
        for st in (CollectionState.PARTIELLE, CollectionState.ECHOUEE):
            bad_run = CollectionRun(run_id="run_1", distribution_id="dist_1", state=st)
            with self.assertRaises(ContractValidationError):
                bad_run.validate()

            ok_run = CollectionRun(
                run_id="run_1",
                distribution_id="dist_1",
                state=st,
                previous_version_id="ver_1",
                error_reason="Timeout HTTP sur page 3",
                replay_token="replay:dist_1:page=3",
                items_expected=10,
                items_collected=2,
            )
            ok_run.validate()

    def test_successful_run_requires_provenance_and_new_version(self) -> None:
        sha = hashlib.sha256(b"payload").hexdigest()
        prov = ProvenanceRecord(
            url="https://api.worldbank.org/v2/country/MAR/indicator/FP.CPI.TOTL.ZG",
            date_utc="2026-12-30T19:00:00Z",
            empreinte_sha256=sha,
            parseur="worldbank_json_v1",
            transformation="normalize_cpi_series",
            preuve="HTTP 200 + SHA256 vérifié",
        )
        run = CollectionRun(
            run_id="run_2",
            distribution_id="dist_wb_cpi_api_12345678",
            state=CollectionState.REUSSIE,
            version_id="ver_wb_cpi_api_12345678_20261230T190000Z_" + sha[:8],
            previous_version_id="ver_wb_cpi_api_12345678_20261130T190000Z_00000000",
            provenance=prov,
        )
        run.validate()

    def test_quality_and_schema_compatibility_rules(self) -> None:
        rules = QualityRules(
            min_rows=2,
            required_columns=("date", "valeur", "unite"),
            schema_version="1.1.0",
            compatibility=SchemaCompatibility.BACKWARD,
            allow_null_rate=0.05,
        )
        rules.validate_payload(row_count=10, columns={"date", "valeur", "unite", "note"}, null_rate=0.01)
        with self.assertRaises(ContractValidationError):
            rules.validate_payload(row_count=10, columns={"date", "valeur"}, null_rate=0.01)
        with self.assertRaises(ContractValidationError):
            rules.validate_payload(row_count=10, columns={"date", "valeur", "unite"}, null_rate=0.20)


if __name__ == "__main__":
    unittest.main()
