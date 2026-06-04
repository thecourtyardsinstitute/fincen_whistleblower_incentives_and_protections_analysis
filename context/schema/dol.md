# DOL / OSHA Whistleblower Protection Program

The Department of Labor's OSHA Whistleblower Protection Program (WPP) enforces **anti-retaliation protections** across 20+ federal statutes. It is **not an awards program** - no monetary bounties are paid. Its relevance to FinCEN is that OSHA is the designated retaliation forum for several financial-fraud whistleblowing statutes (SOX, AMLA, CFPA, TFA), and AMLA is the direct statutory predecessor of the FinCEN program. This doc covers the DOL arm end-to-end.

---

## Program

DOL/OSHA administers retaliation protection under 20+ federal whistleblower statutes. Whistleblowers who suffered adverse employment actions file complaints; OSHA investigates, and cases proceed through OSHA -> Office of Administrative Law Judges (OALJ) -> Administrative Review Board (ARB) -> federal court.

**Why this matters for FinCEN:** The Anti-Money Laundering Whistleblower Improvement Act (AMLA) - which created the FinCEN bounty program - is itself an OSHA-enforced anti-retaliation statute. AMLA's retaliation provisions are administered by OSHA. So OSHA is **simultaneously the model for FinCEN's retaliation regime AND the operational partner that will adjudicate FinCEN-program retaliation complaints**. Understanding what AMLA retaliation enforcement actually looks like (volume, merit rate, processing time, remedies) is direct evidence for FinCEN program design.

### Statutory landscape

**The four FinCEN-relevant statutes** (in scope for case-level OALJ data):

| Statute | Code | Relevance |
|---|---|---|
| **AMLA** (Anti-Money Laundering Act) | Direct - this IS the FinCEN-adjacent statute |
| **SOX** (Sarbanes-Oxley) | Financial fraud, corporate whistleblowing |
| **CFPA** (Consumer Financial Protection Act) | Consumer financial protection |
| **TFA** (Taxpayer First Act) | Tax whistleblower retaliation |

**Additional statutes in case-level scope** (high-analysis-potential statutes beyond the 4 financial, excluding long-tail):

- **STAA** (Surface Transportation Assistance Act, trucking safety) - ~1,946 ALJ decisions
- **FRSA** (Federal Railroad Safety Act) - ~1,318 ALJ decisions
- **ERA** (Energy Reorganization Act, nuclear safety) - ~700 ALJ decisions

These three provide a **non-financial-sector comparison baseline** for sector-neutral effectiveness questions. STAA + FRSA + ERA combined cover trucking, rail, and nuclear-safety whistleblowing - large enough corpora (combined ~4,000 ALJ decisions) to detect statute-level differences in merit rate, processing time, and remedies.

**Long-tail statutes** (each <50 decisions: AHERA, ISCA, MAP, etc.) are out of case-level scope.

### Aggregate-stats coverage

OSHA publishes per-FY aggregate statistics for **all 20+ statutes** at `whistleblowers.gov`. The aggregate data covers the universe (every statute, every FY); the case-level scope adds depth on the 7 statutes above.

### What the program does and does not do

- **Pays retaliation remedies** (back pay, front pay, reinstatement, compensatory damages, attorney fees) - not monetary whistleblower awards
- **Investigates retaliation complaints** by OSHA investigators, then escalates to OALJ for hearing if findings are appealed
- **Adjudicates merit, dismissal, settlement** at the ALJ level
- **Permits ARB review** of ALJ decisions
- **Permits federal-court review** of ARB decisions
- **Does NOT pay monetary awards for tips** (this is the SEC/CFTC/IRS/FinCEN territory)

---

## Data sources

### Source A: OSHA aggregate statistics - per-FY per-statute outcome counts

**Canonical URL pattern:**

```
https://www.whistleblowers.gov/factsheets_page/statistics/FY{YYYY}
```

Structured HTML tables with case statistics by statute and fiscal year. Each FY page contains the full multi-year table.

**Coverage:** FY2018-FY2023 currently published. FY2024 and FY2025 are **NOT YET PUBLISHED** as of 2026-05-28 (OSHA is ~8 months overdue by historical cadence; both return 404 on every URL variant tried). The pipeline polls for new years rather than hardcoding `FY2023`.

**Per-FY HTML structure.** Three tables on each page:
1. **Determinations table** - merit, settled_osha, settled_other, dismissed, kick_out, withdrawn, total per statute (20 statutes × 6 years)
2. **Cases received** - cases received per statute per FY (20 statutes × 6 years)
3. **Cases completed** - cases completed per statute per FY (20 statutes × 6 years)

Two-row header on each table (statute categories + column names). The parser skips the first two rows (`row[2:]`) and uses BeautifulSoup `find_all(["td", "th"])` per row to grab all cells uniformly. Statute names appear in `<th>` tags and numeric data in `<td>` tags within the same row, so a `<td>`-first-with-`<th>`-fallback approach would short-circuit and drop the statute name; the uniform mixed-tag query captures both. Cell-by-cell verified against live FY2023 HTML.

### Source B: OALJ case-level decisions - the case backbone

**Canonical URL:**

