"""Download and normalize the 3 canonical data.gov FTC enforcement CSVs."""

from __future__ import annotations

import asyncio
import csv
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import httpx

from pipeline.http_client import fetch
from pipeline.logging_config import get_logger
from pipeline.text_utils import federal_fiscal_year

log = get_logger(__name__)

CSV_SOURCES: dict[str, str] = {
    "csv_merger": "https://www.ftc.gov/system/files/attachments/data-sets/ftc_merger_enforcement_actions_2.csv",
    "csv_nonmerger": "https://www.ftc.gov/system/files/attachments/data-sets/ftc_nonmerger_enforcement_actions_2.csv",
    "csv_civil_penalty": "https://www.ftc.gov/system/files/attachments/data-sets/ftc_civil_penalty_actions_2.csv",
}

# Bureau for the two competition CSVs is unambiguous from the source: the
# merger and nonmerger datasets are entirely Bureau of Competition matters.
# The civil-penalty CSV is NOT bureau-uniform, so it is NOT in this map --
# its bureau is derived per-row from the enforcement type (see
# _classify_civil_penalty_bureau).
_SOURCE_BUREAU = {
    "csv_merger": "Bureau of Competition",
    "csv_nonmerger": "Bureau of Competition",
}
_SOURCE_CASE_TYPE = {
    "csv_merger": "merger",
    "csv_nonmerger": "competition",
    "csv_civil_penalty": "civil_penalty",
}


def _classify_civil_penalty_bureau(enforcement_type: str | None) -> str:
    """Bureau for one row of the FTC civil-penalty dataset, from its type.

    The civil-penalty CSV's `MatterEnforcementType` is one of:

      - 'Civil Penalty (7a)'              -> Clayton Act §7A (15 U.S.C. §18a),
        the Hart-Scott-Rodino premerger-notification waiting-period penalty.
        Premerger / antitrust => Bureau of COMPETITION. (The prior blanket
        hardcode to Consumer Protection mislabeled every one of these.)

      - 'Civil Penalty (Order Violation)' -> a penalty for violating an
        existing FTC order. In this dataset (which is the Bureau of
        Competition's published civil-penalty list, sitting alongside the
        merger + nonmerger competition datasets) every order-violation row is
        a competition matter -- merger-divestiture-order violations (CVS/Revco,
        Rite Aid, Columbia/HCA, Alimentation Couche-Tard) and antitrust-order
        violations (McWane, Toys R Us, Bristol-Myers Squibb, Aspen Technology).
        => Bureau of COMPETITION.

    An unrecognized type returns 'Unknown' rather than guessing a bureau --
    the row is still loaded; bureau is just left honest about the uncertainty.
    """
    if not enforcement_type:
        return "Unknown"
    et = enforcement_type.strip().lower()
    if "7a" in et:
        # §7A / HSR premerger -- antitrust.
        return "Bureau of Competition"
    if "order violation" in et:
        # Order-violation penalties in the competition civil-penalty dataset.
        return "Bureau of Competition"
    log.warning("civil_penalty_bureau_unclassified", enforcement_type=enforcement_type)
    return "Unknown"


@dataclass
class CsvRecord:
    """One row from one of the 3 enforcement CSVs, normalized to wb.db schema."""

    source: str
    source_url: str
    matter_number_raw: str | None
    matter_number: str | None
    case_name: str | None
    enforcement_type: str | None
    bureau: str
    case_type: str
    industry: str | None
    filing_date: str | None
    fiscal_year: int | None
    raw_row: dict[str, str] = field(default_factory=dict)

    def to_row(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "source_url": self.source_url,
            "slug": None,
            "matter_number": self.matter_number,
            "matter_number_raw": self.matter_number_raw,
            "docket_number": None,
            "case_name": self.case_name,
            "defendants_long_title": None,
            "case_status": None,
            "enforcement_type": self.enforcement_type,
            "federal_court": None,
            "bureau": self.bureau,
            "case_type": self.case_type,
            "filing_date": self.filing_date,
            "filing_date_source": (
                "csv_matter_enforcement_date" if self.filing_date is not None else None
            ),
            "fiscal_year": self.fiscal_year,
            "industry": self.industry,
            "tags_json": None,
            "press_release_url": (
                self.source_url
                if self.source_url and "news-events/press-releases" in self.source_url
                else None
            ),
            "press_release_title": None,
            "n_documents": 0,
        }


def _strip_hash_wrap(s: str | None) -> str | None:
    if not s:
        return None
    s = s.strip()
    if s.startswith("#"):
        s = s[1:]
    if s.endswith("#"):
        s = s[:-1]
    s = s.strip()
    return s or None


