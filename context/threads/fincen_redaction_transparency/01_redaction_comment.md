# Comment: The Confidentiality Rule (§1010.930(f)(2)) and the Missing Transparency Floor (§1010.930(e)(4)(iii))

**Thread:** `fincen_redaction_transparency` · **NPRM:** "Whistleblower Incentives and Protections," 91 FR 16328 (proposed 31 CFR 1010.930) · **Comment deadline:** 2026-06-01
**Author:** Jenny Chan · **Status:** DRAFT — VERIFICATION COMPLETE (rule text vs live FR ✓; Peirce/Uyeda vs sec.gov ✓; $122M/4-claimant figure ✓). Optional strengthener: corpus field-classification (§5).
**Framing throughout:** the `wb.db` evidence is **DESCRIPTIVE** (cross-program distributions and a within-CFTC association), **not causal**. Rule text is **verified verbatim against the live Federal Register raw text** (2026-05-30). The Peirce/Uyeda statement is **verified verbatim against sec.gov** (2026-05-30).

---

## 1. The NPRM problem (specific section / wording / design)

FinCEN's proposed rule pairs a **narrow, identity-scoped confidentiality mandate** with the **only publication duty in the rule — and that duty is discretionary, content-thin, and expressly subordinated to the confidentiality mandate.** Together they create no floor preventing identity-confidentiality from being stretched to withhold the *rate and reasoning* of award determinations.

**The confidentiality mandate — §1010.930(f)(2)** (statutory hook: 31 U.S.C. 5323(g)(4); FR-verified):
> "FinCEN shall not disclose any information, including information provided by a whistleblower to FinCEN, that could reasonably be expected to reveal the identity of a whistleblower; except: …"

By its terms, the duty protects **information that could reasonably be expected to reveal a whistleblower's identity** — nothing more. It says nothing about award percentages, dollar terms, or the agency's reasoning.

**The only publication duty — §1010.930(e)(4)(iii)** (FR-verified):
> "FinCEN will periodically publish its final determinations of awards, related press releases, and other summaries in a manner consistent with the confidentiality requirements of paragraph (f) of this section."

This is weak on three independent axes: the cadence is discretionary (**"periodically"**); the content is undefined (**"summaries"** — no commitment to publish the award percentage, the dollar terms, or a reasoned basis); and the manner is **expressly subordinated to (f)** ("consistent with the confidentiality requirements of paragraph (f)").

**The design defect is the gap between them, and it is a defect of *omission*.** The rule mandates identity confidentiality but imposes no offsetting duty to disclose the non-identifying terms of an award. Because (f)(2)'s trigger reaches "**any** information … that could reasonably be expected to reveal the identity," a determination that an award **percentage or dollar amount** is itself identity-revealing — plausible in any small claimant pool, where the figure can be reverse-engineered to the awardee — lets the agency withhold the *rate* under the banner of identity protection. Nothing in the rule constrains that move.

> **Scope note (the precise claim).** This comment does **not** argue that the rule *requires* redaction of reasoning, or that confidentiality is unlawful (it is statutorily required, 31 U.S.C. 5323(g)(4)). The argument is that the rule **permits** over-redaction and supplies **no transparency floor** to prevent it — and that the programs FinCEN is modeling show this permission is exercised. The fix is to add the floor, not to weaken identity protection.

**RFC posture.** Confidentiality is **not a separately enumerated question** in the NPRM's §IV Request for Comment. This comment is therefore submitted under **§IV #11** (whether the rule is "organized [clearly] enough" to be used "without expert advice") and the NPRM's general invitation for comment.

---

## 2. Why it harms a group / program objective

**Who is harmed:** the public and Congress (who cannot audit whether like cases are treated alike); denied or under-paid whistleblowers (who cannot see the basis to contest); and — the program objective — the **incentive legitimacy** of a new bounty program that must persuade insiders the awards are real and rule-bound.

