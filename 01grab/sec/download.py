"""SEC PDF downloader. SHA-256 dedup. Async I/O via pipeline.http_client."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

import httpx

from pipeline.constants import PDF_DIRS
from pipeline.http_client import make_client
from pipeline.logging_config import get_logger
from pipeline.pdf_downloader import download_pdf, sha256_file

from .discover import ListingRow

log = get_logger(__name__)

SEC_PDF_DIR: Path = PDF_DIRS["SEC"]


def canonical_filename(url_filename: str) -> str:
    """Normalize a URL-derived filename to the on-disk form.

    The SEC corpus uses lowercased names with spaces replaced by hyphens
    (the listing publishes filenames with mixed case + spaces, e.g.
    'Denial Order 11.30.20.pdf', which we store on disk as
    'denial-order-11.30.20.pdf'). One consistent on-disk filename per URL.
    """
    return url_filename.replace(" ", "-").lower()


def find_existing(url_filename: str, dest_dir: Path) -> Path | None:
    """Look up the on-disk path for a manifest filename.

    Checks both the URL form and the canonical (lowercased, dashes) form;
    SEC publishes both stylings of the same filename in different listing
    refreshes, so the on-disk corpus has both forms.
    """
    direct = dest_dir / url_filename
    if direct.exists():
        return direct
    canonical = dest_dir / canonical_filename(url_filename)
    if canonical.exists():
        return canonical
    return None


@dataclass
class DownloadResult:
    row: ListingRow
    pdf_path: Path | None
    sha256: str
    skipped: bool
    success: bool
    error: str | None = None


async def _download_one(
    client: httpx.AsyncClient,
    row: ListingRow,
    dest_dir: Path,
) -> DownloadResult:
    if not row.pdf_filename:
        return DownloadResult(
            row=row, pdf_path=None, sha256="", skipped=False,
            success=False, error="missing pdf_filename",
        )
    existing = find_existing(row.pdf_filename, dest_dir)
    if existing is not None:
        sha = sha256_file(existing)
        return DownloadResult(
            row=row, pdf_path=existing, sha256=sha, skipped=True, success=True,
        )

    target_name = canonical_filename(row.pdf_filename)
    try:
        path, sha, skipped = await download_pdf(
            client=client,
            url=row.pdf_url,
            dest_dir=dest_dir,
            filename=target_name,
            agency="SEC",
        )
        return DownloadResult(
            row=row, pdf_path=path, sha256=sha, skipped=skipped, success=True,
        )
    except (httpx.HTTPError, OSError) as e:
        log.error("sec_download_failed", url=row.pdf_url, err=str(e))
        return DownloadResult(
            row=row, pdf_path=dest_dir / target_name, sha256="",
            skipped=False, success=False, error=str(e),
        )


async def download_manifest(
    rows: list[ListingRow],
    dest_dir: Path = SEC_PDF_DIR,
    concurrency: int = 5,
) -> list[DownloadResult]:
    """Download all PDFs in the manifest concurrently. Skips files on disk."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(concurrency)

    async with make_client(agency="SEC") as client:
        async def _bounded(row: ListingRow) -> DownloadResult:
            async with sem:
                return await _download_one(client, row, dest_dir)
        results = await asyncio.gather(*(_bounded(r) for r in rows))
    return list(results)


def inventory_existing(rows: list[ListingRow], dest_dir: Path = SEC_PDF_DIR) -> dict[str, Path]:
    """For each manifest row, return path-to-existing-file if on disk."""
    out: dict[str, Path] = {}
    for r in rows:
        if not r.pdf_filename:
            continue
        existing = find_existing(r.pdf_filename, dest_dir)
        if existing is not None:
            out[r.source_id or r.pdf_filename] = existing
    return out


if __name__ == "__main__":
    import json
    import sys

    from .discover import discover

    rows = discover()
    print(f"manifest: {len(rows)} rows", file=sys.stderr)

    inventory = inventory_existing(rows)
    print(f"already on disk: {len(inventory)}", file=sys.stderr)
    missing = [r for r in rows if (r.pdf_filename and not find_existing(r.pdf_filename, SEC_PDF_DIR))]
    print(f"missing: {len(missing)}", file=sys.stderr)
    for r in missing[:10]:
        print(f"  MISSING {r.pdf_filename}  ({r.pdf_url})", file=sys.stderr)

    print(json.dumps({
        "manifest_size": len(rows),
        "on_disk": len(inventory),
        "missing": len(missing),
    }, indent=2))
