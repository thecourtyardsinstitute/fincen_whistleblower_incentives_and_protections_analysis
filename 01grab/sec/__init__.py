"""SEC whistleblower pipeline.

Modules:
  - discover: scrape the SEC final-orders listing into a manifest of PDFs.
  - download: SHA-256-dedup PDF downloader.
  - extract: per-page PyMuPDF text + easyocr fallback for broken-CMap pages.
  - parse:   structured field extraction (claimant splitter, joint detection,
             outcome / award_pct / denial-category / 21F-6 factors).
  - run:     end-to-end orchestrator (discover -> extract -> parse -> JSONL or DB).

See context/schema/sec.md for the source-of-correctness doc.
"""
