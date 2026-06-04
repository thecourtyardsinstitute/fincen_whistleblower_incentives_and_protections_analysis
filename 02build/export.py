"""Export SQLite database to Parquet files and a versioned manifest entry."""

import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import polars as pl

from pipeline.constants import DB_PATH, REPO_ROOT
from pipeline.logging_config import get_logger, setup_logging

log = get_logger(__name__)

DATASTORE = REPO_ROOT / "99datastore"
MANIFEST = DATASTORE / "manifest.json"


def _current_git_sha() -> str | None:
    """Return short HEAD SHA, or None if git is unavailable.

    Logs explicitly so the manifest's git_sha=None is traceable to a real
    error rather than a silent swallow.
    """
    try:
        sha = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL, text=True,
        ).strip()
        return sha or None
    except (subprocess.CalledProcessError, FileNotFoundError, OSError) as exc:
        log.warning("export_git_sha_unavailable", error=str(exc))
        return None


# Each entry: (table_name, SELECT query). Queries are run via pl.read_database_uri,
# so they need to be SQLite-flavored.
_EXPORT_TABLES = {
    "sec_claimants": "SELECT * FROM sec_claimants",
    "sec_orders": "SELECT * FROM sec_orders",
    "sec_annual_stats": "SELECT * FROM sec_annual_stats",
    "cftc_orders": "SELECT * FROM cftc_orders",
    "cftc_claimants": "SELECT * FROM cftc_claimants",
    "irs_opinions": "SELECT * FROM irs_opinions",
    "irs_annual_stats": "SELECT * FROM irs_annual_stats",
    "ftc_cases": "SELECT * FROM ftc_cases",
    "ftc_case_documents": "SELECT * FROM ftc_case_documents",
    "ftc_sentinel_annual": "SELECT * FROM ftc_sentinel_annual",
    "ftc_sentinel_state_year": "SELECT * FROM ftc_sentinel_state_year",
    "oalj_decisions": "SELECT * FROM oalj_decisions",
    "osha_complaint_outcomes": "SELECT * FROM osha_complaint_outcomes",
    "redactions": "SELECT * FROM redactions",
    "pipeline_runs": "SELECT * FROM pipeline_runs",
}


def export_parquet(db_path: Path = DB_PATH):
    DATASTORE.mkdir(parents=True, exist_ok=True)
    uri = f"sqlite:///{db_path}"

    git_sha = _current_git_sha() or "unknown"
    now = datetime.now(timezone.utc)
    run_name = f"{now.strftime('%Y%m%d_%H%M%S')}_{git_sha}"
    run_dir = DATASTORE / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    manifest_entry = {
        "run_name": run_name,
        "timestamp": now.isoformat(),
        "git_sha": git_sha,
        "db_path": str(db_path),
        "exports": {},
    }

    for name, query in _EXPORT_TABLES.items():
        out = run_dir / f"{name}.parquet"
        # Each step (read / write / record) is wrapped narrowly so we know
        # WHICH step failed if something goes wrong.
        try:
            df = pl.read_database_uri(query, uri)
        except Exception as e:
            log.error("export_query_failed", name=name, error=str(e))
            manifest_entry["exports"][name] = {
                "error_step": "query", "error": str(e),
            }
            continue
        try:
            df.write_parquet(out)
        except Exception as e:
            log.error("export_write_failed", name=name, path=str(out), error=str(e))
            manifest_entry["exports"][name] = {
                "error_step": "write", "error": str(e),
                "rows": len(df), "columns": len(df.columns),
            }
            continue
        manifest_entry["exports"][name] = {
            "rows": len(df),
            "columns": len(df.columns),
            "path": str(out.relative_to(DATASTORE)),
        }
        log.info("exported", name=name, rows=len(df))

    # Copy the live DB into the run dir for archival. Filename matches the
    # source (wb.db) for traceability.
    db_copy = run_dir / "wb.db"
    shutil.copy2(db_path, db_copy)
    manifest_entry["db_copy"] = str(db_copy.relative_to(DATASTORE))

    # Keep-only-latest policy: the datastore mirrors the CURRENT canonical DB,
    # not build history (git is the history). Prune older snapshot dirs and reset
    # the manifest to this run alone, so 99datastore/ stays one snapshot + manifest.
    for old in DATASTORE.iterdir():
        if old.is_dir() and old.resolve() != run_dir.resolve():
            shutil.rmtree(old)
    MANIFEST.write_text(json.dumps([manifest_entry], indent=2))

    log.info("export_complete", run_dir=str(run_dir))
    print(f"\nExported to {run_dir}")
    return run_dir


if __name__ == "__main__":
    setup_logging()
    export_parquet()
