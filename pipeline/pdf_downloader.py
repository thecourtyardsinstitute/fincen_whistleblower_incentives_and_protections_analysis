"""Download PDFs with SHA-256 dedup."""

import hashlib
from pathlib import Path

import httpx

from .http_client import fetch_bytes
from .logging_config import get_logger
from .text_utils import sha256_file

log = get_logger(__name__)


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# Re-export so callers can import either name from one place.
file_sha256 = sha256_file


async def download_pdf(
    client: httpx.AsyncClient,
    url: str,
    dest_dir: Path,
    filename: str,
    agency: str,
    existing_sha: str | None = None,
) -> tuple[Path, str, bool]:
    """Download a PDF, dedup by SHA-256.

    Returns (path, sha256, skipped).
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / filename

    if dest.exists() and existing_sha:
        current = sha256_file(dest)
        if current == existing_sha:
            log.debug("pdf_skipped", filename=filename, reason="sha256_match")
            return dest, current, True

    if dest.exists():
        # Existing file without a known-good SHA to compare against.
        # We log that we are trusting it (the user should rerun with
        # `--force` or delete the file to re-download from source).
        sha = sha256_file(dest)
        log.info(
            "pdf_exists_trusting_disk",
            filename=filename,
            sha256_prefix=sha[:12],
            note="no_existing_sha_provided",
        )
        return dest, sha, True

    data = await fetch_bytes(client, url, agency=agency)
    sha = compute_sha256(data)

    dest.write_bytes(data)
    log.info("pdf_downloaded", filename=filename, size=len(data), sha256=sha[:12])
    return dest, sha, False
