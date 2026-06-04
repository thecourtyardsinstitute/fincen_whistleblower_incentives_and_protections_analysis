"""Parse U.S. Tax Court opinion PDFs (cover-page-anchored).

Cover page structure:
  [cite line - first line on first page]
    147 T.C. No. 4
    OR T.C. Memo. 2019-23
    OR Order (no cite, just "ORDER" at top of page)
  UNITED STATES TAX COURT
  [PETITIONER NAME (ALL CAPS)], Petitioner v.
  COMMISSIONER OF INTERNAL REVENUE, Respondent
  Docket No. NNNNN-NNX.   <- can be multi-docket
  Filed [Month DD, YYYY].

Parameter naming: every "_text" parameter that documents itself as a
"cover" gets passed the FULL `raw_text` and slices the first N chars
internally. We name them `raw_text` to match what's actually passed.
"""

from __future__ import annotations

import re
from typing import Optional

from pipeline.logging_config import get_logger
from pipeline.text_utils import normalize_dashes

log = get_logger(__name__)


# Cover-page slice sizes (calibrated against the 8-PDF small-N).
# COVER_PAGE_CHARS captures the "Docket No." line on every PDF in the set;
# the longest cover-page prefix observed was ~850 chars.
COVER_PAGE_CHARS = 1000

# OPINION_TYPE_HEAD_CHARS bounds the citation-line search. The "147 T.C. No. 4"
# / "T.C. Memo. 2019-23" cite always lives on the first 1-2 lines of page 1,
# well within 400 chars.
OPINION_TYPE_HEAD_CHARS = 400

# Petitioner-name capture cap: 250 chars between header and "Petitioner" is
# enough for the longest hand-verified caption (joint petitioners ~180 chars).
PETITIONER_CAPTURE_CHARS = 250

# Judge-name search window: 5000 chars covers the cover page + introductory
# header for the Sachdev case (where the judge appears in a "Before:" header
# 4000 chars into the document).
JUDGE_SEARCH_CHARS = 5000

# Outcome classifier scans the first 8000 chars; the "Held:" / dispositive
# holding statement is consistently within the first 4-6 pages.
OUTCOME_HEAD_CHARS = 8000


# ------------------------------------------------------------------
# Regex patterns
# ------------------------------------------------------------------

_DOCKET_COVER_PAT = re.compile(
    r"Docket\s*Nos?\.?\s*([\d]+-\d+[A-Z]?)\b", re.IGNORECASE,
)
_MULTI_DOCKET_COVER_PAT = re.compile(
    r"Docket\s*Nos?\.?\s*([\d]+-\d+[A-Z]?)\s*,\s*([\d]+-\d+[A-Z]?)\b",
    re.IGNORECASE,
)
# Slip-opinion caption: `UNITED STATES TAX COURT \n <NAME>, Petitioner`.
# The negative lookahead on REPORTS prevents matching the running header
# `UNITED STATES TAX COURT REPORTS` that appears mid-document on bound
# Reports-volume opinions (which carry no slip-opinion header on page 1 and
# would otherwise capture footnote text like "REPORTS 1 The name of...").
_PETITIONER_COVER_PAT = re.compile(
    r"UNITED\s+STATES\s+TAX\s+COURT\s+(?!REPORTS)"
    + rf"([\s\S]{{1,{PETITIONER_CAPTURE_CHARS}}}?)"
    r"\s*[,;]?\s*Petitioner",
    re.IGNORECASE,
)
# Anonymized whistleblower caption (both slip `Petitioner` and bound-volume
# all-caps `PETITIONER` forms): `WHISTLEBLOWER 14106-10W, PETITIONER v.`.
_PETITIONER_WB_PAT = re.compile(
    r"(WHISTLEBLOWER\s+\d+-\d+W)\s*,\s*PETITIONER", re.IGNORECASE,
)
# Bound U.S. Tax Court Reports caption: the page opens with a volume page
# number, then `<NAME>, PETITIONER v. COMMISSIONER OF INTERNAL REVENUE,
# RESPONDENT` in all caps (e.g. `37 \nKENNETH WILLIAM KASPER, PETITIONER v.
# COMMISSIONER ...`; `393 \n...ROBERT LIPPOLIS, PETITIONER v. ...`). The name
# is the run of caption characters immediately before `, PETITIONER v.`. A
# leading footnote block (the Lippolis opinion prints a Rule-reference
# footnote above the caption) is tolerated by capturing only the final
# name segment via the non-greedy boundary on the comma.
_PETITIONER_REPORTS_PAT = re.compile(
    r"(?:^|\n)\s*([A-Z][A-Z .,'&\-]{2,120}?)\s*,\s*PETITIONER\s+v\.\s+"
    r"COMMISSIONER",
)
_JUDGE_PAT = re.compile(
    r"(?:^|\n)\s*([A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+)?)\s*,\s*Judge\b",
    re.MULTILINE,
)
# Section-header boilerplate that PyMuPDF flattens onto the front of the
# judge byline (e.g. `OPINION \n \nTORO, Judge:`). The qualifiers
# MEMORANDUM / SUPPLEMENTAL / REVIEWED can precede the OPINION token.
_OPINION_HEADER_PREFIX_PAT = re.compile(
    r"^\s*(?:MEMORANDUM\s+|SUPPLEMENTAL\s+|REVIEWED\s+)?OPINION\s+",
    re.IGNORECASE,
)
_FILED_DATE_PAT = re.compile(
    r"Filed\s+(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+(\d{1,2}),\s+(\d{4})",
)

