"""OSHA whistleblower aggregate-stats parser (whistleblowers.gov/factsheets_page/statistics).

Uses BeautifulSoup.find_all(['td','th']) per <tr> so the statute cell (which
is a <th>, not a <td>) lands at index 0 like every other cell.

Discovery-driven year polling: scrapes the index page for FY links rather
than hard-coding `FY2023`, then probes `last+1` and `last+2` for late
publications.

Normalises `EPA1`/`EPA2` and `OSHA/1904` variants (suffixes drift across
tables on the same page).
"""

from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup

from pipeline.logging_config import get_logger
from pipeline.user_agent import USER_AGENT

log = get_logger(__name__)

INDEX_URL = "https://www.whistleblowers.gov/factsheets_page/statistics"
FY_URL_TEMPLATE = "https://www.whistleblowers.gov/factsheets_page/statistics/FY{year}"
HEADERS = {"User-Agent": USER_AGENT}

_FY_LINK = re.compile(r"/factsheets_page/statistics/FY(\d{4})", re.IGNORECASE)
_FY_HEADER = re.compile(r"FY\s*(\d{4})", re.IGNORECASE)


def _parse_int(s: str) -> int | None:
    """Coerce a cell into an int. 'N/A' / '-' / blank -> None.

    Returns None (not 0) so the schema's nullable column can distinguish
    "not reported" from "real zero".
    """
    s = s.strip().replace(",", "")
    if not s or s.upper() in {"N/A", "NA", "-", "--"}:
        return None
    try:
        return int(s)
    except ValueError:
        digits = re.sub(r"[^\d]", "", s)
        return int(digits) if digits else None


def _normalise_statute(raw: str) -> str:
    """Normalise statute label drift across tables on the same page.

    Collapses EPA1 / EPA2 to EPA, OSHA/1904 to OSHA. Other statutes pass
    through unchanged.
    """
    s = re.sub(r"\s+", " ", raw).strip()
    upper = s.upper()
    if "EPA" in upper:
        return "EPA"
    if "OSHA" in upper or "1904" in upper:
        return "OSHA"
    return s


def _find_table(soup: BeautifulSoup, caption_substr: str):
    needle = caption_substr.lower()
    for tbl in soup.find_all("table"):
        cap = tbl.find("caption")
        if cap and needle in cap.get_text(" ", strip=True).lower():
            return tbl
    return None


def _parse_two_col_table(table) -> dict[tuple[int, str], int | None]:
    """Parse a Docketed Cases Received / Completed table.

    Output: {(fiscal_year, statute_code): int | None}.
    """
    out: dict[tuple[int, str], int | None] = {}
    rows = table.find_all("tr")
    if not rows:
        return out

    header_cells = rows[0].find_all(["td", "th"])
    fy_labels = [c.get_text(strip=True) for c in header_cells]
    fiscal_years: list[int | None] = []
    for label in fy_labels:
        m = _FY_HEADER.search(label)
        fiscal_years.append(int(m.group(1)) if m else None)

    for row in rows[1:]:
        cells = row.find_all(["td", "th"])
        if len(cells) < 2:
            continue
        statute_raw = cells[0].get_text(" ", strip=True)
        if not statute_raw or statute_raw.lower() in {"total", "statute"}:
            continue
        statute = _normalise_statute(statute_raw)

        for col_idx, cell in enumerate(cells[1:], start=1):
            fy = fiscal_years[col_idx] if col_idx < len(fiscal_years) else None
            if fy is None:
                continue
            out[(fy, statute)] = _parse_int(cell.get_text(" ", strip=True))

    return out


def _parse_determination_table(fy: int, table) -> dict[tuple[int, str], dict]:
    """Parse a per-FY Complaint Determinations table.

    Expects 7 numeric columns per statute row:
      Merit | Settled | Settled Other | Dismissed | Kick-Out | Withdrawn | Total
    """
    out: dict[tuple[int, str], dict] = {}
    rows = table.find_all("tr")
    if len(rows) < 3:
        return out

    for row in rows[2:]:
        cells = row.find_all(["td", "th"])
        if len(cells) < 7:
            continue
        statute_raw = cells[0].get_text(" ", strip=True)
        if not statute_raw or statute_raw.lower() in {
            "total", "statute", "merit", "settled", "settled other",
        }:
            continue
        statute = _normalise_statute(statute_raw)

        merit = _parse_int(cells[1].get_text(" ", strip=True))
        settled_osha = _parse_int(cells[2].get_text(" ", strip=True))
        settled_other = _parse_int(cells[3].get_text(" ", strip=True))
        dismissed = _parse_int(cells[4].get_text(" ", strip=True))
        kick_out = _parse_int(cells[5].get_text(" ", strip=True))
        withdrawn = _parse_int(cells[6].get_text(" ", strip=True))
        printed_total = _parse_int(cells[7].get_text(" ", strip=True)) if len(cells) > 7 else None

        # Component sum only fires when all components are non-None.
        components = [merit, settled_osha, settled_other, dismissed, kick_out, withdrawn]
        computed_total = sum(c for c in components if c is not None) if all(
            c is not None for c in components
        ) else None
        total = printed_total if printed_total is not None else computed_total

        out[(fy, statute)] = {
            "merit_findings": merit,
            "settled_osha": settled_osha,
            "settled_other": settled_other,
            "dismissed": dismissed,
            "kick_out": kick_out,
            "withdrawn": withdrawn,
            "total_determinations": total,
            "computed_vs_printed_match": (
                None
                if (printed_total is None or computed_total is None)
                else int(printed_total == computed_total)
            ),
        }

    return out


