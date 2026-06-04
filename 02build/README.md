# `02build/` — the build layer

The **build layer** turns an empty file into the canonical comparative database
(`wb.db`) and snapshots it for sharing. It owns three things: the **schema**
(the single source of truth for what tables exist), the **integrity check** that
runs after ingest, and the **export** that mirrors the live DB into versioned
parquet + a DB copy under `99datastore/`. The per-agency scrapers in `01grab/`
are what actually *fill* the tables; this layer defines and verifies the vessel.

Where this sits in the pipeline (`runner.sh`):

```
Stage 0  init_db.py        →  creates empty wb.db from schema.sql
Stage 1-3 01grab/<agency>  →  scrapers WRITE rows into wb.db
Stage 4  validate.py       →  post-ingest integrity / sanity check
Stage 5  export.py         →  snapshot all tables → 99datastore/<run>/
(Stage 6  03analysis/      →  reads wb.db; not part of this layer)
```

`DB_PATH` defaults to `02build/wb.db` (set in `runner.sh`, sourced from
`pipeline.constants.DB_PATH`).

## `wb.db` is FROZEN and canonical

`02build/wb.db` is the **frozen, canonical** DB. Do **not** add columns or tables
to it for analysis — all derived/thread-specific fields live in
`context/threads/<thread>/data/` (per the repo's thread-self-contained rule).

It was **corrected at source**: parsers were patched in place and values rewritten
in `wb.db` itself (not in a side-correction layer). Row-level provenance for those
corrections is retained in `wb.db`'s `_migration_log` table.

## Modules

| File | Stage | What it does | Run |
| --- | --- | --- | --- |
| `schema.sql` | — | Canonical DDL: every table, CHECK constraint, index, and the cross-agency views. Source of truth for table shape; rich inline comments carry data semantics. | (read by `init_db.py`) |
| `init_db.py` | 0 | Opens/creates `DB_PATH`, sets `PRAGMA journal_mode=WAL` + `foreign_keys=ON`, `executescript`s `schema.sql` (all `CREATE … IF NOT EXISTS`, so it's idempotent), prints the table list. | `uv run python 02build/init_db.py` |
| `validate.py` | 4 | Sanity-checks scraped row counts. Compares IRS Tax-Court opinion counts per FY against the official `irs_annual_stats.total_awards_paid_count`, flags >5% deltas, and prints per-agency totals. SEC/CFTC are not cross-checked (the scraped listing IS the official source). | `uv run python 02build/validate.py` |
| `export.py` | 5 | Mirrors all 15 tables to `99datastore/<UTC-timestamp>_<git_sha>/<table>.parquet` (via polars `read_database_uri`), copies the live `wb.db` into the run dir, and appends a run entry to `99datastore/manifest.json`. | `uv run python 02build/export.py` |

### `validate.py` — what it is and is NOT

It is a **sanity check**, not a row-for-row reconciliation. Scraped IRS = Tax
Court *opinions* (a small subset of all awards paid), so the IRS comparison is
expected to differ from the annual-report total — it catches gross drift, not
exact equality. Views/migrations don't run here; only `runner.sh` wires it after
ingest. A flagged FY emits a `validation_flag` warning (a TODO to investigate,
not a pass).

### `export.py` — caveats

- Each table read/write is wrapped per-step; a failed table records an
  `error_step` in the manifest entry and continues, so a partial export is
  visible in `manifest.json` rather than silently empty.
- `git_sha` falls back to `"unknown"` (logged) if git is unavailable.
- The script **appends** to `manifest.json` every run. The intended on-disk
  policy is **keep only the latest run** — see `99datastore/README.md` for the
  pruning convention; `export.py` itself does not prune old run dirs.

## Tables in `wb.db` (high level)

Per-agency data semantics + collection bias live in **`context/schema/<agency>.md`** —
this README is the engineering companion, not the data dictionary. Grain and
intent in one line each:

- **SEC** — `sec_claimants` (one row per claimant unit; an order PDF → N rows),
  `sec_orders` (one row per order PDF, order-level metadata), `sec_annual_stats`
  (per-FY OWB Annual-Report-to-Congress aggregates: tips, FY+cumulative award
  totals, Rule 21F-17 counts — figures the case-order corpus structurally can't hold).
- **CFTC** — `cftc_orders` (one row per determination PDF), `cftc_claimants`
  (one row per claimant, FK → `cftc_orders`).
- **IRS** — `irs_opinions` (one row per U.S. Tax Court opinion; CourtListener +
  TWLF discovery merged; §6103 redacts bounty dollars so the schema captures
  litigation-*outcome* shape), `irs_annual_stats` (per-FY Pub. 5241 aggregates,
  7623(a) vs (b)).
- **FTC** (control group — no whistleblower program) — `ftc_cases` (enforcement
  cases, HTML + data.gov CSV merged), `ftc_case_documents` (per-case PDFs),
  `ftc_sentinel_annual` + `ftc_sentinel_state_year` (Consumer Sentinel
  consumer-reporting volumes — the "no-incentive" control).
- **DOL** — `oalj_decisions` (anti-retaliation ALJ/ARB/federal-court decisions
  across AMLA/SOX/CFPA/TFA/STAA/FRSA/ERA), `osha_complaint_outcomes` (per-FY/per-statute
  OSHA aggregate dispositions).
- **Cross-cutting** — `redactions` (per-marker redaction observations),
  `pipeline_runs` (per-stage idempotency/observability tracking).
- **Views** — `v_claimant_outcomes` (SEC + CFTC claimant-grain + IRS
  opinion-grain outcomes normalised into one stream).

## Footguns

- Editing `schema.sql` does **not** alter an existing `wb.db` — the
  `IF NOT EXISTS` clauses skip tables that already exist. A schema change means a
  rebuild (or a migration), not a re-run of `init_db.py` over the live DB.
- WAL mode leaves `wb.db-wal` / `wb.db-shm` sidecar files; that's expected.