**The mechanism.** A bounty's incentive value turns on prospective tipsters believing the award schedule is genuine and consistently applied. If the **award percentage is invisible in the published record**, the program cannot demonstrate consistency, and no external party — press, Congress, courts, future claimants — can check for disparate treatment. Identity-confidentiality (legitimate) becomes the vehicle for withholding the rate and rationale (not required by identity protection), and a single black box covers both. The result is an award process that is **insulated from scrutiny** precisely where public money and program credibility are at stake.

This is not hypothetical. It is the **observed practice at the programs FinCEN is copying** (Section 3), and it has drawn formal objection from within the SEC itself (Section 4).

---

## 3. The data / evidence (descriptive; honest denominators)

All DB figures are independently derived from the frozen `wb.db` (read-only); scripts and outputs are in this thread's `src/` and `data/`.

### 3.1 SEC hides the award *rate* in roughly three of four awards
Among SEC award determinations, the award **percentage is redacted in 246 of 338 awards = 72.8%** (`sec_claimants.award_pct_redacted`). The comparison to denials is mechanical (a denial has no percentage to redact, so the denial rate is ~0), so the honest, load-bearing statistic is the within-awards figure: **in 72.8% of SEC awards, the public cannot see the award rate.** Dollar amounts are rarely redacted (3/338), so it is specifically the **rate** that is hidden — the single number needed to check the program's consistency.

### 3.2 CFTC redacts ~2.7× more heavily when it pays — and the gap survives controls
- **Descriptive:** CFTC orders that pay ≥1 claimant are redacted at a **median 5.50 redactions/page vs 2.00 for deny-only orders (2.75×)**; the gap is essentially unchanged per 1,000 characters (3.70 vs 1.36). Award orders are barely longer (median 4 vs 3 pages), so the gap is **not** "awards are longer documents." (`src/redaction_outcome.py`.)
- **Modeled (negative binomial; the count is heavily over-dispersed, variance/mean ≈ 40, so NB not Poisson):** controlling for the number of claimants and using document length as an exposure offset, **paying an award is associated with ~a doubling of the per-page redaction rate (incidence-rate ratio ≈ 1.96, p = 0.004, 95% CI [1.24, 3.10])**. Critically, **claimant count is insignificant (IRR ≈ 1.00, p = 0.81)** — so the gap is **not** explained by award orders simply having more identities to anonymize, the most obvious confound. The association is robust in direction (continuous awardee count: +1.47×/award, p = 0.016) though moderate in strength (marginal, p = 0.06, under a per-character exposure measure; N = 148). (`src/redaction_nb_model.py`.)

> **Label discipline.** This is a **descriptive association**, not a causal claim: paying an award co-occurs with heavier redaction even after the claimant-count confound is removed. The `redactions` table is **CFTC-only** and counts redaction *placeholders* — a proxy for *severity*, not a field-level census of *what* is hidden (that census is the planned augmentation, Section 5). The point is sufficient as stated: redaction intensity tracks the **pay decision**, exactly the pattern the SEC's own Commissioners describe below.

### 3.3 Two sitting SEC Commissioners formally objected to this very design — and confirm it is *reasoning*, not identity, being hidden
In **"Nothing to See; Nothing to Say: Statement on Recent Whistleblower Awards" (Sept. 19, 2024)** (verified verbatim against sec.gov), Commissioners **Hester Peirce and Mark Uyeda** dissented from "two whistleblower award determinations awarding an aggregate $122,000,000 among four claimants," stating: "We did not support these determinations, but **we are unable to explain our reasons because the public final orders … redact certain information necessary to the explanation.**"

Crucially, they identify *what* is redacted — and it is not identity:
> "The text surrounding the redactions **describes how the Commission calculated the total amount collected for purposes of determining the award amount.** … we did not believe that the redactions were necessary or appropriate … because **the redacted information could not reasonably be expected to reveal the whistleblowers' identity.** As an inadvertent result of these redactions, **the legal reasoning in final orders** of the Commission determining that $122,000,000 should be paid … **is immunized from effective public scrutiny.**"

They add that the Commission's "releases, statements, and labyrinthian whistleblower rules are **silent on how the Commission determines what information it can and cannot disclose**," and that "unnecessary redaction … in the name of whistleblower confidentiality limits public information about the awards, and that, in turn, **insulates the awards from scrutiny. And the whistleblower program needs scrutiny.**" Why it needs scrutiny: "Most direct participants in the program share a common incentive — to maximize awards" — so there is no internal check, and transparency is the external one.

