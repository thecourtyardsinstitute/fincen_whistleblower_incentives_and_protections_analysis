# IRS Whistleblower Office

The IRS Whistleblower Office is the oldest active federal bounty program (1867 origins, modernized 2006). What makes IRS structurally unique - and what governs every design decision in this pipeline - is that **IRC Section 6103 statutorily prohibits publishing identifiable individual award data**. The IRS arm of this repo reflects that: aggregate annual statistics are robust, individual case-level data comes only from the biased lens of Tax Court litigation, and the data shape itself is evidence of a program-design choice (transparency-via-statute-restriction) that FinCEN must consider when designing its program.

---

## Program

Bounty program under **26 USC 7623**, modernized by the **Tax Relief and Health Care Act of 2006**. Two tracks:

- **7623(a) - Discretionary** awards up to 15%, for claims below threshold or at IRS discretion
- **7623(b) - Mandatory** awards 15-30%, for disputes involving **>$2M in tax, penalties, interest, and additions**, plus (for individual taxpayers) **gross income >$200K**

Cumulative: ~**$1.4B in awards paid, ~$7.9B in collections**, since 2007. The largest single *recovery* is **$263M** (FY2024, a decade-long offshore tax-evasion scheme), on which three whistleblowers shared a **$74M** award (30%, the statutory maximum). The largest single *award to an individual* remains **$104M to Bradley Birkenfeld in 2012** (26% of ~$400M recovered in the UBS case). Recovery (proceeds collected by the IRS) and award (the whistleblower's share) are distinct magnitudes and should not be conflated.

The program is administered by the IRS Whistleblower Office (WBO). Subsequent statutory amendments strengthened the framework:

- **Bipartisan Budget Act (BBA) 2018** - added whistleblower retaliation protections to the tax code
- **Taxpayer First Act 2019** - further strengthened retaliation protections; required IRS to notify whistleblowers of case status
- **IRS Whistleblower Program Improvement Act (H.R. 7959)** - passed the House 346-10 on 2026-04-27 (Ways & Means reported it 41-0) and is now pending in the Senate. It would establish **de novo review** of award determinations in the Tax Court (the court could weigh new evidence rather than only the administrative record), let whistleblowers **proceed anonymously before the Tax Court** absent a societal interest in disclosure, impose **interest** when the IRS fails to issue a preliminary award recommendation within 12 months, and align the tax treatment of attorney's fees with other federal whistleblower programs. The de novo and anonymity provisions directly target the litigation-disclosure surface that produces the Tax Court opinion corpus this arm relies on.

### The IRC 6103 constraint - what it means for the data

IRC Section 6103 makes **returns and return information confidential except where a statutory exception applies**. The IRS Publication 5241 annual report states the program's interpretation verbatim (verified on page 17 of `https://www.irs.gov/pub/irs-pdf/p5241.pdf`):

> "Under IRC section 6103, returns and return information are confidential, unless an exception applies. There is no exception in IRC section 6103 that permits the publication of data on identifiable, individual whistleblowers. The IRS may, however, disclose information in aggregate form when the data cannot be associated with, or otherwise identify a taxpayer (or whistleblower). In compliance with these disclosure rules, summary data on awards paid, receipts, closures, and claim status appear in this report."

The practical consequences:
- **No individual determination PDFs published** (unlike SEC/CFTC)
- **No public database of awards**
- **Aggregate annual data is robust** - the WBO publishes Publication 5241 each year with multi-table breakdowns
- **The only individual-level data comes from Tax Court litigation** - a biased sample, since whistleblowers who accept their awards silently never appear in any public record

**The §6103(h)(4)(A) nuance.** The "no exception for publication" sentence is about *publication*; §6103(h)(4)(A) IS a statutory pathway for **disclosure in Tax Court proceedings**. This is the basis on which Tax Court opinions discussing whistleblower cases exist at all. The leading case is **Whistleblower 972-17W v. Commissioner, 159 T.C. No. 1 (2022)** (which is in this corpus - cited verbatim in Publication 5241 page 14). The two facets - publication confidentiality and litigation disclosure - are distinct and analytically important when the FinCEN comment discusses transparency design.

**The §6103 inter-agency-sharing barrier.** A full text scan of every Pub 5241 annual report (FY2009–FY2025) finds **zero** mention of "OSHA" or "Occupational Safety" in any year; GAO-26-107650 (Mar 2026), which does discuss OSHA + IRS §6103, likewise does not contain any IRS-OSHA-§6103 sharing statement (its §6103 treatment is about identity confidentiality). The verified §6103 facts that bear on the FinCEN comment are: (a) §6103 is a confidentiality statute that can block inter-agency information needed to confirm an award — **FinCEN's own NPRM concedes this** (91 FR 16328 p.16340, re proposed §1010.930(e)(3)(vi): agencies may be "unable to share this kind of information … where disclosure … is prohibited by 26 U.S.C. 6103"); and (b) §6103(h)(4)(A) is litigated as NO bar to the reviewing court (*Whistleblower 972-17W*, 159 T.C. No. 1 (2022)). Both are primary-source-verified — see `context/threads/fincen_appeal_record_exclusions/02_interagency_cooperation_counterfactual.md` §4. Any FinCEN-OSHA retaliation-referral mechanism should anticipate confidentiality-statute friction, citing the verified §6103 facts above.

This isn't side context - it's the structural fact that makes the IRS arm look the way it does. The schema, the source choice, the heterogeneity are all downstream of §6103. The schema captures `redaction_count` per opinion explicitly so §6103 redaction density can be measured and compared cross-program.

---

## Data sources

### Source A: CourtListener REST API - the case-level path

**Canonical URL:**
```
https://www.courtlistener.com/api/rest/v4/search/?q=whistleblower&type=o&court=tax
```

CourtListener indexes Tax Court opinions and exposes them via REST API with downloadable PDFs from `storage.courtlistener.com`. This is the practical case-level source.

**Why not DAWSON.** The U.S. Tax Court's DAWSON system at `dawson.ustaxcourt.gov` is a React SPA with no public API and no bulk-download capability. We tested it; it isn't pipelinable without aggressive browser automation, and even then you can't get a full opinion corpus. CourtListener mirrors the same opinions and exposes them cleanly. A future DAWSON bulk-download endpoint would be additive but is currently a documented impossibility.

**Tax Court is a biased sample.** Whistleblowers who accepted their awards silently never appear in any public record. The case-level corpus skews toward disputed denials and procedural disputes. Any analysis of "what percentage of IRS whistleblower claims succeed" cannot be derived from this corpus alone; aggregate `annual_stats` are the ground truth for that question. The case-level data answers "what gets disputed" and "what does the law actually say in litigated cases", which are different and analytically useful questions.

**Live volume:** **64 opinions** as of 2026-05-28. The CL corpus drifts upward as Tax Court issues new opinions; the corpus grew by 9 opinions over the three days leading up to this snapshot. Recent additions include AbbVie Inc., North Wall Holdings LLC (2025-10-21), Alberto Garcia Jr., Varian Medical Systems, John F. Carter. The pipeline is idempotent; periodic re-runs pick up new opinions.

**Access:** REST API, no authentication required for search. An API key bumps rate limits.

**Critical filtering caveat.** The CL query `q=whistleblower&type=o&court=tax` returns Tax Court opinions that mention "whistleblower" anywhere in the body. **About half are NOT whistleblower cases.** They cite §7623 incidentally but are actually §245A, §7430 (attorney fees), §6038 (information returns), §6330 (lien/levy), §7345 (passport revocation), §7476, §911, TEFRA, §6015 etc. The schema captures `is_whistleblower` as a first-class boolean, with logic:
- TRUE if W-suffix in docket (e.g., `8391-18W`), OR
- TRUE if caseName matches `Whistleblower NNNN-NNW`, OR
- TRUE if the parsed cover-page text starts with `WHISTLEBLOWER`

Cover-page parse self-corrects when CL strips the W (e.g., John F. Carter is listed as `9379-22` in CL metadata but the PDF cover shows `9379-22W` -> `is_whistleblower=TRUE`).

### Source B: TWLF (Tax Whistleblowers Legal Forum) supplement

**Canonical URL:**
```
https://twlfusa.com/ustaxcourtcases
```

TWLF is a static WordPress page with **39 PDF links** to Tax Court opinions, each with an attorney-written "Holding" summary. This is an attorney-curated subset of significant cases - an EVEN MORE biased sample than CourtListener (CL's bias is "what was litigated"; TWLF's is "what attorneys found significant"), and the editorial value is the attorney holding summary.

The pipeline scrapes `twlfusa.com/ustaxcourtcases` directly: GET the WordPress page, parse the 39 PDF anchors plus attorney-written "Holding" summaries, download each PDF to `01grab/irs/pdfs/`, and cross-reference docket against CL results for the overlap subset.

The attorney "Holding" field is high-value: an independent expert classification of each case's outcome that complements the regex-derived outcome from the IRS-issued opinion text. ~12 cases overlap with CourtListener (deduped by docket). The TWLF "Holding" labels are biased toward *significance* (the cases attorneys found noteworthy enough to write up). Combined with CL's bias toward disputed cases, the union covers the "litigated significant" subspace, not the "all whistleblower outcomes" universe.

### Source C: Aggregate annual statistics

**Canonical sources:**
- **IRS Publication 5241** PDFs at `irs.gov/pub/irs-pdf/p5241*.pdf` - FY2008-2024 IRS Whistleblower Annual Reports
- **GAO-26-107650** cross-validation

Publication 5241 has tables for:
- Total awards paid (count and dollars)
- Processing times
- Claim volumes (new claims per year)
- Closure reasons (paid, denied, rejected)
- Geographic distributions of tips
- §7623(a) vs §7623(b) disaggregation

**FY detection.** Publication 5241 filenames don't reliably encode the report's fiscal year. `p5241--2023.pdf` is the FY2022 report (etc.), because the IRS-WBO names by publication year rather than FY. The pipeline detects FY from cover-page text, not URL.

**Aggregate stats coverage (verified vs live DB):** The `irs_annual_stats` table holds **10 rows, FY2015 through FY2024, every one sourced from an IRS Publication 5241 PDF** (`source_document` values `IRS Publication 5241 FY2015` … `FY2024`). **There are NO GAO-sourced rows in the table** — GAO-26-107650 is used only as an external cross-check, never loaded as `irs_annual_stats` rows. The pre-FY2020 multi-year layout is parsed in the shipped DB (FY2015-FY2019 are present). FY2008-FY2014 are absent; missing data is honest data, and we do not fill rows we can't verify against a PDF. GAO-26-107650 figures can be cross-checked against the PDF-parsed rows for the overlapping years.

### Source D: GAO-26-107650 specific tables

- **Table 2** - IRS award recipients FY2020-2024: 169 / 179 / 132 / 121 / 105
- **Table 5** - IRS recoveries FY2021-2024: $245.3M / $172.7M / $338.0M / $474.7M (total $1.23B over 4 years)

These cross-validate the WBO self-reported figures and serve as the per-FY ground truth.

---

## Data shape - what varies between opinions

The IRS arm is structurally simpler than SEC/CFTC because individual award PDFs don't exist - we're parsing **Tax Court opinions**, which have a more uniform format. The heterogeneity that matters is in the OPINION TYPES, the CASE TYPES, and the OUTCOME LANGUAGE.

### Opinion types (four)

Tax Court issues four distinct opinion forms, distinguishable from the first 400 characters of the PDF:

| Type | Cover-page cite | Notes |
|---|---|---|
| `full` | `159 T.C. No. 1` | Precedential opinions |
| `memorandum` | `T.C. Memo. 2019-23` | Memorandum opinions (non-precedential) |
| `summary` | `T.C. Summary Opinion` | Small-tax-case (under §7463) |
| `order` | first-page text starts with `ORDER` | Procedural orders |

`opinion_type` detection is anchored to the first 400 chars only. Tax Court opinion bodies often contain phrases like "we ORDER and DECREE" that would false-positive a body-wide regex (e.g., `972-17W` is a full T.C. opinion `159 T.C. No. 1` whose body contains exactly that phrase); the cover-page anchor avoids this.

### Docket number format and the W-suffix trap

Tax Court dockets follow `NNNNN-YY{SUFFIX}` where suffix is one of:
- `W` - whistleblower (§7623)
- `L` - lien/levy
- `R` - retirement
- `P` - passport
- `S` - small case (§7463)
- (no suffix) - regular deficiency

A W-only docket regex misfires on non-W opinions that cite a W-case in their body text (e.g., "Whistleblower 22716-13W v. Commissioner") - the regex would capture the cited case as the opinion's docket. The parser handles this by:

- Anchoring the docket regex to the first 1000 chars (the cover page) only
- Accepting all suffixes: `W`, `L`, `R`, `P`, `S`, none
- Falling back to `source_id` if no cover-page match

`docket_suffix` and `is_multi_docket` (for consolidated cases like Cooper 24178-09W/24179-09W) are first-class columns in the schema so analysis can filter cleanly.

### Outcome categorization

The outcome enum is:
- `award_sustained` - award upheld
- `award_modified` - amount changed
- `award_denied` - denied
- `dismissed` - dismissed (lack of jurisdiction, etc.)
- `settled` - joint motion to remand / stipulated decision
- `remanded` - remanded to WBO

Detection works on the first ~8000 chars of opinion text against holding-language patterns. Conservative: only classifies with clear signals. Expected fill rate: ~60% of rows have a non-NULL outcome; the rest are ambiguous (e.g., reconsideration orders) and stay NULL.

### Petitioner name regex

`petitioner_name` is anchored to start-of-line after the cover-page header, with strict tolerance for multi-line names and a cite-noise stripper for cross-referenced cases. The cover-page anchor avoids capturing the ALL-CAPS preamble (`UNITED STATES TAX COURT`) as part of the petitioner name.

### CourtListener dedup

CL's search index has artifacts where the same case appears multiple times with slightly different `docketNumber` formatting (e.g., `21276-13W` vs `21276-13W,` with trailing punctuation). Dedup logic: combine `cluster_id` + normalized docket + `dateFiled`. The raw 65-result count collapses to 59 distinct opinions on the current snapshot; the differences are CL ingestion artifacts, not real duplicate filings.

---

## Schema

The IRS arm uses one Tax Court opinion table plus a per-FY annual stats table; there is no shared `documents` envelope. The table is named `irs_opinions` because the unit of analysis is a Tax Court opinion; the same opinion can be discovered by CourtListener (REST API), by TWLF (attorney curation), or by both. `discovery_source` records which discovery channels contributed to the row -- `courtlistener`, `twlf`, or `courtlistener+twlf` for the overlap subset where the CL-discovered base row absorbs the TWLF attorney annotations on top.

The schema captures Tax Court opinion heterogeneity without trying to populate fields (award_pct, award_dollar, tax_type, collected_proceeds) that §6103 redaction or unreliable regex make uncoverable from public opinion text. CL- and TWLF-discovered cases live in the same table differentiated by `discovery_source`; TWLF-specific fields (`twlf_holding`, `twlf_citation`) are columns on the same row so the attorney-written holding sits next to the regex-derived outcome for the same docket without a join.

### `irs_opinions` - one row per Tax Court opinion (CL + TWLF unified) (46 rows)

> **Regenerated from live `PRAGMA table_info` against the shipped `02build/wb.db`. 46 rows; all `is_whistleblower=1`.** The columns `award_pct_low`, `award_pct_high`, `award_dollar` exist in the shipped table but are **0/46 populated** (see caveat below). Column order below matches the DB.

| Column | Type | Source | Notes |
|---|---|---|---|
| `source_id` | TEXT PRIMARY KEY | docket number (e.g. `21276-13W`) when present; TWLF slug fallback when absent | The docket is the natural cross-source key; CL+TWLF overlap on docket merges into one row. |
| `source_url` | TEXT | CL `absolute_url` or TWLF page URL | |
| `pdf_url` | TEXT NULLABLE | `storage.courtlistener.com/...` or `twlfusa.com/s/*.pdf` | |
| `pdf_path` | TEXT NULLABLE | local cache | |
| `pdf_sha256` | TEXT NULLABLE | downloader | |
| `document_date` | TEXT ISO | `Filed Month D, YYYY` cover-page match or TWLF page parse | |
| `fiscal_year` | INTEGER | computed (Oct 1 = next FY) | |
| `docket_number` | TEXT | first 1000 chars anchored regex | W/L/R/P/S/no-suffix supported |
| `docket_suffix` | TEXT | parsed from docket | enables filtering |
| `is_multi_docket` | INTEGER | `Docket Nos. NNN, MMM` cover-page match | |
| `secondary_docket` | TEXT NULLABLE | second docket in consolidated cases | |
| `petitioner_name` | TEXT | strict header-anchored regex | |
| `outcome` | TEXT NULLABLE | first 8000 chars holding-language patterns | observed: `dismissed` (14), `award_denied` (4), `award_sustained` (3), `remanded` (1), NULL (24). **UNRELIABLE AS SHIPPED — do not use for analysis (see caveat below)** |
| `award_pct_low` | REAL NULLABLE | | **0/46 populated. NOT "always redacted": ≥4 opinions state a case-specific rate (`21276-13W`=24%, `25605-15W`=10%, `14911-17W`=22%, `8391-18W`=22%) that was never extracted** |
| `award_pct_high` | REAL NULLABLE | | 0/46 populated |
| `award_dollar` | REAL NULLABLE | | 0/46 populated. Usually §6103-redacted, but `25605-15W` states `$177,191.18` in-text (missed) |
| `irc_section` | TEXT NULLABLE | full-text §7623 subsection collation | |
| `judge_name` | TEXT NULLABLE | first 5000 chars `X, Judge` match | |
| `opinion_type` | TEXT NULLABLE | first 400 chars: `full` (24), `memorandum` (9), NULL (13) | |
| `is_whistleblower` | INTEGER | W suffix OR `Whistleblower NNNN-NNW` in caseName OR `WHISTLEBLOWER` starts cover page | all 46 = 1 (the non-W incidental cites were filtered out before load) |
| `discovery_source` | TEXT | `courtlistener` (16) / `twlf` (12) / `courtlistener+twlf` (18) | |
| `twlf_holding` | TEXT NULLABLE | attorney-curated holding summary | |
| `twlf_citation` | TEXT NULLABLE | TWLF-supplied T.C. citation (e.g. `147 T.C. No. 4`) | |
| `cl_cluster_id` | INTEGER NULLABLE | CL cluster for re-fetching | |
| `cl_docket_id` | INTEGER NULLABLE | CL docket for re-fetching | |
| `page_count` | INTEGER | | |
| `redaction_count` | INTEGER | text scan for `[REDACTED]`, `XXXX`, etc. | §6103-driven redactions are themselves a finding |
| `needs_review` | INTEGER | parser confidence flag | |
| `review_notes` | TEXT NULLABLE | | |
| `ingested_at` | TEXT ISO NOT NULL | | |
| `updated_at` | TEXT ISO NOT NULL | | refreshed on TWLF merge |

> **`outcome` is NOT fit for analytical use as shipped.** 24/46 rows are NULL (the disposition didn't fit the narrow enum — anonymity rulings, jurisdiction wins, procedural wins have no enum value), and ≥6 of the 22 non-NULL rows are wrong in meaning. In particular **all 3 `award_sustained` rows are mis-mapped — that value has ZERO genuinely-correct rows** (`16158-14W` is an award denial, `26925-11W` a dismissal-for-failure-to-state-a-claim, `17985-19W` a remand). The regex conflates "case dismissed" with "IRS motion to dismiss DENIED" (a whistleblower WIN). For IRS outcome analysis, source from the hand-verified augmentation `outcome_for_whistleblower` (denied/procedural_win/mixed/remanded), not this column.

The schema retains `award_pct_low/high` and `award_dollar` but they are **0% populated**: §6103 redaction makes the dollar essentially uncoverable in most public opinions, and the regex never captured the *minority* of opinions that DO state a case-specific percentage or dollar. Do **not** market these as "always redacted by §6103" — the honest statement is "percentage occasionally stated, dollars usually redacted, neither currently extracted." Aggregate award/recovery information lives in `irs_annual_stats` instead.

`tax_type` is not included because it's inconsistent across cases (some involve FBAR Title 31, some income tax, some §6038 information returns) and not reliably extractable.

TWLF-discovered rows carry the attorney holding via `twlf_holding` and the T.C. citation via `twlf_citation` on the same row. The CL/TWLF overlap subset (~12 cases on docket) has both regex-derived `outcome` and attorney `twlf_holding` populated, which is the analytical signal: regex outcome vs attorney label disagreement is itself a finding for `needs_review`. The persistence step merges CL and TWLF rows on `source_id` (the docket); TWLF entries land on top of the existing CL row, contributing only `twlf_holding` + `twlf_citation` + the `courtlistener+twlf` discovery label, never overwriting CL-derived fields like `opinion_type` / `outcome` / `petitioner_name`.

### `irs_annual_stats` - one row per FY per source PDF

Schema is FY-keyed with `UNIQUE(fiscal_year, source_document)` so re-running the parser is idempotent and multiple FY readings from cross-validating sources (Pub 5241 vs a future GAO load) can coexist as distinct rows. The §7623(a)/(b) split is captured as first-class columns (`awards_a_count`, `awards_a_dollars`, `proceeds_a`, etc.) rather than wedged into a JSON blob; this preserves query-ability for "how much of the program lives in the discretionary 7623(a) track vs the mandatory 7623(b) track over time" - one of the core FinCEN-comment questions.

---

## Pipeline

Code lives at `01grab/irs/`:

- `courtlistener.py` - REST API client. Pulls all `q=whistleblower&type=o&court=tax` results with cursor pagination. Dedup by `cluster_id` + normalized docket + `dateFiled`. Downloads PDFs to `01grab/irs/pdfs/` via `pipeline/pdf_downloader.py` SHA-256 cache.
- `twlf.py` - Real scraper of `twlfusa.com/ustaxcourtcases`. Extracts 39 PDF URLs + attorney holding summaries. Downloads PDFs. Cross-references docket against CL results for the overlap subset.
- `tax_court_parse.py` - Cover-page-anchored parsing. Docket regex anchored to first 1000 chars with all-suffix support. Opinion type from first 400 chars. Outcome from first 8000 chars with conservative classification. `is_whistleblower` boolean filtering.
- `annual_reports.py` - Loads Publication 5241 FY rows into `irs_annual_stats` with FY detection from cover-page text. Stores §7623(a)/(b) split as first-class columns. Only emits a row when the parser successfully extracts the modern (FY2020+) single-year layout; pre-FY2020 multi-year layouts are not currently parsed and those FYs stay absent until a legacy parser is added (no synthetic fill).
- `run.py` - Orchestrator. CourtListener -> TWLF -> parse -> load. Idempotent; re-runs pick up new CL opinions as Tax Court issues them. CL rows insert first into `irs_opinions`; TWLF rows merge on `source_id` (docket) so overlap cases gain `twlf_holding` + `twlf_citation` + a `courtlistener+twlf` discovery label without losing CL-derived fields.
- `llm_schema.py` - Pydantic schemas for LLM-augmented opinion-outcome extraction on edge cases; not invoked by `run.py`.

### Expected counts at scale

> **SHIPPED ACTUALS (live DB):** `irs_opinions` = **46 rows** (`discovery_source`: courtlistener 16, twlf 12, courtlistener+twlf 18). `irs_annual_stats` = **10 rows, FY2015-FY2024, all Pub 5241** (no GAO rows). The pre-load estimates below were projections; the shipped corpus is the canonical count.

| Metric | Pre-load projection | Shipped |
|---|---|---|
| CL opinions (all results including non-W cites) | ~64 and growing | (pre-filter discovery count) |
| TWLF entries | 39 | |
| **Distinct `irs_opinions` rows (CL + TWLF unified, is_whistleblower=1)** | ~90-100 projected | **46** |
| **irs_annual_stats rows from Pub 5241** | ~5 (FY2020-FY2024) projected | **10 (FY2015-FY2024)** |

---

## Verification

### Cover-page-anchored parsing test

Hand-verified on 8 PDFs spanning opinion types and suffix variants:

| source_id | Hand-verified |
|---|---|
| `21276-13W` | JACOBS judge, Filed Aug 3 2016, W-suffix; PDF states the parties agreed the WBs are eligible for **24% of the collected proceeds** (a case-specific award %, currently NOT captured in `award_pct_*`). NOTE: do not code this as the enum `award_sustained` — see the `outcome` caveat above |
| `22695-18` | §7430 fee case, no W-suffix; `is_whistleblower=FALSE` |
| `8391-18W` | NEGA judge, award_denied, Filed Oct 16 2023 |
| `972-17W` | TORO judge, award_denied, opinion_type=`full` (cover page cites `159 T.C. No. 1`) |
| `769-16W` | TORO judge, dismissed, Joint Motion to Remand |
| `22716-13W` | LAUBER judge, dismissed, Form 211 |
| `11099-13W` | HALPERN judge, settled, Filed Jul 28 2016 |
| `10647-21L` | MARVEL judge, settled; §6038 information-return penalty case; `is_whistleblower=FALSE`, `docket_suffix='L'`. Body cites `22716-13W` (a W-case), so cover-page anchoring is what keeps `docket_number=10647-21L` rather than capturing the cited W-docket. |

### Annual-stats cross-validation - PASS

**The shipped `irs_annual_stats` table is 10 rows, all from IRS Publication 5241 (FY2015-FY2024); there are NO GAO-sourced rows in the table.** GAO-26-107650 remains a valid EXTERNAL cross-check (not a loaded row): the Pub-5241-parsed figures exact-match GAO on:
- Award counts FY2020-2024: 169/179/132/121/105
- Recoveries FY2021-2024: $245.3M/$172.7M/$338.0M/$474.7M

### §6103 quote verbatim verification

The verbatim quote at the top of this doc (`"Under IRC section 6103, returns and return information are confidential..."`) was located on **page 17** of `https://www.irs.gov/pub/irs-pdf/p5241.pdf` and matches byte-for-byte. The cited case `Whistleblower 972-17W v. Commissioner, 159 T.C. No. 1 (2022)` was located on **page 14** of the same publication, confirming our DB entry for `972-17W` is exactly the case the IRS describes as bearing on §6103(h)(4)(A) interpretation.

### Manual spot-check at scale

The CL corpus is small enough (64 results) that a high-coverage spot-check is feasible: every row's `is_whistleblower` classification, `docket_number`, `opinion_type`, and `outcome` are spot-checked against the source PDF by stratified random sampling (~15 rows across opinion types and is_whistleblower=TRUE/FALSE).
