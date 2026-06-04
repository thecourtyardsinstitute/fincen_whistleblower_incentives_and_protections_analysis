# FinCEN Whistleblower Incentives and Protections — Analysis & Replication

Replication materials for the **Courtyards Institute**'s public comments on FinCEN's Notice of Proposed Rulemaking, **"Whistleblower Incentives and Protections"** (91 FR 16328; codified as **31 CFR 1010.930**; comment deadline **2026-06-01**).

The comments argue from evidence: a comparative database of the federal whistleblower programs that already exist (SEC, CFTC, IRS, DOL) plus a no-bounty control (FTC), used to show how each design choice FinCEN proposes has played out where a sibling agency already made it. This repository contains the database, the pipeline that builds it from primary sources, and one self-contained research folder per filed comment so every number in every comment can be traced and reproduced.

> **Scope of evidence.** The database is **descriptive** — distributions, denial taxonomies, win/loss shapes, cross-program contrasts. It is **not** causal: FinCEN's rule is not yet in force and no cases exist under it, so every cross-program comparison is an analogy, framed as such. Magnitudes (tip volumes, award totals) come from the agencies' published aggregate reports, not from the case corpora.

## Repository layout

```
runner.sh            one-command rebuild: ingest -> build -> validate -> export
01grab/              per-agency scrapers/parsers (sec/ cftc/ irs/ ftc/ dol/)
02build/             unified schema + ETL + validation + export, and the built DB
  schema.sql  init_db.py  validate.py  export.py  wb.db
03analysis/          cross-program analysis scripts (read-only over wb.db)
pipeline/            shared Python package (HTTP client, PDF/OCR, DB, text utils)
context/
  schema/            per-agency source-of-truth docs (sec/cftc/irs/ftc/dol + methodology)
  src/               primary sources: the NPRM PDF + a section-mined index of it
  pipeline/          how wb.db is built, end to end
  threads/           one folder per filed comment (the comment + the analysis behind it)
```

## The data surface

`02build/wb.db` (SQLite) is the structured, **frozen** extraction over the source documents — read it, don't write to it. The raw source PDFs are **not** shipped (they are public records, several GB); the scrapers in `01grab/` re-fetch them on demand, and `wb.db` already carries the structured result. The table below maps every data stream to its source, its schema doc, the script that builds it, and where it lives in this repo.

