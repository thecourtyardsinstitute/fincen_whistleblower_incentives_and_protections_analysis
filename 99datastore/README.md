# 99datastore/ — export snapshots (regenerated, not shipped)

This directory is the **export target** for the pipeline, not pre-populated data. Stage 5 of the build (`02build/export.py`, invoked by `runner.sh`) writes a versioned snapshot here:

```
99datastore/
├── <UTC-timestamp>_<git-sha>/
│   ├── <table>.parquet      # one parquet per table in wb.db
│   └── wb.db                # a copy of the built database
└── manifest.json            # index of runs (policy: keep only the latest)
```

The canonical built database is `02build/wb.db` (shipped). Snapshots are derived from it and are **not** committed to this repository — run `bash runner.sh` (or `uv run python 02build/export.py`) to regenerate them locally.
