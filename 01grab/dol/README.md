# `01grab/dol/` — DOL/OSHA whistleblower scraper (engineering doc)

Ingests the **DOL/OSHA anti-retaliation** corpus into `wb.db`: OSHA per-FY/per-statute aggregate outcome counts **plus** the case-level OALJ/ARB decision corpus (7 in-scope statutes: AMLA, SOX, CFPA, TFA, STAA, FRSA, ERA). OSHA is the retaliation forum AMLA routes FinCEN whistleblowers to, so this is the model + operational partner for FinCEN's retaliation regime — **not an awards program**.

> **Data semantics, coverage, biases, schema columns, and verification live in `context/schema/dol.md`.** This file is the *engineering companion*: how the scraper actually works. Read both.

## Pipeline (what each module does)

| Module | Role |
|---|---|
| `aggregate_stats.py` | OSHA aggregate-stats parser. Scrapes `whistleblowers.gov/factsheets_page/statistics` index for published `FY{YYYY}` links, HEAD-probes `latest+1`/`latest+2` for late publications, then parses the **highest** FY page (each page carries the full multi-year history). BeautifulSoup `find_all(["td","th"])` per row (statute label is a `<th>`, lands at index 0 like every cell). Parses 3 tables: Determinations (merit/settled_osha/settled_other/dismissed/kick_out/withdrawn/total), Cases Received, Cases Completed. Normalises label drift (`EPA1`/`EPA2`→`EPA`, `OSHA/1904`→`OSHA`). `N/A`/`-`/blank → `None` (distinguishes "not reported" from real 0). |
| `oalj_discover.py` | Two-source crawler → manifest JSON. **(1)** Per-statute ALJ caselists under `LIBWHIST` — hard-coded slug lists per statute (e.g. `SOX1LIST..SOX11LIST`, `STALIST1..STALIST17`); extracts year-section, docket, party caption, decision-type, ALJ filing-date token, judge surname, PDF URL. `LIST0` (federal-court) slugs are intentionally excluded from the slug lists. **(2)** ARB monthly archives under `ARBINDEX` — walks every `MM_YYYY` page (4-char `MMYY` pre-PDF pages skipped), filters PDFs to 8 in-scope suffixes (`SOXP/STAP/FRSP/FRSAP/ERAP/TAXP/CFPP/AMLP`), normalises ARB number to `YYYY-ARB-NNNNN`, pulls `appealed_from` ALJ docket from surrounding text. Tribunal classifier tags every PDF `ALJ`/`ARB`/`FEDERAL_COURT` by URL path + filename suffix. Dedups by `pdf_url`. |
| `oalj_download.py` | Polite sequential downloader → `pdfs/<statute>/`. SHA-256 dedup; re-download skipped if file exists and is non-empty (idempotent). Resolves protocol-relative `//…` URLs. Writes a per-run JSONL log under `logs/`. |
| `oalj_extract.py` | PyMuPDF (`fitz`) native text extraction. If a doc fails the shared `pipeline.ocr.should_ocr` density check, falls back to **easyocr** over the whole doc (corpus is born-digital; OCR is rare, mostly pre-2003 scans). OCR failure surfaces explicitly as `extraction_method="text+ocr_failed"` — **no silent empty text**. Also counts redaction markers (`[REDACTED]`, asterisk/underscore runs, black squares, `XXXX`, `CONFIDENTIAL`). |
| `oalj_parse.py` | Tribunal-aware structured-field extractor. `detect_tribunal` reads first ~800 chars (`Office of Administrative Law Judges` vs `Administrative Review Board`). ALJ branch: `Issue Date:`/`CASE NO.:`/signature block. ARB branch: `DATE:`/`ARB CASE NO.`/`ALJ CASE NO.` (the `appealed_from` join key)/`Before <panel>`. Shared: complainant/respondent, statute-citation detector, outcome classifier, **remedy extractor**. Emits an `OALJDecision` with a `needs_review` flag (required-field gaps or OCR failure). |
| `run.py` | Orchestrator (see run command below). |
| `llm_schema.py` | Pydantic `OaljDecisionLLM` schema for optional LLM-augmented extraction (e.g. lifting respondent fill above the ~84% regex rate, granular remedy amounts). Not invoked by `run.py`; consumed by downstream analysis. |

Source URLs (canonical): aggregates `https://www.whistleblowers.gov/factsheets_page/statistics/FY{YYYY}`; ALJ caselists `https://www.dol.gov/agencies/oalj/topics/libraries/LIBWHIST`; ARB index `…/PUBLIC/ARB/REFERENCES/CASELISTS/ARBINDEX`. `data.dol.gov` is a JS-only SPA dead end and is not probed (see `dol.md`).

