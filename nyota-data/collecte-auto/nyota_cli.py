from __future__ import annotations

import argparse
import json
from pathlib import Path

from pipeline import run_backfill, run_sync

DEFAULT_CATALOG = [
    {
        "source_id": "src_hcp",
        "short_name": "hcp",
        "group": "inflation",
        "distribution_id": "dist_hcp_ipc_xlsx_0001",
        "url": "https://www.hcp.ma/",
        "format": "HTML",
        "autorise_pour_collecte": True,
    },
    {
        "source_id": "src_bank_al_maghrib",
        "short_name": "bam",
        "group": "change",
        "distribution_id": "dist_bam_change_html_0001",
        "url": "https://www.bkam.ma/Marches/Principaux-indicateurs/Marche-des-changes/Cours-de-change",
        "format": "HTML",
        "autorise_pour_collecte": True,
    },
    {
        "source_id": "src_worldbank_cpi",
        "short_name": "worldbank",
        "group": "inflation",
        "distribution_id": "dist_wb_cpi_api_0001",
        "url": "https://api.worldbank.org/v2/country/MAR/indicator/FP.CPI.TOTL.ZG?format=json&per_page=5",
        "format": "API",
        "autorise_pour_collecte": True,
    },
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nyota data")
    sub = parser.add_subparsers(dest="domain", required=True)
    data_p = sub.add_parser("data")
    data_sub = data_p.add_subparsers(dest="action", required=True)

    sync_p = data_sub.add_parser("sync")
    sync_p.add_argument("--source", required=True, help="source_id, short_name (hcp, bam), group, ou 'all'")
    sync_p.add_argument("--dry-run", action="store_true")
    sync_p.add_argument("--work-dir", type=Path, default=Path(__file__).parent / "work")
    sync_p.add_argument("--max-concurrency", type=int, default=4)

    bf_p = data_sub.add_parser("backfill")
    bf_p.add_argument("--source", required=True)
    bf_p.add_argument("--from", dest="date_from", required=True)
    bf_p.add_argument("--to", dest="date_to", required=True)
    bf_p.add_argument("--dry-run", action="store_true")
    bf_p.add_argument("--work-dir", type=Path, default=Path(__file__).parent / "work")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.action == "sync":
        res = run_sync(
            DEFAULT_CATALOG,
            selector=args.source,
            work_dir=args.work_dir,
            dry_run=args.dry_run,
            max_concurrency=args.max_concurrency,
        )
    else:
        res = run_backfill(
            DEFAULT_CATALOG,
            selector=args.source,
            date_from=args.date_from,
            date_to=args.date_to,
            work_dir=args.work_dir,
            dry_run=args.dry_run,
        )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
