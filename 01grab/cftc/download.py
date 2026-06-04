"""CFTC download stage.

For each manifest entry, downloads PDF to PDF_DIRS['CFTC'] with a sanitized
filename derived from `source_id + .pdf`. SHA-256 dedup via the shared
`pipeline.pdf_downloader` helper.

One entry in the JSON manifest (`WB-APP-2013-01-04-01`, datePosted
2013-10-23, results Denied) points at the CFTC dev host
`whistleblower-dev.ctacdev.com` rather than the production host. The file
lives at the same path on the production host, so we rewrite the host at
download time and keep the path intact.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from urllib.parse import urlparse, urlunparse

import httpx

from pipeline.constants import PDF_DIRS
from pipeline.http_client import make_client
from pipeline.logging_config import get_logger
from pipeline.pdf_downloader import download_pdf
from pipeline.text_utils import normalize_filename

log = get_logger(__name__)

CFTC_PDF_DIR = PDF_DIRS["CFTC"]

# Host rewrite: dev -> prod for the lone WB-APP-2013-01-04-01 entry. The
# production host serves the same file (verified 200 OK, 78,656 bytes).
_DEV_HOST = "whistleblower-dev.ctacdev.com"
_PROD_HOST = "www.whistleblower.gov"


def safe_filename(source_id: str) -> str:
    """Canonical local-disk filename for a CFTC PDF."""
    return normalize_filename(source_id, suffix=".pdf")


def rewrite_dev_host(url: str) -> str:
    """Rewrite the CFTC dev host to the production host.

    The JSON API points WB-APP-2013-01-04-01 at
    `http://whistleblower-dev.ctacdev.com/...` which 404s; the file lives
    at `https://www.whistleblower.gov/...` (same path). Returns the URL
    unchanged when the host doesn't match.
    """
    parsed = urlparse(url)
    if parsed.hostname != _DEV_HOST:
        return url
    rewritten = parsed._replace(
        scheme="https",
        netloc=_PROD_HOST,
    )
    new_url = urlunparse(rewritten)
    log.info("cftc_url_host_rewrite", original=url, rewritten=new_url)
    return new_url


async def _download_one(client, entry: dict, dest_dir: Path) -> dict:
    fname = safe_filename(entry["source_id"])
    download_url = rewrite_dev_host(entry["pdf_url"])
    try:
        path, sha, skipped = await download_pdf(
            client=client, url=download_url, dest_dir=dest_dir,
            filename=fname, agency="CFTC",
        )
        return {
            **entry,
            "pdf_path": str(path),
            "pdf_sha256": sha,
            "downloaded_skipped": skipped,
            "download_ok": True,
            "download_error": None,
        }
    except (httpx.HTTPError, OSError) as exc:
        log.error(
            "cftc_download_failed",
            source_id=entry["source_id"], url=download_url,
            error_type=type(exc).__name__, error=str(exc)[:300],
        )
        return {
            **entry,
            "pdf_path": None,
            "pdf_sha256": None,
            "downloaded_skipped": False,
            "download_ok": False,
            "download_error": f"{type(exc).__name__}: {str(exc)[:300]}",
        }


async def download_all(
    manifest: list[dict],
    dest_dir: Path = CFTC_PDF_DIR,
    concurrency: int = 5,
) -> list[dict]:
    """Download every manifest entry. Returns enriched manifest with pdf_path/sha."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    log.info("cftc_download_start", count=len(manifest), dest_dir=str(dest_dir))

    sem = asyncio.Semaphore(concurrency)

    async with make_client(agency="CFTC") as client:
        async def bound(entry):
            async with sem:
                return await _download_one(client, entry, dest_dir)
        results = await asyncio.gather(*(bound(e) for e in manifest))

    ok = sum(1 for r in results if r["download_ok"])
    skipped = sum(1 for r in results if r.get("downloaded_skipped"))
    failed = sum(1 for r in results if not r["download_ok"])
    log.info(
        "cftc_download_complete",
        ok=ok, skipped_cached=skipped, failed=failed,
    )
    return results


def run_sync(manifest: list[dict], dest_dir: Path = CFTC_PDF_DIR) -> list[dict]:
    return asyncio.run(download_all(manifest, dest_dir))


if __name__ == "__main__":
    from .discover import discover_cftc_documents

    manifest = discover_cftc_documents()
    out = run_sync(manifest)
    print(f"Manifest entries: {len(out)}")
    fail = [r for r in out if not r["download_ok"]]
    print(f"Failures: {len(fail)}")
    for f in fail:
        print(f"  {f['source_id']}  ({f['download_error']})")
