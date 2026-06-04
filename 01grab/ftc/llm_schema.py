"""FTC -- Pydantic schema for LLM-augmented extraction of FTC case-detail pages.

FTC sample set is HTML pages + CSV rows, NOT PDFs. The LLM-extraction
input is generalized here -- FTC HTML samples pass `html_content` instead
of pdf_path; CSV rows are already structured and don't need LLM.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


FtcSource = Literal["html", "csv_merger", "csv_nonmerger", "csv_civil_penalty"]
FtcCaseStatus = Literal["Pending", "Closed"]
FtcBureau = Literal[
    "Bureau of Competition", "Bureau of Consumer Protection", "Both", "Unknown",
]
FtcCaseType = Literal[
    "competition", "consumer_protection", "privacy",
    "merger", "civil_penalty", "unknown",
]


class FtcCaseDocLLM(BaseModel):
    """One linked-document entry from field--name-field-document-multi."""

    model_config = ConfigDict(extra="forbid")

    document_label: str = Field(...)
    pdf_url: str = Field(...)
    pdf_size_bytes: int | None = Field(None)


class FtcCaseLLM(BaseModel):
    """One row per FTC enforcement case (HTML page or CSV row)."""

    model_config = ConfigDict(extra="forbid")

    source: FtcSource = Field(...)
    source_url: str = Field(...)
    slug: str | None = Field(None)

    matter_number: str | None = Field(
        None,
        description=(
            "Normalized matter number: collapse whitespace AND dashes. "
            "May be None when not present on the page."
        ),
    )
    matter_number_raw: str | None = Field(None)
    docket_number: str | None = Field(None)

    case_name: str | None = Field(None)
    defendants_long_title: str | None = Field(None)

    case_status: FtcCaseStatus | None = Field(None)
    enforcement_type: str | None = Field(None)
    federal_court: str | None = Field(None)

    bureau: FtcBureau = Field(...)
    case_type: FtcCaseType = Field(...)

    filing_date: str | None = Field(None)
    filing_date_source: Literal[
        "html_meta_article_published",
        "csv_matter_enforcement_date",
    ] | None = Field(
        None,
        description="Provenance of filing_date for downstream merge precedence. None if no date extracted.",
    )
    fiscal_year: int | None = Field(None)
    industry: str | None = Field(None)

    tags_json: list[dict[str, str]] = Field(default_factory=list)
    press_release_url: str | None = Field(None)
    press_release_title: str | None = Field(None)

    documents: list[FtcCaseDocLLM] = Field(default_factory=list)

    evidence_quotes: dict[str, str] = Field(default_factory=dict)
    parse_warnings: list[str] = Field(default_factory=list)
    needs_review: bool = Field(False)
