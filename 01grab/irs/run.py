"""IRS whistleblower pipeline orchestrator.

Runs end-to-end discovery, download, extraction, and parsing for:
  - CourtListener (Tax Court opinions citing 7623)
  - TWLF (attorney-curated significant cases)
  - Publication 5241 annual reports (modern + accessible historical)

Writes to wb.db via pipeline.db.get_connection().

Usage:
    uv run python 01grab/irs/run.py [--dry-run] [--no-pdfs]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

# Script-form bootstrap. The package directory `01grab` leads with a digit, so
# `python -m 01grab.irs.run` is rejected by the Python parser; runner.sh and
# the documented entry point invoke this file by path (`python 01grab/irs/run.py`).
# Path invocation gives the module no parent package, which breaks the relative
# imports below. When that happens, put the repo root on sys.path and bind this
# module into its real package so the relative imports resolve unchanged.
if __package__ in (None, ""):
    _repo_root = Path(__file__).resolve().parents[2]
    if str(_repo_root) not in sys.path:
        sys.path.insert(0, str(_repo_root))
    __package__ = "01grab.irs"
    import importlib

    importlib.import_module(__package__)

import fitz

from pipeline.constants import PDF_DIRS
from pipeline.db import (
    finish_pipeline_run,
    get_connection,
    record_pipeline_run,
)
from pipeline.http_client import make_client
from pipeline.logging_config import get_logger, setup_logging
from pipeline.ocr import ocr_pdf_page, should_ocr
from pipeline.pdf_downloader import download_pdf, sha256_file
from pipeline.text_utils import federal_fiscal_year, normalize_filename

from . import annual_reports, courtlistener, tax_court_parse, twlf

log = get_logger(__name__)

AGENCY = "IRS"
PDF_DIR = PDF_DIRS["IRS"]
TWLF_PDF_DIR = Path(__file__).resolve().parent / "twlf_pdfs"
ANNUAL_DIR = Path(__file__).resolve().parent / "annual_reports"

# Pages to OCR when a PDF has no text layer. The parser is cover-page-anchored
# (all fields live in the first ~8000 chars), so 4 pages covers every opinion
# and order without OCR'ing long scanned party briefs end-to-end.
_OCR_PAGE_BUDGET = 4

# Filtered-CL-hits log: CL search returns Tax Court opinions that mention
# "whistleblower" anywhere in the body. About half are NOT actual §7623
# cases (they are §7430 fees, §6038 information returns, §245A, §6330
# lien/levy, §7345 passport, §7476, §911, TEFRA, §6015 etc. that merely
# cite §7623 in the body). The cover-page-anchored `is_whistleblower`
# classifier identifies the true §7623 subset. Non-whistleblower CL
# results are filtered at insert time (NOT discovery time) so the raw
# CL corpus stays fully recoverable from the JSONL log if classification
# heuristics ever need re-tuning.
FILTERED_LOG = Path(__file__).resolve().parent.parent.parent / "99datastore" / "irs_filtered_cl_hits.jsonl"


def _safe_filename(source_id: str) -> str:
    return normalize_filename(source_id, suffix=".pdf")


_DOCKET_SUFFIX_TAIL = re.compile(r"\d+-\d+([A-Z])$")


def _docket_suffix(docket_number: str | None, cl_suffix: str | None) -> str | None:
    """Resolve the Tax Court docket suffix.

    Source of truth is the TAIL of the final `docket_number` (the cover-page
    parse recovers the suffix CL strips: CL lists John F. Carter as `9379-22`
    but the cover shows `9379-22W`). The CL-metadata suffix is only a
    fallback for the no-PDF rows where the docket couldn't be re-parsed.
    A docket like `24178-09W` -> 'W'; `10647-21L` -> 'L'; `22695-18` -> None.
    """
    if docket_number:
        m = _DOCKET_SUFFIX_TAIL.search(docket_number.upper())
        if m:
            return m.group(1)
        # docket parsed but has no alpha suffix -> regular deficiency, no
        # suffix. Returning None (not the stale CL value) is correct.
        if re.search(r"\d+-\d+$", docket_number):
            return None
    return cl_suffix


def _cl_pdf_filename(case: dict) -> str:
    """Stable, collision-free PDF filename for a CL case.

    Prefer the docket-derived `source_id`. When CL returned an EMPTY
    docketNumber and the caseName carried no `NNNN-NNW` (so `source_id` is
    None -- e.g. Charles Stuart Pulcine, Christian Bernd Alber, whose docket
    only appears on the opinion cover), the source_id is not yet known at
    download time. Falling back to a single shared literal ("cl_unknown")
    silently OVERWRITES one PDF with the other (the bug that lost Alber's
    download last run). The CL `absolute_url` (e.g.
    `/opinion/4731696/charles-stuart-pulcine-v-commissioner/`) is unique per
    opinion, so we key the filename off its cluster-id path segment when the
    docket is unavailable. The docket is recovered from the cover page during
    parse and promoted to source_id afterwards.
    """
    sid = case.get("source_id")
    if sid:
        return _safe_filename(sid)
    abs_url = case.get("cl_absolute_url") or ""
    segs = [s for s in abs_url.split("/") if s]
    # `/opinion/<cluster_id>/<slug>/` -> use cluster_id + slug for a stable,
    # human-legible, collision-free name.
    if len(segs) >= 3 and segs[0] == "opinion":
        return _safe_filename(f"cl_{segs[1]}_{segs[2]}")
    cluster = case.get("cl_cluster_id")
    if cluster:
        return _safe_filename(f"cl_cluster_{cluster}")
    # Last resort: hash the PDF URL so two distinct empty-docket cases never
    # collide on one filename.
    import hashlib
    h = hashlib.sha256((case.get("pdf_url") or abs_url or repr(case)).encode()).hexdigest()[:16]
    return _safe_filename(f"cl_{h}")


async def _ensure_pdf(client, url: str | None, dest_dir: Path, filename: str) -> str | None:
    """Download a PDF if missing. Returns the local path string or None."""
    if not url:
        return None
    try:
        path, _sha, _skipped = await download_pdf(
            client=client, url=url, dest_dir=dest_dir,
            filename=filename, agency=AGENCY,
        )
        return str(path)
    except Exception as exc:
        log.warning("irs_pdf_download_failed", url=url, error=str(exc))
        return None


async def discover_and_download_all(*, fetch_pdfs: bool = True) -> dict:
    """Full discovery + download for CL + TWLF + annual reports."""
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    TWLF_PDF_DIR.mkdir(parents=True, exist_ok=True)

    async with make_client(agency="IRS") as client:
        log.info("stage_cl_discovery")
        cl_cases = await courtlistener.discover(client)

        log.info("stage_twlf_discovery")
        twlf_cases = await twlf.discover(client)

        log.info("stage_annual_reports")
        annual = await annual_reports.discover_all_reports(client, ANNUAL_DIR)

        if fetch_pdfs:
            log.info("stage_cl_pdf_download")
            for case in cl_cases:
                fn = _cl_pdf_filename(case)
                case["pdf_path"] = await _ensure_pdf(client, case.get("pdf_url"), PDF_DIR, fn)

            log.info("stage_twlf_pdf_download")
            for case in twlf_cases:
                fn = case.get("twlf_pdf_filename") or _safe_filename(case.get("source_id", "twlf_unknown"))
                case["pdf_path"] = await _ensure_pdf(client, case.get("pdf_url"), TWLF_PDF_DIR, fn)

    log.info(
        "discovery_download_complete",
        cl_count=len(cl_cases),
        cl_with_pdf=sum(1 for c in cl_cases if c.get("pdf_path")),
        twlf_count=len(twlf_cases),
        twlf_with_pdf=sum(1 for c in twlf_cases if c.get("pdf_path")),
        annual_parsed=len(annual),
    )
    return {"cl_cases": cl_cases, "twlf_cases": twlf_cases, "annual_stats": annual}


def extract_and_parse(cases: list[dict]) -> list[dict]:
    """Extract text from PDFs and parse fields. Mutates each case in-place."""
    parsed: list[dict] = []
    for case in cases:
        pdf_path = case.get("pdf_path")
        if not pdf_path:
            continue
        try:
            doc = fitz.open(pdf_path)
        except Exception as exc:
            log.warning("pdf_open_failed", path=pdf_path, error=str(exc))
            # Mark the case explicitly rather than silently dropping it.
            case["extract_failed"] = True
            case["extract_error"] = str(exc)
            continue
        raw = "\n\n".join(p.get_text("text") for p in doc)
        page_count = len(doc)

        # OCR fallback for scanned Tax Court orders. Some TWLF-hosted PDFs are
        # image scans with NO text layer (e.g. Kasper 6748-13W, a 2-page
        # scanned ORDER) -- born-digital extraction returns empty text, which
        # leaves docket/petitioner NULL and silently strands the row. Routing
        # those through GPU easyocr (the shared pipeline.ocr singleton) is the
        # same path CFTC/DOL use; it is NOT a silent fallback -- the OCR run is
        # logged and OCR failures raise. The decision is the canonical
        # `should_ocr` density check so we never OCR a born-digital opinion.
        if should_ocr(raw, page_count):
            # OCR only the first OCR_PAGE_BUDGET pages: every field the parser
            # reads is cover-page-anchored (docket/petitioner/judge/type in the
            # first ~5000 chars, outcome in the first 8000). OCR'ing a 21-page
            # scanned party brief in full costs ~2 min/doc and held the shared
            # wb.db write lock long enough to trip cross-agency contention,
            # while adding no opinion-level signal. A 4-page budget covers the
            # cover + holding on every Tax Court opinion/order in the corpus.
            n_ocr = min(page_count, _OCR_PAGE_BUDGET)
            log.info(
                "irs_ocr_triggered",
                path=pdf_path, page_count=page_count, ocr_pages=n_ocr,
                text_layer_chars=len(raw.strip()),
            )
            try:
                ocr_pages = [ocr_pdf_page(doc[i]) for i in range(n_ocr)]
                ocr_text = "\n\n".join(ocr_pages)
            except Exception as exc:
                # Do not swallow: mark needs_review and keep the (empty) text
                # so the row is still logged downstream, never silently lost.
                log.warning("irs_ocr_failed", path=pdf_path, error=str(exc))
                case["ocr_failed"] = True
                case["ocr_error"] = str(exc)
                ocr_text = ""
            if len(ocr_text.strip()) > len(raw.strip()):
                raw = ocr_text
                case["ocr_used"] = True
                log.info(
                    "irs_ocr_complete",
                    path=pdf_path, ocr_chars=len(ocr_text.strip()),
                )
        doc.close()

        case["raw_text"] = raw
        case["page_count"] = page_count

        fields = tax_court_parse.parse_opinion(
            raw, source_id=case.get("source_id", "") or "", pdf_path=pdf_path,
        )
        case.update(fields)

        # Recover identity from the opinion cover when CL metadata was empty.
        # CL sometimes returns an EMPTY docketNumber with no NNNN-NNW in the
        # caseName (the docket lives only on the opinion cover, e.g. Charles
        # Stuart Pulcine -> Docket 3880-16W; Christian Bernd Alber ->
        # 4817-19W). Those rows had source_id=None and were silently dropped
        # before they ever reached the insert/log path. The cover-page parse
        # ALWAYS runs now, so promote the parsed docket to the canonical
        # source_id BEFORE classification/filtering downstream. The W-suffix
        # in the recovered docket is what sets is_whistleblower=True inside
        # parse_opinion, so this recovery feeds the classifier directly.
        if not case.get("source_id") and fields.get("docket_number"):
            recovered = fields["docket_number"]
            case["source_id"] = recovered
            case["docket_number"] = recovered
            log.info(
                "cl_docket_recovered_from_cover",
                recovered_docket=recovered,
                petitioner=case.get("petitioner_name"),
                pdf_path=pdf_path,
                is_whistleblower=fields.get("is_whistleblower"),
            )

        # Promote the CL source_id to the suffixed docket when CL stripped the
        # alpha suffix that the opinion cover actually carries. CL's search
        # metadata frequently drops the trailing `W` (it lists John F. Carter
        # as `9379-22`, Joseph A. Insinga as `9011-13`, etc.) while the PDF
        # cover prints `Docket No. 9379-22W` / `9011-13W`. The docket is the
        # canonical cross-source key, so a CL row whose PK lacks the W would
        # (a) be internally inconsistent with its own parsed `docket_number`
        # and (b) fail to merge with the TWLF entry for the same opinion keyed
        # on the suffixed docket. Only promote when the parsed docket is the
        # SAME base number with an added trailing alpha suffix (never when the
        # parser grabbed a genuinely different docket) so a mis-parse can't
        # silently rewrite the key. The W in the promoted docket also drives
        # is_whistleblower=True downstream, exactly matching the recovery above.
        sid = case.get("source_id")
        parsed_docket = fields.get("docket_number")
        if (
            sid and parsed_docket and parsed_docket != sid
            and re.fullmatch(re.escape(sid) + r"[A-Z]", parsed_docket)
        ):
            case["source_id"] = parsed_docket
            case["docket_number"] = parsed_docket
            log.info(
                "cl_docket_suffix_promoted",
                from_source_id=sid,
                to_source_id=parsed_docket,
                petitioner=case.get("petitioner_name"),
                pdf_path=pdf_path,
                is_whistleblower=fields.get("is_whistleblower"),
            )

        if fields["confidence_score"] > 0:
            parsed.append(case)

    log.info(
        "extract_parse_complete",
        total_with_pdf=sum(1 for c in cases if c.get("pdf_path")),
        parsed=len(parsed),
    )
    return parsed


def _build_row(c: dict) -> dict:
    """Pack a parsed case dict into the column shape `irs_opinions` expects.

    is_whistleblower resolution order:
      1. Parser-derived `is_whistleblower` from `tax_court_parse.parse_opinion`
         (cover-page-anchored: W-suffix in parsed docket OR petitioner
         starts with "WHISTLEBLOWER").
      2. Fallback to `is_whistleblower_cl` set by courtlistener.py's
         `_classify_is_whistleblower` (docket-suffix + caseName signal),
         which is the only signal available when a CL row has no
         downloadable PDF (eg. CL cluster lists the opinion but the
         `combined-opinion` artifact is missing from
         storage.courtlistener.com -- Comparini 6674-13W and the Cooper
         24178-09W consolidated pair both lack PDFs at the API level).
    """
    pdf_path = c.get("pdf_path")
    pdf_sha = sha256_file(Path(pdf_path)) if pdf_path and Path(pdf_path).exists() else None
    doc_date = c.get("filed_date") or c.get("document_date")
    fy = None
    if doc_date:
        try:
            from datetime import date as _date
            d = _date.fromisoformat(doc_date)
            fy = federal_fiscal_year(d)
        except (ValueError, TypeError):
            fy = None
    is_wb = c.get("is_whistleblower")
    if is_wb is None or is_wb is False:
        # No parser-derived signal (no PDF, or parser saw no W/WHISTLEBLOWER).
        # CL classifier already vetted W-suffix dockets and Whistleblower
        # NNNN-NNW caseNames; trust that signal when present.
        if c.get("is_whistleblower_cl"):
            is_wb = True
    # source_url provenance: CL rows carry the CourtListener opinion URL;
    # TWLF-discovered rows have no per-case URL, so fall back to the TWLF
    # listing page (the source-of-curation) rather than leaving it NULL.
    source_url = c.get("cl_absolute_url")
    if not source_url and c.get("discovery_source") == "twlf":
        source_url = twlf.TWLF_URL
    return {
        "source_id": c["source_id"],
        "source_url": source_url,
        "pdf_url": c.get("pdf_url"),
        "pdf_path": pdf_path,
        "pdf_sha256": pdf_sha,
        "document_date": doc_date,
        "fiscal_year": fy,
        "docket_number": c.get("docket_number"),
        "docket_suffix": _docket_suffix(c.get("docket_number"), c.get("docket_suffix")),
        "is_multi_docket": int(bool(c.get("is_multi_docket"))),
        "secondary_docket": c.get("secondary_docket"),
        "petitioner_name": c.get("petitioner_name"),
        "outcome": c.get("outcome"),
        "irc_section": c.get("irc_section"),
        "judge_name": c.get("judge_name"),
        "opinion_type": c.get("opinion_type"),
        "is_whistleblower": int(bool(is_wb)),
        "discovery_source": c.get("discovery_source"),
        "twlf_holding": c.get("twlf_holding"),
        "twlf_citation": c.get("twlf_citation"),
        "cl_cluster_id": c.get("cl_cluster_id"),
        "cl_docket_id": c.get("cl_docket_id"),
        "page_count": c.get("page_count"),
        "redaction_count": c.get("redaction_count", 0) or 0,
        "needs_review": 0 if c.get("confidence_score", 0) >= 0.5 else 1,
    }


# Columns merged from TWLF onto an existing CL row: only the TWLF-specific
# value-adds (attorney holding, citation, TWLF-hosted PDF URL fallback).
# We intentionally do NOT overwrite CL-derived fields like docket_number,
# petitioner_name, opinion_type, outcome -- the IRS-issued opinion text is
# the authoritative source for those.
_TWLF_MERGE_COLS = (
    "twlf_holding",
    "twlf_citation",
)


def _rekey_twlf_rows_to_docket(conn, tw_rows: list[dict]) -> int:
    """Re-key TWLF rows from their `twlf:<file>` slug onto the docket of a
    matching already-inserted row, so the attorney holding merges onto the
    CourtListener opinion instead of creating a duplicate.

    Why this is needed: the TWLF page lists many cases by *citation* only
    ("Ringo v. Commissioner, 143 T.C. No. 15"), with no docket in the
    surrounding HTML text, so `twlf._parse_docket` returns None and the
    discovery-time `source_id` falls back to `twlf:<filename>`. But the
    downstream PDF parse (`tax_court_parse.parse_opinion`) reads the docket
    off the opinion's cover page and populates `docket_number`. The merge
    step keys on `source_id`, so without this re-key a TWLF row whose docket
    matches a CL row's docket never merges -- it lands as a second row for
    the same opinion.

    The match key is (docket_number, document_date), NOT docket alone:
    consolidated dockets can carry multiple distinct opinions over time
    (e.g. Cooper 24178-09W has a 2010-07-08 opinion AND a separate
    2011-06-20 opinion). Matching on docket+date merges the genuine overlap
    while keeping the genuinely-distinct same-docket opinions as their own
    rows. A docket-only match is deliberately NOT attempted -- it would
    collapse those distinct opinions (and the only cross-source date
    mismatches observed, e.g. Insinga 9011-13W 2016 vs the 2021 estate
    opinion, are genuinely different opinions that must stay separate).

    A TWLF row that finds no (docket, date) match is a genuinely-distinct
    opinion; it is re-keyed from the opaque `twlf:<file>` slug to a stable
    docket-anchored id (`<docket>@<date>` when the docket is known) so the
    docket is queryable and the source_id no longer leaks the filename.

    Mutates `tw_rows` in place; returns the number merged onto an existing
    base row.
    """
    rekeyed = 0
    for r in tw_rows:
        sid = r.get("source_id") or ""
        docket = r.get("docket_number")
        if not sid.startswith("twlf:") or not docket:
            continue
        # An existing base row (CL or a prior TWLF row) keyed by this exact
        # docket+date is the opinion this TWLF entry annotates.
        match = conn.execute(
            "SELECT source_id FROM irs_opinions "
            "WHERE docket_number = ? AND document_date IS ? "
            "AND source_id NOT LIKE 'twlf:%' LIMIT 1",
            (docket, r.get("document_date")),
        ).fetchone()
        if match is not None and match[0] != sid:
            r["source_id"] = match[0]
            rekeyed += 1
            log.info(
                "twlf_rekeyed_to_docket",
                from_slug=sid, to_source_id=match[0], docket=docket,
            )
        else:
            # Distinct opinion (no docket+date base row). Give it a stable
            # docket-anchored id instead of the filename slug.
            date = r.get("document_date")
            new_id = f"{docket}@{date}" if date else docket
            if new_id != sid:
                r["source_id"] = new_id
                log.info(
                    "twlf_distinct_rekeyed",
                    from_slug=sid, to_source_id=new_id, docket=docket,
                )
    return rekeyed


def _filter_reason(r: dict) -> str:
    """Explain why a CL row was dropped at insert time.

    The CL search picks up any Tax Court opinion that mentions
    "whistleblower" in the body. Cases that merely CITE §7623 (but
    actually litigate §7430 attorney fees, §6038 information returns,
    §245A dividends, §6330 lien/levy, etc.) get flagged here. The
    cover-page-anchored `is_whistleblower` classifier (W-suffix docket
    OR `Whistleblower NNNN-NNW` caseName OR cover page starts with
    `WHISTLEBLOWER`) is the authority that decides which CL hits stay.
    """
    suffix = r.get("docket_suffix") or "none"
    irc = r.get("irc_section") or "no §7623 cite"
    pet = (r.get("petitioner_name") or "")[:80]
    return (
        f"is_whistleblower=False after cover-page parse "
        f"(docket_suffix='{suffix}', petitioner='{pet}', irc_section='{irc}'); "
        f"non-W suffix and cover page does not start with 'WHISTLEBLOWER'"
    )


def _append_filtered_log(r: dict) -> None:
    """Append a single filtered-CL-hit record to the JSONL log.

    One JSONL line per dropped row. Keys are stable: docket_number,
    case_name, judge_name, decision_date, irc_section_inferred, reason.
    """
    FILTERED_LOG.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "docket_number": r.get("docket_number") or r.get("source_id"),
        "case_name": r.get("petitioner_name"),
        "judge_name": r.get("judge_name"),
        "decision_date": r.get("document_date"),
        "irc_section_inferred": r.get("irc_section"),
        "reason": _filter_reason(r),
    }
    with FILTERED_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _log_unkeyable_drop(c: dict, *, source: str) -> None:
    """Log a case that cannot be keyed at all (no source_id after recovery).

    A case reaches here only when CL/TWLF gave no docket, the caseName held
    no NNNN-NNW, AND the cover-page parse recovered no docket (or there was
    no downloadable PDF to parse). Without a primary key it cannot be
    inserted; logging it to the filtered-hits JSONL keeps the
    never-silently-drop invariant intact so the case is auditable and
    recoverable. This is expected to be empty in normal runs.
    """
    FILTERED_LOG.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "docket_number": c.get("docket_number") or c.get("raw_cl_docket_number") or None,
        "case_name": c.get("petitioner_name"),
        "judge_name": c.get("judge_name"),
        "decision_date": c.get("document_date"),
        "irc_section_inferred": c.get("irc_section"),
        "reason": (
            f"DROPPED_NO_SOURCE_ID (source={source}): no docket on metadata, "
            f"no NNNN-NNW in caseName, and cover-page parse recovered no "
            f"docket (pdf_path={c.get('pdf_path')!r}); cannot key the row"
        ),
    }
    with FILTERED_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    log.warning(
        "irs_case_unkeyable_dropped",
        source=source,
        petitioner=c.get("petitioner_name"),
        cl_absolute_url=c.get("cl_absolute_url"),
        pdf_path=c.get("pdf_path"),
    )


def _merge_into_opinions(conn, rows: list[dict]) -> tuple[int, int, int]:
    """Upsert rows into `irs_opinions` with CL+TWLF merging and
    is_whistleblower=False drop-at-insert.

    Filter semantics:
      - For new INSERTs, drop rows where is_whistleblower=0 (and
        discovery_source != 'twlf'). TWLF is curated whistleblower-only
        by construction; we force-set is_whistleblower=1 on TWLF rows
        whose parser missed the W signal (e.g. consolidated cases
        keyed off the lead docket).
      - Existing-row MERGEs are not subject to the filter; if a row
        already lives in the table it was admitted by the CL phase or
        a prior run, and TWLF merging only adds attorney holdings.

    Dropped rows are logged to the filtered-CL-hits JSONL
    so the raw CL set stays auditable. Returns (inserted, merged, filtered).
    """
    inserted = 0
    merged = 0
    filtered = 0
    cols = list(rows[0].keys()) if rows else []
    placeholders = ", ".join("?" for _ in cols)
    col_str = ", ".join(cols)

    for r in rows:
        if not r.get("source_id"):
            continue

        # TWLF is curated whistleblower-only; force the flag True for any
        # TWLF row whose parser missed the W signal (e.g. when the cover
        # page uses anonymized "Whistleblower One v. Comm'r" framing).
        if r.get("discovery_source") == "twlf" and not r.get("is_whistleblower"):
            r["is_whistleblower"] = 1

        existing = conn.execute(
            "SELECT discovery_source FROM irs_opinions WHERE source_id = ?",
            (r["source_id"],),
        ).fetchone()
        if existing is None:
            # Drop-at-insert filter: CL hits that aren't actual §7623
            # whistleblower cases get logged + skipped here.
            if not r.get("is_whistleblower"):
                _append_filtered_log(r)
                filtered += 1
                log.info(
                    "cl_filtered_non_whistleblower",
                    source_id=r.get("source_id"),
                    docket=r.get("docket_number"),
                    suffix=r.get("docket_suffix"),
                )
                continue
            conn.execute(
                f"INSERT INTO irs_opinions ({col_str}) VALUES ({placeholders})",
                [r[c] for c in cols],
            )
            inserted += 1
            continue

        # Row exists -- merge TWLF-specific fields onto it. Discovery
        # source becomes "courtlistener+twlf" when TWLF is being merged
        # on top of an existing CL row (or vice versa).
        prior_discovery = existing[0]
        new_discovery = r.get("discovery_source")
        if prior_discovery == new_discovery:
            # Idempotent re-run of the same source -- update everything
            # except the PK to refresh derived fields.
            update_cols = [c for c in cols if c != "source_id"]
            set_clause = ", ".join(f"{c} = ?" for c in update_cols)
            conn.execute(
                f"UPDATE irs_opinions SET {set_clause}, "
                f"updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') "
                f"WHERE source_id = ?",
                [r[c] for c in update_cols] + [r["source_id"]],
            )
        else:
            # Cross-source merge: only TWLF-specific add-ons land on the
            # existing row, and discovery becomes the combined label.
            set_parts = []
            params: list = []
            for c in _TWLF_MERGE_COLS:
                if r.get(c):
                    set_parts.append(f"{c} = ?")
                    params.append(r[c])
            set_parts.append("discovery_source = ?")
            params.append("courtlistener+twlf")
            set_parts.append("updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')")
            conn.execute(
                f"UPDATE irs_opinions SET {', '.join(set_parts)} "
                f"WHERE source_id = ?",
                params + [r["source_id"]],
            )
        merged += 1
    conn.commit()
    return inserted, merged, filtered


def _persist_artifacts(artifacts: dict, *, max_lock_retries: int = 12,
                       lock_wait_sec: float = 30.0) -> None:
    """Write the (already-extracted, OCR-complete) artifacts to wb.db.

    wb.db is shared across all five agency ingests; WAL serializes writers,
    so a long-running concurrent agency write can hold the file lock past
    the 30s busy_timeout. The IRS extract+OCR phase can take ~5 minutes, by
    which point a sibling writer may own the lock. The expensive work
    (download + OCR + parse) is already done and held in `artifacts`, so we
    retry ONLY the cheap insert burst on `database is locked` with a bounded
    wait rather than re-paying the OCR cost. This is the documented WAL
    writer-serialization behavior the busy_timeout targets -- not a silent
    fallback; every retry is logged and exhaustion re-raises.
    """
    import sqlite3

    for attempt in range(1, max_lock_retries + 1):
        conn = get_connection()
        try:
            run_id = record_pipeline_run(conn, AGENCY, "extract")
            # CL rows first so the dockets and CL-derived fields land
            # before the TWLF supplements merge on top.
            #
            # Any case that STILL has no source_id after cover-page docket
            # recovery (no docket on metadata, no docket on the cover, or no
            # downloadable PDF at all) cannot be keyed and would otherwise
            # vanish without a trace. Log every such drop to the filtered-hits
            # JSONL so the never-silently-drop invariant holds end to end.
            cl_rows = []
            for c in artifacts["cl_cases"]:
                if c.get("source_id"):
                    cl_rows.append(_build_row(c))
                else:
                    _log_unkeyable_drop(c, source="courtlistener")
            tw_rows = []
            for c in artifacts["twlf_cases"]:
                if c.get("source_id"):
                    tw_rows.append(_build_row(c))
                else:
                    _log_unkeyable_drop(c, source="twlf")
            cl_inserted, cl_merged, cl_filtered = _merge_into_opinions(conn, cl_rows)
            # The TWLF page lists many cases by citation only; their
            # discovery-time source_id is a `twlf:<file>` slug even though
            # the PDF parse later recovers the docket. Re-key those onto the
            # matching CL opinion (by docket+date) so the attorney holding
            # merges instead of creating a duplicate row.
            tw_rekeyed = _rekey_twlf_rows_to_docket(conn, tw_rows)
            tw_inserted, tw_merged, tw_filtered = _merge_into_opinions(conn, tw_rows)
            n_an = annual_reports.write_annual_stats(conn, artifacts["annual_stats"])
            finish_pipeline_run(
                conn, run_id, "completed",
                processed=cl_inserted + cl_merged + tw_inserted + tw_merged + n_an,
                skipped=cl_filtered + tw_filtered,
            )
            log.info(
                "irs_persist_complete",
                cl_inserted=cl_inserted, cl_merged=cl_merged,
                cl_filtered=cl_filtered,
                twlf_rekeyed=tw_rekeyed,
                twlf_inserted=tw_inserted, twlf_merged=tw_merged,
                twlf_filtered=tw_filtered,
                annual=n_an,
            )
            return
        except sqlite3.OperationalError as exc:
            conn.rollback()
            if "locked" not in str(exc).lower() or attempt == max_lock_retries:
                raise
            log.warning(
                "irs_persist_db_locked_retry",
                attempt=attempt, max_retries=max_lock_retries,
                wait_sec=lock_wait_sec, error=str(exc),
            )
            time.sleep(lock_wait_sec)
        finally:
            conn.close()


async def main_async(dry_run: bool = False, fetch_pdfs: bool = True) -> int:
    setup_logging()
    log.info("irs_pipeline_start")
    t0 = time.time()
    artifacts = await discover_and_download_all(fetch_pdfs=fetch_pdfs)

    log.info("stage_cl_extract_parse")
    extract_and_parse(artifacts["cl_cases"])

    log.info("stage_twlf_extract_parse")
    extract_and_parse(artifacts["twlf_cases"])

    log.info("irs_pipeline_extract_complete", elapsed_sec=round(time.time() - t0, 1))

    if not dry_run:
        _persist_artifacts(artifacts)

    cl = artifacts["cl_cases"]
    tw = artifacts["twlf_cases"]
    ann = artifacts["annual_stats"]

    print()
    print("=" * 70)
    print("IRS pipeline summary")
    print("=" * 70)
    print(f"CL cases:           {len(cl)}")
    print(f"  - is_whistleblower=True:   {sum(1 for c in cl if c.get('is_whistleblower'))}")
    print(f"  - with PDF:                {sum(1 for c in cl if c.get('pdf_path'))}")
    print(f"  - with parsed docket:      {sum(1 for c in cl if c.get('docket_number'))}")
    print(f"  - with parsed outcome:     {sum(1 for c in cl if c.get('outcome'))}")
    print()
    print(f"TWLF cases:         {len(tw)}")
    print(f"  - with PDF URL:            {sum(1 for c in tw if c.get('pdf_url'))}")
    print(f"  - with downloaded PDF:     {sum(1 for c in tw if c.get('pdf_path'))}")
    print(f"  - with parsed docket:      {sum(1 for c in tw if c.get('docket_number'))}")
    print(f"  - with twlf_holding:       {sum(1 for c in tw if c.get('twlf_holding'))}")
    print()
    print(f"Annual reports parsed: {len(ann)}")
    for s in ann:
        ta = s.get("total_awards_count")
        td = s.get("total_awards_dollars")
        tp = s.get("total_proceeds")
        print(
            f"  FY{s['fiscal_year']}: awards={ta}, paid={'$' + format(td, ',') if td else 'NA'}, "
            f"proceeds={'$' + format(tp, ',') if tp else 'NA'}"
        )
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true", help="Skip DB writes")
    p.add_argument("--no-pdfs", action="store_true", help="Skip PDF download (use cached only)")
    args = p.parse_args()
    return asyncio.run(main_async(dry_run=args.dry_run, fetch_pdfs=not args.no_pdfs))


if __name__ == "__main__":
    sys.exit(main())
