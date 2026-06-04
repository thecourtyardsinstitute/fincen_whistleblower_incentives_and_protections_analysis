# CFTC Whistleblower Program

The Commodity Futures Trading Commission's bounty program. Designed to mirror the SEC model with a few important structural differences: a capped fund, a panel-based decision structure, and a much smaller corpus that makes complete coverage feasible. This doc covers the CFTC arm end-to-end.

---

## Program

Established under **Dodd-Frank Section 748**, codified at **7 USC 26**, with rules in **17 CFR Part 165**. Whistleblowers who voluntarily provide original information leading to a successful enforcement action receive **10-30% of monetary sanctions collected** above $1M.

**The fund mechanism.** Awards are paid from the **CFTC Customer Protection Fund**. For the entire 2010-2024 history covered by this corpus, the Fund operated under a **$100M deposit-TRIGGER**: monetary sanctions could be deposited into the Fund only while its balance stayed below $100M, so a single large award could draw the balance down with no automatic refill, producing recurring funding shortfalls and emergency-extension scrambles. The CFTC Whistleblower Fund Improvement Act of 2023 (S.2500) **proposed** raising the deposit ceiling to $300M but was **NOT enacted** — it died in committee at the end of the 118th Congress (Jan 3, 2025), so the **$100M deposit-trigger under 7 U.S.C. 26(g)(3)(A) remains the operative law** (verified vs Cornell LII). Congress instead passed only short-term emergency/CR funding (extended March 2025). Per CFTC FY2025 reporting the trigger still reads deposit-only-while-below-$100M, and the Customer Protection Fund's audited 9/30/2025 position is a **negative net position (~−$142M; liabilities > assets)** — concrete evidence of the structural volatility. The consequential structural contrast with SEC is therefore the *trigger* rather than the cap level: SEC's Investor Protection Fund refills itself from enforcement proceeds up to a $300M self-replenishing cap (15 USC 78u-6(g)(3); see `sec.md`), while CFTC's $100M trigger gated whether deposits could happen at all - the root cause of CFTC's funding volatility and a key data point for the FinCEN comment (which is choosing between fund designs).

**Other contrasts with SEC:**
- **Panel decision structure** rather than the SEC's single-Commissioner-acting model. CFTC orders are signed by the Whistleblower Award Determination Panel (panel members appear in the signatory block on most modern orders).
- **Mirror award factors** at **17 CFR 165.9**, analogous to SEC's Rule 21F-6:
  - 165.9(b)(1) Significance of information
  - 165.9(b)(2) Assistance provided
  - 165.9(b)(3) Law enforcement interest
  - 165.9(c)(1) Culpability and other negative factors

First award: May 2014. Post-2017 rule amendments brought the program operationally closer to SEC. Cumulative ~55 grant orders since inception. Award activity contracted sharply in FY2025: the CFTC issued only **2 award orders totaling ~$4.6M** in FY2025, down from 12 awards in FY2024 - the fewest grants since 2016, against the funding-volatility backdrop described above.

---

## Data source

**Canonical URL** - a hidden JSON API:

```
https://www.whistleblower.gov/json/orders-complete.json?_format=json
```

The orders listing page at `whistleblower.gov/orders` is JS-rendered, but Drupal exposes a JSON endpoint that returns **all orders in a single response**. No Playwright, no browser automation needed.

**Live volume:** **148 entries** as of 2026-05-28. Each entry has exactly four fields:

| Field | Example | Use |
|---|---|---|
| `datePosted` | `2024-09-30` (ISO date) | `document_date` |
| `body` | `<p><a href="...No.%2024-WB-09.pdf">...</a></p>` | extract `pdf_url` via HTML parse |
| `results` | `Denied` / `Granted` / `Granted; Denied` | **outcome ground truth** |
| `order` | `1`, `2`, ... | within-date display order (not load-bearing) |

**`results` is canonical outcome.** Controlled vocabulary of exactly three values. Body-text regex on the PDF is unreliable for outcome on multi-claimant orders (sections inside a `Granted; Denied` aggregate look like single grants or denials individually). The JSON `results` field is the single source of truth for `outcome` and `doc_type`.

