-- Federal Whistleblower Programs Comparative Database
-- Per DECISIONS.md §1.1: standalone per-agency tables, no envelope, no extension tables.
-- Each agency owns its production table(s); shared metadata stays inline per table.

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;


-- ============================================================
-- SEC: One row per claimant unit (joint = 1 row).
-- One claimant per row; an order PDF can produce N rows (e.g.
-- denial-orders-103125.pdf yields 6 Claimant N rows).
-- ============================================================
CREATE TABLE IF NOT EXISTS sec_claimants (
    claimant_id             INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Provenance (one row per PDF can produce N claimants; the PDF is identified
    -- by source_id which is the URL-decoded filename stem).
    source_id               TEXT NOT NULL,
    source_url              TEXT,
    pdf_url                 TEXT,
    pdf_path                TEXT,
    pdf_sha256              TEXT,
    document_date           TEXT,
    fiscal_year             INTEGER,
    doc_type                TEXT NOT NULL CHECK (doc_type IN (
                                'award_single', 'award_aggregate',
                                'denial_single', 'denial_aggregate',
                                'mixed', 'barring'
                            )),

    -- Claimant identity within the doc.
    claimant_label          TEXT NOT NULL,    -- 'Claimant', 'Claimant 1', 'Joint Claimants'
    claimant_number         INTEGER,           -- NULL for unnumbered / joint
    is_joint_unit           INTEGER DEFAULT 0,
    joint_member_count      INTEGER,

    -- Outcome + award fields.
    outcome                 TEXT CHECK (outcome IN ('awarded', 'denied', 'barred', 'partially_awarded')),
    award_pct_low           REAL,
    award_pct_high          REAL,
    award_pct_redacted      INTEGER DEFAULT 0,
    award_dollar            REAL,
    award_dollar_redacted   INTEGER DEFAULT 0,
    award_dollar_basis      TEXT,

    -- Denial detail.
    denial_category         TEXT,             -- no_nexus / untimely / frivolous_bar / ...
    denial_reason_text      TEXT,

    -- 21F-6 factor presence (boolean 0/1).
    factor_section_text     TEXT,
    factor_significance_present       INTEGER DEFAULT 0,
    factor_assistance_present         INTEGER DEFAULT 0,
    factor_law_enforcement_present    INTEGER DEFAULT 0,
    factor_internal_compliance_present INTEGER DEFAULT 0,
    factor_culpability_present        INTEGER DEFAULT 0,
    factor_delay_present              INTEGER DEFAULT 0,
    factor_interference_present       INTEGER DEFAULT 0,

    -- Extraction provenance.
    page_count              INTEGER,
    extraction_method       TEXT,             -- 'pymupdf' | 'pymupdf+easyocr'
    raw_section_start_char  INTEGER,
    raw_section_end_char    INTEGER,
    needs_review            INTEGER DEFAULT 0,
    review_notes            TEXT,

    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    UNIQUE(source_id, claimant_label)
);

CREATE INDEX IF NOT EXISTS idx_sec_claimants_fy ON sec_claimants(fiscal_year);
CREATE INDEX IF NOT EXISTS idx_sec_claimants_outcome ON sec_claimants(outcome);
CREATE INDEX IF NOT EXISTS idx_sec_claimants_source_id ON sec_claimants(source_id);


-- SEC order-level metadata (one row per PDF). Co-exists with sec_claimants
-- joined on source_id. We keep order-level fields here so claimant rows stay
-- claimant-shaped.
CREATE TABLE IF NOT EXISTS sec_orders (
    source_id               TEXT PRIMARY KEY,
    release_number          TEXT,
    file_number             TEXT,
    reference_number        TEXT,
    total_claimant_count_in_doc INTEGER,
    awarded_claimant_count  INTEGER,
    denied_claimant_count   INTEGER,
    joint_claimant_unit     INTEGER DEFAULT 0,
    aggregate_award_pct_low REAL,
    aggregate_award_pct_high REAL,
    aggregate_award_pct_redacted INTEGER DEFAULT 0,
    aggregate_award_dollar  REAL,
    aggregate_award_dollar_redacted INTEGER DEFAULT 0,
    total_sanctions_collected REAL,
    total_sanctions_redacted INTEGER DEFAULT 0,
    has_related_action      INTEGER DEFAULT 0,
    related_action_description TEXT,
    covered_action_count    INTEGER,
    redaction_count         INTEGER DEFAULT 0,
    needs_review            INTEGER DEFAULT 0,
    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);


