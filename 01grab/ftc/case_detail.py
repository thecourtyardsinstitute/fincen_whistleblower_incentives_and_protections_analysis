"""Parse one FTC case-detail HTML page using Drupal field--name-field-* selectors.

Pure functions: html_str -> dict. No I/O.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from bs4 import BeautifulSoup, Tag

from pipeline.text_utils import federal_fiscal_year

_FIELD_CLASS = {
    "matter_number": "field--name-field-matter-number",
    "docket_number": "field--name-field-docket-number",
    "case_status": "field--name-field-case-status",
    "enforcement_type": "field--name-field-enforcement-type",
    "federal_court": "field--name-field-federal-court",
    "long_title": "field--name-field-long-title",
    "tags_view": "field--name-field-tags-view",
    "document_multi": "field--name-field-document-multi",
    "press_releases": "field--name-field-press-releases",
}

# Strip "(1.18 MB)" / "(195.97 KB)" suffix from document labels.
_SIZE_PAT = re.compile(r"\(([\d.]+)\s*(KB|MB|GB)\)", re.IGNORECASE)


@dataclass
class CaseDocument:
    """One document linked from the case page (Complaint, Order, etc.)."""

    document_label: str
    pdf_url: str
    pdf_size_bytes: int | None = None


@dataclass
class CaseDetail:
    """Parsed case detail extracted from one /cases-proceedings/<slug>/ page."""

    source_url: str
    slug: str
    has_case_article: bool

    matter_number_raw: str | None = None
    matter_number: str | None = None
    docket_number: str | None = None
    case_status: str | None = None
    enforcement_type: str | None = None
    federal_court: str | None = None
    long_title: str | None = None
    tags: list[dict[str, str]] = field(default_factory=list)
    documents: list[CaseDocument] = field(default_factory=list)
    press_release_url: str | None = None
    press_release_title: str | None = None
    article_published_time: str | None = None
    filing_date: str | None = None
    fiscal_year: int | None = None

    bureau: str = "Unknown"
    case_type: str = "unknown"

    def to_row(self) -> dict[str, Any]:
        return {
            "source": "html",
            "source_url": self.source_url,
            "slug": self.slug,
            "matter_number": self.matter_number,
            "matter_number_raw": self.matter_number_raw,
            "docket_number": self.docket_number,
            "case_name": self.long_title[:200] if self.long_title else None,
            "defendants_long_title": self.long_title,
            "case_status": self.case_status,
            "enforcement_type": self.enforcement_type,
            "federal_court": self.federal_court,
            "bureau": self.bureau,
            "case_type": self.case_type,
            "filing_date": self.filing_date,
            "filing_date_source": (
                "html_meta_article_published" if self.filing_date is not None else None
            ),
            "fiscal_year": self.fiscal_year,
            "industry": None,  # not in HTML; CSV only
            "tags_json": json.dumps(self.tags) if self.tags else None,
            "press_release_url": self.press_release_url,
            "press_release_title": self.press_release_title,
            "n_documents": len(self.documents),
        }


def _slug_from_url(url: str) -> str:
    return url.rstrip("/").split("/")[-1]


def _normalize_matter_number(raw: str) -> str:
    """Collapse internal whitespace and uppercase. '242 3029' -> '2423029'."""
    return re.sub(r"\s+", "", raw).upper().strip()


def _field_div(soup: BeautifulSoup, class_name: str) -> Tag | None:
    return soup.find("div", class_=class_name)


def _field_value(soup: BeautifulSoup, class_name: str) -> str | None:
    div = _field_div(soup, class_name)
    if div is None:
        return None
    item = div.find("div", class_="field__item") or div.find("div", class_="field__items")
    text = item.get_text(" ", strip=True) if item is not None else div.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def _extract_tags(soup: BeautifulSoup) -> list[dict[str, str]]:
    div = _field_div(soup, "field--name-field-tags-view")
    if div is None:
        return []
    tags: list[dict[str, str]] = []
    for a in div.find_all("a", href=True):
        text = a.get_text(strip=True)
        href = a["href"]
        if text:
            tags.append({"text": text, "href": href})
    return tags


def _extract_documents(soup: BeautifulSoup) -> list[CaseDocument]:
    """Extract linked PDFs from field--name-field-document-multi."""
    div = _field_div(soup, "field--name-field-document-multi")
    if div is None:
        return []
    docs: list[CaseDocument] = []
    seen_urls: set[str] = set()

    for article in div.find_all("article", class_="media"):
        a = article.find("a", href=True)
        if a is None:
            continue
        url = a["href"]
        label = a.get_text(strip=True)
        if not (url and label) or url in seen_urls:
            continue
        seen_urls.add(url)

        size_bytes = None
        size_span = article.find("span", class_="file-size")
        if size_span:
            m = _SIZE_PAT.search(size_span.get_text(" ", strip=True))
            if m:
                magnitude = float(m.group(1))
                unit = m.group(2).upper()
                if unit == "KB":
                    size_bytes = int(magnitude * 1024)
                elif unit == "MB":
                    size_bytes = int(magnitude * 1024 * 1024)
                elif unit == "GB":
                    size_bytes = int(magnitude * 1024 * 1024 * 1024)
        docs.append(CaseDocument(document_label=label, pdf_url=url, pdf_size_bytes=size_bytes))

    if not docs:
        for a in div.find_all("a", href=True):
            url = a["href"]
            label = a.get_text(strip=True)
            if not (url and label) or url in seen_urls:
                continue
            seen_urls.add(url)
            docs.append(CaseDocument(document_label=label, pdf_url=url))

    return docs


def _extract_press_release(soup: BeautifulSoup) -> tuple[str | None, str | None]:
    div = _field_div(soup, "field--name-field-press-releases")
    if div is None:
        return None, None
    a = div.find("a", href=True)
    if a is None:
        return None, None
    return a["href"], a.get_text(strip=True) or None


def _extract_article_published(soup: BeautifulSoup) -> str | None:
    tag = soup.find("meta", attrs={"property": "article:published_time"})
    if tag is None:
        return None
    return tag.get("content") or None


def _to_filing_date(iso_ts: str | None) -> tuple[str | None, int | None]:
    """ISO datetime -> (YYYY-MM-DD string, federal fiscal year)."""
    if not iso_ts:
        return None, None
    try:
        dt = datetime.fromisoformat(iso_ts)
    except ValueError:
        try:
            dt = datetime.strptime(iso_ts[:10], "%Y-%m-%d")
        except ValueError:
            return None, None
    d = dt.date()
    return d.isoformat(), federal_fiscal_year(d)


_DIRECT_BUREAU_TAG = {
    "Bureau of Competition": "Bureau of Competition",
    "Bureau of Consumer Protection": "Bureau of Consumer Protection",
}
_TOPLEVEL_BUREAU_TAG = {
    "Competition": "Bureau of Competition",
    "Consumer Protection": "Bureau of Consumer Protection",
}


def classify_bureau(tags: list[dict[str, str]]) -> str:
    """Map case-page tags onto FTC bureaus.

    Prefer the explicit 'Bureau of X' tag set (post-2019 pages); fall back
    to top-level 'Competition' / 'Consumer Protection' tags (pre-2019).
    """
    seen: set[str] = set()
    for t in tags:
        text = t.get("text", "")
        if text in _DIRECT_BUREAU_TAG:
            seen.add(_DIRECT_BUREAU_TAG[text])
    if not seen:
        for t in tags:
            text = t.get("text", "")
            if text in _TOPLEVEL_BUREAU_TAG:
                seen.add(_TOPLEVEL_BUREAU_TAG[text])
    if not seen:
        return "Unknown"
    if seen == {"Bureau of Competition"}:
        return "Bureau of Competition"
    if seen == {"Bureau of Consumer Protection"}:
        return "Bureau of Consumer Protection"
    return "Both"


_PRIVACY_TAGS = {
    "Privacy", "Privacy and Security", "Consumer Privacy",
    "Children's Privacy", "COPPA",
    "Children's Online Privacy Protection Act (COPPA)",
}
_MERGER_TAGS = {"Mergers", "Merger", "Horizontal Mergers"}


def classify_case_type(tags: list[dict[str, str]], bureau: str) -> str:
    tag_texts = {t.get("text", "") for t in tags}
    if tag_texts & _PRIVACY_TAGS:
        return "privacy"
    if tag_texts & _MERGER_TAGS:
        return "merger"
    if bureau == "Bureau of Competition":
        return "competition"
    if bureau == "Bureau of Consumer Protection":
        return "consumer_protection"
    return "unknown"


def parse_case_detail(html: str, source_url: str) -> CaseDetail:
    """Parse one FTC case detail page.

    A genuine case-detail page renders exactly one
    ``<article class="node--type-case node--view-mode-full">``. Hub / listing
    pages under /cases-proceedings/ (e.g. ``adjudicative-proceedings``,
    ``process-enforcement``) embed many ``node--type-case`` articles in
    ``node--view-mode-search-result`` mode (result-row snippets). Requiring the
    ``node--view-mode-full`` variant is the article-class half of the
    defense-in-depth filter -- it rejects those listing snippets so a hub page
    that slips past the URL filter cannot be parsed as a case.
    """
    soup = BeautifulSoup(html, "html.parser")
    article = soup.find(
        "article",
        class_=lambda c: bool(c)
        and "node--type-case" in c
        and "node--view-mode-full" in c,
    )
    has_article = article is not None

    detail = CaseDetail(
        source_url=source_url,
        slug=_slug_from_url(source_url),
        has_case_article=has_article,
    )
    if not has_article:
        return detail

    scope = BeautifulSoup(str(article), "html.parser")

    # Older pages (~pre-2019) place document-multi / press-releases OUTSIDE
    # the article element. Try article scope first; fall back to full doc.
    def _wide_scope_first(field_class: str) -> BeautifulSoup:
        if scope.find("div", class_=field_class) is not None:
            return scope
        if soup.find("div", class_=field_class) is not None:
            return soup
        return scope

    detail.matter_number_raw = _field_value(scope, _FIELD_CLASS["matter_number"])
    if detail.matter_number_raw:
        v = detail.matter_number_raw
        v = re.sub(r"^FTC\s+Matter[/]?File\s+Number\s*:?\s*", "", v, flags=re.IGNORECASE)
        detail.matter_number_raw = v.strip() or None
        if detail.matter_number_raw:
            detail.matter_number = _normalize_matter_number(detail.matter_number_raw)

    for field_key, prefix_re in (
        ("docket_number", r"^Docket\s+Number\s*:?\s*"),
        ("case_status", r"^Case\s+Status\s*:?\s*"),
        ("enforcement_type", r"^Enforcement\s+Type\s*:?\s*"),
        ("federal_court", r"^Federal\s+Court\s*:?\s*"),
    ):
        value = _field_value(scope, _FIELD_CLASS[field_key])
        if value:
            value = re.sub(prefix_re, "", value, flags=re.IGNORECASE).strip() or None
        setattr(detail, field_key, value)

    detail.long_title = _field_value(scope, _FIELD_CLASS["long_title"])

    detail.tags = _extract_tags(scope)
    detail.documents = _extract_documents(_wide_scope_first("field--name-field-document-multi"))
    detail.press_release_url, detail.press_release_title = _extract_press_release(
        _wide_scope_first("field--name-field-press-releases")
    )

    detail.article_published_time = _extract_article_published(soup)
    detail.filing_date, detail.fiscal_year = _to_filing_date(detail.article_published_time)

    detail.bureau = classify_bureau(detail.tags)
    detail.case_type = classify_case_type(detail.tags, detail.bureau)

    return detail