Distribution: 91 Denied, 39 Granted; Denied (mixed), 18 Granted.

### Access

Simple HTTP GET, no authentication. Standard User-Agent works (`fincen-whistleblower-analysis [<your-contact-email>]`). No rate limit observed in practice but the shared `pipeline/http_client.py` semaphore is applied for politeness.

### PDF URL patterns

| Pattern | Example | Era |
|---|---|---|
| Modern numbered | `whistleblower.gov/sites/whistleblower/files/{YYYY-MM}/No.%20{YY}-WB-{NN}.pdf` | post-2016 rebrand |
| Legacy cftc.gov | `cftc.gov/sites/default/files/.../enfwbawardorder{MMDDYY}.pdf` | older orders |

The JSON `body` field gives the correct URL for each order. Legacy URL paths are inconsistent in structure - we don't try to predict them.

### Annual report aggregates

11 fiscal years (FY2014-2024) of program-level statistics from the **CFTC annual reports** at `whistleblower.gov/reports`. Static PDFs - reliable to scrape directly (the listing for these is not JS-rendered).

---

## Data shape - what varies between PDFs

Four structural classes emerged from hands-on reading of ~15 sample PDFs:

### Class A - Modern single-claimant orders (post-2018)

Filename like `No._YY-WB-NN.pdf` or `No.YY-WB-NN.pdf` (no space) or `WB-YY-NN.pdf` (one outlier). Cover page header always cites `CFTC Whistleblower Award Determination No. YY-WB-NN`. Text-layer present in newer orders; some 2018-2022 vintages are scanned (OCR needed).

### Class B - Modern multi-claimant consolidated orders

Single covered action with multiple claimants in one PDF: `No._24-WB-09.pdf` has 4 claimants; `No._26-WB-04.pdf` has 5; `No._25-WB-03.pdf` has 5. The header still carries one determination number. Per-claimant text appears in 1.B, 2, etc. **Award percentages are virtually always redacted** in this class.

### Class C - Boilerplate-titled 165.7(h) / 165.7(e)(2) denials

Filenames like `Final%20Order%202025.04.30.pdf` or `Final Orders Issued Pursuant to Section 165.7(e)(2)...-2021-05-05_Website.pdf`. Two sub-classes:
- **165.7(h)** PDFs are single-claimant standalone denials
- **165.7(e)(2)** PDFs are multi-claimant aggregates - the 2021-05-05 file alone has **23 distinct claimant sections** in 23 pages

These PDFs have **no `YY-WB-NN` determination number** - they're tracked by date instead. The visible anchor text on `whistleblower.gov` is boilerplate-identical across these orders, so `source_id` is derived from the PDF URL stem (`Path(unquote(pdf_url)).stem`) to keep each PDF distinct.

### Class D - Legacy WB-APP_YYYY-MM-DD-NN (pre-2016)

Filenames like `wb-app-2012-04-04-01.pdf`. Body header cites `Form WB-APP YYYY-MM-DD-NN`. Simple structure: one claimant per order. All 18 in this class are 2013-datePosted denials per the JSON.

### Heterogeneity stats

- **148 JSON entries total.** All 148 PDF URLs are unique when normalized via `Path(urllib.parse.unquote(url)).stem` - so 148 distinct `source_id` values.
- **148/148 reachable.** The JSON points one WB-APP entry (`WB-APP-2013-01-04-01`, datePosted 2013-10-23, results Denied) to a stale dev host: `http://whistleblower-dev.ctacdev.com/sites/whistleblower/files/Final%20Orders/wb-app-2013-01-04-01.pdf`. The file exists on the production host at `https://www.whistleblower.gov/sites/whistleblower/files/Final%20Orders/wb-app-2013-01-04-01.pdf` (200 OK, 78,656 bytes). The downloader rewrites `whistleblower-dev.ctacdev.com → www.whistleblower.gov` and keeps the path.
- **~13 Class C 165.7(h) single-claimant denials, ~6 Class C 165.7(e)(2) multi-claimant aggregates.**
- **18 Class D legacy WB-APP* orders.**
- **Remainder** (~111) is modern Class A and Class B.

