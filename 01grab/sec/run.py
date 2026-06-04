"""SEC end-to-end runner: discover -> download -> extract -> parse.

Run with:
    uv run python -m 01grab.sec.run                  # full corpus
    uv run python -m 01grab.sec.run --limit 10       # dry-run on 10 docs
    uv run python -m 01grab.sec.run --download       # download missing PDFs first
    uv run python -m 01grab.sec.run --force          # re-process all (incl. cached)

Outputs a JSONL manifest of parsed orders to stdout (one per PDF) plus a
summary table to stderr.

The leading-zero package name `01grab` makes `python -m 01grab.sec.run`
fail at the Python parser level. Use the script form instead:

    uv run python 01grab/sec/run.py [options]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

# Script-form bootstrap. The package directory `01grab` leads with a digit, so
# `python -m 01grab.sec.run` is rejected by the Python parser; runner.sh and
# the documented entry point invoke this file by path (`python 01grab/sec/run.py`).
# Path invocation gives the module no parent package, which breaks the relative
# imports below. When that happens, put the repo root on sys.path and bind this
# module into its real package so the relative imports resolve unchanged.
if __package__ in (None, ""):
    _repo_root = Path(__file__).resolve().parents[2]
    if str(_repo_root) not in sys.path:
        sys.path.insert(0, str(_repo_root))
    __package__ = "01grab.sec"
    import importlib

    importlib.import_module(__package__)

from pipeline.db import finish_pipeline_run, get_connection, record_pipeline_run
from pipeline.logging_config import get_logger

from .discover import discover
from .download import SEC_PDF_DIR, download_manifest, find_existing
from .extract import extract
from .load import load_record
from .parse import map_doc_type_to_documents_doc_type, parse_order

log = get_logger(__name__)
AGENCY = "SEC"


def _serialize_order(po, er, row, pdf_path: Path | None) -> dict:
    if row.doc_type is None:
        raise ValueError(
            f"discover() left doc_type=None for {row.source_id}; "
            "this means the listing label was not recognised. "
            "Either add the label to LABEL_MAP in discover.py or remove the row."
        )
    return {
        "source_id": row.source_id,
        "pdf_url": row.pdf_url,
        "pdf_path": str(pdf_path) if pdf_path else None,
        "doc_type_sec": row.doc_type,
        "doc_type": map_doc_type_to_documents_doc_type(row.doc_type),
        "single_or_aggregate": row.single_or_aggregate,
        "order_date": row.order_date.isoformat() if row.order_date else None,
        "fiscal_year": row.fiscal_year,
        "release_number": po.release_number,
        "file_number": po.file_number,
        "reference_number": po.reference_number,
        "total_claimant_count_in_doc": po.total_claimant_count_in_doc,
        "awarded_claimant_count": po.awarded_claimant_count,
        "denied_claimant_count": po.denied_claimant_count,
        "joint_claimant_unit": po.joint_claimant_unit,
        "aggregate_award_pct_low": po.aggregate_award_pct_low,
        "aggregate_award_pct_high": po.aggregate_award_pct_high,
        "aggregate_award_pct_redacted": po.aggregate_award_pct_redacted,
        "aggregate_award_dollar": po.aggregate_award_dollar,
        "aggregate_award_dollar_redacted": po.aggregate_award_dollar_redacted,
        "has_related_action": po.has_related_action,
        "covered_action_count": po.covered_action_count,
        "page_count": er.page_count if er else None,
        "extraction_method": er.extraction_method if er else None,
        "claimants": [
            {
                "claimant_label": c.claimant_label,
                "claimant_number": c.claimant_number,
                "is_joint_unit": c.is_joint_unit,
                "joint_member_count": c.joint_member_count,
                "outcome": c.outcome,
                "award_pct_low": c.award_pct_low,
                "award_pct_high": c.award_pct_high,
                "award_pct_redacted": c.award_pct_redacted,
                "award_dollar": c.award_dollar,
                "award_dollar_redacted": c.award_dollar_redacted,
                "award_dollar_basis": c.award_dollar_basis,
                "denial_category": c.denial_category,
                "denial_reason_text": c.denial_reason_text,
                "factor_section_text": c.factor_section_text,
                "factor_significance_present": c.factor_significance_present,
                "factor_assistance_present": c.factor_assistance_present,
                "factor_law_enforcement_present": c.factor_law_enforcement_present,
                "factor_internal_compliance_present": c.factor_internal_compliance_present,
                "factor_culpability_present": c.factor_culpability_present,
                "factor_delay_present": c.factor_delay_present,
                "factor_interference_present": c.factor_interference_present,
            }
            for c in po.claimants
        ],
        "parse_warnings": po.warnings,
        "listing_warnings": row.warnings,
        "extraction_warnings": er.warnings if er else [],
    }


async def run(
    limit: int | None = None,
    download: bool = False,
    allow_ocr: bool = True,
    out_jsonl: Path | None = None,
    load: bool = True,
    force: bool = False,  # noqa: ARG001 -- accepted for future per-row cache invalidation
) -> int:
    """Discover -> optional download -> extract -> parse -> load + emit JSONL.

    With load=True (default) each parsed PDF is written to wb.db
    (sec_orders + sec_claimants) as it is processed; the DB is committed
    every 50 docs and once at the end so a mid-run interruption leaves a
    consistent, partially-loaded DB rather than nothing. The JSONL (if
    --out is given) is an audit artifact emitted alongside the load.

    Returns process exit code (0 ok, 1 on errors).
    """
    print("Discovering listing...", file=sys.stderr)
    rows = discover()
    print(f"  -> {len(rows)} unique PDF URLs", file=sys.stderr)

    if limit is not None:
        rows = rows[:limit]
        print(f"  -> limited to {len(rows)}", file=sys.stderr)

    if download:
        print("Downloading missing PDFs...", file=sys.stderr)
        results = await download_manifest(rows)
        ok = sum(1 for r in results if r.success)
        skipped = sum(1 for r in results if r.skipped)
        failed = sum(1 for r in results if not r.success)
        print(f"  -> {ok} ok ({skipped} skipped), {failed} failed", file=sys.stderr)

    print("Extracting, parsing, loading...", file=sys.stderr)
    t0 = time.time()
    ok_count = 0
    err_count = 0
    ocr_count = 0
    claimants_loaded = 0
    errors_log: list[str] = []
    sha_cache: dict[str, str] = {}

    conn = get_connection() if load else None
    run_id = record_pipeline_run(conn, AGENCY, "extract") if conn else None

    out_f = open(out_jsonl, "w") if out_jsonl else sys.stdout
    try:
        for i, row in enumerate(rows):
            if row.doc_type is None:
                # NEVER a silent drop: surface the unknown label loudly.
                err_count += 1
                msg = f"{row.source_id}: unknown_listing_label warnings={row.warnings}"
                errors_log.append(msg)
                log.error("sec_unknown_listing_label", source_id=row.source_id,
                           warnings=row.warnings)
                rec = {
                    "source_id": row.source_id, "pdf_url": row.pdf_url,
                    "error": "unknown_listing_label", "warnings": row.warnings,
                }
                out_f.write(json.dumps(rec) + "\n")
                continue
            path = find_existing(row.pdf_filename or "", SEC_PDF_DIR)
            if path is None:
                err_count += 1
                msg = f"{row.source_id}: pdf_missing_on_disk url={row.pdf_url}"
                errors_log.append(msg)
                log.error("sec_pdf_missing_on_disk", source_id=row.source_id,
                           url=row.pdf_url)
                rec = {
                    "source_id": row.source_id, "pdf_url": row.pdf_url,
                    "error": "pdf_missing_on_disk",
                }
                out_f.write(json.dumps(rec) + "\n")
                continue
            try:
                er = extract(path, allow_ocr=allow_ocr)
                if "easyocr" in er.extraction_method:
                    ocr_count += 1
                po = parse_order(
                    er.raw_text, er.cover_page_text,
                    row.doc_type,
                    listing_aggregate=(
                        row.single_or_aggregate == "aggregate"
                        or row.doc_type == "mixed"
                    ),
                )
                rec = _serialize_order(po, er, row, path)
                out_f.write(json.dumps(rec, default=str) + "\n")
                if conn is not None:
                    claimants_loaded += load_record(conn, rec, sha_cache)
                ok_count += 1
            except Exception as e:
                # Structured failure record so downstream can refuse to consume.
                err_count += 1
                msg = f"{row.source_id}: {type(e).__name__}: {e}"
                errors_log.append(msg)
                log.error("sec_doc_failed", source_id=row.source_id,
                           error=str(e), error_type=type(e).__name__)
                rec = {
                    "source_id": row.source_id, "pdf_url": row.pdf_url,
                    "error": str(e), "error_type": type(e).__name__,
                    "_failed": True,
                }
                out_f.write(json.dumps(rec) + "\n")
            if (i + 1) % 50 == 0:
                if conn is not None:
                    conn.commit()
                elapsed = time.time() - t0
                rate = (i + 1) / elapsed if elapsed > 0 else 0
                print(
                    f"  -> processed {i+1}/{len(rows)} "
                    f"({rate:.2f}/s, OCR={ocr_count}, loaded_claimants="
                    f"{claimants_loaded}, err={err_count})",
                    file=sys.stderr, flush=True,
                )
    finally:
        if conn is not None:
            conn.commit()
        if out_jsonl:
            out_f.close()
        if conn is not None:
            finish_pipeline_run(
                conn, run_id,
                status="completed" if err_count == 0 else "completed_with_errors",
                processed=ok_count, skipped=0, failed=err_count,
                errors=errors_log[:200],
            )
            conn.close()

    elapsed = time.time() - t0
    rate = ((ok_count + err_count) / elapsed) if elapsed > 0 else 0
    print(
        f"\nDone: {ok_count} ok, {err_count} err, {ocr_count} OCR'd, "
        f"{claimants_loaded} claimant rows loaded "
        f"in {elapsed:.1f}s ({rate:.2f}/s)",
        file=sys.stderr,
    )
    return 0 if err_count == 0 else 1


def main() -> int:
    p = argparse.ArgumentParser(description="SEC pipeline runner")
    p.add_argument("--limit", type=int, default=None, help="Process at most N docs")
    p.add_argument("--download", action="store_true", help="Download missing PDFs")
    p.add_argument("--no-ocr", action="store_true", help="Skip OCR fallback")
    p.add_argument("--out", type=Path, default=None, help="Write JSONL audit artifact here (in addition to the DB load)")
    p.add_argument("--no-load", action="store_true", help="Emit JSONL only; do not write to wb.db")
    p.add_argument(
        "--force", action="store_true",
        help="Re-process even cached rows (e.g. to re-trigger OCR after fixing extractor).",
    )
    args = p.parse_args()

    return asyncio.run(run(
        limit=args.limit,
        download=args.download,
        allow_ocr=not args.no_ocr,
        out_jsonl=args.out,
        load=not args.no_load,
        force=args.force,
    ))


if __name__ == "__main__":
    sys.exit(main())
