"""Structured-field extractor for OALJ + ARB decision PDFs.

Consumes the ExtractionResult output of oalj_extract plus the CaselistEntry
discovered upstream by oalj_discover, and emits one OALJDecision per
(PDF, case) pair ready for DB insert.

The parser detects the tribunal from the first ~600 chars of the body
(Office of Administrative Law Judges vs Administrative Review Board) and
routes to tribunal-specific extractors.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from pipeline.logging_config import get_logger

log = get_logger(__name__)


# ----- Regex catalogue ---------------------------------------------------

_RE_ISSUE_DATE = re.compile(
    r"Issue\s+Date:\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})",
)
_RE_ISSUE_DATE_ALT = re.compile(
    r"Dated:\s*([A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4})",
)

_RE_CASE_NO = re.compile(
    r"(?:CASE\s+NOS?\.?|CASE\s+NUMBER|OALJ\s+No\.?|OALJ\s+Case\s+No\.?"
    r"|Case\s+Nos?\.?)\s*:?\s*"
    r"(\d{4}[-\s]?[A-Z]{3,4}[-\s]?\d{1,5})",
    re.IGNORECASE,
)
_RE_OSHA_NO = re.compile(
    r"OSHA(?:\s+Case)?\s+No\.?\s*:?\s*([\d\-]+)",
    re.IGNORECASE,
)

# Authoritative docket token embedded in the OALJ PDF filename / URL, e.g.
# ".../JIANG_JOHN_v_WELLS_FARGO_BANK_2017SOX00026_(SEP_07_2017)_..._PD.PDF".
# This is the docket the case was FILED on the OALJ caselist as; the in-body
# _RE_CASE_NO often matches a CITED PRECEDENT instead of the case's own caption
# (e.g. 5 unrelated 2017-era PDFs all stored the bogus precedent "1991-ERA-00025").
# We therefore prefer the filename token as case_number and use the in-body
# caption only as a cross-check.
_RE_FILENAME_DOCKET = re.compile(r"_(\d{4})([A-Z]{3,4})(\d{1,5})_", re.IGNORECASE)


def parse_filename_docket(pdf_url: str | None, pdf_path: str | None = None) -> str | None:
    """Return the authoritative docket from the PDF filename, e.g. 2017-SOX-00026.

    Verified against in-body captions (KALKUNTE 2004-SOX-00056, JIANG
    2017-SOX-00026): the filename token matches the caption exactly, whereas the
    body-regex value can be a cited precedent. Normalised to YYYY-STATUTE-NNNNN.
    """
    for src in (pdf_url, pdf_path):
        if not src:
            continue
        m = _RE_FILENAME_DOCKET.search(src)
        if m:
            return f"{m.group(1)}-{m.group(2).upper()}-{int(m.group(3)):05d}"
    return None

# Decision-type heading prefixes. Order matters: most-specific first, then
# the bare 'ORDER' catch-all last.
_DECISION_TYPE_PREFIXES = (
    "DECISION AND ORDER",
    "RECOMMENDED DECISION AND ORDER",
    "RECOMMENDED DECISION",
    "ORDER GRANTING",
    "ORDER DENYING",
    "ORDER OF DISMISSAL",
    "ORDER DISMISSING",
    "ORDER APPROVING",
    "ORDER CANCELLING",
    "ORDER OF SUMMARY",
    "ORDER REMANDING",
    "SUMMARY DECISION",
    "FINAL DECISION",
    "ORDER",
)

# Judge signature: 4-40 char name on its own line, followed by
# Administrative Law Judge title. The {4,40} bounds: shortest signature
# observed is 5 chars (e.g., 'CHIEF'), longest is ~30 chars; 40 covers
# suffix variants ('JR.' etc.).
#
# Two variants (uppercase preferred, mixed-case fallback). Each pattern uses
# `(?<=\n)[ \t]*NAME[ \t]*(?:\n[ \t]*)+TITLE` — no overlapping `\s*` ranges,
# so backtracking stays bounded. Previous pattern `\n\s*NAME\s*(?:\n\s*)+TITLE`
# combined with `re.IGNORECASE` triggered catastrophic backtracking (~25s) on
# decisions whose body text contained many blank-line sequences, e.g. the
# Deligdish AMLA dismissal order.
_RE_JUDGE_SIG_UPPER = re.compile(
    r"(?<=\n)[ \t]*([A-Z][A-Z\.\-, ]{4,40}[A-Z\.])[ \t]*(?:\n[ \t]*)+"
    r"(?:District\s+)?(?:Chief\s+)?(?:U\.?\s*S\.?\s+|United\s+States\s+)?"
    r"Administrative\s+Law\s+Judge",
    re.IGNORECASE,
)
_RE_JUDGE_SIG_MIXED = re.compile(
    r"(?<=\n)[ \t]*([A-Z][A-Za-z\.\-, ]{4,40}[A-Za-z\.])[ \t]*(?:\n[ \t]*)+"
    r"(?:District\s+)?(?:Chief\s+)?(?:U\.?\s*S\.?\s+|United\s+States\s+)?"
    r"Administrative\s+Law\s+Judge",
    re.IGNORECASE,
)
# Tail-window size for the signature search. Signatures are always near the
# end of the document; the boilerplate "NOTICE OF APPEAL" block adds ~3kB of
# false-positive matches against "Chief Administrative Law Judge", but the
# real signature appears BEFORE that boilerplate. Searching the last 8000
# chars catches both cases and keeps the regex input small.
_JUDGE_SIG_TAIL_CHARS = 8000
# Phrases that look like a signature name but are boilerplate fragments;
# we reject them when scanning matches in reverse order.
_JUDGE_SIG_BOILERPLATE = frozenset({"OFFICE OF", "DEPARTMENT OF", "CHIEF", "BOARD OF"})

_RE_COMPLAINANT = re.compile(
    # Up to 8 noise lines between "In the Matter of" and the name; covers
    # case-number / OSHA-number lines plus optional "(Pro se)" markers.
    r"In\s+the\s+Matter\s+of[:\s]*\n"
    r"(?:[^\n]*\n){0,8}?"
    r"\s*([A-Z][A-Z ,\.\-'’]{2,80}?)\s*,?\s*\n"
    r"(?:[^\n]*\n){0,3}?"
    r"\s*Complainants?\b",
    re.IGNORECASE,
)
_RE_RESPONDENT = re.compile(
    # Allow respondent name to span 1-3 lines and up to 400 chars total
    # (longest observed name is ~280 chars with d/b/a aliases).
    r"\bvs?\.\s*\n+"
    r"(?:[^\n]*(?:Case\s+(?:No|Number)|OSHA\s+(?:Case\s+)?No|"
    r"DATE\s*:|ALJ\s+[A-Z])[^\n]*\n+\s*){0,3}"
    r"([A-Z][A-Z0-9 ,\.\&\-'’/\(\)\n]{2,400}?)\s*\n+"
    r"(?:[^\n]*DATE\s*:[^\n]*\n+\s*)?"
    r"\s*Respondents?\b",
    re.IGNORECASE,
)

# Statute patterns: section-symbol variants only (no U+FFFD acceptance).
# U+00A7 (§) is the canonical glyph; pipelines emitting U+FFFD have a decode
# bug upstream, NOT a regex bug we can paper over.
_STATUTE_PATTERNS = {
    "AMLA": re.compile(
        r"(?:31\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*5323"
        r"|Anti[-\s]?Money\s+Laundering\s+Act)",
        re.IGNORECASE,
    ),
    "SOX":  re.compile(
        r"(?:18\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*1514A"
        r"|Sarbanes[-\s]?Oxley"
        r"|Corporate\s+and\s+Criminal\s+Fraud\s+Accountability\s+Act)",
        re.IGNORECASE,
    ),
    "CFPA": re.compile(
        r"(?:12\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*5567"
        r"|Consumer\s+Financial\s+Protection\s+Act"
        r"|Section\s+1057\s+of\s+the\s+Dodd[-\s]?Frank)",
        re.IGNORECASE,
    ),
    "TFA":  re.compile(
        r"(?:26\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*7623"
        r"|Taxpayer\s+First\s+Act)",
        re.IGNORECASE,
    ),
    "STAA": re.compile(
        r"(?:49\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*(?:31105|2305)"
        r"|Surface\s+Transportation\s+Assistance\s+Act)",
        re.IGNORECASE,
    ),
    "FRSA": re.compile(
        r"(?:49\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*20109"
        r"|Federal\s+Rail(?:road)?\s+Safety\s+Act)",
        re.IGNORECASE,
    ),
    "ERA":  re.compile(
        r"(?:42\s+U\.?S\.?C\.?(?:A\.?)?\s+(?:§|\xa7|Section)?\s*5851"
        r"|Energy\s+Reorganization\s+Act)",
        re.IGNORECASE,
    ),
}

_RE_ARB_REVIEW_NOTICE = re.compile(
    r"(?:Administrative\s+Review\s+Board|Petition\s+for\s+Review)",
    re.IGNORECASE,
)

_RE_TRIBUNAL_ARB = re.compile(
    r"\bAdministrative\s+Review\s+Board\b", re.IGNORECASE,
)
_RE_TRIBUNAL_ALJ_HEADER = re.compile(
    r"\bOffice\s+of\s+Administrative\s+Law\s+Judges\b", re.IGNORECASE,
)

_RE_ARB_DATE = re.compile(
    r"\bDATE\s*:\s*([A-Z][a-z]+\.?\s+\d{1,2},\s+\d{4})",
)
_RE_ARB_CASE_NO = re.compile(
    r"ARB\s+(?:Case\s+)?Nos?\.?\s*:?\s*(\d{2,4})[-\s](\d{3,4}[A-Z]?)",
    re.IGNORECASE,
)
_RE_ARB_ALJ_NO = re.compile(
    r"ALJ\s+(?:Case\s+)?N[O0]s?\.?\s*:?\s*"
    r"(\d{4}[-\s][A-Z]{3,4}[-\s]\d{1,5})",
    re.IGNORECASE,
)
_RE_ARB_PANEL_NAME = re.compile(
    r"\b([A-Z][A-Z\-']{2,}(?:[ ,]+(?:JR\.?|SR\.?|II|III))?)\s*,\s*"
    r"(?:Chief\s+)?Administrative\s+Appeals\s+Judges?",
)

_RE_REMEDY = {
    "reinstatement":         re.compile(r"\breinstat\w+", re.IGNORECASE),
    "back_pay":              re.compile(r"\bback\s+pay\b", re.IGNORECASE),
    "front_pay":             re.compile(r"\bfront\s+pay\b", re.IGNORECASE),
    "attorney_fees":         re.compile(r"\battorney(?:'s)?\s+fees\b", re.IGNORECASE),
    "compensatory_damages":  re.compile(r"\bcompensatory\s+damages\b", re.IGNORECASE),
    "punitive_damages":      re.compile(r"\bpunitive\s+damages\b", re.IGNORECASE),
}

# Outcomes where the complainant did NOT prevail: no remedy is ORDERED to the
# complainant, so remedies_json must be []. (The old context-blind scan stamped
# remedy keywords from procedural-history recitations and legal-standard
# boilerplate onto these — 456 false positives. See parse_remedies.)
_NON_PREVAILING_OUTCOMES = frozenset({
    "dismissed", "settled", "withdrawn",
    "summary_decision_for_respondent",
})

# Award verbs that, inside the disposition block, indicate a remedy was actually
# ORDERED to the complainant rather than merely discussed. The complainant is
# the payee ("pay to the complainant", "complainant ... shall receive", "is
# entitled to", "is awarded"); respondent is the payor ("respondent shall pay").
_RE_DISPOSITION_HEAD = re.compile(
    r"(?:^|\n)\s*(?:RECOMMENDED\s+ORDER|ORDER\b|IT\s+IS\s+(?:HEREBY\s+)?ORDERED"
    r"|IT\s+IS\s+(?:HEREBY\s+)?RECOMMENDED|RECOMMENDED\s+that\b)",
    re.IGNORECASE,
)
# Boilerplate that marks the END of the operative disposition (appeal-rights
# notice). Remedy keywords after this point are never an award.
_RE_DISPOSITION_END = re.compile(
    r"NOTICE\s+OF\s+(?:APPEAL|REVIEW)|SO\s+ORDERED|CERTIFICATE\s+OF\s+SERVICE",
    re.IGNORECASE,
)
_RE_AWARD_VERB = re.compile(
    r"\b(?:ORDERED|RECOMMENDED|AWARD(?:ED|S)?|GRANTED|SHALL\s+(?:PAY|RECEIVE|BE\s+"
    r"(?:PAID|REINSTATED))|ENTITLED\s+TO|PAY\s+TO\s+THE\s+COMPLAINANT|"
    r"IS\s+(?:HEREBY\s+)?AWARDED|RECEIVE)\b",
    re.IGNORECASE,
)


def extract_disposition_block(text: str) -> str | None:
    """Return the operative ORDER/RECOMMENDED-ORDER disposition block.

    The disposition is the final ORDER section, ending at the appeal-rights
    notice. Returns None if no disposition heading is found. We take the LAST
    disposition heading (the body's substantive 'ORDER' / 'RECOMMENDED that'
    block), not an early procedural-history 'ORDER' reference.
    """
    # Find all disposition-head anchors; the operative one is the last that has
    # real content before the appeal-rights boilerplate.
    heads = list(_RE_DISPOSITION_HEAD.finditer(text))
    if not heads:
        return None
    for m in reversed(heads):
        start = m.start()
        end_m = _RE_DISPOSITION_END.search(text, m.end())
        end = end_m.start() if end_m else min(len(text), m.end() + 2500)
        block = text[start:end]
        # A real disposition block is more than just the heading word.
        if len(block.strip()) > 40:
            return block
    return None


def classify_outcome(decision_type: str | None, body: str) -> str:
    """Best-effort coarse outcome label from the decision heading.

    Returns 'unknown' only when no signal matches; that's not a default value
    masking absence, it's the explicit "we couldn't classify" code.
    """
    s = (decision_type or "").upper()
    if "SETTLEMENT" in s:
        return "settled"
    if "WITHDRAWAL" in s:
        return "withdrawn"
    if ("SUMMARY DECISION" in s or "SUMMARY JUDGMENT" in s or
            "SUMMARY DISPOSITION" in s) and \
            ("RESPONDENT" in s or "GRANTING" in s):
        # The operative outcome turns on the verb attached to the MOVING PARTY.
        # The old logic stamped summary_decision_for_respondent whenever the
        # heading merely contained GRANTING or RESPONDENT, mislabeling cases
        # where the respondent's MSD was DENIED (respondent LOST, case proceeds)
        # and cases granted-in-part. We disambiguate from the heading verbs:
        #   - "GRANTING ... IN PART ... DENYING ... IN PART" -> partial
        #   - heading GRANTS respondent's MSD (or summary decision FOR respondent
        #     / DISMISSING the complaint) -> respondent win
        #   - heading only DENIES the respondent's MSD (no grant of it) -> denied
        # NB: a trailing DENYING of a COLLATERAL motion (attorney's fees, the
        # complainant's own motion, "as moot") does NOT make it a respondent loss.
        if "IN PART" in s and "GRANTING" in s and "DENYING" in s:
            return "summary_decision_partial"
        # Respondent's MSD denied but its Motion TO DISMISS granted -> case is
        # dismissed (respondent still prevails, via dismissal not summary dec.).
        if "GRANTING RESPONDENT" in s and "MOTION TO DISMISS" in s:
            return "dismissed"
        # A "DENYING RESPONDENT'S ... FEES/COSTS/REQUEST" clause is collateral,
        # not a denial of the dispositive MSD; if the complaint is otherwise
        # dismissed/granted-for-respondent the case is still a respondent win.
        denies_only_collateral = (
            "DENYING RESPONDENT" in s
            and ("FEE" in s or "COST" in s or "REQUEST FOR" in s)
            and ("DISMISS" in s or "GRANTING" in s
                 or "SUMMARY DECISION AND" in s)
        )
        grants_resp = (
            "GRANTING RESPONDENT" in s
            or "GRANTING SUMMARY DECISION FOR RESPONDENT" in s
            or "SUMMARY DECISION FOR RESPONDENT" in s
            or ("GRANTING SUMMARY DECISION" in s and "DENYING RESPONDENT" not in s)
            or "GRANTING SUMMARY JUDGMENT" in s
            or "GRANTING RESPONDENTS" in s
            or denies_only_collateral
        )
        denies_resp_msd = (
            "DENYING RESPONDENT" in s
            and "GRANTING RESPONDENT" not in s
            and not denies_only_collateral
        )
        if grants_resp and not denies_resp_msd:
            return "summary_decision_for_respondent"
        if denies_resp_msd:
            # Respondent's motion for summary decision DENIED -> case survives;
            # this is NOT a respondent win. (A co-granted Motion TO DISMISS is
            # handled by the DISMISS branch below if the heading carries it.)
            if "GRANTING RESPONDENT" in s and "DISMISS" in s:
                return "dismissed"
            return "summary_decision_denied"
        # Fallback: heading has GRANTING/RESPONDENT but verb-on-mover unclear.
        return "summary_decision_for_respondent"
    if "DISMISS" in s or "CANCELLING" in s:
        return "dismissed"
    if "ON REMAND" in s:
        return "decision_and_order"
    if "REMAND" in s:
        return "remanded"
    if s.startswith("DECISION AND ORDER") or s.startswith("RECOMMENDED DECISION"):
        return "decision_and_order"
    body_u = body.upper()
    if "DISMISSED WITH PREJUDICE" in body_u:
        return "dismissed"
    return "unknown"


def parse_decision_date(text: str) -> tuple[str | None, str | None]:
    """Return (raw_string, ISO-8601 date) or (None, None)."""
    m = _RE_ISSUE_DATE.search(text)
    if m:
        raw = m.group(1)
        try:
            d = datetime.strptime(raw.strip(), "%d %B %Y")
            return raw, d.strftime("%Y-%m-%d")
        except ValueError:
            pass
    m = _RE_ISSUE_DATE_ALT.search(text)
    if m:
        raw = m.group(1).rstrip(".").replace(".", "")
        try:
            d = datetime.strptime(raw.strip(), "%B %d, %Y")
            return raw, d.strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None, None


def parse_case_number(text: str) -> str | None:
    m = _RE_CASE_NO.search(text)
    if not m:
        return None
    raw = re.sub(r"[\s_]+", "-", m.group(1).strip())
    m2 = re.match(r"(\d{4})-([A-Z]{3,4})-(\d{1,5})", raw)
    if m2:
        return f"{m2.group(1)}-{m2.group(2)}-{int(m2.group(3)):05d}"
    return raw


def parse_osha_case_number(text: str) -> str | None:
    m = _RE_OSHA_NO.search(text)
    return m.group(1) if m else None


def parse_decision_type(text: str) -> str | None:
    """Extract the decision-type heading.

    Search restricted to the first 4000 chars (cover page); the heading is
    always the ALL-CAPS phrase between the parties block and the body.
    """
    head = text[:4000]
    for prefix in _DECISION_TYPE_PREFIXES:
        pattern = re.compile(
            r"\b(" + re.escape(prefix) + r"[\sA-Z'’\-,\.&]{0,300})",
            re.MULTILINE,
        )
        m = pattern.search(head)
        if m:
            heading = re.sub(r"\s+", " ", m.group(1).strip())
            # Trim trailing lowercase contamination (body para's first letter).
            heading = re.sub(r"\b([a-z]).*$", "", heading).strip(" -,")
            heading = re.sub(r"\s+[A-Z]$", "", heading).strip()
            return heading
    return None


def parse_judge(text: str) -> str | None:
    """Find the signature-block judge name.

    Searches the last ``_JUDGE_SIG_TAIL_CHARS`` of the document — signatures
    are always near the end and bounding the search prevents the regex from
    backtracking through the entire body. Walks matches in REVERSE so the
    real signature (which appears BEFORE the "NOTICE OF APPEAL" boilerplate
    that also mentions "Chief Administrative Law Judge") wins.
    """
    tail = text[-_JUDGE_SIG_TAIL_CHARS:] if len(text) > _JUDGE_SIG_TAIL_CHARS else text
    matches = list(_RE_JUDGE_SIG_UPPER.finditer(tail))
    if not matches:
        matches = list(_RE_JUDGE_SIG_MIXED.finditer(tail))
    if not matches:
        return None
    for m in reversed(matches):
        name = re.sub(r"\s+", " ", m.group(1).strip())
        tokens = name.split()
        # 2-4 tokens filters out artifacts like "FREEDOM OF INFORMATION ACT"
        # and single-word matches.
        if not (2 <= len(tokens) <= 4):
            continue
        if name.upper() in _JUDGE_SIG_BOILERPLATE:
            continue
        return name
    return None


def parse_complainant(text: str) -> str | None:
    m = _RE_COMPLAINANT.search(text)
    if m:
        return re.sub(r"\s+", " ", m.group(1).strip(" ,")).title()
    return None


def parse_respondent(text: str) -> str | None:
    m = _RE_RESPONDENT.search(text)
    if m:
        cleaned = re.sub(r"\s+", " ", m.group(1).strip(" ,"))
        return cleaned.title()
    return None


def parse_statutes_cited(text: str) -> list[str]:
    return [s for s, pat in _STATUTE_PATTERNS.items() if pat.search(text)]


def parse_remedies(text: str, outcome: str | None = None) -> list[str]:
    """Remedies ORDERED/AWARDED to the complainant in THIS decision.

    Construct: remedies_json means 'remedy ordered to the complainant here', NOT
    'a remedy keyword appears anywhere in the text'. The previous context-blind
    scan over the full body produced 456 false positives — remedy words lifted
    from procedural-history recitations (e.g. "The ALJ recommended reinstatement
    ... the Board affirmed" in a respondent-win order) and legal-standard
    boilerplate ("front pay is the disfavored alternative"; "back pay as well as
    penalties" discussing an unrelated statute).

    Two gates:
      1. If the outcome is non-prevailing (dismissed/settled/withdrawn/
         summary_decision_for_respondent), the complainant won no remedy here ->
         return []. Settlements do not state a court-ordered remedy; an appellate
         affirmance/reversal recites the ALJ's remedy, it does not order one.
      2. Otherwise, scan ONLY the operative disposition block, and require an
         award verb in the same clause/sentence window as the remedy keyword.
    """
    if outcome in _NON_PREVAILING_OUTCOMES:
        return []

    block = extract_disposition_block(text)
    if not block:
        return []

    found: list[str] = []
    for name, pat in _RE_REMEDY.items():
        ordered = False
        for rm in pat.finditer(block):
            # Window around the remedy mention: an award verb must govern it.
            lo = max(0, rm.start() - 160)
            hi = min(len(block), rm.end() + 60)
            if _RE_AWARD_VERB.search(block[lo:hi]):
                ordered = True
                break
        if ordered:
            found.append(name)
    return found


def parse_arb_review_signal(text: str) -> bool:
    return bool(_RE_ARB_REVIEW_NOTICE.search(text))


def detect_tribunal(text: str) -> str:
    """Return 'ALJ' / 'ARB' / 'UNKNOWN' from the first ~800 chars."""
    head = text[:800]
    if _RE_TRIBUNAL_ARB.search(head):
        return "ARB"
    if _RE_TRIBUNAL_ALJ_HEADER.search(head):
        return "ALJ"
    return "UNKNOWN"


def parse_arb_date(text: str) -> tuple[str | None, str | None]:
    """ARB cover-page uses 'DATE: <Month DD, YYYY>'."""
    m = _RE_ARB_DATE.search(text)
    if m:
        raw = m.group(1).rstrip(".").replace(".", "")
        try:
            d = datetime.strptime(raw.strip(), "%B %d, %Y")
            return raw, d.strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None, None


def parse_arb_case_number(text: str) -> str | None:
    """Normalise ARB cover-page case number to YYYY-ARB-NNNNN."""
    m = _RE_ARB_CASE_NO.search(text)
    if not m:
        return None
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


def parse_arb_appealed_from(text: str) -> str | None:
    m = _RE_ARB_ALJ_NO.search(text)
    if not m:
        return None
    raw = re.sub(r"[\s_]+", "-", m.group(1).strip())
    m2 = re.match(r"(\d{4})-([A-Z]{3,4})-(\d{1,5})", raw)
    if m2:
        return f"{m2.group(1)}-{m2.group(2)}-{int(m2.group(3)):05d}"
    return raw


def parse_arb_panel(text: str) -> list[str]:
    """ARB panel: 2-3 judge surnames from the 'Before ...' block."""
    panel: list[str] = []
    seen: set[str] = set()
    # Cover-page slice: 2000 chars comfortably covers the longest observed
    # cover page (~1500 chars).
    head = text[:2000]
    for m in _RE_ARB_PANEL_NAME.finditer(head):
        name = m.group(1).strip()
        if name in seen:
            continue
        seen.add(name)
        panel.append(name)
    return panel


def classify_arb_outcome(decision_type: str | None, body: str) -> str:
    s = (decision_type or "").upper()
    body_u = body.upper()

    if "SETTLEMENT" in s:
        return "settled"
    if "REMAND" in s:
        return "remanded"
    if ("DISMISS" in s and "APPEAL" in s) or "FINAL DECISION AND DISMISSAL" in s:
        return "dismissed"
    if s.startswith("DECISION AND ORDER"):
        if "WE AFFIRM" in body_u or "WE HEREBY AFFIRM" in body_u:
            return "affirmed"
        if "WE REVERSE" in body_u or "WE HEREBY REVERSE" in body_u:
            return "reversed"
        if "WE VACATE" in body_u or "WE HEREBY VACATE" in body_u:
            return "vacated"
        return "decision_and_order"
    if "DISMISS" in s:
        return "dismissed"
    if "VACATE" in s:
        return "vacated"
    if "AFFIRM" in s:
        return "affirmed"
    if "REVERSE" in s:
        return "reversed"
    return "unknown"


# ----- Fallback decision-date recovery (for FY backfill) -----------------
# When the in-body Issue/DATE line fails to parse, the decision date is still
# recoverable from the caselist or the PDF filename. These three sources, in
# priority order, recover FY for ~98 of the 228 rows the body-only parse left
# NULL; the remainder (~130) carry no date token anywhere and stay NULL HONESTLY.
_MONTH_MAP = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "SEPT": 9, "OCT": 10, "NOV": 11, "DEC": 12,
    "JANUARY": 1, "FEBRUARY": 2, "MARCH": 3, "APRIL": 4, "JUNE": 6,
    "JULY": 7, "AUGUST": 8, "SEPTEMBER": 9, "OCTOBER": 10,
    "NOVEMBER": 11, "DECEMBER": 12,
}
# Caselist parenthetical date: "(ARB Sept. 29, 2006)" / "(ALJ Dec. 29, 2016)".
_RE_CASELIST_PAREN_DATE = re.compile(
    r"\((?:ARB|ALJ)\s+([A-Za-z]+)\.?\s+(\d{1,2}),\s+(\d{4})\)",
    re.IGNORECASE,
)
# Filename date token: "(SEP_07_2017)".
_RE_FILENAME_DATE = re.compile(
    r"\((JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)_(\d{1,2})_(\d{4})\)",
    re.IGNORECASE,
)
# Bare "Mon. DD, YYYY" (the value stored in the ALJ caselist date field).
_RE_BARE_DATE = re.compile(r"([A-Za-z]+)\.?\s+(\d{1,2}),\s+(\d{4})")


def _iso_from_mdy(month_tok: str, day: str, year: str) -> str | None:
    mm = _MONTH_MAP.get(month_tok.rstrip(".").upper())
    if not mm:
        return None
    try:
        d = datetime(int(year), mm, int(day))
    except ValueError:
        return None
    return d.strftime("%Y-%m-%d")


def recover_decision_date(
    decision_type_caselist: str | None,
    url_or_path: str | None,
    caselist_date_field: str | None,
) -> tuple[str | None, str | None]:
    """Recover an ISO decision date from non-body sources.

    Returns (iso_date, source) where source is one of
    'caselist_paren' / 'filename_token' / 'caselist_date_field', or (None, None).
    Priority order reflects reliability: the caselist parenthetical and the
    filename token both encode the DECISION-issuance date directly.
    """
    if decision_type_caselist:
        m = _RE_CASELIST_PAREN_DATE.search(decision_type_caselist)
        if m:
            iso = _iso_from_mdy(m.group(1), m.group(2), m.group(3))
            if iso:
                return iso, "caselist_paren"
    if url_or_path:
        m = _RE_FILENAME_DATE.search(url_or_path)
        if m:
            iso = _iso_from_mdy(m.group(1), m.group(2), m.group(3))
            if iso:
                return iso, "filename_token"
    if caselist_date_field:
        m = _RE_BARE_DATE.search(caselist_date_field)
        if m:
            iso = _iso_from_mdy(m.group(1), m.group(2), m.group(3))
            if iso:
                return iso, "caselist_date_field"
    return None, None


def fiscal_year_from_iso(iso_date: str | None) -> int | None:
    """OSHA / federal FY runs Oct 1 - Sept 30."""
    if not iso_date:
        return None
    try:
        d = datetime.fromisoformat(iso_date)
    except ValueError:
        return None
    return d.year + 1 if d.month >= 10 else d.year


@dataclass
class OALJDecision:
    pdf_path: str
    pdf_url: str
    statute: str | None
    case_number: str | None
    osha_case_number: str | None
    appealed_from_case_number: str | None
    complainant: str | None
    respondent: str | None
    judge_name: str | None
    arb_panel_csv: str | None
    decision_date_raw: str | None
    decision_date_iso: str | None
    # Provenance of decision_date_iso/fiscal_year: 'decision_body' (in-PDF Issue
    # Date / DATE line), 'caselist_paren', 'filename_token', 'caselist_date_field',
    # or None when no date was recoverable from any source.
    date_source: str | None
    fiscal_year: int | None
    decision_type: str | None
    outcome: str
    statutes_cited: list[str]
    remedies: list[str]
    arb_review_signal: bool
    page_count: int
    char_count: int
    redaction_count: int
    raw_text_preview: str
    source_caselist_url: str
    decision_tribunal: str
    needs_review: bool
    extraction_method: str
    docket_caselist: str | None
    party_caption_caselist: str | None
    decision_type_caselist: str | None
    judge_caselist: str | None
    # Renamed from alj_filing_date_caselist: this is the ALJ DECISION-ISSUANCE
    # date displayed on the caselist (the "(ALJ Mon DD, YYYY)" parenthetical),
    # NOT a complaint-filing date — it equals decision_date_iso in 96.8% of rows.
    # No complaint-filing date exists anywhere in the OALJ corpus, so
    # complaint-to-decision latency is NOT derivable. For ARB caselist entries
    # this field upstream carries the appealed-from ALJ docket, not a date.
    caselist_decision_date: str | None


def parse_decision(
    extraction: dict[str, Any],
    caselist_entry: dict[str, Any] | None = None,
) -> OALJDecision:
    """Parse one decision PDF (ALJ or ARB) into a structured row."""
    text = extraction["raw_text"]
    pdf_path = extraction["pdf_path"]
    page_count = extraction.get("page_count", 0)
    extraction_method = extraction.get("extraction_method", "text")

    if caselist_entry and caselist_entry.get("decision_tribunal"):
        tribunal = caselist_entry["decision_tribunal"]
    else:
        tribunal = detect_tribunal(text)

    pdf_url = (caselist_entry or {}).get("pdf_url", "")

    decision_type = parse_decision_type(text)
    complainant = parse_complainant(text)
    respondent = parse_respondent(text)
    statutes = parse_statutes_cited(text)
    arb_signal = parse_arb_review_signal(text)

    # Authoritative docket from the filename/URL; in-body caption is a cross-check
    # only (the body regex can capture a cited precedent — see parse_filename_docket).
    filename_docket = parse_filename_docket(pdf_url, pdf_path)

    if tribunal == "ARB":
        decision_date_raw, decision_date_iso = parse_arb_date(text)
        case_no = parse_arb_case_number(text)
        appealed_from = parse_arb_appealed_from(text)
        judge = None
        panel_list = parse_arb_panel(text)
        arb_panel_csv = ", ".join(panel_list) if panel_list else None
        osha_no = None
        outcome = classify_arb_outcome(decision_type, text)
    else:
        decision_date_raw, decision_date_iso = parse_decision_date(text)
        case_no = parse_case_number(text)
        osha_no = parse_osha_case_number(text)
        appealed_from = None
        # ALJ decisions issued post-remand carry an ARB number on the cover;
        # capture for provenance even though the PDF body is ALJ.
        m = _RE_ARB_CASE_NO.search(text[:1500])
        if m and tribunal == "ALJ":
            appealed_from_raw_year, appealed_from_raw_num = m.group(1), m.group(2)
            if len(appealed_from_raw_year) == 2:
                yr_i = int(appealed_from_raw_year)
                year = (1900 + yr_i) if yr_i >= 96 else (2000 + yr_i)
            else:
                year = int(appealed_from_raw_year)
            n_match = re.match(r"^(\d+)([A-Z]?)$", appealed_from_raw_num)
            if n_match:
                num = int(n_match.group(1))
                suffix = n_match.group(2)
                appealed_from = f"{year}-ARB-{num:05d}{suffix}"
        judge = parse_judge(text)
        arb_panel_csv = None
        outcome = classify_outcome(decision_type, text)

    # Remedies are derived AFTER outcome so the non-prevailing gate applies:
    # a remedy is only recorded when ORDERED to the complainant in this
    # decision's disposition block (see parse_remedies).
    remedies = parse_remedies(text, outcome)

    # Prefer the authoritative filename docket as case_number; the body-regex
    # value (case_no) is retained only when the filename carries no token.
    if filename_docket:
        case_no = filename_docket

    # FY priority chain: in-body decision date (most authoritative) ->
    # caselist (ARB/ALJ Mon DD, YYYY) date -> (MON_DD_YYYY) filename token ->
    # the date-shaped alj caselist field. date_source records provenance so a
    # downstream NULL is an honest data-absence, not a single-source miss.
    date_source = "decision_body" if decision_date_iso else None
    if decision_date_iso is None:
        dtc = (caselist_entry or {}).get("decision_type_caselist")
        recovered, rsrc = recover_decision_date(
            dtc,
            pdf_url or pdf_path,
            (caselist_entry or {}).get("alj_filing_date_caselist"),
        )
        if recovered:
            decision_date_iso = recovered
            date_source = rsrc

    fy = fiscal_year_from_iso(decision_date_iso)

    # Statute attribution: prefer caselist (authoritative for cross-listed
    # cases). Fall back to first body match; None if neither found.
    if caselist_entry and caselist_entry.get("statute"):
        statute = caselist_entry["statute"]
    elif statutes:
        statute = statutes[0]
    else:
        statute = None

    redaction_signals = extraction.get("redaction_signals", {}) or {}
    redaction_count = sum(redaction_signals.values())

    # needs_review combines: required-field gaps + OCR fallback failures.
    if tribunal == "ARB":
        needs_review = not (case_no and decision_date_iso)
    else:
        needs_review = not (case_no and decision_date_iso and judge)
    if extraction_method == "text+ocr_failed":
        needs_review = True

    return OALJDecision(
        pdf_path=pdf_path,
        pdf_url=(caselist_entry or {}).get("pdf_url", ""),
        statute=statute,
        case_number=case_no,
        osha_case_number=osha_no,
        appealed_from_case_number=appealed_from,
        complainant=complainant,
        respondent=respondent,
        judge_name=judge,
        arb_panel_csv=arb_panel_csv,
        decision_date_raw=decision_date_raw,
        decision_date_iso=decision_date_iso,
        date_source=date_source,
        fiscal_year=fy,
        decision_type=decision_type,
        outcome=outcome,
        statutes_cited=statutes,
        remedies=remedies,
        arb_review_signal=arb_signal,
        page_count=page_count,
        char_count=extraction.get("char_count", len(text)),
        redaction_count=redaction_count,
        raw_text_preview=text[:1000],
        source_caselist_url=(caselist_entry or {}).get("caselist_url", ""),
        decision_tribunal=tribunal,
        needs_review=needs_review,
        extraction_method=extraction_method,
        docket_caselist=(caselist_entry or {}).get("docket_normalised"),
        party_caption_caselist=(caselist_entry or {}).get("party_caption"),
        decision_type_caselist=(caselist_entry or {}).get("decision_type_caselist"),
        judge_caselist=(caselist_entry or {}).get("judge_surname_caselist"),
        caselist_decision_date=(caselist_entry or {}).get("alj_filing_date_caselist"),
    )


def to_jsonable(d: OALJDecision) -> dict[str, Any]:
    return asdict(d)


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path as _Path

    from pipeline.logging_config import setup_logging
    from .oalj_extract import extract_text

    setup_logging()
    p = argparse.ArgumentParser()
    p.add_argument("pdf_path", type=_Path)
    args = p.parse_args()

    ext = asdict(extract_text(args.pdf_path))
    decision = parse_decision(ext, caselist_entry=None)
    print(json.dumps(to_jsonable(decision), indent=2, default=str))
