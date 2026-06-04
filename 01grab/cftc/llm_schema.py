"""CFTC -- Pydantic schemas for LLM-augmented extraction of CFTC orders.

Two models:
  - CftcOrderLLM     -- one doc-level row
  - CftcClaimantLLM  -- per-claimant for Class B/C aggregates (and singles)

Anchors:
- The JSON `results` field at whistleblower.gov is the canonical outcome ground
  truth ('Denied' / 'Granted' / 'Granted; Denied'). LLM should not re-derive.
- determination_number is a filename/header anchor (regex-best); LLM-extracted
  here for cross-validation and to fill in cases where filename has no det_num.
- 165.9 factors are CFTC's analog to SEC 21F-6.
- Class C aggregate PDFs (e.g., 2021-05-05 165.7(e)(2) PDF) have ~46 claimant
  sections -- emit one CftcClaimantLLM per section.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


CftcOutcome = Literal["awarded", "denied", "mixed"]
CftcFactorPresence = Literal["cited", "not_cited"]


class CftcClaimantLLM(BaseModel):
    """One row per CFTC claimant."""

    model_config = ConfigDict(extra="forbid")

    claimant_label: str = Field(
        ..., description="Verbatim claimant header.",
    )
    claimant_number: int | None = Field(
        None, ge=1,
        description="Numeric index when explicitly stated; >=1 for non-empty docs.",
    )
    outcome: CftcOutcome = Field(
        ...,
        description=(
            "Per-claimant outcome. CFTC JSON `results` gives the document-level "
            "outcome but in mixed orders each claimant has their own."
        ),
    )
    award_pct_low: float | None = Field(
        None, description="Bounty percent in [10, 30] per 17 CFR 165.5(a)(1).",
    )
    award_pct_high: float | None = Field(None)
    award_pct_redacted: bool = Field(
        False,
        description="TRUE if percent is redacted. Markers: 'Redacted', '***', OCR artifacts ('R5%'), blank ('% of monetary sanctions').",
    )
    award_dollar: float | None = Field(None)
    award_dollar_redacted: bool = Field(False)
    denial_reason: str | None = Field(
        None,
        description="Brief denial-reason summary for outcome=denied claimants.",
    )

    @model_validator(mode="after")
    def _pct_in_bounds(self) -> "CftcClaimantLLM":
        """Null out-of-range percents and flag as redacted (no raise)."""
        for attr in ("award_pct_low", "award_pct_high"):
            v = getattr(self, attr)
            if v is not None and not (10.0 <= v <= 30.0):
                object.__setattr__(self, attr, None)
                object.__setattr__(self, "award_pct_redacted", True)
        return self


class CftcOrderLLM(BaseModel):
    """One row per CFTC whistleblower determination order."""

    model_config = ConfigDict(extra="forbid")

    determination_number: str | None = Field(
        None,
        description=(
            "CFTC determination number in canonical YY-WB-NN form (e.g. '24-WB-09'). "
            "Class C aggregates have NO det_num -- set to None."
        ),
    )
    outcome: CftcOutcome = Field(
        ...,
        description="Canonical from JSON `results` mapping. Echo it; do not re-derive.",
    )
    claimant_count: int | None = Field(
        None, ge=0,
        description="Number of distinct claimants in this PDF.",
    )

    award_pct_low: float | None = Field(None)
    award_pct_high: float | None = Field(None)
    award_pct_redacted: bool = Field(False)
    award_dollar: float | None = Field(None)
    award_dollar_redacted: bool = Field(False)

    sanctions_collected: float | None = Field(None)
    sanctions_redacted: bool = Field(False)

    covered_action_reference: str | None = Field(None)

    factor_significance: CftcFactorPresence | None = Field(None)
    factor_assistance: CftcFactorPresence | None = Field(None)
    factor_law_enforcement: CftcFactorPresence | None = Field(None)
    factor_culpability: CftcFactorPresence | None = Field(None)

    factor_section_text: str | None = Field(
        None, description="Verbatim 165.9 factor-discussion block for grants. <=3000 chars.",
    )
    panel_members: str | None = Field(
        None,
        description="Semicolon-joined CFTC signatory names from the signature block.",
    )

    claimants: list[CftcClaimantLLM] = Field(
        ...,
        description="One entry per claimant section. Length matches claimant_count.",
    )

    evidence_quotes: dict[str, str] = Field(default_factory=dict)
    parse_warnings: list[str] = Field(default_factory=list)
    needs_review: bool = Field(False)

    @model_validator(mode="after")
    def _pct_in_bounds(self) -> "CftcOrderLLM":
        for attr in ("award_pct_low", "award_pct_high"):
            v = getattr(self, attr)
            if v is not None and not (10.0 <= v <= 30.0):
                object.__setattr__(self, attr, None)
                object.__setattr__(self, "award_pct_redacted", True)
        return self
