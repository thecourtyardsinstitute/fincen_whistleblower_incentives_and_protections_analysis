# denial_category faithfulness spot-check (read of sample SEC orders)

Purpose: confirm the `sec_claimants.denial_category` buckets used as the comment's spine are faithful.

| claimant | DB category | order (read) | what the holding actually says |
|---|---|---|---|
| 1992 | original_information_failed | 2026-9 (Rel. 105166) | Denied as a **21F-4(c) "led-to" failure** ("did not provide information that led to the successful enforcement"; staff opened from a news article). Originality (21F-4(b)) only in fn 8. → label imprecise; really a led-to failure. |
| 1986 | no_nexus | 2026-15 (Claimant 2) | Denied as a **21F-4(c) "led-to" failure** (investigation opened by another tipster; tip ~1 yr later). **Also** recites the tip "appeared to be based on public sources." → label faithful; originality reasoning appears alongside. |

## Findings
1. **Aggregate is faithful:** both sampled denials are threshold **eligibility-gate** denials under
   21F-3(a)(3)/21F-4 — so the combined **663/798 = 83.1%** "originality/led-to gate" figure is sound.
2. **Sub-split is fuzzy:** the `no_nexus` (21F-4(c) "led-to") vs `original_information_failed`
   (21F-4(b) originality) boundary is NOT clean — the doctrines are intertwined and the SEC's coding
   can land a led-to failure in either bucket. → cite 83.1% as the combined figure; present 530/133
   as approximate.
3. **Supportive bonus:** the public-source/originality inquiry pervades the gate — it surfaces even in
   a "led-to" (no_nexus) denial (1986). Reinforces that the (a)(8) originality definition does real
   work across the eligibility analysis.

## Limitation
N=2 read (plus the 5 orders read during the engine audit, several of which were no_nexus/originality
denials and showed the same intertwining). A larger coded-sample read would tighten the 530/133 split,
but is unnecessary for the comment, which rests on the combined 83.1%.
