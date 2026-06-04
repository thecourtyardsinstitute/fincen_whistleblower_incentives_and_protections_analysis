#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")" && pwd)"
export DB_PATH="${REPO_ROOT}/02build/wb.db"

echo "=== Federal Whistleblower Programs Data Pipeline ==="
echo "Started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Git SHA: $(git -C "${REPO_ROOT}" rev-parse --short HEAD 2>/dev/null || echo 'unknown')"
echo ""

cd "${REPO_ROOT}"
uv sync --quiet

# Stage 0: Initialize database
echo "--- Stage 0: Init DB ---"
uv run python 02build/init_db.py

# Stage 1-3: Per-agency ingest. The leading-zero package name `01grab` cannot
# be used with `python -m 01grab.<agency>.run` (Python parser rejects the
# digit-leading identifier). Script-form invocation works fine.
for agency in sec cftc irs ftc dol; do
    echo ""
    echo "--- Stage 1-3: ${agency} ---"
    # sec/cftc/irs/ftc load wb.db by default; DOL gates its DB write behind
    # --write-db (its OALJ corpus is large + opt-in). The canonical build must
    # load ALL five, so pass the flag for dol.
    flags=""
    [ "${agency}" = "dol" ] && flags="--write-db"
    uv run python "01grab/${agency}/run.py" ${flags}
done

# Stage 4: Validate
echo ""
echo "--- Stage 4: Validate ---"
uv run python 02build/validate.py

# Stage 5: Export
echo ""
echo "--- Stage 5: Export ---"
uv run python 02build/export.py

# Stage 6: Analysis
echo ""
echo "--- Stage 6: Analysis ---"
uv run python 03analysis/src/redaction_analysis.py || echo "(redaction analysis failed)"
uv run python 03analysis/src/program_comparison.py || echo "(program comparison failed)"

echo ""
echo "=== Pipeline Complete ==="
echo "Finished: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "Database: ${DB_PATH}"
echo "Exports:  ${REPO_ROOT}/99datastore/"
