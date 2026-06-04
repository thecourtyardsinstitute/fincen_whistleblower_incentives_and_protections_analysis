# IRS legal-issue / holding-category augmentation (TASK #29b)

Per-opinion legal-issue categorization + holding summary + §6103 signal for the
**46 whistleblower opinions** in `main.irs_opinions` (45 U.S. Tax Court + 1 Court of
Federal Claims, DaCosta). This is the "§6103-proof signal": §6103 bars per-case award
$ and claimant identity, so the **legal issue / holding** is the rich, extractable
dimension of the IRS whistleblower caselaw.

Self-contained augmentation per repo rule: nothing here modifies the frozen main
schema (`02build/wb.db`). The loader writes a separate table `irs_legal_issue` in a
thread-local SQLite DB keyed 1:1 on `source_id` (joins to `main.irs_opinions.source_id`).

## Files (deliverables)

| file | what |
|---|---|
| `extractions.jsonl` | 46 records, one per opinion (canonical) |
| `extractions.csv`   | same, CSV |
| `load.py`           | loader — **written, not run**; loads JSONL → `irs_legal_issue.db` table `irs_legal_issue`; verifies count + 1:1 coverage vs `main.irs_opinions` |
| `README.md`         | this file |

Pipeline / provenance scripts (reproducible): `_rows.py`, `_extract_text.py`,
`_verbatim_anchors.py` (`_verbatim_anchors.json`), `_holding_for_untagged.py`,
`build_extractions.py`, `_quote_gate.py`, `_counts.py`. Intermediate data: `_rows.json`,
`_pdftext_index.json`, `_pdftext/` (44 extracted opinion texts), `_quote_gate.json`,
`_counts.json`.

## Schema (per record)

Required (task spec): `source_id`, `docket_number`, `legal_issue_category`,
`holding_summary`, `cites_6103` (bool), `outcome_for_whistleblower`, `evidence_quote`.
Provenance added: `petitioner_name`, `document_date`, `fiscal_year`, `opinion_type`,
`twlf_citation`, `page_count`, `n_6103_hits`, `quote_source`, `needs_review`, `review_note`.

### `legal_issue_category` — controlled vocabulary, distribution across all 46

| category | n | meaning |
|---|---:|---|
| `jurisdiction_determination` | 11 | is the IRS letter a reviewable "determination"; rejection vs denial; premature/no-determination; Tax Court vs CoFC; OVDI ≠ "action"; survivability after death; voluntary dismissal |
| `collected_proceeds_threshold` | 8 | what counts as "collected proceeds" / the $2M (b)(5)(B) & $200k (b)(5)(A) thresholds (incl. FBAR/Title 31, criminal fines & forfeitures, reported-paid tax, per-taxpayer) |
| `anonymity_sealing_6103` | 7 | motion to proceed anonymously / seal the record; confidential-informant identity protection |
| `timeliness_30day` | 5 | the 30-day sec. 7623(b)(4) filing clock — when it starts, mailing proof, actual-notice rule |
| `scope_standard_of_review` | 5 | administrative-record rule / abuse-of-discretion / record supplementation / discovery scope |
| `abuse_of_discretion_merits` | 3 | merits review of the WBO denial/award for abuse of discretion |
| `mandatory_vs_discretionary` | 2 | scope of relief: court cannot order the IRS to act/reopen/examine |
| `summary_judgment_procedure` | 2 | Rule 121 SJ procedure / genuine issues of material fact / vacatur |
| `collection_due_process` | 1 | CDP (secs. 6320/6330) case where the WB claim was raised collaterally |
| `section_6103_disclosure` | 1 | §6103 governs disclosure of return info IN the WB case (972-17W: in-camera (h)(4) authority) |
| `bankruptcy_stay` | 1 | 11 U.S.C. 362(a)(8) automatic stay does not stay a WB's own petition |
| **total** | **46** | |

### `outcome_for_whistleblower` (across all 46)

`denied` 20 · `procedural_win` 21 · `mixed` 4 · `remanded` 1.
A `procedural_win` is a jurisdiction/discovery/anonymity ruling FOR the whistleblower
that does not itself award money; `mixed` = partial win / win on a sub-issue. Most
`procedural_win`s are anonymity/jurisdiction/discovery rulings — only a handful of the
46 opinions reach an actual award amount, consistent with §6103 barring per-case $.

## §6103 finding (the headline signal)

**10 of 46 opinions cite §6103** (deterministic — the opinion text literally contains
"6103"; `cites_6103` is set from a regex scan of the extracted text, and the 10 IDs
exactly match `n_6103_hits > 0`):

`14106-10W, 22231-12W, 10683-13W, 11099-13W, 21276-13W, 2181-15W, 17985-19W, 972-17W, 7208-17W, 8391-18W`

