"""
Step 3 — does the award->more-redaction effect survive controls?

DESIGN (why these choices):
  DV            : redaction_count per CFTC order (count; var=890 >> mean=22 => over-
                  dispersed => Negative Binomial, NOT Poisson).
  exposure      : page_count, entered as a log-OFFSET. This makes the model about the
                  RATE of redactions per page, so we are NOT just rediscovering "award
                  orders are longer." (Robustness: char_count offset.)
  key regressor : has_award (1 if the order pays >=1 claimant).
  control       : n_claimants — MORE awardees mechanically means MORE identities to
                  redact. This is THE confound; if has_award survives it, the effect is
                  not "awards just have more people to anonymize."
  also reported : n_awarded as a continuous alternative to has_award.

INTERPRETATION: exp(beta_has_award) is an Incidence-Rate Ratio (IRR) — the multiplicative
effect of paying an award on the per-page redaction rate, holding claimant count fixed.
IRR>1 with p<.05 => award orders are redacted more per page even after controls.

SCOPE / HONESTY (descriptive, not causal):
  - CFTC-only (the redactions table has 0 SEC rows).
  - redaction_count = count of "Redacted" placeholder tokens (line-tokenized), a PROXY
    for severity that partly reflects formatting. It is NOT a field-level census of WHAT
    is hidden (that is the Step-4 augmentation).
  - N=148 orders, 45 with zero redactions. Small-N; report CIs, don't over-claim. A
    zero-inflated NB (ZINB) is a sensible robustness check (noted at end).

Run (statsmodels/pandas are not in the base env -> pull them ephemerally):
  uv run --with statsmodels --with pandas python context/threads/fincen_redaction_transparency/src/redaction_nb_model.py
Read-only over wb.db. Writes results to ../data/redaction_nb_model.txt.
"""
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

DB = Path(__file__).resolve().parents[4] / "02build" / "wb.db"
OUT = Path(__file__).resolve().parents[1] / "data" / "redaction_nb_model.txt"

con = sqlite3.connect(DB)
df = pd.read_sql_query(
    """
    SELECT o.source_id,
           o.redaction_count                         AS redactions,
           o.page_count                              AS pages,
           LENGTH(o.raw_text)                        AS chars,
           o.fiscal_year                             AS fy,
           (SELECT COUNT(*) FROM cftc_claimants cl
              WHERE cl.order_source_id = o.source_id) AS n_claimants,
           (SELECT COALESCE(SUM(cl.outcome='awarded'),0) FROM cftc_claimants cl
              WHERE cl.order_source_id = o.source_id) AS n_awarded
    FROM cftc_orders o
    """,
    con,
)
con.close()

df["has_award"] = (df["n_awarded"] > 0).astype(int)
df["log_pages"] = np.log(df["pages"].clip(lower=1))
df["log_chars"] = np.log(df["chars"].clip(lower=1))

lines = []


def emit(s=""):
    lines.append(str(s))
    print(s)


emit("=" * 72)
emit("STEP 3 — Negative-Binomial: redaction intensity vs award status (CFTC)")
emit("=" * 72)
emit(f"N orders = {len(df)} | award orders = {df.has_award.sum()} | "
     f"deny-only = {(df.has_award == 0).sum()} | zero-redaction orders = {(df.redactions == 0).sum()}")
emit(f"redaction_count: mean={df.redactions.mean():.1f} var={df.redactions.var():.1f} "
     f"(var/mean={df.redactions.var()/df.redactions.mean():.1f} -> NB, not Poisson)")
emit("")
emit("Descriptive (median redactions per page):")
for k, g in df.groupby("has_award"):
    emit(f"  has_award={k}: n={len(g):3d}  med red/page={ (g.redactions/g.pages).median():.2f}  "
         f"med pages={g.pages.median():.0f}  med claimants={g.n_claimants.median():.0f}")
emit("")


def fit_report(exog_cols, offset_col, label):
    X = sm.add_constant(df[exog_cols])
    # Poisson baseline (for dispersion contrast)
    pois = sm.GLM(df["redactions"], X, family=sm.families.Poisson(),
                  offset=df[offset_col]).fit()
    pearson_disp = pois.pearson_chi2 / pois.df_resid
    # Negative Binomial (NB2), alpha jointly estimated
    nb = sm.NegativeBinomial(df["redactions"], X, offset=df[offset_col]).fit(disp=0)
    emit("-" * 72)
    emit(f"MODEL: {label}")
    emit(f"  offset = {offset_col} (exposure)  |  Poisson Pearson dispersion = {pearson_disp:.1f} "
         f"(>>1 confirms NB)")
    emit(f"  NB alpha (overdispersion) = {nb.params.get('alpha', float('nan')):.3f}")
    emit(f"  {'term':<16}{'coef':>9}{'IRR=exp':>10}{'p':>9}   95% CI (IRR)")
    for term in X.columns:
        b = nb.params[term]
        p = nb.pvalues[term]
        lo, hi = nb.conf_int().loc[term]
        emit(f"  {term:<16}{b:>9.3f}{np.exp(b):>10.3f}{p:>9.3g}   "
             f"[{np.exp(lo):.3f}, {np.exp(hi):.3f}]")
    if "has_award" in X.columns:
        irr = np.exp(nb.params["has_award"])
        emit(f"  => holding claimant count fixed, paying an award multiplies the per-page "
             f"redaction rate by {irr:.2f}x (p={nb.pvalues['has_award']:.3g}).")
    emit("")
    return nb


# Primary: has_award + n_claimants, pages offset
fit_report(["has_award", "n_claimants"], "log_pages", "redactions ~ has_award + n_claimants, offset=log(pages)")
# Robustness 1: same, chars offset
fit_report(["has_award", "n_claimants"], "log_chars", "ROBUSTNESS chars-offset: ~ has_award + n_claimants, offset=log(chars)")
# Robustness 2: continuous n_awarded instead of binary
fit_report(["n_awarded", "n_claimants"], "log_pages", "ROBUSTNESS continuous: ~ n_awarded + n_claimants, offset=log(pages)")

emit("=" * 72)
emit("READING IT (for the comment):")
emit("  - If has_award IRR > 1 with p<.05 across specs, the award->redaction gap is NOT")
emit("    explained by document length (offset) or by number of identities (n_claimants).")
emit("  - That is the descriptive evidence that redaction tracks the PAY decision, the")
emit("    pattern Peirce & Uyeda flagged at the SEC.")
emit("CAVEATS to keep in the comment: CFTC-only; redaction_count is a severity PROXY, not")
emit("  a field census; N=148; descriptive not causal. Consider ZINB (45/148 zeros) as a")
emit("  further robustness check; Step-4 field-classification is what proves WHAT is hidden.")

OUT.write_text("\n".join(lines), encoding="utf-8")
print(f"\nWROTE {OUT}")
