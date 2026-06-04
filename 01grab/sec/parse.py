"""SEC parser. Takes raw text + listing metadata; returns structured fields.

Output shape:
    ParsedOrder
        order-level metadata
        list[ParsedClaimant]    one row per claimant unit

Joint claimants (two co-WBers treated as a single award unit) emit ONE
ParsedClaimant with is_joint_unit=1, joint_member_count=2+. The 50%-split
language is NOT mistaken for the bounty percentage.

Aggregate multi-claimant denial PDFs split on `As to Claimant N` (and
variants), emitting one ParsedClaimant per claimant section.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


# ============================================================
# Redaction-tolerant helpers
# ============================================================

# Matches the redaction-token forms that SEC orders use to mask sensitive
# fields when they're being published:
#   - `***`                    -- modern style
#   - `---` (3+ ASCII dashes)  -- FY2014-era 34-72727.pdf style; standalone
#                                 dash runs only, not in-word hyphens
#   - `Redacted` (literal)     -- legacy verbose marker
#   - `Reda\s+cted`            -- word-bisected by line wrap
# The `\b` boundaries on the dash branch require the dash run to be its own
# token (preceded/followed by non-word chars) so we don't match mid-word
# en-dash-y artifacts.
REDACTION_TOKEN = re.compile(
    r"\*\*\*|(?<![-\w])-{3,}(?![-\w])|\bReda\s+cted\b|\bRedacted\b",
    re.IGNORECASE,
)

# Words-to-number for "thirty percent (30%)" style.
PCT_WORDS = {
    "ten": 10, "fifteen": 15, "twenty": 20, "twenty-five": 25, "twenty five": 25,
    "thirty": 30, "twelve": 12, "thirteen": 13, "fourteen": 14, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty-one": 21,
    "twenty-two": 22, "twenty-three": 23, "twenty-four": 24, "twenty-six": 26,
    "twenty-seven": 27, "twenty-eight": 28, "twenty-nine": 29,
    "eleven": 11,
}


# ============================================================
# Dataclasses
# ============================================================

@dataclass
class ParsedClaimant:
    claimant_label: str                 # 'Claimant', 'Claimant 1', 'Joint Claimants'
    claimant_number: int | None         # None for unnumbered / joint
    is_joint_unit: bool = False
    joint_member_count: int | None = None

    outcome: str | None = None          # 'awarded', 'denied', 'barred', 'partially_awarded', or None
    award_pct_low: float | None = None
    award_pct_high: float | None = None
    award_pct_redacted: bool = False
    award_dollar: float | None = None
    award_dollar_redacted: bool = False
    award_dollar_basis: str | None = None

    denial_category: str | None = None
    denial_reason_text: str | None = None

    factor_section_text: str | None = None
    factor_significance_present: bool = False
    factor_assistance_present: bool = False
    factor_law_enforcement_present: bool = False
    factor_internal_compliance_present: bool = False
    factor_culpability_present: bool = False
    factor_delay_present: bool = False
    factor_interference_present: bool = False

    raw_section_start_char: int | None = None
    raw_section_end_char: int | None = None


@dataclass
class ParsedOrder:
    release_number: str | None = None
    file_number: str | None = None
    reference_number: str | None = None

    total_claimant_count_in_doc: int = 0
    awarded_claimant_count: int = 0
    denied_claimant_count: int = 0
    joint_claimant_unit: bool = False

    aggregate_award_pct_low: float | None = None
    aggregate_award_pct_high: float | None = None
    aggregate_award_pct_redacted: bool = False
    aggregate_award_dollar: float | None = None
    aggregate_award_dollar_redacted: bool = False

    total_sanctions_collected: float | None = None
    total_sanctions_redacted: bool = False
    has_related_action: bool = False
    related_action_description: str | None = None
    covered_action_count: int = 0

    claimants: list[ParsedClaimant] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ============================================================
# Cover-page parsers
# ============================================================

RELEASE_RE = re.compile(r"Release\s+No\.\s*(\d{4,6})", re.IGNORECASE)
FILE_NO_RE = re.compile(r"File\s+No\.\s*(\d{4}-\d+)", re.IGNORECASE)
REFERENCE_RE = re.compile(r"Reference\s+No\.\s*(\d{6,8})", re.IGNORECASE)


def parse_cover(cover_text: str) -> tuple[str | None, str | None, str | None]:
    m_rel = RELEASE_RE.search(cover_text)
    m_file = FILE_NO_RE.search(cover_text)
    m_ref = REFERENCE_RE.search(cover_text)
    return (
        m_rel.group(1) if m_rel else None,
        m_file.group(1) if m_file else None,
        m_ref.group(1) if m_ref else None,
    )


# ============================================================
# Joint detection
# ============================================================

JOINT_PATTERNS = [
    re.compile(r"\bJoint\s+Claimants?\b", re.IGNORECASE),
    re.compile(r"treat(?:ing|ed)?\s+Claimants?\s+\d+\s+and\s+\d+\s+jointly", re.IGNORECASE),
    re.compile(r"jointly\s+as\s+a\s+[\"“]?whistleblower[\"”]?", re.IGNORECASE),
    re.compile(r"shall\s+jointly\s+receive\s+an?\s+award", re.IGNORECASE),
    re.compile(r"jointly\s+receive\s+(?:a\s+)?whistleblower\s+award", re.IGNORECASE),
    re.compile(r"receive\s+a\s+whistleblower\s+award\s+jointly", re.IGNORECASE),
    re.compile(r"receive\s+an?\s+award\s+jointly\s+of\b", re.IGNORECASE),
    re.compile(r"Claimants?\s+shall\s+receive\s+an?\s+award\s+jointly", re.IGNORECASE),
]


def is_joint_unit(raw_text: str) -> tuple[bool, int]:
    """Detect joint-claimant treatment. Returns (is_joint, joint_member_count)."""
    for p in JOINT_PATTERNS:
        if p.search(raw_text):
            nums = {int(m.group(1)) for m in re.finditer(r"Claimant\s+(\d+)", raw_text)}
            return True, max(2, len(nums))
    return False, 0


# ============================================================
# Claimant section splitter
# ============================================================

# Real per-claimant body sections in denial/award orders open with a
# capitalised `As to Claimant N,` -- the COMMA directly after the number is
# the discriminator. It excludes the two false-positive forms found in the
# corpus:
#   - a repeated page banner `AS TO CLAIMANT 2 AND CLAIMANT 3 BECAME THE
#     FINAL ORDER` (space + "AND", no comma) -- appears once per page so the
#     SAME claimant number is matched multiple times at different positions;
#   - a mid-sentence legal reference `...requirements under Rule 21F-9 as to
#     Claimant 1.` deep inside another claimant's section (period, no comma).
# Without the comma constraint these forms produced duplicate claimant rows
# (e.g. [2,2,2,3] for denial-orders-102125.pdf instead of [2,3]).
AS_TO_CLAIMANT_RE = re.compile(
    r"(?:Specifically,\s+)?As\s+to\s+Claimant\s+(\d+)\s*,",
    re.IGNORECASE,
)
# Lettered analysis outline `A. Claimant N`. The negative lookahead drops the
# `C. Claimant 1's Response to the Preliminary Determination` decoy
# subsections (the apostrophe renders as ' / ’ / \x92 / the U+FFFD
# replacement char depending on the source PDF's font encoding) so only the
# bare analysis headers (`A. Claimant 1` followed by `We deny...` / `To
# qualify...`) drive the split.
OUTLINE_CLAIMANT_RE = re.compile(
    r"^\s*([A-Z])\.\s+Claimant\s+(\d+)"
    r"(?![\'’‘\x92�]?s\s+Response)"
    r"(?:[^\n]*Award\s+Analysis)?",
    re.MULTILINE,
)
CLAIMANT_HEADER_RE = re.compile(r"^\s*Claimant\s+(\d+)\s*\n", re.MULTILINE)


def split_claimant_sections(
    raw_text: str, listing_aggregate: bool,
) -> list[tuple[int | None, int, int, str]]:
    """Return list of (claimant_number, start_char, end_char, section_text).

    For a single-claimant doc, returns [(None, 0, len(raw_text), raw_text)].

    Strategy:
      1. If listing says aggregate AND `As to Claimant N` matches found, split.
      2. Else if outline pattern (A./B./C. Claimant N) found, split.
      3. Else if simple "Claimant N\\n" headers found AND >=2 distinct match, split.
      4. Else single section.
    """
    # Dedup keyed on the CLAIMANT NUMBER (not section-start position). The
    # first capitalised `As to Claimant N,` match is the claimant's real body
    # header; any later same-number match is a cross-reference inside another
    # claimant's section and must not start a new row.
    as_to_first: dict[int, int] = {}
    for m in AS_TO_CLAIMANT_RE.finditer(raw_text):
        num = int(m.group(1))
        sub = m.group(0)
        offset_in_match = sub.lower().find("as to")
        true_start = m.start() + offset_in_match if offset_in_match >= 0 else m.start()
        as_to_first.setdefault(num, true_start)
    deduped = sorted(as_to_first.items(), key=lambda kv: kv[1])

    if listing_aggregate and len(deduped) >= 2:
        sections = []
        for i, (num, start) in enumerate(deduped):
            end = deduped[i + 1][1] if i + 1 < len(deduped) else len(raw_text)
            sections.append((num, start, end, raw_text[start:end]))
        return sections

    # Lettered analysis outline. Dedup on the claimant number too: the formal
    # `34-*` orders carry several lettered subsections per claimant (Response,
    # Award Analysis) but only the first analysis header per number starts a
    # row; the section then runs to the next claimant's header.
    outline_first: dict[int, int] = {}
    for m in OUTLINE_CLAIMANT_RE.finditer(raw_text):
        outline_first.setdefault(int(m.group(2)), m.start())
    outline = sorted(outline_first.items(), key=lambda kv: kv[1])
    if len(outline) >= 2:
        conclusion_match = re.search(
            r"(?:IV\.|V\.|VI\.)\s*\n?\s*Conclusion|"
            r"^\s*Conclusion\s*\n|"
            r"Accordingly,\s+it\s+is\s+(?:hereby\s+)?ORDERED\s+that\s+Claimant\s+1",
            raw_text, re.MULTILINE,
        )
        end_of_last = conclusion_match.start() if conclusion_match else len(raw_text)
        sections = []
        for i, (num, start) in enumerate(outline):
            end = outline[i + 1][1] if i + 1 < len(outline) else end_of_last
            sections.append((num, start, end, raw_text[start:end]))
        return sections

    if listing_aggregate:
        header_matches = list(CLAIMANT_HEADER_RE.finditer(raw_text))
        deduped_h = []
        seen_n_in_row: int | None = None
        for m in header_matches:
            n = int(m.group(1))
            if n == seen_n_in_row:
                continue
            deduped_h.append(m)
            seen_n_in_row = n
        distinct_nums = {int(m.group(1)) for m in deduped_h}
        if len(distinct_nums) >= 2:
            sections = []
            for i, m in enumerate(deduped_h):
                num = int(m.group(1))
                start = m.start()
                end = deduped_h[i + 1].start() if i + 1 < len(deduped_h) else len(raw_text)
                sections.append((num, start, end, raw_text[start:end]))
            return sections

    return [(None, 0, len(raw_text), raw_text)]


# ============================================================
# Claimant-level field extraction
# ============================================================

ORDERED_AWARD_PCT_RE = re.compile(
    r"ORDERED\s+that[^.]{0,400}?"
    r"(?:receive|shall\s+receive|jointly\s+receive)\s+an?\s+award\s+(?:jointly\s+)?of\s+"
    r"(?:(?P<words>[a-z\- ]+)\s+percent\s+\(\s*(?P<num>\d+)\s*%?\s*\)|"
    r"(?P<num2>\d+)\s*(?:percent|%))",
    re.IGNORECASE | re.DOTALL,
)

GENERIC_AWARD_PCT_RE = re.compile(
    r"award\s+(?:equal\s+to\s+)?(?:of\s+)?(?P<num>\d+)\s*(?:percent|%)\s+of\s+the\s+"
    r"(?:monetary\s+)?(?:amounts?|sanctions?|sanctions\s+collected)",
    re.IGNORECASE,
)

SPLIT_PCT_RE = re.compile(
    r"(?:pay|paid)\s+each\s+of\s+them\s+(?:individually\s+)?(?:\d+)%?",
    re.IGNORECASE,
)


def parse_award_pct(text: str) -> tuple[float | None, float | None, bool]:
    """Return (pct_low, pct_high, redacted).

    Validates: pct must be in 10-30 (statutory) to be accepted.
    Splits like "50% of their joint award" are explicitly excluded.
    """
    text_clean = SPLIT_PCT_RE.sub("[SPLIT_REMOVED]", text)

    _RED = f"(?:{REDACTION_TOKEN.pattern})"
    redacted_patterns = [
        re.compile(_RED + r"\s*(?:percent|%)", re.IGNORECASE),
        re.compile(r"(?:percent|%)\s*\(\s*" + _RED, re.IGNORECASE),
        re.compile(
            r"(?:equal\s+to|of)\s+" + _RED +
            r"\s+of\s+the\s+(?:monetary\s+)?(?:sanctions|amounts)",
            re.IGNORECASE,
        ),
        re.compile(r"award\s+(?:jointly\s+)?of\s+" + _RED, re.IGNORECASE),
    ]
    redacted = any(p.search(text_clean) for p in redacted_patterns)

    m = ORDERED_AWARD_PCT_RE.search(text_clean)
    cands: list[int] = []
    if m:
        words = m.group("words")
        num = m.group("num") or m.group("num2")
        if num:
            cands.append(int(num))
        elif words:
            w = words.strip().lower().rstrip(".,;")
            if w in PCT_WORDS:
                cands.append(PCT_WORDS[w])

    if not cands:
        for m in GENERIC_AWARD_PCT_RE.finditer(text_clean):
            cands.append(int(m.group("num")))

    # Validate 10-30 (17 CFR 240.21F-5 statutory range).
    valid = [c for c in cands if 10 <= c <= 30]
    if not valid:
        return None, None, redacted

    lo = min(valid)
    hi = max(valid)
    return float(lo), float(hi), redacted


DOLLAR_RE = re.compile(
    r"(?P<modifier>approximately|nearly|almost|over|more\s+than|equal\s+to|of)\s+"
    r"\$(?P<amount>[\d,]+(?:\.\d+)?)"
    r"(?:\s+(?P<scale>million|billion|thousand))?",
    re.IGNORECASE,
)


# Scale word appearing in a WIDER window after the numeral (OCR can displace
# the scale word from the numeral, e.g. 34-92621 "$3.5 ... that million, which
# represents percent"). Used only as a recovery path when the adjacent-scale
# capture group is empty AND the bare numeral is implausibly small for an award.
_SCALE_WINDOW_RE = re.compile(r"\b(million|billion|thousand)\b", re.IGNORECASE)
# A redaction token *following* the numeral within a short window — the scale
# unit itself is masked (e.g. 34-94519 "$1.25 [Redacted]"): the true magnitude
# is undeterminable, so we must NOT store the bare numeral.
_SCALE_REDACTED_AFTER_RE = re.compile(
    r"(?:{red})".format(red=REDACTION_TOKEN.pattern), re.IGNORECASE
)
_SCALE_MULT = {"million": 1_000_000, "billion": 1_000_000_000, "thousand": 1_000}


def parse_award_dollar(text: str) -> tuple[float | None, bool, str | None]:
    """Return (dollar_amount, redacted, basis_phrase).

    Scale-recovery guard: a bare `$N` numeral with
    no adjacent scale word that is implausibly small for an award (< 1000) is
    almost never a real award figure — it is a scale word that the regex missed
    because OCR displaced or REDACTED the `million`/`thousand`/`billion` unit.
    In that case we do NOT store the bare numeral:
      * if a scale word is recoverable in a wider window after the numeral,
        apply it (e.g. 34-92621 "$3.5 ... million" -> 3,500,000);
      * else if a redaction token follows the numeral within a short window
        (the unit is masked, e.g. 34-94519 "$1.25 [Redacted]") -> return
        (None, redacted=True) so the value is flagged, never stored bare.
    """
    _RED = f"(?:{REDACTION_TOKEN.pattern})"
    redacted = bool(re.search(_RED + r"[^\n]{0,40}(?:\$|dollar)", text))

    matches = list(DOLLAR_RE.finditer(text))
    if not matches:
        return None, redacted, None

    for m in matches:
        amount_str = m.group("amount").replace(",", "")
        try:
            val = float(amount_str)
        except ValueError:
            continue
        scale = (m.group("scale") or "").lower()
        if scale in _SCALE_MULT:
            return val * _SCALE_MULT[scale], redacted, m.group(0)

        # No adjacent scale word. A sub-1000 bare numeral in an award context is
        # the dropped-multiplier signature — recover the scale or flag redacted.
        if val < 1000:
            # window: from just after this numeral to ~120 chars downstream.
            window = text[m.end(): m.end() + 120]
            sm = _SCALE_WINDOW_RE.search(window)
            if sm:
                unit = sm.group(1).lower()
                return val * _SCALE_MULT[unit], redacted, m.group(0)
            # unit masked right after the numeral -> value undeterminable.
            if _SCALE_REDACTED_AFTER_RE.search(text[m.end(): m.end() + 25]):
                return None, True, m.group(0)
            # implausibly small and no recoverable scale: skip this match,
            # let a later (larger / properly-scaled) match win if one exists.
            continue

        return val, redacted, m.group(0)

    return None, redacted, None


AWARD_VERBS = re.compile(
    r"\b(?:ORDERED that[^.]{0,200}?receive an award|"
    r"shall (?:jointly )?receive an? award|"
    r"is hereby ORDERED that[^.]{0,200}?(?:shall )?receive)",
    re.IGNORECASE,
)
DENIAL_VERBS = re.compile(
    r"\b(?:deny|denied|denying|recommend(?:s|ed)?\s+(?:that\s+)?(?:the\s+Commission\s+)?deny|"
    r"award\s+claims?\s+(?:are|is)\s+denied|"
    r"award\s+application\s+be\s+denied|claim\s+for\s+award\s+be\s+denied)",
    re.IGNORECASE,
)
BAR_VERBS = re.compile(
    r"\b(?:permanently\s+bar(?:red|ring)?|barred\s+from\s+participation)",
    re.IGNORECASE,
)


def classify_claimant_outcome(section: str, doc_type: str) -> str | None:
    """Classify outcome for a single claimant section.

    Cascade:
      barring verb -> 'barred'
      award verb -> 'awarded'
      denial verb -> 'denied'
      else fall back on doc-type label
      else None (we don't know -- caller can set needs_review)
    """
    if BAR_VERBS.search(section):
        return "barred"
    if AWARD_VERBS.search(section):
        return "awarded"
    if DENIAL_VERBS.search(section):
        return "denied"
    if doc_type in ("denial_single", "denial_aggregate"):
        return "denied"
    if doc_type in ("award_single", "award_aggregate"):
        return "awarded"
    if doc_type == "barring":
        return "barred"
    return None


CONCLUSION_CLAIMANT_OUTCOME_RE = re.compile(
    r"Claimant\s+(?P<num>\d+)(?P<verb>"
    r"(?:[^.]*?(?:receive\s+an?\s+award)|"
    r"[^.]*?(?:award\s+application\s+be\s+denied|claim\s+(?:for\s+award\s+)?be\s+denied|"
    r"award(?:s)?\s+(?:are|is)?\s*denied))"
    r")",
    re.IGNORECASE,
)

# Per-claimant award DOLLAR stated in the operative disposition / Conclusion of
# mixed & aggregate orders, e.g.
#   "Claimant 1 ... a current award of more than $1,100,000"
#   "Claimant 2 ... receive an award of over $10,000,000"
#   "Claimants 2, 3, 4, 5 ... joint whistleblower award of over $13,000,000"
# The dollar (with modifier + optional scale word) sits within ~250 chars of the
# "Claimant N" anchor and an award noun. We capture the leading claimant number
# and the dollar so per-claimant attribution can be backfilled on the multi-
# claimant paths (single-claimant path already gets its dollar from the body).
CONCLUSION_CLAIMANT_DOLLAR_RE = re.compile(
    r"Claimants?\s+(?P<num>\d+)"
    r"(?P<between>(?:[^.]{0,250}?))"
    r"award\s+of\s+"
    # modifier word and/or a redaction token may sit between "of" and "$"
    # (e.g. "award of approximately *** $38,000"); none of these change the
    # fact that the $-numeral itself is the stated, non-redacted award figure.
    r"(?:(?:approximately|nearly|almost|over|more\s+than|of)\s+)?"
    r"(?:" + f"(?:{REDACTION_TOKEN.pattern})" + r"\s+)?"
    r"\$(?P<amount>[\d,]+(?:\.\d+)?)"
    r"(?:\s+(?P<scale>million|billion|thousand))?",
    re.IGNORECASE | re.DOTALL,
)


def parse_conclusion_outcomes(raw_text: str) -> dict[int, str]:
    """For mixed orders, the IV. Conclusion section is canonical."""
    m = re.search(
        r"(?:IV\.|V\.|VI\.)\s*\n?\s*Conclusion|\bConclusion\s*\n|Accordingly,\s+it\s+is\s+(?:hereby\s+)?ORDERED",
        raw_text,
    )
    if not m:
        return {}
    tail = raw_text[m.start():]
    out: dict[int, str] = {}
    for cm in CONCLUSION_CLAIMANT_OUTCOME_RE.finditer(tail):
        num = int(cm.group("num"))
        verb = cm.group("verb").lower()
        if "denied" in verb:
            out[num] = "denied"
        elif "receive" in verb or "award" in verb:
            if num not in out:
                out[num] = "awarded"
    return out


def parse_conclusion_dollars(raw_text: str) -> dict[int, float]:
    """Per-claimant award dollar for mixed/aggregate orders.
    Returns {claimant_number: dollar}. Used to backfill award_dollar on the
    multi-claimant paths, where the per-section body parse misses the figure.

    SEC orders state the per-claimant figure in the opening RECOMMENDATION
    ("...('Claimant 1') receive a whistleblower award of more than $900,000...")
    which sits in the preamble, well BEFORE the later 'Conclusion'/'ORDERED'
    anchor — and the ORDERED clause itself usually REDACTS the dollar. So we
    scan the WHOLE text (collapsed to single-spaced) for the 'Claimant N ...
    award of $X' figure. The denial-verb guard on the span between 'Claimant N'
    and 'award of $' prevents attaching a later award $ to a denied claimant.
    Only the first dollar per claimant number is kept (the operative award)."""
    tail = re.sub(r"[\xa0]", " ", raw_text)
    tail = re.sub(r"\s+", " ", tail)
    out: dict[int, float] = {}
    for dm in CONCLUSION_CLAIMANT_DOLLAR_RE.finditer(tail):
        num = int(dm.group("num"))
        if num in out:
            continue
        # guard against matching a denial clause spanning into another claimant's
        # award: require the span between "Claimant N" and "award of $" to not
        # contain a denial verb (so we don't attach a later award $ to a denied N).
        between = dm.group("between").lower()
        if re.search(r"\bdenied\b|\bdeny\b|\bbe\s+denied\b", between):
            continue
        try:
            val = float(dm.group("amount").replace(",", ""))
        except ValueError:
            continue
        scale = (dm.group("scale") or "").lower()
        if scale in _SCALE_MULT:
            val *= _SCALE_MULT[scale]
        elif val < 1000:
            # bare sub-1000 with no scale: not a real per-claimant award $ -> skip
            continue
        out[num] = val
    return out


# Denial-category classifier. Broadened so the dominant
# real-corpus phrasings classify, not only the clean canonical wording. An
# earlier version under-fired on 438 denied rows that DO carry a substantive
# denial_reason_text (e.g. the ubiquitous "did not provide information that led
# to the successful enforcement ..." nexus phrasing, OCR-mangled "infonnation"/
# "info1mation"/"ied"/"helpfiil" spellings, and the Form-TCR / declaration /
# form-and-manner eligibility failures). Patterns are scanned over the WHOLE
# reason text (anchorless) and ordered most-specific -> nexus catch-all last.
# Genuinely procedural-only cover-text ("FINAL ORDER ... became the final
# order ...") and reconsideration-denials carry no substantive reason and
# correctly return None rather than being force-fit.
DENIAL_CATEGORY_PATTERNS = [
    ("frivolous_bar", re.compile(
        r"\bfrivolous\b|lacking a colorable connection|permanently bar",
        re.IGNORECASE,
    )),
    ("untimely", re.compile(
        r"\buntimely\b|after the (?:90-day )?deadline|filed.*after.*deadline|"
        r"more than 90 days|exceeded the 90-day|"
        r"(?:submit|file)[^.]{0,40}within (?:90|120) days|"
        # pre-enactment statutory cutoff (info first given before 2010-07-21)
        r"did not provide info\w* for the first time to the Commission after July 21, 2010",
        re.IGNORECASE,
    )),
    ("voluntary_failed", re.compile(
        r"did not appear to have been .?voluntarily.? provided|voluntary requirement|"
        r"(?:was|were|submission|information)[^.]{0,20}not[^.]{0,12}voluntar|"
        r"not (?:provided|made|submitted) voluntar|"
        r"because of (?:a )?prior (?:request|inquir|demand)|"
        r"(?:after|following) (?:a |the )?(?:governmental |prior )?(?:request|inquiry|demand) (?:from|by|for)|"
        r"before Commission staff directed a request",
        re.IGNORECASE,
    )),
    ("original_information_failed", re.compile(
        r"did not provide original info\w*|info\w* (?:was|that was) not original|"
        r"not original info\w*|does not meet the definition of original info\w*|"
        r"already (?:known to|in the possession of) (?:the )?(?:staff|Commission|Enforcement)|"
        r"provided info\w* that was already known|(?:were|was) duplicative of info\w*|"
        r"submit(?:ting)? (?:their )?info\w*(?:[^.]{0,80})?(?:on (?:a )?Form TCR|on-line|online|through the Commission)|"
        r"(?:on Form TCR|through the Commission s website)[^.]{0,80}(?:did not|which Claimant\s*\d*\s*did not)|"
        r"did not (?:submit|provide|file)[^.]{0,40}(?:Form )?TCR|"
        r"did not provide (?:a )?tip to the Commission|by mailing or faxing a [Ff]orm TCR|"
        r"which Claimant\s*\d*\s*did not do|did not submit info\w* in the form and manner|"
        r"(?:did not|failed to) provide a declaration under penalty of perjury|"
        r"cannot be considered as derived from[^.]{0,30}independent knowledge|"
        r"Tips, Complaints and Referrals[^.]{0,40}disposition|\bdisposition of NF\b|"
        r"failed to submit[^.]{0,40}info\w*|"
        r"required under Exchange Act Rules 21F-9",
        re.IGNORECASE,
    )),
    # nexus catch-all (broadest) — must come LAST so the eligibility/voluntary/
    # timeliness categories above win when they also match.
    ("no_nexus", re.compile(
        r"led to[^.]{0,40}success(?:ful enforcement)?|to the success(?:ful enforcement)?|"
        r"\b(?:did not|does not|do not)\b[^.]{0,60}(?:lead|led|cause|caused|contribute|merit|pertain|relate|impact|bearing|role|assist)|"
        r"\bbearing\b[^.]{0,20}(?:on|at all)|had n0 bearing|no bearing at all|"
        r"(?:did not|does not|do not) (?:cause|caused)[^.]{0,40}(?:Commission|Enforcement staff|the staff|investigation|examination|Covered Action)|"
        r"(?:did not|does not|do not) provide[^.]{0,90}(?:used (?:in|by)|advanced?|advance|impact|role|bearing|helpful|helpfiil|new or useful|assist)|"
        r"info\w*[^.]{0,40}(?:was not used|had no (?:bearing|impact|role)|no bearing)|"
        r"(?:did not|does not) provide[^.]{0,80}(?:investigation staff|investigative staff|investigative stag)|"
        r"Staff (?:does not recall|never received|was unable to locate|was already aware)|"
        r"none of (?:Claimant\s+\d+'?s?\s+)?information(?:\s+(?:was used|helped))?|"
        r"None of Claimant\s+\d+\s+information|"
        r"submitted after the investigation[^.]{0,40}was opened|"
        r"opened the investigation[^.]{0,40}before Claimant|"
        r"separately obtained the evidence|(?:did not|do not): ?(?:a\.? )?cause the Commission|"
        r"not forwarded to staff|provided info\w* that was unrelated|did not receive any info\w* from Claimant|"
        r"no evidence showing that[^.]{0,30}provided info\w*|"
        r"(?:did not|do not) provide (?:the Commission with )?info\w* relating to a possible violation|"
        r"did not provide those materials until after[^.]{0,30}subpoena|"
        r"record does not support any finding|did not arise from the same nucleus|"
        r"not a .?whistleblower.? within the meaning",
        re.IGNORECASE,
    )),
]


def classify_denial_category(section: str) -> str | None:
    # Normalize OCR/quote artifacts so anchorless patterns match real text.
    norm = re.sub(r"[\xa0’‘“”]", " ", section)
    norm = re.sub(r"\s+", " ", norm)
    for cat, pat in DENIAL_CATEGORY_PATTERNS:
        if pat.search(norm):
            return cat
    return None


FACTOR_PRESENCE: dict[str, re.Pattern[str]] = {
    "significance": re.compile(
        r"(?:significance|significantly contributed|significant.{0,30}information|"
        r"prompted (?:the )?(?:opening of an? )?(?:examination|investigation)|"
        r"alerted (?:Commission )?staff to)", re.IGNORECASE,
    ),
    "assistance": re.compile(
        r"(?:continuing (?:cooperation|assistance)|provided ongoing (?:cooperation|assistance)|"
        r"provided (?:significant )?(?:additional )?(?:information and )?assistance|"
        r"communicat(?:ed|ing) with (?:Commission )?staff|"
        r"meeting(?:s)? with (?:Commission )?staff)", re.IGNORECASE,
    ),
    "law_enforcement": re.compile(
        r"(?:law enforcement interest|deterr(?:ing|ence)|programmatic interest|"
        r"high (?:law enforcement )?interest)", re.IGNORECASE,
    ),
    "internal_compliance": re.compile(
        r"(?:internal(?:ly)? report(?:ed|ing)|participation in internal compliance|"
        r"reported (?:internally )?to (?:their |his/her )?supervisor)", re.IGNORECASE,
    ),
    "culpability": re.compile(
        r"(?:culpab(?:le|ility)|participation in the (?:misconduct|violation)|"
        r"benefit(?:ed|ted) financially from the wrongdoing|"
        r"bears? (?:no )?responsibility for the misconduct)", re.IGNORECASE,
    ),
    "delay": re.compile(
        r"(?:unreasonable (?:reporting )?delay|delay(?:ed)? in reporting|"
        r"prompt(?:ly|ness) (?:of )?report|did not unreasonably delay)", re.IGNORECASE,
    ),
    "interference": re.compile(
        r"(?:interfer(?:ed|ence) with internal compliance|interfered with the (?:Company)?'?s? "
        r"internal (?:reporting|compliance))", re.IGNORECASE,
    ),
}

FACTOR_SECTION_HINT_RE = re.compile(
    r"(?:positively assessed (?:the )?following facts|"
    r"In reaching (?:that|this) determination|"
    r"we (?:also )?(?:considered|assessed)|"
    r"Applying the award criteria in Rule 21F-6|"
    r"considered the (?:following )?factors)",
    re.IGNORECASE,
)


def parse_factor_section(section: str) -> tuple[str | None, dict[str, bool]]:
    """Return (factor_section_text, presence_flags).

    Factor-section snippet runs from the hint phrase to the next ORDERED
    clause / footnote anchor, capped at 3000 chars (the longest hand-verified
    factor section in the hand-verified sample is ~2400 chars).
    """
    hint = FACTOR_SECTION_HINT_RE.search(section)
    snippet = None
    if hint:
        start = hint.start()
        cut = re.search(
            r"\bAccordingly\b|\bit is hereby ORDERED\b|\bBy the Commission\b|^\d+\s+(?:See|In assessing)",
            section[start:], re.MULTILINE | re.IGNORECASE,
        )
        end = start + cut.start() if cut else min(len(section), start + 3000)
        snippet = section[start:end].strip()

    presence = {name: bool(pat.search(section)) for name, pat in FACTOR_PRESENCE.items()}
    return snippet, presence


RELATED_ACTION_RE = re.compile(r"\bRelated\s+Action\b", re.IGNORECASE)
COVERED_ACTION_RE = re.compile(r"\bNotice\s+of\s+Covered\s+Action\b", re.IGNORECASE)


# ---- Sanctions extraction ---------------------------------------------------
# SEC award orders almost always REDACT the collected-sanctions total and the
# award-percentage ("equal to *** percent ( *** ) of the monetary sanctions
# collected"), so total_sanctions_collected is by-design mostly absent. The
# prior parser never set total_sanctions_redacted, conflating "redacted" with
# "never looked". We now:
#   (1) flag total_sanctions_redacted=1 when the order references the
#       sanctions-collected linkage but masks the figure/percent with a
#       redaction token;
#   (2) extract the minority of orders that STATE a sanctions/covered-action
#       total ("monetary sanctions totaling $X", "payment of more than $X").
_RED_TOK = f"(?:{REDACTION_TOKEN.pattern})"
# "of the monetary sanctions collected" with a redaction token nearby (the % or
# the $ total is masked). Matches both "*** percent ... monetary sanctions
# collected" and "monetary sanctions collected ... ***".
_SANCTIONS_REDACTED_RE = re.compile(
    _RED_TOK + r"[^.]{0,80}(?:monetary\s+)?sanctions?\s+collected"
    + r"|(?:monetary\s+)?sanctions?\s+collected[^.]{0,80}" + _RED_TOK
    + r"|" + _RED_TOK + r"\s*percent\b",
    re.IGNORECASE,
)
# NOTE on the collected-sanctions DOLLAR total (deliberately NOT extracted):
# SEC award orders use three overlapping "$ + sanctions/payment" phrasings that
# a regex cannot safely disambiguate, so extracting a total here produced
# systematic false positives and is intentionally omitted:
#   (a) statutory eligibility THRESHOLD — "led the Commission to obtain monetary
#       sanctions totaling more than $1,000,000" (the >$1M 17 CFR 240.21F-3 floor,
#       NOT the actual collected total; appears verbatim in most orders);
#   (b) the AWARD payment to the claimant — "which would result in a payment of
#       more than $X" (this is the bounty, not the sanctions pool);
#   (c) the genuine collected-sanctions/covered-action total — rare and almost
#       always REDACTED ("equal to *** percent ( *** ) of the monetary sanctions
#       collected").
# Because (a) and (b) are indistinguishable from (c) by surface pattern, we only
# emit the REDACTION FLAG below (an unambiguous, safe signal) and leave
# total_sanctions_collected as the by-design-absent NULL. The honest column
# semantics: "redacted=1" means the sanctions figure exists but is masked;
# total_sanctions_collected stays NULL (genuinely not recoverable from text).


def parse_sanctions(raw_text: str) -> tuple[float | None, bool]:
    """Return (total_sanctions_collected, total_sanctions_redacted).

    total_sanctions_collected is intentionally NOT extracted (see the note
    above — the $-figure phrasings conflate the statutory >$1M threshold, the
    award payment, and the genuine collected total, so any extracted value is
    unsafe). We only flag total_sanctions_redacted=1 when the order references
    the 'of the monetary sanctions collected' linkage but masks the figure or
    percent with a redaction token — distinguishing 'redacted' from 'never
    looked'.
    """
    redacted = bool(_SANCTIONS_REDACTED_RE.search(raw_text))
    return None, redacted


def _extract_denial_reason_text(section: str) -> str:
    """Extract the substantive denial reasoning paragraph, capped at 1500 chars.

    1500-char cap is empirical: hand-verified denial reasons in the sample
    averaged ~800 chars; the longest was 1420. A 1500 ceiling lets the
    full reasoning through without dragging in the next section.
    """
    collapsed = re.sub(r"[\xa0\s]+", " ", section).strip()
    if len(collapsed) < 50:
        return section[:1500]
    triggers = [
        "did not provide information", "Claimant did not provide",
        "Claimants did not provide", "Claimant.{0,30} did not provide",
        "Staff does not recall", "Claimant.{0,3}s information",
        "did not lead to", "untimely", "is hereby ORDERED that", "for the reasons",
    ]
    for t in triggers:
        m = re.search(t, collapsed, re.IGNORECASE)
        if m:
            return collapsed[m.start() : m.start() + 1500]
    return collapsed[:1500]


# ============================================================
# Top-level parse
# ============================================================

def parse_order(
    raw_text: str,
    cover_text: str,
    doc_type: str,
    listing_aggregate: bool,
) -> ParsedOrder:
    """Build a ParsedOrder from raw extracted text + listing metadata."""
    order = ParsedOrder()

    # Cover identifiers: try the cover page first; if empty, try the full text.
    rel, fil, ref = parse_cover(cover_text)
    if not rel:
        m = RELEASE_RE.search(raw_text)
        if m:
            rel = m.group(1)
    if not fil:
        m = FILE_NO_RE.search(raw_text)
        if m:
            fil = m.group(1)
    if not ref:
        m = REFERENCE_RE.search(raw_text)
        if m:
            ref = m.group(1)
    order.release_number = rel
    order.file_number = fil
    order.reference_number = ref

    order.has_related_action = bool(RELATED_ACTION_RE.search(raw_text))
    order.covered_action_count = max(1, len(COVERED_ACTION_RE.findall(cover_text)))

    # Sanctions: stated total (minority) vs by-design-redacted majority.
    sanc_total, sanc_redacted = parse_sanctions(raw_text)
    order.total_sanctions_collected = sanc_total
    order.total_sanctions_redacted = sanc_redacted

    joint, joint_n = is_joint_unit(raw_text)
    order.joint_claimant_unit = joint

    # Compute the claimant-section split up front so the doc-level-joint
    # decision can use whether the doc actually enumerates multiple claimant
    # units as its discriminator.
    sections = split_claimant_sections(raw_text, listing_aggregate)

    # Doc-level joint collapse — emit ONE "Joint Claimants" row for the whole
    # document — is correct ONLY when the document is a SINGLE award unit that
    # happens to be jointly held by co-whistleblowers (e.g. 34-90054,
    # 34-89912 [single label]; 34-100392, 34-100385 [plural label but still one
    # joint unit]). Two signatures, combined:
    #
    #   (a) The listing classified the PDF as a SINGLE order. Single-labelled
    #       joint awards (34-90054, 34-89912, final-order-04072026) collapse —
    #       even though their reasoning text references many "Claimant N", the
    #       award itself is one joint unit. (split_claimant_sections only fires
    #       its `As to Claimant N,` / header paths for listing_aggregate=True,
    #       but its lettered-OUTLINE path is label-independent and would
    #       over-split a long single joint order, so we do NOT trust the split
    #       count for single-labelled docs — the label is authoritative.)
    #
    #   (b) The listing said AGGREGATE but the splitter finds NO distinct
    #       claimant sections (a single unnumbered [None] section). Those are
    #       the plural-labelled single joint awards (34-100392, 34-100385):
    #       the PDF names only "Joint Claimants", never "Claimant 1 ... As to
    #       Claimant 2", so there is exactly one unit.
    #
    # When the listing says AGGREGATE and the splitter finds >=2 distinct
    # claimant sections, the document holds MULTIPLE claimant units, only SOME
    # of which are joint (e.g. 34-99230 = Claimant 1, Claimant 2, joint(3,4);
    # 34-102901 = Claimant 2,3,4,5 + joint(6,7,8) + joint(9,10)). Collapsing
    # those to a single joint row would LOSE the distinct claimants — so we
    # fall through to the per-section splitter, which detects joint-ness PER
    # claimant section.
    single_unit_doc = (not listing_aggregate) or (len(sections) <= 1)
    if joint and single_unit_doc:
        c = ParsedClaimant(
            claimant_label="Joint Claimants",
            claimant_number=None,
            is_joint_unit=True,
            joint_member_count=joint_n,
        )
        c.outcome = classify_claimant_outcome(raw_text, doc_type)
        # Denied/barred claimant received NO award, so any $/% in their
        # section is a SANCTIONS figure (the 21F-16 >$1M covered-action threshold,
        # total disgorgement/penalties, etc.), NOT an award -> keep NULL.
        lo, hi, red = parse_award_pct(raw_text)
        d, dred, basis = parse_award_dollar(raw_text)
        if c.outcome in ("denied", "barred"):
            lo = hi = None
            d = basis = None
            dred = False
            red = False
        c.award_pct_low = lo
        c.award_pct_high = hi
        c.award_pct_redacted = red
        c.award_dollar = d
        c.award_dollar_redacted = dred
        c.award_dollar_basis = basis
        if c.outcome in ("denied", "barred"):
            c.denial_category = classify_denial_category(raw_text)
            c.denial_reason_text = _extract_denial_reason_text(raw_text)
        fst, presence = parse_factor_section(raw_text)
        c.factor_section_text = fst
        c.factor_significance_present = presence["significance"]
        c.factor_assistance_present = presence["assistance"]
        c.factor_law_enforcement_present = presence["law_enforcement"]
        c.factor_internal_compliance_present = presence["internal_compliance"]
        c.factor_culpability_present = presence["culpability"]
        c.factor_delay_present = presence["delay"]
        c.factor_interference_present = presence["interference"]
        c.raw_section_start_char = 0
        c.raw_section_end_char = len(raw_text)
        order.claimants = [c]
        order.aggregate_award_pct_low = lo
        order.aggregate_award_pct_high = hi
        order.aggregate_award_pct_redacted = red
        order.aggregate_award_dollar = d
        order.aggregate_award_dollar_redacted = dred
        order.total_claimant_count_in_doc = 1
    else:
        # `sections` was computed above the doc-level-joint decision.
        conclusion_outcomes = parse_conclusion_outcomes(raw_text) if doc_type == "mixed" else {}
        # Per-claimant award dollars from the Conclusion/disposition. On mixed &
        # award_aggregate orders the per-claimant body section often does NOT
        # restate the dollar (it lives only in the operative "Claimant N ...
        # award of $X" clause), so backfill from here when the section parse
        # comes back NULL. (affects ~99 awarded multi-claimant rows otherwise NULL.)
        conclusion_dollars = (
            parse_conclusion_dollars(raw_text)
            if doc_type in ("mixed", "award_aggregate")
            else {}
        )

        for num, start, end, section in sections:
            label = f"Claimant {num}" if num is not None else "Claimant"
            # Per-section joint detection: in an aggregate doc, an individual
            # claimant section may itself describe a joint unit (two+ co-WBers
            # sharing one award, e.g. the "(Claimant 4) [is itself] joint
            # claimants" unit in 34-97601). Detect joint language scoped to
            # this section. Doc-level joint collapse does NOT run for aggregate
            # docs, so this is the only place joint-ness is recorded for them.
            sec_joint, sec_joint_n = is_joint_unit(section)
            c = ParsedClaimant(
                claimant_label=label, claimant_number=num,
                is_joint_unit=sec_joint,
                joint_member_count=(sec_joint_n or None) if sec_joint else None,
            )
            if doc_type == "mixed" and num is not None and num in conclusion_outcomes:
                c.outcome = conclusion_outcomes[num]
            else:
                c.outcome = classify_claimant_outcome(section, doc_type)
            # Denied/barred -> no award, so $/% is a
            # sanctions figure, not an award -> NULL.
            lo, hi, red = parse_award_pct(section)
            d, dred, basis = parse_award_dollar(section)
            if c.outcome in ("denied", "barred"):
                lo = hi = None
                d = basis = None
                dred = False
                red = False
            # Backfill per-claimant award dollar from the Conclusion clause when
            # the section parse missed it (multi-claimant attribution gap).
            if (
                d is None
                and not dred
                and c.outcome == "awarded"
                and num is not None
                and num in conclusion_dollars
            ):
                d = conclusion_dollars[num]
                basis = "conclusion_clause"
            c.award_pct_low = lo
            c.award_pct_high = hi
            c.award_pct_redacted = red
            c.award_dollar = d
            c.award_dollar_redacted = dred
            c.award_dollar_basis = basis
            if c.outcome in ("denied", "barred"):
                c.denial_category = classify_denial_category(section)
                c.denial_reason_text = _extract_denial_reason_text(section)
            fst, presence = parse_factor_section(section)
            c.factor_section_text = fst
            c.factor_significance_present = presence["significance"]
            c.factor_assistance_present = presence["assistance"]
            c.factor_law_enforcement_present = presence["law_enforcement"]
            c.factor_internal_compliance_present = presence["internal_compliance"]
            c.factor_culpability_present = presence["culpability"]
            c.factor_delay_present = presence["delay"]
            c.factor_interference_present = presence["interference"]
            c.raw_section_start_char = start
            c.raw_section_end_char = end
            order.claimants.append(c)
        order.total_claimant_count_in_doc = len(sections)

    order.awarded_claimant_count = sum(1 for c in order.claimants if c.outcome == "awarded")
    order.denied_claimant_count = sum(
        1 for c in order.claimants if c.outcome in ("denied", "barred")
    )

    # ============================================================
    # Disposition-enumeration under-capture detector.
    #
    # The header-based splitter (`As to Claimant N` / lettered outline / `Claimant
    # N\n`) misses claimants enumerated ONLY in the operative disposition ("ORDERED
    # that the award applications of Claimant 2, ... Claimant 10 ... are denied") or
    # grouped as a joint range ("joint claimants Claimant 6, 7, 8"). When that
    # happens we silently emit fewer rows than the order actually adjudicates (e.g.
    # 34-102901: emitted [2,3,6], truly 2-10) — the exact never-silently-drop
    # anti-pattern. We DETECT it here and flag the order for review instead of
    # letting it pass clean.
    #
    # Compare the distinct `Claimant N` integers inside the final ORDERED ...
    # (denied|granted|dismissed|barred) disposition clause(s) (ranges expanded)
    # against the claimant_numbers we emitted (a joint unit covers its member span).
    adjudicated = _disposition_claimant_integers(raw_text)
    emitted_numbers: set[int] = set()
    for c in order.claimants:
        if c.claimant_number is not None:
            emitted_numbers.add(c.claimant_number)
            if c.is_joint_unit and c.joint_member_count and c.joint_member_count >= 2:
                emitted_numbers.update(
                    range(c.claimant_number, c.claimant_number + c.joint_member_count)
                )
    missing_adjudicated = sorted(adjudicated - emitted_numbers)
    if missing_adjudicated:
        order.warnings.append(
            "disposition_undercapture: ORDERED clause adjudicates Claimant(s) "
            f"{missing_adjudicated} not emitted as rows (header split found "
            f"{sorted(emitted_numbers)}); needs_review"
        )

    # Magnitude sanity gate: a real SEC award is never < $1,000.
    # An 'awarded' row with award_dollar < 1000 is the dropped-multiplier
    # signature (the scale word was redacted/displaced past parse_award_dollar's
    # recovery window). Flag for review rather than ship an award understated by
    # ~1,000,000x. parse_award_dollar already nulls the recoverable cases; this
    # catches anything that still slips through.
    for c in order.claimants:
        if c.outcome == "awarded" and c.award_dollar is not None and c.award_dollar < 1000:
            order.warnings.append(
                f"award_magnitude_implausible: {c.claimant_label} award_dollar="
                f"{c.award_dollar} (< $1000); likely dropped scale word; needs_review"
            )

    return order


# Disposition-clause claimant enumerator used by the under-capture detector in
# parse_order(). Detects claimants named only in the operative ORDERED disposition.
_DISPOSITION_CLAUSE_RE = re.compile(
    r"ORDERED\s+that[^.]{0,1200}?(?:are|is|be)\s*,?\s+"
    r"(?:and\s+(?:it|they)\s+hereby\s+(?:is|are),?\s+)?(?:hereby\s+)?"
    r"(?:denied|granted|dismissed|barred)",
    re.IGNORECASE,
)
_DISPOSITION_RANGE_RE = re.compile(
    r"Claimants?\s+(\d+)\s*(?:-|‐|‑|‒|–|—|―|through|to)\s*(\d+)",
    re.IGNORECASE,
)
_DISPOSITION_SINGLE_RE = re.compile(r"Claimant\s+(\d+)", re.IGNORECASE)


def _disposition_claimant_integers(raw_text: str) -> set[int]:
    """Distinct Claimant integers named inside the operative ORDERED disposition
    clause(s), with `Claimants A-B` ranges expanded. Empty set when no disposition
    clause matches (e.g. award-only orders whose ORDERED clause says 'shall receive
    an award' — those are covered by the header/section split path)."""
    nums: set[int] = set()
    for m in _DISPOSITION_CLAUSE_RE.finditer(raw_text):
        clause = m.group(0)
        for rm in _DISPOSITION_RANGE_RE.finditer(clause):
            a, b = int(rm.group(1)), int(rm.group(2))
            if 0 < a <= b <= a + 60:
                nums.update(range(a, b + 1))
        for sm in _DISPOSITION_SINGLE_RE.finditer(clause):
            nums.add(int(sm.group(1)))
    return nums


_DOC_TYPE_TO_DOC_TYPE_DOC = {
    "award_single": "award_determination",
    "award_aggregate": "award_determination",
    "denial_single": "denial_determination",
    "denial_aggregate": "denial_determination",
    "barring": "denial_determination",
    "mixed": "mixed_determination",
}


def map_doc_type_to_documents_doc_type(doc_type: str) -> str:
    """Translate the 6 SEC doc types to the SEC table's doc_type label.

    Raises ValueError on unknown input -- we never silently default to
    'denial_determination'.
    """
    if doc_type not in _DOC_TYPE_TO_DOC_TYPE_DOC:
        raise ValueError(f"unknown SEC doc_type: {doc_type!r}")
    return _DOC_TYPE_TO_DOC_TYPE_DOC[doc_type]


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    from .extract import extract

    if len(sys.argv) < 3:
        print("Usage: python parse.py <pdf_path> <doc_type>", file=sys.stderr)
        print("  doc_type in {award_single, award_aggregate, denial_single, denial_aggregate, mixed, barring}", file=sys.stderr)
        sys.exit(2)

    pdf_path = Path(sys.argv[1])
    doc_type = sys.argv[2]
    listing_aggregate = doc_type.endswith("aggregate") or doc_type == "mixed"

    er = extract(pdf_path, allow_ocr=True)
    po = parse_order(er.raw_text, er.cover_page_text, doc_type, listing_aggregate)

    print(json.dumps({
        "path": str(pdf_path),
        "release_number": po.release_number,
        "file_number": po.file_number,
        "reference_number": po.reference_number,
        "doc_type": doc_type,
        "joint": po.joint_claimant_unit,
        "claimant_count": po.total_claimant_count_in_doc,
        "awarded_count": po.awarded_claimant_count,
        "denied_count": po.denied_claimant_count,
        "claimants": [
            {
                "label": c.claimant_label, "number": c.claimant_number,
                "outcome": c.outcome, "is_joint": c.is_joint_unit,
                "joint_n": c.joint_member_count,
                "award_pct_low": c.award_pct_low,
                "award_pct_redacted": c.award_pct_redacted,
                "award_dollar": c.award_dollar,
                "denial_category": c.denial_category,
            }
            for c in po.claimants
        ],
    }, indent=2))
