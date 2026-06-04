"""IRS Whistleblower Office Annual Reports - Publication 5241.

IRC 6103 prohibits IRS from publishing individual award data, so the
aggregate annual reports are the primary quantitative source for program
performance.

CANONICAL URLS:
  - Current year: https://www.irs.gov/pub/irs-pdf/p5241.pdf  (always FY-1)
  - Historical:  https://www.irs.gov/pub/irs-prior/p5241--YYYY.pdf

This module:
  1. Downloads Publication 5241 PDFs for each FY.
  2. Parses Table 1 (Awards Under 7623, FY <year>) - the canonical primary
     table that all reports contain.
  3. Returns structured records ready for the `irs_annual_stats` table.

Pre-FY2020 reports use a multi-year layout (FY-2 | FY-1 | FY) that this
parser does NOT handle. For those FYs the parse simply returns None and the
data stays missing in the DB. We do NOT substitute hand-coded baseline
values - missing data is honest, synthetic data is not.

If pre-FY2020 PDF parsing becomes necessary, add a `_parse_table_1_legacy`
implementation that handles the old multi-year column layout.
"""

from __future__ import annotations

import asyncio
import json
import re
import sqlite3
from pathlib import Path
from typing import Optional

import fitz
import httpx

from pipeline.logging_config import get_logger

log = get_logger(__name__)


CURRENT_REPORT_URL = "https://www.irs.gov/pub/irs-pdf/p5241.pdf"


def historical_report_url(fiscal_year: int) -> str:
    """Return the canonical IRS URL for a historical Publication 5241 PDF.

    Note: the URL "publication year" is OFF BY ONE from the FY the report
    covers. p5241--2024.pdf is the FY2023 report (published in 2024),
    p5241--2023.pdf is the FY2022 report, etc. The `detect_report_fiscal_year`
    cover-page parser is the authority -- we use the URL year only for
    discovery; the FY column is set from the PDF's cover-page text.
    """
    return f"https://www.irs.gov/pub/irs-prior/p5241--{fiscal_year}.pdf"


# Verified accessible 2026-05-28 against
# https://www.irs.gov/compliance/whistleblower-office-annual-reports.
# The URL "publication year" is the year the report was *issued*, not the
# FY it covers. We iterate publication years 2009..2025 and let the
# cover-page-anchored `detect_report_fiscal_year` infer the actual FY.
#
# Coverage map (verified 2026-05-28):
#   p5241.pdf                   = FY2024 report (current)
#   p5241--2024.pdf             = FY2023 report
#   p5241--2023.pdf             = FY2022 report
#   p5241--2021.pdf             = FY2021 report  (NOT --2022; IRS skipped --2022)
#   p5241--2020.pdf             = FY2019+FY2020 (PDF portfolio bundling both)
#   p5241--2019.pdf             = FY2018 report
#   ...
# Years where the URL 404s (e.g. p5241--2022.pdf) are tolerated by
# `download_report` (logs `report_download_failed` and skips).
AVAILABLE_REPORT_YEARS = list(range(2009, 2026))


# ------------------------------------------------------------------
# PDF parsing (Table 1: Amounts Collected and Awards Under IRC section 7623)
# ------------------------------------------------------------------

_NUM_PAT = re.compile(r"[\d,]+")
_DOLLAR_PAT = re.compile(r"\$\s*([\d,]+)")


def _strip_dollar(s: str) -> int | None:
    m = _DOLLAR_PAT.search(s)
    if not m:
        return None
    try:
        return int(m.group(1).replace(",", ""))
    except ValueError:
        return None


def _strip_num(s: str) -> int | None:
    m = _NUM_PAT.search(s)
    if not m:
        return None
    try:
        return int(m.group(0).replace(",", ""))
    except ValueError:
        return None


