"""Build the IRS legal-issue augmentation (extractions.jsonl + .csv).

Per-opinion fields:
  source_id, docket_number, legal_issue_category, holding_summary, cites_6103,
  outcome_for_whistleblower, evidence_quote, plus provenance (date, petitioner,
  twlf_citation, opinion_type, page_count, n_6103_hits, quote_source, needs_review).

GROUNDING RULES:
 - cites_6103 is DETERMINISTIC: True iff the opinion text literally contains "6103"
   (verified by _extract_text.py regex scan -> n_6103_hits). The 3 limited-text rows
   (2 metadata-only + 1 scanned) are set False (conservative) and flagged needs_review.
 - every evidence_quote with quote_source='opinion_text' is a VERBATIM slice of the
   opinion text (confirmed by _quote_gate.py). 'twlf_curated' quotes are used only for
   the no-text/scanned/memo rows where the curated TWLF holding is the cited source.
 - legal_issue_category uses a controlled vocabulary anchored to the sec. 7623(b) regime.
 - holding_summary is a faithful summary of the court's holding; never invents a number
   or a holding the opinion does not state.

Controlled vocabulary (primary legal issue litigated):
  collected_proceeds_threshold  - no proceeds collected / $2M (b)(5)(B) & $200k (b)(5)(A)
                                   thresholds / what counts as "collected proceeds"
                                   (FBAR/Title 31, criminal fines & forfeitures, reported
                                   paid tax, per-taxpayer)
  jurisdiction_determination     - is the IRS letter a reviewable "determination"; rejection
                                   vs denial; premature/no-determination; Tax Court vs CoFC;
                                   OVDI != "action"; survivability after death
  timeliness_30day               - 30-day sec. 7623(b)(4) filing clock / when it starts /
                                   mailing proof / sec. 7502
  mandatory_vs_discretionary     - scope of relief: court cannot order IRS to act/reopen/examine
  anonymity_sealing_6103         - motion to proceed anonymously / seal record;
                                   confidential-informant identity protection
  section_6103_disclosure        - sec. 6103 governs disclosure of return info IN the WB case
                                   (in-camera (h)(4) authority; discovery objections)
  scope_standard_of_review       - administrative-record rule / abuse-of-discretion /
                                   record supplementation / discovery scope
  abuse_of_discretion_merits     - merits review of the WBO denial/award for abuse of discretion
  summary_judgment_procedure     - Rule 121 SJ procedure / genuine issues of material fact
  collection_due_process         - CDP (secs. 6320/6330) case where WB claim raised collaterally
  bankruptcy_stay                - 11 U.S.C. 362(a)(8) automatic stay vs a WB's own petition
"""
import json, os, csv

base = os.path.dirname(os.path.abspath(__file__))
rows = {r["source_id"]: r for r in json.load(open(os.path.join(base, "_rows.json"), encoding="utf-8"))}
scan = {r["source_id"]: r for r in json.load(open(os.path.join(base, "_pdftext_index.json"), encoding="utf-8"))}


def E(cat, summ, outcome, quote, qsrc="opinion_text", review=False, note=None):
    return {"legal_issue_category": cat, "holding_summary": summ,
            "outcome_for_whistleblower": outcome, "evidence_quote": quote,
            "quote_source": qsrc, "needs_review": review, "review_note": note}


