"""IRS -- Pydantic schema for LLM-augmented extraction of U.S. Tax Court opinions.

One model:
  - IrsOpinionLLM -- one row per Tax Court opinion PDF
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


IrsOpinionType = Literal["memorandum", "summary", "full", "order"]

IrsOutcome = Literal[
    "award_sustained", "award_modified", "award_denied",
    "dismissed", "settled", "remanded",
]

# Use None for "no suffix" to match the SQL schema (NULL allowed).
IrsDocketSuffix = Literal["W", "L", "R", "P", "S", "X"]


class IrsOpinionLLM(BaseModel):
    """One row per Tax Court opinion or TWLF-curated opinion PDF."""

    model_config = ConfigDict(extra="forbid")

    docket_number: str | None = Field(
        None,
        description=(
            "Primary docket from cover page in 'NNNNN-NNX' form. Anchored "
            "to the 'Docket No.' line in the first 1000 chars."
        ),
    )
    docket_suffix: IrsDocketSuffix | None = Field(
        None,
        description="Letter suffix from docket: W/L/R/P/S/X. None for unsuffixed (regular deficiency).",
    )
    is_multi_docket: bool = Field(False)
    secondary_docket: str | None = Field(None)

    petitioner_name: str | None = Field(
        None,
        description="Petitioner caption from the line after 'UNITED STATES TAX COURT'.",
    )

    judge_name: str | None = Field(None)
    filed_date: str | None = Field(
        None, description="ISO 8601 'YYYY-MM-DD' from 'Filed Month DD, YYYY'.",
    )

    opinion_type: IrsOpinionType | None = Field(
        None,
        description=(
            "From cite line on first ~400 chars. 'NNN T.C. No. N'->full; "
            "'T.C. Memo. YYYY-N'->memorandum; 'T.C. Summary Opinion YYYY-N'->summary; "
            "'ORDER'->order. None if uncertain."
        ),
    )

    outcome: IrsOutcome | None = Field(
        None,
        description="Coarse case outcome. None if unclear; do not guess.",
    )

    irc_sections_cited: list[str] = Field(default_factory=list)

    is_whistleblower: bool = Field(
        ...,
        description=(
            "TRUE iff this is a whistleblower case. Decision criteria: "
            "(a) docket has W suffix, OR (b) petitioner caption matches "
            "'WHISTLEBLOWER NNNN-NNW', OR (c) cover page top line is literal "
            "'WHISTLEBLOWER...'. FALSE for 7430/6038/245A cases."
        ),
    )

    redaction_count: int = Field(0, ge=0)
    has_section_6103_quote: bool = Field(False)

    twlf_holding_text: str | None = Field(None)

    evidence_quotes: dict[str, str] = Field(default_factory=dict)
    parse_warnings: list[str] = Field(default_factory=list)
    needs_review: bool = Field(False)
