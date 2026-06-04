# FTC - the control case

The FTC has **no formal whistleblower program**. It accepts anonymous and confidential complaints, enforces consumer protection and antitrust law, but pays no monetary awards and has no retaliation investigation authority for FTC disclosures specifically. It's in this repo as the **counterfactual arm of the comparative analysis**: what does enforcement look like without a program?

This is the structural answer to "do whistleblower programs cause additional enforcement, or is enforcement orthogonal to program design?" - FTC is the comparison point for that question.

---

## Program structure (or lack thereof)

The FTC has **confidentiality for tips** but no monetary awards, no retaliation investigation authority, no retaliation relief mechanism. Per **GAO-26-107650 Table 1**:

| Feature | FTC status |
|---|---|
| Pays monetary awards | N/A (no program) |
| Investigates retaliation | N/A |
| Provides relief for retaliation | N/A |
| Provides confidentiality for tips | Yes |

OSHA is **not authorized** to investigate retaliation for disclosures made to FTC specifically (unlike for SOX, AMLA, CFPA, TFA disclosures).

### Enforcement track record despite no incentive program

FTC recoveries by fiscal year, as published in GAO-26-107650 Table 6:

| FY | Recovery |
|---|---|
| 2019 | $971.1M |
| 2020 | $5,650.0M (spike due to large settlements) |
| 2021 | $562.1M |
| 2022 | $639.8M |
| 2023 | $623.6M |
| 2024 | $340.8M |

**$8.79B total recovered FY2019-2024 through enforcement using only informal tips and no monetary incentive.** This number is the FTC arm's headline contribution to the comparative analysis - it's the denominator against which the SEC/CFTC/IRS/FinCEN award-program effectiveness gets measured.

**The AMG Capital structural break.** The post-2020 recovery decline is confounded by a legal shock, not a tip-flow change: in **AMG Capital Management, LLC v. FTC (2021)** the Supreme Court held unanimously that **FTC Act §13(b) does not authorize equitable monetary relief** (restitution/disgorgement), eliminating the route through which the FTC had recovered most consumer redress for decades. The FY2024 drop to $340.8M reflects this curtailment of the FTC's redress toolkit (forcing reliance on §19 and rulemaking-penalty pathways) as much as any underlying enforcement-volume shift. Any "recovery per program" reading of the FTC trend must hold AMG constant rather than attribute the decline to the absence of a whistleblower incentive.

**Recovery attribution caveat.** FTC recovery figures include **consumer redress** (money returned to victims), which is categorically different from SEC/CFTC monetary sanctions. Any cross-program "recovery per program" comparison must account for this. FTC is the control case for enforcement-volume questions, not award-program-design questions. It can answer "do agencies with no incentive program still recover at X scale?" - it cannot answer "what claimant award fraction is optimal?"

### The Consumer Sentinel Network

The FTC operates the **Consumer Sentinel Network** - **6,495,932 consumer reports in CY2024** (5.17M in 2022, 5.42M in 2023, 3.24M in 2019). The underlying database is restricted to law enforcement, but the FTC publishes an annual **Data Book** PDF every February-March and posts the underlying ~130 raw CSVs in a ZIP archive alongside. Sentinel is the largest tip-receipt infrastructure in the federal landscape and operates **without paying anyone a single dollar**, which makes it the structural counterfactual to incentive programs.

> **USAGE CAVEAT (do not misuse Sentinel as an insider-tip denominator).** Sentinel reports are **consumer-fraud-VICTIM self-reports** (top CY2024 categories: Credit Bureaus/Information Furnishers, Identity Theft, Imposter Scams, Online Shopping) — a categorically different actor from a corporate INSIDER whistleblower with non-public knowledge of an employer's securities/AML violations (the SEC/CFTC/FinCEN reporter). Sentinel volume is therefore **NOT a valid denominator for "how many insider whistleblowers come forward without an incentive."** FTC validly answers the *enforcement-volume* question ("do agencies recover at scale with no award program?"); it cannot answer the *insider-tip-supply* question. Frame Sentinel as enforcement-context, not as an insider-tip comparator.

For the comparative analysis, the Sentinel headline volumes are the closest thing the federal landscape has to a "no-incentive-program at scale" *enforcement-context* denominator. Direct CY2018-CY2024 magnitudes for context against SEC/CFTC/IRS tip volumes (subject to the actor caveat above):

| CY | Total reports | Fraud reports | $ lost to fraud | Median loss |
|---|---|---|---|---|
| 2018 | 2,997,519 | 1,427,563 | $1.48B | $375 |
| 2019 | 3,240,749 | 1,697,934 | $1.90B | $320 |
| 2020 | 4,772,748 | 2,184,531 | $3.31B | $311 |
| 2021 | 5,763,653 | 2,789,161 | $5.89B | $500 |
| 2022 | 5,173,129 | 2,369,527 | $8.77B | $650 |
| 2023 | 5,416,059 | 2,566,261 | $10.02B | $500 |
| 2024 | 6,495,932 | 2,600,678 | $12.54B | $497 |

Fraud-loss dollars grew **~8x** over six years (CY2018 -> CY2024), reports grew **~2.2x** over the same window, against zero monetary incentive being paid to any reporter. The Data Books carry per-year aggregates that map cleanly to a small `ftc_sentinel_annual` table plus per-state breakdowns to `ftc_sentinel_state_year`, with the full category / age / contact-method / payment-method / metropolitan-area breakdowns preserved as JSON blobs on the annual row. The data shape and ingest path are described in **Source E** below.