### Sequence completeness

Numbered determinations follow `YY-WB-NN`. Real holes appear in the sequence:

- 2016: missing 1, 3, 4, 5, 6
- 2023: missing 1, 2, 3, 4
- 2024: missing 1, 4, 5, 11
- 2026: missing 3

These holes are listed in a `sequence_completeness_report` the pipeline emits at the end of each run, so they can be hand-investigated against the JSON manifest. Some are genuinely never-issued or sealed; others may surface if CFTC posts retroactively. The report is the hand-investigation surface.

### Redaction density

CFTC redacts more heavily than SEC, by either denominator:

- **All-docs avg: ~14.75 redactions/doc** (n=113, sum=1,667)
- **Redacted-only subset avg: ~46.31/doc** (n=36, sum=1,667)

Compared to SEC:
- CFTC all-docs 14.75 vs. SEC 2.90 -> CFTC ~5x denser
- CFTC redacted-only 46.31 vs. SEC 6.08 -> CFTC ~7.6x denser

Both denominators belong in any cross-program comparison since they answer different questions (program-wide redaction load vs. how heavy redaction is when it happens).

### Field redaction patterns

- **Award percentage:** redacted in ~95% of grants (slot shows `Redacted` rather than a digit). The `award_pct_redacted` boolean catches this; the raw `award_pct_low` is rarely populated for CFTC.
- **Sanctions collected:** virtually always redacted in modern PDFs (<10% fill expected at scale).
- **Award dollar:** mostly redacted, sometimes "approximately $X" survives.
- **Covered action reference:** almost always redacted (<10% fill).
- **Panel members:** signatory block survives most of the time (~80% fill on modern orders). Pre-2018 orders often have no recoverable panel_members from the text layer (scanned with degraded image quality).

### Determination number extraction

For Class A, B, D: parse from filename stem (`Path(unquote(url)).stem` -> regex `(YY-WB-\d{1,3})`).
For Class C: there is no det_num. The schema's `determination_number` is nullable; Class C rows have NULL. The parser does not fall through to text-regex on Class C (text regex would surface cited dockets or boilerplate as false positives).

Expected fill rate at scale: ~96.7% (Class C exempted by design = ~7-13 rows without det_num).

### OCR fallback

~47/148 CFTC docs are scanned (mostly 2015-2023 vintage) and require OCR to extract text.

**Document-level density gate:** if `len(text.strip()) / page_count < 100`, the document is OCR'd page-by-page via easyocr; the `.ocr.txt` sidecar is cached for fast iteration. Easyocr extractions are marked `extraction_method='pymupdf+easyocr'`.

---

## Schema

The CFTC arm uses two standalone tables (no shared `documents` envelope). `cftc_orders` carries one row per PDF; `cftc_claimants` carries one row per claimant. The split mirrors SEC's `sec_orders` + `sec_claimants` so claimant-level cross-agency queries land in the same shape on either side.

Multi-claimant orders fan out from `cftc_orders` into N `cftc_claimants` rows:

- **Class B modern multi-claimant** (`No. 24-WB-09` = 4 claimants, `No. 25-WB-03` = 5, `No. 26-WB-04` = 5) -- the PDF caption enumerates `(“Claimant N”)` for each, parsed into N claimant rows.
- **Class C 165.7(e)(2) aggregates** (the 2021-05-05 PDF = **23 claimants in 23 rows**, plus 5 similar 2025-01-14 PDFs) -- the splitter cuts on `FINAL ORDER – THIS` section markers and emits one row per claimant.
- **Class C 165.7(h)** single-claimant PDFs and **Class A modern single / Class D legacy WB-APP** -- one claimant row with the unnumbered label `Claimant`.
- **Class C `Granted; Denied` mixed legacy** (the 2015 `WB-APP_Redacted.pdf`) -- two claimant rows (`Applicant 1` and `Applicant 2`) with refined per-claimant outcomes (`awarded` and `denied`) parsed from the order's grant/deny language.

