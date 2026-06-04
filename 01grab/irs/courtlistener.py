"""CourtListener REST API client for IRS whistleblower Tax Court opinions.

Canonical source URL:
    https://www.courtlistener.com/api/rest/v4/search/?q=whistleblower&type=o&court=tax

After deduping by (normalized docket_number, dateFiled), distinct opinions
remain. Roughly half have W-suffixed dockets (actual whistleblower cases) and
half don't (CL's full-text search picks up cases that merely CITE 7623 -- e.g.,
7430 fee shifting, 6038 information returns, 245A dividends, 6330 lien/levy,
245A corporate tax). We flag these via `is_whistleblower_cl` rather than
dropping them, because some non-W-suffix cases ARE whistleblower cases (W
suffix stripped in the API field but present in caseName/cover page).
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import httpx

from pipeline.logging_config import get_logger

log = get_logger(__name__)

_CL_SEARCH_URL = "https://www.courtlistener.com/api/rest/v4/search/"
_CL_STORAGE_BASE = "https://storage.courtlistener.com/"
_CL_SEARCH_PARAMS = {
    "q": "whistleblower",
    "type": "o",
    "court": "tax",
}
# Pacing interval for CL pagination; CL permits generous polling and we still
# back off to keep the friendly footprint.
_CL_REQUEST_INTERVAL = 0.5


# Docket number suffix conventions (Tax Court rules of practice).
DOCKET_SUFFIX_MEANING = {
    "W": "whistleblower (7623)",
    "L": "collection due process / lien-levy (6320/6330)",
    "R": "retirement plan declaratory (7476)",
    "P": "passport revocation (7345)",
    "S": "small case",
    "X": "innocent spouse (6015)",
    "D": "deficiency (default; usually no suffix shown)",
}


def _normalize_docket(raw_docket: str, case_name: str) -> tuple[str | None, str | None]:
    """Normalize a CL docketNumber + caseName into (normalized_docket, suffix).

    Returns (None, None) for unparseable input (NOT magic-string '?' sentinels;
    callers can check for None explicitly).
    """
    raw = (raw_docket or "").strip()
    cn = (case_name or "").strip()

    raw = re.sub(r"^Docket\s+Nos?\.\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"^No\.\s*", "", raw, flags=re.IGNORECASE)
    raw = raw.strip().rstrip(".")

    if "," in raw:
        raw = raw.split(",")[0].strip().rstrip(".")

    # caseName has the most reliable signal: "Whistleblower NNNNN-NNW"
    m = re.search(r"\b(\d+-\d+W)\b", cn, re.IGNORECASE)
    if m:
        return m.group(1).upper(), "W"

    m = re.search(r"\b(\d+-\d+)([A-Z]?)\b", raw)
    if m:
        return m.group(1) + m.group(2).upper(), m.group(2).upper() or None

    return None, None


def _classify_is_whistleblower(
    docket: str | None,
    suffix: str | None,
    case_name: str,
    cover_page_text: str = "",
) -> bool:
    """Classify whether a CL result is actually a whistleblower case.

    Signal hierarchy:
      1. W suffix in docket -> TRUE
      2. "Whistleblower NNNNN-NNW" appears in caseName as a docket-anchored
         phrase -> TRUE
      3. Non-W suffix (L/R/P/S/X) -> FALSE (these are CDP/retirement/etc.)
      4. "WHISTLEBLOWER" appears in any of the first 5 lines of cover text -> TRUE
      5. Default -> FALSE (conservative; downstream sets needs_review)
    """
    if suffix == "W":
        return True
    if re.search(r"Whistleblower\s+\d+-\d+W", case_name, re.IGNORECASE):
        return True
    if suffix in ("L", "R", "P", "S", "X"):
        return False
    if cover_page_text:
        first_800 = cover_page_text[:800].upper()
        # Substring check on each of the first 5 lines, not membership in a
        # list: a `"X" in list_of_strs` test only matches exact-equal lines.
        first_5_lines = first_800.split("\n")[:5]
        if any("WHISTLEBLOWER" in line for line in first_5_lines):
            return True
    return False


def _extract_pdf_url(result: dict) -> str | None:
    """Extract the best PDF URL from a CL search result."""
    opinions = result.get("opinions", [])
    if not opinions:
        return None

    best = None
    for opinion in opinions:
        local_path = opinion.get("local_path", "")
        if local_path:
            url = f"{_CL_STORAGE_BASE}{local_path}"
            if opinion.get("type") == "combined-opinion":
                return url
            best = best or url
        if not best:
            best = opinion.get("download_url") or None
    return best


def _extract_cl_opinion_type(result: dict) -> str | None:
    opinions = result.get("opinions", [])
    if not opinions:
        return None
    cl_type = opinions[0].get("type", "")
    return cl_type or None


def cl_result_to_case(result: dict) -> dict:
    """Convert a single CL search result to a normalized case dict."""
    raw_docket = result.get("docketNumber", "") or ""
    case_name = result.get("caseName") or result.get("caseNameFull") or ""

    docket, suffix = _normalize_docket(raw_docket, case_name)
    pdf_url = _extract_pdf_url(result)
    judge_name = (result.get("judge") or "").strip() or None

    return {
        "source_id": docket,
        "docket_number": docket,
        "docket_suffix": suffix,
        "docket_suffix_meaning": DOCKET_SUFFIX_MEANING.get(suffix) if suffix else None,
        "is_whistleblower_cl": _classify_is_whistleblower(docket, suffix, case_name),
        "petitioner_name": case_name,
        "document_date": result.get("dateFiled"),
        "pdf_url": pdf_url,
        "judge_name": judge_name,
        "cl_opinion_type_raw": _extract_cl_opinion_type(result),
        "cl_cluster_id": result.get("cluster_id"),
        "cl_docket_id": result.get("docket_id"),
        "cl_absolute_url": result.get("absolute_url"),
        "cl_status": result.get("status"),
        "discovery_source": "courtlistener",
        "raw_cl_docket_number": raw_docket,
    }


async def fetch_all_cl_results(client: httpx.AsyncClient) -> list[dict]:
    """Paginate through ALL CourtListener whistleblower opinions.

    No fallback chain. If CL fails on page 1 or mid-pagination, raise.
    """
    results: list[dict] = []
    url: str | None = _CL_SEARCH_URL
    params: dict[str, str] | None = dict(_CL_SEARCH_PARAMS)
    page = 0
    expected_count: int | None = None

    while url:
        page += 1
        log.info("cl_fetching_page", page=page, url=url)
        resp = await client.get(url, params=params, timeout=30.0)
        resp.raise_for_status()
        data = resp.json()

        if expected_count is None:
            expected_count = data.get("count")
            log.info("cl_first_page", expected_count=expected_count)

        page_results = data.get("results", [])
        results.extend(page_results)
        log.info(
            "cl_page_complete", page=page, page_results=len(page_results),
            running_total=len(results), expected=expected_count,
        )

        url = data.get("next")
        params = None
        if url:
            await asyncio.sleep(_CL_REQUEST_INTERVAL)

    # Sanity: the final result count should match the API's `count`.
    if expected_count is not None and len(results) != expected_count:
        log.warning(
            "cl_pagination_count_mismatch",
            expected=expected_count, got=len(results),
        )

    log.info(
        "cl_pagination_complete",
        pages=page, raw_results=len(results), expected=expected_count,
    )
    return results


def dedupe_results(raw_results: list[dict]) -> list[dict]:
    """Dedupe CL results: by cluster_id, then by (normalized_docket, dateFiled)."""
    by_cluster: dict[int, dict] = {}
    for r in raw_results:
        cid = r.get("cluster_id")
        by_cluster[cid] = r
    log.info("cl_dedup_cluster_id", raw=len(raw_results), deduped=len(by_cluster))

    by_key: dict[tuple[str | None, str], dict] = {}
    for r in by_cluster.values():
        docket, _ = _normalize_docket(
            r.get("docketNumber") or "", r.get("caseName") or "",
        )
        key = (docket, r.get("dateFiled") or "")
        existing = by_key.get(key)
        if existing is None or (r.get("cluster_id") or 0) > (existing.get("cluster_id") or 0):
            by_key[key] = r
    log.info("cl_dedup_docket_date", before=len(by_cluster), after=len(by_key))
    return list(by_key.values())


async def discover(client: httpx.AsyncClient) -> list[dict]:
    """End-to-end CL discovery: paginate, dedupe, normalize."""
    raw = await fetch_all_cl_results(client)
    deduped = dedupe_results(raw)
    cases = [cl_result_to_case(r) for r in deduped]

    w_count = sum(1 for c in cases if c["is_whistleblower_cl"])
    non_w = len(cases) - w_count
    with_pdf = sum(1 for c in cases if c.get("pdf_url"))

    log.info(
        "cl_discovery_complete",
        total=len(cases), is_whistleblower=w_count,
        not_whistleblower=non_w, with_pdf_url=with_pdf,
    )
    return cases


async def _main():
    from pipeline.http_client import make_client

    async with make_client(agency="IRS") as client:
        cases = await discover(client)
    out = Path(__file__).parent / "_cl_discover_out.json"
    out.write_text(json.dumps(cases, indent=2, default=str), encoding="utf-8")
    print(f"saved {len(cases)} cases to {out}")


if __name__ == "__main__":
    asyncio.run(_main())