Note on year-over-year restatement. Each year's Data Book includes a year-by-year totals table that restates prior years' values as late reports trickle in. CY2022 fraud reports as published in the CY2022 Data Book were 2,369,527; in the CY2024 Data Book they were restated to 2,572,424. The pipeline stores the value AS PUBLISHED in that year's Data Book - the `pdf_url` column on `ftc_sentinel_annual` is the citation source, so analysts can choose either snapshot.

### Legislative context - H.R. 10118 and the GAO report

The **FTC Whistleblower Act of 2024 (H.R. 10118)** - sponsored by Schakowsky & Trahan - would have created a 10-30% whistleblower award program at the FTC. **It died in committee.** The same Congress members who introduced H.R. 10118 commissioned **GAO-26-107650**, which produced the comparative tables this repo cross-validates against. The legislative attempt and the GAO request are themselves evidence that policymakers recognize a gap - context worth preserving when the FinCEN comment discusses where the federal whistleblower architecture is headed.

### NDA challenges - GAO finding

FTC officials told GAO that **NDAs sometimes limited or delayed disclosures from corporate insiders**. Some individuals declined to cooperate with FTC investigations entirely due to NDA obligations. This is a direct consequence of having no whistleblower protection framework - there's no legal shield for disclosures to the FTC.

---

## Data sources

### Source A: FTC Legal Library - Cases & Proceedings (HTML)

**Canonical URL:**

```
https://www.ftc.gov/legal-library/browse/cases-proceedings
```

HTML pagination, 305 listing pages observed (`?page=0..304`), ~21 case anchors per full page. The endpoint is accessible via `httpx` GET with the pipeline UA `fincen-whistleblower-analysis [<your-contact-email>]`. No rate limiting observed at reasonable rate.

**FTC detail pages return HTTP 200** to both the pipeline UA and a standard browser UA. Five representative case detail URLs verified:

```
Pipeline UA results:
  200 1,002,549B  .../x250009-superior-servicing-llc-ftc-v
  200   993,877B  .../242-3029-cmg-media-corporation-matter
  200 1,346,915B  .../221-0114-caremark-rx-zinc-health-services-et-al-matter-insulin
  200   991,932B  .../shutterstock-inc
  200 1,003,146B  .../im-mastery
Browser UA: identical 200s, identical sizes.
```

### Source B: data.gov enforcement CSVs - the historical backfill

Three canonical CSVs at `ftc.gov/system/files/attachments/data-sets/`:

| File | Rows | FY range | Notes |
|---|---|---|---|
| `ftc_merger_enforcement_actions_2.csv` | 433 | FY1996-FY2021 | |
| `ftc_nonmerger_enforcement_actions_2.csv` | 167 | FY1996-FY2020 | |
| `ftc_civil_penalty_actions_2.csv` | 44 | FY1996-FY2020 | |

**Combined: 644 historical rows FY1996-FY2021.** These CSVs are the historical backfill that complements the HTML scrape's modern coverage. The merger and nonmerger CSVs use the same column set:

```
MatterEnforcementFY    (int FY)
MatterEnforcementDate  (MM/DD/YYYY h:mm)
MatterNumber           (e.g. "1910110")
MatterName             (string)
MatterIndustry         (e.g. "Retail - Other") - contains unicode en-dash
Matterhyperlink        (string wrapped in #...# - strip)
MatterEnforcementType  (categorical)
```

Civil penalty has slightly different columns (`MatterType` instead of `MatterIndustry`).

Quirks confirmed empirically:
- `Matterhyperlink` is wrapped in `#...#` octothorpes (strip both)
- Some rows have NULL `MatterEnforcementDate` ("Restructured Abandoned" / "Fix-it-First" actions)
- 13 of 433 merger rows + 2 of 167 nonmerger rows have non-`http`-prefixed hyperlinks after stripping (confidentiality holds) - store as NULL
- Industry strings contain `-` (en-dash) and `?` placeholders for unicode that CSV writers can corrupt; preserve raw bytes

CSV coverage ends mid-FY2021. The HTML scrape covers FY2019-present; the **overlap zone is FY2019-FY2021** which lets us cross-validate filing dates between sources.

### Source C: FTC Performance Reports and GAO-26-107650 (aggregate) - reference only, not yet ingested

FTC Performance Reports and GAO-26-107650 publish reliable FY2019-2024 aggregate data: enforcement actions, penalties, consumer redress, total recoveries (the GAO Table 6 figures quoted under "Enforcement track record" above). These are used as **prose/cross-reference context** for the comparative analysis. There is **no FTC enforcement-aggregate table in the database today** - the FTC arm is currently case-level (`ftc_cases` + `ftc_case_documents`) plus the Consumer Sentinel tables (Source E). A structured FY-grain enforcement-aggregate layer (an `ftc_annual_stats` mirror of `irs_annual_stats`, carrying penalties / consumer-redress / total-recoveries per FY with GAO Table 6 as the cross-validator) is a planned addition, not present in the schema.

### Source D: data.gov FTC organization - broader inventory