def parse_page(html: str) -> dict:
    """Parse an FY{YYYY} statistics page into the canonical dict shape."""
    soup = BeautifulSoup(html, "html.parser")

    received_table = _find_table(soup, "docketed cases received")
    completed_table = _find_table(soup, "docketed cases completed")

    cases_received = _parse_two_col_table(received_table) if received_table else {}
    cases_completed = _parse_two_col_table(completed_table) if completed_table else {}

    determinations: dict[tuple[int, str], dict] = {}
    for tbl in soup.find_all("table"):
        cap = tbl.find("caption")
        if not cap:
            continue
        cap_text = cap.get_text(" ", strip=True)
        m = re.search(r"Complaint Determinations.*?FY\s*(\d{4})", cap_text, re.IGNORECASE)
        if not m:
            continue
        fy = int(m.group(1))
        determinations.update(_parse_determination_table(fy, tbl))

    return {
        "cases_received": cases_received,
        "cases_completed": cases_completed,
        "determinations": determinations,
    }


def discover_published_years() -> list[int]:
    """Scrape the parent index for published FY links + probe last+1 / last+2."""
    years: set[int] = set()
    try:
        r = httpx.get(INDEX_URL, headers=HEADERS, follow_redirects=True, timeout=30)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            m = _FY_LINK.search(a["href"])
            if m:
                years.add(int(m.group(1)))
        log.info("discover_years_index", linked=sorted(years))
    except httpx.HTTPError as exc:
        log.warning("discover_years_index_failed", error=str(exc))

    if years:
        last = max(years)
        for probe_year in (last + 1, last + 2):
            probe_url = FY_URL_TEMPLATE.format(year=probe_year)
            try:
                r = httpx.head(probe_url, headers=HEADERS, follow_redirects=True, timeout=15)
                if r.status_code == 200:
                    years.add(probe_year)
                    log.info("discover_year_probe_hit", year=probe_year)
                else:
                    log.info("discover_year_probe_miss", year=probe_year, status=r.status_code)
            except httpx.HTTPError as exc:
                log.warning("discover_year_probe_error", year=probe_year, error=str(exc))

    return sorted(years)


def fetch_year(fiscal_year: int) -> str:
    """Fetch the raw HTML for a single FY statistics page."""
    url = FY_URL_TEMPLATE.format(year=fiscal_year)
    r = httpx.get(url, headers=HEADERS, follow_redirects=True, timeout=30)
    r.raise_for_status()
    log.info("fetch_year_ok", year=fiscal_year, size=len(r.text))
    return r.text


def fetch_and_parse_all() -> dict:
    """Discover, fetch, and parse the union of all linked FY pages.

    Each year page contains the full multi-year history. We pick the *highest*
    FY page as the authoritative source.
    """
    years = discover_published_years()
    if not years:
        raise RuntimeError("No FY statistics pages discoverable")

    latest = max(years)
    html = fetch_year(latest)
    parsed = parse_page(html)
    parsed["source_year"] = latest
    parsed["discovered_years"] = years
    return parsed


if __name__ == "__main__":
    from pipeline.logging_config import setup_logging
    setup_logging()
    data = fetch_and_parse_all()
    print(f"Source year (latest published): FY{data['source_year']}")
    print(f"Discovered FY pages: {data['discovered_years']}")
    print(f"cases_received entries:  {len(data['cases_received'])}")
    print(f"cases_completed entries: {len(data['cases_completed'])}")
    print(f"determination entries:   {len(data['determinations'])}")
    for stat in ("AMLA", "SOX", "CFPA", "TFA"):
        rec = {fy: v for (fy, s), v in data["cases_received"].items() if s == stat}
        comp = {fy: v for (fy, s), v in data["cases_completed"].items() if s == stat}
        print(f"  {stat:5s} received={rec} completed={comp}")
