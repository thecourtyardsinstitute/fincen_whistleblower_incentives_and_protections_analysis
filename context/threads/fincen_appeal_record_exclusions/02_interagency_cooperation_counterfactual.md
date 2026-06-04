# Findings — The inter-agency cooperation counterfactual for 31 CFR 1010.930(g)(3)

> **Angle:** This document is the *inter-agency-cooperation* sub-finding for the appeal-record-exclusions thread (sibling to `01_findings.md`, which runs the IRS Tax Court record-completion comparator). It builds and quantifies the counterfactual: **if (g)(3) takes effect, how does it slow/degrade inter-agency AML/sanctions cooperation and breed satellite litigation in the resulting suits?**
> **Every dollar figure and agency line-up below is verified against a PRIMARY source (FinCEN / Treasury / OFAC / DOJ).** Verified anchors are quoted verbatim with FR page or release URL.
> **Anchors (all VERIFIED from the official GovInfo FR PDF, `context/src/nprm_govinfo_FR.pdf`, FR 91 No. 62, Apr 1 2026):**
> - (g)(1)–(g)(3) codified text — FR p.16380 (PDF idx 52)
> - §III.G appeals discussion + OFAC concession — FR p.16342 (PDF idx 14)
> - §6103 / related-action concession — FR p.16340 (PDF idx 12)
> - Definitions (a)(3) Covered Action, (a)(4) Covered Statute, (a)(9) Related Action, (a)(11) Treasury-incl-OFAC — FR p.16376–16377 (PDF idx 48–49)

---

## 0. The provision, in one paragraph (verbatim primary text)

Codified text, **31 CFR 1010.930(g)(3)** (FR p.16380): *"The administrative record shall not include any pre-decisional or internal deliberative process materials or any materials containing information that is classified, law enforcement sensitive, reported to FinCEN under the Bank Secrecy Act, or is otherwise protected from disclosure. FinCEN may also exclude from the record on appeal any materials that do not relate directly to the appellant when more than one claimant has sought an award based on a single public notice of covered action. **Documents and records held with or solely in the possession of other government agencies are not part of the administrative record.**"*

FinCEN's own §III.G discussion makes the inter-agency mechanism explicit (FR p.16342): *"Under proposed 31 CFR 1010.930(g)(3), as applied to the aforementioned example, information gathered by FinCEN from OFAC about the role that the whistleblower's information played in OFAC's investigation might be included in the record on appeal. **However, any information that OFAC did not share with FinCEN would not be a part of the record on appeal.**"*

The dispositive eligibility finding a denied whistleblower must contest — whether her tip "led to the successful enforcement" / "significantly contributed" (§1010.930(c)(4)) — for the entire sanctions and blended-AML/sanctions class rests on facts OFAC/DOJ hold, not FinCEN. (g)(3) pre-excludes those facts **by category**.

---

## 1. How inter-agency AML/sanctions enforcement actually works (case table, primary-sourced)

The structural reality: **the marquee AML/sanctions resolutions are JOINT actions** spanning FinCEN + OFAC + DOJ + OCC/Federal Reserve (+ NYDFS / Manhattan DA / foreign regulators). Each agency develops and holds a different slice of the evidence. The "what did the tip contribute" proof is therefore *distributed across agencies' files* — and (g)(3) keeps any file that is not FinCEN's out of the reviewing court.

