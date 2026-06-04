"""Loader for the IRS legal-issue / holding-category augmentation.

SELF-CONTAINED AUGMENTATION: this does NOT modify the frozen main
schema (02build/wb.db). It loads extractions.jsonl into a separate augmentation
table `irs_legal_issue` in a thread-local SQLite DB
(threads/_augmentation/irs_legal_issue/irs_legal_issue.db), keyed on source_id
which joins 1:1 to main.irs_opinions.source_id.

To load:
    python threads/_augmentation/irs_legal_issue/load.py

To join against the main DB at analysis time, ATTACH both:
    ATTACH '02build/wb.db' AS main;
    ATTACH 'threads/_augmentation/irs_legal_issue/irs_legal_issue.db' AS aug;
    SELECT o.docket_number, o.document_date, a.legal_issue_category, a.cites_6103,
           a.outcome_for_whistleblower, a.holding_summary
    FROM main.irs_opinions o
    JOIN aug.irs_legal_issue a USING (source_id)
    ORDER BY o.document_date;

Idempotent: drops + recreates the aug table, then bulk-inserts. Verifies row count
== source JSONL count and that every source_id exists in main.irs_opinions (1:1).
"""
import json, os, sqlite3, sys

BASE = os.path.dirname(os.path.abspath(__file__))
JSONL = os.path.join(BASE, "extractions.jsonl")
AUG_DB = os.path.join(BASE, "irs_legal_issue.db")
MAIN_DB = os.path.abspath(os.path.join(BASE, "..", "..", "..", "02build", "wb.db"))

DDL = """
CREATE TABLE irs_legal_issue (
    source_id                 TEXT PRIMARY KEY,   -- joins to main.irs_opinions.source_id
    docket_number             TEXT,
    legal_issue_category      TEXT NOT NULL,      -- controlled vocab (see README)
    holding_summary           TEXT NOT NULL,      -- faithful summary of the court's holding
    cites_6103                INTEGER NOT NULL,   -- 0/1; deterministic: opinion text contains "6103"
    outcome_for_whistleblower TEXT NOT NULL,      -- denied | procedural_win | mixed | remanded
    evidence_quote            TEXT NOT NULL,      -- VERBATIM slice of the opinion (or curated TWLF for limited-text rows)
    -- provenance --
    petitioner_name           TEXT,
    document_date             TEXT,
    fiscal_year               INTEGER,
    opinion_type              TEXT,
    twlf_citation             TEXT,
    page_count                INTEGER,
    n_6103_hits               INTEGER,            -- raw count of "6103" occurrences in the text layer
    quote_source              TEXT,               -- opinion_text | twlf_curated
    needs_review              INTEGER,            -- 0/1
    review_note               TEXT
);
"""

COLS = ["source_id", "docket_number", "legal_issue_category", "holding_summary",
        "cites_6103", "outcome_for_whistleblower", "evidence_quote", "petitioner_name",
        "document_date", "fiscal_year", "opinion_type", "twlf_citation", "page_count",
        "n_6103_hits", "quote_source", "needs_review", "review_note"]


def _coerce(col, val):
    if col in ("cites_6103", "needs_review") and isinstance(val, bool):
        return int(val)
    return val


def load(verify_against_main=True):
    recs = [json.loads(l) for l in open(JSONL, encoding="utf-8") if l.strip()]
    con = sqlite3.connect(AUG_DB)
    cur = con.cursor()
    cur.execute("DROP TABLE IF EXISTS irs_legal_issue")
    cur.executescript(DDL)
    for r in recs:
        cur.execute(
            "INSERT INTO irs_legal_issue (%s) VALUES (%s)" % (
                ",".join(COLS), ",".join("?" * len(COLS))),
            [_coerce(c, r.get(c)) for c in COLS])
    con.commit()

    n = cur.execute("SELECT COUNT(*) FROM irs_legal_issue").fetchone()[0]
    assert n == len(recs), "loaded %d != jsonl %d" % (n, len(recs))

    if verify_against_main and os.path.isfile(MAIN_DB):
        cur.execute("ATTACH ? AS main", (MAIN_DB,))
        orphans = cur.execute(
            "SELECT a.source_id FROM irs_legal_issue a "
            "LEFT JOIN main.irs_opinions o USING(source_id) WHERE o.source_id IS NULL"
        ).fetchall()
        assert not orphans, "orphan source_ids not in main.irs_opinions: %s" % orphans
        total_main = cur.execute("SELECT COUNT(*) FROM main.irs_opinions").fetchone()[0]
        print("main.irs_opinions rows: %d ; augmentation rows: %d (1:1 coverage: %s)"
              % (total_main, n, total_main == n))
        cur.execute("DETACH main")
    con.close()
    print("Loaded %d rows into %s (table irs_legal_issue)." % (n, AUG_DB))
    return n


if __name__ == "__main__":
    load(verify_against_main=("--no-main" not in sys.argv))
