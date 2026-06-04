# `03analysis/` — Analysis layer (read-only DB reporting)

The final pipeline layer. It runs **read-only** roll-up queries against the
frozen canonical DB (`02build/wb.db`) and prints summary tables to stdout. It is
a sanity/at-a-glance reporting stage — **it never writes to `wb.db` or anywhere
else.** It exists so a pipeline run ends with a human-readable cross-program
snapshot, not a build-and-walk-away.

**Deep, per-comment analysis does NOT live here.** Each Notice-and-Comment
research line is its own thread under `context/threads/<thread>/` with its own
`src/`, `data/`, `plt/`, and LLM-augmentation JSONLs: all new derived fields
live inside a thread's `data/`, never in the main schema. This layer is just the
shared, agency-agnostic overview.

## Scripts

Both scripts live in `03analysis/src/`, import `DB_PATH` from
`pipeline.constants`, open the DB read-only via Polars
(`pl.read_database_uri("sqlite:///<db>", ...)`), and run each query through a
`_query_or_skip` helper that prints the result table or a short
"no data yet" message if the table is empty. Output uses a `_safe_print` shim so
Polars' box-drawing characters don't crash a legacy `cp1252` Windows console.

| Script | What it reports | Source tables |
|---|---|---|
| `program_comparison.py` | Cross-agency snapshot in 7 sections: IRS annual awards/recoveries; per-agency row counts; SEC claimant outcomes (avg award %/$); CFTC claimant outcomes joined to order sanctions; FTC enforcement cases (the no-WB-program control); DOL OALJ outcomes by statute; IRS Tax Court whistleblower outcomes | `irs_annual_stats`, `sec_claimants`, `cftc_orders`, `cftc_claimants`, `irs_opinions`, `ftc_cases`, `oalj_decisions` |
| `redaction_analysis.py` | Redaction density/trends in 4 sections: per-agency redaction observation counts; CFTC redaction markers per order by outcome; SEC redaction-flag rates across claimant outcomes; CFTC redaction-type breakdown | `redactions`, `cftc_orders`, `sec_claimants` |

(See `context/schema/<agency>.md` for the meaning, provenance, and bias of each
table/field — this README is the engineering companion, not the data dictionary.)

## Run

Driven by `runner.sh` **Stage 6** (after Stage 4 validate + Stage 5 export):

```sh
uv run python 03analysis/src/redaction_analysis.py
uv run python 03analysis/src/program_comparison.py
```

Each can also be run standalone (both have a `__main__` that calls
`setup_logging()` then the `run_*` function against `DB_PATH`). Each `run_*`
function takes an optional `db_path` arg if you want to point at a different DB.

## Caveats

- **Stage 6 is non-fatal in `runner.sh`.** Each invocation is suffixed with
  `|| echo "(... failed)"`, so a crash here prints a one-line note and the
  pipeline still reports "Pipeline Complete." Treat that note as a TODO, not a
  pass — if analysis failed, the run is not actually clean.
- **Per-query empty/error is also soft.** `_query_or_skip` catches query
  exceptions and prints `Query failed: ...` rather than raising, and prints the
  empty-message when a table has zero rows. A section silently saying "no data
  yet" means that table wasn't loaded — check the relevant `01grab/<agency>` run
  and `02build/validate.py`, don't assume the program has no data.
- **Read-only.** These scripts only `SELECT`; the canonical `wb.db` is frozen.
  Do not add write paths here — derived/comment-specific outputs belong in a
  thread's `data/`.