### `cftc_orders` - one row per PDF

| Column | Type | Source | Notes |
|---|---|---|---|
| `source_id` | TEXT PRIMARY KEY | `Path(unquote(pdf_url)).stem` | Unique across all 148. |
| `source_url` | TEXT | JSON API URL | |
| `pdf_url` | TEXT | from JSON `body` href | |
| `pdf_path` | TEXT | local cache | |
| `pdf_sha256` | TEXT | downloader | |
| `order_date` | TEXT ISO | JSON `datePosted` | 100% |
| `fiscal_year` | INTEGER | computed (Oct 1 = next FY) | 100% |
| `doc_type` | TEXT enum | mapped from JSON `results`: `Granted`->`award_determination` (18), `Denied`->`denial_determination` (91), `Granted; Denied`->`mixed_determination` (39) | 100% |
| `determination_number` | TEXT NULLABLE | filename regex; NULL for Class C | ~96.7% |
| `results_from_json` | TEXT enum | JSON `results` verbatim: `Granted` / `Denied` / `Granted; Denied` | 100% |
| `total_claimant_count_in_doc` | INTEGER | distinct `Claimant N` / `Applicant N` enumeration count, or for Class C 165.7(e)(2) the count of FINAL ORDER section blocks | 100% |
| `sanctions_collected` | REAL NULLABLE | "$X near 'sanctions imposed/collected'" | <10% (heavy redaction) |
| `sanctions_redacted` | INTEGER | | 100% on grants |
| `covered_action_reference` | TEXT NULLABLE | `Notice of Covered Action No. (\S+)` | <10% (usually redacted) |
| `panel_members_csv` | TEXT | signatory block, semicolon-joined | ~80% modern |
| `raw_text` | TEXT | full extracted text | 100% post-OCR |
| `page_count` | INTEGER | | 100% |
| `extraction_method` | TEXT | `pymupdf` or `pymupdf+easyocr` | 100% |
| `redaction_count` | INTEGER | text-pattern redactions counted in the PDF | 100% |
| `needs_review` | INTEGER | 1 when det_num missing on non-Class-C, OCR page failures, or 0 claimants emitted | 100% |
| `ingested_at` | TEXT ISO | | 100% |

### `cftc_claimants` - one row per claimant

| Column | Type | Source | Notes |
|---|---|---|---|
| `claimant_id` | INTEGER PK AUTOINCR | | |
| `order_source_id` | TEXT FK -> cftc_orders.source_id | | |
| `claimant_label` | TEXT NOT NULL | `'Claimant'` (single) / `'Claimant N'` / `'Applicant N'` (older WB-APP form) | 100% |
| `claimant_number` | INTEGER NULLABLE | NULL for unnumbered single-claimant rows | |
| `outcome` | TEXT enum | inherits the order's JSON `results`; for `Granted; Denied` mixed PDFs the splitter refines per-claimant via grant/deny verb scoping | 100% |
| `award_pct_low/high` | REAL NULLABLE | parsed bounty % from claimant section | ~5% (mostly redacted) |
| `award_pct_redacted` | INTEGER | 1 if slot is redacted | 100% on grants |
| `award_dollar` | REAL NULLABLE | "$X" near sanctions/award phrases | <10% |
| `award_dollar_redacted` | INTEGER | | 100% |
| `denial_reason` | TEXT NULLABLE | short denial-reason snippet (~300 char cap) | ~70% on denials |
| `factor_significance` | TEXT NULLABLE | `'cited'` when `165.9(b)(1)` appears in the claimant's section | grants ~100%, denials sparse |
| `factor_assistance` | TEXT NULLABLE | `165.9(b)(2)` | |
| `factor_law_enforcement` | TEXT NULLABLE | `165.9(b)(3)` or `165.9(a)(3)` | |
| `factor_culpability` | TEXT NULLABLE | `165.9(c)(1)` | |
| `raw_section_start_char` | INTEGER | offset into the order's `raw_text` where this claimant's section begins | 100% |
| `raw_section_end_char` | INTEGER | | 100% |
| `ingested_at` | TEXT ISO | | 100% |

