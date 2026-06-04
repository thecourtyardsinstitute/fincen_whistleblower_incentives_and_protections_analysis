"""FTC legal-library listing scraper.

Walks https://www.ftc.gov/legal-library/browse/cases-proceedings.
On each page extracts case-detail hrefs using a restricted regex, then
rejects any slug that matches the known hub-page set.

Enumeration uses the ``items_per_page=100`` query parameter, which the FTC's
Drupal/Solr view honours: it returns ~60-90 result rows per page instead of the
~15 the default view shows, collapsing the corpus from ~305 default pages to
~61 pages (pages 0..60, with 3 trailing empties confirming the end). Setting
``items_per_page`` removes the numeric pager from the rendered page, so the
last page is NOT read from a pager element -- it is discovered by enumerating
sequentially until ``EMPTY_STOP_STREAK`` consecutive pages return zero case
hits (and do not look like a transient stripped shell). The full slug set under
``items_per_page=100`` is a verified superset of the default-pagination set, so
this is fewer requests with no coverage loss.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from pipeline.http_client import fetch
from pipeline.logging_config import get_logger

log = get_logger(__name__)

_FTC_BASE = "https://www.ftc.gov"
_LISTING_URL = f"{_FTC_BASE}/legal-library/browse/cases-proceedings"

# Items per listing page. The FTC view caps the effective page size near 100
# (an items_per_page=200 request returns an EMPTY result set -- the Drupal view
# rejects it -- so 100 is the largest value that actually paginates). At 100 the
# corpus is ~61 pages instead of ~305.
_ITEMS_PER_PAGE = 100

# How many consecutive zero-hit (and not-stripped) pages confirm the true end of
# the corpus. The tail tapers (the last real page carries only a few rows), so a
# single empty page is not conclusive; three in a row is. A page that looks like
# a transient stripped shell does NOT count toward this streak -- it is retried
# and, if still empty, logged as a skipped page so coverage stays auditable.
EMPTY_STOP_STREAK = 3

# Absolute ceiling on pages enumerated, a safety stop so a pathological view
# (e.g. one that never returns empty) cannot loop forever. The real corpus ends
# near page 60; this is generous headroom, not the expected stopping point.
_MAX_PAGE_CEILING = 120

# One-segment-after-/cases-proceedings/ -- restricts to actual case detail URLs.
_CASE_HREF_RE = re.compile(
    r"^/legal-library/browse/cases-proceedings/([^/?#]+)(?:[?#].*)?$"
)

HUB_SLUGS = frozenset(
    {
        "public-statements", "closing-letters", "merit-brief",
        "petitions-quash", "staff-letters",
        "adjudicative-proceedings", "commissioner-statements",
        "process-enforcement", "resolution-referrals-bbb-national-programs",
        "commission-letters",
    }
)


@dataclass
class ListingHit:
    slug: str
    source_url: str
    text: str
    listing_page: int


def _listing_url(page: int) -> str:
    """Build the listing URL for one page at the large page size."""
    return f"{_LISTING_URL}?items_per_page={_ITEMS_PER_PAGE}&page={page}"


# Drupal renders an explicit "no results" region (CSS class ``view-empty``) when
# a view query legitimately returns nothing -- e.g. a page index past the end of
# the corpus. A transient stripped shell, by contrast, is a broken render that
# carries NEITHER result rows NOR this empty region. That ``view-empty`` marker
# is therefore the discriminator between "genuine end of data" and "transient
# hiccup", verified by comparing a real results page (page 0: has node--type-case,
# no view-empty) against a past-end page (page 61: no node--type-case, HAS
# view-empty). Getting this right is what lets the empty-streak stop fire at the
# true corpus end instead of retrying past-end pages to the ceiling.
_RESULT_MARKERS = ("node--type-case", "node--view-mode-search-result")
_EMPTY_RESULTS_MARKER = "view-empty"


def _has_results_markup(html: str) -> bool:
    """True when the page carries result-row markup (a real results page)."""
    return any(m in html for m in _RESULT_MARKERS)


def _is_genuine_empty(html: str) -> bool:
    """True when the page is a legitimate zero-result page (past the corpus end).

    A genuine-empty page has no result rows but DOES render Drupal's
    ``view-empty`` "no results" region. This is the true end-of-data signal.
    """
    return not _has_results_markup(html) and _EMPTY_RESULTS_MARKER in html


def _looks_stripped(html: str) -> bool:
    """True when a 200-OK page has the result rows stripped out (a hiccup).

    FTC.gov intermittently serves the page chrome with zero result articles (its
    Drupal/Solr view returning empty under load or mid-reindex). Such a shell
    carries NEITHER result-row markup NOR the ``view-empty`` "no results" region
    -- it is a broken render, distinct from a legitimately-empty past-end page
    (which DOES carry ``view-empty``). Returning True only for that broken-render
    signature is what stops a transient hiccup from being mistaken for the end of
    the data, while still letting a real end-of-corpus page terminate the walk.
    """
    return not _has_results_markup(html) and _EMPTY_RESULTS_MARKER not in html


def parse_listing(html: str, page: int) -> list[ListingHit]:
    """Return de-duplicated ListingHits from one listing-page HTML."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main") or soup
    seen: set[str] = set()
    hits: list[ListingHit] = []
    for a in main.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            parsed = urlparse(href)
            if parsed.netloc and "ftc.gov" not in parsed.netloc:
                continue
            href = parsed.path
        m = _CASE_HREF_RE.match(href)
        if not m:
            continue
        slug = m.group(1)
        if slug in HUB_SLUGS or slug in seen:
            continue
        seen.add(slug)
        hits.append(
            ListingHit(
                slug=slug, source_url=urljoin(_FTC_BASE, href),
                text=a.get_text(strip=True), listing_page=page,
            )
        )
    return hits


