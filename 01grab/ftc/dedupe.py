"""Merge HTML and CSV records into one row per case.

Match key: normalized matter_number. Merge policy when both present:

- defendants_long_title : HTML > CSV
- case_status           : HTML > CSV
- case_type             : HTML tag-based > CSV file-based
- bureau                : HTML tag-based > CSV file-based
- enforcement_type      : prefer HTML's Drupal field; fall back to CSV
- federal_court         : HTML only
- tags_json             : HTML only
- industry              : CSV only
- filing_date           : CSV MatterEnforcementDate > HTML article:published_time
- press_release_url     : HTML > CSV
- n_documents           : HTML only

Rows without a matter_number from either side pass through unchanged.
"""

from __future__ import annotations

from typing import Any

from pipeline.logging_config import get_logger

log = get_logger(__name__)


def _coalesce(*values: Any) -> Any:
    for v in values:
        if v is not None and v != "":
            return v
    return None


def merge_one(html_row: dict | None, csv_row: dict | None) -> dict | None:
    """Merge a HTML-source row and a CSV-source row for the same matter_number."""
    if html_row is None and csv_row is None:
        return None
    if html_row is None:
        return dict(csv_row)
    if csv_row is None:
        return dict(html_row)

    merged = {
        "source": "html+" + csv_row["source"],
        "source_url": html_row["source_url"],
        "slug": html_row["slug"],
        "matter_number": _coalesce(html_row["matter_number"], csv_row["matter_number"]),
        "matter_number_raw": _coalesce(
            html_row["matter_number_raw"], csv_row["matter_number_raw"]
        ),
        "docket_number": html_row["docket_number"],
        "case_name": _coalesce(html_row["case_name"], csv_row["case_name"]),
        "defendants_long_title": html_row["defendants_long_title"],
        "case_status": html_row["case_status"],
        "enforcement_type": _coalesce(html_row["enforcement_type"], csv_row["enforcement_type"]),
        "federal_court": html_row["federal_court"],
        "bureau": html_row["bureau"] if html_row["bureau"] != "Unknown" else csv_row["bureau"],
        "case_type": (
            html_row["case_type"]
            if html_row["case_type"] not in ("unknown", None)
            else csv_row["case_type"]
        ),
        "filing_date": _coalesce(csv_row["filing_date"], html_row["filing_date"]),
        "filing_date_source": (
            "csv_matter_enforcement_date"
            if csv_row["filing_date"]
            else html_row["filing_date_source"]
        ),
        "fiscal_year": _coalesce(csv_row["fiscal_year"], html_row["fiscal_year"]),
        "industry": csv_row["industry"],
        "tags_json": html_row["tags_json"],
        "press_release_url": _coalesce(
            html_row["press_release_url"], csv_row["press_release_url"]
        ),
        "press_release_title": html_row["press_release_title"],
        "n_documents": html_row["n_documents"],
    }
    return merged


def merge_all(html_rows: list[dict], csv_rows: list[dict]) -> list[dict]:
    """Merge HTML + CSV rows, collapsing only true same-action duplicates.

    Key insight from the data: ``matter_number`` is NOT a unique key. An FTC
    investigative matter number groups MANY distinct enforcement actions --
    e.g. nonmerger matter 0210115 carries 7 separate state-trucking-association
    cases (different defendants, dates, and URLs), and matter 1410004 carries 4
    distinct Endo/Impax actions. Those are genuinely-different rows that must
    survive; collapsing them on matter_number would be silent data loss.

    What DOES need collapsing is the HTML<->CSV duplication of the SAME action:
    e.g. Northrop Grumman/Orbital (merger matter 1810005) appears once as an
    HTML case page and once as a CSV enforcement row -- one real event, two
    sources. Such a matter is *unique on both sides* (exactly one HTML row and
    exactly one unmatched CSV row), so it merges 1:1 unambiguously.

    The rule, therefore:

      * Group CSV rows by matter_number (preserving ALL rows per matter).
      * An HTML row merges with a CSV row ONLY when its matter has exactly one
        CSV row AND that CSV row is still unclaimed -- the unambiguous 1:1 case.
      * If a matter has 0 or >1 CSV rows (or the HTML row has no matter), the
        HTML row passes through unmerged and every CSV row stays distinct.

    No row is ever dropped; ambiguous many-to-many matters simply stay
    un-collapsed (slightly conservative, never lossy).
    """
    csv_by_matter: dict[str, list[dict]] = {}
    csv_without_matter: list[dict] = []
    for r in csv_rows:
        if r["matter_number"]:
            csv_by_matter.setdefault(r["matter_number"], []).append(r)
        else:
            csv_without_matter.append(r)

    # How many HTML rows carry each matter -- a matter that is 1:1 on the HTML
    # side too is the only safe auto-merge target.
    html_matter_counts: dict[str, int] = {}
    for r in html_rows:
        if r["matter_number"]:
            html_matter_counts[r["matter_number"]] = html_matter_counts.get(r["matter_number"], 0) + 1

    out: list[dict] = []
    matched = 0
    html_no_match = 0
    html_no_matter = 0
    html_ambiguous_matter = 0
    claimed_matters: set[str] = set()
    for r in html_rows:
        mn = r["matter_number"]
        if not mn:
            out.append(r)
            html_no_matter += 1
            continue
        candidates = csv_by_matter.get(mn, [])
        # Unambiguous 1:1: exactly one HTML row and exactly one CSV row for this
        # matter, and we have not already consumed it.
        if (
            len(candidates) == 1
            and html_matter_counts.get(mn, 0) == 1
            and mn not in claimed_matters
        ):
            out.append(merge_one(r, candidates[0]))
            claimed_matters.add(mn)
            matched += 1
        else:
            out.append(r)
            if candidates:
                html_ambiguous_matter += 1
            else:
                html_no_match += 1

    # Every CSV row whose matter was NOT consumed by a 1:1 merge passes through
    # as its own distinct row (this is where the 7 trucking events live).
    csv_only: list[dict] = []
    for mn, rows in csv_by_matter.items():
        if mn in claimed_matters:
            continue
        csv_only.extend(rows)
    csv_only.extend(csv_without_matter)
    out.extend(csv_only)

    log.info(
        "ftc_merge_summary",
        html_total=len(html_rows),
        csv_total=len(csv_rows),
        merged_with_match=matched,
        html_no_csv_match=html_no_match,
        html_ambiguous_matter=html_ambiguous_matter,
        html_no_matter_number=html_no_matter,
        csv_only=len(csv_only),
        out_total=len(out),
    )
    return out
