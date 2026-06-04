# SEC Office of the Whistleblower

The largest and most mature federal whistleblower program. Built into this repo as the gold-standard comparator: it has the most published case-level data, the longest history, and the cleanest discovery surface. Everything you need to understand the SEC arm of the project is in this doc.

---

## Program

The SEC Office of the Whistleblower administers the bounty program under **Dodd-Frank Section 922**, codified at **15 USC 78u-6**, with implementing rules in **17 CFR Part 240, Rule 21F**. Whistleblowers who voluntarily provide original information leading to a successful enforcement action receive **10-30% of monetary sanctions collected** when sanctions exceed $1M. Awards are paid from the **SEC Investor Protection Fund**, which has a **$300M self-replenishing statutory deposit cap**: under 15 USC 78u-6(g)(3), collected monetary sanctions flow into the Fund unless its balance already exceeds $300,000,000, so the Fund refills itself from enforcement proceeds with no congressional appropriation. CFTC's Customer Protection Fund instead uses a **deposit-trigger** mechanism that gates whether sanctions may be deposited at all, which is the real structural contrast and the source of CFTC's funding volatility (see `cftc.md`).

First award: August 2012. As of FY2024: approximately **$2.2B+ distributed to 444 individuals** since inception. Annual award dollars collapsed in FY2025: the SEC awarded over **$255M to 47 individuals in FY2024** but only about **$60M to 48 individuals in FY2025** - a sharp single-year drop in dollars awarded even as the recipient count held roughly flat.

The award percentage where it falls inside 10-30% is determined by the **Rule 21F-6 factors**:

| Factor | Direction | Rule cite |
|---|---|---|
| Significance of information | positive | 21F-6(a)(1) |
| Assistance provided | positive | 21F-6(a)(2) |
| Law enforcement interest | positive | 21F-6(a)(3) |
| Participation in internal compliance | positive | 21F-6(a)(4) |
| Culpability | negative | 21F-6(b)(1) |
| Unreasonable reporting delay | negative | 21F-6(b)(2) |
| Interference with internal compliance | negative | 21F-6(b)(3) |

These factors structure the SEC's order text and shape the parsing surface (see "Data shape" below).

**Rule 21F-6(c) presumptive maximum.** Where the statutory maximum award for the covered action and any related actions is $5M or less and none of the Rule 21F-6(b) negative factors (culpability, unreasonable reporting delay, interference with internal compliance) are present, Rule 21F-6(c) presumes the SEC pays the full 30% statutory maximum. Historically ~75% of SEC awards are $5M or less, so the presumption reaches roughly three-quarters of awarded claimants. This is the SEC analog to a presumptive award ceiling keyed to a dollar threshold.

The single SEC-issued doc per matter is the **final order** signed by the Commission staff. There is also a category of **Order Barring Claimant** under Rule 21F-8(e) - permanent program ban for claimants who file repeated frivolous applications. Three such orders exist in the corpus; they are a distinct outcome from a regular denial.

---

## Data source

**Canonical URL** (the only discovery mechanism that works):

```
https://www.sec.gov/enforcement-litigation/whistleblower-program/final-orders-whistleblower-award-determinations
```

This is **server-rendered HTML** with a `<table>` of class `pr-list-page-row`, three columns: month-year, anchor date, link to PDF. Verified (2026-05-28): raw `fetch(location.href)` returns full HTML (status 200, ~1.2 MB body) with all PDF anchors in the initial DOM. No pagination, no JS execution needed; one GET retrieves everything.

**Live volume:** **1,016 unique PDF URLs** as of 2026-05-28. SEC adds ~4-9 new orders per month, so this number drifts upward; the pipeline is idempotent and periodic re-runs pick up new docs.

**Access:** `httpx.AsyncClient` GET with a User-Agent that includes a real name and contact email (e.g. `fincen-whistleblower-analysis [<your-contact-email>]`). SEC enforces this; missing UA returns 403. SEC also rate-limits and will return 403 "Request Rate Threshold Exceeded" - the shared `pipeline/http_client.py` semaphore + tenacity backoff handles cool-down.