```
https://www.dol.gov/agencies/oalj/topics/libraries/LIBWHIST
```

The OALJ Whistleblower Library. Flat HTML index linking to per-statute caselists. Each caselist links to individual ALJ decision PDFs at `oalj.dol.gov/DECISIONS/ALJ/{STATUTE}/{YYYY}/{...}.PDF`.

No JS, no pagination, no auth. **76 caselists** across all 20+ statutes; tested with 28 caselists yielded 5,838 decision PDFs; full corpus ~10K+ ALJ decisions.

**For the 7 in-scope statutes (AMLA + CFPA + TFA + SOX + STAA + FRSA + ERA):**

Live-measured 2026-05-28 by crawling every per-statute caselist slug and tagging each PDF by tribunal:

| Statute | Caselist slug(s) | Total PDFs | ALJ | ARB | Federal court |
|---|---|---|---|---|---|
| AMLA | AMLLIST1 (2022-) | 5 | 5 | 0 | 0 |
| CFPA | CFPLIST1 (2012-) | 87 | 74 | 13 | 0 |
| TFA | TAXLIST01 (2020-) | 63 | 56 | 4 | 3 |
| SOX | SOX1LIST..SOX11LIST (2003-) | 1,941 | ~1,278 | ~390 | ~273 |
| STAA | STALIST1..STALIST17 (1984-) | 2,428 | 1,597 | 748 | 83 |
| FRSA | FRSLIST1..FRSLIST3 (2008-) | 1,645 | 1,266 | 237 | 142 |
| ERA | ERALIST1..ERALIST16 (1979-) | 521 | 319 | 156 | 46 |
| **Total** | | **6,690** | **~4,595** | **~1,548** | **~547** |

Three calibration findings that contradict the original audit:

- The audit's `STAA ~1,946 ALJ` and `FRSA ~1,318 ALJ` were totals including ARB and federal-court cross-references; the ALJ-only numbers are 1,597 and 1,266 respectively.
- The audit's `ERA ~700 ALJ` overcounted by ~2x because pre-1998 ERA caselists (ERALIST1..ERALIST7) are dominated by ARB / Secretary's-Office HTML cross-references, not ALJ PDFs. Actual ALJ-only ERA population is 319.
- Each statute's `LIST0` slug (`SOX0LIST`, `STALIST0`, `FRSLIST0`, `ERALIST0`, `CFPLIST0`) is a **federal-court decision library**, not ALJ. The discover code excludes these from the per-statute ALJ scope; the tribunal classifier still tags any PDFs found there as `FEDERAL_COURT`.

**Tribunal split matters.** Not all PDFs in a caselist are ALJ decisions; some are ARB or federal-court cross-references embedded in the caselist HTML. The `decision_tribunal` discriminator (`ALJ`, `ARB`, `FEDERAL_COURT`) keeps them in one `oalj_decisions` table for cross-tribunal queries while preserving the distinction.

The ARB layer is in scope alongside the ALJ layer - it provides the **reversal-rate metric** that's essential to retaliation-enforcement effectiveness analysis.

### Source C: ARB appeals layer

**Canonical URL:**

```
https://www.dol.gov/agencies/oalj/PUBLIC/ARB/REFERENCES/CASELISTS/ARBINDEX
```

The ARB master index lists **328 monthly caselists in `MM_YYYY` format** (Jan 2000 to present) plus 25 older `MMYY`-format pages for 1996-1999 that are HTML-only and contain zero PDFs (the pre-PDF era). Each monthly `MM_YYYY` page holds 5-30 ARB decision PDFs.

Two filename conventions are observed:
- Modern (2015+): `{YYYY}-{NNNN}-{STAT}P.pdf` (e.g. `2026-0024-SOXP.pdf`)
- Older (pre-2015): `{YY}_{NNN}.{STAT}P.PDF` (e.g. `08_058.STAP.PDF`)

The discover step normalises both to `{YYYY}-ARB-{NNNNN}` (5-digit zero pad). Two-digit years 96-99 map to 1996-1999; 00-95 map to 2000-2095.

For the 7 in-scope statutes, the ARB filename filter is `SOXP | STAP | FRSP | FRSAP | ERAP | TAXP | CFPP | AMLP`. Out-of-scope ARB PDFs (`TAEP` immigration H-2A, `LCAP` Labor Certification, `DBAP` Davis-Bacon, `SCAP` Service Contract, `AIRP` aviation, `CAAP` Clean Air, `WPCP` Water Pollution, `NTSP` National Transit, `MSPP` Migrant-Seasonal, `FDAP` FDA, `FLSP` Fair Labor Standards, `PSIP` Pipeline Safety, etc.) are dropped at discover time.

ARB rows go in the same `oalj_decisions` table as ALJ rows via the `decision_tribunal` discriminator; ARB-specific fields:
- `case_number` - the ARB number normalised to `YYYY-ARB-NNNNN` form
- `appealed_from_case_number` - the ALJ docket being appealed (normalised to `YYYY-STAT-NNNNN` matching ALJ rows)
- `arb_panel_csv` - judges as CSV (only modern post-2010 ARB cover pages name the panel; older convention writes `BEFORE: THE ADMINISTRATIVE REVIEW BOARD` without names, in which case `arb_panel_csv` is NULL)
- `outcome` - additive enum: `affirmed`, `reversed`, `vacated`, `remanded`, `dismissed`, `settled`, `decision_and_order`, `unknown` (classified from cover-page heading + body language `we affirm` / `we reverse` / `we vacate`)

