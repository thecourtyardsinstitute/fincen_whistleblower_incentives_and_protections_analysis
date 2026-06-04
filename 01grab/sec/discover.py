"""SEC discovery: fetch the listing page and emit a structured manifest.

Each row in the listing page tells us EVERYTHING needed for downstream
classification BEFORE we open the PDF:

  - month-year band
  - anchor date (authoritative document date)
  - anchor label (authoritative doc_type and single/aggregate classification)
  - PDF URL

Hard rule: do NOT modify the listing label values. They are the ground truth.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import unquote, urljoin

import httpx
from bs4 import BeautifulSoup
from dateutil import parser as dateparser

from pipeline.text_utils import federal_fiscal_year
from pipeline.user_agent import USER_AGENT

LISTING_URL = (
    "https://www.sec.gov/enforcement-litigation/whistleblower-program/"
    "final-orders-whistleblower-award-determinations"
)

# Maps the listing anchor text to (doc_type, single_or_aggregate).
# These six values are the only doc_types the SEC pipeline emits.
LABEL_MAP: dict[str, tuple[str, str]] = {
    "Award Order (PDF)":               ("award_single",   "single"),
    "Award Order":                     ("award_single",   "single"),
    "Denial Order (PDF)":              ("denial_single",  "single"),
    "Denial order (PDF)":              ("denial_single",  "single"),
    "Award Orders (PDF)":              ("award_aggregate", "aggregate"),
    "Denial Orders (PDF)":             ("denial_aggregate", "aggregate"),
    "Denial Orders":                   ("denial_aggregate", "aggregate"),
    "Award and Denial Order (PDF)":    ("mixed",          "aggregate"),
    "Award and Denial Orders (PDF)":   ("mixed",          "aggregate"),
    "Order Barring Claimant (PDF)":    ("barring",        "single"),
}


@dataclass
class ListingRow:
    """One row from the SEC listing table."""

    month_year_text: str                # e.g. 'October 2025'
    anchor_date_text: str               # e.g. 'Oct. 31, 2025'
    anchor_label: str                   # e.g. 'Denial Orders (PDF)'
    pdf_url: str                        # absolute URL

    # Derived (filled by parse_row()):
    order_date: date | None = None
    fiscal_year: int | None = None
    doc_type: str | None = None
    single_or_aggregate: str | None = None
    source_id: str | None = None        # filename stem (URL-decoded)
    pdf_filename: str | None = None     # the on-disk filename
    warnings: list[str] = field(default_factory=list)


def _filename_from_url(url: str) -> str:
    """URL-decode and return the last path component as on-disk filename."""
    return unquote(url.rsplit("/", 1)[-1])


def parse_row(row: ListingRow) -> ListingRow:
    """Fill the derived fields on a ListingRow.

    Records unknown anchor labels as warnings (no silent classification).
    """
    label = row.anchor_label.strip()
    if label not in LABEL_MAP:
        row.warnings.append(f"unknown_label:{label!r}")
    else:
        row.doc_type, row.single_or_aggregate = LABEL_MAP[label]

    try:
        d = dateparser.parse(row.anchor_date_text).date()
        row.order_date = d
        row.fiscal_year = federal_fiscal_year(d)
    except (ValueError, TypeError) as e:
        row.warnings.append(f"date_parse_error:{e}")

    fname = _filename_from_url(row.pdf_url)
    row.pdf_filename = fname
    row.source_id = fname[:-4] if fname.lower().endswith(".pdf") else fname

    return row


def fetch_listing_html(client: httpx.Client) -> str:
    resp = client.get(LISTING_URL, timeout=30.0)
    resp.raise_for_status()
    return resp.text


def parse_listing(html: str) -> list[ListingRow]:
    """Parse the listing HTML into one ListingRow per <a href="*.pdf">.

    The live SEC table is a flat two-column grid: `Date | Orders`, one PDF
    anchor per row. `td[0]` is the authoritative document date; the PDF anchor
    lives in `td[1]` and its link text is the authoritative doc_type label.
    A row may legitimately carry more than one PDF anchor (an aggregate date
    that publishes both an award-orders and a denial-orders file); each anchor
    becomes its own ListingRow sharing the row's date.

    A row must have at least one `<td>` (the date) and at least one PDF anchor;
    rows without a PDF anchor (section headers, spacers) are skipped — never a
    silent drop of a real listing entry, since every dropped row provably has
    no PDF link.
    """
    soup = BeautifulSoup(html, "html.parser")
    rows: list[ListingRow] = []
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if not tds:
            continue
        pdf_anchors = [
            a for a in tr.find_all("a", href=True)
            if a["href"].lower().endswith(".pdf")
        ]
        if not pdf_anchors:
            continue
        # The date is the first cell; the label comes from each anchor's text.
        anchor_date = tds[0].get_text(strip=True)
        for a in pdf_anchors:
            href: str = a["href"]
            url = href if href.startswith("http") else urljoin(LISTING_URL, href)
            label = a.get_text(strip=True)
            rows.append(
                ListingRow(
                    month_year_text=anchor_date,
                    anchor_date_text=anchor_date,
                    anchor_label=label,
                    pdf_url=url,
                )
            )
    return [parse_row(r) for r in rows]


def dedup_by_url(rows: Iterable[ListingRow]) -> list[ListingRow]:
    """Some PDFs appear twice in the listing. Keep first; record dup count."""
    seen: dict[str, ListingRow] = {}
    for r in rows:
        if r.pdf_url not in seen:
            seen[r.pdf_url] = r
        else:
            seen[r.pdf_url].warnings.append("duplicate_listing_row")
    return list(seen.values())


def discover(client: httpx.Client | None = None) -> list[ListingRow]:
    """End-to-end discovery: fetch listing page -> parsed manifest.

    One canonical path. No fallbacks.
    """
    own_client = False
    if client is None:
        client = httpx.Client(
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
            timeout=30.0,
        )
        own_client = True
    try:
        html = fetch_listing_html(client)
        rows = parse_listing(html)
        return dedup_by_url(rows)
    finally:
        if own_client:
            client.close()


if __name__ == "__main__":
    import json
    import sys
    from collections import Counter

    rows = discover()
    by_type = Counter(r.doc_type for r in rows)
    by_fy = Counter(r.fiscal_year for r in rows)
    unknown = [r for r in rows if r.doc_type is None]
    print(f"discovered {len(rows)} rows", file=sys.stderr)
    print(f"by_type: {dict(by_type)}", file=sys.stderr)
    print(f"by_fy: {dict(sorted(by_fy.items()))}", file=sys.stderr)
    print(f"unknown labels: {len(unknown)}", file=sys.stderr)
    if unknown:
        for r in unknown[:5]:
            print(f"  {r.anchor_label!r} -> {r.pdf_url}", file=sys.stderr)

    print(json.dumps([
        {
            "url": r.pdf_url,
            "label": r.anchor_label,
            "date": r.order_date.isoformat() if r.order_date else None,
            "fy": r.fiscal_year,
            "doc_type": r.doc_type,
            "single_or_aggregate": r.single_or_aggregate,
            "source_id": r.source_id,
            "warnings": r.warnings,
        }
        for r in rows[:5]
    ], indent=2))