X = {
 "3747-04L@2007-05-30": E(
   "collection_due_process",
   "CDP case under secs. 6320/6330; the Court had no jurisdiction to review the IRS's discretion in denying a pre-2006 informant reward (sec. 7623(b)(4) applies only to information provided on/after Dec. 20, 2006), and granted the IRS summary judgment on the collection issues.",
   "denied",
   "Because petitioner's information about the USMMA was provided to respondent well before December 20, 2006, the provisions of section 7623 as enacted in TRHCA are not applicable."),
 "twlf:Dacosta-v-US.pdf": E(
   "jurisdiction_determination",
   "Court of Federal Claims dismissed for lack of subject-matter jurisdiction; the sec. 7623 whistleblower-award statute does not confer Tucker Act jurisdiction on the CoFC, review of award determinations lies in the Tax Court under sec. 7623(b)(4), and the CoFC cannot transfer the case to the Tax Court.",
   "denied",
   "defendant's motion to dismiss for lack of subject matter jurisdiction pursuant to RCFC 12(b)(1) is GRANTED",
   qsrc="opinion_text", note="Court of Federal Claims opinion (not Tax Court)"),
 "24178-09W": E(
   "jurisdiction_determination",
   "Cooper I (135 T.C. No. 4): an IRS letter denying a whistleblower award is a 'determination' under sec. 7623(b)(4) that confers Tax Court jurisdiction; the IRS's motion to dismiss was denied.",
   "procedural_win",
   "Tax Court held that an IRS letter denying whistleblower awards constitutes a final administrative determination necessary to allow the court to review the petitioner's claim, and denied the IRS's motion to dismiss.",
   qsrc="twlf_curated", review=True, note="metadata-only row (no PDF text on disk); quote from curated TWLF holding"),
 "13926-10W@2011-04-25": E(
   "timeliness_30day",
   "Friedland I (T.C. Memo. 2011-90): the IRS denial letter is a 'determination' (following Cooper I), but the case is dismissed because the petition was filed 217 days after the determination, far beyond the 30-day sec. 7623(b)(4) window; failure to file within 30 days deprives the Court of jurisdiction.",
   "denied",
   "Failure to file within the 30 days deprives the Court of subject matter jurisdiction."),
 "24178-09W@2011-06-20": E(
   "mandatory_vs_discretionary",
   "Cooper II (136 T.C. 597): the Tax Court's jurisdiction in a whistleblower case does NOT include ordering the IRS to open an administrative or judicial action or to redetermine the underlying tax liability; because the IRS proceeded with no action and collected no proceeds, the petitioner failed the threshold and SJ is granted to the IRS.",
   "denied",
   "Held: Our jurisdiction in whistleblower cases does not include opening an administrative or judicial action to predetermine the tax liability. P failed to meet the threshold requirements for a whistleblower award."),
 "13399-10W": E(
   "timeliness_30day",
   "Kasper I (137 T.C. No. 4): the 30-day period to petition under sec. 7623(b)(4) begins on the date the determination is mailed/personally delivered by the Whistleblower Office, and the IRS must prove by direct evidence the date and fact of mailing; because the IRS failed that proof for one claim, the petition was timely as to it.",
   "procedural_win",
   "We hold that the 30-day period of section 7623(b)(4) within which a whistleblower must file a petition in response to a Whistleblower Office determination begins on the date of mailing or personal delivery of the determination to the whistleblower at his last known address."),
 "8816-11W@2011-09-07": E(
   "timeliness_30day",
   "Friedland II (T.C. Memo. 2011-217): the Court lacked jurisdiction to review the adverse award determination because the petition was not timely filed; notably the IRS argued the denial letter was an administrative 'determination,' apparently acquiescing in Cooper I.",
   "denied",
   "Tax Court held that it did not have jurisdiction to review a whistleblower's adverse award determination because the Petitioner failed to timely file a petition with the Tax Court.",
   qsrc="twlf_curated", note="memorandum; quote from curated TWLF holding"),
 "14106-10W": E(
   "anonymity_sealing_6103",
   "Landmark dual holding (137 T.C. 183): (1) summary judgment for the IRS because the WB failed the threshold (the IRS took no action and collected no proceeds); (2) the potential harm from disclosing the WB's identity as a confidential informant outweighs the public interest, so anonymity is GRANTED (record-sealing denied; redaction suffices). Cites sec. 6103(d)(1),(h)(4),(i)(6) on protecting informant identity.",
   "denied",
   "Held, further, because the potential harm from disclosing P's identity as a confidential informant outweighs the public interest in knowing P's identity in this case decided on summary judgment, P's request for anonymity will be granted."),
 "26925-11W": E(
   "mandatory_vs_discretionary",
   "Cohen (139 T.C. No. 12): sec. 7623(b) does not authorize the Court to order the IRS to reopen a claim or pursue particular information; no relief is available before the IRS initiates an action and collects proceeds. IRS motion to dismiss for failure to state a claim granted.",
   "denied",
   "Held: I.R.C. sec. 7623(b) does not authorize P's requested relief. Held, further, P did not state a claim upon which relief can be granted."),
 "12472-11W": E(
   "summary_judgment_procedure",
   "Anonymous 1 & 2: the Court vacated its prior order granting the IRS summary judgment because the IRS reopened the WBs' claim, used their information in a later SB/SE investigation, and gave the Court incomplete/misleading information; the case was dismissed as premature (no valid final determination yet), preserving the WBs' future right to petition.",
   "procedural_win",
   "Tax Court vacated its Order and Decision granting IRS summary judgment because IRS re-opened the whistleblowers' claim; used the whistleblowers' information in a subsequent investigation; and provided the Court with incomplete, misleading and possibly inaccurate information to obtain the summary judgment against the whistleblowers.",
   qsrc="twlf_curated", note="order of dismissal; quote from curated TWLF holding"),
 "10949-13W": E(
   "anonymity_sealing_6103",
   "Granted the WB's motion to proceed anonymously because anonymity is necessary to protect the WB (targets allegedly linked to terrorist organizations; used armed men to raid the WB's offices and threatened the WB's life).",
   "procedural_win",
   "For the foregoing reasons, we will grant the whistleblower's motion to proceed anonymously and the record in this case will remain sealed until further order of the Court."),
 "13412-12W": E(
   "anonymity_sealing_6103",
   "Granted the WB's motion to proceed anonymously because the risk of harm (retired WB reliant on retirement benefits from the reported former employer; risk of professional ostracism) outweighs the public interest in the identity.",
   "procedural_win",
   "For the foregoing reasons, we will grant the whistleblower's motion to proceed anonymously, and the record in this case will remain sealed until further order of the Court."),
 "11332-13W": E(
   "anonymity_sealing_6103",
   "Whistleblower 11332-13W (142 T.C. No. 21): held (a) the Court has jurisdiction where the WB alleged providing information both before and after the Dec. 20, 2006 effective date of sec. 7623(b), and the WB met the pleading burden, so the IRS motion to dismiss is denied; the case is also notable for granting anonymity + sealing on a death-threat record.",
   "procedural_win",
   "Held: The Court has jurisdiction to review R's whistleblower claim award determinations where W has alleged that W provided information to R before and after the effective date of I.R.C. sec. 7623(b)."),
 "22231-12W": E(
   "jurisdiction_determination",
   "Whistleblower 22231-12W (T.C. Memo. 2014-157): dismissed for lack of jurisdiction as premature because the Whistleblower Office had not yet made a 'determination' within sec. 7623(b)(4); conferring jurisdiction over an open claim would invite piecemeal litigation. (sec. 6103 appears as the IRS's stated reason it could not discuss matters with the WB's counsel.)",
   "denied",
   "Both the plain language of the statute and principles of judicial policy thus support the conclusion that the instant petition is premature and that we lack jurisdiction over it."),
 "6674-13W": E(
   "jurisdiction_determination",
   "Comparini (143 T.C. No. 14): the Court had jurisdiction where the IRS issued multiple letters attempting to communicate denial; the Court would not require the WB to parse the letters, and the 2013 letter (on which a timely petition was filed) established jurisdiction.",
   "procedural_win",
   "Tax Court held that it had jurisdiction where IRS issued multiple letters to whistleblower in which IRS attempted to communicate denial of whistleblower's claim.",
   qsrc="twlf_curated", review=True, note="metadata-only row (no PDF text on disk); quote from curated TWLF holding"),
 "29562-12W": E(
   "jurisdiction_determination",
   "Ringo (143 T.C. No. 15): the IRS's Nov. 7, 2012 denial letter was a 'determination' establishing Tax Court jurisdiction, and the IRS's continued consideration of the claim after that letter does not terminate the Court's jurisdiction.",
   "procedural_win",
   "Held: The Nov. 7, 2012, letter was a determination and this Court has jurisdiction with respect to the matter. Held, further, the fact that R continued to consider P's application after sending the Nov. 7, 2012, letter does not terminate this Court's jurisdiction."),
 "18172-12W": E(
   "collected_proceeds_threshold",
   "Lippolis (143 T.C. 393): sec. 7623(b)(5)(B)'s $2 million amount-in-dispute requirement is an affirmative defense (not jurisdictional) that must be pleaded by the IRS, which bears the burden of proof; IRS motion to dismiss denied.",
   "procedural_win",
   "Held: The $2 million requirement is an affirmative defense and is not jurisdictional. We will deny R's motion and allow time for R to file an appropriate motion for leave to amend the answer."),
 "10683-13W": E(
   "scope_standard_of_review",
   "Whistleblower One/Two/Three 10683-13W (145 T.C. No. 8): the IRS cannot unilaterally decide what constitutes the administrative record; the IRS's responses indicate the record is incomplete, so the WBs' motions to compel are granted, subject to a sec. 6103 protective order over the third-party return information produced.",
   "procedural_win",
   "Held: Even were we to agree with R that the Court's scope of review is the administrative record, R cannot unilaterally decide what constitutes that record, and R's response indicates that the purported record is incomplete."),
 "6748-13W@2015-10-08": E(
   "summary_judgment_procedure",
   "Kasper II (order): denied the IRS's summary-judgment motion (with prejudice) because it was not supported by a proper Rule 121(d) declaration, and in any event genuine issues of material fact remained -- whether the IRS examined the taxpayers, whether the exam was initiated/aided by the WB's information, and whether proceeds were collected.",
   "procedural_win",
   "Tax Court denied IRS' motion for summary judgment with prejudice ... because IRS' motion contained factual statements which were not properly supported by a Tax Court Rule 121(d) Declaration.",
   qsrc="twlf_curated", review=True, note="scanned PDF (empty text layer); quote from curated TWLF holding"),
 "22716-13W": E(
   "collected_proceeds_threshold",
   "Whistleblower 22716-13W (146 T.C. No. 6): FBAR civil penalties (imposed under Title 31, 31 U.S.C. 5321) are NOT 'additional amounts' under sec. 7623(b)(5)(B) and cannot count toward the $2M threshold; 'additional amounts' means the Title 26 Chapter 68 civil penalties only. (A statutory gap 'only Congress, not this Court, can fill' -- later addressed by the 2018 amendment broadening 'proceeds'.)",
   "denied",
   "Held, further, FBAR civil penalties are not “additional amounts” within the meaning of I.R.C. sec. 7623(b)(5)(B)"),
 "11099-13W": E(
   "scope_standard_of_review",
   "Whistleblower 11099-13W (147 T.C. No. 3): a discovery dispute -- the IRS's relevance objection raises an unsettled legal question (when the IRS 'proceeds' on a WB's information) that the Court will not resolve in a discovery posture; the IRS failed to carry its burden to withhold the documents, so the motion to compel is granted (subject to a sec. 6103 protective order).",
   "procedural_win",
   "Held, further, R has failed to carry his burden of showing that the documents need not be produced. Held, further, we will grant the motion."),
 "21276-13W": E(
   "collected_proceeds_threshold",
   "Whistleblower 21276-13W (147 T.C. No. 4, supplementing 144 T.C. 290): the criminal fine and civil forfeitures the target paid ARE 'collected proceeds' for a sec. 7623(b) award; 'collected proceeds' means ALL proceeds collected by the Government from the taxpayer and is not limited to amounts assessed/collected under Title 26. The WBs were awarded 24% of $74.1M = $17.79M. (sec. 6103 / related-statute disclosure under Title 31 sec. 5314 also discussed.)",
   "procedural_win",
   "Held: The criminal fine and civil forfeitures are collected proceeds for purposes of an award under I.R.C. sec. 7623(b).",
   note="reported opinion; verbatim syllabus quote confirmed in text"),
 "26876-15W": E(
   "timeliness_30day",
   "Whistleblower 26876-15W (147 T.C. No. 12): the WBO Director properly executed Form 11369 (Delegation Order 25-7) and need not personally sign the denial letter; the original determination letter was invalid because it was not mailed to the WB's last known address; the petition was timely because filed within 30 days of the proper re-mailing, so the Court has jurisdiction (WB's motion to dismiss denied).",
   "procedural_win",
   "Held, further, P timely filed his petition because he filed it within 30 days of October 15, 2015, the date on which the notice of determination was properly remailed to him."),
 "20577-15W": E(
   "jurisdiction_determination",
   "Jacobson (148 T.C. No. 4): on the WB's own unopposed motion, the Court applied the Wagner voluntary-dismissal principles and granted dismissal; dismissal leaves the IRS's underlying denial determination binding (the 30-day window to challenge it had long passed).",
   "procedural_win",
   "Held: Because R will suffer no prejudice from dismissal of this case, we will apply the principles of Wagner v. Commissioner, 118 T.C. 330 (2002), and grant P's motion.",
   note="WB's own motion for voluntary dismissal granted; not a merits denial"),
 "12568-16W": E(
   "anonymity_sealing_6103",
   "Whistleblower 12568-16W (148 T.C. No. 7): granted the WB's motion to proceed anonymously (claim involved a >$3B alleged tax avoidance; risk of retaliation/harm), applying the 14106-10W balancing of informant-protection vs the public's right to know who uses the courts; anonymity may be revisited later.",
   "procedural_win",
   "Held: We will grant the motion, and P may proceed anonymously until and unless the Court determines differently."),
 "6121-16W": E(
   "anonymity_sealing_6103",
   "Whistleblower 6121-16W (order): granted the WB's motion to proceed anonymously and, on dismissal before substantive proceedings, sealed all documents in the record except the order of dismissal, balancing the WB's identity protection against the public's interest in open records.",
   "procedural_win",
   "ORDERED that all documents in the Court's record in this case, with the exception ofthis Order of Dismissal, are sealed."),
 "16158-14W": E(
   "collected_proceeds_threshold",
   "Whistleblower 16158-14W (148 T.C. No. 12): because there were no collected proceeds for the examined years (2006-2008) and the IRS took no action for later years, the WB is not entitled to an award; the Commissioner is not required to monitor a taxpayer's voluntary change in reporting. SJ for the IRS.",
   "denied",
   "Held: Because there were no collected proceeds for 2006 through 2008, W is not entitled to an award for those years."),
 "4496-15W": E(
   "jurisdiction_determination",
   "Whistleblower 4496-15W (148 T.C. No. 19): the WBO's issuance of the award check was its 'determination,' giving the Court jurisdiction (petition filed within 30 days of mailing); but the WB's explicit waiver of judicial-appeal rights in exchange for prompt payment is binding, so he cannot challenge the sequester reduction; SJ for the IRS sustaining the determination.",
   "denied",
   "Held: The Office's issuance of the check to P constituted its “determination” that he was entitled to an award in the agreed-upon amount."),
 "2181-15W": E(
   "timeliness_30day",
   "Myers (148 T.C. No. 20): each WBO letter to the WB is an appealable 'determination' under sec. 7623(b)(4), and (as with a notice of deficiency) where there is direct evidence the claimant received actual notice without prejudicial delay, that notice starts the 30-day clock; the WB's petition was untimely, so the case is dismissed for lack of jurisdiction. Notably the WBO's denial letter told the WB the IRS 'cannot share our analysis with you because of the taxpayer privacy provisions of section 6103.'",
   "denied",
   "Held, further, P received actual notice of W's determinations without prejudicial delay and had ample opportunity to timely file a petition, yet P filed his petition significantly more than 30 days after receiving actual notice."),
 "25605-15W": E(
   "collected_proceeds_threshold",
   "Smith (148 T.C. No. 21): the 'amounts in dispute' for the sec. 7623(b)(5)(B) $2M threshold is the TOTAL proposed liability from the examination commenced using the WB's information, NOT only the portion of collected proceeds attributable to the WB; the $2M threshold was met, so the award must be set under the mandatory sec. 7623(b) regime (the IRS erred using discretionary sec. 7623(a)). A WB win.",
   "procedural_win",
   "Held: The “amounts in dispute” referenced in the I.R.C. sec. 7623(b)(5)(B) threshold are the total amount of the liability that R proposed with respect to a taxpayer's examination that was commenced using the information provided by a whistleblower and are not limited to the part of the “collected proceeds” attributable to the whistleblower's information or specific allegations."),
 "14377-16W": E(
   "anonymity_sealing_6103",
   "Whistleblower 14377-16W (148 T.C. No. 25): DENIED the WB's motion to proceed anonymously; this serial claimant (11 cases / 21 claims / up to 50 taxpayers, info from public SEC filings) made only a weak fact-specific case, and the public's interest in identifying serial whistleblower-award claimants outweighs his anonymity interest.",
   "denied",
   "Held: While we are mindful of our legal system's general solicitude for confidential informants, P has not made a sufficient fact-specific case for anonymity."),
 "15488-17W": E(
   "jurisdiction_determination",
   "Whistleblower 15488-17W (T.C. Memo. 2019-23): whether a letter is a 'determination' turns on its substance; a letter that is a determination in substance cannot be made non-reviewable by omitting to state that the Office considered the information, so the IRS's motion to dismiss for lack of jurisdiction is denied.",
   "procedural_win",
   "If a communication is a “determination” in substance, the Office cannot produce a different outcome by omitting to state that it considered the information it received."),
 "4817-19W": E(
   "abuse_of_discretion_merits",
   "Alber (T.C. Memo. 2020-20): the WBO did not abuse its discretion in summarily rejecting the WB's claim (the claim alleged misconduct by a foreign court system / individuals the WBO could not identify, so it could not lead to any action or collected proceeds); SJ for the Commissioner.",
   "denied",
   "Held: The WBO did not abuse its discretion in summarily rejecting P's claim."),
 "3880-16W": E(
   "collected_proceeds_threshold",
   "Pulcine (T.C. Memo. 2020-29): because no proceeds were collected from the examination (the expenses were properly deducted, no adjustment), the petitioner does not meet the sec. 7623(b) threshold and is not entitled to any award; the WBO did not abuse its discretion; SJ for the IRS.",
   "denied",
   "Because there was no collection of proceeds resulting from respondent's administrative or judicial action, petitioner does not meet the threshold requirements under section 7623(b)."),
 "14911-17W": E(
   "collected_proceeds_threshold",
   "Lewis (154 T.C. No. 8): in computing the WB's award, reported/paid tax is NOT 'collected proceeds' as defined in sec. 7623(c) (whether or not the IRS audits the return); the 2018 Bipartisan Budget Act amendments apply until the award can no longer be challenged; the WBO did not abuse its discretion in the computation (including applying sequestration). The WB received an award; the dispute was over its size.",
   "mixed",
   "Held, further, reported, paid tax is not collected proceeds as defined in I.R.C. sec. 7623(c) irrespective of whether R audits the return for the year of the reported tax."),
 "19787-18W": E(
   "scope_standard_of_review",
   "Van Bemmelen (155 T.C. No. 4): to overcome the presumption that the IRS properly designated the administrative record the WB must make a substantial showing with clear evidence; the WBO's discretionary decision not to ask the WB for additional assistance is immune from judicial review; and because the rejection was supported by the completed record and not arbitrary/capricious, SJ for the IRS is granted.",
   "denied",
   "Held, further, because the WBO's rejection of P's claim is supported by the administrative record, as completed, and was not arbitrary, capricious, an abuse of discretion, or otherwise not in accordance with law, R's motion for summary judgment will be granted."),
 "9659-18W": E(
   "jurisdiction_determination",
   "McCrory (156 T.C. No. 6): a preliminary award recommendation under sec. 7623(a) is NOT a 'determination' within sec. 7623(b)(4) and so does not confer Tax Court jurisdiction; case dismissed for lack of jurisdiction.",
   "denied",
   "Held: The preliminary award recommendation under I.R.C. sec. 7623(a) does not constitute a “determination” within the meaning of I.R.C. sec. 7623(b)(4)."),
 "17985-19W": E(
   "abuse_of_discretion_merits",
   "Rogers (157 T.C. No. 3): the sec. 7623(b)(5)(A) $200k monetary threshold is an affirmative defense (not jurisdictional) the IRS must plead and prove, which it did not; and the WBO's letter -- which purported to 'reject' the claim but gave denial-type rationale -- did not provide a coherent account consistent with the regulations and therefore constitutes an abuse of discretion that cannot be upheld.",
   "mixed",
   "Held, further, given the rationale included in the WBO's letter, neither the letter alone nor the letter coupled with the administrative record provides a coherent account of the WBO's determination that is consistent with the regulations; therefore, the WBO's determination constitutes an abuse of discretion and cannot be upheld on review."),
 "399-18W": E(
   "collected_proceeds_threshold",
   "Lissack (157 T.C. No. 5): although the IRS proceeded with an administrative action, the WB is not eligible for an award because the IRS collected no proceeds 'as a result of the action' (the proceeds came from a separate examination not initiated on the WB's claim); the Treas. Reg. construction of sec. 7623(b)(1) is valid under Chevron; SJ for the IRS.",
   "denied",
   "Held: Although R proceeded with an administrative action, P is not eligible for a whistleblower award because R did not collect any proceeds “as a result of the action.”"),
 "9011-13W": E(
   "jurisdiction_determination",
   "Estate of Insinga (157 T.C. No. 8): the Tax Court's jurisdiction over a sec. 7623(b)(4) petition is NOT extinguished by the death of the petitioner-whistleblower; the claim survives the WB's death and the estate has standing to be substituted as petitioner.",
   "procedural_win",
   "Held: The Tax Court's jurisdiction over a petition filed pursuant to I.R.C. sec. 7623(b)(4) is not extinguished by the death of the petitioner-whistleblower; P's claim survives his death; and P's estate has standing to be substituted as petitioner."),
 "972-17W": E(
   "section_6103_disclosure",
   "Whistleblower 972-17W (159 T.C. No. 1): the Tax Court has jurisdiction (consistent with Li v. Commissioner, D.C. Cir.), and sec. 6103(h)(4)(A) AUTHORIZES the IRS to submit the unredacted administrative record to the Court for in camera review in a whistleblower case; the IRS's reliance on sec. 6103 to withhold the record from the Court was rejected.",
   "mixed",
   "Held, further, I.R.C. § 6103(h)(4)(A) authorizes R to submit the unredacted administrative record to the Court."),
 "769-16W": E(
   "scope_standard_of_review",
   "Whistleblower 769-16W (159 T.C. No. 2): the Court has discretion to remand a whistleblower's claims to the Whistleblower Office for further consideration WITHOUT retaining jurisdiction, and exercises that discretion to grant the parties' joint motion to remand.",
   "remanded",
   "Held: The Court has discretion to remand P's claims to the WBO for further consideration without retaining jurisdiction."),
 "13499-16W": E(
   "jurisdiction_determination",
   "Shands (160 T.C. No. 5): the Court lacks jurisdiction to review the WBO's denial because the IRS did not 'proceed with an administrative or judicial action' by creating the Offshore Voluntary Disclosure Initiative (OVDI) or by virtue of any taxpayer's participation in OVDI; dismissed.",
   "denied",
   "Held: The Court lacks jurisdiction to review the WBO's denial because the IRS did not proceed with an administrative or judicial action by creating OVDI or by virtue of any taxpayer's participation in OVDI."),
 "7208-17W": E(
   "scope_standard_of_review",
   "Berenblatt (160 T.C. No. 14): the IRS's designation of the administrative record enjoys a presumption of correctness; discovery to complete the record is allowed only on a significant showing of bad faith or an incomplete record. The WB made only a limited showing as to one interrogatory; most motions to compel denied. (The IRS had objected on sec. 6103 / grand-jury (FRCrP 6(e)) grounds.)",
   "mixed",
   "Held: R's designation of the administrative record in a whistleblower case enjoys a presumption of correctness absent clear evidence to the contrary."),
 "8391-18W": E(
   "abuse_of_discretion_merits",
   "Whistleblower 8391-18W (161 T.C. No. 5): the WBO did not abuse its discretion with regard to the WB's claim identifying the target; and, separately, sec. 7623(b) does not provide for the payment of interest on a mandatory whistleblower award. (Reg. ground discussed includes Treas. Reg. 301.6103(n)-2, the whistleblower-contract confidentiality rule.)",
   "denied",
   "Held: The WBO did not abuse its discretion with regard to P's claim identifying T. Held, further, I.R.C. § 7623(b) does not provide for the payment of interest on a mandatory award to a whistleblower."),
 "9379-22W": E(
   "bankruptcy_stay",
   "Carter (163 T.C. No. 6): a taxpayer's bankruptcy filing does not, under 11 U.S.C. 362(a)(8), automatically stay a whistleblower case the taxpayer filed (the automatic stay protects the debtor as a defendant, not the debtor's own affirmative claim).",
   "procedural_win",
   "Held: A taxpayer's bankruptcy filing does not pursuant to 11 U.S.C. § 362(a)(8) automatically stay a whistleblower case filed by the taxpayer."),
}