The join `SELECT ... FROM oalj_decisions alj JOIN oalj_decisions arb ON alj.case_number = arb.appealed_from_case_number AND alj.decision_tribunal='ALJ' AND arb.decision_tribunal='ARB'` produces the ARB reversal rate per statute, per ALJ, per FY - a load-bearing system-quality metric. The string-equality join was verified end-to-end on the calibration sample (`2015-STA-00001 SORENSON ALJ` -> `2016-ARB-00005 ARB`).

### `data.dol.gov` is a dead end

Confirmed: `data.dol.gov` is a JS-rendered SPA where every URL returns the same 11,015-byte shell. OpenDataSoft v2.1 catalog API, CKAN endpoints, sitemap.xml - all return SPA shell. `dol.gov/data` lists 3 whistleblower-relevant links, but only one is OSHA whistleblower data (and it's just the `whistleblowers.gov` landing). **No structured OSHA whistleblower dataset on data.dol.gov beyond what's at whistleblowers.gov.** Documented impossibility; the pipeline doesn't probe data.dol.gov.

---

## Data shape - what varies between sources

### Aggregate table parsing

The OSHA tables have **two-row headers** (statute categories + column names). Statute names appear in `<th>` tags; numeric data in `<td>` tags within the same row. A `<td>`-first-with-`<th>`-fallback approach short-circuits for data rows that have both, dropping the statute name. The parser uses BeautifulSoup `find_all(["td", "th"])` per row to grab all cells uniformly. Cell-by-cell live FY2023 verification confirmed (4 statutes shown):
- AMLA FY2023: HTML `[0,2,1,7,0,2,12]` = DB exactly
- SOX FY2023: HTML `[2,4,13,73,12,10,114]` = DB exactly
- CFPA FY2023: HTML `[0,3,2,11,2,2,20]` = DB exactly
- TFA FY2023: HTML `[2,2,1,28,2,4,39]` = DB exactly

### EPA suffix normalization

One quirk: the determinations table normalizes `OSHA/1904 -> OSHA` and `EPA1/EPA2 -> EPA`, but the cases_received table renders `EPA1` and cases_completed renders `EPA2` (different suffixes on the same page). The parser normalizes all variants to canonical statute names before insert.

### OALJ caselist HTML structure - metadata-rich

The caselist HTML is metadata-rich BEFORE opening any PDFs:
- Year section headers
- Docket number (caselist-page form, sometimes differs from PDF-cover form)
- Party caption (often more polished than PDF cover page)
- Decision type (caselist-short form)
- ALJ filing date
- Judge surname

This lets us batch-ingest the manifest very cheaply (one HTTP request per caselist -> flat link + metadata extraction). PDFs are then downloaded for full text + remedy details.

### PDF cover-page format

ALJ decision PDFs follow a standard structure (calibrated across 13 hand-inspected docs 2012-2026):

```
Issue Date: {MM/DD/YYYY}
CASE NO.: {YYYY-XXX-NNNNN} or OALJ Case No.: ... or OALJ No.: ...
OSHA Case No.: {NNN-NNNNN-NN}        (sometimes present)
In the Matter of: {COMPLAINANT NAME},
                                                    Complainant
                        v.
                  {RESPONDENT NAME},
                                                    Respondent
                                                                  
ALL-CAPS DECISION TYPE HEADING
...body text...
                                                                  
                                                  ___________________________
                                                  {ALL-CAPS JUDGE NAME}
                                                  Administrative Law Judge
```

Each field has a regex (anchored to first ~3 pages):
- `case_number` -> 13/13 (100%) on calibration sample
- `osha_case_number` -> 7/13 (54%); often absent on older SOX
- `complainant` -> 11/13 (85%)
- `respondent` -> 11/13 (85%)
- `judge_name` -> 13/13 (100%)
- `decision_date` -> 13/13 (100%)
- `decision_type` -> 13/13 (100%)
- `outcome` (classified to 7-class enum) -> 13/13 (100%)
- `statutes_cited_csv` -> 12/13 (92%) - the 2012 Mahmood case pre-dates codified citation style
- `remedy_*` booleans -> 100% extractable; presence varies (1/13 reinstatement, 0/13 back pay on sample)
- `arb_review_signal` -> 1/13 (Sachdev only) - this IS a true signal (not a parser miss); the boilerplate `NOTICE OF REVIEW` tail signals ARB review eligibility

**50-doc SOX scale test** (random 2003-2026): 94% no-review-needed; 98% case_number / judge_name / decision_date / decision_type fill; 96% statutes_cited / complainant; 84% respondent; **0/50 needed OCR**. ALJ decision PDFs are born-digital with first-page char counts >= 900 in every sample. The easyocr fallback is wired in but unlikely to fire in production.

### Multi-statute filings - the norm, not edge case

3 of 5 AMLA cases on the calibration sample co-plead SOX. **Multi-statute filings are common in the financial-fraud space**, so the schema captures `statutes_cited_csv` as a comma-separated list of statute codes the body cites (e.g. `AMLA,SOX`). The primary `statute` column attributes the case to its caselist source; co-pleaded statutes are queryable.

### Remedy extraction - a single `remedies_json` term-list (NOT "remedy awarded")

The shipped DB stores remedies as **one `remedies_json` column** (a JSON array of remedy terms, e.g. `["reinstatement","back_pay","compensatory_damages"]`), NOT as six separate `remedy_*` booleans. **Critical caveat: the array is populated by a context-blind keyword scan over the FULL decision text, so it captures any remedy term mentioned anywhere — including procedural-history recitations of a PRIOR proceeding and legal-standard boilerplate.** 456 rows whose `outcome` is `dismissed`/`settled`/`withdrawn`/`summary_decision_for_respondent` (i.e. the complainant did NOT win a remedy) still carry a non-empty `remedies_json`; 73 of the 290 respondent-win rows do. Therefore `remedies_json` means **"remedy term mentioned in the text", not "remedy ORDERED/AWARDED to the complainant in this decision"**, and any "complainant prevailed / received remedy" measure built on it is contaminated (~456 false positives). The fix is to restrict extraction to the ORDER/disposition paragraph and require an award verb. Specific dollar amounts are not extracted; granular dollar extraction is done via LLM-augmented post-processing.

### `decision_tribunal` discriminator

One `oalj_decisions` table holds ALJ + ARB + federal-court-cross-reference rows. The `decision_tribunal IN ('ALJ', 'ARB', 'FEDERAL_COURT')` discriminator lets queries answer "show all decisions on AMLA" (all tribunals) or "show ALJ-only outcomes" (filter). The ARB-specific columns (`appealed_from_case_number`, `arb_panel_csv`) live on the same row; they're NULL for ALJ rows. Single-table is cleaner for cross-tribunal queries like "ARB reversal rate for ALJ X over time" - the natural self-join on `case_number = appealed_from_case_number` works without a UNION.

---

## Schema

The DOL arm uses two standalone tables. No shared `documents` envelope; the `decision_tribunal` discriminator stays and ARB rows live in the same `oalj_decisions` table as ALJ rows (no separate `oalj_arb_decisions`).

### `osha_complaint_outcomes` - aggregate per-FY per-statute counts

| Column | Type | Notes |
|---|---|---|
| `outcome_id` | INTEGER PK AUTOINCR | |
| `fiscal_year` | INTEGER NOT NULL | |
| `statute` | TEXT NOT NULL | normalized statute code (OSHA, AMLA, SOX, etc.) |
| `merit_findings` | INTEGER DEFAULT 0 | |
| `settled_osha` | INTEGER DEFAULT 0 | |
| `settled_other` | INTEGER DEFAULT 0 | |
| `dismissed` | INTEGER DEFAULT 0 | |
| `kick_out` | INTEGER DEFAULT 0 | jurisdictional kick-outs |
| `withdrawn` | INTEGER DEFAULT 0 | |
| `total_determinations` | INTEGER DEFAULT 0 | |
| `cases_received` | INTEGER DEFAULT 0 | per-FY per-statute cases received |
| `cases_completed` | INTEGER DEFAULT 0 | per-FY per-statute cases completed |
| `source_url` | TEXT | the FY page URL the row was parsed from |

UNIQUE: `(fiscal_year, statute)`.

Total population: 20 statutes × 6 FYs = 120 entries each for received / completed + 120 for the 7-column determinations table. All cells populated per the cell-by-cell HTML cross-check above.

### `oalj_decisions` - case-level rows for ALJ + ARB + federal-court-cross-reference

The `decision_tribunal` discriminator is the canonical approach: ONE table holds rows from all three tribunals, distinguished by the discriminator column. The ARB and ALJ rows share most columns; ARB-specific columns (`appealed_from_case_number`, `arb_panel_csv`) are NULL on ALJ rows.

> **Regenerated from live `PRAGMA table_info` against the shipped `02build/wb.db`. 6,412 rows total (4,552 ALJ / 1,860 ARB; no FEDERAL_COURT rows shipped).** Column names below reflect the shipped DB: the date is split into **`decision_date_iso` + `decision_date_raw`** (not a single `decision_date`); cited statutes are **`statutes_cited_json`** (JSON array, not a CSV `statutes_cited_csv`); remedies are a single **`remedies_json`** blob (NOT six `remedy_*` booleans); the caselist metadata columns are **`docket_caselist`, `party_caption_caselist`, `decision_type_caselist`, `judge_caselist`, `alj_filing_date_caselist`** (no bare `party_caption`/`source_caselist_slug`); there is no `pdf_sha256`, `raw_text` (only `raw_text_preview`), or `redaction_count_signals` (it is `redaction_count`).

| Column | Type | Notes |
|---|---|---|
| `decision_id` | INTEGER PK AUTOINCR | |
| `pdf_url` | TEXT NOT NULL | (the dedup / UNIQUE key) |
| `pdf_path` | TEXT NULLABLE | local cache |
| `statute` | TEXT NOT NULL | primary listing code: `STAA` (2,473), `SOX` (1,653), `FRSA` (1,493), `ERA` (641), `CFPA` (86), `TFA` (61), `AMLA` (5). NOTE: this is the *primary* (caselist-source) statute, not exclusive — use `statutes_cited_json` for multi-statute membership |
| `decision_tribunal` | TEXT NOT NULL | `ALJ` (4,552), `ARB` (1,860). No `FEDERAL_COURT` rows in shipped DB |
| `case_number` | TEXT NULLABLE | ALJ: `2022-AML-00001`; ARB: `2026-ARB-00024`. **WARNING: ~242 rows (5.5%) disagree with the authoritative PDF-filename docket; `1991-ERA-00025` is shared across 5 unrelated PDFs — `case_number` is NOT yet safe as a join/identity key** |
| `osha_case_number` | TEXT NULLABLE | OSHA's parallel docket; often absent on older decisions |
| `appealed_from_case_number` | TEXT NULLABLE | ARB rows: the ALJ case being appealed. ALJ rows: NULL except remanded decisions carrying an ARB number as provenance |
| `complainant` | TEXT NULLABLE | title-cased from `In the Matter of` |
| `respondent` | TEXT NULLABLE | title-cased from `v. ... Respondent` |
| `judge_name` | TEXT NULLABLE | ALJ rows: signature-block name; ARB rows: NULL (use `arb_panel_csv`) |
| `arb_panel_csv` | TEXT NULLABLE | ARB rows: comma-separated Administrative Appeals Judges |
| `decision_date_iso` | TEXT NULLABLE | YYYY-MM-DD, parsed from the in-body date. NULL on 228 rows (see `fiscal_year` note) |
| `decision_date_raw` | TEXT NULLABLE | the raw date string before normalization |
| `fiscal_year` | INTEGER NULLABLE | OSHA FY (Oct 1 - Sep 30) derived **only** from `decision_date_iso`. **228 NULL (43 ALJ / 185 ARB), exactly the rows where `decision_date_iso` failed to parse — recoverable from caselist/filename date tokens but not yet backfilled. A NULL FY is a TODO, not an absence.** |
| `decision_type` | TEXT NULLABLE | verbatim heading: `ORDER APPROVING SETTLEMENT`, etc. |
| `outcome` | TEXT NULLABLE | observed: `dismissed` (1,933), `settled` (1,737), `decision_and_order` (982), `unknown` (558), `affirmed` (505), `summary_decision_for_respondent` (290), `remanded` (199), `withdrawn` (181), `reversed` (20), `vacated` (7). **WARNING: 22 `summary_decision_for_respondent` rows have a `decision_type` heading that says DENYING the respondent's motion (respondent LOST) — recode before any win/loss construct** |
| `statutes_cited_json` | TEXT NULLABLE | JSON array of cited statute codes, e.g. `["AMLA","SOX"]` (459 rows cite >1) |
| `remedies_json` | TEXT NULLABLE | JSON array of remedy *terms mentioned anywhere in the decision text*. **This is NOT "remedy AWARDED to complainant": 456 dismissed/settled/withdrawn/respondent-win rows carry a non-empty `remedies_json` from procedural-history/boilerplate recitation. Treat as "remedy term mentioned", and do NOT build a "complainant prevailed / received remedy" measure on it without the disposition-paragraph fix.** 1,279 rows non-empty |
| `arb_review_signal` | INTEGER NULLABLE | `NOTICE OF REVIEW` boilerplate presence; not confirmation of appeal |
| `page_count` | INTEGER NULLABLE | |
| `char_count` | INTEGER NULLABLE | |
| `extraction_method` | TEXT NULLABLE | `text` or `ocr` |
| `redaction_count` | INTEGER NULLABLE | |
| `raw_text_preview` | TEXT NULLABLE | leading slice of extracted text (NOT the full body) |
| `source_caselist_url` | TEXT NULLABLE | provenance |
| `docket_caselist` | TEXT NULLABLE | caselist-page docket (cross-check) |
| `party_caption_caselist` | TEXT NULLABLE | caselist-page caption (often more polished) |
| `decision_type_caselist` | TEXT NULLABLE | caselist-page short form; some carry an embedded `(ARB/ALJ Mon DD, YYYY)` date usable as a FY fallback |
| `judge_caselist` | TEXT NULLABLE | caselist-page judge surname |
| `alj_filing_date_caselist` | TEXT NULLABLE | **MISNOMER: this is the caselist-displayed DECISION-ISSUANCE date, NOT a complaint-filing date** (it equals `decision_date_iso` on 96.8% of both-populated rows). No complaint-filing date exists anywhere in the corpus, so **complaint-to-decision latency is NOT derivable** — treat this as an issuance-date cross-check only |
| `needs_review` | INTEGER NULLABLE | |
| `review_notes` | TEXT NULLABLE | |
| `ingested_at` | TEXT ISO NOT NULL | DEFAULT now |

UNIQUE: `pdf_url`.

The ARB->ALJ reversal-rate join (the headline analytic capability) is below — **but note `case_number` currently has the ~242-mismatch / shared-bogus-docket problem above, so validate join hits before relying on aggregate reversal rates**:

```sql
SELECT alj.case_number, alj.outcome AS alj_outcome,
       arb.outcome    AS arb_outcome
FROM oalj_decisions alj
JOIN oalj_decisions arb
  ON alj.case_number = arb.appealed_from_case_number
WHERE alj.decision_tribunal='ALJ'
  AND arb.decision_tribunal='ARB';
```

### Program-wide rollups

Program-wide rollups (e.g. FY2023 had 23 merit + 868 settled = 891 positive, rate 24.4%) are not stored in a separate `dol_annual_stats` table - they're aggregations over `osha_complaint_outcomes` (`SELECT fiscal_year, SUM(merit_findings), SUM(settled_osha), ... FROM osha_complaint_outcomes GROUP BY fiscal_year`). Per-statute granularity stays in `osha_complaint_outcomes`; the rollup is one query away.

---

## Pipeline

Code lives at `01grab/dol/`:

- `aggregate_stats.py` - BeautifulSoup `find_all(["td", "th"])` parser. Discovery-driven year polling: scrapes `whistleblowers.gov/factsheets_page/statistics` for FY links + HEAD-probes `FY{latest+1}` and `FY{latest+2}` as forward probes. EPA suffix normalization.
- `oalj_discover.py` - Two-source crawler:
  1. **Per-statute caselist pages** under `LIBWHIST` - walks all 7 statutes' numbered slugs (e.g. `STALIST1..STALIST17` for STAA), extracts year-section header, docket, party caption, decision-type heading, ALJ filing date, judge surname, and PDF URL. Tribunal classifier tags each PDF as `ALJ`, `ARB`, or `FEDERAL_COURT` based on URL path (`DECISIONS/ALJ/`, `ARB/DECISIONS/ARB_DECISIONS/`, `COURT_DECISIONS`) and filename suffix.
  2. **ARB monthly archives** under `ARBINDEX` - walks all 328 `MM_YYYY` monthly pages, filters PDFs to the 8 in-scope statute suffixes (`SOXP/STAP/FRSP/FRSAP/ERAP/TAXP/CFPP/AMLP`), and emits one row per PDF with `case_number` normalised to `YYYY-ARB-NNNNN` and `appealed_from_case_number` extracted from the surrounding `ALJ No. YYYY-STAT-NNNN` text.
  Dedups by `pdf_url` across both sources.
- `oalj_download.py` - SHA-256-dedup'd PDF download. Handles protocol-relative URLs (one CFPA URL was `//www.oalj.dol.gov/...`; `_abs_url` resolves to absolute).
- `oalj_extract.py` - PyMuPDF text extraction. Per-page OCR fallback via easyocr (passes PNG bytes directly to `Reader.readtext`; the previous PIL-Image bug is fixed). Fires on pre-2003 scanned ALJ decisions (rare).
- `oalj_parse.py` - Tribunal-aware parser. Detects the tribunal from the first 800 chars (`Office of Administrative Law Judges` vs `Administrative Review Board` header). ALJ branch extracts via `Issue Date:` / `CASE NO.:` / signature block. ARB branch extracts via `DATE:` / `ARB CASE NO.` / `ALJ CASE NO.` (the appealed_from join key) / `Before <PANEL>` block. Both branches share `In the Matter of` complainant/respondent extractor, statute-citation detector (now covers STAA `49 U.S.C. § 31105`, FRSA `49 U.S.C. § 20109`, ERA `42 U.S.C. § 5851` plus the original AMLA/SOX/CFPA/TFA citations), 6 remedy boolean extractors, and `statutes_cited_csv` co-pleading detector. Tribunal-specific outcome classifiers: ALJ has 7 categories; ARB adds `affirmed`/`reversed`/`vacated`/`remanded` classified from heading + body language (`we affirm`/`we reverse`/`we vacate`).
- `run.py` - Orchestrator. Aggregate stats -> discover (per-statute + ARB monthly) -> download -> extract+parse -> JSONL artefact. Default tribunals: `ALJ` + `ARB`; CLI flag `--no-arb-monthly` skips the appellate layer for quick re-runs.
- Build-time validation checked 251 per-field assertions across 52 hand-verified docs (14 original AMLA/SOX/CFPA/TFA ALJ + 9 STAA ALJ + 10 FRSA ALJ + 10 ERA ALJ + 9 ARB across statutes) on case_number / decision_date / judge_name (ALJ) / appealed_from / outcome / statutes_cited, all passed.
- `llm_schema.py` - Pydantic schemas for LLM-augmented respondent extraction (84% regex fill could hit 95%+) and granular remedy-amount extraction.

### Expected counts at scale

> **SHIPPED ACTUALS (live DB 2026-05-29):** `osha_complaint_outcomes` = **120** rows; `oalj_decisions` = **6,412** rows (**4,552 ALJ + 1,860 ARB**, no `FEDERAL_COURT` rows shipped). There is **no `annual_stats`/`dol_annual_stats` table** — program-wide rollups are aggregations over `osha_complaint_outcomes` (see "Program-wide rollups" above). The pre-load estimates below were the discovery-time projections; the shipped corpus is the canonical count.

| Table partition | Estimated rows (pre-load projection) | Notes |
|---|---|---|
| `osha_complaint_outcomes` | 120 (20 statutes × 6 FYs) — **matches shipped** | All-statute aggregates; cases_received + cases_completed populated |
| `oalj_decisions` ALJ rows | ~4,595 projected → **4,552 shipped** | 7 in-scope statutes |
| `oalj_decisions` ARB rows | ~1,548 + monthly-archive dedup projected → **1,860 shipped** | per-statute cross-refs + ARB monthly archives, deduped on `pdf_url` |
| `oalj_decisions` FEDERAL_COURT rows | ~547 projected → **0 shipped** (not loaded into the shipped DB) | the LIST0 federal-court libraries were tagged at discovery but not ingested |

Total `oalj_decisions` rows in the shipped DB: **6,412** (the earlier "~7,800-8,400 after dedup" projection over-counted; the shipped corpus is 6,412).

Raw text storage: ~14 MB for the 4 FinCEN statutes ALJ-only; ~60 MB for the 7 statutes ALJ-only; ~100 MB with ARB layer included.

---

## Verification

### Live FY2023 cell-by-cell verification - PASS

Re-ran `aggregate_stats.py::fetch_and_parse()` against live `whistleblowers.gov/factsheets_page/statistics/FY2023` (HTTP 200, 164,492 bytes). All 20 statute rows match perfectly across all three tables. The four FinCEN-relevant statutes:

- AMLA FY2023 determinations: HTML `[0,2,1,7,0,2,12]` = DB exactly
- SOX FY2023: HTML `[2,4,13,73,12,10,114]` = DB exactly
- CFPA FY2023: HTML `[0,3,2,11,2,2,20]` = DB exactly
- TFA FY2023: HTML `[2,2,1,28,2,4,39]` = DB exactly

cases_received + cases_completed cells (the second pair of tables on each FY page):
- AMLA FY2023: HTML received=9 / DB 9, HTML completed=12 / DB 12
- SOX FY2023: HTML received=106 / DB 106, HTML completed=114 / DB 114
- CFPA FY2023: HTML received=36 / DB 36, HTML completed=20 / DB 20
- TFA FY2023: HTML received=38 / DB 38, HTML completed=39 / DB 39

Per-statute totals FY18-23 from the published tables: AMLA=21 (positive-outcome rate 14.3%), SOX=803 (20.5%), CFPA=192 (21.4%), TFA=110 (18.2%). All four verified exactly.

### OALJ 14-doc end-to-end test - 70/70 assertions pass

Hand-verified across the 4 financial statutes (5 AMLA full coverage + 3 CFPA + 3 TFA + 3 SOX). Every field assertion holds.

### 50-doc SOX scale test - high fill rates

Random sample 2003-2026:
- 6% needs_review (94% no-review)
- 98% case_number / judge_name / decision_date / decision_type
- 96% statutes_cited / complainant
- 84% respondent (the weakest field; respondent regex can be refined via LLM)
- **0/50 needed OCR** - confirms born-digital corpus

### Outcome distribution sanity check

14-doc calibration sample yielded: settled 6, dismissed 5, withdrawn 2, summary_decision_for_respondent 1, unknown 1 (Keller TFA reconsideration order - genuinely ambiguous). Settlement/dismissal dominance matches the shape of the OSHA aggregate data (where settlements + dismissals dominate and merit findings are rare).

### Internal consistency

All 120 `osha_complaint_outcomes` rows (20 statutes × 6 FYs FY2018-FY2023, verified vs live DB 2026-05-29) satisfy `total_determinations == merit + settled_osha + settled_other + dismissed + kick_out + withdrawn` (the parser computes `total` rather than reading the printed total, so this is tautological - but the cell-by-cell live HTML match independently confirms no off-by-one).

### Manual spot-check at scale

Stratified sample of ~20 rows across statutes, decision_tribunals (ALJ + ARB), and FY ranges is hand-verified post-load. ARB reversal-rate sanity-checked against published ARB statistics. The `needs_review` boolean routes ambiguous docs to manual eyeballing - at 6% rate on the 50-doc SOX scale test, manual review at full corpus scale is ~360 docs across the 7 in-scope statutes (tractable). Remedy amounts (specific dollar figures) are intentionally NOT extracted as numerics; the `remedy_*` columns are booleans for "was this type of remedy awarded?", and granular dollar extraction is deferred to LLM-augmented post-processing for remedy-amount-sensitive analysis.

### Per-new-statute small-N verification (STAA + FRSA + ERA + ARB)

Sampled 10 ALJ PDFs per new statute spanning the full year range of each caselist (1986-2016 STAA, 2008-2018 FRSA, 2000-2018 ERA) plus 10 ARB decisions across statutes (2008-2026). Each PDF hand-inspected against the parser output. Build-time validation asserted 251 fields across 52 PDFs (14 + 9 + 10 + 10 + 9) and all passed.

**STAA (9 ALJ docs, 1986-2016)** - the 1986 doc is a scanned PDF requiring OCR. All other fill rates are 100% on key fields. Heterogeneity captured:
- Older lists (STALIST7 era) lack year-section headers; modern lists (STALIST17) include them.
- The `OSHA ex rel. <complainants>` multi-complainant format (Foxx 2014) flattens to first complainant in the regex; flagged as known limitation.
- The 2008-2010 mixed-case "Before: <Judge>" header captures judge names in mixed case (`Daniel F. Solomon`); modern signature blocks are ALL-CAPS.

**FRSA (10 ALJ docs, 2008-2018)** - all key fields 100%. Heterogeneity captured:
- 2009-FRS-15 uses `Case Number 2009 FRS 15` (space-separated, no dashes); parser normalises to `2009-FRS-00015`.
- Consolidated cases (e.g. Mosbrucker: `2015-FRS-00029 + 2015-FRS-00030` in one PDF) extract the first case number; the second is preserved in `decision_type_caselist`.
- The Silva 2012 case has decision-type heading `DISMISSAL OF COMPLAINT - LOSS OF JURISDICTION` (the `DISMISSAL` prefix was added to the parser's prefix list).

**ERA (10 ALJ docs, 2000-2018)** - 100% case_number / date / judge_name / complainant. Heterogeneity captured:
- 2 of 10 ERA docs (Armstrong 2012, Reid 2000) carry BOTH `ALJ CASE NO.` and `ARB CASE NO.` on the cover page (remanded cases). The parser routes the ARB number into `appealed_from_case_number` on the ALJ row as provenance. The Reid case's decision heading is `SUPPLEMENTAL DECISION AND ORDER ON REMAND` - now correctly classified as `decision_and_order` (a fresh ALJ merits ruling after ARB remand), not `remanded` (which only fires on `ORDER OF REMAND` / `DECISION AND ORDER OF REMAND`).
- BOOKER 2016 decision-type is `ORDER GRANTING MOTION FOR SUMMARY DISPOSITION` - the parser now handles `SUMMARY DISPOSITION` and `SUMMARY JUDGMENT` synonyms in addition to the OALJ-procedural `SUMMARY DECISION`.

**ARB (9 docs, 2008-2026)** - 100% case_number, 100% appealed_from_case_number, 100% decision_date. Heterogeneity captured:
- Modern ARB cover pages (2015+) use `DATE: <Month DD, YYYY>` (vs ALJ's `Issue Date: <DD Month YYYY>`); the parser has a tribunal-routed date extractor.
- `ALJ CASE NO.` line carries the appealed-from docket directly; observed two OCR variants: standard `CASE NO.` and the typo `CASE N0.` (digit zero) in `20_064_SOXP.PDF` - the parser regex accepts both `N[O0]`.
- The 8-judge ARB panel block `Before <NAME>, Chief Administrative Appeals Judge, and <NAME>, Administrative Appeals Judge` is captured into `arb_panel_csv` for modern (2010+) decisions; pre-2010 ARB writes `BEFORE: THE ADMINISTRATIVE REVIEW BOARD` without naming the panel and yields `arb_panel_csv=NULL`. We do not synthesise panel data we cannot see.
- Body-language outcome classification: `DECISION AND ORDER` with `we affirm` -> `affirmed`; `we reverse` -> `reversed`; `we vacate` -> `vacated`; otherwise generic `decision_and_order`. Verified on 2025-0087-TAXP (TFA "we affirm").

### ARB->ALJ join verification

The string-equality join was end-to-end verified on the small-N corpus by downloading the specific ALJ PDF that one of our 10 ARB samples appeals from:

- ARB `2016-ARB-00005` (16_005.STAP.PDF) carries `appealed_from_case_number=2015-STA-00001`.
- The corresponding ALJ PDF `SORENSON_KELLY_v_TERRACARE_ASSOCIATES_2015STA00001` parses to `case_number=2015-STA-00001`.
- String-equality join hits; ALJ outcome was `decision_and_order` (merits denial), ARB outcome was `dismissed` (appeal dismissed for failure to file conforming brief).

This proves the join's primary key contract (uniform `YYYY-STAT-NNNNN` formatting across both tribunals) holds. The other 8 ARB samples target ALJ dockets outside the small-N download set; their `appealed_from_case_number` values are syntactically valid join keys and will hit when the full corpus is loaded.

### Blind spots flagged in small-N

- **Scanned pre-1998 ERA decisions** likely require OCR but were not in the 10-doc ERA sample (which started at 2000). The OCR path is now fixed (PIL Image bug was replacing easyocr's expected bytes input); the scale-up run will surface the true scan rate.
- **Multi-complainant ALJ PDFs** (Foxx 4-complainant STAA, Mosbrucker 2-complainant FRSA) flatten to first complainant. For consolidated multi-case PDFs the parser emits one row per PDF, not one per case_number. Documented limitation; future work could split these post-extract.
- **Pre-2010 ARB without named panel** yields empty `arb_panel_csv`. This is the source convention, not a parser miss.
- **MAHMOOD-style ALJ cover with body citation to a precedent ARB case** was initially mis-extracting the precedent ARB number as `appealed_from_case_number`. Fixed by restricting the ALJ-on-cover ARB-number detection window to the first 500 chars (the header block), not the first 1500 chars.
