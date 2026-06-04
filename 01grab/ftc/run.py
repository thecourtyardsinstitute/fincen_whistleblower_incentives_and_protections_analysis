"""FTC orchestrator.

Walks the /legal-library/browse/cases-proceedings pages, parses each detail
page, downloads + parses the 3 data.gov enforcement CSVs, merges the streams,
and writes to the canonical wb.db `ftc_cases` + `ftc_case_documents` tables.

Run from repo root:
    uv run python 01grab/ftc/run.py --max-pages 10   # small-N dry run
    uv run python 01grab/ftc/run.py                  # full crawl
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sqlite3
import sys
from pathlib import Path

import httpx

from pipeline.constants import DB_PATH
from pipeline.db import get_connection
from pipeline.http_client import make_client
from pipeline.logging_config import get_logger

# Same dual-invocation pattern as the other agencies.
if __package__ in (None, ""):
    import importlib
    from pathlib import Path as _Path
    _REPO_ROOT = _Path(__file__).resolve().parents[2]
    if str(_REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(_REPO_ROOT))
    case_detail = importlib.import_module("01grab.ftc.case_detail")
    data_gov_csvs = importlib.import_module("01grab.ftc.data_gov_csvs")
    dedupe = importlib.import_module("01grab.ftc.dedupe")
    legal_library = importlib.import_module("01grab.ftc.legal_library")
else:
    from . import case_detail, data_gov_csvs, dedupe, legal_library

parse_case_detail = case_detail.parse_case_detail
fetch_all_csvs = data_gov_csvs.fetch_all_csvs
merge_all = dedupe.merge_all
iter_listings = legal_library.iter_listings

log = get_logger(__name__)


# --------------------------------------------------------------------------- #
# Incremental, resumable DB writes.
#
# The full HTML crawl is ~305 listing pages + ~900 case-detail pages at FTC's
# polite 4 s/request pace (~80 minutes). The PRIOR failure mode was that every
# parsed case was buffered in memory and the DB write ran ONCE at the very end
# (after the crawl + CSV fetch + merge). Any process kill before that final
# write lost the entire crawl, leaving ftc_cases empty.
#
# ROOT-CAUSE FIX: each parsed case-detail row is UPSERTED into ftc_cases the
# instant it is fetched, and its documents are written alongside it. The crawl
# resumes by reading the set of already-ingested source_urls out of ftc_cases
# and skipping any listing hit already present -- so an interrupted run resumes
# from the DB, not from zero, and progress is never lost. The CSV merge runs
# after the crawl completes and upserts on top of the already-written HTML rows
# (same source_url => row updated in place, case_id preserved).
# --------------------------------------------------------------------------- #

# The upsert uses ON CONFLICT(source_url) DO UPDATE -- NOT INSERT OR REPLACE.
# INSERT OR REPLACE would DELETE the conflicting row and insert a fresh one with
# a new case_id, orphaning every ftc_case_documents FK row pointing at the old
# case_id. ON CONFLICT...DO UPDATE mutates the existing row in place, so case_id
# (and its document children) survive a re-ingest / CSV-merge upsert intact.
_UPSERT_CASE_SQL = """
INSERT INTO ftc_cases (
    source, source_url, slug,
    matter_number, matter_number_raw, docket_number,
    case_name, defendants_long_title, case_status,
    enforcement_type, federal_court, bureau, case_type,
    filing_date, filing_date_source, fiscal_year,
    industry, tags_json, press_release_url,
    press_release_title, n_documents
) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
ON CONFLICT(source_url) DO UPDATE SET
    source                = excluded.source,
    slug                  = excluded.slug,
    matter_number         = excluded.matter_number,
    matter_number_raw     = excluded.matter_number_raw,
    docket_number         = excluded.docket_number,
    case_name             = excluded.case_name,
    defendants_long_title = excluded.defendants_long_title,
    case_status           = excluded.case_status,
    enforcement_type      = excluded.enforcement_type,
    federal_court         = excluded.federal_court,
    bureau                = excluded.bureau,
    case_type             = excluded.case_type,
    filing_date           = excluded.filing_date,
    filing_date_source    = excluded.filing_date_source,
    fiscal_year           = excluded.fiscal_year,
    industry              = excluded.industry,
    tags_json             = excluded.tags_json,
    press_release_url     = excluded.press_release_url,
    press_release_title   = excluded.press_release_title,
    n_documents           = excluded.n_documents