-- ============================================================
-- CFTC: One row per PDF in cftc_orders, one row per claimant in
-- cftc_claimants. Mirrors the SEC sec_orders + sec_claimants split.
-- Class B (modern multi-claimant) and Class C 165.7(e)(2) aggregate PDFs
-- can produce N rows in cftc_claimants from one cftc_orders row.
-- ============================================================
CREATE TABLE IF NOT EXISTS cftc_orders (
    source_id                       TEXT PRIMARY KEY,
    source_url                      TEXT,
    pdf_url                         TEXT,
    pdf_path                        TEXT,
    pdf_sha256                      TEXT,
    order_date                      TEXT,
    fiscal_year                     INTEGER,
    doc_type                        TEXT CHECK (doc_type IN (
                                        'award_determination', 'denial_determination', 'mixed_determination'
                                    )),

    determination_number            TEXT,
    results_from_json               TEXT CHECK (results_from_json IN (
                                        'Granted', 'Denied', 'Granted; Denied'
                                    )),
    total_claimant_count_in_doc     INTEGER,

    sanctions_collected             REAL,
    sanctions_redacted              INTEGER DEFAULT 0,
    covered_action_reference        TEXT,
    panel_members_csv               TEXT,

    raw_text                        TEXT,
    page_count                      INTEGER,
    extraction_method               TEXT,
    redaction_count                 INTEGER DEFAULT 0,

    needs_review                    INTEGER DEFAULT 0,
    review_notes                    TEXT,
    ingested_at                     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at                      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_cftc_orders_fy ON cftc_orders(fiscal_year);
CREATE INDEX IF NOT EXISTS idx_cftc_orders_results ON cftc_orders(results_from_json);


CREATE TABLE IF NOT EXISTS cftc_claimants (
    claimant_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    order_source_id         TEXT NOT NULL REFERENCES cftc_orders(source_id),

    claimant_label          TEXT NOT NULL,   -- 'Claimant', 'Claimant 1', 'Applicant 2', etc.
    claimant_number         INTEGER,         -- NULL for unnumbered single-claimant rows

    outcome                 TEXT CHECK (outcome IN ('awarded', 'denied', 'mixed')),

    award_pct_low           REAL,
    award_pct_high          REAL,
    award_pct_redacted      INTEGER DEFAULT 0,
    award_dollar            REAL,
    award_dollar_redacted   INTEGER DEFAULT 0,

    denial_reason           TEXT,

    -- 17 CFR 165.9 factor citations: 'cited' when the corresponding
    -- subsection is present in the claimant's section text, else NULL.
    factor_significance     TEXT,
    factor_assistance       TEXT,
    factor_law_enforcement  TEXT,
    factor_culpability      TEXT,

    raw_section_start_char  INTEGER,
    raw_section_end_char    INTEGER,

    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    UNIQUE(order_source_id, claimant_label)
);

CREATE INDEX IF NOT EXISTS idx_cftc_claimants_order ON cftc_claimants(order_source_id);
CREATE INDEX IF NOT EXISTS idx_cftc_claimants_outcome ON cftc_claimants(outcome);


-- ============================================================
-- IRS: U.S. Tax Court opinions discovered via CourtListener + TWLF.
-- One row per opinion. CL-discovered and TWLF-discovered rows coexist
-- in the same table, differentiated by discovery_source. Cases that
-- appear in both sources merge into a single row carrying both the
-- regex-derived `outcome` and the attorney-written `twlf_holding`.
-- IRC §6103 redacts identifying bounty data in the published opinions;
-- the schema captures the litigation-outcome shape rather than the
-- (always-redacted) award/proceeds dollars.
-- ============================================================
CREATE TABLE IF NOT EXISTS irs_opinions (
    source_id               TEXT PRIMARY KEY,
    source_url              TEXT,
    pdf_url                 TEXT,
    pdf_path                TEXT,
    pdf_sha256              TEXT,
    document_date           TEXT,
    fiscal_year             INTEGER,

    docket_number           TEXT,
    docket_suffix           TEXT,
    is_multi_docket         INTEGER DEFAULT 0,
    secondary_docket        TEXT,
    petitioner_name         TEXT,

    -- outcome is sourced from the hand-verified augmentation
    -- (context/threads/_augmentation/irs_legal_issue) per the 2026-05-29 audit:
    -- the regex-derived values were 24/46 NULL + several wrong. 'procedural_win'
    -- (jurisdiction/anonymity/discovery ruling FOR the WB, no $ awarded) and
    -- 'mixed' (partial win) were added to represent the real dispositions §6103
    -- leaves visible.
    outcome                 TEXT CHECK (outcome IN (
                                'award_sustained', 'award_modified', 'award_denied',
                                'dismissed', 'settled', 'remanded',
                                'procedural_win', 'mixed'
                            )),
    award_pct_low           REAL,
    award_pct_high          REAL,
    award_dollar            REAL,

    irc_section             TEXT,

    judge_name              TEXT,
    opinion_type            TEXT CHECK (opinion_type IN (
                                'memorandum', 'summary', 'full', 'order'
                            )),

    is_whistleblower        INTEGER DEFAULT 1,
    discovery_source        TEXT CHECK (discovery_source IN (
                                'courtlistener', 'twlf', 'courtlistener+twlf'
                            )),
    twlf_holding            TEXT,
    twlf_citation           TEXT,
    cl_cluster_id           INTEGER,
    cl_docket_id            INTEGER,

    page_count              INTEGER,
    redaction_count         INTEGER DEFAULT 0,
    needs_review            INTEGER DEFAULT 0,
    review_notes            TEXT,

    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_irs_opinions_outcome ON irs_opinions(outcome);
CREATE INDEX IF NOT EXISTS idx_irs_opinions_is_wb ON irs_opinions(is_whistleblower);
CREATE INDEX IF NOT EXISTS idx_irs_opinions_discovery ON irs_opinions(discovery_source);


-- ============================================================
-- IRS Whistleblower Office Annual Reports — Publication 5241.
-- Per-FY aggregates from authoritative PDFs only.
-- No synthetic / hand-coded baseline values: FYs without a parseable PDF
-- simply stay missing (honest data > silent substitution).
-- ============================================================
CREATE TABLE IF NOT EXISTS irs_annual_stats (
    stat_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year             INTEGER NOT NULL,
    source_document         TEXT NOT NULL,    -- e.g. 'IRS Publication 5241 FY2024'
    source_url              TEXT,

    -- 7623(a) discretionary
    awards_a_count          INTEGER,
    awards_a_dollars        REAL,
    proceeds_a              REAL,
    -- 7623(b) mandatory
    awards_b_count          INTEGER,
    awards_b_dollars        REAL,
    proceeds_b              REAL,
    -- Combined
    total_awards_paid_count INTEGER,
    total_awards_paid_dollars REAL,
    total_proceeds          REAL,
    awards_pct_total        REAL,
    -- Reach (when reported)
    total_claims_received   INTEGER,

    extra_json              TEXT,
    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),

    UNIQUE(fiscal_year, source_document)
);

CREATE INDEX IF NOT EXISTS idx_irs_annual_stats_fy ON irs_annual_stats(fiscal_year);


-- ============================================================
-- FTC: Enforcement cases (control group — no whistleblower program).
-- Merged from /legal-library HTML scrape and data.gov enforcement CSVs.
-- ============================================================
CREATE TABLE IF NOT EXISTS ftc_cases (
    case_id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    source                  TEXT NOT NULL,    -- 'html' | 'csv_merger' | 'csv_nonmerger' | 'csv_civil_penalty' | 'html+csv_*'
    source_url              TEXT NOT NULL UNIQUE,
    slug                    TEXT,
    matter_number           TEXT,
    matter_number_raw       TEXT,
    docket_number           TEXT,
    case_name               TEXT,
    defendants_long_title   TEXT,
    case_status             TEXT,             -- 'Pending' | 'Closed'
    enforcement_type        TEXT,
    federal_court           TEXT,
    bureau                  TEXT,             -- 'Bureau of Competition' | 'Bureau of Consumer Protection' | 'Both' | 'Unknown'
    case_type               TEXT,             -- 'competition' | 'consumer_protection' | 'privacy' | 'merger' | 'civil_penalty' | 'unknown'
    filing_date             TEXT,
    filing_date_source      TEXT,
    fiscal_year             INTEGER,
    industry                TEXT,
    tags_json               TEXT,
    press_release_url       TEXT,
    press_release_title     TEXT,
    n_documents             INTEGER DEFAULT 0,
    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_ftc_cases_fy ON ftc_cases(fiscal_year);
CREATE INDEX IF NOT EXISTS idx_ftc_cases_bureau ON ftc_cases(bureau);
CREATE INDEX IF NOT EXISTS idx_ftc_cases_matter ON ftc_cases(matter_number);


CREATE TABLE IF NOT EXISTS ftc_case_documents (
    document_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id                 INTEGER NOT NULL REFERENCES ftc_cases(case_id),
    document_label          TEXT NOT NULL,
    pdf_url                 TEXT NOT NULL,
    pdf_size_bytes          INTEGER,
    pdf_path                TEXT,
    pdf_sha256              TEXT,
    UNIQUE(case_id, pdf_url)
);

CREATE INDEX IF NOT EXISTS idx_ftc_case_documents_case ON ftc_case_documents(case_id);


-- FTC Consumer Sentinel Network (consumer-reported fraud / ID theft) —
-- the "no-incentive" control case for consumer reporting volumes.
CREATE TABLE IF NOT EXISTS ftc_sentinel_annual (
    sentinel_annual_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    calendar_year           INTEGER NOT NULL UNIQUE,
    pdf_url                 TEXT,
    csv_zip_url             TEXT,
    file_format             TEXT NOT NULL,

    total_reports           INTEGER,
    fraud_reports           INTEGER,
    identity_theft_reports  INTEGER,
    other_reports           INTEGER,

    fraud_reports_with_loss INTEGER,
    pct_fraud_reports_with_loss REAL,
    total_fraud_loss_dollars REAL,
    median_fraud_loss_dollars REAL,

    n_categories            INTEGER,
    n_states                INTEGER,
    n_age_buckets           INTEGER,
    n_payment_methods       INTEGER,
    n_contact_methods       INTEGER,
    n_metro_areas           INTEGER,

    categories_json         TEXT,
    by_age_json             TEXT,
    by_payment_method_json  TEXT,
    by_contact_method_json  TEXT,
    by_military_json        TEXT,
    top_metropolitan_areas_json TEXT,

    extracted_files_json    TEXT,
    extraction_notes_json   TEXT,
    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_ftc_sentinel_annual_year ON ftc_sentinel_annual(calendar_year);


CREATE TABLE IF NOT EXISTS ftc_sentinel_state_year (
    state_year_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    calendar_year           INTEGER NOT NULL,
    state                   TEXT NOT NULL,

    fraud_reports           INTEGER,
    fraud_reports_with_loss_pct REAL,
    fraud_total_loss_dollars REAL,
    fraud_median_loss_dollars REAL,
    fraud_reports_per_100k  REAL,
    fraud_rank              INTEGER,

    identity_theft_reports  INTEGER,
    identity_theft_per_100k REAL,
    identity_theft_rank     INTEGER,

    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(calendar_year, state)
);

CREATE INDEX IF NOT EXISTS idx_ftc_sentinel_state_year_yr ON ftc_sentinel_state_year(calendar_year);
CREATE INDEX IF NOT EXISTS idx_ftc_sentinel_state_year_st ON ftc_sentinel_state_year(state);


-- ============================================================
-- DOL: Anti-retaliation ALJ/ARB decisions across 7 statutes
-- (AMLA, SOX, CFPA, TFA, STAA, FRSA, ERA).
-- ============================================================
CREATE TABLE IF NOT EXISTS oalj_decisions (
    decision_id             INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf_url                 TEXT NOT NULL UNIQUE,
    pdf_path                TEXT,
    statute                 TEXT NOT NULL CHECK (statute IN (
                                'AMLA', 'SOX', 'CFPA', 'TFA',
                                'STAA', 'FRSA', 'ERA'
                            )),
    decision_tribunal       TEXT NOT NULL CHECK (decision_tribunal IN (
                                'ALJ', 'ARB', 'FEDERAL_COURT'
                            )),
    case_number             TEXT,
    osha_case_number        TEXT,
    appealed_from_case_number TEXT,
    complainant             TEXT,
    respondent              TEXT,
    judge_name              TEXT,
    arb_panel_csv           TEXT,
    decision_date_iso       TEXT,
    decision_date_raw       TEXT,
    -- Provenance of decision_date_iso / fiscal_year: 'decision_body' (in-PDF),
    -- 'caselist_paren' / 'filename_token' / 'caselist_date_field' (recovered),
    -- or NULL when no date was found in any source.
    date_source             TEXT,
    fiscal_year             INTEGER,
    decision_type           TEXT,
    outcome                 TEXT CHECK (outcome IN (
                                'settled', 'withdrawn', 'dismissed',
                                'summary_decision_for_respondent',
                                -- respondent's MSD DENIED (case proceeds; NOT a
                                -- respondent win) / granted-in-part split:
                                'summary_decision_denied',
                                'summary_decision_partial',
                                'decision_and_order', 'remanded',
                                'affirmed', 'reversed', 'vacated',
                                'unknown'
                            )),
    statutes_cited_json     TEXT,
    remedies_json           TEXT,
    arb_review_signal       INTEGER DEFAULT 0,

    page_count              INTEGER,
    char_count              INTEGER,
    extraction_method       TEXT,
    redaction_count         INTEGER DEFAULT 0,
    raw_text_preview        TEXT,

    -- Caselist provenance (the OALJ caselist HTML page is metadata-rich;
    -- we keep its values for cross-check against PDF body).
    source_caselist_url     TEXT,
    docket_caselist         TEXT,
    party_caption_caselist  TEXT,
    decision_type_caselist  TEXT,
    judge_caselist          TEXT,
    -- Renamed from alj_filing_date_caselist: this is the ALJ DECISION-ISSUANCE
    -- date shown on the caselist (the "(ALJ Mon DD, YYYY)" parenthetical), NOT
    -- a complaint-filing date (it equals decision_date_iso in ~97% of rows). No
    -- complaint-filing date exists in the corpus, so complaint-to-decision
    -- latency is NOT derivable. For ARB caselist rows this upstream field
    -- carries the appealed-from ALJ docket, not a date.
    caselist_decision_date  TEXT,

    needs_review            INTEGER DEFAULT 0,
    review_notes            TEXT,
    ingested_at             TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_oalj_decisions_statute ON oalj_decisions(statute);
CREATE INDEX IF NOT EXISTS idx_oalj_decisions_tribunal ON oalj_decisions(decision_tribunal);
CREATE INDEX IF NOT EXISTS idx_oalj_decisions_fy ON oalj_decisions(fiscal_year);
CREATE INDEX IF NOT EXISTS idx_oalj_decisions_outcome ON oalj_decisions(outcome);


-- DOL OSHA aggregate complaint stats from whistleblowers.gov.
CREATE TABLE IF NOT EXISTS osha_complaint_outcomes (
    outcome_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year             INTEGER NOT NULL,
    statute                 TEXT NOT NULL,
    merit_findings          INTEGER DEFAULT 0,
    settled_osha            INTEGER DEFAULT 0,
    settled_other           INTEGER DEFAULT 0,
    dismissed               INTEGER DEFAULT 0,
    kick_out                INTEGER DEFAULT 0,
    withdrawn               INTEGER DEFAULT 0,
    total_determinations    INTEGER DEFAULT 0,
    cases_received          INTEGER,
    cases_completed         INTEGER,
    source_url              TEXT,
    UNIQUE(fiscal_year, statute)
);

CREATE INDEX IF NOT EXISTS idx_osha_fy ON osha_complaint_outcomes(fiscal_year);
CREATE INDEX IF NOT EXISTS idx_osha_statute ON osha_complaint_outcomes(statute);


-- ============================================================
-- CFTC redactions: per-marker observations (text-pattern based).
-- ============================================================
CREATE TABLE IF NOT EXISTS redactions (
    redaction_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    agency                  TEXT NOT NULL CHECK (agency IN ('SEC', 'CFTC', 'IRS', 'FTC', 'DOL')),
    source_id               TEXT NOT NULL,
    page_number             INTEGER,
    redaction_type          TEXT CHECK (redaction_type IN (
                                'text_placeholder', 'black_bar', 'unicode_block',
                                'white_space_anomaly', 'omitted_field'
                            )),
    inferred_field          TEXT,
    bbox_x0                 REAL,
    bbox_y0                 REAL,
    bbox_x1                 REAL,
    bbox_y1                 REAL,
    surrounding_text        TEXT,
    raw_pattern             TEXT
);

CREATE INDEX IF NOT EXISTS idx_redactions_source ON redactions(agency, source_id);
CREATE INDEX IF NOT EXISTS idx_redactions_field ON redactions(inferred_field);
CREATE INDEX IF NOT EXISTS idx_redactions_type ON redactions(redaction_type);


-- ============================================================
-- Pipeline run tracking (idempotency + observability).
-- ============================================================
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    agency                  TEXT NOT NULL,
    stage                   TEXT NOT NULL CHECK (stage IN (
                                'discover', 'download', 'extract', 'parse', 'validate'
                            )),
    started_at              TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    finished_at             TEXT,
    status                  TEXT CHECK (status IN ('running', 'completed', 'failed', 'partial')),
    documents_processed     INTEGER DEFAULT 0,
    documents_skipped       INTEGER DEFAULT 0,
    documents_failed        INTEGER DEFAULT 0,
    error_log               TEXT,
    git_sha                 TEXT
);


-- ============================================================
-- VIEWS: Cross-agency analytical surfaces.
-- ============================================================

-- All claimant-level outcomes (SEC + CFTC + IRS) in one stream, normalised.
-- SEC and CFTC contribute one row per claimant (joining order metadata back
-- through *_orders by source_id). IRS contributes one row per opinion,
-- which is the natural per-litigant grain since Tax Court opinions adjudicate
-- a single whistleblower's award petition.
CREATE VIEW IF NOT EXISTS v_claimant_outcomes AS
SELECT
    'SEC' AS agency,
    sc.source_id,
    sc.document_date,
    sc.fiscal_year,
    sc.claimant_label,
    sc.outcome,
    sc.award_pct_low,
    sc.award_pct_high,
    sc.award_pct_redacted,
    sc.award_dollar,
    sc.award_dollar_redacted
FROM sec_claimants sc
UNION ALL
SELECT
    'CFTC' AS agency,
    co.source_id,
    co.order_date AS document_date,
    co.fiscal_year,
    cc.claimant_label,
    cc.outcome,
    cc.award_pct_low,
    cc.award_pct_high,
    cc.award_pct_redacted,
    cc.award_dollar,
    cc.award_dollar_redacted
FROM cftc_claimants cc
JOIN cftc_orders co ON co.source_id = cc.order_source_id
UNION ALL
SELECT
    'IRS' AS agency,
    source_id,
    document_date,
    fiscal_year,
    docket_number AS claimant_label,
    outcome,
    award_pct_low,
    award_pct_high,
    0 AS award_pct_redacted,
    award_dollar,
    0 AS award_dollar_redacted
FROM irs_opinions
WHERE is_whistleblower = 1;


-- ============================================================
-- SEC OWB annual-report aggregate layer (added 2026-05-29 per the
-- first-principles audit's #1 data gap). Magnitude/scale figures the
-- case-order corpus structurally CANNOT hold — tip volumes, FY + cumulative
-- award totals, Rule 21F-17 enforcement counts — sourced verbatim from the
-- SEC OWB "Annual Report to Congress" per FY (10 rows, FY2016-FY2025).
-- Mirrors irs_annual_stats. No value computed/inferred (floors/approx flagged
-- in extra_json; figures the report doesn't state stay NULL). Built+verified
-- via the sec_annual_stats_build workflow (migration artifacts in git history);
-- cumulative series verified monotonic, ends $2.2B / 444 awardees @ FY2024.
-- ============================================================
CREATE TABLE IF NOT EXISTS sec_annual_stats (
    stat_id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    fiscal_year                 INTEGER NOT NULL,
    source_document             TEXT NOT NULL,
    source_url                  TEXT,
    tips_received               INTEGER,
    awards_count_fy             INTEGER,
    awards_dollars_fy           REAL,
    cumulative_award_dollars    REAL,
    cumulative_individual_awardees INTEGER,
    rule_21f17_actions_fy       INTEGER,
    rule_21f17_actions_cumulative INTEGER,
    total_sanctions_assoc_fy    REAL,
    evidence                    TEXT,
    notes                       TEXT,
    extra_json                  TEXT,
    ingested_at                 TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    UNIQUE(fiscal_year, source_document)
);

CREATE INDEX IF NOT EXISTS idx_sec_annual_stats_fy ON sec_annual_stats(fiscal_year);