_TC_NO_PAT = re.compile(r"\b(\d{2,3})\s+T\.?C\.?\s+No\.?\s+(\d+)\b", re.IGNORECASE)
_TC_MEMO_PAT = re.compile(r"T\.?C\.?\s+Memo\.?\s+(\d{4}-\d+)\b", re.IGNORECASE)
_TC_SUMMARY_PAT = re.compile(r"T\.?C\.?\s+Summary\s+Opinion", re.IGNORECASE)
_TC_ORDER_PAT = re.compile(
    r"\b(ORDER\s+OF\s+DISMISSAL|ORDER\s+AND\s+DECISION|^\s*ORDER\b)",
    re.IGNORECASE | re.MULTILINE,
)

_IRC_PAT = re.compile(
    r"(?:section|§|sec\.)\s*(7623(?:\([abcd]\)(?:\(\d+\)(?:\([A-Z]\))?)?)?)",
    re.IGNORECASE,
)


# ------------------------------------------------------------------
# Field-level parsers (every parameter is `raw_text` -- the full doc text)
# ------------------------------------------------------------------


def parse_docket_number(raw_text: str, source_id: str = "") -> Optional[str]:
    """Parse docket number from the first COVER_PAGE_CHARS chars (the cover page)."""
    head = raw_text[:COVER_PAGE_CHARS]

    m = _MULTI_DOCKET_COVER_PAT.search(head)
    if m:
        return m.group(1).upper()

    m = _DOCKET_COVER_PAT.search(head)
    if m:
        return m.group(1).upper()

    if source_id and re.match(r"^\d+-\d+[A-Z]?$", source_id):
        return source_id.upper()

    return None


def parse_petitioner_name(raw_text: str) -> Optional[str]:
    """Parse petitioner name from the cover page (first COVER_PAGE_CHARS chars).

    Precedence (most specific first):
      1. Anonymized whistleblower caption `WHISTLEBLOWER NNNN-NNW, PETITIONER`
         -- both slip and bound-volume forms.
      2. Slip-opinion caption `UNITED STATES TAX COURT \n <NAME>, Petitioner`.
      3. Bound U.S. Tax Court Reports caption `<NAME>, PETITIONER v.
         COMMISSIONER` (no slip header; opens with a volume page number).

    The Reports-volume branch (3) is what fixes the prior mis-captures
    where the slip-opinion anchor instead grabbed the `UNITED STATES TAX
    COURT REPORTS` running header / footnote text (e.g. Kasper 13399-10W,
    Lippolis 18172-12W returned None; the Friedland whistleblower opinion
    returned "REPORTS 1 The name of").
    """
    head = raw_text[:COVER_PAGE_CHARS]

    m = _PETITIONER_WB_PAT.search(head)
    if m:
        return m.group(1).strip().upper()

    m = _PETITIONER_COVER_PAT.search(head)
    if m:
        name = m.group(1).strip()
        if "UNITED STATES TAX COURT" not in name.upper() and len(name) <= 200:
            normalized = _normalize_petitioner(name)
            if normalized:
                return normalized

    m = _PETITIONER_REPORTS_PAT.search(head)
    if m:
        normalized = _normalize_petitioner(m.group(1).strip())
        if normalized:
            return normalized

    return None