def detect_report_fiscal_year(pdf_text: str) -> Optional[int]:
    """Detect the fiscal year the report COVERS from cover-page text.

    The IRS WBO annual report naming is inconsistent - p5241--2023.pdf covers
    FY2022 data, not FY2023. Trust the cover-page text instead of the URL.
    """
    head = pdf_text[:2000]
    m = re.search(r"FISCAL\s+YEAR\s*[\n:]?\s*(\d{4})", head, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def _parse_table_1_text(
    text_all: str, requested_fiscal_year: int, source_url: str, source_path: str,
) -> Optional[dict]:
    """Parse Table 1 from a P5241 PDF's extracted text. Pure text-in, dict-out.

    Returns None if the modern (FY2020+) single-year layout isn't detected.
    """
    detected_fy = detect_report_fiscal_year(text_all)
    actual_fy = detected_fy if detected_fy else requested_fiscal_year
    if detected_fy and detected_fy != requested_fiscal_year:
        log.info(
            "fiscal_year_corrected",
            path=source_path, requested=requested_fiscal_year, detected=detected_fy,
        )

    # Anchor on the modern single-year column header sequence:
    #   IRC 7623(a) ... IRC 7623(b) ... (Total | TOTAL)
    modern_header_pat = re.compile(
        r"IRC\s*(?:§|Section|section)\s*[\s\n]*7623\(a\)\s*[\s\S]{0,300}?"
        r"IRC\s*(?:§|Section|section)\s*[\s\n]*7623\(b\)\s*[\s\S]{0,300}?"
        r"(?:Total|TOTAL)",
        re.IGNORECASE,
    )
    if not modern_header_pat.search(text_all):
        log.info(
            "table1_no_modern_header",
            path=source_path,
            note="Pre-FY2020 multi-year layout not parsed; row stays absent.",
        )
        return None

    header_match = modern_header_pat.search(text_all)
    table_marker = re.search(r"Number\s+of\s+Awards\b", text_all[header_match.end():])
    if not table_marker:
        log.warning("table1_not_found_after_header", path=source_path)
        return None
    table_start = header_match.end() + table_marker.start()
    text_after = text_all[table_start:]
    # 2500 char slice covers the 5-row table comfortably; the longest
    # observed table in the modern format is ~1800 chars.
    table_text = text_after[:2500]

    rows = {
        "num_awards": r"Number\s+of\s+Awards",
        "claims_numbers": r"Claims\s+Numbers\s+Related\s+to\s+Awards",
        "dollar_amount": (
            r"(?:Dollar\s+Amount\s+of\s+Awards\s+Paid|Amounts?\s+of\s+Awards)"
        ),
        "proceeds_collected": r"Proceeds\s+Collected(?:\s+for\s+Awards\s+Paid)?",
        "awards_pct": r"Awards\s+as\s+a\s+(?:%|Percentage)",
    }

    extracted: dict[str, list] = {}
    for key, label_pat in rows.items():
        m = re.search(label_pat, table_text)
        if not m:
            continue
        # 200-char window after each label captures the 3 values plus the
        # next row label.
        chunk = table_text[m.end():m.end() + 200]
        if key in {"dollar_amount", "proceeds_collected"}:
            nums = [_strip_dollar(x) for x in re.findall(r"\$\s*[\d,]+", chunk)]
        elif key == "awards_pct":
            nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", chunk)]
        else:
            nums = [_strip_num(x) for x in re.findall(r"\b[\d,]+\b", chunk)]
        extracted[key] = nums[:3]  # (7623a, 7623b, total)

    if not extracted.get("num_awards"):
        log.warning("table1_no_awards_row", path=source_path)
        return None

    num_awards = extracted.get("num_awards", [])
    dollar_amount = extracted.get("dollar_amount", [])
    if len(num_awards) < 3 or len(dollar_amount) < 3 or dollar_amount[0] is None:
        log.warning(
            "table1_format_mismatch",
            path=source_path,
            num_awards_cols=len(num_awards), dollar_cols=len(dollar_amount),
            note="Older P5241 reports use a different table structure.",
        )
        return None

    def _g(row: str, col: int) -> int | float | None:
        vals = extracted.get(row, [])
        return vals[col] if col < len(vals) else None

    return {
        "fiscal_year": actual_fy,
        # 7623(a) discretionary
        "awards_a_count": _g("num_awards", 0),
        "awards_a_dollars": _g("dollar_amount", 0),
        "proceeds_a": _g("proceeds_collected", 0),
        # 7623(b) mandatory
        "awards_b_count": _g("num_awards", 1),
        "awards_b_dollars": _g("dollar_amount", 1),
        "proceeds_b": _g("proceeds_collected", 1),
        # Total
        "total_awards_count": _g("num_awards", 2),
        "total_awards_dollars": _g("dollar_amount", 2),
        "total_proceeds": _g("proceeds_collected", 2),
        "awards_pct_total": _g("awards_pct", 2),
        "source_document": f"IRS Publication 5241 FY{actual_fy}",
        "source_url": source_url,
    }


# PDF portfolio wrapper detection: when the IRS bundles multiple FY
# reports into one Acrobat "PDF Portfolio" (e.g. p5241--2020.pdf contains
# both the FY2019 revised report and the FY2020 report as embedded
# files), the wrapper PDF's visible page text is just the Acrobat
# "For the best experience..." stub. We have to unwrap embeds.
_PORTFOLIO_STUB_PAT = re.compile(
    r"open\s+this\s+PDF\s+portfolio", re.IGNORECASE,
)


def _parse_table_1_legacy_text(
    text_all: str, requested_fiscal_year: int, source_url: str, source_path: str,
) -> Optional[dict]:
    """Parse the pre-FY2021 Table 1 layout (3-FY column block).

    Legacy structure (verified FY2008-FY2020):
        Amounts Collected and Awards under IRC 7623, Fiscal Years YYYY to YYYY+2
        FY YYYY \n FY YYYY+1 \n FY YYYY+2
        Total Claims Related to Awards \n N \n N \n N
        Total Number of Awards \n N \n N \n N
        Total IRC 7623(b) Awards \n N \n N \n N
        Total Amounts of Awards \n $X \n $Y \n $Z
        Proceeds Collected \n $X \n $Y \n $Z
        Awards as a Percentage of Proceeds Collected \n X% \n Y% \n Z%

    Returns one row per report: the LATEST FY column (the year the
    report covers). The 7623(a) discretionary columns are not present
    in legacy reports -- the table only breaks out 7623(b) counts, with
    no 7623(a) breakdown. We populate `awards_b_count` from the table
    directly and leave awards_a_count = total - 7623(b) when both
    integers are known; dollars/proceeds for 7623(a) vs (b) are NOT
    extractable from the legacy table.
    """
    # Legacy table header line: "Fiscal Years YYYY to YYYY+2"
    # Pre-FY2017 reports use "Section 7623"; later reports use "IRC § 7623".
    # The "Amounts Collected and Awards [Paid]" prefix is sometimes
    # "Amounts Collected and Awards Paid" (FY2016 report) instead of
    # "Amounts Collected and Awards under".
    header_pat = re.compile(
        r"Amounts\s+Collected\s+and\s+Awards\s+(?:Paid\s+)?under\s+"
        r"(?:IRC\s*(?:§|�)?\s*|Section\s+)7623,?\s*"
        r"Fiscal\s+Years?\s+(\d{4})\s+(?:to|through|-)\s+(\d{4})",
        re.IGNORECASE,
    )
    m = header_pat.search(text_all)
    if not m:
        return None
    fy_start = int(m.group(1))
    fy_end = int(m.group(2))
    if fy_end - fy_start != 2:
        log.info(
            "table1_legacy_unexpected_span",
            path=source_path, fy_start=fy_start, fy_end=fy_end,
        )

    # Use the LATEST FY column as the row's FY (the report's covering year).
    actual_fy = fy_end

    table_text = text_all[m.end():m.end() + 4000]

    # Row label patterns -- legacy format uses TOTAL-only rows with 3 values.
    # The FY2017 report uses "Amounts Collected" instead of "Proceeds Collected"
    # for the recoveries row, and "Awards as a Percentage of Amounts Collected"
    # instead of "...of Proceeds Collected". The FY2016/FY2015 reports use
    # "Total Number of Awards Paid" / "Total Claims Related to Paid Awards".
    # Trailing `\d{0,2}` consumes inline footnote markers (eg "Total
    # Number of Awards4 \n 101 \n 99 \n 418" -- the "4" is a footnote
    # superscript that PyMuPDF flattens into the row label, NOT a data cell).
    _suffix = r"\d{0,2}"
    rows = {
        "claims_related": (
            rf"Total\s+Claims\s+Related\s+to\s+(?:Paid\s+)?Awards{_suffix}"
        ),
        "total_awards": rf"Total\s+Number\s+of\s+Awards(?:\s+Paid)?{_suffix}",
        "b_awards_count": (
            rf"Total\s+(?:IRC\s*(?:§|�)?\s*)?7623\(b\)\s+Awards{_suffix}"
        ),
        "total_amount": rf"Total\s+Amounts?\s+of\s+Awards(?:\s+Paid)?{_suffix}",
        "proceeds_collected": (
            rf"(?:Proceeds\s+Collected|Amounts\s+Collected){_suffix}"
        ),
        "awards_pct": (
            r"Awards\s+as\s+a\s+(?:%|Percentage)\s+of\s+"
            rf"(?:Proceeds|Amounts)\s+Collected{_suffix}"
        ),
    }
    extracted: dict[str, list] = {}
    for key, label_pat in rows.items():
        rm = re.search(label_pat, table_text)
        if not rm:
            continue
        chunk = table_text[rm.end():rm.end() + 200]
        if key in {"total_amount", "proceeds_collected"}:
            nums = [_strip_dollar(x) for x in re.findall(r"\$\s*[\d,]+", chunk)]
        elif key == "awards_pct":
            nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", chunk)]
        else:
            nums = [_strip_num(x) for x in re.findall(r"\b[\d,]+\b", chunk)]
        extracted[key] = nums[:3]

    if not extracted.get("total_awards"):
        log.warning("table1_legacy_no_awards_row", path=source_path)
        return None

    # Take the 3rd (latest) column for each row. Legacy reports always
    # publish the 3 most recent FYs; the latest is the FY the report covers.
    def _latest(row: str) -> int | float | None:
        vals = extracted.get(row, [])
        return vals[2] if len(vals) >= 3 else (vals[-1] if vals else None)

    total_awards = _latest("total_awards")
    b_awards = _latest("b_awards_count")
    a_awards = None
    if isinstance(total_awards, int) and isinstance(b_awards, int):
        a_awards = total_awards - b_awards

    # Plausibility guard. Some legacy tables leave the latest-FY cell of the
    # "Total IRC 7623(b) Awards" row BLANK (e.g. the FY2016 report: the
    # 7623(b) row publishes only FY2014=19 / FY2015=18 with no FY2016 cell).
    # When that happens the column-position extraction bleeds a value in from
    # the adjacent "Collections over $2M" / dollar-amount row, yielding an
    # absurd 7623(b) count (and a negative computed 7623(a) count). The
    # split is then unreliable, so we drop BOTH a/b counts to NULL rather
    # than emit garbage. The total_awards / total_proceeds for the same FY
    # are read from their own rows and stay trustworthy (they cross-validate
    # exactly against GAO-26-107650 for the overlap FYs).
    split_implausible = (
        (isinstance(b_awards, int) and isinstance(total_awards, int)
         and (b_awards < 0 or b_awards > total_awards))
        or (isinstance(a_awards, int) and a_awards < 0)
    )
    if split_implausible:
        log.warning(
            "table1_legacy_implausible_ab_split",
            path=source_path, fy=actual_fy,
            total_awards=total_awards, b_awards=b_awards, a_awards=a_awards,
            note="7623(b) latest-FY cell likely blank in source; a/b split set NULL.",
        )
        a_awards = None
        b_awards = None

    return {
        "fiscal_year": actual_fy,
        # 7623(a) discretionary -- only the count is computable from
        # legacy reports; dollars and proceeds are not broken out.
        "awards_a_count": a_awards,
        "awards_a_dollars": None,
        "proceeds_a": None,
        # 7623(b) mandatory -- count only; dollars and proceeds not split.
        "awards_b_count": b_awards,
        "awards_b_dollars": None,
        "proceeds_b": None,
        # Total
        "total_awards_count": total_awards,
        "total_awards_dollars": _latest("total_amount"),
        "total_proceeds": _latest("proceeds_collected"),
        "awards_pct_total": _latest("awards_pct"),
        "source_document": f"IRS Publication 5241 FY{actual_fy}",
        "source_url": source_url,
    }


def _parse_table_1_any(
    text_all: str, requested_fiscal_year: int, source_url: str, source_path: str,
) -> Optional[dict]:
    """Try the modern (FY2021+) single-year layout first, then the legacy
    (FY2008-FY2020) three-year-column layout. Returns the first match
    or None if neither pattern fits.
    """
    modern = _parse_table_1_text(
        text_all, requested_fiscal_year, source_url, source_path,
    )
    if modern:
        return modern
    return _parse_table_1_legacy_text(
        text_all, requested_fiscal_year, source_url, source_path,
    )


def parse_table_1(pdf_path: Path, requested_fiscal_year: int) -> list[dict]:
    """Parse Table 1 from a P5241 PDF (or PDF portfolio containing multiple).

    Returns a list of stat dicts -- usually one per PDF, but PDF portfolios
    (e.g. p5241--2020.pdf bundles FY2019 + FY2020) yield multiple. Empty
    list means no parseable Table 1 was found (older multi-year layout
    or the URL returned a placeholder).
    """
    doc = fitz.open(str(pdf_path))
    text_all = "\n".join(p.get_text("text") for p in doc)
    embfile_count = doc.embfile_count()
    source_url = (
        CURRENT_REPORT_URL
        if requested_fiscal_year == max(AVAILABLE_REPORT_YEARS)
        else historical_report_url(requested_fiscal_year)
    )

    is_portfolio = (
        embfile_count > 0 and bool(_PORTFOLIO_STUB_PAT.search(text_all))
    )
    if not is_portfolio:
        doc.close()
        single = _parse_table_1_any(text_all, requested_fiscal_year, source_url, str(pdf_path))
        return [single] if single else []

    # PDF portfolio: iterate each embedded report PDF, try to parse it.
    # Each embed may carry a different FY (FY2019 + FY2020 in the
    # p5241--2020.pdf bundle).
    results: list[dict] = []
    seen_fys: set[int] = set()
    for idx in range(embfile_count):
        info = doc.embfile_info(idx)
        try:
            data = doc.embfile_get(idx)
            sub_doc = fitz.open(stream=data, filetype="pdf")
            sub_text = "\n".join(p.get_text("text") for p in sub_doc)
            sub_doc.close()
        except Exception as exc:
            log.warning(
                "portfolio_embed_extract_failed",
                pdf=str(pdf_path), embed=info.get("name"), error=str(exc),
            )
            continue
        embed_label = f"{pdf_path.name}::{info.get('name', f'embed{idx}')}"
        parsed = _parse_table_1_any(
            sub_text, requested_fiscal_year, source_url, embed_label,
        )
        if not parsed:
            continue
        fy = parsed["fiscal_year"]
        if fy in seen_fys:
            log.info(
                "portfolio_embed_duplicate_fy",
                pdf=str(pdf_path), embed=info.get("name"), fy=fy,
                note="Earlier embed already produced this FY; keeping first.",
            )
            continue
        seen_fys.add(fy)
        log.info(
            "portfolio_embed_parsed",
            pdf=str(pdf_path), embed=info.get("name"), fy=fy,
        )
        results.append(parsed)
    doc.close()
    return results


# ------------------------------------------------------------------
# Download + parse loop
# ------------------------------------------------------------------


async def download_report(
    client: httpx.AsyncClient,
    fiscal_year: int,
    dest_dir: Path,
) -> Optional[Path]:
    """Download Publication 5241 for a given fiscal year. Returns local path."""
    url = (
        CURRENT_REPORT_URL
        if fiscal_year == max(AVAILABLE_REPORT_YEARS)
        else historical_report_url(fiscal_year)
    )
    dest = dest_dir / f"p5241_FY{fiscal_year}.pdf"

    if dest.exists():
        log.debug("report_exists", path=str(dest))
        return dest

    try:
        resp = await client.get(url, timeout=60.0)
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        log.warning(
            "report_download_failed",
            fy=fiscal_year, url=url, status=exc.response.status_code,
        )
        return None
    except (httpx.HTTPError, OSError) as exc:
        log.warning("report_fetch_error", fy=fiscal_year, url=url, error=str(exc))
        return None

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(resp.content)
    log.info("report_downloaded", fy=fiscal_year, bytes=len(resp.content))
    return dest


async def discover_all_reports(
    client: httpx.AsyncClient,
    dest_dir: Path,
) -> list[dict]:
    """Download Publication 5241 for all available URL years, parse Table 1.

    Iterates URL publication years (NOT fiscal years); the cover-page
    parser infers the actual FY. PDF portfolios yield multiple parsed
    rows; standalone PDFs yield zero or one. Cross-FY duplicates from
    different portfolios are deduped on `fiscal_year` in this loop.

    Skipped URL years (download 404 or modern-header missing) are NOT
    silently substituted from any baseline -- they simply don't appear
    in the result.
    """
    stats: list[dict] = []
    seen_fys: set[int] = set()
    for fy in sorted(AVAILABLE_REPORT_YEARS, reverse=True):
        path = await download_report(client, fy, dest_dir)
        if not path:
            continue
        parsed_list = parse_table_1(path, fy)
        if not parsed_list:
            log.info("report_unparseable_layout", url_year=fy)
            await asyncio.sleep(0.5)
            continue
        for parsed in parsed_list:
            pf = parsed["fiscal_year"]
            if pf in seen_fys:
                # A more-recent URL already produced this FY; keep the
                # first (most recent) reading. This happens when, e.g.,
                # the FY2019 report appears both standalone in
                # p5241--2019.pdf AND inside the p5241--2020.pdf
                # portfolio.
                log.info(
                    "report_duplicate_fy_skipped",
                    fy=pf, url_year=fy, path=str(path),
                )
                continue
            seen_fys.add(pf)
            stats.append(parsed)
            log.info(
                "report_parsed", fy=pf, url_year=fy,
                total_awards=parsed.get("total_awards_count"),
                total_dollars=parsed.get("total_awards_dollars"),
            )
        await asyncio.sleep(0.5)
    log.info("annual_reports_complete", parsed=len(stats))
    return stats


# ------------------------------------------------------------------
# DB writer
# ------------------------------------------------------------------


def write_annual_stats(
    conn: sqlite3.Connection,
    parsed_stats: list[dict],
) -> int:
    """Write annual stats to the `irs_annual_stats` table.

    Idempotent via UNIQUE(fiscal_year, source_document). Only writes rows that
    came from PDF parses. There is no baseline pass.
    """
    count = 0
    for s in parsed_stats:
        conn.execute(
            """INSERT OR REPLACE INTO irs_annual_stats (
                fiscal_year, source_document, source_url,
                awards_a_count, awards_a_dollars, proceeds_a,
                awards_b_count, awards_b_dollars, proceeds_b,
                total_awards_paid_count, total_awards_paid_dollars,
                total_proceeds, awards_pct_total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                s["fiscal_year"],
                s["source_document"],
                s.get("source_url"),
                s.get("awards_a_count"),
                s.get("awards_a_dollars"),
                s.get("proceeds_a"),
                s.get("awards_b_count"),
                s.get("awards_b_dollars"),
                s.get("proceeds_b"),
                s.get("total_awards_count"),
                s.get("total_awards_dollars"),
                s.get("total_proceeds"),
                s.get("awards_pct_total"),
            ),
        )
        count += 1

    conn.commit()
    log.info("irs_annual_stats_written", rows=count)
    return count


async def _main():
    from pipeline.http_client import make_client

    dest_dir = Path(__file__).parent / "annual_reports"
    async with make_client(agency="IRS") as client:
        stats = await discover_all_reports(client, dest_dir)
    out = Path(__file__).parent / "_annual_stats_out.json"
    out.write_text(json.dumps(stats, indent=2, default=str), encoding="utf-8")
    print(f"saved {len(stats)} parsed annual reports to {out}")
    for s in stats:
        ta = s.get("total_awards_count")
        td = s.get("total_awards_dollars")
        tp = s.get("total_proceeds")
        print(
            f"  FY{s['fiscal_year']}: total_awards={ta}, "
            f"dollars={('$' + format(td, ',')) if td else 'NA'}, "
            f"proceeds={('$' + format(tp, ',')) if tp else 'NA'}"
        )


if __name__ == "__main__":
    asyncio.run(_main())
