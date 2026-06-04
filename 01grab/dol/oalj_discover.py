"""Discover ALJ + ARB decision PDFs from OALJ caselists.

Source roots:
  - Per-statute ALJ caselists at dol.gov/agencies/oalj/topics/libraries/LIBWHIST
  - ARB monthly archives at .../PUBLIC/ARB/REFERENCES/CASELISTS/ARBINDEX

For every PDF link the discovery emits a CaselistEntry with statute,
docket_number, party_caption, decision_type_caselist, alj_filing_date_caselist,
judge_surname_caselist, pdf_url, decision_tribunal.

Scope: seven statutes ALJ + ARB appellate layer. Federal-court cross-refs are
captured but tagged decision_tribunal='FEDERAL_COURT' so downstream consumers
can filter them out.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx
from bs4 import BeautifulSoup

from pipeline.logging_config import get_logger
from pipeline.user_agent import USER_AGENT

log = get_logger(__name__)

OALJ_BASE = "https://www.dol.gov"
LIBWHIST = f"{OALJ_BASE}/agencies/oalj/topics/libraries/LIBWHIST"
CASELIST_BASE = f"{OALJ_BASE}/agencies/oalj/PUBLIC/WHISTLEBLOWER/REFERENCES/CASELISTS"
ARB_INDEX_URL = f"{OALJ_BASE}/agencies/oalj/PUBLIC/ARB/REFERENCES/CASELISTS/ARBINDEX"
ARB_CASELIST_BASE = f"{OALJ_BASE}/agencies/oalj/PUBLIC/ARB/REFERENCES/CASELISTS"
HEADERS = {"User-Agent": USER_AGENT}

# Hard-coded per-statute caselist slugs.
# Sourced from LIBWHIST; LIST0 slugs (e.g. SOX0LIST) are federal-court
# libraries (NOT ALJ) and intentionally excluded. Discovery emits a per-slug
# count log line so a newly added SOXNLIST slug surfaces as a gap to add here.
STATUTE_CASELISTS: dict[str, list[str]] = {
    "AMLA": ["AMLLIST1"],
    "CFPA": ["CFPLIST1"],
    "TFA":  ["TAXLIST01"],
    "SOX":  [f"SOX{i}LIST" for i in range(1, 12)],
    "STAA": [f"STALIST{i}" for i in range(1, 18)],
    "FRSA": [f"FRSLIST{i}" for i in range(1, 4)],
    "ERA":  [f"ERALIST{i}" for i in range(1, 17)],
}

STATUTE_URL_CODES = {
    "AMLA": "AML", "CFPA": "CFP", "TFA": "TAX",
    "SOX": "SOX", "STAA": "STA", "FRSA": "FRS", "ERA": "ERA",
}

ARB_SUFFIX_TO_STATUTE = {
    "SOXP": "SOX", "STAP": "STAA", "FRSP": "FRSA", "FRSAP": "FRSA",
    "ERAP": "ERA", "TAXP": "TFA", "CFPP": "CFPA", "AMLP": "AMLA",
}

# Docket form: YYYY-XXX-NNNN. Captures year, statute code, sequence.
_DOCKET_RE = re.compile(r"(\d{4})[-\s]([A-Z]{3,4})[-\s](\d{1,5})")
_ALJ_DATE_RE = re.compile(
    r"\(ALJ\s+([A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4})\)",
    re.IGNORECASE,
)
# Judge surname parenthetical: 2-30 chars of name material at end of <li>.
# (Empirical: surname material is usually <20 chars; 30 covers hyphenated /
# multi-word names without dragging in other parentheticals.)
_TRAIL_JUDGE_RE = re.compile(r"\(([A-Z][A-Za-z\.\- ]{2,30})\)\s*$")


@dataclass
class CaselistEntry:
    statute: str
    statute_url_code: str
    caselist_slug: str
    caselist_url: str
    year_section: str
    docket_number: str
    docket_normalised: str
    party_caption: str
    decision_type_caselist: str
    alj_filing_date_caselist: str | None = None
    judge_surname_caselist: str | None = None
    pdf_url: str = ""
    decision_tribunal: str = "ALJ"


def _abs_url(href: str) -> str:
    if href.startswith("//"):
        return "https:" + href
    if href.startswith("/"):
        return OALJ_BASE + href
    return href


def _normalise_docket(raw: str) -> str:
    """2022-AML-1 -> 2022-AML-00001 (zero-pad sequence to 5)."""
    m = _DOCKET_RE.search(raw)
    if not m:
        return raw.strip()
    return f"{m.group(1)}-{m.group(2)}-{int(m.group(3)):05d}"


def _classify_tribunal(href: str, li_text: str | None = None) -> str:
    u = href.upper()
    if "COURT_DECISIONS" in u or "JUDGMENT" in u:
        return "FEDERAL_COURT"
    if "/ARB/" in u:
        return "ARB"
    if re.search(
        r"(?:[._-])(?:SOXP|STAP|FRSP|FRSAP|ERAP|TAXP|CFPP|AMLP"
        r"|TAEP|LCAP|DBAP|SCAP|AIRP|CAAP|WPCP|NTSP|MSPP|FDAP|FLSP|TLNP|PSIP|SOCP)"
        r"(?:_REDACTED)?\.PDF$",
        u,
    ):
        return "ARB"
    if "/DECISIONS/ALJ/" in u or "/ALJ_DECISIONS/" in u:
        return "ALJ"
    if li_text:
        if "(ARB " in li_text:
            return "ARB"
        if "(ALJ " in li_text:
            return "ALJ"
    return "ALJ"


def _arb_suffix_to_statute(href: str) -> str | None:
    u = href.upper()
    m = re.search(
        r"(?:[._-])(SOXP|STAP|FRSAP|FRSP|ERAP|TAXP|CFPP|AMLP)"
        r"(?:_REDACTED)?\.PDF$",
        u,
    )
    if m:
        return ARB_SUFFIX_TO_STATUTE[m.group(1)]
    return None


def parse_caselist_html(
    statute: str, caselist_slug: str, caselist_url: str, html: str,
) -> list[CaselistEntry]:
    """Extract structured PDF entries from one caselist HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    entries: list[CaselistEntry] = []
    statute_url_code = STATUTE_URL_CODES[statute]
    seen_hrefs: set[str] = set()

    current_year_section = ""
    current_docket = ""
    current_party = ""

    article = soup.find("article") or soup
    for node in article.descendants:
        if not hasattr(node, "name") or node.name is None:
            continue

        if node.name in ("h2", "h3"):
            txt = node.get_text(" ", strip=True)
            if re.match(r"\d{4}[\-\s][A-Z]{3,4}\b", txt):
                current_year_section = txt
                current_docket = ""
                current_party = ""
            elif node.name == "h3" and txt:
                current_year_section = txt
                current_docket = ""
                current_party = ""
            continue

        if node.name in ("p", "h4", "h5"):
            text = node.get_text(" ", strip=True)
            m = _DOCKET_RE.search(text)
            if m:
                current_docket = m.group(0)
                em = node.find(["em", "strong"])
                if em:
                    current_party = em.get_text(" ", strip=True)
                else:
                    after = text[m.end():].strip(" \xa0:-")
                    current_party = after.split("(ALJ ")[0].strip()
            continue

        if node.name == "li":
            anchor = node.find("a", href=True)
            if not anchor or not anchor["href"].lower().endswith(".pdf"):
                continue
            href = anchor["href"]
            if "OrgChart" in href:
                continue
            li_text = node.get_text(" ", strip=True)
            li_text = re.sub(r"\s*PDF\s*$", "", li_text, flags=re.IGNORECASE)

            alj_date_match = _ALJ_DATE_RE.search(li_text)
            judge_match = _TRAIL_JUDGE_RE.search(li_text)
            decision_type = _ALJ_DATE_RE.sub("", li_text)
            decision_type = _TRAIL_JUDGE_RE.sub("", decision_type).strip("  -:")

            abs_url = _abs_url(href)
            entries.append(CaselistEntry(
                statute=statute, statute_url_code=statute_url_code,
                caselist_slug=caselist_slug, caselist_url=caselist_url,
                year_section=current_year_section,
                docket_number=current_docket,
                docket_normalised=_normalise_docket(current_docket),
                party_caption=current_party,
                decision_type_caselist=decision_type,
                alj_filing_date_caselist=(alj_date_match.group(1) if alj_date_match else None),
                judge_surname_caselist=(judge_match.group(1).strip() if judge_match else None),
                pdf_url=abs_url,
                decision_tribunal=_classify_tribunal(href, li_text),
            ))
            seen_hrefs.add(abs_url)

    # Second pass: stray PDFs (no <li> ancestor).
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href.lower().endswith(".pdf") or "OrgChart" in href:
            continue
        abs_url = _abs_url(href)
        if abs_url in seen_hrefs:
            continue
        entries.append(CaselistEntry(
            statute=statute, statute_url_code=statute_url_code,
            caselist_slug=caselist_slug, caselist_url=caselist_url,
            year_section="", docket_number="", docket_normalised="",
            party_caption="", decision_type_caselist="",
            pdf_url=abs_url,
            decision_tribunal=_classify_tribunal(href),
        ))
        seen_hrefs.add(abs_url)

    return entries


