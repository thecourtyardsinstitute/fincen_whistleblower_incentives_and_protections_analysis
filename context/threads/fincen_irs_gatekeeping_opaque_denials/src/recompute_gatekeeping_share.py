"""Recompute the IRS gatekeeping-share stats for thread fincen_irs_gatekeeping_opaque_denials.

Reads the (frozen, read-only) IRS legal-issue augmentation JSONL and prints the
exact counts used in 00_problem.md / 01_findings.md / data/stats.json.
Run from anywhere; uses an absolute path so the frozen source is unambiguous.
"""
import json
import collections

SRC = (
    r"."
    r"\context\threads\_augmentation\irs_legal_issue\extractions.jsonl"
)

rows = [json.loads(l) for l in open(SRC, encoding="utf-8")]
print("n =", len(rows))

cat = collections.Counter(r["legal_issue_category"] for r in rows)
print("\ncategory distribution:")
for k, v in cat.most_common():
    print(f"  {v:>3}  {k}")

clean = {"jurisdiction_determination", "timeliness_30day"}
three = clean | {"anonymity_sealing_6103"}
broad = three | {"scope_standard_of_review", "mandatory_vs_discretionary",
                 "summary_judgment_procedure", "collection_due_process"}
merits = {"collected_proceeds_threshold", "abuse_of_discretion_merits"}

def share(cats):
    n = sum(1 for r in rows if r["legal_issue_category"] in cats)
    return n, round(100 * n / len(rows), 1)

print("\ncuts:")
print("  clean (jurisdiction+timeliness):", share(clean))   # (16, 34.8)
print("  3-cat (+anonymity):", share(three))                 # (23, 50.0)
print("  broad 7-cat:", share(broad))                         # (33, 71.7)
print("  award-merits residue:", share(merits))               # (11, 23.9)

print("\noutcomes:", dict(collections.Counter(r.get("outcome_for_whistleblower") for r in rows)))

cites = [r["docket_number"] for r in rows if r.get("cites_6103")]
print("\ncites_6103 (n=%d):" % len(cites), cites)

anon = [r for r in rows if r["legal_issue_category"] == "anonymity_sealing_6103"]
print("anonymity cases citing 6103:", sum(1 for r in anon if r.get("cites_6103")), "of", len(anon))
