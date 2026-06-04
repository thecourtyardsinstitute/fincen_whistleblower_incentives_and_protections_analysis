"""Shared constants for the whistleblower data pipeline."""

import os
from pathlib import Path

from .user_agent import USER_AGENT  # re-exported for back-compat with imports

__all__ = ["REPO_ROOT", "DB_PATH", "AGENCIES", "PDF_DIRS", "RATE_LIMITS", "USER_AGENT"]

REPO_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("DB_PATH", str(REPO_ROOT / "02build" / "wb.db")))

AGENCIES = ("SEC", "CFTC", "IRS", "FTC", "DOL")

# Single source of truth for per-agency PDF directories. Every agency has one.
PDF_DIRS = {
    "SEC": REPO_ROOT / "01grab" / "sec" / "pdfs",
    "CFTC": REPO_ROOT / "01grab" / "cftc" / "pdfs",
    "IRS": REPO_ROOT / "01grab" / "irs" / "pdfs",
    "FTC": REPO_ROOT / "01grab" / "ftc" / "pdfs",
    "DOL": REPO_ROOT / "01grab" / "dol" / "pdfs",
}

# Requests-per-second per agency (used by pipeline.http_client).
RATE_LIMITS: dict[str, float] = {
    "SEC": 10.0,
    "CFTC": 5.0,
    "IRS": 2.0,
    # FTC.gov tolerates a sustained 1 req/s serial crawl: a 50-request burst of
    # case-detail fetches at this pace returns 50/50 HTTP 200 with no throttle,
    # and a ~61-page listing walk at items_per_page=100 completes without a
    # single non-200. (Earlier crawls ran at 0.25/s out of caution and read the
    # transient "stripped shell" 200s -- the FTC view returning empty under load
    # or mid-reindex -- as a throttle; they are not. The crawler now retries a
    # stripped page with short bounded backoff and logs any it can't recover, so
    # the pace need not be glacial.) The case backbone is ~3,500 detail pages,
    # so 1 req/s is ~1 hour of fetching -- and the crawl is DB-resumable, so an
    # interruption costs nothing. A stripped-shell burst is recovered by re-
    # probing the affected pages once FTC's view heals on a later run.
    "FTC": 1.0,
    "DOL": 2.5,
}