def fetch_caselist(slug: str, sleep: float = 0.3) -> str:
    """Fetch one per-statute caselist HTML page, raising on non-200."""
    url = f"{CASELIST_BASE}/{slug}"
    r = httpx.get(url, headers=HEADERS, follow_redirects=True, timeout=30)
    r.raise_for_status()
    log.info("caselist_fetched", slug=slug, status=r.status_code, size=len(r.text))
    time.sleep(sleep)
    return r.text


def discover_statute(statute: str) -> list[CaselistEntry]:
    entries: list[CaselistEntry] = []
    for slug in STATUTE_CASELISTS[statute]:
        url = f"{CASELIST_BASE}/{slug}"
        html = fetch_caselist(slug)
        page_entries = parse_caselist_html(statute, slug, url, html)
        log.info(
            "caselist_parsed", statute=statute, slug=slug, entries=len(page_entries),
        )
        entries.extend(page_entries)
    return entries


# ARB monthly archive discovery ----------------------------------------

_ARB_MONTHLY_RE = re.compile(r"^(?:\d{2}_\d{4}|\d{4})$")
# 5-digit zero-padding matches the YYYY-ARB-NNNNN convention; the trailing
# letter (e.g. 058A) is preserved.
_ARB_FILENAME_RE = re.compile(
    r"(?:^|/)(\d{2,4})[._-](\d{3,4}[A-Z]?)"
    r"[._-](?:SOXP|STAP|FRSP|FRSAP|ERAP|TAXP|CFPP|AMLP)"
    r"(?:_REDACTED)?\.PDF$",
    re.IGNORECASE,
)


