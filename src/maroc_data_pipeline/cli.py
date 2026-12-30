from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from .constants import DEFAULT_DRIVE_FOLDER_ID, DEFAULT_MAX_DOWNLOAD_BYTES, DEFAULT_SPREADSHEET_ID
from .drive import DriveError, GoogleWorkspace
from .pipeline import PipelineConfig, PipelineError, run_pipeline


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    raw = value.strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Utiliser une date ISO-8601, par exemple 2026-12-16T05:30:00Z.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="maroc-pipeline",
        description="Collecte, contrôle d’intégrité, dérivations déclarées et publication Drive.",
    )
    parser.add_argument("--registry-xlsx", type=Path, help="Export XLSX local du registre Google Sheets.")
    parser.add_argument("--baseline-dir", type=Path, help="Dossier local avec les trois archives courantes.")
    parser.add_argument("--output-dir", type=Path, default=Path("run_output/latest"), help="Dossier des livrables générés.")
    parser.add_argument("--publish", action="store_true", help="Mettre à jour Google Sheets et publier les versions courantes + archives Drive.")
    parser.add_argument("--check-google", action="store_true", help="Vérifier les identifiants et droits Google sans écrire dans Drive ou Sheets.")
    parser.add_argument("--dry-run", action="store_true", help="Lire/exporter les sources et produire localement sans écrire dans Sheets/Drive.")
    parser.add_argument("--offline", action="store_true", help="Ne faire aucune requête aux sources; vérifier les baselines et dérivations locales seulement.")
    parser.add_argument("--allow-empty-baseline", action="store_true", help="Autoriser explicitement un premier lot sans archives courantes à conserver.")
    parser.add_argument("--spreadsheet-id", default=os.getenv("GOOGLE_SHEETS_ID", "").strip() or DEFAULT_SPREADSHEET_ID)
    parser.add_argument("--drive-folder-id", default=os.getenv("GOOGLE_DRIVE_FOLDER_ID", "").strip() or DEFAULT_DRIVE_FOLDER_ID)
    parser.add_argument("--max-workers", type=int, default=4)
    parser.add_argument("--max-download-bytes", type=int, default=DEFAULT_MAX_DOWNLOAD_BYTES)
    parser.add_argument("--run-at", type=_parse_datetime, help="Horodatage UTC ISO-8601 pour test/reprise déterministe.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.max_workers < 1 or args.max_workers > 16:
        parser.error("--max-workers doit être compris entre 1 et 16.")
    if args.max_download_bytes < 1024:
        parser.error("--max-download-bytes doit être supérieur ou égal à 1024.")
    if args.check_google:
        if args.publish:
            parser.error("--check-google est un contrôle en lecture seule; retirer --publish.")
        try:
            access_report = GoogleWorkspace.from_environment(
                args.spreadsheet_id,
                args.drive_folder_id,
            ).check_access()
        except DriveError as exc:
            print(f"Échec du contrôle Google: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"google_access_check": access_report}, ensure_ascii=False, indent=2))
        return 0

    config = PipelineConfig(
        output_dir=args.output_dir,
        registry_xlsx=args.registry_xlsx,
        baseline_dir=args.baseline_dir,
        spreadsheet_id=args.spreadsheet_id,
        drive_folder_id=args.drive_folder_id,
        publish=args.publish,
        dry_run=args.dry_run,
        offline=args.offline,
        allow_empty_baseline=args.allow_empty_baseline,
        max_workers=args.max_workers,
        max_download_bytes=args.max_download_bytes,
        run_at=args.run_at,
    )
    try:
        result = run_pipeline(config)
    except (PipelineError, OSError, ValueError) as exc:
        print(f"Échec du pipeline: {exc}", file=sys.stderr)
        return 1

    output = {
        "run_at_utc": result.run_at_utc,
        "summary": result.summary,
        "current_archives": {name: str(path) for name, path in result.current_archives.items()},
        "dated_archives": {name: str(path) for name, path in result.dated_archives.items()},
        "artifacts": {name: str(path) for name, path in result.artifacts.items()},
        "archive_checksums": str(result.archive_checksums_path),
        "drive_uploads": list(result.uploads),
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
