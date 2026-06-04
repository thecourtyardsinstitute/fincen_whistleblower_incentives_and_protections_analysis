"""Orchestrator for the DOL pipeline.

Runs the four stages in order:
1. aggregate_stats.fetch_and_parse_all()  -- BS4 parser
2. oalj_discover.discover_all()           -- caselist crawl -> manifest
3. oalj_download.download_manifest()      -- polite PDF download
4. Extract + parse every downloaded PDF and write a JSONL artefact

Writes to wb.db when --write-db is passed; otherwise leaves only on-disk
manifest + JSONL artifacts.

Usage:
    uv run python 01grab/dol/run.py                  # full corpus, JSONL only
    uv run python 01grab/dol/run.py --statute AMLA --statute CFPA
    uv run python 01grab/dol/run.py --skip-download
    uv run python 01grab/dol/run.py --limit 5
    uv run python 01grab/dol/run.py --write-db       # also write oalj_decisions
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from pipeline.logging_config import get_logger, setup_logging

from . import aggregate_stats, oalj_discover, oalj_download, oalj_extract, oalj_parse

log = get_logger(__name__)

PKG_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = PKG_DIR / "manifests" / "oalj_manifest.json"
DECISIONS_JSONL = PKG_DIR / "outputs" / "oalj_decisions.jsonl"
AGG_JSON = PKG_DIR / "outputs" / "aggregate_stats.json"


def run_aggregate_stats() -> dict:
    log.info("stage1_aggregate_stats_start")
    data = aggregate_stats.fetch_and_parse_all()
    AGG_JSON.parent.mkdir(parents=True, exist_ok=True)
    serial = {
        "source_year": data["source_year"],
        "discovered_years": data["discovered_years"],
        "cases_received": [
            {"fiscal_year": fy, "statute": s, "count": c}
            for (fy, s), c in data["cases_received"].items()
        ],
        "cases_completed": [
            {"fiscal_year": fy, "statute": s, "count": c}
            for (fy, s), c in data["cases_completed"].items()
        ],
        "determinations": [
            {"fiscal_year": fy, "statute": s, **v}
            for (fy, s), v in data["determinations"].items()
        ],
    }
    AGG_JSON.write_text(json.dumps(serial, indent=2))
    log.info(
        "stage1_aggregate_stats_done",
        cases_received=len(serial["cases_received"]),
        cases_completed=len(serial["cases_completed"]),
        determinations=len(serial["determinations"]),
        out=str(AGG_JSON),
    )
    return data


def run_discover(statutes: list[str]) -> Path:
    log.info("stage2_discover_start", statutes=statutes)
    oalj_discover.discover_all(statutes=statutes, out_path=MANIFEST_PATH)
    log.info("stage2_discover_done", out=str(MANIFEST_PATH))
    return MANIFEST_PATH


def run_download(
    manifest_path: Path, statutes: list[str], tribunals: list[str], limit: int | None,
) -> None:
    log.info("stage3_download_start", statutes=statutes, tribunals=tribunals, limit=limit)
    oalj_download.download_manifest(
        manifest_path=manifest_path,
        statutes=statutes, tribunals=tribunals, limit=limit,
    )
    log.info("stage3_download_done")


def _write_decisions_to_db(decisions: list[dict], aggregates: dict | None) -> None:
    """Write parsed decisions to oalj_decisions, plus OSHA aggregates."""
    from pipeline.constants import DB_PATH
    from pipeline.db import get_connection

    conn = get_connection(DB_PATH)
    schema_path = Path(__file__).resolve().parents[2] / "02build" / "schema.sql"
    conn.executescript(schema_path.read_text(encoding="utf-8"))
    conn.commit()

    n_decisions = 0
    for d in decisions:
        conn.execute(
            """INSERT OR REPLACE INTO oalj_decisions (
                pdf_url, pdf_path, statute, decision_tribunal,
                case_number, osha_case_number, appealed_from_case_number,
                complainant, respondent, judge_name, arb_panel_csv,
                decision_date_iso, decision_date_raw, fiscal_year,
                decision_type, outcome,
                statutes_cited_json, remedies_json, arb_review_signal,
                page_count, char_count, extraction_method, redaction_count,
                raw_text_preview,
                source_caselist_url, docket_caselist, party_caption_caselist,
                decision_type_caselist, judge_caselist, caselist_decision_date,
                date_source, needs_review
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                d["pdf_url"], d["pdf_path"], d["statute"], d["decision_tribunal"],
                d["case_number"], d["osha_case_number"], d["appealed_from_case_number"],
                d["complainant"], d["respondent"], d["judge_name"], d["arb_panel_csv"],
                d["decision_date_iso"], d["decision_date_raw"], d["fiscal_year"],
                d["decision_type"], d["outcome"],
                json.dumps(d.get("statutes_cited", [])),
                json.dumps(d.get("remedies", [])),
                int(bool(d.get("arb_review_signal"))),
                d.get("page_count"), d.get("char_count"),
                d.get("extraction_method"), d.get("redaction_count", 0),
                d.get("raw_text_preview"),
                d.get("source_caselist_url"),
                d.get("docket_caselist"), d.get("party_caption_caselist"),
                d.get("decision_type_caselist"), d.get("judge_caselist"),
                # renamed from alj_filing_date_caselist (issuance date, not filing)
                d.get("caselist_decision_date"),
                d.get("date_source"),
                int(bool(d.get("needs_review"))),
            ),
        )
        n_decisions += 1

    n_osha = 0
    if aggregates:
        determinations = aggregates.get("determinations", {})
        cases_received = aggregates.get("cases_received", {})
        cases_completed = aggregates.get("cases_completed", {})
        # Aggregate (fy, statute) keys from all three sources
        keys = set(determinations.keys()) | set(cases_received.keys()) | set(cases_completed.keys())
        for fy, statute in keys:
            det = determinations.get((fy, statute), {})
            rec = cases_received.get((fy, statute))
            comp = cases_completed.get((fy, statute))
            conn.execute(
                """INSERT OR REPLACE INTO osha_complaint_outcomes (
                    fiscal_year, statute,
                    merit_findings, settled_osha, settled_other,
                    dismissed, kick_out, withdrawn,
                    total_determinations, cases_received, cases_completed,
                    source_url
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    fy, statute,
                    det.get("merit_findings"), det.get("settled_osha"), det.get("settled_other"),
                    det.get("dismissed"), det.get("kick_out"), det.get("withdrawn"),
                    det.get("total_determinations"),
                    rec, comp,
                    f"https://www.whistleblowers.gov/factsheets_page/statistics/FY{fy}",
                ),
            )
            n_osha += 1

    conn.commit()
    conn.close()
    log.info("dol_persist_complete", oalj_decisions=n_decisions, osha_rows=n_osha)


def run_extract_and_parse(
    manifest_path: Path, statutes: list[str], tribunals: list[str], limit: int | None,
) -> list[dict]:
    log.info("stage4_extract_parse_start")
    manifest = json.loads(manifest_path.read_text())
    DECISIONS_JSONL.parent.mkdir(parents=True, exist_ok=True)

    statutes_filter = set(statutes) if statutes else None
    tribunals_filter = set(tribunals) if tribunals else None
    n_total = 0
    n_skipped = 0
    n_review = 0
    per_statute_done: dict[str, int] = {}
    decisions_for_db: list[dict] = []

    with DECISIONS_JSONL.open("w") as out:
        for statute, entries in manifest.items():
            if statutes_filter and statute not in statutes_filter:
                continue
            for entry in entries:
                if tribunals_filter and entry.get("decision_tribunal") not in tribunals_filter:
                    continue
                if limit is not None and per_statute_done.get(statute, 0) >= limit:
                    continue

                local_path = (
                    PKG_DIR / "pdfs" / statute /
                    oalj_download.safe_filename(entry["pdf_url"])
                )
                if not local_path.exists() or local_path.stat().st_size == 0:
                    n_skipped += 1
                    continue

                try:
                    extraction = asdict(oalj_extract.extract_text(local_path))
                    decision = oalj_parse.parse_decision(extraction, caselist_entry=entry)
                    if decision.needs_review:
                        n_review += 1
                    jsonable = oalj_parse.to_jsonable(decision)
                    out.write(json.dumps(jsonable, default=str) + "\n")
                    decisions_for_db.append(jsonable)
                    n_total += 1
                    per_statute_done[statute] = per_statute_done.get(statute, 0) + 1
                    if n_total % 50 == 0:
                        log.info(
                            "stage4_progress", n_total=n_total,
                            n_review=n_review, n_skipped=n_skipped,
                        )
                except Exception as exc:
                    log.warning(
                        "stage4_parse_failed",
                        pdf=str(local_path), error_type=type(exc).__name__,
                        error=str(exc)[:300],
                    )
                    n_skipped += 1

    log.info(
        "stage4_extract_parse_done",
        n_total=n_total, n_review=n_review, n_skipped=n_skipped,
        out=str(DECISIONS_JSONL),
    )
    return decisions_for_db


def main() -> None:
    setup_logging()
    p = argparse.ArgumentParser()
    p.add_argument("--statute", action="append", default=None,
                   help="Default: all seven in-scope statutes")
    p.add_argument("--tribunal", action="append", default=["ALJ"],
                   help="Default: ALJ only")
    p.add_argument("--limit", type=int, default=None, help="Per-statute cap")
    p.add_argument("--skip-aggregate", action="store_true")
    p.add_argument("--skip-discover", action="store_true")
    p.add_argument("--skip-download", action="store_true")
    p.add_argument("--skip-parse", action="store_true")
    p.add_argument("--write-db", action="store_true",
                   help="Write parsed decisions + aggregates to wb.db")
    args = p.parse_args()

    statutes = args.statute or list(oalj_discover.DEFAULT_STATUTES)
    tribunals = args.tribunal

    aggregates = None
    if not args.skip_aggregate:
        aggregates = run_aggregate_stats()
    if not args.skip_discover:
        run_discover(statutes)
    if not args.skip_download:
        run_download(MANIFEST_PATH, statutes, tribunals, args.limit)

    decisions: list[dict] = []
    if not args.skip_parse:
        decisions = run_extract_and_parse(MANIFEST_PATH, statutes, tribunals, args.limit)

    if args.write_db:
        _write_decisions_to_db(decisions, aggregates)


if __name__ == "__main__":
    sys.exit(main() or 0)