def _normalise_arb_case_number(href: str) -> str:
    """Normalise ARB filename ARB number to YYYY-ARB-NNNNN form."""
    m = _ARB_FILENAME_RE.search(href)
    if not m:
        return href.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    raw_year, raw_num = m.group(1), m.group(2)
    if len(raw_year) == 2:
        yr_i = int(raw_year)
        year = (1900 + yr_i) if yr_i >= 96 else (2000 + yr_i)
    else:
        year = int(raw_year)
    n_match = re.match(r"^(\d+)([A-Z]?)$", raw_num)
    if n_match:
        num = int(n_match.group(1))
        suffix = n_match.group(2)
        return f"{year}-ARB-{num:05d}{suffix}"
    return f"{year}-ARB-{raw_num}"


def fetch_arb_index() -> list[str]:
    """Return all monthly-archive slugs from the ARB master index."""
    r = httpx.get(ARB_INDEX_URL, headers=HEADERS, follow_redirects=True, timeout=30)
    r.raise_for_status()
    log.info("arb_index_fetched", status=r.status_code, size=len(r.text))
    soup = BeautifulSoup(r.text, "html.parser")
    slugs: list[str] = []
    seen: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        slug = href.rsplit("/", 1)[-1]
        if not _ARB_MONTHLY_RE.match(slug) or len(slug) == 4:
            continue
        if slug in seen:
            continue
        seen.add(slug)
        slugs.append(slug)
    log.info("arb_index_parsed", monthly_slugs=len(slugs))
    return slugs


