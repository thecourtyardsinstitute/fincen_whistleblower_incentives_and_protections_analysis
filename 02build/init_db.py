"""Initialize the SQLite database from schema.sql."""

import sqlite3
from pathlib import Path

from pipeline.constants import DB_PATH, REPO_ROOT

SCHEMA_PATH = REPO_ROOT / "02build" / "schema.sql"


def init_db(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.commit()
    return conn


def main():
    conn = init_db()
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
    ]
    print(f"Database initialized at {DB_PATH}")
    print(f"Tables: {', '.join(tables)}")
    conn.close()


if __name__ == "__main__":
    main()
