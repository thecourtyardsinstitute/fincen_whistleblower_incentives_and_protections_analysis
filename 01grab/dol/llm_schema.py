"""DOL -- Pydantic schema for LLM-augmented extraction of OALJ decisions.

OALJ scope: AMLA + SOX + CFPA + TFA + STAA + FRSA + ERA.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


OaljTribunal = Literal["ALJ", "ARB", "FEDERAL_COURT"]
OaljStatute = Literal["AMLA", "SOX", "CFPA", "TFA", "STAA", "FRSA", "ERA"]

# `unknown` is a valid OALJ outcome label (used when the heading + body don't
# match any specific classifier branch). It is NOT a default-mask -- it's an
# explicit "we couldn't classify" code distinguishable from missing data.
OaljOutcome = Literal[
    "settled", "withdrawn", "dismissed",
    "summary_decision_for_respondent",
    "decision_and_order", "remanded",
    "affirmed", "reversed", "vacated",
    "unknown",
]


class OaljDecisionLLM(BaseModel):
    """One row per OALJ decision PDF (or ARB review)."""

    model_config = ConfigDict(extra="forbid")

    decision_tribunal: OaljTribunal = Field(...)
    statute: OaljStatute | None = Field(
        None,
        description="Authoritative statute from caselist URL. None for cross-statute cases.",
    )

    case_number: str | None = Field(
        None,
        description="Normalized 'YYYY-STAT-NNNNN' format. Pad sequence to 5 digits.",
    )
    osha_case_number: str | None = Field(None)

    complainant: str | None = Field(None)
    respondent: str | None = Field(None)
    party_caption: str | None = Field(None)

    judge_name: str | None = Field(None)
    decision_date: str | None = Field(
        None, description="ISO 'YYYY-MM-DD' from 'Issue Date:' or 'Dated:' lines.",
    )
    fiscal_year: int | None = Field(None, ge=2000)

    decision_type: str | None = Field(None)
    decision_type_caselist: str | None = Field(None)

    outcome: OaljOutcome = Field(...)

    statutes_cited: list[OaljStatute] = Field(default_factory=list)

    remedy_reinstatement: bool = Field(False)
    remedy_back_pay: bool = Field(False)
    remedy_front_pay: bool = Field(False)
    remedy_attorney_fees: bool = Field(False)
    remedy_compensatory: bool = Field(False)
    remedy_punitive: bool = Field(False)

    arb_review_signal: bool = Field(False)

    evidence_quotes: dict[str, str] = Field(default_factory=dict)
    parse_warnings: list[str] = Field(default_factory=list)
    needs_review: bool = Field(False)
