"""Validate the curated DISPO in resolve.py against the LIVE DB roster + operative text.

Checks (all programmatic, no eyeballing):
 1. Every mixed claimant_number for each order is covered by grant/deny/ambiguous,
    or (generic) the order is a single-row generic order.
 2. grant & deny are disjoint.
 3. For each grant/deny claimant number that is NOT flagged medium/low, the
    operative raw_text actually contains a 'Claimant N' token (sanity: we didn't
    invent a number not in the doc).
 4. Report any mixed number NOT handled (would become ambiguous via gate-fail).
Writes a SHORT verdict to _validate_verdict.txt and details to _validate.json.
"""
import sqlite3, re, json, os, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
DB = r"02build\wb.db"

spec = importlib.util.spec_from_file_location("resolve", os.path.join(HERE, "resolve.py"))
resolve = importlib.util.module_from_spec(spec); spec.loader.exec_module(resolve)
DISPO = resolve.DISPO

con = sqlite3.connect(DB); con.row_factory = sqlite3.Row; cur = con.cursor()
cur.execute("SELECT DISTINCT order_source_id FROM cftc_claimants WHERE outcome='mixed' ORDER BY order_source_id")
oids = [r[0] for r in cur.fetchall()]

problems = []
details = []
for oid in oids:
    cur.execute("SELECT claimant_number FROM cftc_claimants WHERE order_source_id=? AND outcome='mixed'", (oid,))
    mixed_nums = sorted(set(r[0] for r in cur.fetchall() if r[0] is not None))
    has_null = False
    cur.execute("SELECT COUNT(*) FROM cftc_claimants WHERE order_source_id=? AND outcome='mixed' AND claimant_number IS NULL", (oid,))
    if cur.fetchone()[0] > 0: has_null = True

    d = DISPO.get(oid)
    if d is None:
        problems.append(f"{oid}: NOT in DISPO"); continue

    cur.execute("SELECT raw_text FROM cftc_orders WHERE source_id=?", (oid,))
    raw = (cur.fetchone()["raw_text"] or "")
    # normalize OCR | -> 1 for the token check, and strip spaces in 'Claimant  N'
    raw_norm = raw.replace("|", "1")

    if d.get("generic"):
        details.append({"oid": oid, "mode": "generic", "mixed_nums": mixed_nums, "has_null": has_null})
        continue

    grant = set(d.get("grant", set())); deny = set(d.get("deny", set())); ambig = set(d.get("ambiguous", set()))
    if grant & deny:
        problems.append(f"{oid}: grant&deny overlap {sorted(grant & deny)}")
    covered = grant | deny | ambig
    uncovered = [n for n in mixed_nums if n not in covered]
    if uncovered:
        problems.append(f"{oid}: mixed nums uncovered by DISPO -> will be ambiguous: {uncovered} (mixed={mixed_nums}, grant={sorted(grant)}, deny={sorted(deny)}, ambig={sorted(ambig)})")
    if has_null and not d.get("generic"):
        problems.append(f"{oid}: has a NULL claimant_number mixed row but DISPO is not 'generic'")

    # token presence check for high-confidence assignments
    token_missing = []
    grant_conf = d.get("grant_conf","high"); deny_conf = d.get("deny_conf","high")
    overrides = d.get("deny_conf_overrides", {})
    def token_present(n):
        return re.search(rf"Claimant\s*#?\s*{n}\b", raw_norm) is not None
    for n in grant:
        if n in mixed_nums and grant_conf == "high" and not token_present(n):
            token_missing.append(("grant", n))
    for n in deny:
        if n in mixed_nums and n not in overrides and deny_conf == "high" and not token_present(n):
            token_missing.append(("deny", n))
    if token_missing:
        problems.append(f"{oid}: high-conf assignment but 'Claimant N' token absent in raw_text: {token_missing}")

    details.append({"oid": oid, "mode": "parsed", "mixed_nums": mixed_nums,
                    "grant": sorted(grant), "deny": sorted(deny), "ambig": sorted(ambig)})

con.close()

json.dump({"problems": problems, "details": details},
          open(os.path.join(HERE, "_validate.json"), "w"), indent=1)
with open(os.path.join(HERE, "_validate_verdict.txt"), "w") as f:
    f.write(f"PROBLEMS={len(problems)}\n")
    for p in problems:
        f.write("  " + p + "\n")
    if not problems:
        f.write("ALL_CLEAN: every mixed claimant_number is covered by grant/deny/ambiguous, "
                "grant/deny disjoint, no null-num under non-generic, and every high-conf "
                "assignment's 'Claimant N' token is present in raw_text.\n")
print("PROBLEMS:", len(problems))
