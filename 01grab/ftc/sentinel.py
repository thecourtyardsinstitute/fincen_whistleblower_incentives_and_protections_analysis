"""FTC Consumer Sentinel Network Data Books -- annual aggregate ingestion.

Sentinel is the FTC's consumer-complaint clearinghouse: ~6.5M consumer reports
per year flow in from federal/state agencies, BBB, and direct consumer reports
at ReportFraud.ftc.gov. Reporters are CONSUMERS who lost money to scams (not
incentivized whistleblowers reporting securities fraud), so Sentinel is the
"no-incentive-program control case" against which SEC/CFTC/IRS tip volumes
can be benchmarked.

The FTC publishes the data three ways:
  - The PDF Annual Data Book
  - A ZIP of ~130 raw CSV files per year
  - Older years (CY2008-2016) only have XLSX/XLS workbooks

We ingest the ZIP-of-CSVs path (~120 KB per year) rather than parsing the PDF.
The CSVs carry the same numbers as the PDF tables and are trivially
machine-readable. The PDF URL is stored as the citable source.

Writes to wb.db (`ftc_sentinel_annual` + `ftc_sentinel_state_year` tables).
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from pipeline.http_client import fetch, make_client
from pipeline.logging_config import get_logger

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# URL discovery
# ---------------------------------------------------------------------------
SENTINEL_LANDING_PATTERNS = (
    "https://www.ftc.gov/reports/consumer-sentinel-network-data-book-{y}",
    "https://www.ftc.gov/reports/consumer-sentinel-network-data-book-january-december-{y}",
    "https://www.ftc.gov/enforcement/consumer-sentinel-network/reports/consumer-sentinel-network-data-book-{y}",
    "https://www.ftc.gov/reports/sentinel-cy{y}",
)

# Direct CSV-ZIP URLs (PDF for citation, ZIP for data).
SENTINEL_CSV_ZIP_URLS: dict[int, str] = {
    2024: "https://www.ftc.gov/system/files/ftc_gov/data/csn-data-book-2024-csv.zip",
    2023: "https://www.ftc.gov/system/files/ftc_gov/data/CSN-Data%20Book-2023.zip",
    2022: "https://www.ftc.gov/system/files/ftc_gov/documents/CSN-databook-2022-CSVs.zip",
    2021: "https://www.ftc.gov/system/files/ftc_gov/data/Consumer%20Sentinel%20Network%20Data%20Book%202021%20Zip%20Archive.zip",
    2020: "https://www.ftc.gov/system/files/documents/reports/consumer-sentinel-network-data-book-2020/databook_2020.zip",
    2019: "https://www.ftc.gov/system/files/attachments/data-sets/consumer_sentinel_data_book_2019_data.zip",
    2018: "https://www.ftc.gov/system/files/attachments/data-sets/consumer_sentinel_data_book_2018_data_1.zip",
    2017: "https://www.ftc.gov/system/files/attachments/consumer-sentinel-network-data-book-2017-inside-numbers/consumer_sentinel_data_book_2017_data.zip",
    2016: "https://www.ftc.gov/system/files/attachments/data-sets/csn_data_book_cy2016_0.xlsx",
    2015: "https://www.ftc.gov/system/files/attachments/data-sets/csn_data_book_cy2015_0.xlsx",
    2014: "https://www.ftc.gov/system/files/attachments/data-sets/csn_data_book_cy2014_0.xlsx",
    2013: "https://www.ftc.gov/system/files/attachments/data-sets/csn-data-book-cy-13_0.xlsx",
    2012: "https://www.ftc.gov/system/files/attachments/data-sets/csn-data-book-cy-12_0.xlsx",
    2011: "https://www.ftc.gov/system/files/attachments/data-sets/csn-data-book-cy-11.xls",
    2010: "https://www.ftc.gov/system/files/attachments/data-sets/csn-data-book-cy-10_0.xls",
}


def find_pdf_links(html: str) -> list[str]:
    return list(
        dict.fromkeys(
            re.findall(r'href=["\']([^"\']+\.pdf)["\']', html, flags=re.IGNORECASE)
        )
    )


def _abs(href: str) -> str:
    if href.startswith("http"):
        return href
    return "https://www.ftc.gov" + (href if href.startswith("/") else "/" + href)


async def discover_pdf_url(client: httpx.AsyncClient, year: int) -> str | None:
    """Visit each landing-page pattern until one returns 200 + contains a PDF link."""
    for pat in SENTINEL_LANDING_PATTERNS:
        landing = pat.format(y=year)
        try:
            r = await client.get(landing)
        except (httpx.HTTPError, OSError) as exc:
            log.warning("sentinel_landing_failed", year=year, url=landing, error=str(exc))
            continue
        if r.status_code != 200:
            continue
        pdfs = [_abs(p) for p in find_pdf_links(r.text)]
        if not pdfs:
            continue
        for p in pdfs:
            lower = p.lower()
            if any(tok in lower for tok in ("csn", "sentinel", "data-book", "data_book", "databook")):
                return p
        return pdfs[0]
    return None


# ---------------------------------------------------------------------------
# CSV bundle parsing
# ---------------------------------------------------------------------------
@dataclass
class SentinelAnnualRow:
    """One row per CY -- maps directly to ftc_sentinel_annual."""

    calendar_year: int
    pdf_url: str | None
    csv_zip_url: str | None
    file_format: str

    total_reports: int | None = None
    fraud_reports: int | None = None
    identity_theft_reports: int | None = None
    other_reports: int | None = None

    fraud_reports_with_loss: int | None = None
    pct_fraud_reports_with_loss: float | None = None
    total_fraud_loss_dollars: float | None = None
    median_fraud_loss_dollars: float | None = None

    n_categories: int | None = None
    n_states: int | None = None
    n_age_buckets: int | None = None
    n_payment_methods: int | None = None
    n_contact_methods: int | None = None
    n_metro_areas: int | None = None

    categories_json: str | None = None
    by_age_json: str | None = None
    by_payment_method_json: str | None = None
    by_contact_method_json: str | None = None
    by_military_json: str | None = None
    top_metropolitan_areas_json: str | None = None

    extracted_files: list[str] = field(default_factory=list)
    extraction_notes: list[str] = field(default_factory=list)


@dataclass
class SentinelStateRow:
    """One row per (CY, state) -- maps to ftc_sentinel_state_year."""

    calendar_year: int
    state: str
    fraud_reports: int | None = None
    fraud_reports_with_loss_pct: float | None = None
    fraud_total_loss_dollars: float | None = None
    fraud_median_loss_dollars: float | None = None
    fraud_reports_per_100k: float | None = None
    fraud_rank: int | None = None
    identity_theft_reports: int | None = None
    identity_theft_per_100k: float | None = None
    identity_theft_rank: int | None = None


# Helpers for cell-by-cell parsing.
_INT_PAT = re.compile(r"-?\d[\d,]*")
_DOLLAR_PAT = re.compile(r"\$\s*([\d,]+(?:\.\d+)?)")
_PCT_PAT = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def _strip(s: str | None) -> str | None:
    if s is None:
        return None
    s = s.strip().strip('"').strip()
    return s or None


def _to_int(s: str | None) -> int | None:
    """Parse '2,600,678' -> 2600678. Returns None for empty / non-numeric."""
    if s is None:
        return None
    s = _strip(s)
    if not s or s in ("-", "N/A"):
        return None
    m = _INT_PAT.search(s)
    if not m:
        return None
    try:
        return int(m.group(0).replace(",", ""))
    except ValueError:
        return None


def _to_dollar(s: str | None) -> float | None:
    """Parse '$12,537,194,708' or '$502M' or '$1,500' -> float dollars."""
    if s is None:
        return None
    s = _strip(s)
    if not s or s in ("-", "N/A"):
        return None
    m = re.search(r"\$\s*([\d,]+(?:\.\d+)?)\s*(M|B|million|billion)?", s, re.IGNORECASE)
    if not m:
        return None
    try:
        v = float(m.group(1).replace(",", ""))
    except ValueError:
        return None
    suffix = (m.group(2) or "").lower()
    if suffix.startswith("m"):
        v *= 1_000_000
    elif suffix.startswith("b"):
        v *= 1_000_000_000
    return v


def _to_pct(s: str | None) -> float | None:
    """Parse '38%' -> 38.0. Returns None for empty."""
    if s is None:
        return None
    s = _strip(s)
    if not s:
        return None
    m = _PCT_PAT.search(s)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Per-CSV extractors (CSV-ZIP format)
# ---------------------------------------------------------------------------
def _read_csv_rows(zf: zipfile.ZipFile, name: str) -> list[list[str]]:
    with zf.open(name) as f:
        raw = f.read()
    text = raw.decode("utf-8", errors="replace")
    return list(csv.reader(io.StringIO(text)))


def _find_csv_by_substring(zf: zipfile.ZipFile, *needles: str) -> str | None:
    needles_low = [n.lower() for n in needles]
    for name in zf.namelist():
        if not name.lower().endswith(".csv"):
            continue
        nlow = name.lower()
        if all(n in nlow for n in needles_low):
            return name
    return None


def _extract_headline_counts(zf: zipfile.ZipFile, year: int, row: SentinelAnnualRow) -> None:
    name = _find_csv_by_substring(zf, "Number_of_Reports_by_Type") or _find_csv_by_substring(
        zf, "Number of Reports by Type"
    )
    if not name:
        row.extraction_notes.append("number_of_reports_by_type_csv_not_found")
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    year_str = str(year)
    for r in rows:
        if not r or len(r) < 4:
            continue
        if r[0].strip() == year_str:
            row.fraud_reports = _to_int(r[1])
            row.identity_theft_reports = _to_int(r[2])
            row.other_reports = _to_int(r[3])
            if all(v is not None for v in (row.fraud_reports, row.identity_theft_reports, row.other_reports)):
                # NOTE: the "Number of Reports by Type" CSV carries ONLY the
                # fraud / identity-theft / other component counts -- it has NO
                # topline column. The FTC's *published* total (the "Sentinel took
                # in X reports" headline, shown only in the PDF by-year chart) is
                # NOT the arithmetic sum of these three buckets: it is a separately
                # de-duplicated count that runs ~0.1-0.5% BELOW the component sum
                # (e.g. CY2024 published topline 6,471,708 vs component-sum
                # 6,495,932; CY2018 2,994,483 vs 2,997,519). We therefore store the
                # component sum here but flag it explicitly so it is never silently
                # presented as the FTC headline figure. The authoritative topline
                # must be read from the PDF by-year chart in the FTC Consumer
                # Sentinel Network Data Book (the PDF Annual Data Book cited via
                # pdf_url).
                row.total_reports = (
                    row.fraud_reports + row.identity_theft_reports + row.other_reports
                )
                row.extraction_notes.append(
                    "total_reports_is_component_sum_not_ftc_published_topline"
                )
            break
    if row.total_reports is None:
        row.extraction_notes.append(f"year_{year_str}_row_not_found_in_number_of_reports")


def _extract_fraud_loss_aggregates(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    name = _find_csv_by_substring(zf, "Fraud_Reports_by_Amount_Lost") or _find_csv_by_substring(
        zf, "Fraud Reports by Amount Lost"
    )
    if not name:
        row.extraction_notes.append("fraud_amount_lost_csv_not_found")
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        first_lower = first.lower()
        if first_lower == "number of fraud reports" and len(r) > 1:
            v = _to_int(r[1])
            if v is not None and row.fraud_reports is None:
                row.fraud_reports = v
        elif first_lower == "reports with $ loss" and len(r) > 1:
            row.fraud_reports_with_loss = _to_int(r[1])
            if len(r) > 2:
                row.pct_fraud_reports_with_loss = _to_pct(r[2])
        elif first_lower == "total $ loss" and len(r) > 1:
            row.total_fraud_loss_dollars = _to_dollar(r[1])
        elif first_lower == "median $ loss" and len(r) > 1:
            row.median_fraud_loss_dollars = _to_dollar(r[1])


def _extract_categories(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    chosen = None
    for nm in zf.namelist():
        low = nm.lower()
        if not low.endswith(".csv"):
            continue
        if "report_categories.csv" in low and "detailed" not in low and "over_three" not in low:
            chosen = nm
            break
        if "report categories.csv" in low and "detailed" not in low and "over three" not in low:
            chosen = nm
            break
    if not chosen:
        row.extraction_notes.append("report_categories_csv_not_found")
        return
    rows = _read_csv_rows(zf, chosen)
    row.extracted_files.append(chosen)
    cats = []
    seen_header = False
    for r in rows:
        if not r or len(r) < 3:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() == "rank":
                seen_header = True
            continue
        rank = _to_int(first)
        if rank is None:
            continue
        cats.append({
            "rank": rank,
            "category": _strip(r[1]) or "",
            "n_reports": _to_int(r[2]),
            "pct": _to_pct(r[3]) if len(r) > 3 else None,
        })
    row.n_categories = len(cats)
    row.categories_json = json.dumps(cats, ensure_ascii=False) if cats else None


def _extract_by_age(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    name = _find_csv_by_substring(zf, "Frauds_and_Losses_by_Age") or _find_csv_by_substring(
        zf, "Frauds and Losses by Age"
    )
    if not name:
        row.extraction_notes.append("frauds_by_age_csv_not_found")
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    buckets = []
    seen_header = False
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() == "age range":
                seen_header = True
            continue
        if "percentages are based" in first.lower() or "source" in first.lower():
            break
        buckets.append({
            "age_range": first,
            "n_reports": _to_int(r[1] if len(r) > 1 else None),
            "pct": _to_pct(r[2] if len(r) > 2 else None),
            "total_dollars": _to_dollar(r[3] if len(r) > 3 else None),
            "median_dollars": _to_dollar(r[4] if len(r) > 4 else None),
            "pct_with_loss": _to_pct(r[5] if len(r) > 5 else None),
        })
    row.n_age_buckets = len(buckets)
    row.by_age_json = json.dumps(buckets, ensure_ascii=False) if buckets else None


def _extract_by_payment_method(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    name = _find_csv_by_substring(zf, "Fraud_Reports_by_Payment_Method") or _find_csv_by_substring(
        zf, "Fraud Reports by Payment Method"
    )
    if not name:
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    methods = []
    seen_header = False
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() == "payment method":
                seen_header = True
            continue
        if (
            first.lower().startswith("number of fraud reports")
            or first.lower().startswith("# of reports")
            or "source" in first.lower()
        ):
            break
        methods.append({
            "method": first,
            "n_reports": _to_int(r[1] if len(r) > 1 else None),
            "total_dollars": _to_dollar(r[2] if len(r) > 2 else None),
        })
    row.n_payment_methods = len(methods)
    row.by_payment_method_json = json.dumps(methods, ensure_ascii=False) if methods else None


def _extract_by_contact_method(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    name = _find_csv_by_substring(zf, "Fraud_Reports_by_Contact_Method") or _find_csv_by_substring(
        zf, "Fraud Reports by Contact Method"
    )
    if not name:
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    methods = []
    seen_header = False
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() == "contact method":
                seen_header = True
            continue
        if (
            first.lower().startswith("number of fraud reports")
            or first.lower().startswith("# of reports")
            or "source" in first.lower()
            or "other contact" in first.lower()
        ):
            break
        methods.append({
            "method": first,
            "n_reports": _to_int(r[1] if len(r) > 1 else None),
            "pct_of_with_method": _to_pct(r[2] if len(r) > 2 else None),
            "pct_with_loss": _to_pct(r[3] if len(r) > 3 else None),
            "total_dollars": _to_dollar(r[4] if len(r) > 4 else None),
            "median_dollars": _to_dollar(r[5] if len(r) > 5 else None),
        })
    row.n_contact_methods = len(methods)
    row.by_contact_method_json = json.dumps(methods, ensure_ascii=False) if methods else None


def _extract_top_metros(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    name = (
        _find_csv_by_substring(zf, "Metropolitan_Areas_Fraud_and_Other_Reports")
        or _find_csv_by_substring(zf, "Metropolitan Areas Fraud and Other Reports")
    )
    if not name:
        return
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    metros = []
    seen_header = False
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() == "rank":
                seen_header = True
            continue
        rank = _to_int(first)
        if rank is None:
            continue
        metro_name = _strip(r[1] if len(r) > 1 else None)
        per_100k = _to_int(r[2] if len(r) > 2 else None)
        n_reports = _to_int(r[3] if len(r) > 3 else None)
        if not metro_name or per_100k is None or n_reports is None:
            continue
        metros.append({
            "rank": rank, "metro": metro_name,
            "reports_per_100k": per_100k, "n_reports": n_reports,
        })
    row.n_metro_areas = len(metros)
    row.top_metropolitan_areas_json = json.dumps(metros, ensure_ascii=False) if metros else None


def _extract_military(zf: zipfile.ZipFile, row: SentinelAnnualRow) -> None:
    candidates = []
    for nm in zf.namelist():
        low = nm.lower()
        if low.endswith(".csv") and "military" in low and "consumer" in low and "identity" not in low:
            candidates.append(nm)
    if not candidates:
        return
    name = candidates[0]
    rows = _read_csv_rows(zf, name)
    row.extracted_files.append(name)
    out = []
    seen_header = False
    headers: list[str] = []
    for r in rows:
        if not r:
            continue
        first = (r[0] or "").strip()
        if not first:
            continue
        if not seen_header:
            if first.lower() in ("status", "service branch", "rank", "category"):
                headers = [(c or "").strip() for c in r]
                seen_header = True
            continue
        if "source" in first.lower():
            break
        rec = {}
        for i, c in enumerate(r):
            if i < len(headers):
                rec[headers[i] or f"col_{i}"] = (c or "").strip()
        out.append(rec)
    row.by_military_json = json.dumps(out, ensure_ascii=False) if out else None


_VALID_JURISDICTIONS = frozenset({
    "Alabama", "Alaska", "Arizona", "Arkansas", "California",
    "Colorado", "Connecticut", "Delaware", "District of Columbia", "Florida",
    "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana",
    "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine",
    "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi",
    "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
    "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin",
    "Wyoming",
    "Puerto Rico", "Guam", "Virgin Islands", "American Samoa", "Northern Mariana Islands",
})


def _extract_states(zf: zipfile.ZipFile, year: int) -> list[SentinelStateRow]:
    fraud_name = _find_csv_by_substring(zf, "State_Fraud_Reports_and_Losses")
    fraud_rank_name = _find_csv_by_substring(zf, "State_Rankings_Fraud_and_Other_Reports")
    id_rank_name = _find_csv_by_substring(zf, "State_Rankings_Identity_Theft_Reports")

    states: dict[str, SentinelStateRow] = {}

    def _get(state: str) -> SentinelStateRow:
        if state not in states:
            states[state] = SentinelStateRow(calendar_year=year, state=state)
        return states[state]

    if fraud_name:
        rows = _read_csv_rows(zf, fraud_name)
        seen_header = False
        for r in rows:
            if not r:
                continue
            first = (r[0] or "").strip()
            if not first:
                continue
            if not seen_header:
                if first.lower() == "state":
                    seen_header = True
                continue
            if "source" in first.lower():
                break
            if first not in _VALID_JURISDICTIONS:
                continue
            sr = _get(first)
            sr.fraud_reports = _to_int(r[1] if len(r) > 1 else None)
            sr.fraud_reports_with_loss_pct = _to_pct(r[2] if len(r) > 2 else None)
            sr.fraud_total_loss_dollars = _to_dollar(r[3] if len(r) > 3 else None)
            sr.fraud_median_loss_dollars = _to_dollar(r[4] if len(r) > 4 else None)

    if fraud_rank_name:
        rows = _read_csv_rows(zf, fraud_rank_name)
        seen_header = False
        for r in rows:
            if not r:
                continue
            first = (r[0] or "").strip()
            if not first:
                continue
            if not seen_header:
                if first.lower() == "rank":
                    seen_header = True
                continue
            if "source" in first.lower():
                break
            rank_v = _to_int(first)
            state = _strip(r[1] if len(r) > 1 else None)
            if rank_v is None or state is None or state not in _VALID_JURISDICTIONS:
                continue
            sr = _get(state)
            sr.fraud_rank = rank_v
            sr.fraud_reports_per_100k = _to_int(r[2] if len(r) > 2 else None)

    if id_rank_name:
        rows = _read_csv_rows(zf, id_rank_name)
        seen_header = False
        for r in rows:
            if not r:
                continue
            first = (r[0] or "").strip()
            if not first:
                continue
            if not seen_header:
                if first.lower() == "rank":
                    seen_header = True
                continue
            if "source" in first.lower():
                break
            rank_v = _to_int(first)
            state = _strip(r[1] if len(r) > 1 else None)
            if rank_v is None or state is None or state not in _VALID_JURISDICTIONS:
                continue
            sr = _get(state)
            sr.identity_theft_rank = rank_v
            sr.identity_theft_per_100k = _to_int(r[2] if len(r) > 2 else None)
            sr.identity_theft_reports = _to_int(r[3] if len(r) > 3 else None)

    return list(states.values())


def parse_sentinel_zip(
    zip_bytes: bytes, year: int, pdf_url: str | None, zip_url: str,
) -> tuple[SentinelAnnualRow, list[SentinelStateRow]]:
    """Pure parser: ZIP bytes -> (one SentinelAnnualRow, [SentinelStateRow])."""
    row = SentinelAnnualRow(
        calendar_year=year, pdf_url=pdf_url, csv_zip_url=zip_url, file_format="csv_zip",
    )
    zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    _extract_headline_counts(zf, year, row)
    _extract_fraud_loss_aggregates(zf, row)
    _extract_categories(zf, row)
    _extract_by_age(zf, row)
    _extract_by_payment_method(zf, row)
    _extract_by_contact_method(zf, row)
    _extract_top_metros(zf, row)
    _extract_military(zf, row)
    states = _extract_states(zf, year)
    row.n_states = len(states)
    return row, states


async def fetch_year(
    client: httpx.AsyncClient, year: int, zip_url: str,
) -> tuple[int, bytes | None]:
    try:
        r = await fetch(client, zip_url, agency="FTC")
        return year, r.content
    except (httpx.HTTPError, OSError) as exc:
        log.warning("sentinel_dl_failed", year=year, url=zip_url, error=str(exc))
        return year, None


def is_zip(content: bytes) -> bool:
    return len(content) >= 4 and content[:2] == b"PK"


async def ingest_years(
    years: list[int], *, client: httpx.AsyncClient | None = None,
) -> tuple[list[SentinelAnnualRow], list[SentinelStateRow]]:
    """Download + parse the requested years."""
    own_client = client is None
    if own_client:
        client = make_client(agency="FTC")
    annual_rows: list[SentinelAnnualRow] = []
    state_rows: list[SentinelStateRow] = []
    try:
        for y in years:
            zip_url = SENTINEL_CSV_ZIP_URLS.get(y)
            if zip_url is None:
                annual_rows.append(SentinelAnnualRow(
                    calendar_year=y, pdf_url=None, csv_zip_url=None,
                    file_format="unknown",
                    extraction_notes=[f"no_url_in_table_for_cy{y}"],
                ))
                continue
            pdf_url = await discover_pdf_url(client, y)
            _, content = await fetch_year(client, y, zip_url)
            if content is None:
                annual_rows.append(SentinelAnnualRow(
                    calendar_year=y, pdf_url=pdf_url, csv_zip_url=zip_url,
                    file_format="csv_zip" if zip_url.endswith(".zip") else "xlsx",
                    extraction_notes=[f"download_failed_for_cy{y}"],
                ))
                continue
            if zip_url.lower().endswith(".zip") and is_zip(content):
                row, states = parse_sentinel_zip(content, y, pdf_url, zip_url)
                annual_rows.append(row)
                state_rows.extend(states)
                log.info(
                    "sentinel_year_extracted",
                    year=y, total_reports=row.total_reports,
                    fraud_reports=row.fraud_reports,
                    fraud_loss=row.total_fraud_loss_dollars,
                    n_states=row.n_states, n_categories=row.n_categories,
                )
            else:
                fmt = "xlsx" if zip_url.lower().endswith(".xlsx") else "xls"
                annual_rows.append(SentinelAnnualRow(
                    calendar_year=y, pdf_url=pdf_url, csv_zip_url=zip_url,
                    file_format=fmt,
                    extraction_notes=[f"{fmt}_parsing_not_implemented"],
                ))
            await asyncio.sleep(0.3)
    finally:
        if own_client and client is not None:
            await client.aclose()
    return annual_rows, state_rows


def write_to_db(conn, annual_rows: list[SentinelAnnualRow],
                state_rows: list[SentinelStateRow]) -> tuple[int, int]:
    """Insert / replace rows. Schema must already exist in `conn`."""
    n_a = 0
    for row in annual_rows:
        conn.execute(
            """INSERT OR REPLACE INTO ftc_sentinel_annual (
                calendar_year, pdf_url, csv_zip_url, file_format,
                total_reports, fraud_reports, identity_theft_reports, other_reports,
                fraud_reports_with_loss, pct_fraud_reports_with_loss,
                total_fraud_loss_dollars, median_fraud_loss_dollars,
                n_categories, n_states, n_age_buckets, n_payment_methods,
                n_contact_methods, n_metro_areas,
                categories_json, by_age_json, by_payment_method_json,
                by_contact_method_json, by_military_json, top_metropolitan_areas_json,
                extracted_files_json, extraction_notes_json
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                row.calendar_year, row.pdf_url, row.csv_zip_url, row.file_format,
                row.total_reports, row.fraud_reports, row.identity_theft_reports, row.other_reports,
                row.fraud_reports_with_loss, row.pct_fraud_reports_with_loss,
                row.total_fraud_loss_dollars, row.median_fraud_loss_dollars,
                row.n_categories, row.n_states, row.n_age_buckets, row.n_payment_methods,
                row.n_contact_methods, row.n_metro_areas,
                row.categories_json, row.by_age_json, row.by_payment_method_json,
                row.by_contact_method_json, row.by_military_json, row.top_metropolitan_areas_json,
                json.dumps(row.extracted_files, ensure_ascii=False),
                json.dumps(row.extraction_notes, ensure_ascii=False),
            ),
        )
        n_a += 1
    n_s = 0
    for sr in state_rows:
        conn.execute(
            """INSERT OR REPLACE INTO ftc_sentinel_state_year (
                calendar_year, state,
                fraud_reports, fraud_reports_with_loss_pct,
                fraud_total_loss_dollars, fraud_median_loss_dollars,
                fraud_reports_per_100k, fraud_rank,
                identity_theft_reports, identity_theft_per_100k, identity_theft_rank
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                sr.calendar_year, sr.state,
                sr.fraud_reports, sr.fraud_reports_with_loss_pct,
                sr.fraud_total_loss_dollars, sr.fraud_median_loss_dollars,
                sr.fraud_reports_per_100k, sr.fraud_rank,
                sr.identity_theft_reports, sr.identity_theft_per_100k, sr.identity_theft_rank,
            ),
        )
        n_s += 1
    conn.commit()
    return n_a, n_s


async def main_async(years: list[int] | None = None) -> int:
    from pipeline.constants import DB_PATH
    from pipeline.db import get_connection

    if years is None:
        years = [2022, 2023, 2024]

    db_path = DB_PATH
    log.info("sentinel_ingest_start", years=years, db_path=str(db_path))

    annual_rows, state_rows = await ingest_years(years)
    conn = get_connection(db_path)
    # Ensure schema exists.
    schema_path = Path(__file__).resolve().parents[2] / "02build" / "schema.sql"
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    n_a, n_s = write_to_db(conn, annual_rows, state_rows)
    conn.close()

    print(f"\nIngested {n_a} annual rows, {n_s} state-year rows to {db_path}")
    for row in annual_rows:
        if row.total_reports is None:
            print(f"\nCY {row.calendar_year}: total_reports=None")
            continue
        print(
            f"\nCY {row.calendar_year}: total_reports={row.total_reports:,}\n"
            f"  fraud={row.fraud_reports:,}; id_theft={row.identity_theft_reports:,}; "
            f"other={row.other_reports:,}"
        )
        if row.total_fraud_loss_dollars:
            print(
                f"  total_fraud_loss=${row.total_fraud_loss_dollars:,.0f}; "
                f"median=${row.median_fraud_loss_dollars:,.0f}; "
                f"pct_with_loss={row.pct_fraud_reports_with_loss}%"
            )
        if row.extraction_notes:
            print(f"  notes: {row.extraction_notes}")
    return 0


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Ingest FTC Consumer Sentinel Data Books")
    parser.add_argument(
        "--years", nargs="+", type=int, default=None,
        help="Calendar years to ingest. Default: [2022,2023,2024].",
    )
    args = parser.parse_args()
    return asyncio.run(main_async(args.years))


if __name__ == "__main__":
    sys.exit(main())
