"""FTC pipeline (enforcement-case control group + consumer-complaint baseline).

FTC has no whistleblower bounty program -- it appears in this corpus as the
"no-program control" case for cross-agency comparison.

Modules:
  - legal_library: scrape the FTC /legal-library/browse/cases-proceedings pages.
  - case_detail:   parse one case-detail HTML page using Drupal field selectors.
  - data_gov_csvs: download + normalize the 3 enforcement CSVs (data.gov).
  - dedupe:        merge HTML + CSV records by normalized matter_number.
  - sentinel:      Consumer Sentinel Network annual data books (consumer
                   fraud / ID theft baseline).
  - run:           end-to-end orchestrator (scrape -> merge -> wb.db).

See context/schema/ftc.md for the source-of-correctness doc.
"""