def parse_arb_monthly_html(
    monthly_slug: str, monthly_url: str, html: str,
) -> list[CaselistEntry]:
    """Extract one CaselistEntry per ARB PDF link on a monthly page."""
    soup = BeautifulSoup(html, "html.parser")
    article = soup.find("article") or soup
    entries: list[CaselistEntry] = []
    seen_urls: set[str] = set()
    for a in article.find_all("a", href=True):
        href = a["href"]
        if not href.lower().endswith(".pdf"):
            continue
        statute = _arb_suffix_to_statute(href)
        if statute is None:
            continue
        abs_url = _abs_url(href)
        if abs_url in seen_urls:
            continue
        seen_urls.add(abs_url)

        arb_case_number = _normalise_arb_case_number(href)

        container = a.find_parent("li") or a.find_parent("h2")
        ctx_text = container.get_text(" ", strip=True) if container else ""
        ctx_text = re.sub(
            r"\s*PDF(?:\s*\|\s*HTM)?\s*$", "", ctx_text, flags=re.IGNORECASE,
        ).strip()

        alj_match = re.search(
            r"ALJ\s+(?:Case\s+)?(?:Nos?\.)?\s*"
            r"(\d{4}[-\s][A-Z]{3,4}[-\s]\d{1,5})",
            ctx_text, re.IGNORECASE,
        )
        appealed_from = _normalise_docket(alj_match.group(1)) if alj_match else None

        party_caption = ""
        decision_type_caselist = ""
        if ctx_text:
            head = re.split(r"\s+ARB\s+(?:Case\s+)?Nos?\.", ctx_text, 1)[0]
            party_caption = head.strip(" ,")
            dt = re.search(
                r"\(([^)]*(?:Decision|Order|Dismissal|Remand)[^)]*)\)",
                ctx_text, re.IGNORECASE,
            )
            if dt:
                decision_type_caselist = dt.group(1).strip()

        entries.append(CaselistEntry(
            statute=statute, statute_url_code=STATUTE_URL_CODES[statute],
            caselist_slug=monthly_slug, caselist_url=monthly_url,
            year_section=monthly_slug,
            docket_number=arb_case_number,
            docket_normalised=arb_case_number,
            party_caption=party_caption,
            decision_type_caselist=decision_type_caselist,
            alj_filing_date_caselist=appealed_from,
            judge_surname_caselist=None,
            pdf_url=abs_url,
            decision_tribunal="ARB",
        ))
    return entries


def discover_arb_monthly(sleep: float = 0.3) -> list[CaselistEntry]:
    """Walk every monthly ARB archive and collect in-scope PDF entries."""
    slugs = fetch_arb_index()
    all_entries: list[CaselistEntry] = []
    for slug in slugs:
        url = f"{ARB_CASELIST_BASE}/{slug}"
        try:
            r = httpx.get(url, headers=HEADERS, follow_redirects=True, timeout=30)
            r.raise_for_status()
        except httpx.HTTPError as exc:
            log.warning("arb_monthly_fetch_failed", slug=slug, error=str(exc))
            continue
        page_entries = parse_arb_monthly_html(slug, url, r.text)
        log.info("arb_monthly_parsed", slug=slug, entries=len(page_entries))
        all_entries.extend(page_entries)
        time.sleep(sleep)
    return all_entries


DEFAULT_STATUTES: tuple[str, ...] = ("AMLA", "SOX", "CFPA", "TFA", "STAA", "FRSA", "ERA")


def discover_all(
    statutes: Iterable[str] = DEFAULT_STATUTES,
    include_arb_monthly: bool = True,
    out_path: Path | None = None,
) -> dict[str, list[CaselistEntry]]:
    """Run discovery across the seven in-scope statutes."""
    manifest: dict[str, list[CaselistEntry]] = {}
    seen_urls_by_statute: dict[str, set[str]] = {}
    for statute in statutes:
        entries = discover_statute(statute)
        seen = {e.pdf_url for e in entries}
        manifest[statute] = entries
        seen_urls_by_statute[statute] = seen

    if include_arb_monthly:
        log.info("arb_monthly_discover_start")
        arb_entries = discover_arb_monthly()
        statute_set = set(statutes)
        added_per_statute: dict[str, int] = {s: 0 for s in statute_set}
        for entry in arb_entries:
            if entry.statute not in statute_set:
                continue
            if entry.pdf_url in seen_urls_by_statute.get(entry.statute, set()):
                continue
            manifest.setdefault(entry.statute, []).append(entry)
            seen_urls_by_statute[entry.statute].add(entry.pdf_url)
            added_per_statute[entry.statute] += 1
        log.info("arb_monthly_discover_done", added_per_statute=added_per_statute)

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        serial = {k: [asdict(e) for e in v] for k, v in manifest.items()}
        out_path.write_text(json.dumps(serial, indent=2))
        log.info(
            "manifest_written",
            path=str(out_path), counts={k: len(v) for k, v in manifest.items()},
        )
    return manifest


if __name__ == "__main__":
    from collections import Counter

    from pipeline.logging_config import setup_logging
    setup_logging()
    out = Path(__file__).resolve().parent / "manifests" / "oalj_manifest.json"
    manifest = discover_all(out_path=out)
    for statute, entries in manifest.items():
        by_tribunal = Counter(e.decision_tribunal for e in entries)
        print(f"{statute}: {len(entries)} PDFs  ({dict(by_tribunal)})")
        if entries:
            sample = entries[0]
            print(
                f"  e.g. {sample.docket_normalised} | "
                f"{sample.party_caption[:60]} | "
                f"{sample.decision_type_caselist[:60]} | "
                f"date={sample.alj_filing_date_caselist} | "
                f"judge={sample.judge_surname_caselist}"
            )