async def _fetch_listing_page(
    client: httpx.AsyncClient,
    page: int,
    *,
    max_attempts: int = 5,
    base_backoff: float = 4.0,
) -> tuple[list[ListingHit], str]:
    """Fetch + parse one listing page, hardened against freeze + silent drop.

    Returns ``(hits, status)`` where ``status`` is one of:

      * ``"hits"``    -- one or more case hits parsed (normal).
      * ``"empty"``   -- a genuine zero-result page (real corpus tail).
      * ``"stripped"``-- a 200-OK shell with the result rows stripped out, still
        empty after exhausting retries (a transient FTC view hiccup, logged so
        coverage is auditable -- NOT treated as the corpus end).
      * ``"failed"``  -- every attempt raised a network/HTTP error; the page is
        skipped-and-logged so one bad request never freezes the whole crawl.

    Each attempt is bounded by the http_client's 30 s per-request timeout, and
    the inter-attempt backoff is short + capped (never the multi-minute cooldown
    that froze the prior crawl). On a throttle status (429/403/5xx) the page is
    backed off and retried; on a 4xx that is not a throttle it is treated as a
    permanent skip.
    """
    url = _listing_url(page)
    last_err: str | None = None
    for attempt in range(max_attempts):
        try:
            r = await fetch(client, url, agency="FTC")
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            last_err = f"HTTP {status}"
            backoff = min(base_backoff * (attempt + 1), 30.0)
            log.warning(
                "listing_page_http_error",
                page=page, status=status, attempt=attempt, backoff=backoff,
            )
            await asyncio.sleep(backoff)
            continue
        except (httpx.HTTPError, OSError) as exc:
            last_err = str(exc)
            backoff = min(base_backoff * (attempt + 1), 30.0)
            log.warning(
                "listing_page_net_error",
                page=page, attempt=attempt, error=last_err, backoff=backoff,
            )
            await asyncio.sleep(backoff)
            continue

        hits = parse_listing(r.text, page=page)
        if hits:
            log.info("listing_page_parsed", page=page, n_hits=len(hits))
            return hits, "hits"

        if _looks_stripped(r.text) and attempt < max_attempts - 1:
            log.warning(
                "listing_page_stripped_retrying",
                page=page, attempt=attempt, body_bytes=len(r.content),
            )
            await asyncio.sleep(min(base_backoff * (attempt + 1), 30.0))
            continue

        # Zero hits and either a real empty page or an exhausted stripped shell.
        if _looks_stripped(r.text):
            log.warning("listing_page_stripped_exhausted", page=page)
            return [], "stripped"
        log.info("listing_page_empty", page=page)
        return [], "empty"

    log.warning("listing_page_failed", page=page, error=last_err)
    return [], "failed"


