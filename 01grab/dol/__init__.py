"""DOL pipeline -- OSHA whistleblower aggregate stats + OALJ ALJ/ARB decisions.

Modules:
  - aggregate_stats: BeautifulSoup-based parser for whistleblowers.gov FY pages.
  - oalj_discover: caselist crawl -> manifest of ALJ-decision PDFs.
  - oalj_download: polite, dedup-by-SHA256 downloader.
  - oalj_extract:  PyMuPDF text extraction (text-layer first; easyocr fallback).
  - oalj_parse:    structured-field extractor for ALJ/ARB decision text.
  - run:           end-to-end orchestrator.

Scope: 7 statutes (AMLA, SOX, CFPA, TFA, STAA, FRSA, ERA) ALJ + ARB layers.

See context/schema/dol.md for the source-of-correctness doc.
"""
