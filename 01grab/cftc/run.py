"""CFTC orchestrator -- wires discover -> download -> extract -> parse -> load.

This is the canonical entry point. Idempotent (re-runs are safe; existing
PDFs are dedup'd by SHA-256 and existing DB rows are upserted by source_id).

Run:
    uv run python 01grab/cftc/run.py           # full pipeline
    uv run python 01grab/cftc/run.py --dry-run # discover + download only
    uv run python 01grab/cftc/run.py --force   # ignore OCR sidecar cache
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

# Script-form bootstrap. The package directory `01grab` leads with a digit, so
# `python -m 01grab.cftc.run` is rejected by the Python parser; runner.sh and
# the documented entry point invoke this file by path (`python 01grab/cftc/run.py`).
# Path invocation gives the module no parent package, which breaks the relative
# imports below. When that happens, put the repo root on sys.path and bind this
# module into its real package so the relative imports resolve unchanged.
if __package__ in (None, ""):
    import sys

    _repo_root = Path(__file__).resolve().parents[2]
    if str(_repo_root) not in sys.path:
        sys.path.insert(0, str(_repo_root))
    __package__ = "01grab.cftc"
    import importlib

    importlib.import_module(__package__)

from pipeline.db import (
    finish_pipeline_run,
    get_connection,
    record_pipeline_run,
)
from pipeline.logging_config import get_logger

from .discover import discover_cftc_documents
from .download import CFTC_PDF_DIR, download_all
from .extract import extract_pdf
from .parse import ParsedOrder, parse_cftc_document

log = get_logger(__name__)

AGENCY = "CFTC"


def _upsert_cftc_order(
    conn,
    entry: dict,
    extracted: dict,
    parsed: ParsedOrder,
    needs_review: int,
) -> None:
    """Insert-or-replace one cftc_orders row + its cftc_claimants rows.

    cftc_orders uses source_id as the PRIMARY KEY; we delete-then-insert
    the dependent cftc_claimants rows for clean idempotency on re-run.
    """
    conn.execute(
        """INSERT OR REPLACE INTO cftc_orders (
            source_id, source_url, pdf_url, pdf_path, pdf_sha256,
            order_date, fiscal_year, doc_type,
            determination_number, results_from_json, total_claimant_count_in_doc,
            sanctions_collected, sanctions_redacted,
            covered_action_reference, panel_members_csv,
            raw_text, page_count, extraction_method, redaction_count,
            needs_review
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            entry["source_id"],
            entry["source_url"],
            entry["pdf_url"],
            entry["pdf_path"],
            entry["pdf_sha256"],
            entry["document_date"],
            entry["fiscal_year"],
            entry["doc_type"],
            parsed.determination_number,
            entry["json_results"],
            parsed.total_claimant_count_in_doc,
            parsed.sanctions_collected,
            parsed.sanctions_redacted,
            parsed.covered_action_reference,
            parsed.panel_members_csv,
            extracted["raw_text"],
            extracted["page_count"],
            extracted["extraction_method"],
            extracted["redaction_count"],
            needs_review,
        ),
    )

    # Drop and re-insert claimants for clean idempotency. UNIQUE
    # (order_source_id, claimant_label) makes a per-row OR REPLACE viable,
    # but a delete-then-insert is simpler and avoids leaving stale rows
    # when the parser produces fewer labels on a re-run.
    conn.execute(
        "DELETE FROM cftc_claimants WHERE order_source_id = ?",
        (entry["source_id"],),
    )
    for cl in parsed.claimants:
        conn.execute(
            """INSERT INTO cftc_claimants (
                order_source_id, claimant_label, claimant_number,
                outcome, award_pct_low, award_pct_high, award_pct_redacted,
                award_dollar, award_dollar_redacted,
                denial_reason,
                factor_significance, factor_assistance,
                factor_law_enforcement, factor_culpability,
                raw_section_start_char, raw_section_end_char
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entry["source_id"],
                cl.claimant_label,
                cl.claimant_number,
                cl.outcome,
                cl.award_pct_low,
                cl.award_pct_high,
                cl.award_pct_redacted,
                cl.award_dollar,
                cl.award_dollar_redacted,
                cl.denial_reason,
                cl.factor_significance,
                cl.factor_assistance,
                cl.factor_law_enforcement,
                cl.factor_culpability,
                cl.raw_section_start_char,
                cl.raw_section_end_char,
            ),
        )
    conn.commit()


def _clear_redactions(conn, source_id: str) -> None:
    """Delete existing CFTC redactions for source_id (idempotent re-insert)."""
    conn.execute(
        "DELETE FROM redactions WHERE agency = 'CFTC' AND source_id = ?",
        (source_id,),
    )
    conn.commit()


def run_pipeline(dry_run: bool = False, force: bool = False) -> dict:
    """Discover -> download -> extract -> parse -> upsert into wb.db."""
    t0 = time.time()
    conn = get_connection()
    run_id = record_pipeline_run(conn, AGENCY, "discover")

    try:
        manifest = discover_cftc_documents()

        with_paths = asyncio.run(download_all(manifest, CFTC_PDF_DIR))

        finish_pipeline_run(
            conn, run_id, "completed",
            processed=sum(1 for r in with_paths if r["download_ok"]),
            failed=sum(1 for r in with_paths if not r["download_ok"]),
        )

        if dry_run:
            log.info("cftc_dry_run_complete", entries=len(with_paths))
            return {
                "manifest_size": len(manifest),
                "downloaded_ok": sum(1 for r in with_paths if r["download_ok"]),
                "elapsed_sec": round(time.time() - t0, 1),
            }

        extract_run = record_pipeline_run(conn, AGENCY, "extract")
        processed = 0
        failed = 0
        diagnostics: list[dict] = []

        for entry in with_paths:
            if not entry["download_ok"]:
                failed += 1
                continue

            try:
                extracted = extract_pdf(Path(entry["pdf_path"]), force=force)
            except Exception as exc:
                log.error(
                    "cftc_extract_error",
                    source_id=entry["source_id"],
                    error_type=type(exc).__name__,
                    error=str(exc)[:300],
                )
                failed += 1
                continue

            parsed = parse_cftc_document(
                source_id=entry["source_id"],
                raw_text=extracted["raw_text"],
                outcome=entry["outcome"],
                json_results=entry["json_results"],
            )

            # needs_review heuristic: missing det_num on a non-Class-C doc,
            # OR per-page OCR failures, OR no claimant rows produced.
            is_class_c = entry["source_id"].lower().startswith(
                ("final order", "final orders", "12-31-18 order", "order 2023")
            )
            needs_review = 0
            if not parsed.determination_number and not is_class_c:
                needs_review = 1
            if extracted.get("failed_ocr_pages"):
                needs_review = 1
            if not parsed.claimants:
                needs_review = 1

            _upsert_cftc_order(conn, entry, extracted, parsed, needs_review)
            _clear_redactions(conn, entry["source_id"])
            # The new schema's `redactions` table is source_id-keyed (no
            # document_id FK), so we insert the redaction dicts directly
            # rather than going through pipeline.db.bulk_insert_redactions
            # (which is shaped around the old document_id PK convention).
            #
            # extract_pdf derives each redaction's source_id from the on-disk
            # filename stem (space->underscore sanitized by normalize_filename),
            # but cftc_orders.source_id is the URL-decoded stem (spaces intact).
            # Stamp the canonical order source_id onto every redaction so the
            # documented join (redactions.agency='CFTC' AND
            # redactions.source_id = cftc_orders.source_id) resolves.
            for r in extracted["redactions"]:
                r["source_id"] = entry["source_id"]
                cols = list(r.keys())
                placeholders = ", ".join("?" for _ in cols)
                conn.execute(
                    f"INSERT INTO redactions ({', '.join(cols)}) VALUES ({placeholders})",
                    [r[c] for c in cols],
                )
            conn.commit()

            processed += 1
            diagnostics.append({
                "source_id": entry["source_id"],
                "det_num": parsed.determination_number,
                "results_from_json": entry["json_results"],
                "claimant_rows": len(parsed.claimants),
                "method": extracted["extraction_method"],
                "needs_review": needs_review,
            })

        finish_pipeline_run(conn, extract_run, "completed", processed=processed, failed=failed)
        elapsed = round(time.time() - t0, 1)
        log.info("cftc_pipeline_complete", processed=processed, failed=failed, elapsed_sec=elapsed)
        return {
            "manifest_size": len(manifest),
            "processed": processed,
            "failed": failed,
            "elapsed_sec": elapsed,
            "diagnostics_head": diagnostics[:10],
        }
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="CFTC pipeline runner")
    parser.add_argument("--dry-run", action="store_true",
                        help="Discover + download only (no extract / DB write)")
    parser.add_argument("--force", action="store_true",
                        help="Ignore OCR sidecar cache (re-OCR every triggered page)")
    args = parser.parse_args()
    result = run_pipeline(dry_run=args.dry_run, force=args.force)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