Unique constraint: `(order_source_id, claimant_label)` so re-runs are idempotent. The pipeline DELETEs all claimant rows for the order and re-inserts them on every parse.

### `redactions` (cross-agency table)

Same shape used by every agency; CFTC rows are linked via `redactions.agency = 'CFTC' AND redactions.source_id = cftc_orders.source_id`. CFTC contributes the densest redaction pattern in the corpus.

### Annual CFTC stats

CFTC annual reports are not currently parsed into a dedicated `cftc_annual_stats` table (the CFTC programmatic annual report is a narrative PDF without a single canonical table the way IRS Publication 5241 has). FY-level aggregates can be derived directly from `cftc_orders` (and joined to `cftc_claimants` for per-claimant denominators) by `GROUP BY fiscal_year`; the 11 CFTC FY rows (FY2014-2024 of orders) provide the per-FY view without a separate stats source.

Cross-validation against the order corpus has two FY-level patterns worth noting:
- **FY2014:** the `WB-APP 2013-XX-XX-XX` entries dated 2013-10-23 to 2013-12-03 fall in FY2014 by federal-FY convention. JSON `results` labels all of them `Denied`, so docs_awarded=0 for FY2014, matching the annual report's ann_awards=0.
- **FY2018:** ann_awards=2 and the two corresponding grants classify correctly via JSON `results`.

---

## Pipeline

Code lives at `01grab/cftc/`:

- `discover.py` - GET the JSON API. Build manifest of `{source_id, pdf_url, datePosted, json_results}` for all 148 entries. `source_id = Path(unquote(pdf_url)).stem`. Trust JSON. No HTML scraping fallback.
- `download.py` - Download each PDF to `01grab/cftc/pdfs/{safe_filename}.pdf`. SHA-256 dedup via `pipeline/pdf_downloader.py`. Host rewrite (`whistleblower-dev.ctacdev.com` -> `www.whistleblower.gov`) lets the lone JSON-dev-host entry (WB-APP-2013-01-04-01) resolve to the production file at the same path.
- `extract.py` - PyMuPDF text extraction. Document-level density gate: if `len(text.strip()) / page_count < 100`, OCR all pages via easyocr; cache to `01grab/cftc/pdfs/{name}.ocr.txt` sidecar. `extraction_method` reports `pymupdf` or `pymupdf+easyocr`.
- `parse.py` - Determination number from filename stem first (Class C exempted), text fallback for legacy class D. Outcome from JSON `results` (canonical, single source). Per-claimant splitter selects between three regimes based on `source_id`/body content (Class C 165.7(e)(2) aggregate splitter on `FINAL ORDER – THIS` markers, modern multi-claimant via caption-enumerated `Claimant N` / `Applicant N` labels, single-claimant fallback). For `Granted; Denied` mixed PDFs the splitter refines each claimant's outcome from per-claimant grant/deny verb scoping. Award percent/dollar/sanctions: regex with redaction-aware logic; flag `_redacted=1` if slot is redacted. Factor presence from `165.9(b)(N)` citation patterns. Panel members from signatory block (order-level).
- `run.py` - Orchestrator. Discover -> download -> extract -> parse -> load into `cftc_orders` + `cftc_claimants` + `redactions`. Emits sequence-completeness report after each run.
- `annual_reports.py` - Loads `annual_stats` rows from CFTC annual reports.
- `llm_schema.py` - Pydantic schemas for LLM-augmented Tier-3 extraction (per-claimant factor content).

### Expected fill rates at scale (148 PDFs => ~270 claimant rows)

Order-level fields (rates against the 148 PDF denominator):

| Field on `cftc_orders` | Fill rate | Notes |
|---|---|---|
| `results_from_json` | 100% | JSON canonical |
| `order_date` | 100% | JSON `datePosted` |
| `determination_number` | ~96.7% | Class C lacks det_num by design |
| `total_claimant_count_in_doc` | 100% | |
| `panel_members_csv` | ~80% | when signatory block not redacted |
| `sanctions_collected` | <10% | virtually always redacted |
| `extraction_method='pymupdf+easyocr'` | ~30-40% | scanned PDFs ~47/148 |

