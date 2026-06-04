"""Polite, dedup-by-SHA256 PDF downloader for the OALJ manifest.

Reads a manifest JSON produced by oalj_discover.discover_all and downloads
each PDF to 01grab/dol/pdfs/<statute>/<filename>.

- Sequential HTTP; default 0.4s sleep between requests (~2.5 req/s).
- SHA-256 dedup so re-runs are idempotent.
- Logs each download into a JSONL run log under 01grab/dol/logs/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

from pipeline.logging_config import get_logger, setup_logging
from pipeline.text_utils import normalize_filename, sha256_file
from pipeline.user_agent import USER_AGENT

log = get_logger(__name__)

BASE_DIR = Path(__file__).resolve().parent
PDFS_DIR = BASE_DIR / "pdfs"
LOGS_DIR = BASE_DIR / "logs"
HEADERS = {"User-Agent": USER_AGENT}


@dataclass
class DownloadResult:
    statute: str
    pdf_url: str
    local_path: str
    sha256: str
    size_bytes: int
    status: str        # "downloaded" | "cached" | "failed"
    http_status: int | None
    duration_ms: int


def safe_filename(url: str) -> str:
    """Compute the on-disk filename for an OALJ PDF URL.

    Public re-export of the legacy `_safe_filename` so the orchestrator can
    call it without reaching into a "private" symbol.
    """
    tail = url.rsplit("/", 1)[-1].split("?", 1)[0]
    return normalize_filename(tail)


def download_one(
    client: httpx.Client,
    statute: str,
    pdf_url: str,
    sleep_after: float = 0.4,
) -> DownloadResult:
    """Download a single PDF (or skip if already on disk)."""
    target_dir = PDFS_DIR / statute
    target_dir.mkdir(parents=True, exist_ok=True)
    fname = safe_filename(pdf_url)
    target = target_dir / fname

    if target.exists() and target.stat().st_size > 0:
        sha = sha256_file(target)
        return DownloadResult(
            statute=statute, pdf_url=pdf_url, local_path=str(target),
            sha256=sha, size_bytes=target.stat().st_size,
            status="cached", http_status=200, duration_ms=0,
        )

    t0 = time.monotonic()
    try:
        r = client.get(pdf_url, follow_redirects=True, timeout=60)
        dur = int((time.monotonic() - t0) * 1000)
        if r.status_code != 200 or not r.content:
            return DownloadResult(
                statute=statute, pdf_url=pdf_url, local_path="",
                sha256="", size_bytes=0, status="failed",
                http_status=r.status_code, duration_ms=dur,
            )
        target.write_bytes(r.content)
        time.sleep(sleep_after)
        return DownloadResult(
            statute=statute, pdf_url=pdf_url, local_path=str(target),
            sha256=sha256_file(target), size_bytes=len(r.content),
            status="downloaded", http_status=r.status_code, duration_ms=dur,
        )
    except (httpx.HTTPError, OSError) as exc:
        dur = int((time.monotonic() - t0) * 1000)
        log.warning("download_error", url=pdf_url, error=str(exc))
        return DownloadResult(
            statute=statute, pdf_url=pdf_url, local_path="",
            sha256="", size_bytes=0, status="failed",
            http_status=None, duration_ms=dur,
        )


def download_manifest(
    manifest_path: Path,
    statutes: list[str] | None = None,
    tribunals: list[str] | None = None,
    limit: int | None = None,
    sleep_after: float = 0.4,
) -> Path:
    """Download every PDF in the manifest, optionally filtered."""
    manifest = json.loads(manifest_path.read_text())
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = LOGS_DIR / f"download_{stamp}.jsonl"

    statutes_filter = set(statutes) if statutes else None
    tribunals_filter = set(tribunals) if tribunals else None

    n_done = 0
    counters = {"downloaded": 0, "cached": 0, "failed": 0}
    sample_counter: dict[str, int] = {}

    with httpx.Client(headers=HEADERS) as client, log_path.open("w") as logf:
        for statute, entries in manifest.items():
            if statutes_filter and statute not in statutes_filter:
                continue
            for entry in entries:
                if tribunals_filter and entry.get("decision_tribunal") not in tribunals_filter:
                    continue
                if limit is not None and sample_counter.get(statute, 0) >= limit:
                    continue
                sample_counter[statute] = sample_counter.get(statute, 0) + 1

                pdf_url = entry["pdf_url"]
                result = download_one(client, statute, pdf_url, sleep_after=sleep_after)
                counters[result.status] += 1
                logf.write(json.dumps({
                    "statute": result.statute, "pdf_url": result.pdf_url,
                    "local_path": result.local_path, "sha256": result.sha256,
                    "size_bytes": result.size_bytes, "status": result.status,
                    "http_status": result.http_status, "duration_ms": result.duration_ms,
                }) + "\n")
                logf.flush()
                n_done += 1
                if n_done % 25 == 0:
                    log.info("download_progress", n_done=n_done, **counters)

    log.info("download_complete", n_done=n_done, **counters, log=str(log_path))
    return log_path


if __name__ == "__main__":
    setup_logging()
    p = argparse.ArgumentParser()
    p.add_argument("--manifest", default=str(BASE_DIR / "manifests" / "oalj_manifest.json"))
    p.add_argument("--statute", action="append", help="Restrict to one or more statutes")
    p.add_argument("--tribunal", action="append", default=["ALJ"],
                   help="Default: ALJ only (use ALJ ARB FEDERAL_COURT to include appeals)")
    p.add_argument("--limit", type=int, default=None, help="Per-statute cap for sampling runs")
    p.add_argument("--sleep", type=float, default=0.4)
    args = p.parse_args()

    download_manifest(
        manifest_path=Path(args.manifest),
        statutes=args.statute, tribunals=args.tribunal,
        limit=args.limit, sleep_after=args.sleep,
    )