## Run command

```bash
uv run python 01grab/dol/run.py            # full corpus; JSONL artifacts only — does NOT write wb.db
uv run python 01grab/dol/run.py --write-db # also write oalj_decisions + osha_complaint_outcomes
```

Stages run in order: `aggregate_stats` → `oalj_discover` (per-statute **and** ARB monthly — discovery always crawls both) → `oalj_download` → extract+parse → write `outputs/oalj_decisions.jsonl` + `outputs/aggregate_stats.json`; DB write happens **only with `--write-db`**.

Flags (argparse): `--statute STAT` (repeatable; default = all 7) · `--tribunal {ALJ,ARB,FEDERAL_COURT}` (repeatable; **default `["ALJ"]`** — gates download + extract/parse, not discovery) · `--limit N` (per-statute cap) · `--skip-aggregate` · `--skip-discover` · `--skip-download` · `--skip-parse` · `--write-db`. There is **no `--no-arb-monthly` flag**.

## Output → `wb.db` tables

Tables created from `02build/schema.sql` (the orchestrator `executescript`s it before insert). See `dol.md` for the full column list + semantics.

| Table | Rows (shipped DB, 2026-05-29) | Written from |
|---|---|---|
| `oalj_decisions` | **6,412** (4,552 ALJ / 1,860 ARB; no `FEDERAL_COURT`) | parsed PDFs, `INSERT OR REPLACE` keyed on `pdf_url` |
| `osha_complaint_outcomes` | **120** (20 statutes × 6 FYs, FY2018–FY2023) | aggregates, `INSERT OR REPLACE` keyed on `(fiscal_year, statute)` |

Program-wide rollups are a `GROUP BY fiscal_year` over `osha_complaint_outcomes` — there is **no** `dol_annual_stats` table.

## Engineering caveats

- **Default run does not write the DB.** `runner.sh` calls `uv run python 01grab/dol/run.py` with **no args**, so in the standard pipeline the DOL stage produces JSONL only and writes **zero rows** to `wb.db`. The shipped tables were populated by a manual `--write-db` run; rebuilding requires passing `--write-db` (and, for the ARB layer, `--tribunal ALJ --tribunal ARB`, since `--tribunal` defaults to ALJ-only and gates extract/parse).
- **ARB rows require explicit `--tribunal ARB`.** Discovery always finds ARB PDFs, but download + extract/parse filter by the `--tribunal` set. A bare run parses ALJ only; the 1,860 shipped ARB rows imply the build passed both tribunals.
- **Rate limiting:** discovery `time.sleep(0.3)` per page; download `time.sleep(0.4)` (~2.5 req/s) — both sequential, single-threaded. No backoff/retry: a non-200 on a per-statute caselist or the ARB index **raises** (aborts that statute/the index); a failed ARB *monthly* page or a failed PDF download is logged and skipped.
- **Idempotency:** download is SHA-256/file-existence dedup'd; DB writes are `INSERT OR REPLACE` on the unique keys — re-runs are safe.
- **OCR:** wired but rarely fires (corpus is born-digital; 0/50 in the SOX scale test). Failures are flagged `text+ocr_failed`, never silently blanked.
- **Hard-coded caselist slugs:** if OALJ adds a new `SOXNLIST`/`STALISTN` slug it is silently missed — discovery emits a per-slug count log to spot the gap. This is a known limitation, not a handled fallback.
- **Multi-complainant / consolidated PDFs** flatten to the first complainant / first case number (one row per PDF). `case_number` is **not yet a safe join key** in the shipped DB (~242 rows disagree with the PDF-filename docket; a bogus `1991-ERA-00025` is shared across 5 PDFs) — validate join hits before relying on the ARB→ALJ reversal-rate self-join. See `dol.md`.

### Code-vs-shipped-DB drift

`dol.md` documents the **shipped DB's** state, where `remedies_json` is a context-blind keyword scan (~456 false positives on non-prevailing rows) and 22 `summary_decision_for_respondent` rows are mislabeled. **The current `oalj_parse.py` has since been fixed:** `parse_remedies(text, outcome)` now returns `[]` for non-prevailing outcomes and otherwise scans **only the operative disposition block** (`extract_disposition_block`) requiring an award verb in-window; `classify_outcome` now disambiguates respondent-MSD-denied/granted-in-part (adds a `summary_decision_partial` label absent from the shipped DB). The shipped `wb.db` was built from the **older** parser — a fresh `--write-db` run would produce the corrected fields. Treat the shipped `remedies_json`/`outcome` per the `dol.md` caveats; treat the parser code as the corrected source of truth. (`wb.db` is FROZEN — do not rebuild it here.)