| Data | Source | Schema | Build script | In this repo |
|---|---|---|---|---|
| SEC award final orders & per-claimant determinations | [SEC OWB final orders](https://www.sec.gov/enforcement-litigation/whistleblower-program/final-orders-whistleblower-award-determinations) (server-rendered HTML + order PDFs) | [`context/schema/sec.md`](context/schema/sec.md) · [`02build/schema.sql`](02build/schema.sql) | [`01grab/sec/run.py`](01grab/sec/run.py) | `wb.db`: `sec_orders` (1,011), `sec_claimants` (1,162). Order PDFs: re-fetch. |
| SEC program aggregates (tip volumes, award totals, 21F-17) | SEC OWB Annual Reports to Congress | [`context/schema/sec.md`](context/schema/sec.md) | [`01grab/sec/run.py`](01grab/sec/run.py) | `wb.db`: `sec_annual_stats` (10) |
| CFTC award orders & per-claimant determinations | [whistleblower.gov orders JSON](https://www.whistleblower.gov/) + order PDFs | [`context/schema/cftc.md`](context/schema/cftc.md) | [`01grab/cftc/run.py`](01grab/cftc/run.py) | `wb.db`: `cftc_orders` (148), `cftc_claimants` (507). Order PDFs: re-fetch. |
| IRS Tax Court whistleblower opinions | [CourtListener REST API](https://www.courtlistener.com/) (IRC §6103 blocks individual award data) | [`context/schema/irs.md`](context/schema/irs.md) | [`01grab/irs/run.py`](01grab/irs/run.py) | `wb.db`: `irs_opinions` (46). Opinion PDFs: re-fetch. |
| IRS program aggregates | IRS Publication 5241 (WBO Annual Reports) | [`context/schema/irs.md`](context/schema/irs.md) | [`01grab/irs/run.py`](01grab/irs/run.py) | `wb.db`: `irs_annual_stats` (10). Report PDFs: re-fetch. |
| FTC enforcement (no-bounty **control**) | [FTC legal library](https://www.ftc.gov/legal-library/browse/cases-proceedings) + FTC Sentinel data book | [`context/schema/ftc.md`](context/schema/ftc.md) | [`01grab/ftc/run.py`](01grab/ftc/run.py) | `wb.db`: `ftc_cases` (2,672), `ftc_case_documents` (4,635), `ftc_sentinel_annual` (7), `ftc_sentinel_state_year` (364) |
| DOL anti-retaliation decisions (AMLA/SOX/CFPA/TFA + 20 statutes) | [DOL OALJ decisions](https://www.oalj.dol.gov/) | [`context/schema/dol.md`](context/schema/dol.md) | [`01grab/dol/run.py --write-db`](01grab/dol/run.py) | `wb.db`: `oalj_decisions` (6,412). Decision PDFs: re-fetch. |
| OSHA whistleblower complaint outcomes | [whistleblowers.gov statistics](https://www.whistleblowers.gov/) | [`context/schema/dol.md`](context/schema/dol.md) | [`01grab/dol/run.py`](01grab/dol/run.py) | `wb.db`: `osha_complaint_outcomes` (120) |
| Redaction tracking (award-% / dollar masking) | Derived during SEC/CFTC parsing | [`02build/schema.sql`](02build/schema.sql) | `01grab/sec`, `01grab/cftc` | `wb.db`: `redactions` (3,279) |
| Build provenance | This pipeline | [`02build/schema.sql`](02build/schema.sql) | `runner.sh` | `wb.db`: `pipeline_runs` (14), `_migration_log` |

See [`context/pipeline/00_work_order.md`](context/pipeline/00_work_order.md) for the full stage-by-stage build, and each [`context/schema/<agency>.md`](context/schema) for that program's data, its grain, and its biases/caveats (e.g. SEC award percentages are heavily redacted — observed vs. redacted N is reported throughout, and redacted ≠ zero).

## The comments

Each folder in [`context/threads/`](context/threads) is one filed comment plus the self-contained analysis behind it: a problem statement, findings, the rendered comment, and the `src/`/`data/`/`plt/` that reproduce its numbers. Every comment names a specific provision of `31 CFR 1010.930`, argues the harm, backs it with the data here, and proposes a concrete fix drawn from how an existing program already handles it.

| Comment | Provision | In brief |
|---|---|---|
| `fincen_90day_window_no_goodcause` | (d)(1) | Add good-cause tolling (cf. SEC Rule 21F-8(a)) and a duty to notify identified tipsters; the exception-free clock forfeits earned awards. |
| `fincen_120day_compliance_wait` | (c)(5)(iii) | The 120-day internal-compliance wait has no imminent-injury / already-reported escape valve. |
| `fincen_conviction_only_bar` | (c)(5)(i)(B) | Endorse but narrow the conviction-based eligibility bar. |
| `fincen_discretionary_aggregation` | (a)(3)(iii) | Aggregate related actions by rule, as SEC does, rather than by discretion. |
| `fincen_irs_mandatory_vs_discretionary` | (g)(1) | Make the award amount reviewable (cf. CFTC §165.13(a)); IRS's discretionary track pays far less per claimant than its mandatory track. |
| `fincen_irs_gatekeeping_opaque_denials` | (b)(2),(g) | Require a brief written statement of reasons per denial and define "reasonable time." |
| `fincen_no_noca_unreviewable_gate` | (d)(1),(g) | The Notice-of-Covered-Action posting operates as an unreviewable eligibility gate. |
| `fincen_fund_deferred_prioritization` | (e)(5) | Prioritize and time fund payouts so deferred awards are not indefinitely delayed. |
| `fincen_anti_impeding_21f17` | (f)(4) | Give the anti-impeding provision enforcement teeth (cf. SEC Rule 21F-17 practice). |
| `fincen_attorney_client_privilege_rfc10` | (c)(5)(iv)(A)(1) | The attorney-client-privilege exclusion (RFC #10) and how the IRS anonymity regime handles the analog. |
| `fincen_appeal_record_exclusions` | (g)(2),(g)(3) | The review record excludes other-agency-held and BSA-reported materials, so even permitted review runs on an incomplete record. |
| `fincen_originality_publicsource_gate` | (a) | The originality / public-source eligibility gate. |
| `fincen_redaction_transparency` | (g) | Award-determination redaction practice and what it hides from the public record. |
| `fincen_voluntary_routine_exam` | (a) | The voluntariness exclusion for information arising from a routine examination. |

## Running it

```bash
cp .env.example .env     # then set WB_CONTACT_EMAIL — some federal sources (e.g. SEC) require a real contact in the User-Agent
bash runner.sh           # uv sync, then ingest all five agencies -> build -> validate -> export
```

The pipeline is idempotent: PDFs are deduped by SHA-256 and rows are upserted by source id. Because the raw PDFs are not shipped, the first run re-fetches them from the sources above; `wb.db` is also included directly if you only want to query the built data. Run analysis or thread scripts from the repository root.

```bash
# query the built database directly
python -c "import sqlite3; c=sqlite3.connect('02build/wb.db'); print(c.execute('SELECT outcome, COUNT(*) FROM sec_claimants GROUP BY outcome').fetchall())"
```

## Stack

Python 3.12+, [uv](https://docs.astral.sh/uv/) for dependencies. Key libraries: httpx, PyMuPDF, easyocr, polars, structlog. SQLite for storage, Parquet for analytical export.