# ---- assemble ----
records = []
missing = []
for sid, meta in rows.items():
    if sid not in X:
        missing.append(sid)
        continue
    e = X[sid]
    sc = scan.get(sid, {})
    n6103 = sc.get("n_6103_hits", 0)
    has_text = bool(sc.get("text_file"))
    cites_6103 = (n6103 > 0) if has_text else False  # no-text rows -> conservative False + needs_review
    rec = {
        "source_id": sid,
        "docket_number": meta.get("docket_number"),
        "legal_issue_category": e["legal_issue_category"],
        "holding_summary": e["holding_summary"],
        "cites_6103": cites_6103,
        "outcome_for_whistleblower": e["outcome_for_whistleblower"],
        "evidence_quote": e["evidence_quote"],
        "petitioner_name": meta.get("petitioner_name"),
        "document_date": meta.get("document_date"),
        "fiscal_year": meta.get("fiscal_year"),
        "opinion_type": meta.get("opinion_type"),
        "twlf_citation": meta.get("twlf_citation"),
        "page_count": meta.get("page_count"),
        "n_6103_hits": n6103,
        "quote_source": e["quote_source"],
        "needs_review": e["needs_review"],
        "review_note": e["review_note"],
    }
    records.append(rec)

records.sort(key=lambda r: (r["document_date"] or ""))

with open(os.path.join(base, "extractions.jsonl"), "w", encoding="utf-8") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

cols = ["source_id", "docket_number", "legal_issue_category", "holding_summary",
        "cites_6103", "outcome_for_whistleblower", "evidence_quote", "petitioner_name",
        "document_date", "fiscal_year", "opinion_type", "twlf_citation", "page_count",
        "n_6103_hits", "quote_source", "needs_review", "review_note"]
with open(os.path.join(base, "extractions.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in records:
        w.writerow(r)

from collections import Counter
cat = Counter(r["legal_issue_category"] for r in records)
out = Counter(r["outcome_for_whistleblower"] for r in records)
print("RECORDS:", len(records))
print("MISSING (in DB but not categorized):", missing)
print("CATEGORY:", dict(cat), "sum", sum(cat.values()))
print("OUTCOME:", dict(out), "sum", sum(out.values()))
print("cites_6103 True:", sum(1 for r in records if r["cites_6103"]),
      [r["source_id"] for r in records if r["cites_6103"]])
print("needs_review:", [r["source_id"] for r in records if r["needs_review"]])
print("quote_source:", dict(Counter(r["quote_source"] for r in records)))