# Cover-page boilerplate that can precede the petitioner caption, in any
# order: the precedential cite (`164 T.C. No. 8`), the memorandum cite
# (`T.C. Memo. 2020-29`), and the section qualifiers REVIEWED / OPINION /
# SUPPLEMENTAL. The IRS prints these between `UNITED STATES TAX COURT` and
# the petitioner name on full/reviewed opinions (e.g. the Alberto Garcia
# reviewed opinion leads `REVIEWED \n164 T.C. No. 8 \nALBERTO GARCIA, JR.`),
# and the order of cite-vs-qualifier is not fixed across opinions. A single
# pass that strips one prefix in a fixed order leaves the other behind, so we
# strip iteratively until the head is clean.
_PETITIONER_PREFIX_PATS = (
    re.compile(r"^\s*\d{2,3}\s+T\.?\s*C\.?\s+No\.?\s+\d+\s*", re.IGNORECASE),
    re.compile(r"^\s*T\.?\s*C\.?\s+Memo\.?\s+\d{4}-\d+\s*", re.IGNORECASE),
    re.compile(r"^\s*T\.?\s*C\.?\s+Summary\s+Opinion\s+\d{4}-\d+\s*", re.IGNORECASE),
    re.compile(r"^\s*(?:reviewed|opinion|supplemental)\s+", re.IGNORECASE),
    # The Tax Court's mailing address block prints between the
    # `UNITED STATES TAX COURT` header and the petitioner caption on some
    # covers (and on scanned ORDERs the OCR flattens it onto one line):
    # `UNITED STATES TAX COURT \nWASHINGTON, DC 20217 \n<NAME>, Petitioner`.
    # Strip the address so it doesn't leak into the petitioner name (it was
    # the source of "WASHINGTON, DC 20217 ANONYMOUS 1 AND ANONYMOUS 2").
    re.compile(r"^\s*WASHINGTON,?\s*D\.?\s*C\.?\s*\d{5}\s*", re.IGNORECASE),
    # `CLC` (Closely-held / consolidated-lead-case stamp) sometimes precedes
    # the lead petitioner on consolidated covers.
    re.compile(r"^\s*CLC\s+", re.IGNORECASE),
)