This is the comparative throughline in a single primary source: the **same confidentiality standard FinCEN is adopting** (§5323(g)(4)'s "could reasonably be expected to reveal the identity"), applied in the **same discretionary, standard-less way** the NPRM would authorize, is used to redact the **award calculation and the legal reasoning** — exactly the auditability harm in Section 2 — as flagged by the regulator's own members.

---

## 4. The specific superior fix

FinCEN should **add the transparency floor the SEC program lacks**, by amending **§1010.930(e)(4)(iii)** and constraining the application of **(f)(2)** as follows:

1. **A disclosure floor for every final award determination.** Require FinCEN to publish, for each final determination, (a) the **award percentage**, and (b) a **reasoned statement of basis** (the §1010.930(e)(3)(iii) factors as applied), **redacting only the specific information that could reasonably be expected to reveal the whistleblower's identity.** Recast the default from "publish summaries in a manner consistent with confidentiality" to a **presumption of disclosure** for non-identifying content, with identity-redaction as the bounded exception.

2. **Define the disclosure standard in the rule, not in deferred guidance.** Commit, in the regulatory text, to a standard for when an award **percentage or dollar figure** is itself "reasonably expected to reveal the identity" — so identity-confidentiality cannot be stretched to cover the rate as a matter of routine. The SEC's silence on this exact point is what its Commissioners criticized; FinCEN should not reproduce the silence in a program built years later.

3. **Anchor to the more-transparent comparator pole.** The CFTC treats the award **amount** as something to be seen and contested — it is judicially reviewable (**17 CFR 165.13(a); 7 U.S.C. 26(f)**, APA §706 review) — unlike the SEC/FinCEN model, where the amount is unappealable (§1010.930(g)(1)). A program that lets the amount be reviewed must let it be **seen**. FinCEN should follow the CFTC's transparency posture for the published record, reinforced by the SEC Commissioners' own call for "less secrecy."

**Why the fix is correct.** It (a) **preserves** statutorily required identity confidentiality — only genuinely identifying specifics are redacted; (b) **restores auditability** — a published rate plus reasoned basis lets the public, Congress, and courts check for disparate treatment; and (c) **strengthens the incentive** the program depends on — a visible, rule-bound award schedule is more credible to a prospective insider than a black box. It closes the (f)(2)/(e)(4)(iii) gap at its source — the **absence of a floor** — without touching the confidentiality Congress mandated.

---

## 5. Honest scoping, open items, and what would strengthen this further

- **The "reasoning, not just identity" point is now directly evidenced** by the Commissioners' primary statement (§3.3): at the SEC, the redactions cover the *award-amount calculation* and *legal reasoning*. A **field-classification of our own CFTC/SEC PDFs** (labeling redacted spans identity / amount / rationale) would convert this from "regulators say so + our severity association" to a quantified, corpus-level census — strengthening but no longer load-bearing.
- **Verification — DONE:** (f)(2)/(e)(4)(iii) wording verified against the live **Federal Register** raw text (2026-05-30); Peirce/Uyeda verbatim + the **$122M/4-claimant** figure verified against **sec.gov** (2026-05-30). [Remaining: none load-bearing.]
- **Econometric extensions (optional):** zero-inflated NB for the 45/148 zero-redaction orders; fiscal-year fixed effects; and replication on the richer **SEC** corpus once a SEC redaction count is derived from `sec_orders.raw_text` (the `redactions` table is currently CFTC-only).

---

## Throughline (NPRM design ↔ existing-program design ↔ outcome)
FinCEN adopts SEC-style identity confidentiality (f)(2) with only a discretionary, confidentiality-subordinated publication duty (e)(4)(iii) ↔ the SEC program runs that same design with no published standard for what may be withheld ↔ the result is award orders redacted in ~73% of cases as to the rate, redaction that (descriptively) tracks the pay decision, and two sitting Commissioners objecting that the awards are "insulated from scrutiny." FinCEN should not import the design without importing a transparency floor.
