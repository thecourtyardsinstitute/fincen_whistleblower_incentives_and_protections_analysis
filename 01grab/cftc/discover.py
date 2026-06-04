"""CFTC discover stage.

Single canonical source: the JSON API at
  https://www.whistleblower.gov/json/orders-complete.json?_format=json

Returns a list[dict] manifest entries with keys:
  source_id, pdf_url, pdf_url_decoded, source_url, document_date,
  fiscal_year, doc_type, outcome, json_results, anchor_text
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import PurePosixPath
from urllib.parse import unquote, urlparse

import httpx

from pipeline.logging_config import get_logger
from pipeline.user_agent import USER_AGENT

log = get_logger(__name__)

JSON_API_URL = "https://www.whistleblower.gov/json/orders-complete.json?_format=json"
_HEADERS = {"User-Agent": USER_AGENT}

# JSON `results` -> doc_type / outcome mapping (single canonical channel).
_RESULTS_TO_DOC_TYPE = {
    "Granted": "award_determination",
    "Denied": "denial_determination",
    "Granted; Denied": "mixed_determination",
}
_RESULTS_TO_OUTCOME = {
    "Granted": "awarded",
    "Denied": "denied",
    "Granted; Denied": "mixed",
}

# ISO-8601 date prefix YYYY-MM-... (the JSON API emits "YYYY-MM-DDTHH:MM:SS").
_ISO_DATE_RE = re.compile(r"^(\d{4})-(\d{2})")


def _fiscal_year(iso_date: str) -> int | None:
    m = _ISO_DATE_RE.match(iso_date or "")
    if not m:
        return None
    y, mo = int(m.group(1)), int(m.group(2))
    return y + 1 if mo >= 10 else y


def _absolutize(url_path: str) -> str:
    url_path = url_path.strip()
    if url_path.startswith(("http://", "https://")):
        return url_path
    if url_path.startswith("/"):
        return "https://www.whistleblower.gov" + url_path
    return "https://www.whistleblower.gov/" + url_path


def _source_id_from_url(pdf_url: str) -> str:
    """Canonical: decoded stem of the URL path. Unique across all JSON entries."""
    decoded = unquote(pdf_url)
    return PurePosixPath(urlparse(decoded).path).stem


def discover_cftc_documents(
    api_url: str = JSON_API_URL,
    timeout: float = 30.0,
) -> list[dict]:
    """Fetch CFTC JSON API and return a manifest of all orders.

    Synchronous (one-shot HTTP GET). Returns ~148 entries today; will keep
    pace as the API grows.
    """
    with httpx.Client(headers=_HEADERS, follow_redirects=True, timeout=timeout) as client:
        resp = client.get(api_url)
        resp.raise_for_status()
        orders = resp.json()

    log.info("cftc_json_api_fetched", total_orders=len(orders))

    manifest: list[dict] = []
    skipped_unknown_results = 0
    for order in orders:
        body = order.get("body", "") or ""
        date = order.get("datePosted", "") or ""
        json_results = order.get("results", "") or ""

        href_match = re.search(r'href="([^"]+)"', body)
        if not href_match:
            log.warning("cftc_no_href", body_excerpt=body[:120])
            continue
        href = href_match.group(1).strip()
        if not href.lower().endswith(".pdf"):
            log.warning("cftc_non_pdf_href", href=href)
            continue

        anchor_match = re.search(r">([^<]+)</a>", body)
        anchor_text = anchor_match.group(1).strip() if anchor_match else ""

        pdf_url = _absolutize(href)
        source_id = _source_id_from_url(pdf_url)

        if json_results not in _RESULTS_TO_DOC_TYPE:
            log.error(
                "cftc_unknown_results_value",
                value=json_results, source_id=source_id,
            )
            skipped_unknown_results += 1
            continue

        manifest.append({
            "source_id": source_id,
            "pdf_url": pdf_url,
            "pdf_url_decoded": unquote(pdf_url),
            "source_url": "https://www.whistleblower.gov/orders",
            "document_date": date,
            "fiscal_year": _fiscal_year(date),
            "doc_type": _RESULTS_TO_DOC_TYPE[json_results],
            "outcome": _RESULTS_TO_OUTCOME[json_results],
            "json_results": json_results,
            "anchor_text": anchor_text,
        })

    if skipped_unknown_results:
        log.warning("cftc_skipped_unknown_results", n=skipped_unknown_results)

    # Integrity: source_ids must be unique.
    sid_counts = Counter(m["source_id"] for m in manifest)
    dupes = [sid for sid, n in sid_counts.items() if n > 1]
    if dupes:
        raise RuntimeError(
            f"CFTC discover produced duplicate source_ids: {dupes[:5]}..."
        )

    by_outcome = Counter(m["outcome"] for m in manifest)
    log.info(
        "cftc_discover_complete",
        total=len(manifest),
        awarded=by_outcome.get("awarded", 0),
        denied=by_outcome.get("denied", 0),
        mixed=by_outcome.get("mixed", 0),
    )
    return manifest


if __name__ == "__main__":
    m = discover_cftc_documents()
    print(f"Total: {len(m)}")
    print("First 3:")
    for entry in m[:3]:
        print(f"  source_id={entry['source_id']!r}")
        print(f"    pdf_url={entry['pdf_url']}")
        print(f"    date={entry['document_date']}  outcome={entry['outcome']}")