"""


def _case_id_for_source_url(conn: sqlite3.Connection, source_url: str) -> int | None:
    row = conn.execute(
        "SELECT case_id FROM ftc_cases WHERE source_url = ?", (source_url,)
    ).fetchone()
    if row is None:
        return None
    # row may be a sqlite3.Row (canonical wb.db) or a plain tuple (ad-hoc conn).
    return row[0]


def _upsert_one_case(
    conn: sqlite3.Connection, row: dict, documents: list | None
) -> tuple[int, int]:
    """Upsert one case row (keyed on source_url) + its documents.

    Returns (case_id, n_documents_written). The case row is updated in place on
    a source_url conflict so its case_id -- and the document children pointing
    at it -- survive. Documents are upserted on (case_id, pdf_url); the schema's
    UNIQUE(case_id, pdf_url) makes a re-write of the same document idempotent.
    """
    conn.execute(
        _UPSERT_CASE_SQL,
        (
            row.get("source"), row.get("source_url"), row.get("slug"),
            row.get("matter_number"), row.get("matter_number_raw"),
            row.get("docket_number"), row.get("case_name"),
            row.get("defendants_long_title"), row.get("case_status"),
            row.get("enforcement_type"), row.get("federal_court"),
            row.get("bureau"), row.get("case_type"),
            row.get("filing_date"), row.get("filing_date_source"),
            row.get("fiscal_year"), row.get("industry"),
            row.get("tags_json"), row.get("press_release_url"),
            row.get("press_release_title"), row.get("n_documents") or 0,
        ),
    )
    case_id = _case_id_for_source_url(conn, row["source_url"])
    n_docs = 0
    if case_id and documents:
        for d in documents:
            # Documents arrive either as CaseDocument objects (in-process crawl)
            # or plain dicts. Handle both shapes.
            if isinstance(d, dict):
                label = d.get("document_label")
                pdf_url = d.get("pdf_url")
                size_bytes = d.get("pdf_size_bytes")
            else:
                label = d.document_label
                pdf_url = d.pdf_url
                size_bytes = d.pdf_size_bytes
            try:
                conn.execute(
                    """INSERT INTO ftc_case_documents (
                        case_id, document_label, pdf_url, pdf_size_bytes
                    ) VALUES (?,?,?,?)
                    ON CONFLICT(case_id, pdf_url) DO UPDATE SET
                        document_label = excluded.document_label,
                        pdf_size_bytes = excluded.pdf_size_bytes""",
                    (case_id, label, pdf_url, size_bytes),
                )
                n_docs += 1
            except sqlite3.IntegrityError as exc:
                # A NOT NULL / FK violation is a real bug we want to surface,
                # never a silent drop.
                log.warning(
                    "ftc_case_document_insert_failed",
                    case_id=case_id, pdf_url=pdf_url, error=str(exc),
                )
    return case_id or 0, n_docs


def _load_resume_state(conn: sqlite3.Connection) -> tuple[set[str], set[str]]:
    """Read (source_urls, slugs) already present in ftc_cases.

    These are the resume set: a listing hit whose source_url (or slug) is
    already here was fetched on a prior run, so the crawl skips it. Only
    HTML-family rows carry a real /cases-proceedings/ source_url + slug; pure
    CSV rows (source LIKE 'csv_%') are skipped here because their source_url is
    a press-release / synthetic key, never a listing-hit URL, so they cannot
    collide with a crawl hit.
    """
    source_urls: set[str] = set()
    slugs: set[str] = set()
    for r in conn.execute(
        "SELECT source_url, slug FROM ftc_cases "
        "WHERE source = 'html' OR source LIKE 'html+%'"
    ):
        if r[0]:
            source_urls.add(r[0])
        if r[1]:
            slugs.add(r[1])
    return source_urls, slugs


def _load_html_rows_from_db(conn: sqlite3.Connection) -> list[dict]:
    """Read back every HTML-family row for the final CSV merge.

    The merge needs the COMPLETE HTML set (it dedupes HTML<->CSV 1:1 on
    matter_number), and after an incremental/resumed crawl the authoritative
    complete set lives in the DB -- so we read it back rather than relying on
    whatever this process happened to fetch.
    """
    cols = [
        "source", "source_url", "slug", "matter_number", "matter_number_raw",
        "docket_number", "case_name", "defendants_long_title", "case_status",
        "enforcement_type", "federal_court", "bureau", "case_type",
        "filing_date", "filing_date_source", "fiscal_year", "industry",
        "tags_json", "press_release_url", "press_release_title", "n_documents",
    ]
    rows: list[dict] = []
    for r in conn.execute(
        f"SELECT {', '.join(cols)} FROM ftc_cases "
        "WHERE source = 'html' OR source LIKE 'html+%'"
    ):
        d = {c: r[i] for i, c in enumerate(cols)}
        # merge_all re-derives the HTML side; reset the source label to plain
        # 'html' so merge_one's "html+<csv_source>" relabel is correct even on a
        # resumed row that already merged once (idempotent re-merge).
        d["source"] = "html"
        rows.append(d)
    return rows


# FTC.gov occasionally serves a transient 503/502/504 (and rarely 429/403)
# under crawl load. These are TRANSIENT: the same URL succeeds shortly after.
# The base pipeline.http_client.fetch retry only covers connect/read/timeout
# errors, NOT HTTP status errors, so a 503 raises straight through. We wrap each
# detail fetch in a status-aware retry that backs off briefly and tries again,
# so a transient blip never drops a case. Only after exhausting all attempts is
# a URL handed to the re-queue pass -- and only after THAT fails is it logged as
# a hard drop with full accounting.
#
# CRITICAL hardening (the freeze fix): the backoff is SHORT and tightly capped.
# A 50-request sustained burst at 1 req/s returns 50/50 HTTP 200, so FTC is not
# meaningfully throttling -- a transient blip warrants seconds of backoff, never
# the multi-minute cooldown the prior crawl used (base 20s x6 capped 120s),
# which is what made a single hot moment look like a frozen process. Each fetch
# is also bounded by the http_client's 30s per-request timeout, so no single
# request can hang indefinitely.
_THROTTLE_STATUSES = (503, 502, 504, 429, 403)


async def _fetch_detail_resilient(
    client: httpx.AsyncClient,
    url: str,
    *,
    max_attempts: int = 5,
    base_cooldown: float = 3.0,
    max_cooldown: float = 20.0,
) -> httpx.Response | None:
    """Fetch one FTC detail page, retrying briefly through transient blips.

    Returns the Response on success, or None if every attempt hit a transient
    throttle / network error (the caller then re-queues the URL). A genuine 404
    (permanent) returns None immediately without burning the retry budget --
    distinguished by status code so we never confuse "FTC blipped" with "this
    slug does not exist". The per-attempt backoff is short and capped at
    ``max_cooldown`` so a bad moment costs seconds, never minutes -- the request
    can never freeze the crawl (the underlying fetch has a 30s hard timeout).
    """
    from pipeline.http_client import fetch as _fetch

    for attempt in range(max_attempts):
        try:
            return await _fetch(client, url, agency="FTC")
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in _THROTTLE_STATUSES:
                cooldown = min(base_cooldown * (attempt + 1), max_cooldown)
                log.warning(
                    "ftc_detail_throttled_retrying",
                    url=url, status=status, attempt=attempt, cooldown=cooldown,
                )
                await asyncio.sleep(cooldown)
                continue
            # A permanent client error (404 etc.) -- not a throttle, not a loss.
            log.warning("ftc_detail_permanent_status", url=url, status=status)
            return None
        except (httpx.HTTPError, OSError) as exc:
            cooldown = min(base_cooldown * (attempt + 1), max_cooldown)
            log.warning(
                "ftc_detail_neterror_retrying",
                url=url, error=str(exc), attempt=attempt, cooldown=cooldown,
            )
            await asyncio.sleep(cooldown)
            continue
    return None


async def scrape_html_cases(
    client: httpx.AsyncClient,
    conn: sqlite3.Connection,
    max_pages: int | None,
) -> int:
    """Walk the listing, fetch each unique case-detail page, parse + upsert it.

    Incremental + DB-resumable: the resume set (source_urls / slugs already in
    ftc_cases) is read first; any listing hit already present is skipped, and
    every newly parsed case is upserted into ftc_cases (with its documents) and
    committed immediately. A process kill mid-crawl therefore costs nothing -- a
    re-run resumes from the DB.

    Throttle-resilient: each detail fetch sleeps through FTC's 503/429/403
    cooldown bursts (`_fetch_detail_resilient`) instead of dropping the case.
    Any URL that still fails after its retry budget is collected and re-tried
    once more at a gentler pace in a final re-queue pass. Only a URL that fails
    BOTH passes is logged as a hard drop -- never a silent loss.

    Returns the number of cases newly fetched + written this run.
    """
    resume_urls, resume_slugs = _load_resume_state(conn)
    resumed = len(resume_urls)
    log.info("ftc_resume_state_loaded", existing_cases=resumed)

    discovered = 0
    newly_parsed = 0
    skipped_already = 0
    skipped_no_article = 0
    requeue_urls: list[str] = []

    def _store(detail) -> None:
        nonlocal newly_parsed
        row = detail.to_row()
        documents = [
            {
                "document_label": d.document_label,
                "pdf_url": d.pdf_url,
                "pdf_size_bytes": d.pdf_size_bytes,
            }
            for d in detail.documents
        ]
        _upsert_one_case(conn, row, documents)
        conn.commit()  # durable per case -- the resumability guarantee.
        resume_urls.add(detail.source_url)
        resume_slugs.add(detail.slug)
        newly_parsed += 1

    async for hit in iter_listings(client, max_page=max_pages):
        discovered += 1
        if hit.source_url in resume_urls or hit.slug in resume_slugs:
            skipped_already += 1
            continue
        r = await _fetch_detail_resilient(client, hit.source_url)
        if r is None:
            # Either a permanent 404 (logged inside) or exhausted the throttle
            # retry budget. Queue for the gentler second pass rather than drop.
            requeue_urls.append(hit.source_url)
            continue
        detail = parse_case_detail(r.text, source_url=hit.source_url)
        if not detail.has_case_article:
            skipped_no_article += 1
            continue
        _store(detail)
        if newly_parsed % 25 == 0:
            log.info(
                "ftc_progress",
                discovered=discovered, newly_parsed=newly_parsed,
                resumed=resumed, skipped_already=skipped_already,
                skipped_no_article=skipped_no_article,
                requeued=len(requeue_urls),
            )

    # Second pass: re-try every URL that did not succeed in the main crawl, at a
    # gentler spacing (the main crawl may have left FTC.gov hot). A URL already
    # captured (e.g. it succeeded on a later listing-page dedupe) is skipped.
    hard_drops: list[str] = []
    if requeue_urls:
        log.info("ftc_requeue_pass_start", n_urls=len(requeue_urls))
        for url in requeue_urls:
            if url in resume_urls:
                continue
            # The recovery pass uses a slightly larger retry budget but the same
            # short, capped backoff -- the http_client already spaces requests at
            # the FTC rate (1 req/s), so no extra inter-request sleep is needed.
            r = await _fetch_detail_resilient(client, url, max_attempts=7)
            if r is None:
                hard_drops.append(url)
                log.warning("ftc_detail_hard_drop", url=url)
                continue
            detail = parse_case_detail(r.text, source_url=url)
            if not detail.has_case_article:
                skipped_no_article += 1
                continue
            _store(detail)
        log.info(
            "ftc_requeue_pass_complete",
            attempted=len(requeue_urls), hard_drops=len(hard_drops),
        )

    if hard_drops:
        log.warning("ftc_hard_drops_summary", n=len(hard_drops), urls=hard_drops)

    log.info(
        "ftc_html_scrape_complete",
        discovered=discovered, newly_parsed=newly_parsed,
        resumed=resumed, total_in_db=len(resume_urls),
        skipped_already=skipped_already,
        skipped_no_article=skipped_no_article,
        hard_drops=len(hard_drops),
    )
    return newly_parsed


def write_rows(
    conn: sqlite3.Connection,
    rows: list[dict],
    documents_per_row: list[tuple[int, list]] | None = None,
) -> tuple[int, int]:
    """Upsert merged rows into ftc_cases and any associated documents.

    Keyed on source_url via ON CONFLICT...DO UPDATE so a row already written by
    the incremental crawl is updated in place (case_id + document children
    preserved) rather than deleted and re-inserted. Used for the final CSV
    merge.
    """
    docs_by_index: dict[int, list] = {}
    if documents_per_row:
        for idx, docs in documents_per_row:
            docs_by_index[idx] = docs

    inserted_cases = 0
    inserted_docs = 0
    for i, row in enumerate(rows):
        _, n_docs = _upsert_one_case(conn, row, docs_by_index.get(i))
        inserted_cases += 1
        inserted_docs += n_docs
    conn.commit()
    return inserted_cases, inserted_docs


async def main_async(args: argparse.Namespace) -> int:
    db_path = args.db
    conn = get_connection(db_path) if str(db_path) == str(DB_PATH) else sqlite3.connect(str(db_path))
    if str(db_path) != str(DB_PATH):
        conn.execute("PRAGMA busy_timeout = 30000")
    # Ensure the schema tables exist (idempotent CREATE TABLE IF NOT EXISTS).
    schema_path = Path(__file__).resolve().parents[2] / "02build" / "schema.sql"
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    conn.commit()

    async with make_client(agency="FTC") as client:
        # For a full run, max_page is left None: the listing enumerator
        # (iter_listings) self-terminates on the consecutive-empty-page streak,
        # so a separate discover_pagination_max pre-walk would just crawl the
        # whole listing a SECOND time for no benefit. --max-pages still caps the
        # walk for dry runs.
        max_page = args.max_pages  # None on a full run.
        log.info("ftc_started", max_page=max_page, db=str(db_path))

        # Phase 1: incremental, resumable HTML crawl. Each case lands in the DB
        # the instant it is fetched, so a kill mid-crawl loses nothing.
        newly_parsed = await scrape_html_cases(client, conn, max_pages=max_page)

        # Phase 2: the 3 data.gov enforcement CSVs.
        csv_recs_by_source = await fetch_all_csvs(client)
        csv_rows: list[dict] = []
        for label, recs in csv_recs_by_source.items():
            kept = 0
            dropped = 0
            for rec in recs:
                # Every record now carries a stable source_url (real hyperlink
                # or a synthetic ftc-csv:// key minted in parse_csv). An empty
                # source_url here would mean a record with neither a link nor a
                # matter number, which parse_csv already drops + logs. Guard +
                # log rather than silently skip, so any future regression is
                # visible.
                if not rec.source_url:
                    log.warning(
                        "ftc_csv_row_missing_source_url",
                        source=label, matter=rec.matter_number, name=rec.case_name,
                    )
                    dropped += 1
                    continue
                csv_rows.append(rec.to_row())
                kept += 1
            log.info(
                "ftc_csv_loaded", source=label, rows_kept=kept, rows_dropped=dropped,
            )

    # Phase 3: merge the COMPLETE HTML set (read back from the DB) with the CSV
    # rows and upsert the result. HTML rows that gained CSV fields update in
    # place on their source_url; pure-CSV rows insert as their own rows.
    html_rows = _load_html_rows_from_db(conn)
    merged_rows = merge_all(html_rows, csv_rows)
    n_cases, n_docs = write_rows(conn, merged_rows)
    log.info(
        "ftc_complete",
        html_rows=len(html_rows), csv_rows=len(csv_rows),
        merged_rows=len(merged_rows), newly_parsed_this_run=newly_parsed,
        cases_upserted=n_cases, db=str(db_path),
    )

    cur = conn.execute(
        """
        SELECT COUNT(*) AS n,
               COUNT(filing_date) AS n_with_date,
               COUNT(matter_number) AS n_with_matter,
               SUM(CASE WHEN source='html' THEN 1 ELSE 0 END) AS n_html_only,
               SUM(CASE WHEN source LIKE 'csv_%' THEN 1 ELSE 0 END) AS n_csv_only,
               SUM(CASE WHEN source LIKE 'html+%' THEN 1 ELSE 0 END) AS n_merged,
               MIN(fiscal_year) AS min_fy,
               MAX(fiscal_year) AS max_fy
        FROM ftc_cases
        """
    )
    row = cur.fetchone()
    print(
        json.dumps(
            {
                "total_cases": row[0],
                "with_filing_date": row[1],
                "with_matter_number": row[2],
                "html_only": row[3],
                "csv_only": row[4],
                "merged": row[5],
                "fiscal_year_range": [row[6], row[7]],
                "db_path": str(db_path),
            },
            indent=2,
        )
    )
    conn.close()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="FTC orchestrator")
    parser.add_argument(
        "--db", default=str(DB_PATH),
        help=f"Output SQLite database (default {DB_PATH})",
    )
    parser.add_argument(
        "--max-pages", type=int, default=None,
        help="Cap listing pagination (for dry runs). Default: auto-discover.",
    )
    args = parser.parse_args()
    return asyncio.run(main_async(args))


if __name__ == "__main__":
    sys.exit(main())