**EFTS does not index whistleblower orders.** The EDGAR Full-Text Search API at `efts.sec.gov` indexes EDGAR filings (10-Ks, 8-Ks, S-1s, etc.) but **does not index SEC administrative releases like whistleblower determination orders**. The listing page above is the only discovery path.

### Annual report aggregates

13 fiscal years (FY2012-2024) of program-level statistics come from the **SEC annual reports** published by the Office of the Whistleblower. These give per-FY award counts, dollar totals, tip volumes, processing times. They're the per-FY ground truth for completeness checks.

### Validation/cross-reference

- **SEC annual reports** - the official per-FY counts.
- **KKC Law index** at `kkc.com/sec-whistleblower-award-orders/` - a third-party listing of SEC orders, useful as an independent count check.
- **GAO-26-107650, Table 3** - SEC award recipients FY2020-2024: 39, 116, 104, 68, 47.

---

## PDF URL patterns and listing labels

Five distinct PDF URL shapes appear in the wild:

| Pattern | Example | Notes |
|---|---|---|
| `34-{RELEASE}.pdf` | `34-97658.pdf` | Exchange Act release numbered orders (most common, ~58% of corpus). Page-1 header always carries `Release No.` and `File No.` |
| `fo-{DATE}.pdf` / `fo{DATE}.pdf` | `fo-05212026.pdf`, `fo05112026.pdf` | Newer final orders. No release/file number on page 1; instead carries a date "Reference No." |
| `denial-order{s}-{DATE}.pdf` | `denial-orders-103125.pdf` | Denial orders (singular = one-claimant; plural = aggregate multi-claimant) |
| `{DATE}.pdf` / `{YYYY-NN}.pdf` | `2024-03.pdf` | Date-based |
| Trailing `_0`, `_1`, `_2` suffix | `fo-04092026-final_0.pdf` | Drupal slug-uniqueness suffixes - these are **canonical**, not versioning artifacts (the bare URL doesn't exist as a parallel copy) |

The listing's anchor label tells us doc-type and single-vs-aggregate **without opening the PDF**. Label distribution from the live listing (1,016 PDFs, 2026-05-28):

| Listing label | Count | Maps to |
|---|---:|---|
| Denial Order (PDF) / Denial order | 506 | single-claimant denial |
| Award Order (PDF) | 238 | single-claimant award |
| Denial Orders (PDF) | 177 | aggregate denial |
| Award Orders (PDF) | 55 | aggregate award |
| Award and Denial Orders (PDF) | 30 | mixed |
| Award and Denial Order (PDF) | 6 | mixed |
| Order Barring Claimant (PDF) | 3 | bar-and-deny |

This label is **load-bearing for classification.** Filename prefixes don't reliably distinguish singular from plural (single-claimant vs. aggregate), and PDF body-text detection misfires on multi-claimant aggregates where individual sections can look like single denials or awards. The listing label is the canonical doc-type signal; PDF body cross-check is defense in depth but never overrides the label silently.

---

## Data shape - what varies between PDFs

Reading 13 hand-picked PDFs spanning 2012-2026 surfaced six dimensions of variation that the parser has to handle. These are the heterogeneity classes that govern the schema:

### Claimant enumeration - five distinct shapes

1. **Single Claimant, anonymous.** Literal `Claimant` (no number). Common in earliest 2012-2014 awards (e.g., `34-67698.pdf`, `34-72727.pdf`).
2. **Joint Claimants treated as one award unit.** Two or more claimants jointly awarded one bounty percentage, then split between them (often 50/50). Referenced as `Joint Claimants` or `Claimant 1` and `Claimant 2` with explicit "treating jointly" language. Examples: `34-90054.pdf`, `34-100385.pdf`, `34-100392.pdf`, `34-89912.pdf`. The 50% in this construct is the inter-claimant split, not the bounty rate. The parser emits ONE row with `is_joint_unit=1` and `joint_member_count=N`; the 50% is metadata, never written as `award_pct`.
3. **Multi-claimant aggregate, contiguous.** Denial/award lists `Claimant 1`, `Claimant 2`, `Claimant 3` in sequence with `As to Claimant N,` section headers (e.g., `denial-orders-102025.pdf`).
4. **Multi-claimant aggregate, non-contiguous.** Same section headers, but numbering skips: e.g., `denial-orders-103125.pdf` has Claimants `2, 3, 4, 6, 7, 9` (the missing numbers went to award orders elsewhere or already-final preliminary determinations). Six rows emitted; the splitter handles the non-contiguous numbering.
5. **Mixed order, outlined sections.** Formal `III. Analysis / A. Claimant 1 / B. Claimant 2 / C. Claimant 4 / D. Claimant 3` outline (e.g., `award-and-denial-orders-32723.pdf`). Some claimants awarded, some denied. Each claimant's outcome is parsed independently.

The splitter applies strategies in order: joint detection first, then `As to Claimant N` section headers, then outline form, then single-claimant fallback. Strategy selection is driven by the listing label (aggregate vs. single) and the body content; never silent.

### Cover-page identifiers (release/file/reference numbers)

PDF URL pattern determines which identifiers appear on page 1:

- **`34-RELEASE` pattern:** page 1 starts `UNITED STATES OF AMERICA / Before the / SECURITIES AND EXCHANGE COMMISSION / SECURITIES EXCHANGE ACT OF 1934 / Release No. {N} / {DATE} / WHISTLEBLOWER AWARD PROCEEDING / File No. {YYYY-NN}`. Both `release_number` and `file_number` populate.
- **`fo-*` and `denial-order*` patterns:** no Release No. on page 1; instead starts `FINAL ORDER - THIS PRELIMINARY [SUMMARY] DETERMINATION/DISPOSITION BECAME THE FINAL ORDER OF THE COMMISSION ON {DATE} PURSUANT TO RULE 21F-{10(f)|18(b)(4)} OF THE SECURITIES EXCHANGE ACT OF 1934`. The "Reference No." here is a date string (e.g., `10202025`), not a release number.

`release_number` and `file_number` are nullable; the schema captures `reference_number` as a separate column for aggregate-denial-style identifiers. Fill rates at corpus scale: `release_number` ~48.9%, `file_number` ~47.7%, `reference_number` ~2.1% (the modern aggregate-denial subset).

### Redaction markers - three forms

| Marker | Source | Notes |
|---|---|---|
| `***` | post-2018 SEC redaction style | Frequently surrounded by `percent ( %)` and similar boilerplate; PyMuPDF returns the asterisks as separate text objects |
| Literal `Redacted` | older vintage (2014-) | Sometimes `Redacted [Redacted]` |
| Word-split `Reda\ncted` | redaction-box-bisecting-word artifacts | The PyMuPDF line-break artifact. Parser treats `Reda\s*cted` as equivalent |

Any field-extraction regex (award percentage, dollar, sanctions) must tolerate all three forms and flag the field as `*_redacted=1` if any marker appears in the immediate window around the field. The `redactions` table captures all occurrences keyed to surrounding text.

### Award percentage extraction

The bounty percentage, where extractable, appears as one of:

- `thirty percent (30%)` - words + numerals
- `30% of the monetary sanctions`
- Both forms when joint claimants are individually paid (`pay each of them individually 50% of their joint award`)

The third form is the trap: the `50%` is the inter-claimant split of a joint award, not the bounty rate. The parser anchors on `\bN\s*(?:%|percent)\s+of\s+the\s+(?:monetary|amounts|total)\s+(?:sanctions|collected|sanctions\s+collected)` or the words+numerals form, rejects values outside the 10-30 statutory range, excludes lines containing `joint`/`individually`/`each of them`, and treats `***` near `percent` as `award_pct_redacted=1`. At corpus scale, **24.3% of awarded claimants (74/304) have an extractable `award_pct_low`**; the remainder are genuinely redacted with `***`. The joint-aware extractor produces ~9.7% raw fill (33/340 awarded) with 73.2% redaction-flag rate on the remainder.

### Rule 21F-6 factor language - three paradigms

1. **Inline narrative (most common).** `(i) Claimants' tip alerted staff to the underlying conduct... (ii) Claimants provided specific and detailed information...`. Four positive factors present but not labeled. (Example: `34-90054.pdf` page 2.)
2. **Footnote citation boilerplate.** The order footnotes the seven factors verbatim from Rule 21F-6. This is template text, **not** the claimant's factor analysis - the parser must not pick this up as evidence of factor consideration.
3. **Section-headed bullets (only in mixed/long orders).** Formal `A. Claimant 1 / 1. Award Analysis / 2. Request for Reconsideration` outline, with factors inline within Award Analysis.

Populating dedicated per-factor columns by free-text regex is fragile - there's no clean way to distinguish "factor not discussed" from "regex missed it." The schema captures **`factor_section_text`** as a raw blob per claimant plus **seven `factor_*_present` booleans** (one per Rule 21F-6 sub-factor). Boolean presence is reliably extractable (~85% recall on awarded claimants); granular per-factor content is handled by LLM-augmented extraction via `01grab/sec/llm_schema.py`.

### Denial reasoning - three categories

Denials cluster around three rationales, each with distinct boilerplate:

- **`no_nexus`** - "Information did not lead to enforcement." Cites Section 21F(b)(1), Rule 21F-3(a)(2)/(3), Rule 21F-4(c)(1). `Claimant N's information was not used... had no impact on... Staff does not recall receiving or reviewing...`. Most common denial reason.
- **`untimely`** - Form WB-APP filed >90 days after Notice of Covered Action. Cites Rule 21F-10(b). Rule 21F-8(a) "extraordinary circumstances" exception sometimes invoked.
- **`frivolous_bar`** - Rule 21F-8(e). The Order Barring Claimant subset.

The schema's `denial_category` is enum-valued; `denial_reason_text` keeps the full paragraph. Other denial subtypes (`voluntary_failed`, `original_information_failed`, `other`) appear in the long tail.

### Extraction reliability - three failure modes

Real PDFs in the corpus exhibit three distinct extraction failures:

| Mode | Symptom | Heuristic | Mitigation |
|---|---|---|---|
| Truly scanned (raster) | `text_len == 0` on a page with one or more images | `chars_per_page < 50` | OCR fallback (easyocr) |
| Broken CMap (off-by-one shift) | `text_len < 100`, content is shifted-ASCII gibberish | regex `[3-9 ][A-Z ]+` repeating + `chars_per_page < 100` | OCR fallback |
| Partial scanned (mixed) | page 1 image-only, page 2+ extractable | per-page char ratio dispersed | OCR fallback for image-only pages, keep extractable pages |

The parser does per-page checks: any page with fewer than 50 chars OR matching the broken-CMap signature gets OCR'd; the rest of the document keeps its text-layer text. This adds CPU cost but is the only path to handle mixed PDFs (mode 3) correctly. At corpus scale, 7 of 911 docs (0.8%) contain `\x13`-`\x1c` control characters from broken-CMap fonts, and 206 docs (~22.7%) return empty strings from PyMuPDF on at least one page; the per-page heuristic catches both classes.

### Date inference

Every listing row has an explicit anchor date (e.g., `Sept. 30, 2020`). The discover step captures the date from the listing table; filename date parsing is a defensive secondary check. Filename-only inference is unreliable for `denial-order-*` and `owb-order-*` patterns, which is why the listing anchor is authoritative.

### Drupal slug suffixes - canonical, not versioning

About 20 PDFs in the listing have `_0` / `_1` / `_2` suffixes (e.g., `fo-04092026-final_0.pdf`). These are Drupal slug-uniqueness artifacts and are the canonical URL - the bare URL without suffix doesn't exist as a parallel copy. The downloader treats them as distinct.

A few PDFs on disk are not in the live listing - these are superseded versions the SEC removed from the listing but didn't delete from the filesystem. Discovery should not re-fetch these.

---

## Schema

The SEC arm uses two standalone tables. Agency tables are NOT joined through a shared `documents` envelope; the per-agency shape is first-class. Shared record-keeping fields (`source_url`, `pdf_sha256`, `ingested_at` as ISO-8601, `extraction_method`, `extraction_version`) live on every table for cross-agency consistency, but the schema reflects what SEC orders actually look like.

> **Regenerated from live `PRAGMA table_info` against the shipped `02build/wb.db` (2026-05-29).** The two tables below are the *actual* columns in the DB, in storage order. Several columns described in earlier drafts of this doc (`order_id`, `single_or_aggregate`, `order_date`/`doc_type`/`pdf_url`/`raw_text`/`cover_page_text`/`parse_warnings` on `sec_orders`) do **not** exist in the shipped DB and have been removed. Note in particular: `sec_orders` is keyed on **`source_id` (TEXT PK)**, not an integer `order_id`; the document-level metadata (`pdf_url`, `doc_type`, `document_date`, `fiscal_year`, `raw_text`, `extraction_method`, `page_count`) lives on **`sec_claimants`**, not `sec_orders`. Join `sec_claimants.source_id = sec_orders.source_id`.

### `sec_orders` - one row per PDF (1,011 rows)

| Column | Type | Source | Fill / notes |
|---|---|---|---|
| `source_id` | TEXT **PRIMARY KEY** | PDF URL stem | 100% (the join key) |
| `release_number` | TEXT | page-1 `Release No. \d+` | ~48.9% (`34-*` URL pattern only) |
| `file_number` | TEXT | page-1 `File No. \d+-\d+` | ~47.7% (same) |
| `reference_number` | TEXT | aggregate-denial body `Reference No. \d+` | ~2.1% (modern aggregate denials) |
| `total_claimant_count_in_doc` | INTEGER | parse `Claimant N` enumeration + joint detection | ~98% |
| `awarded_claimant_count` | INTEGER | sum where `outcome='awarded'` | 100% |
| `denied_claimant_count` | INTEGER | sum where `outcome='denied'` | 100% |
| `joint_claimant_unit` | INTEGER | 1 if "treated jointly", else 0 | 100% |
| `aggregate_award_pct_low` | REAL | parsed bounty percent (low) | sparse (rest redacted) |
| `aggregate_award_pct_high` | REAL | parsed bounty percent (high) | sparse |
| `aggregate_award_pct_redacted` | INTEGER | 1 if `***` or `Redacted` near pct | 100% populated (0/1) |
| `aggregate_award_dollar` | REAL | "approximately $X" / "nearly $X" | partial |
| `aggregate_award_dollar_redacted` | INTEGER | 1 if dollar redacted | 100% populated |
| `total_sanctions_collected` | REAL | "$X in monetary sanctions" | **0% — never populated (see note below)** |
| `total_sanctions_redacted` | INTEGER | 1 if sanctions redacted | **0% flagged — all 1,011 rows = 0 (see note below)** |
| `has_related_action` | INTEGER | "Related Action" keyword | 100% populated |
| `related_action_description` | TEXT | related-action text | partial |
| `covered_action_count` | INTEGER | distinct "Notice of Covered Action" mentions | 100% populated |
| `redaction_count` | INTEGER | redaction markers counted | 100% |
| `needs_review` | INTEGER | edge-case flag | 100% |
| `ingested_at` | TEXT ISO NOT NULL | DEFAULT now | 100% |
| `updated_at` | TEXT ISO NOT NULL | DEFAULT now | 100% |

> **`total_sanctions_collected` / `total_sanctions_redacted` are by-design absent.** Verified against the shipped DB: `total_sanctions_collected` is populated on **0 of 1,011** orders, and `total_sanctions_redacted=1` on **0** rows (all 1,011 hold `0`). SEC award orders almost always redact the sanctions total *and* the award-percentage linkage (e.g. `34-95490`: "award of approximately $70,000, equal to *** percent ( *** ) of the monetary sanctions collected"), so the collected-sanctions figure is genuinely not derivable for the large majority. A *minority* of orders do state a floor (e.g. `34-93118` "monetary sanctions totaling more than $1 million"; `34-93465`; `34-102023`) — these were never extracted. **Do not treat `total_sanctions_collected` as a usable field; do not infer "0 sanctions". The `total_sanctions_redacted` flag currently does NOT distinguish "redacted" from "never looked".**

Joint claimants emit ONE row at the claimant level; the inter-member split (often 50/50) is metadata, never written as a bounty percentage. This is the structural guarantee that joint-split language can't be conflated with a bounty rate.

### `sec_claimants` - one row per claimant unit (joint = one row) (1,162 rows)

Document-level metadata (`source_url`/`pdf_url`/`pdf_path`/`pdf_sha256`/`document_date`/`fiscal_year`/`doc_type`/`page_count`/`extraction_method`) is denormalized onto each claimant row here (it is **not** on `sec_orders`).

| Column | Type | Source / Notes |
|---|---|---|
| `claimant_id` | INTEGER **PK AUTOINCR** | |
| `source_id` | TEXT NOT NULL | FK -> `sec_orders.source_id` (join key) |
| `source_url` | TEXT | listing page anchor |
| `pdf_url` | TEXT | listing page href |
| `pdf_path` | TEXT | local cache |
| `pdf_sha256` | TEXT | downloader |
| `document_date` | TEXT ISO | listing anchor date |
| `fiscal_year` | INTEGER | computed (Oct 1 = next FY) |
| `doc_type` | TEXT NOT NULL | 6 values: `award_single` (242), `award_aggregate` (67), `denial_single` (541), `denial_aggregate` (237), `mixed` (72), `barring` (3) |
| `claimant_label` | TEXT NOT NULL | `Claimant`, `Claimant 1`, `Joint Claimants` |
| `claimant_number` | INTEGER NULLABLE | extracted; NULL for joint/unnumbered |
| `is_joint_unit` | INTEGER | 1 if two or more co-claimants treated jointly |
| `joint_member_count` | INTEGER NULLABLE | 2+ when is_joint_unit=1 |
| `outcome` | TEXT | observed values: `awarded` (338), `denied` (798), `barred` (10), NULL (16) |
| `award_pct_low` | REAL NULLABLE | 10-30 only; out-of-range rejected |
| `award_pct_high` | REAL NULLABLE | |
| `award_pct_redacted` | INTEGER | |
| `award_dollar` | REAL NULLABLE | 239/1,162 non-null. **Known defects: 2 dropped-multiplier rows (`34-92621`, `34-94519`) + ~25 NULL multi-claimant rows recoverable from source** |
| `award_dollar_redacted` | INTEGER | |
| `award_dollar_basis` | TEXT | `over_$50_million`, `approximately_$200,000`, raw phrase |
| `denial_category` | TEXT NULLABLE | observed: `no_nexus` (201), `original_information_failed` (78), `untimely` (67), `frivolous_bar` (5), `voluntary_failed` (1), NULL (446 of 798 denied). **NULL is a classifier recall gap, NOT by-design: 438 of those 446 have non-empty `denial_reason_text`** |
| `denial_reason_text` | TEXT | full paragraph |
| `factor_section_text` | TEXT | full Rule 21F-6 analysis blob for this claimant |
| `factor_significance_present` | INTEGER | 21F-6(a)(1) — see caveat below |
| `factor_assistance_present` | INTEGER | 21F-6(a)(2) |
| `factor_law_enforcement_present` | INTEGER | 21F-6(a)(3) |
| `factor_internal_compliance_present` | INTEGER | 21F-6(a)(4) |
| `factor_culpability_present` | INTEGER | 21F-6(b)(1) |
| `factor_delay_present` | INTEGER | 21F-6(b)(2) |
| `factor_interference_present` | INTEGER | 21F-6(b)(3) |
| `page_count` | INTEGER | PyMuPDF |
| `extraction_method` | TEXT | `pymupdf` or `pymupdf+easyocr` |
| `raw_section_start_char` | INTEGER | offset into the per-claimant text |
| `raw_section_end_char` | INTEGER | |
| `needs_review` | INTEGER | edge-case flag |
| `review_notes` | TEXT | |
| `ingested_at` | TEXT ISO NOT NULL | |
| `updated_at` | TEXT ISO NOT NULL | |

> **`factor_*_present` means "the 21F-6 factor keyword appears in the order's factor section", NOT "this factor was found/weighed for this claimant".** The flags are direction- and outcome-agnostic and fire on the rule's verbatim menu recitation (e.g. an order listing all seven 21F-6 factors as boilerplate sets 6-7 flags). Do **not** use them as "factor found for claimant" without that caveat; per-factor {discussed?, direction} requires LLM-augmented re-extraction.

Why this shape: the boolean `factor_*_present` flags give a cheap "factor section located" signal; `factor_section_text` keeps the raw text verbatim for LLM-augmented granular extraction; `denial_category` enum is more useful for analysis than free-text. Joint claimants are ONE row, so inter-member split percentages can't be conflated with bounty rates.

SEC has per-claimant splitting; CFTC mirrors this with `cftc_claimants` for consistency at the per-claimant analytical level.

### `redactions` (cross-agency)

Per-occurrence redaction tracking with surrounding text, inferred field, marker type. Populated by every agency's extractor for downstream redaction-pattern analysis. SEC's average is ~6.1 redactions/doc on the redacted-only subset; corpus-wide average ~2.90/doc.

---

## Pipeline

Code lives at `01grab/sec/` with one canonical pipeline file per stage:

- `discover.py` - One GET against the listing URL. Parses the table, emits a manifest of `{source_id, pdf_url, listing_label, anchor_date}` for all PDFs. Single fetch, no pagination.
- `download.py` - Downloads each PDF to `01grab/sec/pdfs/{safe_filename}.pdf`. SHA-256 dedup via `pipeline/pdf_downloader.py`. Trailing `_0`/`_1` suffix preserved (canonical).
- `extract.py` - PyMuPDF text extraction per page, with per-page OCR fallback (easyocr) when a page has fewer than 50 chars or matches the broken-CMap signature. `extraction_method` reports `pymupdf` or `pymupdf+easyocr`.
- `parse.py` - The structured-field extractor. Claimant splitter applies joint detection first, then `As to Claimant N` headers, then outline form, then single-claimant fallback. Award percent regex rejects out-of-statutory-range values and excludes joint-split language. Denial reason classified to enum + raw text. Factor presence emitted as booleans + raw section text.
- `run.py` - Orchestrator. Discover -> download -> extract -> parse -> load into `sec_orders` + `sec_claimants` + `redactions`. Idempotent (re-runs skip PDFs already in DB).
- `annual_reports.py` - Loads aggregate `annual_stats` rows from the SEC annual reports (FY2012-2024).
- `llm_schema.py` - Pydantic schemas for LLM-augmented Tier-3 extraction (granular factor content).

### Throughput

PyMuPDF: ~16 PDFs/second on the calibration sample. OCR fallback (CPU easyocr): ~0.1 PDFs/second. Full corpus without OCR processes in ~62 seconds; with OCR on the ~5% of pages that need it, ~5-7 minutes total.

### Expected fill rates at corpus scale (~1,016 docs)

| Field | Fill rate |
|---|---|
| `order_date` | 100% (listing) |
| `doc_type` | 100% (listing label) |
| `release_number` | ~48.9% (`34-*` URL pattern only) |
| `file_number` | ~47.7% (same) |
| `reference_number` | ~2.1% (modern aggregate denials) |
| `joint_claimant_unit` | ~6% (real joint-award frequency) |
| `multi-claimant orders` | ~20.8% (aggregate + mixed combined) |
| `award_pct_extracted` (awarded subset) | ~9.7% raw, ~22% across all awarded |
| `award_pct_redacted` flag (correctly fires) | 73.2% of awarded |
| `award_dollar` (any claimant) | 239/1,162 non-null (single-claimant path good; multi-claimant under-fills) |
| `denial_category` set | 352/798 denied (446 NULL, a classifier recall gap, not by-design) |
| `total_sanctions_collected` | **0% — never populated (mostly redacted by design + minority missed)** |
| `total_sanctions_redacted` flag | **0% — all 1,011 rows = 0 (flag does not yet distinguish redacted vs never-looked)** |
| `factor_section_text` capture | 62.9% of awarded |
| `factor_*_present` (any flag) | ~85% of awarded — keyword presence, NOT "factor found" (see caveat) |

---

## Verification

The pipeline was hand-verified on 12 PDFs spanning the heterogeneity classes, every assertion derived from reading the PDF by eye:

| PDF | Hand-verified assertion |
|---|---|
| `34-67698.pdf` | 2012-08-21 award; single claimant; pct=30.0 |
| `34-72727.pdf` | 2014-07-31 single award; pct redacted |
| `34-90054.pdf` | 2020-09-30 joint=1, joint_count=2, pct redacted, dollar~400000 |
| `34-100385.pdf` | 2024-06-20 joint=1, pct redacted, dollar~2.5M |
| `34-89912.pdf` | 2020-09-17 joint=1 awarded, dollar~250000 |
| `34-100392.pdf` | 2024-06-21 joint=1 awarded, dollar~200000, has_related_action=1 |
| `denial-orders-103125.pdf` | 2025-10-31 denial_aggregate; 6 claimants at labels [2,3,4,6,7,9]; non-contiguous split |
| `denial-orders-102025.pdf` | 2025-10-20 denial_aggregate; 3 contiguous claimants |
| `denial-order-72925.pdf` | 2025-07-29 denial_single; extraction_method=pymupdf+easyocr (8-page scan) |
| `final-order-07302025.pdf` | denial_single; OCR fallback fires on broken-CMap |
| `award-and-denial-orders-32723.pdf` | 2023-03-27 mixed; 4 claimants [1 awarded, 2 awarded, 4 awarded, 3 denied untimely] |
| `final-order-04072026.pdf` | 2026-04-07 single complex claimant; has_related_action=1; covered_action_count=3 |

All 12 hand-verified assertions pass. `34-89912` and `34-100392` are joint awards under the listing-label classifier; both surfaced as edge cases where listing-label authority beats body-text inference.

### Annual-stats cross-validation

Per-FY scraped award counts match the SEC annual reports and GAO-26-107650 Table 3 within ~5% tolerance. The two structural drivers of per-FY count: aggregate denial PDFs split per-claimant by the splitter (otherwise each multi-claimant PDF would count as one), and fiscal_year derived from the listing anchor date (filename-only inference fails on `denial-order-*` and `owb-order-*` patterns and would null out ~126 docs).

### Manual spot-check at scale

After the full corpus is loaded, a stratified sample of ~20 rows is hand-verified by opening the source PDF: outcome, claimant count, joint/aggregate status, award pct visibility match the DB row. This catches silent extraction failures the per-field tests can miss.

The SEC corpus drifts: ~4-9 new orders per month appear on the live listing. The pipeline is idempotent; periodic re-runs pick up new docs. PDFs on disk but not in the live listing are superseded versions the SEC removed - the discover step is authoritative for "what's current", and the on-disk corpus may exceed the listing count by 10-20 PDFs.

## `sec_annual_stats` — the aggregate layer

The case-order corpus (`sec_claimants`/`sec_orders`) holds **per-determination** facts; it structurally **cannot** hold program-SCALE/magnitude figures (tip volumes, FY + cumulative award totals, Rule 21F-17 enforcement counts) — orders redact sanctions/% and never state program aggregates. Those live in the **SEC Office of the Whistleblower Annual Report to Congress**. `sec_annual_stats` (10 rows, **FY2016-FY2025**) captures them, mirroring `irs_annual_stats`, sourced verbatim from each FY report (every figure carries an `evidence` quote + page; floors/approx flagged in `extra_json`; **no value computed** — figures a report doesn't state are NULL). Cumulative series verified monotonic, ending **$2.2B awarded / 444 individuals @ FY2024**; tips 4,218 (FY16) → 27,000 (FY25); cumulative Rule 21F-17 actions 9 (FY17) → 32 (FY24). **Use this table — not ad-hoc PDF re-derivation — for any tip-volume / award-total / 21F-17 magnitude claim.** Caveats in `notes`: awardee count shifts to an "awards" basis (joint + multi-order) from FY2022; the FY2025 short-format report omits cumulative totals + the 21F-17 section (NULL for FY2025); `total_sanctions_assoc_fy` is NULL every year (reports give only cumulative sanctions, in `extra_json`).