Claimant-level fields (rates against the ~270 claimant-row denominator):

| Field on `cftc_claimants` | Fill rate | Notes |
|---|---|---|
| `outcome` | 100% | inherits order outcome; refined on `Granted; Denied` PDFs |
| `award_pct_redacted` (grants + mixed) | ~94.7% | extreme redaction in CFTC |
| `factor_significance` cited | ~13% | grant orders only |
| `denial_reason` | ~70% on denial rows | from claimant-scoped denial trigger patterns |

---

## Verification

The pipeline is hand-verified on 12 PDFs spanning the four classes; per-claimant row counts are pinned exactly where the structure cleanly enumerates claimants:

1. `No._24-WB-09` - multi-claimant grant, text-layer (Class B); 4 claimant rows
2. `No._26-WB-06` - multi-claimant denial, text-layer (Class B); 3 claimant rows
3. `No._24-WB-12` - single-claimant grant, text-layer (Class A)
4. `No._26-WB-04` - multi-claimant denial, text-layer (Class B); 5 claimant rows
5. `No._25-WB-03` - multi-claimant denial, text-layer (Class B); 5 claimant rows. The 5 listed claimants are all denied; the body carries detailed reconsideration discussion for claimants 1 and 5 only.
6. `No._25-WB-08` - multi-claimant denial, alt filename form (`WB-25-08`); 5 claimant rows
7. `Final_Orders_..._165.7(e)(2)_...` (2021-05-05) - Class C aggregate, **23 claimant rows** (one per FINAL ORDER section). The splitter cuts cleanly between sections 0/2076/4152/.../45667, all `denied`.
8. `Final_Order_..._165.7(h)_...` (2025-04-30) - Class C single-claimant denial, 1 claimant row
9. `No._22-WB-03` - scanned; triggers OCR
10. `No._18-WB-02` - scanned; triggers OCR
11. `WB-APP-2013-02-15-01` - Class D legacy denial, 1 claimant row
12. `WB-APP_Redacted` - Class C 2015 mixed (`Granted; Denied`); 2 claimant rows (Applicant 1 awarded, Applicant 2 denied). The per-claimant outcome refinement parses grant/deny verb scoping inside an 80-char window after each label, tolerates the OCR `1 -> I` garble that 2015-era CFTC scans exhibit, and uses majority voting on tied windows.

12/12 hand-verified assertions pass on the test corpus. 12/12 outcomes match JSON ground truth. 12/12 `source_id` values are distinct. 10/12 determination numbers populated (Class C exempted by design). All claimant row counts match the exact / minimum expectations including the headline 23-row 2021-05-05 aggregate. OCR runs on at least 2 PDFs (22-WB-03, 18-WB-02).

### 60-PDF scale test

At a 60-doc text-layer sample:

| Field | Fill rate | Projected at 148 |
|---|---|---|
| `cftc_orders.determination_number` | 96.7% | ~141/148 |
| `cftc_orders.total_claimant_count_in_doc` | 100% | ~148/148 |
| `cftc_claimants.award_pct_redacted` (grants+mixed) | 94.7% | ~54/57 grant claimant rows |
| `cftc_orders.panel_members_csv` | 58.3% | ~86/148 (older signatories obscured) |
| `cftc_claimants.factor_significance` | 13.3% | ~20/148 grant rows (grant orders only) |
| `cftc_orders.sanctions_collected` | 0% | ~0/148 (virtually always redacted) |

### Annual-stats cross-validation

FY2024 passes (ann_awards=12, docs_awarded=10 with 2 mixed counted differently). FY2014 (ann_awards=0, docs_awarded=0) and FY2018 (ann_awards=2, docs_awarded=2) both reconcile via JSON `results` as the canonical outcome.

### Manual spot-check at scale

After full load, a stratified sample of ~15 PDFs is hand-verified across the four PDF classes. The Class C 2021-05-05 23-claimant PDF gets specific attention because it produces the highest claimant-row fan-out (23 `cftc_claimants` rows for the single `cftc_orders` row).
