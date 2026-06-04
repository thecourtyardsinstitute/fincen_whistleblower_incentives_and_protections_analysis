"""CFTC parse stage.

Splits multi-claimant CFTC orders into per-claimant rows in the same shape
as SEC. Three claimant-shape regimes appear in the corpus:

  * **Single-claimant** (Class A modern post-2018, Class D legacy WB-APP):
    one claimant section spanning the entire PDF -> emit one row with
    `claimant_label = 'Claimant'`.

  * **Modern multi-claimant** (Class B + Class C single 165.7(h) when the
    PDF lists N claimants in the caption "(“Claimant N”)"): N
    claimant rows. Modern CFTC orders apply one outcome to all listed
    claimants; the per-claimant section text is interwoven rather than
    cleanly partitioned, so we emit one row per claimant with the
    document-level award fields. The 50% style "joint" language that fools
    SEC's split is absent in CFTC -- CFTC orders use "an equal award
    percentage for each" language without restating a raw 50% number.

  * **Class C 165.7(e)(2) aggregate** (the 2021-05-05 23-claimant PDF and
    siblings): each claimant gets its own "FINAL ORDER - THIS PROPOSED
    FINAL DISPOSITION ..." section. We split on that marker; each section
    is its own claimant row.

Per-field semantics:
  - determination_number: filename-first regex, text fallback for legacy
    WB-APP_YYYY-MM-DD-NN forms. ORDER-level (one per PDF), not per-claimant.
  - outcome: from JSON `results` (canonical, one source of truth). For
    'Granted; Denied' mixed PDFs we attempt per-claimant outcome from
    text language; absent a clean signal the claimant row gets the
    order-level mixed label.
  - award_pct_low/high: regex on line-normalized text. Modern CFTC docs
    almost always redact this, so most rows have NULL with
    award_pct_redacted=1.
  - factor_*: 'cited' if the corresponding 17 CFR 165.9 subsection is
    cited anywhere in the claimant's section text.
  - panel_members: extracted structurally from the signature block (no
    hard-coded name allowlist). ORDER-level.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from pipeline.logging_config import get_logger

log = get_logger(__name__)


# ============================================================
# Dataclasses
# ============================================================

@dataclass
class ParsedClaimant:
    claimant_label: str                # 'Claimant', 'Claimant 1', 'Applicant 1', ...
    claimant_number: int | None        # None for unnumbered single-claimant rows

    outcome: str | None = None         # 'awarded' | 'denied' | 'mixed' | None
    award_pct_low: float | None = None
    award_pct_high: float | None = None
    award_pct_redacted: int = 0
    award_dollar: float | None = None
    award_dollar_redacted: int = 0

    denial_reason: str | None = None

    factor_significance: str | None = None      # 'cited' or None
    factor_assistance: str | None = None
    factor_law_enforcement: str | None = None
    factor_culpability: str | None = None

    raw_section_start_char: int | None = None
    raw_section_end_char: int | None = None


@dataclass
class ParsedOrder:
    determination_number: str | None = None
    total_claimant_count_in_doc: int = 0

    sanctions_collected: float | None = None
    sanctions_redacted: int = 0
    covered_action_reference: str | None = None
    panel_members_csv: str | None = None

    claimants: list[ParsedClaimant] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Determination number
# ---------------------------------------------------------------------------

# Modern form: 24-WB-09, 16-WB-12, 26-WB-04
_DET_NUM_MODERN_RE = re.compile(r"(\d{2}-WB-\d{1,3})", re.IGNORECASE)
# Alternative modern form: WB-25-08 (outlier filename pattern observed in 2025 batch)
_DET_NUM_MODERN_ALT_RE = re.compile(r"WB-(\d{2})-(\d{1,3})(?![-\d])", re.IGNORECASE)
# Legacy form: WB-APP-2013-02-15-01 / WB-APP_2012-04-04-01
_DET_NUM_LEGACY_RE = re.compile(
    r"WB[-_\s]APP[-_\s](\d{4}[-_]\d{2}[-_]\d{2}[-_]\d{2})",
    re.IGNORECASE,
)

# Class C boilerplate stems - known to NOT have a det_num.
_CLASS_C_STEM_PREFIXES = (
    "Final Order",
    "Final Orders",
    "12-31-18 Order",
    "Order 2023",
    "FINAL ORDER",
)


def _normalize_text(text: str) -> str:
    """Collapse newlines + multiple whitespace to single space."""
    return re.sub(r"\s+", " ", text)


def parse_determination_number(source_id: str, raw_text: str) -> str | None:
    """Filename-first; text fallback only for legacy WB-APP_*."""
    if any(source_id.startswith(p) for p in _CLASS_C_STEM_PREFIXES):
        m = _DET_NUM_MODERN_RE.search(raw_text)
        return m.group(1).upper() if m else None

    m = _DET_NUM_MODERN_RE.search(source_id)
    if m:
        return m.group(1).upper()

    m = _DET_NUM_MODERN_ALT_RE.search(source_id)
    if m:
        return f"{m.group(1)}-WB-{int(m.group(2)):02d}"

    m = _DET_NUM_LEGACY_RE.search(source_id)
    if m:
        norm = re.sub(r"_", "-", m.group(1))
        return f"WB-APP-{norm}"

    flat = _normalize_text(raw_text)
    m = _DET_NUM_MODERN_RE.search(flat)
    if m:
        return m.group(1).upper()

    m = _DET_NUM_LEGACY_RE.search(flat)
    if m:
        norm = re.sub(r"[_\s]", "-", m.group(1))
        return f"WB-APP-{norm}"

    return None


# ---------------------------------------------------------------------------
# Claimant counting + section splitting
# ---------------------------------------------------------------------------

# Caption-style enumeration. Modern CFTC orders list every claimant in the
# caption: "(“Claimant N”)". This is the ground-truth count of distinct
# claimants in the PDF. The negative lookbehind keeps us from matching mid-word
# (e.g. "the Claimant1" or "Claimant's").
# Accepts both "Claimant 4" and the hash form "Claimant #4" -- the latter
# appears in the operative ORDER of 18-WB-01 ("ORDERED that Claimant #4 shall
# receive ... Claimant #2's and Claimant #3's ... claims be ... denied"), which
# the no-hash form collapsed into a single generic Claimant row. The optional
# "#" + flexible whitespace lets the splitter expand those rosters.
_CLAIMANT_N_RE = re.compile(
    r"(?<![A-Za-z])(?:Claimant|Applicant)\s*#?\s*(\d{1,2})(?![A-Za-z0-9])",
    re.IGNORECASE,
)

# Class C 165.7(e)(2) section divider: "FINAL ORDER – THIS ..." with a Unicode
# en-dash in modern PDFs and a hyphen in older ones. The 23-claimant
# 2021-05-05 PDF uses U+2013 (en-dash) but we accept any dash variant.
_FINAL_ORDER_SECTION_RE = re.compile(
    r"FINAL ORDER\s*[-–—]\s*THIS",
    re.IGNORECASE,
)


def parse_claimant_count(source_id: str, raw_text: str) -> int | None:
    """Return the count of distinct claimants in the PDF, or 1 for unnumbered.

    For Class C 165.7(e)(2) aggregates we count FINAL ORDER section markers;
    for the rest we count distinct `Claimant N` / `Applicant N` enumeration.
    """
    flat = _normalize_text(raw_text)

    sid_norm = source_id.replace(" ", "").lower()
    body_norm = raw_text.replace(" ", "")
    if "165.7(e)(2)" in sid_norm or "165.7(e)(2)" in body_norm:
        n_sections = len(_FINAL_ORDER_SECTION_RE.findall(raw_text))
        if n_sections >= 2:
            return n_sections

    nums = {int(m.group(1)) for m in _CLAIMANT_N_RE.finditer(flat)}
    if nums:
        return max(nums)

    if re.search(r"(?<![A-Za-z])Claimant(?![A-Za-z0-9])", flat):
        return 1
    if re.search(r"(?<![A-Za-z])Applicant(?![A-Za-z0-9])", flat):
        return 1

    return None


def _detect_class_c_aggregate(source_id: str, raw_text: str) -> bool:
    """Class C 165.7(e)(2) aggregate detection (>=2 FINAL ORDER sections)."""
    sid_norm = source_id.replace(" ", "").lower()
    body_norm = raw_text.replace(" ", "")
    if "165.7(e)(2)" in sid_norm or "165.7(e)(2)" in body_norm:
        return len(_FINAL_ORDER_SECTION_RE.findall(raw_text)) >= 2
    return False


def split_class_c_aggregate_sections(raw_text: str) -> list[tuple[int, int, str]]:
    """Split a 165.7(e)(2) aggregate PDF on FINAL ORDER section markers.

    Returns list of (start_char, end_char, section_text) for each claimant
    section. The leading whitespace/header before the first marker is
    discarded -- it's the PDF cover boilerplate, not a claimant section.
    """
    starts = [m.start() for m in _FINAL_ORDER_SECTION_RE.finditer(raw_text)]
    if not starts:
        return []
    sections: list[tuple[int, int, str]] = []
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(raw_text)
        sections.append((start, end, raw_text[start:end]))
    return sections


def parse_claimant_labels(raw_text: str) -> list[str]:
    """Return the list of distinct claimant labels in caption order.

    Resolves "Claimant N" vs "Applicant N" by picking whichever vocabulary
    is dominant in the caption-style enumeration. If both appear with
    distinct numbering (rare; not observed in the 148-doc corpus) we
    pessimistically take the union.
    """
    flat = _normalize_text(raw_text)
    seen_claimant: list[int] = []
    seen_applicant: list[int] = []
    for m in _CLAIMANT_N_RE.finditer(flat):
        word = m.group(0).split()[0].lower()
        # word is 'claimant' or 'applicant' regardless of case in the source
        n = int(m.group(1))
        if "applicant" in word.lower():
            if n not in seen_applicant:
                seen_applicant.append(n)
        else:
            if n not in seen_claimant:
                seen_claimant.append(n)

    if seen_applicant and not seen_claimant:
        return [f"Applicant {n}" for n in sorted(seen_applicant)]
    if seen_claimant and not seen_applicant:
        return [f"Claimant {n}" for n in sorted(seen_claimant)]
    if seen_claimant and seen_applicant:
        # Mixed vocabulary -- preserve both; deduped by label string.
        labels = [f"Claimant {n}" for n in sorted(seen_claimant)]
        labels += [f"Applicant {n}" for n in sorted(seen_applicant)]
        return labels
    return []


# ---------------------------------------------------------------------------
# Award percentage / dollars (with redaction flags)
# ---------------------------------------------------------------------------

# Negative lookbehind `(?<![A-Za-z])` ensures the digit isn't part of a word
# (e.g. "Section 10" -> we don't capture "10" here).
_AWARD_PCT_DIGIT_RE = re.compile(
    r"(?<![A-Za-z])(\d{1,2})\s*(?:%|percent)\s+of\s+(?:the\s+)?(?:total\s+)?(?:monetary\s+)?sanctions",
    re.IGNORECASE,
)
# Statutory-boilerplate award-% signals. These are the CEA/165 eligibility
# *ceiling/floor* recitations, NOT a per-claimant award. The "between 10
# percent and 30 percent" + "statutory limit ... of 30%" forms were stamping a
# false 30% onto every claimant row (incl. denied claimants) in orders like
# No. 22-WB-04 / No. 20-WB-07 (14/14 populated award_pct were this
# boilerplate). We suppress them so award_pct stays NULL (CFTC per-claimant
# award% is by-design redacted) rather than capturing the statutory 30% ceiling.
_STATUTORY_BOILERPLATE_RE = re.compile(
    r"less than\s*\d{1,2}\s*(?:%|percent)"
    r"|more than\s*\d{1,2}\s*(?:%|percent)"
    # "between [10] percent and 30 percent". The first numeral is OCR-tolerant
    # (\S{1,3}) because real scans render "10" as "!0" / "l0" (No. 22-WB-04).
    r"|between\s*\S{1,3}\s*(?:%|percent)?\s*and\s*\d{1,2}\s*(?:%|percent)"
    # "10 to 30 percent range/share" eligibility band (No. 20-WB-07).
    r"|\d{1,2}\s*(?:%|percent)?\s*(?:to|through|-)\s*\d{1,2}\s*(?:%|percent)?\s*(?:range|share)"
    r"|(?:statutory\s+)?limit\b[^.]{0,40}\d{1,2}\s*(?:%|percent)"
    r"|\d{1,2}\s*(?:%|percent)\s+(?:of\s+(?:the\s+)?(?:total\s+)?(?:monetary\s+)?sanctions\s+)?(?:is\s+the\s+)?(?:statutory\s+)?(?:limit|maximum|cap)",
    re.IGNORECASE,
)
_AWARD_PCT_RANGE_RE = re.compile(
    r"(\d{1,2})\s*(?:%|percent)?\s*(?:to|through|-)\s*(\d{1,2})\s*(?:%|percent)\s+of\s+(?:the\s+)?(?:monetary\s+)?sanctions",
    re.IGNORECASE,
)

# Redaction signals (any of these near "monetary sanctions" -> redacted).
# Patterns derived from a 12-PDF calibration sample; OCR-garbled forms
# documented inline.
_AWARD_PCT_REDACTED_PATTERNS = [
    re.compile(r"award\s+amount\s+should\s+be\s+(?:%|percent)?\s*of\s+(?:the\s+)?(?:total\s+)?(?:monetary\s+)?(?:sanctions|amount)", re.IGNORECASE),
    re.compile(r"(?:Claimants?|Applicants?|Whistleblowers?)\s+(?:shall|should|will)\s+receive\s+of\s+the\s+(?:total\s+)?(?:monetary\s+)?sanctions", re.IGNORECASE),
    re.compile(r"(?:Claimants?|Applicants?|Whistleblowers?)\s+shall\s+receive\s+an\s+award\s+of\s+of\s+the", re.IGNORECASE),
    re.compile(r"aggregate.{0,40}award\s+is\s+appropriate", re.IGNORECASE),
    re.compile(r"AWARD\s+PERCENTAGE", re.IGNORECASE),
    re.compile(r"award\s+of\s+(?:Redacted|\[Redacted\])\s*(?:%|percent)?\s*of", re.IGNORECASE),
    re.compile(r"%\s*of\s+the\s+monetary\s+sanctions\s+collected", re.IGNORECASE),
    re.compile(r"in\s+the\s+amount\s+of\s+%\s+of", re.IGNORECASE),
    # OCR-garbled Redacted-token immediately followed by '%' near 'monetary sanctions'
    # e.g. "R5i % of the monetary sanctions" -> "Redacted % of ..."
    # Token shape calibrated from observed easyocr outputs on the 12-PDF calibration sample.
    re.compile(
        r"(?:R[a-z0-9]{2,8})\s*(?:%|percent)\s*of\s+(?:the\s+)?(?:total\s+)?(?:monetary\s+)?sanctions",
        re.IGNORECASE,
    ),
    re.compile(
        r"award\s+of\s+percent\s*\(\s*%\s*\)\s+of\s+(?:the\s+)?(?:total\s+)?(?:monetary\s+)?sanctions",
        re.IGNORECASE,
    ),
    re.compile(r"receive\s+an\s+award\s+of\s+percent\s*\(", re.IGNORECASE),
]

# Award dollar. A trailing scale word (million/billion/thousand) MUST be
# multiplied in -- without this, "$3.5 million" stored 3.5, understating an
# award by ~1,000,000x (the latent CFTC mirror of the SEC dropped-multiplier
# bug). The scale group is optional so plain "$4,247.22" still parses.
_AWARD_DOLLAR_RE = re.compile(
    r"(?:receive|payment|award (?:of|in the amount of))\s+(?:approximately\s+)?"
    r"\$\s*([\d,]+(?:\.\d+)?)\s*(?P<scale>million|billion|thousand|M|B|K)?\b",
    re.IGNORECASE,
)
_AWARD_DOLLAR_NEAR_RE = re.compile(
    r"\$\s*([\d,]+(?:\.\d+)?)\s*(?P<scale>million|billion|thousand|M|B|K)?\s+"
    r"(?:in\s+)?(?:monetary\s+)?(?:sanctions|award|collected)",
    re.IGNORECASE,
)
_SANCTIONS_COLLECTED_RE = re.compile(
    r"\$\s*([\d,]+(?:\.\d+)?)\s*(?P<scale>million|billion|thousand|M|B|K)?\s+"
    r"(?:in\s+)?(?:monetary\s+)?sanctions\s+(?:have\s+been\s+)?collected",
    re.IGNORECASE,
)

# Multipliers for the trailing scale word on a dollar figure.
_SCALE_MULT = {
    "thousand": 1_000.0, "k": 1_000.0,
    "million": 1_000_000.0, "m": 1_000_000.0,
    "billion": 1_000_000_000.0, "b": 1_000_000_000.0,
}


def _to_float(s: str) -> float | None:
    try:
        return float(s.replace(",", ""))
    except (ValueError, AttributeError):
        return None


def _dollar_with_scale(m: "re.Match[str]") -> float | None:
    """Numeral * scale-word multiplier. None if the numeral can't parse.

    `m` must have group(1) = numeral and a named group `scale` (possibly None).
    """
    val = _to_float(m.group(1))
    if val is None:
        return None
    scale = m.group("scale")  # all three award/sanctions regexes define this group
    if scale:
        val *= _SCALE_MULT.get(scale.lower(), 1.0)
    return val


def parse_award_fields(section_text: str, outcome: str) -> dict[str, Any]:
    """Returns award_pct_low/high, award_pct_redacted, award_dollar, redacted flags."""
    flat = _normalize_text(section_text)

    award_pct_low: float | None = None
    award_pct_high: float | None = None
    award_pct_redacted = 0
    award_dollar: float | None = None
    award_dollar_redacted = 0

    m_range = _AWARD_PCT_RANGE_RE.search(flat)
    # Suppress statutory eligibility-range boilerplate (e.g. "10 to 30 percent of
    # the monetary sanctions") so a range hit isn't mistaken for a real award.
    # A 40-char left context window catches "between"/"statutory limit" framings.
    if m_range:
        rctx = flat[max(0, m_range.start() - 40):m_range.end() + 10]
        if _STATUTORY_BOILERPLATE_RE.search(rctx):
            m_range = None
    if m_range:
        award_pct_low = _to_float(m_range.group(1))
        award_pct_high = _to_float(m_range.group(2))
    else:
        # 40-char context window before the digit catches "less than" / "more than"
        # statutory citations without bleeding into the prior sentence.
        for m_digit in _AWARD_PCT_DIGIT_RE.finditer(flat):
            start = m_digit.start()
            ctx = flat[max(0, start - 40):m_digit.end() + 10]
            if _STATUTORY_BOILERPLATE_RE.search(ctx):
                continue
            # OCR drops the real percent and leaves the CLAIMANT ORDINAL adjacent
            # to "%" -- e.g. "awarding Claimant 1 % of the total monetary
            # sanctions" (No. 20-WB-09), where the "1" is the claimant number,
            # not a 1% award. Skip when the digit is immediately preceded by a
            # Claimant/Applicant label (the % itself was redacted away).
            if re.search(
                r"(?:Claimant|Applicant)s?\s*#?\s*$",
                flat[max(0, start - 20):start],
                re.IGNORECASE,
            ):
                continue
            val = _to_float(m_digit.group(1))
            award_pct_low = val
            award_pct_high = val
            break

    if outcome in ("awarded", "mixed") and award_pct_low is None:
        for pat in _AWARD_PCT_REDACTED_PATTERNS:
            if pat.search(flat):
                award_pct_redacted = 1
                break

    m_dol = _AWARD_DOLLAR_RE.search(flat) or _AWARD_DOLLAR_NEAR_RE.search(flat)
    if m_dol:
        award_dollar = _dollar_with_scale(m_dol)  # applies million/billion/thousand

    if outcome == "awarded" and award_dollar is None:
        if re.search(r"\$\s*[<\[]?Redacted", flat, re.IGNORECASE):
            award_dollar_redacted = 1

    return {
        "award_pct_low": award_pct_low,
        "award_pct_high": award_pct_high,
        "award_pct_redacted": award_pct_redacted,
        "award_dollar": award_dollar,
        "award_dollar_redacted": award_dollar_redacted,
    }


def parse_sanctions_collected(raw_text: str) -> tuple[float | None, int]:
    flat = _normalize_text(raw_text)
    m = _SANCTIONS_COLLECTED_RE.search(flat)
    if m:
        val = _dollar_with_scale(m)  # applies million/billion/thousand
        return val, 0
    if re.search(
        r"(?:monetary )?sanctions.{0,40}(?:collected|imposed).{0,40}Redacted",
        flat, re.IGNORECASE,
    ):
        return None, 1
    if re.search(
        r"Redacted.{0,40}(?:monetary )?sanctions.{0,40}collected",
        flat, re.IGNORECASE,
    ):
        return None, 1
    return None, 0


# ---------------------------------------------------------------------------
# Factor citations (17 CFR 165.9)
# ---------------------------------------------------------------------------

_FACTOR_PATTERNS = {
    "factor_significance":      re.compile(r"165\.9\(b\)\(1\)"),
    "factor_assistance":        re.compile(r"165\.9\(b\)\(2\)"),
    "factor_law_enforcement":   re.compile(r"165\.9\(b\)\(3\)|165\.9\(a\)\(3\)"),
    "factor_culpability":       re.compile(r"165\.9\(c\)\(1\)"),
}


def parse_factor_citations(section_text: str) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    flat = _normalize_text(section_text)
    for field_name, pat in _FACTOR_PATTERNS.items():
        out[field_name] = "cited" if pat.search(flat) else None
    return out


# ---------------------------------------------------------------------------
# Per-claimant outcome (for mixed orders)
# ---------------------------------------------------------------------------

# CFTC mixed orders ('Granted; Denied') use language like:
#   "Applicant 1's award application is granted"  / "Applicant 2 is denied"
# Or in older orders: "Applicant I's application is approved and Applicant I
# is granted an award...". Common ORDER / DETERMINED clauses are captured
# below.
_GRANTED_VERBS = re.compile(
    r"(?:application\s+is\s+(?:approved|granted)|"
    r"claim\s+is\s+(?:approved|granted)|"
    r"shall\s+receive\s+an?\s+award|"
    r"is\s+granted\s+an?\s+award|"
    r"granted\s+an?\s+award|"
    r"awarded\s+(?:to\s+)?(?:claimant|applicant)|"
    r"be\s+(?:approved|granted)|"
    r"granted\s+because)",
    re.IGNORECASE,
)
_DENIED_VERBS = re.compile(
    r"(?:application\s+is\s+denied|"
    r"claim\s+is\s+denied|"
    r"denied\s+(?:to\s+)?(?:claimant|applicant)|"
    r"be\s+denied|"
    # Canonical CFTC operative phrasing: "award/claim(s) be, and hereby
    # is/are, denied" -- "be" and "denied" are separated by "and hereby
    # is/are", so the bare "be\s+denied" above misses it. Allow up to ~30
    # chars of intervening "and hereby is/are" boilerplate.
    r"(?:award|claim|application)s?\s+be[, ][^.]{0,30}?\bdenied|"
    r"to\s+deny\s+(?:claimant|applicant)|"
    r"denied\s+because|"
    r"(?:claimant|applicant)\s+(?:\d+|[A-Z])\s+is\s+denied)",
    re.IGNORECASE,
)


def _label_to_regex(claimant_label: str) -> re.Pattern[str]:
    """Build a label-matching regex that tolerates the OCR `1 -> I` garble.

    Older CFTC scans (notably WB-APP_Redacted.pdf, 2015) bleed `Applicant 1`
    into `Applicant I` because pdfminer-style OCR misreads `1` as the
    Roman numeral `I`. We match either form for `1` so the per-claimant
    classifier still sees the relevant snippets.
    """
    # Try to extract the trailing number on the label (e.g. 'Applicant 2').
    m = re.search(r"(.+?)\s+(\d+)$", claimant_label)
    if not m:
        return re.compile(
            re.escape(claimant_label) + r"(?:['''’]s)?\b[^.]{0,80}",
            re.IGNORECASE,
        )
    prefix = m.group(1)
    number = int(m.group(2))
    if number == 1:
        # Match digit 1 or capital I (the OCR garble form).
        digit_pat = r"[1I]"
    else:
        digit_pat = str(number)
    # Allow an optional "#" (the "Claimant #N" hash form, e.g. 18-WB-01).
    return re.compile(
        re.escape(prefix) + r"\s*#?\s*" + digit_pat + r"(?:['''’]s)?\b[^.]{0,80}",
        re.IGNORECASE,
    )


def classify_per_claimant_outcome(
    raw_text: str, claimant_label: str, order_outcome: str,
) -> str | None:
    """For a multi-claimant order, classify the outcome for one claimant.

    Strategy:
      1. If order_outcome is 'awarded' or 'denied' (canonical from JSON
         `results`), every claimant inherits it. CFTC modern multi-claimant
         orders apply one outcome to all listed claimants in the order.
      2. If order_outcome is 'mixed' (JSON `Granted; Denied`), search the
         text for explicit grant/deny language scoped to this claimant.
         Returns None if no clean signal -- caller defaults to 'mixed'.

    Scoping: 80 chars after the claimant label catches the typical
    `"<claimant>'s application is denied"` clause without bleeding into the
    next claimant's disposition. We tally per-snippet evidence and resolve
    by majority: if a label has >=1 unambiguous grant snippet and 0 deny
    snippets it's 'awarded'; vice versa for 'denied'. When BOTH appear
    (e.g. the "Applicant 1 be approved AND Applicant 2 be denied" double
    binding) we trust the dominant signal. Ties return None.
    """
    if order_outcome in ("awarded", "denied"):
        return order_outcome

    flat = _normalize_text(raw_text)
    label_pat = _label_to_regex(claimant_label)

    granted_count = 0
    denied_count = 0
    for m in label_pat.finditer(flat):
        snippet = m.group(0)
        has_g = bool(_GRANTED_VERBS.search(snippet))
        has_d = bool(_DENIED_VERBS.search(snippet))
        if has_g and not has_d:
            granted_count += 1
        elif has_d and not has_g:
            denied_count += 1
        # Mixed snippets (both grant and deny verbs in one window) carry
        # no per-claimant signal -- they typically discuss both claimants
        # in the same sentence ("Applicant 1 be approved and Applicant 2
        # be denied"). Skip rather than vote either way.

    if granted_count > denied_count:
        return "awarded"
    if denied_count > granted_count:
        return "denied"
    return None


# ---------------------------------------------------------------------------
# Denial reason text (short, per-claimant)
# ---------------------------------------------------------------------------

_DENIAL_REASON_TRIGGERS = [
    re.compile(r"deny\s+(?:claimant|applicant)[^.]{20,400}", re.IGNORECASE),
    re.compile(r"(?:application|claim)\s+is\s+denied[^.]{20,400}", re.IGNORECASE),
    re.compile(r"did\s+not\s+(?:provide|lead\s+to|cause)[^.]{20,400}", re.IGNORECASE),
    re.compile(r"failed\s+to\s+(?:meet|submit|respond|provide)[^.]{20,400}", re.IGNORECASE),
    re.compile(r"untimely[^.]{0,300}", re.IGNORECASE),
    re.compile(r"deficien(?:t|cy)[^.]{0,300}", re.IGNORECASE),
]


def extract_denial_reason(section_text: str) -> str | None:
    """Pull a short denial-reason snippet (~300 chars cap). None if not found."""
    flat = _normalize_text(section_text)
    for pat in _DENIAL_REASON_TRIGGERS:
        m = pat.search(flat)
        if m:
            return m.group(0).strip()[:300]
    return None


# ---------------------------------------------------------------------------
# Covered action reference
# ---------------------------------------------------------------------------

_COVERED_ACTION_RE = re.compile(
    r"Notice of Covered Action No\.\s*([A-Z0-9\-]+)",
    re.IGNORECASE,
)


def parse_covered_action_reference(raw_text: str) -> str | None:
    flat = _normalize_text(raw_text)
    m = _COVERED_ACTION_RE.search(flat)
    if m:
        candidate = m.group(1).strip(".,;:")
        if candidate.lower() == "redacted" or len(candidate) < 2:
            return None
        return candidate
    return None


# ---------------------------------------------------------------------------
# Panel members (structural extraction from the signature block).
# ---------------------------------------------------------------------------

# CFTC orders end with one or more lines of the form
#   "/s/ Christopher Kirkpatrick"
#   "Christopher Kirkpatrick"
#   "Secretary"
# We capture the name on the line ABOVE the "Secretary" / "Director" title.
# Falling back: any "/s/ NAME" form anywhere in the doc.
_SIG_BLOCK_RE = re.compile(
    r"(?:/s/\s*|^|\n)\s*"
    r"([A-Z][A-Za-z'.-]+(?:\s+[A-Z]\.?)*(?:\s+[A-Z][A-Za-z'.-]+){1,3})"
    r"\s*\n+\s*(?:Secretary|Director|Counsel|Chairman|Acting\s+Director)",
    re.MULTILINE,
)
_SLASH_S_RE = re.compile(
    r"/s/\s*([A-Z][A-Za-z'.-]+(?:\s+[A-Z]\.?)*(?:\s+[A-Z][A-Za-z'.-]+){1,3})",
)


def parse_panel_members(raw_text: str) -> str | None:
    """Extract panel signatories from the signature block.

    Structural extraction (no hard-coded name list). Returns a semicolon-
    joined dedup'd string, or None if no candidates found.
    """
    found: list[str] = []
    seen: set[str] = set()
    for m in _SIG_BLOCK_RE.finditer(raw_text):
        name = m.group(1).strip()
        if name not in seen and 2 <= len(name.split()) <= 4:
            seen.add(name)
            found.append(name)
    if not found:
        for m in _SLASH_S_RE.finditer(raw_text):
            name = m.group(1).strip()
            if name not in seen and 2 <= len(name.split()) <= 4:
                seen.add(name)
                found.append(name)
    return "; ".join(found) if found else None


# ---------------------------------------------------------------------------
# Top-level parser
# ---------------------------------------------------------------------------


def parse_cftc_document(
    source_id: str,
    raw_text: str,
    outcome: str,
    json_results: str,
) -> ParsedOrder:
    """Parse a CFTC PDF into a ParsedOrder + list of ParsedClaimant rows.

    `outcome` and `json_results` are the JSON-derived ground truth -- the
    caller passes them through from the discover stage so the parser
    doesn't re-derive outcome from the (multi-claimant-confounded) PDF
    text.
    """
    order = ParsedOrder()
    order.determination_number = parse_determination_number(source_id, raw_text)

    # Order-level extraction.
    order.sanctions_collected, order.sanctions_redacted = parse_sanctions_collected(raw_text)
    order.covered_action_reference = parse_covered_action_reference(raw_text)
    order.panel_members_csv = parse_panel_members(raw_text)

    # Claimant splitter selection.
    if _detect_class_c_aggregate(source_id, raw_text):
        # Class C 165.7(e)(2) aggregate: one row per FINAL ORDER section.
        sections = split_class_c_aggregate_sections(raw_text)
        for idx, (start, end, section) in enumerate(sections, start=1):
            label = f"Claimant {idx}"
            cl = _build_claimant_from_section(
                label=label,
                claimant_number=idx,
                section=section,
                order_outcome=outcome,
                raw_text=raw_text,
                start_char=start,
                end_char=end,
            )
            order.claimants.append(cl)
        order.total_claimant_count_in_doc = len(sections)
        return order

    # Modern / single-claimant path. Use caption labels to enumerate
    # claimants; default to one unnumbered claimant if no enumeration found.
    labels = parse_claimant_labels(raw_text)
    if not labels:
        # Single-claimant order (Class A modern single, Class D legacy WB-APP,
        # Class C single 165.7(h)).
        cl = _build_claimant_from_section(
            label="Claimant",
            claimant_number=None,
            section=raw_text,
            order_outcome=outcome,
            raw_text=raw_text,
            start_char=0,
            end_char=len(raw_text),
        )
        order.claimants.append(cl)
        order.total_claimant_count_in_doc = 1
        return order

    # Multi-claimant order: each label gets a row scoped to the whole
    # document (modern CFTC orders interleave per-claimant analysis rather
    # than cleanly partitioning it).
    for label in labels:
        num_match = re.search(r"\d+", label)
        cn = int(num_match.group(0)) if num_match else None
        cl = _build_claimant_from_section(
            label=label,
            claimant_number=cn,
            section=raw_text,
            order_outcome=outcome,
            raw_text=raw_text,
            start_char=0,
            end_char=len(raw_text),
        )
        if outcome == "mixed":
            # Try to refine the outcome for this claimant from per-claimant
            # grant/deny language.
            refined = classify_per_claimant_outcome(raw_text, label, outcome)
            cl.outcome = refined or "mixed"
            # Scope the award amount to the GRANTING claimant only. The order-
            # level dollar/percent regex runs over the whole document, so on a
            # mixed order the single stated figure (e.g. 24-WB-03's $4,247.22,
            # which belongs to Claimant 1) was being copied onto every claimant
            # row -- including the DENIED one. A denied claimant has no award,
            # so we clear it. (e.g. 24-WB-03 Claimant 2.)
            if cl.outcome == "denied":
                cl.award_dollar = None
                cl.award_pct_low = None
                cl.award_pct_high = None
        order.claimants.append(cl)
    order.total_claimant_count_in_doc = len(labels)
    return order


def _build_claimant_from_section(
    *,
    label: str,
    claimant_number: int | None,
    section: str,
    order_outcome: str,
    raw_text: str,
    start_char: int,
    end_char: int,
) -> ParsedClaimant:
    """Compose one ParsedClaimant from a section of raw_text.

    For single-section orders, section == raw_text. For Class C aggregates,
    section is the per-claimant FINAL ORDER block.
    """
    awards = parse_award_fields(section, order_outcome)
    factors = parse_factor_citations(section)

    cl = ParsedClaimant(
        claimant_label=label,
        claimant_number=claimant_number,
        outcome=order_outcome,
        award_pct_low=awards["award_pct_low"],
        award_pct_high=awards["award_pct_high"],
        award_pct_redacted=awards["award_pct_redacted"],
        award_dollar=awards["award_dollar"],
        award_dollar_redacted=awards["award_dollar_redacted"],
        factor_significance=factors["factor_significance"],
        factor_assistance=factors["factor_assistance"],
        factor_law_enforcement=factors["factor_law_enforcement"],
        factor_culpability=factors["factor_culpability"],
        raw_section_start_char=start_char,
        raw_section_end_char=end_char,
    )
    if order_outcome in ("denied", "mixed"):
        cl.denial_reason = extract_denial_reason(section)
    return cl


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    from .extract import extract_pdf

    p = Path(sys.argv[1] if len(sys.argv) > 1 else "01grab/cftc/pdfs/No._24-WB-09.pdf")
    sid = p.stem
    ext = extract_pdf(p)
    parsed = parse_cftc_document(
        source_id=sid, raw_text=ext["raw_text"],
        outcome="awarded", json_results="Granted",
    )
    print(json.dumps({
        "determination_number": parsed.determination_number,
        "total_claimant_count_in_doc": parsed.total_claimant_count_in_doc,
        "sanctions_collected": parsed.sanctions_collected,
        "panel_members_csv": parsed.panel_members_csv,
        "claimants": [
            {
                "claimant_label": c.claimant_label,
                "outcome": c.outcome,
                "award_pct_low": c.award_pct_low,
                "award_pct_redacted": c.award_pct_redacted,
                "factor_significance": c.factor_significance,
            }
            for c in parsed.claimants
        ],
    }, indent=2))
