#!/usr/bin/env python3
"""Compare the same local MinerU workload at concurrency 1 and 2."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from time import perf_counter
from zipfile import ZipFile


def parse_pdf(endpoint: str, pdf: Path, result: Path) -> tuple[float, str]:
    started = perf_counter()
    completed = subprocess.run(
        [
            "curl", "--fail", "--silent", "--show-error", "--max-time", "190",
            "--output", str(result), "--write-out", "%{http_code}",
            "--form", f"file=@{pdf};type=application/pdf",
            "--form", "output_formats=default", "--form", "output_formats=latex",
            "--form", "wait_timeout=180", f"{endpoint}/v1/file_parse",
        ],
        check=True, capture_output=True, text=True,
    )
    if completed.stdout != "200":
        raise RuntimeError(f"{pdf.name}: réponse HTTP {completed.stdout}")
    elapsed = perf_counter() - started
    with ZipFile(result) as archive:
        for member in ("middle_json.json", "markdown.md", "document.tex"):
            archive.getinfo(member)
        fingerprint = hashlib.sha256(archive.read("markdown.md")).hexdigest()
    return elapsed, fingerprint


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdfs", nargs="+", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8003")
    args = parser.parse_args()
    endpoint = args.url.rstrip("/")
    pdfs = [path.resolve() for path in args.pdfs]
    if len(pdfs) < 2 or len(set(pdfs)) != len(pdfs) or not all(
        path.is_file() and path.suffix.lower() == ".pdf" for path in pdfs
    ):
        parser.error("Fournir au moins deux PDF distincts et lisibles.")

    with tempfile.TemporaryDirectory(prefix="cap-mentor-mineru-") as directory:
        work = Path(directory)
        parse_pdf(endpoint, pdfs[0], work / "warmup.zip")
        baseline = []
        for concurrency in (1, 2):
            started = perf_counter()
            with ThreadPoolExecutor(max_workers=concurrency) as executor:
                tasks = [
                    executor.submit(parse_pdf, endpoint, pdf, work / f"{concurrency}-{i}.zip")
                    for i, pdf in enumerate(pdfs)
                ]
                results = [task.result() for task in tasks]
            elapsed = perf_counter() - started
            fingerprints = [digest for _, digest in results]
            print(json.dumps({
                "simultanes": concurrency,
                "total_secondes": round(elapsed, 2),
                "pdf_par_minute": round(len(pdfs) * 60 / elapsed, 2),
                "secondes_par_pdf": [round(duration, 2) for duration, _ in results],
                "markdown_identique_au_test_sequentiel": fingerprints == baseline if baseline else None,
            }, ensure_ascii=False))
            if concurrency == 1:
                baseline = fingerprints


if __name__ == "__main__":
    main()