def _normalize_petitioner(name: str) -> str:
    """Strip line breaks, citation noise, trailing 'Petitioner' boilerplate.

    The leading cite/qualifier strip is iterated to fixpoint so the cite and
    the REVIEWED/OPINION qualifier are removed regardless of which precedes
    the other on the cover page.
    """
    name = re.sub(r"\s+", " ", name).strip()
    changed = True
    while changed:
        changed = False
        for pat in _PETITIONER_PREFIX_PATS:
            new = pat.sub("", name)
            if new != name:
                name = new.lstrip()
                changed = True
    # Drop the caption column-alignment parentheses that Tax Court ORDER
    # covers print between the name and `Petitioner` (`JOSEPH A. INSINGA, \n)
    # \n) \nPetitioner` -> flattened `JOSEPH A. INSINGA, ) )`). They are
    # layout artifacts, never part of the name.
    name = re.sub(r"[()]", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = name.strip(",;. \t")
    name = re.sub(r"\bpetitioners?\b\.?\s*v?\.?$", "", name, flags=re.IGNORECASE).strip()
    name = name.rstrip(",;.")
    return name


def parse_judge_name(raw_text: str) -> Optional[str]:
    """Parse the authoring judge's last name from the first JUDGE_SEARCH_CHARS chars.

    Tax Court opinions print the section header `OPINION` (or `MEMORANDUM
    OPINION`) on its own line immediately above the authoring judge's
    `LASTNAME, Judge:` byline. PyMuPDF flattens the intervening blank lines
    into the captured group, so the raw match is e.g. `OPINION \n \nTORO`.
    The `OPINION` token (and any preceding `MEMORANDUM`/`SUPPLEMENTAL`/
    `REVIEWED` qualifier) is structural boilerplate, never part of the
    judge's name, so we strip it off the front of the candidate.
    """
    head = raw_text[:JUDGE_SEARCH_CHARS]
    m = _JUDGE_PAT.search(head)
    if not m:
        return None
    candidate = m.group(1)
    # Drop the leading section-header line(s) the regex swept in.
    candidate = _OPINION_HEADER_PREFIX_PAT.sub("", candidate)
    candidate = re.sub(r"\s+", " ", candidate).strip()
    if len(candidate) < 3 or candidate.lower() in {"the", "a", "by", "to"}:
        return None
    return candidate


def parse_filed_date(raw_text: str) -> Optional[str]:
    """Parse the 'Filed X, YYYY' date in ISO format from the cover page."""
    head = raw_text[:COVER_PAGE_CHARS]
    m = _FILED_DATE_PAT.search(head)
    if not m:
        return None
    months = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    try:
        month = months.index(m.group(1)) + 1
        day = int(m.group(2))
        year = int(m.group(3))
        return f"{year:04d}-{month:02d}-{day:02d}"
    except (ValueError, IndexError):
        return None


def classify_opinion_type(raw_text: str) -> Optional[str]:
    """Classify opinion type from the first OPINION_TYPE_HEAD_CHARS chars."""
    head = raw_text[:OPINION_TYPE_HEAD_CHARS]

    if _TC_MEMO_PAT.search(head):
        return "memorandum"
    if _TC_NO_PAT.search(head):
        return "full"
    if _TC_SUMMARY_PAT.search(head):
        return "summary"
    # ORDER: first 3 lines of the cover.
    first_lines = head.strip().split("\n")[:3]
    for line in first_lines:
        if re.match(r"^\s*ORDER\b", line, re.IGNORECASE):
            return "order"
    return None


def parse_irc_sections(raw_text: str) -> Optional[str]:
    """Return semicolon-separated unique 7623 subsection citations, or None."""
    found: set[str] = set()
    for m in _IRC_PAT.finditer(raw_text):
        found.add(f"§{m.group(1)}")
    if not found:
        return None
    return "; ".join(sorted(found))


def classify_outcome(raw_text: str) -> Optional[str]:
    """Classify the outcome from the first OUTCOME_HEAD_CHARS chars."""
    text = raw_text[:OUTCOME_HEAD_CHARS]
    lt = text.lower()

    if re.search(r"stipulated\s+decision", lt):
        return "settled"
    if re.search(r"(?:parties|case)\s+(?:have\s+)?settled", lt):
        return "settled"

    if re.search(
        r"remand(?:ed|ing)?[^.]{0,200}without\s+retaining\s+jurisdiction", lt,
    ):
        return "remanded"
    if re.search(r"joint\s+motion\s+to\s+remand", lt) and re.search(
        r"grant\s+(?:the\s+)?(?:parties[''’]?\s+)?(?:joint\s+)?motion", lt
    ):
        return "remanded"

    if re.search(
        r"(?:grant(?:s|ed|ing)?\s+(?:petitioner[''’]?s?[''’]?|respondent[''’]?s?[''’]?|"
        r"the\s+|the\s+parties[''’]?\s+)?motion\s+to\s+dismiss"
        r"|dismiss(?:ed|ing)?\s+for\s+(?:lack\s+of\s+)?jurisdiction)", lt,
    ):
        return "dismissed"
    if re.search(r"motion\s+to\s+(?:voluntarily\s+)?dismiss", lt) and re.search(
        r"motion\s+(?:will\s+be|is)\s+granted", lt,
    ):
        return "dismissed"

    if re.search(
        r"grant\s+(?:the\s+)?respondent[''’]?s?[''’]?\s+motion\s+for\s+summary\s+judgment",
        lt,
    ):
        return "award_denied"

    if re.search(r"award\s+(?:is\s+)?(?:sustained|affirmed|upheld|granted)", lt):
        return "award_sustained"
    if re.search(r"\b(?:held|we\s+hold|holding)[^.]{0,200}entitled\s+to\s+an?\s+award", lt):
        return "award_sustained"
    if re.search(r"shall\s+receive\s+an?\s+award", lt):
        return "award_sustained"

    if re.search(r"award\s+(?:is\s+)?(?:modified|adjusted|reduced|increased)", lt):
        return "award_modified"

    if re.search(
        r"\b(?:not\s+entitled\s+to\s+an?\s+award|deny\s+the\s+(?:claim|petition)|"
        r"award\s+(?:is\s+)?denied)\b", lt,
    ):
        return "award_denied"

    return None


def parse_opinion(
    raw_text: str,
    source_id: str = "",
    pdf_path: str = "",
) -> dict:
    """Parse a Tax Court whistleblower opinion PDF text.

    Returns dict with columns ready for irs_opinions insert.
    """
    raw_text = normalize_dashes(raw_text or "")
    result = {
        "docket_number": None,
        "petitioner_name": None,
        "judge_name": None,
        "filed_date": None,
        "opinion_type": None,
        "outcome": None,
        "irc_section": None,
        "is_whistleblower": False,
        "is_multi_docket": False,
        "secondary_docket": None,
        "confidence_score": 0.0,
    }

    if not raw_text or not raw_text.strip():
        log.warning("parse_empty_text", source_id=source_id)
        return result

    cover = raw_text[:COVER_PAGE_CHARS]
    signals = 0
    n_signals = 7  # docket, petitioner, judge, filed_date, opinion_type, irc, outcome

    docket = parse_docket_number(raw_text, source_id)
    if docket:
        result["docket_number"] = docket
        signals += 1
        m = _MULTI_DOCKET_COVER_PAT.search(cover)
        if m:
            result["is_multi_docket"] = True
            result["secondary_docket"] = m.group(2).upper()
        if docket.endswith("W"):
            result["is_whistleblower"] = True

    pet = parse_petitioner_name(raw_text)
    if pet:
        result["petitioner_name"] = pet
        signals += 1
        if re.match(r"WHISTLEBLOWER\s+\d+", pet, re.IGNORECASE):
            result["is_whistleblower"] = True

    judge = parse_judge_name(raw_text)
    if judge:
        result["judge_name"] = judge
        signals += 1

    fd = parse_filed_date(raw_text)
    if fd:
        result["filed_date"] = fd
        signals += 1

    opt = classify_opinion_type(raw_text)
    if opt:
        result["opinion_type"] = opt
        signals += 1

    sections = parse_irc_sections(raw_text)
    if sections:
        result["irc_section"] = sections
        signals += 1

    outcome = classify_outcome(raw_text)
    if outcome:
        result["outcome"] = outcome
        signals += 1

    result["confidence_score"] = round(min(signals / n_signals, 1.0), 3)

    log.info(
        "opinion_parsed",
        source_id=source_id, docket=result["docket_number"],
        opt_type=result["opinion_type"], outcome=result["outcome"],
        is_wb=result["is_whistleblower"], confidence=result["confidence_score"],
    )

    return result


def parse_all(cases_with_text: list[dict]) -> list[dict]:
    """Parse all cases that have raw_text and update them in-place."""
    parsed = []
    for case in cases_with_text:
        raw_text = case.get("raw_text") or ""
        sid = case.get("source_id", "")
        fields = parse_opinion(raw_text, source_id=sid, pdf_path=case.get("pdf_path", ""))
        case.update(fields)
        if fields["confidence_score"] > 0:
            parsed.append(case)
    log.info(
        "parse_all_complete",
        total=len(cases_with_text), with_signal=len(parsed),
    )
    return parsed
