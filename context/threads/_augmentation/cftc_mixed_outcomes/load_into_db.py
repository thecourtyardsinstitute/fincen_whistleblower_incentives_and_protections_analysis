"""LOADER (WRITTEN BUT NOT RUN against the main DB) for the CFTC mixed-outcomes augmentation.

Purpose
-------
Apply the per-claimant resolved outcomes in cftc_mixed_resolved.jsonl back onto
cftc_claimants.outcome, replacing the blanket 'mixed' label with the true
per-claimant outcome ('awarded' / 'denied'), leaving genuinely ambiguous rows
untouched (they keep 'mixed').

WHY THIS IS NOT RUN HERE
------------------------
Per the self-contained augmentation rule and the frozen-main-DB rule (main DBs
are frozen after the build -- extend only inside threads), augmentation outputs
live under threads/_augmentation/ and are NOT written into the canonical schema
automatically. The decision whether/when to fold this back into wb.db is made
separately. This script is the ready-to-run mechanism for that decision; it
defaults to DRY-RUN and refuses to write unless explicitly invoked with --apply.

It is keyed on claimant_id (the cftc_claimants PK), so it UPDATEs exactly the
existing rows and never inserts. Rows resolved 'ambiguous' are skipped (their
'mixed' label is preserved). It records a backup of prior outcomes first, and is
guarded so it only ever rewrites a row that is still 'mixed'.

Usage
-----
  python load_into_db.py            # DRY RUN: prints what WOULD change, writes nothing
  python load_into_db.py --apply    # ACTUALLY writes to wb.db (human-authorized only)
"""
import sqlite3, json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DB = r"02build\wb.db"
JSONL = os.path.join(HERE, "cftc_mixed_resolved.jsonl")

WRITABLE = {"awarded", "denied"}  # 'ambiguous' is intentionally skipped (stays 'mixed')


def load_rows():
    rows = []
    with open(JSONL, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main():
    apply = "--apply" in sys.argv
    rows = load_rows()

    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    planned, skipped, guard_errors = [], [], []
    for r in rows:
        cid, new = r["claimant_id"], r["resolved_outcome"]
        if new not in WRITABLE:
            skipped.append(r)
            continue
        cur.execute("SELECT order_source_id, claimant_label, outcome FROM cftc_claimants WHERE claimant_id=?", (cid,))
        cur_row = cur.fetchone()
        if cur_row is None:
            guard_errors.append(f"claimant_id {cid} not found in cftc_claimants")
            continue
        if cur_row["outcome"] != "mixed":
            guard_errors.append(
                f"claimant_id {cid} ({r['order_source_id']}) current outcome={cur_row['outcome']!r} "
                f"is not 'mixed'; refusing to overwrite")
            continue
        planned.append((cid, cur_row["order_source_id"], cur_row["claimant_label"], cur_row["outcome"], new))

    print(f"[{'APPLY' if apply else 'DRY-RUN'}] resolved rows in jsonl: {len(rows)}")
    print(f"  planned UPDATEs (mixed -> awarded/denied): {len(planned)}")
    print(f"  skipped ambiguous (left as 'mixed'):       {len(skipped)}")
    print(f"  guard errors (NOT applied):                {len(guard_errors)}")
    for g in guard_errors:
        print("    GUARD:", g)

    if not apply:
        print("\nDRY-RUN: no changes written. Re-run with --apply (human-authorized) to commit.")
        con.close()
        return

    if guard_errors:
        print("\nABORT: guard errors present; refusing to apply a partial/unsafe write.")
        con.close()
        sys.exit(1)

    ts = datetime.datetime.utcnow().isoformat()
    cur.execute("""CREATE TABLE IF NOT EXISTS _cftc_mixed_outcome_backup (
        claimant_id INTEGER, order_source_id TEXT, prior_outcome TEXT,
        new_outcome TEXT, applied_at TEXT)""")
    for cid, oid, label, prior, new in planned:
        cur.execute("INSERT INTO _cftc_mixed_outcome_backup VALUES (?,?,?,?,?)", (cid, oid, prior, new, ts))
        cur.execute("UPDATE cftc_claimants SET outcome=?, updated_at=? WHERE claimant_id=? AND outcome='mixed'",
                    (new, ts, cid))
    con.commit()
    print(f"\nAPPLIED: {len(planned)} rows updated; backup saved in _cftc_mixed_outcome_backup.")
    con.close()


if __name__ == "__main__":
    main()