def _normalize_matter_number(raw: str | None) -> str | None:
    if not raw:
        return None
    n = re.sub(r"\s+", "", raw).upper().strip()
    return n or None


def _parse_csv_date(s: str | None) -> tuple[str | None, int | None]:
    """Parse 'M/D/YYYY h:mm' -> (YYYY-MM-DD, federal_fiscal_year)."""
    if not s:
        return None, None
    s = s.strip()
    if not s:
        return None, None
    for fmt in ("%m/%d/%Y %H:%M", "%m/%d/%Y %I:%M %p", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            d = dt.date()
            return d.isoformat(), federal_fiscal_year(d)
        except ValueError:
            continue
    log.warning("csv_date_parse_failed", value=s)
    return None, None


def _normalize_header(name: str) -> str:
    return re.sub(r"\s+", "", name).lower()


def _parse_int_safely(s: str | None) -> int | None:
    """Parse `s` as an int, returning None on any failure.

    Used for FY columns where '2024' / '' / 'N/A' are all possible. Never
    silently substitutes one value for another -- caller decides what to do
    with None.
    """
    if not s or not s.strip():
        return None
    try:
        return int(s.strip())
    except ValueError:
        return None


def parse_csv(source_label: str, csv_text: str) -> list[CsvRecord]:
    """Parse one CSV into a list of CsvRecord.

    Header lookup is case-/whitespace-insensitive so merger vs nonmerger
    schema drift is harmless.
    """
    reader = csv.reader(io.StringIO(csv_text))
    rows = list(reader)
    if len(rows) < 2:
        return []
    headers = rows[0]
    idx = {_normalize_header(h): i for i, h in enumerate(headers)}

    def col(row: list[str], key: str) -> str | None:
        i = idx.get(_normalize_header(key))
        if i is None or i >= len(row):
            return None
        v = row[i].strip()
        return v or None

    records: list[CsvRecord] = []
    for row in rows[1:]:
        if not any(row):
            continue
        matter_raw = col(row, "MatterNumber")
        matter_norm = _normalize_matter_number(matter_raw)
        case_name = col(row, "MatterName")
        enforcement_type = col(row, "MatterEnforcementType")
        if enforcement_type is None:
            enforcement_type = col(row, "MatterCivilPenaltyType")

        industry = col(row, "MatterIndustry")
        link_raw = col(row, "Matterhyperlink")
        link_clean = _strip_hash_wrap(link_raw)
        if link_clean and not link_clean.lower().startswith("http"):
            link_clean = None

        date_raw = col(row, "MatterEnforcementDate") or col(row, "MatterCivilPenaltyDate")
        filing_date, fy_from_date = _parse_csv_date(date_raw)
        fy_from_col_str = col(row, "MatterEnforcementFY") or col(row, "MatterFYCivilPenalty")
        fy = _parse_int_safely(fy_from_col_str)
        if fy is None:
            fy = fy_from_date

        # ~30 of the ~644 CSV rows carry no hyperlink (an empty/'#' Matter
        # hyperlink cell). The schema requires a non-null UNIQUE source_url, so
        # rather than SILENTLY DROP these matters (the prior `if not
        # source_url: continue` behavior in run.py lost them), mint a stable
        # synthetic key. A matter number is NOT unique -- e.g. Loewen civil
        # penalty matter 9710012 has two distinct §7A events (1998 + 1999), and
        # both lack a link -- so a matter-only key would collide and INSERT OR
        # REPLACE would silently drop one. The key therefore hashes the full
        # identity (matter + name + enforcement type + date): distinct events
        # get distinct URLs, and a re-run of the same event reproduces the same
        # URL (idempotent).
        if link_clean:
            source_url = link_clean
        elif matter_norm or case_name:
            identity = "|".join(
                str(x) for x in (source_label, matter_norm, case_name, enforcement_type, filing_date)
            )
            digest = hashlib.sha1(identity.encode("utf-8")).hexdigest()[:12]
            source_url = f"ftc-csv://{source_label}/{matter_norm or 'no-matter'}/{digest}"
            log.info(
                "csv_row_no_hyperlink_synthetic_url",
                source=source_label, matter=matter_norm, name=case_name,
                synthetic_url=source_url,
            )
        else:
            # No link AND no matter number AND no name -> no stable identity.
            # Log and skip explicitly (never a silent drop).
            log.warning(
                "csv_row_dropped_no_identity",
                source=source_label, raw_row=row,
            )
            continue

        if source_label == "csv_civil_penalty":
            bureau = _classify_civil_penalty_bureau(enforcement_type)
        else:
            bureau = _SOURCE_BUREAU[source_label]

        rec = CsvRecord(
            source=source_label,
            source_url=source_url,
            matter_number_raw=matter_raw,
            matter_number=matter_norm,
            case_name=case_name,
            enforcement_type=enforcement_type,
            bureau=bureau,
            case_type=_SOURCE_CASE_TYPE[source_label],
            industry=industry,
            filing_date=filing_date,
            fiscal_year=fy,
            raw_row={h: row[i] if i < len(row) else "" for h, i in zip(headers, range(len(headers)))},
        )
        records.append(rec)
    return records


async def fetch_csv(client: httpx.AsyncClient, url: str) -> str:
    r = await fetch(client, url, agency="FTC")
    raw = r.content
    encoding = r.encoding or "utf-8"
    try:
        return raw.decode(encoding)
    except (UnicodeDecodeError, LookupError):
        return raw.decode("latin-1", errors="replace")


def _content_identity(rec: CsvRecord) -> tuple:
    """Stable identity of a CSV row's enforcement event (URL-independent)."""
    return (rec.source, rec.matter_number, rec.case_name, rec.enforcement_type, rec.filing_date)


def disambiguate_source_urls(records: list[CsvRecord]) -> int:
    """Make `source_url` unique across distinct events that share a real URL.

    The schema requires UNIQUE(source_url), but the FTC data legitimately
    re-uses one canonical URL across SEVERAL distinct enforcement events: one
    case-list page covers BMS-Buspar + BMS-Taxol + BMS-Cisplatin; one press
    release covers the Rales/Colfax and Okumus/Web.com §7A actions; the Endo
    enforcement page lists 4 distinct actions; etc. Letting INSERT OR REPLACE
    collapse those on the shared URL would be silent data loss.

    For any real (non-synthetic) URL claimed by >1 record, we keep the URL bare
    for the first DISTINCT event and append a stable `#evt=<hash>` suffix to
    each additional distinct event, where the hash is over the content identity
    (matter + name + type + date). Two byte-identical rows (the lone McWane
    true-duplicate) share an identity, so they collapse to the same suffixed
    URL -- correct. Synthetic ftc-csv:// URLs already encode the content hash,
    so they are left untouched. Returns the number of URLs rewritten.
    """
    by_url: dict[str, list[CsvRecord]] = {}
    for rec in records:
        by_url.setdefault(rec.source_url, []).append(rec)

    rewritten = 0
    for url, recs in by_url.items():
        if len(recs) == 1 or url.startswith("ftc-csv://"):
            continue
        # Group the colliding records by content identity. Distinct identities
        # beyond the first get a stable suffix; identical ones keep one URL.
        identities: dict[tuple, str] = {}
        first_identity_seen = False
        for rec in recs:
            ident = _content_identity(rec)
            if ident in identities:
                rec.source_url = identities[ident]
                continue
            if not first_identity_seen:
                # First distinct event keeps the bare canonical URL.
                identities[ident] = url
                first_identity_seen = True
            else:
                digest = hashlib.sha1(
                    "|".join(str(x) for x in ident).encode("utf-8")
                ).hexdigest()[:12]
                new_url = f"{url}#evt={digest}"
                identities[ident] = new_url
                rec.source_url = new_url
                rewritten += 1
                log.info(
                    "csv_shared_url_disambiguated",
                    base_url=url, matter=rec.matter_number,
                    name=rec.case_name, new_url=new_url,
                )
    if rewritten:
        log.info("csv_url_disambiguation_summary", urls_rewritten=rewritten)
    return rewritten


async def fetch_all_csvs(client: httpx.AsyncClient) -> dict[str, list[CsvRecord]]:
    """Fetch all 3 enforcement CSVs and return {source_label: [records]}."""
    async def fetch_one(label: str, url: str) -> tuple[str, list[CsvRecord]]:
        text = await fetch_csv(client, url)
        records = parse_csv(label, text)
        log.info("csv_fetched", source=label, n_rows=len(records), url=url)
        return label, records

    results = await asyncio.gather(
        *(fetch_one(label, url) for label, url in CSV_SOURCES.items())
    )
    by_label = dict(results)
    # Disambiguate shared real URLs across ALL three CSVs at once (collisions
    # such as Aspen Technology and Toys R Us span merger<->civil_penalty).
    all_records = [rec for recs in by_label.values() for rec in recs]
    disambiguate_source_urls(all_records)
    return by_label