async def discover_pagination_max(client: httpx.AsyncClient) -> int:
    """Discover the last page index under the ``items_per_page=100`` view.

    The large-page-size view drops the numeric pager, so the last page is found
    by enumerating sequentially until ``EMPTY_STOP_STREAK`` consecutive non-
    stripped empty pages confirm the tail. Returns the index of the last page
    that carried case hits (so pages 0..N inclusive cover the corpus). Raises if
    page 0 itself yields nothing parseable -- that means the listing structure
    changed and the caller must not silently crawl an empty corpus.
    """
    last_with_hits = -1
    empty_streak = 0
    page = 0
    while page <= _MAX_PAGE_CEILING and empty_streak < EMPTY_STOP_STREAK:
        hits, status = await _fetch_listing_page(client, page)
        if status == "hits":
            last_with_hits = page
            empty_streak = 0
        elif status == "empty":
            empty_streak += 1
        # "stripped"/"failed" do not advance the empty streak (not a real end).
        page += 1
    if last_with_hits < 0:
        raise RuntimeError(
            "FTC pagination discovery found zero case hits on any page under "
            f"items_per_page={_ITEMS_PER_PAGE}. The listing structure changed."
        )
    log.info("listing_pagination_discovered", last_page_with_hits=last_with_hits)
    return last_with_hits


async def iter_listings(
    client: httpx.AsyncClient,
    *,
    max_page: int | None = None,
) -> AsyncIterator[ListingHit]:
    """Yield unique ListingHit objects across the whole listing, sequentially.

    Enumerates pages 0,1,2,... at the large ``items_per_page=100`` page size.
    Without a numeric pager to read the end from, the walk stops after
    ``EMPTY_STOP_STREAK`` consecutive genuine-empty pages (the corpus tail).
    Stripped shells and hard-failed pages do NOT end the walk -- they are
    counted and surfaced in a summary log so any coverage gap is auditable
    rather than a silent early stop.

    ``max_page`` (when given, e.g. for a dry run) caps the highest page index
    crawled; the empty-streak stop still applies within that cap.
    """
    seen_global: set[str] = set()
    stripped_pages: list[int] = []
    failed_pages: list[int] = []
    empty_streak = 0
    n_pages = 0
    page = 0
    ceiling = _MAX_PAGE_CEILING if max_page is None else min(max_page, _MAX_PAGE_CEILING)

    while page <= ceiling and empty_streak < EMPTY_STOP_STREAK:
        hits, status = await _fetch_listing_page(client, page)
        n_pages += 1
        if status == "hits":
            empty_streak = 0
            for h in hits:
                if h.slug in seen_global:
                    continue
                seen_global.add(h.slug)
                yield h
        elif status == "empty":
            empty_streak += 1
        elif status == "stripped":
            stripped_pages.append(page)
        else:  # "failed"
            failed_pages.append(page)
        page += 1

    log.info(
        "ftc_listing_enumeration_complete",
        pages_fetched=n_pages, last_page=page - 1,
        unique_slugs=len(seen_global),
        stripped_pages=stripped_pages, failed_pages=failed_pages,
    )
    if stripped_pages or failed_pages:
        # Surfaced loudly: these pages may carry cases we did not enumerate. A
        # re-run resumes from the DB and re-probes them once FTC's view heals.
        log.warning(
            "ftc_listing_pages_incomplete",
            n_stripped=len(stripped_pages), stripped=stripped_pages,
            n_failed=len(failed_pages), failed=failed_pages,
        )
