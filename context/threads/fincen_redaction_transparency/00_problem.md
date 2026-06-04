# Thread: FinCEN's confidentiality rule (§1010.930(f)) risks systematic over-redaction that hides award rationale, not just tipster identity

> Comment thread for FinCEN NPRM "Whistleblower Incentives and Protections" (91 FR 16328; deadline 2026-06-01).
> Topic: redaction / censorship risk. Comment drafted in `02_redaction_comment_FILING.md` (+ PDF). The DB figures (award_pct_redacted 246/338 = 72.8% awards vs 0.75% denials; award_dollar_redacted 3/338; redactions table inferred_field 100% NULL) and the Peirce/Uyeda anchor are verified against primary sources (sec.gov, Sept 19 2024 statement; $122M/4 claimants; "could not reasonably be expected to reveal … identity"; reasoning "immunized from … scrutiny"). Rule text verified vs live FR; Peirce/Uyeda + $122M/4-claimant verified vs sec.gov. The Commissioners' statement directly evidences that *award calculation + legal reasoning* (not identity) is what's redacted. Statutory confidentiality hook: **5323(g)(4)**.
> Anchor all NPRM claims to `context/src/nprm_section_index.md` + the live Federal Register text.

## Problem (NPRM design) — rule text pinned against the section index; verbatim OCR in `data/nprm_rule_text_ocr.txt`

**The argument is the PERMITS framing — "the transparency floor is too low / discretionary," NOT "the rule requires/mandates redaction" and NOT "there is no floor."** Two provisions are load-bearing:

- **§1010.930(f)(2) — Confidentiality (PDF p.101 text; VERBATIM via OCR, `data/nprm_rule_text_ocr.txt`):** *"FinCEN **shall not disclose any information, including information provided by a whistleblower to FinCEN, that could reasonably be expected to reveal the identity of a whistleblower**; except:"* (A) disclosure to a defendant/respondent required in a public proceeding; (B) when necessary to accomplish a covered statute's purposes; (C)/(D) [Privacy Act / WB consent — per index]. → **The mandate is scoped to IDENTITY-revealing information only** (the trigger is the "could reasonably be expected to reveal the identity" standard). It does not mandate — or mention — redacting award rationale, percentages, or dollar terms. A "requires/statutory-violation" framing has **no textual hook**. *Mechanism hook:* because the trigger reaches **"any information … that could reasonably be expected to reveal the identity,"** in a small claimant pool the award **%/$** itself plausibly meets that standard (one can back out the awardee) → (f)(2) gives a colorable basis to withhold the **rate** under the identity banner. That is the literal lever behind the 72.8% SEC rate-redaction.
- **§1010.930(e)(4)(iii) — Publication of award determinations (PDF p.100 text; VERBATIM via OCR):** *"FinCEN **will periodically publish** its final determinations of awards, related press releases, and **other summaries** **in a manner consistent with the confidentiality requirements of paragraph (f) of this section**."* → The **only affirmative publication duty** in the rule, and it is weak on three axes: **discretionary cadence** ("periodically"), **content-thin** (publishes "summaries," with NO duty to publish the award %, the $ terms, or a reasoned basis), and **expressly (f)-subordinated** ("consistent with the confidentiality requirements of paragraph (f)"). The floor is subordinated to confidentiality in the rule's own words.

> *OCR note:* text above is OCR'd from the image-based local PDF; substantive legal wording is clean and matches standard Dodd-Frank confidentiality phrasing, and is confirmable against the live FR full-text.

- **The defect = the gap between them.** (f)(2) protects identity narrowly; (e)(4)(iii) is the only floor and it is discretionary + self-limiting. The rule therefore **permits** FinCEN to publish little and to **invoke identity-confidentiality to withhold the rate/rationale**. The mechanism that makes this bite: in a small claimant pool the award *percentage/dollar* is itself arguably "identity-revealing" (one can back out the awardee), so (f)(2) can be read to **authorize** redacting the rate under the identity banner — exactly the 72.8% SEC / 2.7× CFTC pattern in the data below (revealed practice = predicted consequence of the design).