The data.gov FTC organization has 95 datasets total. Beyond the 3 enforcement CSVs in Source B and the Consumer Sentinel Data Books in Source E, FTC publishes:
- Do Not Call Reported Calls + Data Books (out of scope - consumer-reporting volume, not enforcement)
- HSR Merger Filings by Month (dropped permanently - premerger-filing volume is structurally different from enforcement and doesn't bear on the whistleblower comparison)
- HSR Transactions/Filings/Second Requests by FY (same reason)

### Source E: Consumer Sentinel Network Data Books - the no-incentive denominator

Each calendar year FTC publishes an annual Data Book PDF (91-92 pages, e.g. `csn-annual-data-book-2024.pdf`) AND posts the underlying ~130 raw CSV files in a ZIP archive at `ftc.gov/system/files/ftc_gov/data/`. The CSV ZIP is the ingestion source; the PDF is the citation source. The mapping is one PDF -> one ZIP -> one row in `ftc_sentinel_annual` + 52 rows in `ftc_sentinel_state_year`.

URL pattern is **irregular year by year** (lowercase / Title-Case / `%20`-spaced / `Final PDF.pdf`-suffixed / `/documents/reports/` vs `/ftc_gov/pdf/`). The pipeline's discovery function visits each year's landing page at `ftc.gov/reports/consumer-sentinel-network-data-book-{y}` (and three alternate patterns for older years) and extracts the PDF link from the page. The CSV ZIP URLs themselves are observed at `ftc.gov/site-information/open-government/data-sets` and are stable enough to embed in a lookup table:

| CY | Format | URL on ftc.gov | Size |
|---|---|---|---|
| 2024 | csv_zip | `.../ftc_gov/data/csn-data-book-2024-csv.zip` | 120 KB |
| 2023 | csv_zip | `.../ftc_gov/data/CSN-Data%20Book-2023.zip` | 107 KB |
| 2022 | csv_zip | `.../ftc_gov/documents/CSN-databook-2022-CSVs.zip` | 109 KB |
| 2021 | csv_zip | `.../ftc_gov/data/Consumer%20Sentinel%20Network%20Data%20Book%202021%20Zip%20Archive.zip` | ~120 KB |
| 2020 | csv_zip | `.../documents/reports/consumer-sentinel-network-data-book-2020/databook_2020.zip` | ~110 KB |
| 2019 | csv_zip | `.../data-sets/consumer_sentinel_data_book_2019_data.zip` | 112 KB |
| 2018 | csv_zip | `.../data-sets/consumer_sentinel_data_book_2018_data_1.zip` | 82 KB |
| 2017 | csv_zip | `.../consumer-sentinel-network-data-book-2017-inside-numbers/...zip` | ~100 KB |
| 2010-2016 | xls / xlsx | various `.../data-sets/csn-data-book-cy-{Y}*.xlsx` | 200-500 KB |

CY2017-CY2024 ship a `CSVs/` subfolder with ~130 individual CSV files per year covering every table in the PDF. Schema is **stable across CY2018-CY2024**: same file names (e.g. `{Y}_CSN_Number_of_Reports_by_Type.csv`, `{Y}_CSN_Fraud_Reports_by_Amount_Lost.csv`, `{Y}_CSN_State_Fraud_Reports_and_Losses.csv`, `{Y}_CSN_State_Rankings_Fraud_and_Other_Reports.csv`, `{Y}_CSN_Report_Categories.csv`), same column layouts. The pipeline locates files by case-insensitive substring on the year-prefixed name, so a small inter-year drift in naming would not break ingestion.

The CSV bundles carry the same numbers as the PDF tables and are trivially machine-readable. The PDF URL is stored as `pdf_url` for human citation. CY2008-CY2016 use legacy XLS/XLSX workbooks; those years are in the URL table for completeness but XLSX parsing is not the same code path as the modern CSV-ZIP path — they're populated separately when added, with the same `ftc_sentinel_annual` row shape.

---

## Data shape - what varies between cases

### URL discrimination - non-case content under `/cases-proceedings/`

The FTC Legal Library lives under `/legal-library/browse/cases-proceedings/`, but that path also contains a mix of non-enforcement content the FTC publishes as separate Drupal node types under the same URL prefix:
- `public-statements/` (~731 rows)
- `closing-letters/` (~172)
- `merit-brief/` (~134)
- `petitions-quash/` (~46)
- `staff-letters/` (~10)

About 54% of URLs under `/cases-proceedings/` are not actual enforcement cases. The pipeline's listing regex restricts to **one-segment-after `/cases-proceedings/`**:

```python
^/legal-library/browse/cases-proceedings/([^/?#]+)(?:[?#].*)?$
```

Even this is insufficient on its own. Some single-segment URLs are themselves **hub pages**, not cases:
- `adjudicative-proceedings` (its own 10-page listing)
- `commissioner-statements` (51 pages)
- `process-enforcement`
- `resolution-referrals-bbb-national-programs`
- `commission-letters`

These are caught by **defense in depth**: maintain a hub-slug REJECT_SET AND require `<article class="node--type-case">` element to be present on the candidate detail page. A page returning 200 but lacking the case article is a hub or other non-case page; it's discarded.

The defense-in-depth check is orthogonal to the URL filter: a sweep of listing pages 0/50/100/150/200/250/300 found result rows of 5 distinct Drupal node types (`node--type-case`, `node--type-public-statement-legal`, `node--type-closing-letter`, `node--type-merit-brief`, `node--type-petition-to-quash`) mixed in the same paginated view. The FTC's own browse facets label these as separate **Record Types** ("Closing Letters", "Commissioner Statements", "Merit Brief", "Petitions to Quash", "Staff Letters") rather than as enforcement cases. The URL discriminator and the article-class discriminator agree on which rows are cases; either one alone is sufficient, both together is the cheap belt-and-suspenders.

**Filter verification — per-category evidence (N=82 hand-fetched samples, 18 per category except staff-letters where N=10 exhausts the population).** Every sampled URL returned `HTTP 200` with the pipeline UA `fincen-whistleblower-analysis [<your-contact-email>]`. Body-text on these pages is metadata only (mean 131-301 chars) - the substantive content lives in a single attached PDF per page (mean 1.0-1.89 PDFs per page). **Every dropped category is non-enforcement-action content.** The URL filter is the primary discriminator.

| Category | N | Drupal node type | Matter# present | Maps to existing case | Has $ / penalty signal | Evidence quote | Verdict |
|---|---|---|---|---|---|---|---|
| `public-statements` | 18 | `public-statement-legal` | 7/18 (4 rulemaking R/P numbers, 3 enforcement matters) | 3/7 | 0/18 | "Statement of Commissioner ... In the Matter of Care.com" - commentary on a case captured separately under `/carecom-inc-ftc-v` | **EXCLUDE.** Commissioner commentary; FTC's own facet calls these "Commissioner Statements", a distinct Record Type. The referenced cases (Care.com, DaVita, MoviePass, Asbury Auto, Passport Auto, Gravy/Mobilewalla) are already captured in the surviving 918. |
| `closing-letters` | 18 | `closing-letter` | 18/18 (7/18 = `P074204`, the Made-in-USA sweep) | 1/18 | 0/18 | Electrolux PDF (downloaded + read): *"the staff has decided not to pursue this investigation any further. This action should not be construed as a determination that there was no violation of Section 5..."* - explicit NO-ACTION outcome | **EXCLUDE.** These are notices of investigations **closed without enforcement**, the inverse of the analytic target. Published selectively (sweeps + high-profile names), so they cannot serve as a denominator of "all closed investigations." Including them would conflate "enforcement action" with "no enforcement action". |
| `merit-brief` | 18 | `merit-brief` | 0/18 | inferable from H1 caption (e.g., `141-0200-1-800-contacts-inc-matter`, `172-3021-consumer-defense-llc-et-al`, `2010031-us-anesthesia-partners-inc-ftc-v`) | 0/18 | "FTC v. Consumer Defense, LLC (9th Cir.), Answering Brief" - appellate-court procedural filing in an active case | **EXCLUDE.** These are FTC appellate briefs filed IN existing enforcement cases. The underlying case is already in the surviving 918; including the brief as a separate enforcement_action row would double-count the same case. `article:published_time` is also broken on this category (8/8 carry `2025-03-27T13:53:34`, a site-wide bulk-update timestamp, not the brief filing date). |
| `petitions-quash` | 18 | `petition-to-quash` | 18/18 (CID matter numbers) | 12/18 | 0/18 | "Commission Order Denying Petitions to Quash or Limit Civil Investigative Demands" - procedural order in a pre-litigation CID dispute | **EXCLUDE.** *Closest call.* These are procedural fights over Civil Investigative Demands - pre-enforcement, not enforcement outcomes. 12/18 sampled trace back to a real case in the surviving 918 (we already capture the enforcement outcome there); the other 6/18 represent investigations that never became public cases (extrapolation: ~14 of 46 total). Per the comparative-analysis goal (enforcement actions + recoveries vs. whistleblower programs), pre-enforcement procedural filings sit in a different layer. Selectively published, so cannot be a complete denominator of "investigations attempted." |
| `staff-letters` | 10 | `public-statement-legal` (same as public-statements) | 1/10 | 1/1 | 0/10 | "Eyeglass Rule Model Warning Letter #2", "Model Letter sent to Tech Companies from Chairman Ferguson" - templates and policy advocacy | **EXCLUDE.** Model letters, hearing testimony, policy-advocacy letters to other agencies (FTC+DOJ to EPA). No enforcement specificity in 9/10 samples. The 1 sample with a matter number is testimony at a state COPA hearing - not an enforcement action either. |

The verification covered **82/1,093 = 7.5% of the dropped population** with the worst-case sample size for petitions-quash (40%) and the entire population for staff-letters (100%). All five categories are non-enforcement-action content; the URL filter at `01grab/ftc/legal_library.py:31-33` lists all five in its hub-slug REJECT_SET.

### Drupal field inventory on case detail pages

Inside `<article class="node--type-case">`, 10 Drupal field selectors are populated:

| Selector | Present | Notes |
|---|---|---|
| `field--name-field-matter-number` | 6/8 sampled | e.g. `X250009`, `242 3029`, `221 0114`. Two newest BCP cases (shutterstock-inc, im-mastery) have no matter number on the page. |
| `field--name-field-docket-number` | 4/8 | Federal-court docket like `2:24-cv-02163-GMN-MDC` for FTC-v cases; commission docket like `9437` for In-the-Matter cases |
| `field--name-field-case-status` | 8/8 | `Pending` / `Closed` - rock solid |
| `field--name-field-enforcement-type` | 4/8 | `Part 2 Consents`, `Part 3 Administrative Complaints`, `Federal Injunctions` |
| `field--name-field-federal-court` | 2/8 | Only on Federal-court cases (e.g., `District of Nevada`) |
| `field--name-field-long-title` | 8/8 | Full case caption with all defendants - reliable text field |
| `field--name-field-tags-view` | 8/8 | Tags with anchor texts + hrefs - best signal for bureau + topic classification |
| `field--name-field-document-multi` | 8/8 | List of linked PDFs (Complaint, Stipulated Order, etc.) |
| `field--name-field-press-releases` | 8/8 | Title + URL of associated press release |
| `field--name-field-date` | 8/8 | **NOT a per-case date** - this is the site-wide "last updated" footer (`May 21, 2026` on every page). Not used. |
| `<meta property="article:published_time">` | 8/8 | ISO datetime - matches `MatterEnforcementDate` within ±0-7 days for cross-validated cases. Used as the filing-date proxy. |

### Filing date - `article:published_time` as the HTML source

`<meta property="article:published_time">` is a reliable filing-date proxy on case detail pages. Cross-checked against `ftc_nonmerger_enforcement_actions-2019-q4.csv` for 5 overlap-zone cases:
- 4/5 matched `MatterEnforcementDate` to the day
- 5th (Surescripts) differed by 7 days (press-release-vs-official-action date)

The schema captures filing_date with a `filing_date_source` enum so analysis can distinguish CSV-sourced from HTML-meta-sourced dates if cross-source variance matters. For combined records (HTML+CSV merged on matter_number), CSV date wins because it's the official record.

### Slug drift

URL slugs drift over time. Three URL slugs that worked historically returned **HTTP 404** during testing: `172-3175-musclepharm`, `172-3186-musical-ly`, `181-0098-illumina-grail`. The pipeline must handle slug drift - `200 + <article class="node--type-case">` is the trustworthy "real case still exists" signal.

### Matter number normalization

`matter_number` cross-source dedup uses a normalized form. CSV stores `"2423029"` (no spaces); HTML displays `"242 3029"` (with space). Both normalize to the same key by stripping whitespace. **The normalizer also strips dashes** - if any HTML page renders `"242-3029"`, that variant matches as well. This is preemptive defense against silent dedup failure at scale.

### Bureau and case-type classification

Bureau is derived from `field-tags-view` semantically:
- `Bureau of Competition` -> `competition`
- `Bureau of Consumer Protection` -> `consumer_protection`
- Both tags present -> `Both`
- Neither -> `Unknown`

Case type is derived from bureau + tags + URL: `competition`, `consumer_protection`, `privacy`, `merger`, `civil_penalty`, `unknown`. Title-keyword heuristics would mis-route statements (`coppa-rule-amendments` looks like `privacy`; merger-guidelines memos look like `competition`) - the semantic-tag approach hits 100% fill rate on the HTML sample.

### Pagination iteration

The listing iterator at `?page=0..304` must tolerate intermittent empty pages (`page=1` returned 0 anchors in one test) without breaking. The iterator continues until 3 consecutive empty pages.

---

## Schema

The FTC arm uses two standalone tables (no shared `documents` envelope; case-level granularity differs from SEC's claimant-level so a unified envelope would be awkward).

### `ftc_cases` - one row per enforcement case

| Column | Type | Source | Notes |
|---|---|---|---|
| `case_id` | INTEGER PK AUTOINCR | | |
| `source` | TEXT enum | `html`, `csv_merger`, `csv_nonmerger`, `csv_civil_penalty` | provenance |
| `source_url` | TEXT NOT NULL | canonical link | |
| `slug` | TEXT NULLABLE | one-segment-after for html source | |
| `matter_number` | TEXT NULLABLE | normalized (whitespace + dash stripped) | dedup key when HTML+CSV both cover a case; ~88% fill (avg 6/8 HTML, 100% CSV) |
| `matter_number_raw` | TEXT NULLABLE | as-displayed (e.g. `242 3029`) | |
| `docket_number` | TEXT NULLABLE | federal-court or commission docket | |
| `case_name` | TEXT NULLABLE | short display title | |
| `defendants_long_title` | TEXT NULLABLE | full caption with all parties | 100% HTML, 0% CSV |
| `case_status` | TEXT enum NULLABLE | observed values (live DB): `Pending` (401), `Closed` (134), `Under Order` (9), NULL (2,128 — mostly CSV rows + HTML pages without the status field) | ~20% filled overall |
| `enforcement_type` | TEXT NULLABLE | `Part 2 Consents`, `Part 3 Administrative Complaints`, `Federal Injunctions`, etc. | 50% HTML, 100% CSV |
| `federal_court` | TEXT NULLABLE | e.g. `District of Nevada` | ~25% HTML, 0% CSV |
| `bureau` | TEXT enum | `Bureau of Competition`, `Bureau of Consumer Protection`, `Both`, `Unknown` | 100% |
| `case_type` | TEXT enum | `competition`, `consumer_protection`, `privacy`, `merger`, `civil_penalty`, `unknown` | 100% |
| `filing_date` | TEXT ISO YYYY-MM-DD | CSV: `MatterEnforcementDate` (official). HTML: `article:published_time` — **a page-PUBLISH/date-opened PROXY, not a true filing date; ~41% of HTML rows are ≥2 yrs off (see caveat under "Shipped dataset")** | **100% filled (2,672/2,672)** |
| `filing_date_source` | TEXT enum | `csv_matter_enforcement_date` (856), `html_meta_article_published` (1,816) | 100% |
| `fiscal_year` | INTEGER | computed from filing_date | ~90% |
| `industry` | TEXT NULLABLE | from CSV `MatterIndustry`; NULL for HTML-only | CSV rows only |
| `tags_json` | TEXT NULLABLE | JSON array of `{text, href}` from field-tags-view | 100% HTML, 0% CSV |
| `press_release_url` | TEXT NULLABLE | | |
| `press_release_title` | TEXT NULLABLE | | |
| `n_documents` | INTEGER DEFAULT 0 | count of linked PDFs on case page | 100% |
| `ingested_at` | TEXT ISO DEFAULT now | | |

UNIQUE: `(matter_number, source)` ON CONFLICT REPLACE; `(source_url)` ON CONFLICT REPLACE.

Columns intentionally NOT included (would be all-NULL or unreliable from the case-backbone sources):
- `penalty_amount`, `consumer_redress`, `disgorgement`, `total_monetary` - extractable only from Complaint/Order PDFs; handled by LLM-augmented PDF mining in a downstream `ftc_case_pdf_extract` table
- `date_opened`, `date_closed` - Drupal pages don't expose these distinctly; `article:published_time` is the reasonable proxy for `date_opened`, but `date_closed` requires reading the disposition document
- `statute_cited` - requires reading the Complaint PDF body

The schema reflects what the case backbone (HTML listing + CSV backfill) can actually populate. PDF-derived fields live in their own table downstream.

### `ftc_case_documents` - one row per linked PDF on a case page

| Column | Type | Notes |
|---|---|---|
| `document_id` | INTEGER PK AUTOINCR | |
| `case_id` | INTEGER FK | references ftc_cases |
| `document_label` | TEXT | e.g. `Complaint`, `Stipulated Order` |
| `pdf_url` | TEXT NOT NULL | |
| `pdf_size_bytes` | INTEGER NULLABLE | parsed from `(1.18 MB)` suffix |
| `pdf_path` | TEXT NULLABLE | filled on download |
| `pdf_sha256` | TEXT NULLABLE | filled on download |
| `is_press_release` | INTEGER DEFAULT 0 | |

UNIQUE: `(case_id, pdf_url)`.

### `ftc_sentinel_annual` - one row per CY for the Consumer Sentinel Network

| Column | Type | Source | Notes |
|---|---|---|---|
| `sentinel_annual_id` | INTEGER PK AUTOINCR | | |
| `calendar_year` | INTEGER NOT NULL UNIQUE | | CY 2018-2024 in current ingest |
| `pdf_url` | TEXT | landing-page discovery | citation source |
| `csv_zip_url` | TEXT | URL table | ingestion source |
| `file_format` | TEXT enum | `csv_zip`, `xlsx`, `xls`, `unknown` | provenance discriminator |
| `total_reports` | INTEGER | `Number_of_Reports_by_Type.csv` row for this CY | matches PDF cover ("X.X million reports") |
| `fraud_reports` | INTEGER | same | |
| `identity_theft_reports` | INTEGER | same | |
| `other_reports` | INTEGER | same | |
| `fraud_reports_with_loss` | INTEGER | `Fraud_Reports_by_Amount_Lost.csv` "Reports with $ Loss" line | |
| `pct_fraud_reports_with_loss` | REAL | same | matches PDF "1 in 5 / 38% LOST MONEY" |
| `total_fraud_loss_dollars` | REAL | same "Total $ Loss" line | matches PDF "$X billion total fraud losses" |
| `median_fraud_loss_dollars` | REAL | same "Median $ Loss" line | matches PDF Visual Snapshot |
| `n_categories` | INTEGER | count of rows in `Report_Categories.csv` | sanity / coverage |
| `n_states` | INTEGER | count of valid jurisdictions extracted | |
| `n_age_buckets` | INTEGER | count of age-range rows | 8 buckets every year |
| `n_payment_methods` | INTEGER | | 9-11 every year |
| `n_contact_methods` | INTEGER | | 6-8 every year |
| `n_metro_areas` | INTEGER | | ~390-400 MSAs every year, not just top 50 |
| `categories_json` | TEXT | full rank-ordered category breakdown | `[{"rank":1,"category":"...","n_reports":...,"pct":...}, ...]` |
| `by_age_json` | TEXT | per-age-range fraud reports + dollar loss + median | |
| `by_payment_method_json` | TEXT | per-payment fraud reports + dollar loss | |
| `by_contact_method_json` | TEXT | per-contact fraud reports + dollar loss + pct-with-loss + median | |
| `by_military_json` | TEXT | military-consumer rows | schema varies year-to-year |
| `top_metropolitan_areas_json` | TEXT | ranked list of ALL ~400 MSAs with per-100k rate | |
| `extracted_files_json` | TEXT | list of CSV file names successfully read for this year | provenance/debug |
| `extraction_notes_json` | TEXT | list of "X csv not found" warnings | provenance/debug |
| `ingested_at` | TEXT ISO DEFAULT now | | |

UNIQUE: `(calendar_year)` ON CONFLICT REPLACE.

### `ftc_sentinel_state_year` - one row per (CY, jurisdiction)

| Column | Type | Source | Notes |
|---|---|---|---|
| `state_year_id` | INTEGER PK AUTOINCR | | |
| `calendar_year` | INTEGER NOT NULL | | |
| `state` | TEXT NOT NULL | filtered against 50 states + DC + PR + territories | rejects footer/citation rows from CSV bleed-through |
| `fraud_reports` | INTEGER | `State_Fraud_Reports_and_Losses.csv` | |
| `fraud_reports_with_loss_pct` | REAL | same | |
| `fraud_total_loss_dollars` | REAL | same | matches PDF "Fraud Reports and Reported Amount Lost by State" |
| `fraud_median_loss_dollars` | REAL | same | |
| `fraud_reports_per_100k` | REAL | `State_Rankings_Fraud_and_Other_Reports.csv` | |
| `fraud_rank` | INTEGER | same | rank by per-100k; PDF Executive Summary names the top-5 verbatim |
| `identity_theft_reports` | INTEGER | `State_Rankings_Identity_Theft_Reports.csv` | |
| `identity_theft_per_100k` | REAL | same | |
| `identity_theft_rank` | INTEGER | same | |
| `ingested_at` | TEXT ISO DEFAULT now | | |

UNIQUE: `(calendar_year, state)` ON CONFLICT REPLACE.

Coverage: 7 calendar years (CY2018-CY2024) × 52 jurisdictions = **364 state-year rows** after the CY2018-CY2024 ingest.

The FTC arm has no enforcement-aggregate stats table in the schema. The FY-grain enforcement aggregates (penalties / consumer redress / total recoveries, with GAO Table 6 as the cross-validator) described in Source C are a planned `ftc_annual_stats` addition, not a present table; the live FTC tables are `ftc_cases`, `ftc_case_documents`, `ftc_sentinel_annual`, and `ftc_sentinel_state_year`.

---

## Pipeline

Code lives at `01grab/ftc/`:

- `legal_library.py` - Async paginated scrape of `/cases-proceedings?page=0..304`. Restricted regex (one-segment-after); hub-slug REJECT_SET; defense-in-depth check for `<article class="node--type-case">` on each candidate detail page.
- `case_detail.py` - Per-case Drupal-field extractor. Pure function: HTML -> `{matter_number, docket_number, case_status, enforcement_type, federal_court, defendants_long_title, tags, documents, press_releases, article:published_time, ...}`.
- `data_gov_csvs.py` - Downloads the 3 newer enforcement CSVs from `ftc.gov/system/files/attachments/data-sets/`. Normalizes columns (handles `Matterhyperlink` octothorpe stripping, unicode en-dash preservation, NULL dates).
- `dedupe.py` - Merges HTML record with matching CSV record by `matter_number` (normalized: strip whitespace + dash). Conflict policy: HTML wins on `defendants_long_title`, `case_status`, `tags`; CSV wins on `industry`, `filing_date` (more authoritative).
- `sentinel.py` - Discovers each year's Sentinel Data Book landing page, grabs the PDF URL for citation, downloads the CSV-ZIP archive from the URL table, and extracts the headline aggregates + per-state breakdowns + JSON-blob secondary dimensions. Pure functions for parsing; async client only for HTTP. CLI: `uv run python 01grab/ftc/sentinel.py --years 2022 2023 2024`.
- `run.py` - Orchestrator. HTML scrape -> CSV ingest -> merge -> write to `ftc_cases` + `ftc_case_documents`. Incremental + DB-resumable: FTC.gov rate-limits the legal-library by *cumulative* request volume (after ~40-50 requests in a short window it returns HTTP 503 or a 200-OK "stripped shell" page with the `node--type-case` result articles removed), so each parsed case is upserted and committed immediately — a kill mid-crawl loses nothing and a re-run skips already-ingested `source_url`/`slug`. Detail URLs that exhaust status-aware retries go to a gentler second-pass re-queue; only a URL failing both passes is logged as `ftc_detail_hard_drop` (a TODO, not a silent loss), and stripped/failed listing pages surface in `ftc_listing_pages_incomplete` rather than being treated as the corpus end. The batched-crawl + recovery-pass resilience lives in `run.py` + `legal_library.py`. Sentinel ingest is invokable independently via `sentinel.py` to keep its per-CY scan from blocking the enforcement-case crawl.
- The FTC listing rate limit is `RATE_LIMITS["FTC"] = 0.25` (one request per 4 seconds); the http_client semaphore is floored at concurrency 1 so a sub-1 req/s rate cannot deadlock.
- `llm_schema.py` - Pydantic schemas for LLM-augmented Complaint/Order PDF mining when added (penalty / statute / disgorgement extraction).

---

## Verification

### Hand-verified detail-page tests

8 case detail URLs hand-verified across enforcement types, eras, and bureaus:

| URL | Filing date | Fields populated (of 10) |
|---|---|---|
| `/x250009-superior-servicing-llc-ftc-v` | 2024-12-09 | 9 |
| `/242-3029-cmg-media-corporation-matter` | 2026-05-21 | 8 |
| `/221-0114-caremark-rx-zinc-health-services-et-al-matter-insulin` | 2024-09-20 | 9 |
| `/shutterstock-inc` | 2026-05-13 | 6 |
| `/im-mastery` | 2025-05-01 | 6 |
| `/1923203-epic-games-matter` | 2022-12-16 | 8 |
| `/172-3021-consumer-defense-llc-et-al` | 2018-01-19 | 8 |
| `/161-0077-ch-boehringer-sohn-matter` | 2016-12-28 | 7 |

All 8 hand-verified assertions pass. Defense-in-depth article-element check correctly rejects hub pages.

### CSV ingest verification

3 CSV ingest results, hand-checked against the data dictionary:

- `ftc_merger_enforcement_actions_2.csv` - 433 rows ingested, 7 columns. `Matterhyperlink` octothorpes stripped; 13 NULL-after-strip rows preserved.
- `ftc_nonmerger_enforcement_actions_2.csv` - 167 rows.
- `ftc_civil_penalty_actions_2.csv` - 44 rows.
- Combined: **644 backfill rows FY1996-FY2021**.

### Cross-source merge verification

End-to-end dry run on listing pages 0-3:
- 62 HTML cases parsed
- 614 CSV rows loaded
- 2 merged on `matter_number` (overlap zone FY2018-FY2021)
- **647 unique cases written**, all with `filing_date`
- 619 with `matter_number`
- Bureau split: Competition 569 / Consumer Protection 68 / Unknown 10
- FY range: FY1996-FY2026
- 122 case_documents extracted

### Sentinel ingestion - hand-verified against published PDFs

Build-time validation checked 16 expectations against three calendar years of CY2022-CY2024 Data Books. All values were read by eye from the Visual Snapshot / Executive Summary page of each official PDF on 2026-05-28 and pinned as the expected values; **16/16 passed**:

| CY | Total reports | Fraud reports | Fraud loss $ | Median | % with loss | PDF check |
|---|---|---|---|---|---|---|
| 2022 | 5,173,129 | 2,369,527 | $8,767,366,822 | $650 | 26% | PDF Visual Snapshot: "5.2 / 2.4M / $8.8B / $650 / 26%" |
| 2023 | 5,416,059 | 2,566,261 | $10,021,305,005 | $500 | 27% | PDF Visual Snapshot: "5.4 / 2.6M / $10.0B / $500 / 27%" |
| 2024 | 6,495,932 | 2,600,678 | $12,537,194,708 | $497 | 38% | PDF Executive Summary: "6.47M / 2.6M / >$12B / $497 / 38%" |

Per-state cross-validation against the CY2024 PDF Executive Summary, which lists the top-5 states by per-capita rate verbatim:

| Source | Top 5 by fraud per 100k | Top 5 by ID theft per 100k |
|---|---|---|
| CY2024 PDF | Florida, Georgia, Delaware, Nevada, Maryland | Florida, Georgia, Nevada, Texas, Delaware |
| Pipeline `ftc_sentinel_state_year` | Florida, Georgia, Delaware, Nevada, Maryland | Florida, Georgia, Nevada, Texas, Delaware |

Per-state cell spot-checks (single rows pulled from `ftc_sentinel_state_year`):

- California CY2024: 238,705 fraud reports, $1,678,703,608 total loss, $542 median - matches `State_Fraud_Reports_and_Losses.csv` row exactly
- Florida CY2024: 159,307 fraud reports, 2,163 per 100k, rank 1 - matches PDF Executive Summary verbatim
- Texas CY2024: 162,101 fraud reports - matches CSV

Schema-consistency cross-validation: across 7 ingested CYs (CY2018-CY2024) every annual row has `n_categories=31`, `n_states=52`, `n_age_buckets=8`, `n_payment_methods` in 9-11, `n_contact_methods` in 6-8, `n_metro_areas` in 386-401. Sentinel CSV ZIPs are schema-stable across years; the file-name substring locator is the only inter-year coupling and it holds.

### Manual spot-check at scale

Stratified sample of ~15 rows across bureaus, FY ranges, and source (HTML vs. CSV) is hand-verified post-load: matter number, filing date, bureau classification, defendants match the source.

### Shipped dataset (live DB 2026-05-29)

The earlier "~1,500 net unique cases" projection was superseded; the shipped corpus is **2,672 `ftc_cases` rows** (the HTML crawl recovered far more than the ~918 projection). `filing_date` is **100% filled (2,672/2,672)** — see the strong caveat below about what the HTML-sourced dates actually mean.

| Partition | Rows | Source enum | Filing dates |
|---|---|---|---|
| HTML-only cases | 1,816 | `html` | `html_meta_article_published` (PUBLISH-time proxy — see caveat) |
| CSV-only backfill | 639 | `csv_merger` (429) + `csv_nonmerger` (166) + `csv_civil_penalty` (44) | `csv_matter_enforcement_date` |
| HTML+CSV merged | 217 | `html+csv_merger` (165) + `html+csv_nonmerger` (36) + `html+csv_civil_penalty` (16) | CSV date wins |
| **Total `ftc_cases`** | **2,672** | | **100% filled (1,816 html-meta + 856 csv-date)** |
| `ftc_case_documents` | 4,635 | linked PDFs across cases | |
| Sentinel annual (`ftc_sentinel_annual`) | 7 | CY2018-CY2024 (CSV-ZIP) | calendar-year keyed |
| Sentinel per-state (`ftc_sentinel_state_year`) | 364 | 7 CYs × 52 jurisdictions | |

> **`filing_date` for the 1,816 HTML rows is a page-PUBLISH (republish) timestamp, NOT a true case-filing date.** It is sourced from `<meta property="article:published_time">`. Cross-validation on the 64 same-matter html/csv pairs gives a median day-diff of ~1 (the modal proxy is good), BUT a real tail is badly wrong: `1010167` is off by ~8.8 years, `1010080` by ~4.3 years, and a coarser matter-number-year check shows **~41% of HTML rows have a filing-date FY ≥2 years from the matter-opening year** (CMS republish / page-migration timestamps; merit-brief pages even carry a bulk `2025-03-27T13:53:34`). **Do NOT read the HTML-row `fiscal_year` distribution as an enforcement-volume time series.** For HTML rows where a CSV `MatterEnforcementDate` exists for the same matter, prefer the CSV date; otherwise bucket FY coarsely or use the matter-number-encoded year.

> **~25-31 HTML rows are HISA (Horseracing Integrity and Safety Act) administrative adjudications, NOT FTC Act §5 / Clayton Act enforcement.** They carry `bureau='Unknown'`, NULL `case_name`, and tags `['FTC Operations','Office of Administrative Law Judges','Horseracing']` (slugs like `william-e-march-matter`, `jason-scott-dvm-matter`, `jena-antonucci-matter`). HISA is a regime delegated to the FTC, not consumer-protection/antitrust enforcement — **filter these out of any cross-program enforcement-volume denominator.**

The FY-grain enforcement-aggregate layer (`ftc_annual_stats`, cross-validated against GAO Table 6) is planned and not yet in this dataset; the GAO Table 6 recovery figures live as published reference in Source C and the "Enforcement track record" section above.

Penalty/disgorgement/statute fields are not populated on the case backbone - they live in Complaint/Order PDFs that require LLM-augmented mining and land in a downstream `ftc_case_pdf_extract` table.