§6103 shows up in two distinct, comment-relevant ways:
1. **It limits what the IRS tells whistleblowers.** Myers (2181-15W) quotes the WBO
   denial letter: *"we cannot share our analysis with you because of the taxpayer
   privacy provisions of section 6103."* → §6103 is the mechanism behind the opaque,
   un-reasoned denial letters that then drive the jurisdiction/timeliness litigation.
2. **It frames the privacy/disclosure machinery of the case itself** — anonymity &
   sealing (14106-10W cites §6103(d)(1),(h)(4),(i)(6) to protect informant identity),
   §6103-stamped protective orders over third-party return information in discovery
   (10683-13W, 11099-13W), and §6103(h)(4)(A) as the authority that *lets* the IRS put
   the unredacted record before the Court in camera (972-17W, 159 T.C. No. 1).

Only 972-17W and 2181-15W are *core* §6103 holdings; the other 8 cite §6103 in
anonymity/discovery/boilerplate context (a `cites_6103_centrality` refinement is noted
as a possible follow-up).

The two metadata-only rows (Cooper I `24178-09W`, Comparini `6674-13W`) and the scanned
Kasper II (`6748-13W@2015-10-08`) have no usable text layer; `cites_6103` is set False
(conservative) and `needs_review=1`. All three are pure jurisdiction/SJ-procedure cases
with no §6103 issue, so this almost certainly does not undercount — but it is flagged
rather than guessed.

## Provenance / anti-hallucination

- `evidence_quote` is a **verbatim slice of the opinion** for the 41 text-layer rows
  (`quote_source='opinion_text'`); the gate `_quote_gate.py` confirms **41/41 PASS, 0 FAIL**
  (every quote literally present in the extracted text after whitespace / curly-quote /
  hyphen-linebreak / page-marker / section-symbol normalization).
- 5 rows use `quote_source='twlf_curated'` — the 2 no-text rows (Cooper I, Comparini),
  the scanned Kasper II, and 2 memos (Friedland II 8816-11W, Anonymous 1&2 12472-11W)
  where the curated TWLF holding is the cited text. All flagged in `review_note`.
- `holding_summary` is a faithful paraphrase of the court's holding; it never invents a
  number or a holding the opinion does not state.
- `needs_review = 1` for exactly the 3 limited-text rows
  (`24178-09W`, `6674-13W`, `6748-13W@2015-10-08`).

## PDF validations (2 opinions opened end-to-end and checked by hand)

1. **Pulcine 3880-16W** (T.C. Memo. 2020-29, full 8-page PDF read): collected-proceeds/
   threshold denial — *"Because there was no collection of proceeds resulting from
   respondent's administrative or judicial action, petitioner does not meet the threshold
   requirements under section 7623(b)."* No §6103 (correctly excluded by the scan).
   Validated: category `collected_proceeds_threshold`, outcome `denied`, cites_6103 False.
2. **Whistleblower 14106-10W** (137 T.C. 183, first 12 of 27 pp read): dual holding —
   threshold-failure SJ for the IRS AND the landmark anonymity ruling, *"the potential
   harm from disclosing P's identity as a confidential informant outweighs the public
   interest in knowing P's identity ... P's request for anonymity will be granted,"*
   citing §6103(d)(1),(h)(4),(i)(6). Validated: category `anonymity_sealing_6103`,
   cites_6103 True (scan found 2 hits).

## Reproduce

```
python _rows.py            # dump 46 rows from main.irs_opinions -> _rows.json
python _extract_text.py    # PyMuPDF text-layer extract + deterministic "6103" scan -> _pdftext/, _pdftext_index.json
python _verbatim_anchors.py ; python _holding_for_untagged.py   # pull verbatim holding/disposition sentences
python build_extractions.py   # assemble extractions.jsonl + .csv
python _quote_gate.py      # anti-hallucination gate (must be PASS 41 FAIL 0)
python _counts.py          # authoritative distributions -> _counts.json
# then, to load (NOT part of the build):
python load.py
```

## Coverage / known limitations

- 46/46 opinions categorized (100%). 44/46 have PDFs on disk; 43/46 have a usable text
  layer (1 scanned: Kasper II). The 2 PDF-less rows are CourtListener metadata-only.
- The big-picture signal for the FinCEN comment: **16 of 46 opinions** are
  `jurisdiction_determination` (11) + `timeliness_30day` (5) — IRS whistleblowers spend
  much of their court time fighting over whether the denial letter is even reviewable and
  whether they filed within the 30-day window. Add the 7 `anonymity_sealing_6103` cases
  and **23 of 46** opinions are about *gatekeeping / privacy mechanics* rather than the
  merits of the award. Combined with the §6103-driven opacity of the denial letters
  (2181-15W), this is direct evidence that a short, hard appeal window + un-reasoned
  determinations + a privacy regime that forces anonymity litigation is a program-design
  pattern worth flagging against the NPRM.
