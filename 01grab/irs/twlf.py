"""TWLF (Tax Whistleblowers Legal Forum) scraper.

Source: https://twlfusa.com/ustaxcourtcases

TWLF is a static HTML page maintained by a tax-whistleblower law firm. The
page lists significant U.S. Tax Court whistleblower opinions with: case name,
docket number, date, holding summary, and an attorney-hosted PDF link
(at https://twlfusa.com/s/<filename>.pdf).

The page is static HTML; we parse with BeautifulSoup.

Schema produced per case:
  - source_id: docket number (e.g. "21276-13W") or generated id if not found
  - petitioner_name
  - document_date (best-effort from holding text)
  - pdf_url (real -- https://twlfusa.com/s/*.pdf)
  - holding_summary (attorney-curated)
  - twlf_pdf_filename
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from pipeline.logging_config import get_logger

log = get_logger(__name__)

TWLF_URL = "https://twlfusa.com/ustaxcourtcases"
TWLF_BASE = "https://twlfusa.com"

_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def parse_twlf_html(html: str) -> list[dict]:
    """Parse TWLF cases from the page HTML.

    Strategy: each PDF link <a href="/s/*.pdf"> has a parent <li> or <p> whose
    full text contains the holding summary. Walk all PDF links and reconstruct
    the case entry from the surrounding text.
    """
    soup = BeautifulSoup(html, "html.parser")
    cases: list[dict] = []
    seen_hrefs: set[str] = set()

    for a in soup.find_all("a"):
        href = (a.get("href") or "").strip()
        if not href or ".pdf" not in href.lower():
            continue
        if href in seen_hrefs:
            continue
        seen_hrefs.add(href)

        pdf_url = href if href.startswith("http") else f"{TWLF_BASE}{href}"

        parent = a.find_parent(["li", "p", "div"])
        if not parent:
            continue
        ctx = parent.get_text(separator=" ", strip=True)
        link_text = a.get_text(separator=" ", strip=True)

        docket = _parse_docket(ctx)
        petitioner = _parse_petitioner(ctx, link_text)
        document_date = _parse_date(ctx)
        holding = _parse_holding(ctx)
        citation = _parse_citation(ctx)

        twlf_filename = href.rsplit("/", 1)[-1]
        # Use docket as source_id when present (matches the CL convention);
        # otherwise use the TWLF filename for cross-source uniqueness.
        # When joining TWLF and CL across the same case, both will share the
        # same docket string.
        source_id = docket if docket else f"twlf:{twlf_filename}"

        cases.append({
            "source_id": source_id,
            "docket_number": docket,
            "petitioner_name": petitioner.strip() if petitioner else None,
            "document_date": document_date,
            "pdf_url": pdf_url,
            "twlf_pdf_filename": twlf_filename,
            "twlf_citation": citation,
            "twlf_holding": holding,
            "twlf_context": ctx[:1500],
            "discovery_source": "twlf",
            "is_whistleblower_cl": True,  # TWLF is curated whistleblower-only
        })

    log.info(
        "twlf_parsed",
        total_cases=len(cases),
        with_docket=sum(1 for c in cases if c["docket_number"]),
        with_date=sum(1 for c in cases if c["document_date"]),
        with_citation=sum(1 for c in cases if c["twlf_citation"]),
        with_holding=sum(1 for c in cases if c["twlf_holding"]),
    )
    return cases


def _parse_docket(ctx: str) -> str | None:
    """Extract docket number -- prefer "Docket No. NNNN-NNX" form."""
    m = re.search(r"Docket\s*(?:Nos?\.?)?\s*(\d+-\d+[A-Z]?)\b", ctx, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    m = re.search(r"\b(\d+-\d+W)\b", ctx, re.IGNORECASE)
    if m:
        return m.group(1).upper()
    return None


def _parse_petitioner(ctx: str, link_text: str) -> str | None:
    name_match = re.search(
        r"((?:Whistleblower\s+\d+-\d+W|[A-Z][A-Za-z\.'-]+(?:\s+\d+)?(?:\s+&\s+[A-Z][A-Za-z'-]+)?)"
        r"\s+v(?:s?\.?|\.)?\s+Comm(?:issioner|'r))",
        link_text + " " + ctx, re.IGNORECASE,
    )
    if name_match:
        return name_match.group(1)
    return link_text.split(",")[0] if link_text else None


def _parse_date(ctx: str) -> str | None:
    """Extract '(October 6, 2014)' / 'August 3, 2016' to ISO YYYY-MM-DD."""
    month_pat = "|".join(_MONTHS)
    m = re.search(rf"\b({month_pat})\s+(\d{{1,2}}),\s+(\d{{4}})", ctx)
    if not m:
        return None
    month_name, day, year = m.group(1), int(m.group(2)), int(m.group(3))
    mn = _MONTHS.index(month_name) + 1
    return f"{year:04d}-{mn:02d}-{day:02d}"


def _parse_holding(ctx: str) -> str | None:
    """Extract 'Holding: ...' text. Multi-line tolerant."""
    m = re.search(r"Holding[s]?\s*[:\.–—\-]?\s*(.+)", ctx)
    return m.group(1).strip() if m else None


def _parse_citation(ctx: str) -> str | None:
    """Extract citation like '147 T.C. No. 4' or 'T.C. Memo. 2014-157'."""
    cite_full = re.search(r"\b(\d{3})\s+T\.?C\.?\s+No\.?\s+(\d+)\b", ctx)
    if cite_full:
        return f"{cite_full.group(1)} T.C. No. {cite_full.group(2)}"
    cite_memo = re.search(r"T\.?C\.?\s+Memo\.?\s+(\d{4}-\d+)\b", ctx)
    if cite_memo:
        return f"T.C. Memo. {cite_memo.group(1)}"
    return None


async def discover(client: httpx.AsyncClient) -> list[dict]:
    """Fetch TWLF page and parse all listed Tax Court cases."""
    log.info("twlf_fetching", url=TWLF_URL)
    resp = await client.get(TWLF_URL, timeout=30.0)
    resp.raise_for_status()
    html = resp.text
    log.info("twlf_fetched", bytes=len(html), status=resp.status_code)

    cases = parse_twlf_html(html)
    if not cases:
        raise RuntimeError(
            "TWLF returned 0 parseable cases; HTML structure may have changed"
        )
    return cases


async def _main():
    from pipeline.http_client import make_client

    async with make_client(agency="IRS") as client:
        cases = await discover(client)
    out = Path(__file__).parent / "_twlf_discover_out.json"
    out.write_text(json.dumps(cases, indent=2, default=str), encoding="utf-8")
    print(f"saved {len(cases)} TWLF cases to {out}")
    print(f"with docket: {sum(1 for c in cases if c['docket_number'])}")
    print(f"with date: {sum(1 for c in cases if c['document_date'])}")
    print(f"with citation: {sum(1 for c in cases if c['twlf_citation'])}")


if __name__ == "__main__":
    asyncio.run(_main())
