"""CFTC whistleblower pipeline.

Modules:
  - discover: JSON-API discovery against whistleblower.gov.
  - download: SHA-256-dedup PDF downloader.
  - extract: PyMuPDF text + easyocr fallback (doc-level density gate).
  - parse:   structured field extraction (determination number, claimant
             count, award_pct + redaction flags, 165.9 factor citations,
             panel members, sanctions).
  - run:     end-to-end orchestrator (discover -> download -> extract -> parse -> DB).

See context/schema/cftc.md for the source-of-correctness doc.
"""
