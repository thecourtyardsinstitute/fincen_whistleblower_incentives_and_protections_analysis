"""Load parsed SEC orders into wb.db (sec_orders + sec_claimants).

Consumes the per-PDF records produced by parse_order/_serialize_order (the
same dict shape run.py emits) and writes:
    sec_orders        one row per PDF (PK = source_id)
    sec_claimants     one row per claimant unit (joint unit = one row)

Idempotent: INSERT OR REPLACE on sec_orders, DELETE+INSERT on sec_claimants
(matching the CFTC pattern at 01grab/cftc/run.py).

needs_review is computed from what the pipeline already surfaced (no new
business logic): an OCR page that failed, any parse warning, an unclassified
claimant outcome, or a doc that produced no claimants. These are the
documented "surface the reason" cases from extract.py / parse.py — never a
silent drop.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pipeline.logging_config import get_logger
from pipeline.text_utils import sha256_file

log = get_logger(__name__)


def _order_review_notes(rec: dict) -> tuple[int, str | None]:
    extraction_warnings = rec.get("extraction_warnings") or []
    parse_warnings = rec.get("parse_warnings") or []
    claimants = rec.get("claimants", [])
    unclassified = [c for c in claimants if c.get("outcome") is None]
    notes: list[str] = []
    if extraction_warnings:
        notes.append(f"extraction_warnings:{len(extraction_warnings)}")
    if parse_warnings:
        notes.append(f"parse_warnings:{len(parse_warnings)}")
    if unclassified:
        notes.append(f"unclassified_outcome:{len(unclassified)}")
    if not claimants:
        notes.append("no_claimants")
    return (1 if notes else 0), (";".join(notes) or None)


def load_record(conn: sqlite3.Connection, rec: dict, sha_cache: dict[str, str]) -> int:
    """Insert one parsed-order record. Returns claimant rows inserted."""
    source_id = rec["source_id"]
    pdf_path_str = rec.get("pdf_path") or ""
    pdf_sha = ""
    if pdf_path_str:
        if pdf_path_str in sha_cache:
            pdf_sha = sha_cache[pdf_path_str]
        else:
            p = Path(pdf_path_str)
            if p.exists():
                pdf_sha = sha256_file(p)
                sha_cache[pdf_path_str] = pdf_sha

    extraction_warnings = rec.get("extraction_warnings") or []
    order_needs_review, order_notes = _order_review_notes(rec)

    conn.execute(
        """INSERT OR REPLACE INTO sec_orders (
            source_id, release_number, file_number, reference_number,
            total_claimant_count_in_doc, awarded_claimant_count,
            denied_claimant_count, joint_claimant_unit,
            aggregate_award_pct_low, aggregate_award_pct_high,
            aggregate_award_pct_redacted,
            aggregate_award_dollar, aggregate_award_dollar_redacted,
            has_related_action, covered_action_count,
            needs_review
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            source_id,
            rec.get("release_number"),
            rec.get("file_number"),
            rec.get("reference_number"),
            rec.get("total_claimant_count_in_doc"),
            rec.get("awarded_claimant_count"),
            rec.get("denied_claimant_count"),
            1 if rec.get("joint_claimant_unit") else 0,
            rec.get("aggregate_award_pct_low"),
            rec.get("aggregate_award_pct_high"),
            1 if rec.get("aggregate_award_pct_redacted") else 0,
            rec.get("aggregate_award_dollar"),
            1 if rec.get("aggregate_award_dollar_redacted") else 0,
            1 if rec.get("has_related_action") else 0,
            rec.get("covered_action_count"),
            order_needs_review,
        ),
    )

    conn.execute("DELETE FROM sec_claimants WHERE source_id = ?", (source_id,))

    n_claimants = 0
    for c in rec.get("claimants", []):
        c_notes: list[str] = []
        if c.get("outcome") is None:
            c_notes.append("unclassified_outcome")
        if extraction_warnings:
            c_notes.append(f"extraction_warnings:{len(extraction_warnings)}")
        c_needs_review = 1 if c_notes else 0
        c_review_notes = ";".join(c_notes) or None
        conn.execute(
            """INSERT INTO sec_claimants (
                source_id, source_url, pdf_url, pdf_path, pdf_sha256,
                document_date, fiscal_year, doc_type,
                claimant_label, claimant_number,
                is_joint_unit, joint_member_count,
                outcome, award_pct_low, award_pct_high,
                award_pct_redacted, award_dollar,
                award_dollar_redacted, award_dollar_basis,
                denial_category, denial_reason_text,
                factor_section_text,
                factor_significance_present, factor_assistance_present,
                factor_law_enforcement_present, factor_internal_compliance_present,
                factor_culpability_present, factor_delay_present,
                factor_interference_present,
                page_count, extraction_method,
                raw_section_start_char, raw_section_end_char,
                needs_review, review_notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                      ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                source_id,
                rec.get("pdf_url"),
                rec.get("pdf_url"),
                pdf_path_str,
                pdf_sha,
                rec.get("order_date"),
                rec.get("fiscal_year"),
                rec.get("doc_type_sec"),
                c.get("claimant_label"),
                c.get("claimant_number"),
                1 if c.get("is_joint_unit") else 0,
                c.get("joint_member_count"),
                c.get("outcome"),
                c.get("award_pct_low"),
                c.get("award_pct_high"),
                1 if c.get("award_pct_redacted") else 0,
                c.get("award_dollar"),
                1 if c.get("award_dollar_redacted") else 0,
                c.get("award_dollar_basis"),
                c.get("denial_category"),
                c.get("denial_reason_text"),
                c.get("factor_section_text"),
                1 if c.get("factor_significance_present") else 0,
                1 if c.get("factor_assistance_present") else 0,
                1 if c.get("factor_law_enforcement_present") else 0,
                1 if c.get("factor_internal_compliance_present") else 0,
                1 if c.get("factor_culpability_present") else 0,
                1 if c.get("factor_delay_present") else 0,
                1 if c.get("factor_interference_present") else 0,
                rec.get("page_count"),
                rec.get("extraction_method"),
                c.get("raw_section_start_char"),
                c.get("raw_section_end_char"),
                c_needs_review,
                c_review_notes,
            ),
        )
        n_claimants += 1
    return n_claimants
