"""SEC -- Pydantic schemas for LLM-augmented extraction of SEC whistleblower orders.

Two top-level models:
  - SecOrderLLM            -- one doc-level row
  - SecClaimantLLM         -- one row per claimant UNIT (joint = 1 row)

Always emit the per-claimant rows even for single-claimant orders (length-1 list).

Anti-hallucination guardrails:
- Distinguish absent vs redacted; redacted values set the matching *_redacted=True and value=None
- Joint claimants are ONE unit. NEVER split 50% bounty across two rows.
- The "50% of their joint award" phrase is a SPLIT direction, NOT a bounty percentage
- Award pct only valid in [10, 30] per statute; values outside that range are rejected as misparse
- Evidence quotes <=40 words per quote; if you can't quote you didn't extract
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


SecDocType = Literal[
    "award_single", "award_aggregate",
    "denial_single", "denial_aggregate",
    "mixed", "barring",
]

SecOutcome = Literal["awarded", "denied", "barred", "partially_awarded"]

SecDenialCategory = Literal[
    "no_nexus", "untimely", "frivolous_bar",
    "voluntary_failed", "original_information_failed", "other",
]


class SecClaimantLLM(BaseModel):
    """One claimant UNIT. Joint co-claimants share ONE row with is_joint_unit=True.

    The 50% split direction in joint orders ("pay each of them individually 50%
    of their joint award") is a payment instruction between joint members; it is
    NOT a bounty percentage. Do NOT set award_pct_low/high to 50 in those cases.
    """

    model_config = ConfigDict(extra="forbid")

    claimant_label: str = Field(
        ..., description="Verbatim claimant header (e.g. 'Claimant', 'Claimant 1', 'Joint Claimants').",
    )
    claimant_number: int | None = Field(
        None, description="Integer from 'Claimant N' / 'As to Claimant N'. None for unnumbered single or joint.",
    )
    is_joint_unit: bool = Field(
        False,
        description="TRUE only when two or more co-claimants are TREATED JOINTLY as a single whistleblower unit for award purposes.",
    )
    joint_member_count: int | None = Field(
        None, description="When is_joint_unit=True, the number of co-claimants (typically 2).",
    )

    outcome: SecOutcome | None = Field(
        None,
        description="'awarded' / 'denied' / 'barred' / 'partially_awarded'. None when unclear -- caller can mark needs_review.",
    )
    award_pct_low: float | None = Field(
        None,
        description="Bounty percent in [10, 30] per 17 CFR 240.21F-5. None if redacted (set award_pct_redacted=True).",
    )
    award_pct_high: float | None = Field(
        None, description="Upper bound when range stated. Often equals low.",
    )
    award_pct_redacted: bool = Field(
        False, description="TRUE if the award percent is masked via '***' / 'Redacted' / 'Reda\\ncted'.",
    )
    award_dollar: float | None = Field(
        None, description="Approximate dollar payout when stated.",
    )
    award_dollar_redacted: bool = Field(False)
    award_dollar_basis: str | None = Field(
        None, description="Raw phrase capturing the basis ('approximately $400,000').",
    )

    denial_category: SecDenialCategory | None = Field(None)
    denial_reason_text: str | None = Field(
        None, description="Substantive denial-reasoning paragraph (<=1500 chars).",
    )

    factor_section_text: str | None = Field(None, description="Verbatim 21F-6 factor block (<=3000 chars).")
    factor_significance_present: bool = Field(False)
    factor_assistance_present: bool = Field(False)
    factor_law_enforcement_present: bool = Field(False)
    factor_internal_compliance_present: bool = Field(False)
    factor_culpability_present: bool = Field(False)
    factor_delay_present: bool = Field(False)
    factor_interference_present: bool = Field(False)

    @model_validator(mode="after")
    def _pct_in_statutory_bounds(self) -> "SecClaimantLLM":
        """If a percent value lies outside [10, 30], null it out and flag as redacted.

        Replaces the prior raise-ValueError pattern which made joint-split
        misreads (50%) fatal. Routes them to 'we don't know' instead.
        """
        for attr in ("award_pct_low", "award_pct_high"):
            v = getattr(self, attr)
            if v is not None and not (10.0 <= v <= 30.0):
                object.__setattr__(self, attr, None)
                object.__setattr__(self, "award_pct_redacted", True)
        return self


class SecOrderLLM(BaseModel):
    """One row per SEC whistleblower order PDF."""

    model_config = ConfigDict(extra="forbid")

    release_number: str | None = Field(
        None,
        description="Securities Exchange Act release number ('Release No. NNNNN'). Digits only.",
    )
    file_number: str | None = Field(
        None, description="SEC file number from 'File No. YYYY-NN'.",
    )
    reference_number: str | None = Field(
        None,
        description="Aggregate-denial reference number 'Reference No. NNNNNNNN' (date stamp, not a release).",
    )

    doc_type: SecDocType = Field(
        ...,
        description=(
            "Granular SEC doc type from the listing label. "
            "award_single='Award Order'; award_aggregate='Award Orders'; "
            "denial_single='Denial Order'; denial_aggregate='Denial Orders'; "
            "mixed='Award and Denial Order(s)'; barring='Order Barring Claimant'."
        ),
    )
    total_claimant_count_in_doc: int = Field(
        ..., ge=1, description="Number of distinct claimant UNITS. Joint co-claimants = 1.",
    )
    awarded_claimant_count: int = Field(0, ge=0)
    denied_claimant_count: int = Field(0, ge=0)
    joint_claimant_unit: bool = Field(False)

    aggregate_award_pct_low: float | None = Field(None)
    aggregate_award_pct_high: float | None = Field(None)
    aggregate_award_pct_redacted: bool = Field(False)
    aggregate_award_dollar: float | None = Field(None)
    aggregate_award_dollar_redacted: bool = Field(False)
    total_sanctions_collected: float | None = Field(None)
    total_sanctions_redacted: bool = Field(False)

    has_related_action: bool = Field(False)
    related_action_description: str | None = Field(None)
    covered_action_count: int = Field(0, ge=0)

    claimants: list[SecClaimantLLM] = Field(
        ...,
        description="One entry per claimant UNIT. Length MUST equal total_claimant_count_in_doc.",
    )

    evidence_quotes: dict[str, str] = Field(
        default_factory=dict,
        description="Verbatim quote (<=40 words) for each non-null field.",
    )
    parse_warnings: list[str] = Field(default_factory=list)
    needs_review: bool = Field(False)

    @model_validator(mode="after")
    def _agg_pct_in_bounds(self) -> "SecOrderLLM":
        for attr in ("aggregate_award_pct_low", "aggregate_award_pct_high"):
            v = getattr(self, attr)
            if v is not None and not (10.0 <= v <= 30.0):
                object.__setattr__(self, attr, None)
                object.__setattr__(self, "aggregate_award_pct_redacted", True)
        return self
