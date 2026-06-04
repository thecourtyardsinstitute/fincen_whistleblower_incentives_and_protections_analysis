"""IRS whistleblower pipeline.

IRC 6103 prohibits IRS from publishing individual award data. The only
public individual-level signal is Tax Court litigation (a biased sample of
disputed outcomes). Annual aggregate statistics are the primary quantitative
source.

Modules:
  - courtlistener: paginate the CL REST API + dedup by (docket, date).
  - twlf:          scrape twlfusa.com/ustaxcourtcases (static HTML).
  - tax_court_parse: parse opinion PDFs with cover-page-anchored regex.
  - annual_reports: download + parse Publication 5241 PDFs (no synthetic baseline).
  - run:           end-to-end orchestrator.

See context/schema/irs.md for the source-of-correctness doc.
"""