- **RFC posture:** confidentiality is **NOT a separately enumerated §IV RFC** (there is no numbered confidentiality RFC in the section index). Raise under the §IV catch-all (#11 "is the organization clear enough … without expert advice") + the general invitation. **Do not cite a numbered confidentiality RFC.**

- **External anchor:** Two **sitting SEC Commissioners**, **Peirce & Uyeda**, *"Nothing to See; Nothing to Say: Statement on Recent Whistleblower Awards"* (SEC, **Sept. 19, 2024**), make this thread's argument about the program FinCEN copies — see `data/peirce_uyeda_statement.md`. They (1) objected that the SEC redacts award orders beyond what identity-confidentiality requires, because the redacted info **"could not reasonably be expected to reveal the whistleblowers' identity"** (the *identical* standard FinCEN imports into (f)(2)); (2) noted the Commission's **rules/releases are SILENT on the disclosure standard** (= the missing-floor point, from Commissioners); (3) warned over-redaction leaves awards **"insulated from scrutiny."** Re ~$122M/4 claimants.

## Why it harms (mechanism)
- **Who/what objective:** program legitimacy + the deterrence value of a *visible* bounty schedule. A bounty program's incentive effect depends on prospective tipsters believing awards are real and rule-bound; if the **award percentage is invisible in the published record**, the program cannot demonstrate that, and cannot be externally audited for disparate treatment.
- **Causal line:** identity-confidentiality (legitimate) is used to justify redacting **award %, dollar terms, and the determination's reasoning** (beyond what identity protection requires) → the public/Congress/courts cannot see whether award rates are consistent → controversial or large awards can be obscured behind the same black box as tipster identity.

## What the DATA shows (descriptive; FROZEN wb.db, read-only) — REAL SIGNAL, confounds mapped
Script: `src/redaction_outcome.py` → `data/redaction_outcome_stats.json`. (Run: `python context/threads/fincen_redaction_transparency/src/redaction_outcome.py`.)

**Finding 1 — SEC redacts the award PERCENTAGE in ~3 of 4 awards.**
- `award_pct_redacted` is set on **246/338 = 72.8%** of SEC *awards* vs **6/798 = 0.75%** of denials.
- Honest read: the denial number is ~0 *mechanically* (a denial has no % to redact), so the real statistic is **"the public cannot see the award rate in 72.8% of SEC awards."** That is the Peirce/Uyeda critique, quantified on our corpus. (`award_dollar_redacted` is rare — 3/338 — so it's the **rate**, not the dollar total, that's hidden.)

**Finding 2 — CFTC redacts ~2.7× more heavily when it PAYS, even after normalizing for length.**
- CFTC orders that award ≥1 claimant (n=53) vs deny-only orders (n=95):
  - median redactions/**page**: **5.50 vs 2.00 (2.75×)**
  - median redactions/1k-char: **3.70 vs 1.36 (2.7×)**
  - median pages: 4 vs 3 — length barely differs, so the gap is NOT just "awards are longer."
- Descriptive correlation: **award decisions are systematically more redacted per unit text than denials.** Consistent with the hypothesis that redaction severity tracks award/controversy.

**Finding 2b — the gap SURVIVES controls (negative-binomial).** Model: `redactions ~ has_award + n_claimants`, offset = log(pages); NB justified (Poisson dispersion 12×, α≈1.8). Script `src/redaction_nb_model.py` → `data/redaction_nb_model.txt`.
- **has_award IRR = 1.96 (p=0.004, 95% CI [1.24, 3.10])** — paying an award ~doubles the per-page redaction rate.
- **`n_claimants` is insignificant (IRR 1.005, p=0.81)** — the KEY result: the effect is **not** "awards just have more identities to anonymize." The obvious confound washes out.
- Robustness: continuous awardee count +1.47×/award (p=0.016, significant); **char-count offset IRR 1.52 (p=0.062, marginal)** → robust in direction, moderate in strength, somewhat sensitive to the length measure. **Honest claim = "association that survives the claimant-count confound," not causal.** (N=148; 45 zero-redaction orders → ZINB is a sensible further check.)

### Confounds & limits (state them up front — this is the methodological core)
- **`redactions` table is CFTC-ONLY** (0 SEC rows) and **`inferred_field` is 100% NULL** — the table does **not** classify *what* was redacted (identity vs reasoning vs amount). So Finding 2 measures *intensity*, not *what's hidden*. The claim "not just identities but legal reasoning/findings" is **not yet proven** — it needs the augmentation below.
- **Endogeneity:** award orders contain payable terms (%, $, identity of a real awardee) that legitimately need redaction; some of the 2.7× is "more redactable content," not necessarily "censorship." Must separate *identity-necessary* redactions from *rationale* redactions to make the censorship claim.
- **Causality:** purely descriptive. No claim that redaction *causes* anything.

## The research plan
1. **Pin the CFR text.** (f)(2) = identity-only mandate; (e)(4)(iii) = the only, weak, publication duty. Local PDF is image-based (OCR'd → `data/nprm_rule_text_ocr.txt`); confirmable against the live-FR full text.
2. **Verify the external anchor.** Peirce & Uyeda, "Nothing to See; Nothing to Say" (SEC, 2024-09-19); see `data/peirce_uyeda_statement.md`. Exact verbatim and the $122M/4-claimant figure confirmed against sec.gov.
3. **Tighten the stats.** NB model in `src/redaction_nb_model.py`; has_award IRR≈2.0 (p<.01) survives the claimant-count confound; char-offset marginal. See Finding 2b. Possible extensions: ZINB for the 45 zeros; add fiscal_year fixed effects; replicate on SEC once a SEC redaction count exists (currently the `redactions` table has 0 SEC rows — would need to derive one from `sec_orders.raw_text`).
4. **Field-classification augmentation.** Sample N CFTC/SEC award + denial PDFs, classify each redacted span as identity / amount / rationale-or-findings. If rationale/findings redactions are non-trivial and concentrated in awards, the censorship claim is *proven*, not just hypothesized. Output → `data/` JSONL, never the frozen schema.
5. **Fix:** propose a disclosure floor modeled on a program that already publishes — e.g., require FinCEN to publish the **award percentage and a reasoned basis** (identity redacted) for every determination, so identity-confidentiality cannot swallow rate/rationale transparency.

## Taste-bar status
1. Specific NPRM problem — ◐ (provision identified §(f); exact wording pinned)
2. Why it harms — ✅ (auditability + incentive legitimacy)
3. Data + evidence — ✅ two DB findings + ✅ NB model (award→redaction survives confound); ✅ external Peirce/Uyeda anchor (Sept 2024 statement); ◐ field-classification pending
4. Specific fix — ✅ drafted in `01_redaction_comment.md` §4 (disclosure floor + define standard in-rule + CFTC transparency comparator)

## Provenance
- `src/redaction_outcome.py` — read-only over wb.db; `data/redaction_outcome_stats.json` — the numbers above. Every figure re-derivable by rerunning the script.