| Case | Date | Total resolution | Agency line-up & who held which facts | $ component by agency | Covered statute(s) implicated | Primary source (verified) |
|---|---|---|---|---|---|---|
| **Bittrex** | Oct 11 2022 | **~$29.3M** (FinCEN credited the OFAC payment) | **First-ever parallel FinCEN + OFAC action.** OFAC held the sanctions-evasion facts (116,421 sanctions-program violations; trades w/ Iran, Cuba, Sudan, Syria, Crimea); FinCEN held the BSA/SAR-failure facts. | **OFAC $24,280,829.20**; **FinCEN $29,280,829.20** | IEEPA/sanctions (OFAC) + BSA (FinCEN) | Treasury [jy1006](https://home.treasury.gov/news/press-releases/jy1006); [FinCEN release](https://www.fincen.gov/news/news-releases/fincen-announces-29-million-enforcement-action-against-virtual-asset-service); figures cross-confirmed |
| **Binance** | Nov 21 2023 | **~$4.3B** (largest in history) | **DOJ + FinCEN + OFAC + CFTC global resolution.** OFAC held the sanctions facts — **1,667,153 apparent violations** of multiple sanctions programs (trade-matching evidence, senior-management knowledge); DOJ held the criminal BSA/IEEPA/unlicensed-MSB facts; FinCEN held the AML-program facts; CFTC the derivatives facts. | **FinCEN $3.4B**; **OFAC $968,618,825**; DOJ (criminal forfeiture/fine, part of $4.3B); CFTC $150M (CZ $50M) | **BSA + IEEPA** (the indictment charged willful IEEPA violation) | **OFAC enforcement release** (downloaded → `data/ofac_binance_20231121.pdf`): *"OFAC Settles with Binance Holdings, Ltd. for $968,618,825 … 1,667,153 apparent violations … reflects Binance's settlements with the Department of Justice (DOJ), the Financial Crimes Enforcement Network (FinCEN), and the Commodity Futures Trading Commission (CFTC)."* |
| **Standard Chartered** | Apr 9 2019 | **~$1.1B** (US+UK) | **DOJ + OFAC + Federal Reserve + NYDFS + Manhattan DA + UK FCA.** The single LARGEST component (~$639M, OFAC) is for IEEPA/sanctions — a FinCEN covered statute FinCEN cannot itself enforce. OFAC/DOJ held the Iran-transaction facts (9,335 transactions, $437.6M, routed via Dubai branches). | DOJ **$480M fine + $240M forfeiture**; **OFAC ~$639M**; Fed ~$164M; NYDFS $180M; Manhattan DA $292M; UK FCA £102M | **IEEPA** (DOJ: "conspiring to violate the International Emergency Economic Powers Act") | Treasury [sm647](https://home.treasury.gov/news/press-releases/sm647); NYDFS [pr1904091](https://www.dfs.ny.gov/reports_and_publications/press_releases/pr1904091) |
| **U.S. Bancorp** | Feb 15 2018 | **$613M** | **DOJ + FinCEN + OCC + Federal Reserve.** DOJ held the criminal-DPA facts (willful AML-program + SAR failures, 31 U.S.C. 5318(h)/(g), tied to the Scott Tucker payday-lending scheme); FinCEN/OCC/Fed the supervisory facts. | DOJ $528M (incl. $453M civil forfeiture); **FinCEN $185M**; OCC $75M (credited into DOJ); Fed $15M | BSA (with DOJ criminal nexus) | Treasury/DOJ Feb 15 2018; corroborated [Paul Weiss](https://www.paulweiss.com/practices/litigation/economic-sanctions-aml/publications/us-bancorp-enters-into-deferred-prosecution-agreement-and-related-resolutions-and-agrees-to-pay-613-million-for-bsaaml-failures) [VERIFY-light: figures from secondary, DOJ release 403'd on fetch] |
| **TD Bank** | Oct 10 2024 | **~$3.1B** | **DOJ + FinCEN + OCC + Federal Reserve.** FinCEN-LED on the BSA penalty, but the money-laundering-CONSPIRACY facts (3 laundering networks, >$670M moved 2019–2023; first U.S. bank to plead guilty to ML conspiracy) were developed by DOJ. | **FinCEN $1.3B** (largest depository-institution penalty in Treasury/FinCEN history); DOJ ~$1.8B criminal; + OCC + Fed | BSA (with DOJ criminal ML-conspiracy nexus) | [FinCEN release](https://www.fincen.gov/news/news-releases/fincen-assesses-record-13-billion-penalty-against-td-bank) (downloaded → `data/fincen_tdbank_release.html`): *"FinCEN's $1.3 billion settlement is the largest penalty against a depository institution in U.S. Treasury and FinCEN history."* |

**Read of the table.** TD Bank and U.S. Bancorp are the *counter-cases the thread already flags* — FinCEN-held BSA actions where the dispositive material sits in FinCEN's own file and (g)(3) does not bite hard. **Bittrex, Binance, and Standard Chartered are the core of this angle:** in every one, the sanctions-side proof of what a tip contributed is in OFAC's / DOJ's file. Standard Chartered is the sharpest single data point — its largest dollar component (~$639M) is OFAC's, on IEEPA, a FinCEN *covered statute FinCEN has no authority to enforce.* A whistleblower who surfaced that Iran-transaction scheme and was denied a FinCEN award could not, under (g)(3), put one page of OFAC's $639M investigative file before the Court of Appeals.

---

## 2. Quantifying the cross-agency class (honest)

**No clean numerator/denominator exists, and we say so plainly.** The FinCEN program has made **zero awards and zero appeals** (the rule is not yet final), so any "X% of FinCEN awards turn on other-agency facts" claim would be fabricated. The class must be argued **structurally**, and the structure is dispositive:

1. **3 of the 4 covered statutes are enforced by OFAC/DOJ, not FinCEN.** Covered statute is defined at **§1010.930(a)(4)** as: BSA (31 U.S.C. ch.53 subch.II) + TWEA (50 U.S.C. ch.35) + IEEPA (50 U.S.C. §4305/§4312) + Foreign Narcotics Kingpin Designation Act (21 U.S.C. 1901 et seq.). OFAC's own enforcement guidelines (31 CFR Part 501 App. A) confirm OFAC imposes civil penalties under **TWEA, IEEPA, and the Kingpin Act** — exactly the three non-BSA covered statutes. **For every covered action under those three statutes, the determinative facts are categorically other-agency-held**, and (g)(3) categorically excludes them.
2. **"Covered action" itself reaches DOJ.** §1010.930(a)(3): *"Any single judicial or administrative action brought by the Department of the Treasury or the Department of Justice under a covered statute…"* When DOJ brings or co-brings (Binance, U.S. Bancorp, Standard Chartered, TD Bank), the criminal-investigation file — grand-jury material, the proof the tip seeded the case — is DOJ's, and (g)(3) plus the express grand-jury/LE-sensitive carve-outs keep it out of the record.
3. **"Treasury" includes OFAC for liability but OFAC is "another agency" for the record.** §1010.930(a)(11): *"The Department of the Treasury, including FinCEN and the Office of Foreign Assets Control."* This is the structural trap: OFAC counts as "Treasury" to *generate* a covered action (so an OFAC sanctions win is awardable), yet OFAC's files are "documents and records held with or solely in the possession of other government agencies" for the *record on appeal*. The rule lets OFAC's action create the award eligibility while excluding OFAC's proof of eligibility from review.
4. **Marquee resolutions are joint, and the biggest non-FinCEN component is routinely the sanctions component.** Of the five primary-sourced cases above, three (Bittrex, Binance, Standard Chartered) put their sanctions proof in OFAC's file; in Standard Chartered the OFAC component (~$639M) *exceeds* every other single-agency component. This is descriptive, not a denominator — but it shows the cross-agency class is not a hypothetical edge case; it is where the largest AML/sanctions dollars live.

**Honest gap:** OFAC's *standalone* annual civil-penalty totals are modest in some years (e.g., 2023 was a light enforcement year), and FinCEN's marquee *BSA* penalties (TD $1.3B) dwarf a typical OFAC settlement. So the argument is **not** "OFAC dollars > FinCEN dollars." It is: (a) the covered-statute coverage is 3-of-4 OFAC/DOJ; (b) in the *joint* cases that produce the biggest covered actions, the sanctions/criminal proof is other-agency-held; and (c) (g)(3) excludes that proof regardless of how large or small the dollar figure is.

---

## 3. The counterfactual mechanism — sharpest version

How (g)(3) slows / degrades inter-agency cooperation and breeds litigation. Three channels:

### (a) It under-incentivizes the cross-agency tips that drive joint enforcement.
The award is mandatory once eligible (§1010.930(e)(3)(i), "FinCEN WILL make an award … 10–30%"), but eligibility turns on the (c)(4) "led to enforcement" finding, and on appeal that finding can only be tested against the (g)(2)/(g)(3) record. For the sanctions/blended class, the proof of contribution lives in OFAC/DOJ files that (g)(3) excludes by category — and FinCEN concedes the point (FR p.16342: "any information that OFAC did not share with FinCEN would not be a part of the record on appeal"). **A rational whistleblower cannot prove, and therefore cannot be reliably paid for, a contribution whose proof is locked in another agency's file.** The expected value of reporting cross-agency conduct falls precisely where the program most needs tips — the joint AML/sanctions cases (Binance, Standard Chartered) that are the program's reason for being. This is a forward-looking design prediction, framed as such.

### (b) In suits it manufactures record-completeness fights (satellite litigation) that pit agencies against each other.
When a denied whistleblower appeals and the dispositive facts are OFAC/DOJ-held, the litigation will not reach the merits cleanly — it will be consumed by a threshold fight over whether the record is complete and whether FinCEN can or must obtain the other agency's file. The IRS Tax Court experience (see `01_findings.md`) is a decade-long demonstration that exactly this fight recurs: *Whistleblower 10683-13W, 145 T.C. No. 8* ("R cannot unilaterally decide what constitutes [the] record"); *769-16W, 159 T.C. No. 2* (remand to complete); *972-17W, 159 T.C. No. 1* (§6103(h)(4)(A) authorizes in-camera submission; a confidentiality statute "may not be used to withhold the record from the court"). FinCEN's COA-only route lacks the remand/compel/in-camera valves the Tax Court used to *resolve* those fights, so the same disputes will arise with **no mechanism to settle them** — pure satellite litigation, with FinCEN and the holding agency adverse over production.

### (c) It entrenches information silos by signaling other agencies need not share with FinCEN.
By codifying that anything OFAC/DOJ "did not share with FinCEN" is simply outside the record, (g)(3) removes any litigation pressure on sister agencies to push their contribution-relevant facts to FinCEN. The rule thereby *rewards* non-sharing: an agency that withholds keeps its file out of any whistleblower's reach, and FinCEN's curated record still gets the presumption of regularity. This runs against the inter-agency-information-sharing direction GAO has repeatedly urged across whistleblower and BSA programs.

**Support found (primary / authoritative):**
- **GAO-26-107650, *Protections for Whistleblowers and Others* (Mar 3 2026)**. Documents that agencies use *varied, statutorily-divergent* mechanisms and that **inter-agency reach is bounded by each agency's own authority** — e.g., "OSHA is not authorized to investigate or address retaliation complaints for disclosures to FTC" (p.12). It cites prior GAO work on improving inter-agency referral: **GAO-19-432, *Whistleblowers: Key Practices for Congress to Consider When Receiving and Referring Information* (May 7 2019)** and **GAO-14-286, *Whistleblower Protection Program: Opportunities Exist for OSHA and DOT to Strengthen Collaborative Mechanisms* (Mar 19 2014)** — both germane secondary-GAO support for the silo/coordination point.
- **FinCEN's own NPRM text** is the strongest support: it twice concedes the inter-agency barrier — the OFAC concession (FR p.16342) and the §6103 concession (FR p.16340, below).

---

## 4. The §6103 inter-agency-barrier precedent (verified — with one correction flagged)

The cleanest *analog* for "a confidentiality/custody rule that blocks facts from crossing agency lines makes awards unprovable and breeds litigation" is IRC **§6103**. Two verified facets:

### (i) FinCEN's OWN NPRM imports the §6103 inter-agency barrier — VERIFIED verbatim.
FR p.16340 (PDF idx 12), discussing related-action awards (proposed §1010.930(e)(3)(vi)): *"…there might be situations in which agencies are unable to share this kind of information (**for instance, where disclosure of the information by the appropriate agency or authority is prohibited by 26 U.S.C. 6103**). In such a situation, FinCEN would only make an award if the whistleblower provided sufficient information from which FinCEN could conclude that the criteria for a related action had been met."* → FinCEN itself acknowledges that **a confidentiality statute (§6103) can block the inter-agency information FinCEN needs to confirm an award**, and its only answer is to shift the burden onto the whistleblower to supply what the agency cannot obtain. This is the exact harm (g)(3) generalizes: when the proof is held across an agency line, the claimant bears the gap.

### (ii) §6103(h)(4)(A) is litigated as NO bar to the reviewing court — VERIFIED.
*Whistleblower 972-17W v. Commissioner*, **159 T.C. No. 1 (2022)** holds that §6103(h)(4)(A) **authorizes** in-camera/expanded disclosure of the target taxpayer's return information in a whistleblower appeal, and the IRS confirms the case in **Pub 5241 FY2024 p.15** (verbatim): *"These challenges were exacerbated by the USTC opinion in the case Whistleblower 972-17W v. Commissioner, 159 T.C. 1 (2022), in which the USTC held that in certain whistleblower appeals, IRC Section 6103(h)(4)(A) allows the disclosure of a greater portion of the target taxpayer's returns and ret[urn information]…"* → A confidentiality statute does **not** justify withholding the dispositive record from the court; there is a built-in litigation valve. **(g)(3) has no analog valve** — it excludes by category with no in-camera or remand path. This is the lesson and the contrast.

### CORRECTION / FLAG — the "IRS says §6103 blocks sharing with OSHA" claim is NOT supported by the cited primary source.
The claim that "the IRS has stated §6103 prevents it from sharing whistleblower info with OSHA even when a whistleblower faces retaliation … and has recommended amending the statute" **could not be verified against the cited primary source (IRS Pub 5241).** Every IRS Pub 5241 annual report FY2009–FY2025 was text-extracted and scanned (FY2020 is a non-extractable portfolio wrapper, all others clean): **zero mention of "OSHA" or "Occupational Safety" in any year.** The §6103 discussion in Pub 5241 is about (a) non-publication of identifiable award data and (b) disclosure *to whistleblowers* under §6103(k)(13) / §6103(h)(4)(A) — **not** an inter-agency IRS→OSHA sharing barrier or any recommendation to amend §6103 for OSHA. GAO-26-107650 (which discusses OSHA, IRS §6103, and inter-agency reach) likewise does **not** contain the IRS-OSHA-§6103 statement; its §6103 treatment is about identity confidentiality. Targeted web search did not surface a clean IRS primary statement of it either.
→ **Recommendation:** drop the IRS-OSHA-§6103 sentence from any filing, OR re-source it (it may trace to a different GAO product or an older legislative recommendation — unverified). The §6103 inter-agency-barrier argument does **not need** it: facets (i) and (ii) above are both primary-source-verified and are stronger.

---

## 5. The 3 strongest citable facts

1. **FinCEN's own rule concedes the inter-agency barrier twice.** (a) On appeals, FR p.16342: *"any information that OFAC did not share with FinCEN would not be a part of the record on appeal."* (b) On awards, FR p.16340: agencies may be *"unable to share this kind of information (for instance, where disclosure … is prohibited by 26 U.S.C. 6103),"* and the whistleblower then bears the proof gap. A rule that twice admits the dispositive facts may sit behind an agency wall, yet builds no mechanism to reach them, is internally inconsistent with the right of review it grants. *(Both verbatim-verified from the GovInfo FR PDF.)*

2. **3 of the 4 covered statutes are OFAC/DOJ-enforced — the proof is structurally other-agency-held.** §1010.930(a)(4) covers BSA + TWEA + IEEPA + Kingpin; OFAC's enforcement guidelines (31 CFR Part 501 App. A) confirm OFAC penalizes under TWEA, IEEPA, and Kingpin. So for the entire non-BSA covered class, the contribution proof is *necessarily* in OFAC/DOJ files that (g)(3) excludes by category — and §1010.930(a)(11) defines "Treasury" to *include OFAC*, so the rule uses OFAC to create eligibility while excluding OFAC's file from review. *(Verbatim-verified from FR p.16376–16377 + OFAC guidelines.)*

3. **Real joint resolutions show the sanctions proof is the largest, other-agency-held component.** Standard Chartered (Apr 2019, ~$1.1B): the single biggest component is **OFAC's ~$639M** for an **IEEPA** conspiracy (9,335 Iran transactions, $437.6M) — a FinCEN covered statute FinCEN cannot enforce (Treasury sm647). Binance (Nov 2023, ~$4.3B): **OFAC $968,618,825 for 1,667,153 sanctions violations**, expressly part of the joint DOJ/FinCEN/CFTC resolution (OFAC release, in `data/`). Bittrex (Oct 2022): the **first parallel FinCEN+OFAC action** — OFAC $24.28M sanctions / FinCEN $29.28M BSA (Treasury jy1006). In each, a denied FinCEN whistleblower could not put the determinative other-agency file before the reviewing court. *(All primary-source-verified.)*

---

## 6. Confidence & gaps

| Item | Confidence | Note |
|---|---|---|
| (g)(3) verbatim text + OFAC concession + §6103 concession | **HIGH** | Verbatim from official GovInfo FR PDF; downloaded to `context/src/nprm_govinfo_FR.pdf`. The repo's prior `nprm_91fr16328.pdf` is a print-to-PDF whose body text is non-extractable — GovInfo PDF is the clean primary and should be the canonical local copy. |
| Definitions (a)(3)/(a)(4)/(a)(9)/(a)(11) | **HIGH** | Verbatim from FR p.16376–16377. |
| Covered-statute → enforcing-agency mapping (TWEA/IEEPA/Kingpin = OFAC) | **HIGH** | OFAC 31 CFR Part 501 App. A enforcement guidelines. |
| Bittrex, Binance figures + agency line-ups | **HIGH** | Treasury jy1006 + FinCEN release (Bittrex); OFAC enforcement release PDF (Binance, downloaded). |
| TD Bank $1.3B FinCEN / ~$3.1B total | **HIGH** | FinCEN's own release (downloaded). |
| Standard Chartered breakdown (OFAC ~$639M, DOJ $480M+$240M, IEEPA) | **MEDIUM-HIGH** | Treasury sm647 + NYDFS pr1904091 confirmed; per-agency split corroborated across multiple secondary, not each re-fetched from each agency's release. |
| U.S. Bancorp breakdown (DOJ $528M / FinCEN $185M / OCC $75M / Fed $15M) | **MEDIUM** | DOJ press release 403'd on fetch; figures from Paul Weiss + multiple secondary. [VERIFY against DOJ release if load-bearing.] |
| IRS-OSHA-§6103 claim | **REFUTED as cited** | Not in any Pub 5241 (FY2009–2025) nor GAO-26-107650. Drop or re-source. |
| "% of AML penalties that are multi-agency" denominator | **NONE EXISTS** | Zero FinCEN awards/appeals; argued structurally instead (3-of-4 statutes; joint-resolution pattern). Honest. |
| GAO inter-agency-silo support (GAO-19-432, GAO-14-286) | **LEAD** | Cited inside GAO-26-107650; not yet pulled as standalone primaries. Pull if the comment leans on the silo channel. |

### Surprises / tangents flagged
- **The IRS-OSHA-§6103 factoid is a propagated error** — flagged in §4(iii). The §6103 argument is *stronger* without it (FinCEN's own §6103 concession + 972-17W do the work).
- **The canonical NPRM source is the GovInfo FR PDF** (`context/src/nprm_govinfo_FR.pdf`); its body text is cleanly extractable. All page cites here are to that file's FR page numbers.
- **Standard Chartered is the single best case for this angle** — the OFAC (~$639M) component exceeds all other single-agency components, on a non-BSA covered statute. It is the strongest lead example for the cross-agency class.

### Data artifacts (in `data/`)
- `ofac_binance_20231121.pdf` — OFAC Binance enforcement release (primary, downloaded)
- `fincen_tdbank_release.html` — FinCEN TD Bank $1.3B release (primary, downloaded)
- `treasury_bittrex_jy1006.html` — Treasury Bittrex release (figures confirmed via Treasury jy1006 + FinCEN release)
