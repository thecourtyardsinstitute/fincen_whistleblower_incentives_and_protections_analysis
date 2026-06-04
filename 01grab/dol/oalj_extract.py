"""PyMuPDF text extraction with easyocr fallback for scanned ALJ PDFs.

Uses the shared `pipeline.ocr.should_ocr` doc-level density check and the
shared `get_easyocr_reader` singleton so we don't reload easyocr per PDF
(reloading the model per scanned PDF costs ~3s each).

Returns an ExtractionResult per PDF.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import fitz

from pipeline.logging_config import get_logger
from pipeline.ocr import (
    MIN_CHARS_PER_PAGE,
    OCR_DPI,
    get_easyocr_reader,
    should_ocr,
)

log = get_logger(__name__)


@dataclass
class ExtractionResult:
    pdf_path: str
    page_count: int
    raw_text: str
    char_count: int
    extraction_method: str  # 'text' | 'ocr' | 'text+ocr_failed'
    needs_ocr: bool
    redaction_signals: dict[str, int]


def _count_redactions(text: str) -> dict[str, int]:
    """Counts of common ALJ-decision redaction markers."""
    return {
        "bracketed_redacted": len(re.findall(r"\[REDACTED\]", text, re.IGNORECASE)),
        "asterisk_runs":      len(re.findall(r"\*{4,}", text)),
        "underscore_runs":    len(re.findall(r"_{6,}", text)),
        "black_squares":      sum(text.count(c) for c in ("■", "█")),
        "xxxx_runs":          len(re.findall(r"X{6,}", text)),
        "confidential":       len(re.findall(r"\bCONFIDENTIAL\b", text, re.IGNORECASE)),
    }


def extract_text(pdf_path: Path) -> ExtractionResult:
    """Extract text from a single ALJ-decision PDF.

    Tries PyMuPDF native text first. If the doc fails the
    `pipeline.ocr.should_ocr` density check, falls back to easyocr on the
    whole document. OCR failures surface explicitly via the
    extraction_method='text+ocr_failed' marker (no silent empty text).
    """
    doc = fitz.open(pdf_path)
    try:
        pages_text = [page.get_text() for page in doc]
        page_count = doc.page_count
    finally:
        doc.close()

    raw = "\n".join(pages_text)
    needs_ocr_doc = should_ocr(raw, page_count, threshold_per_page=MIN_CHARS_PER_PAGE)

    method = "text"
    if needs_ocr_doc:
        try:
            raw = _ocr_pdf(pdf_path)
            method = "ocr"
        except Exception as exc:
            log.warning("ocr_failed", pdf=str(pdf_path), error=str(exc))
            method = "text+ocr_failed"

    return ExtractionResult(
        pdf_path=str(pdf_path),
        page_count=page_count,
        raw_text=raw,
        char_count=len(raw),
        extraction_method=method,
        needs_ocr=needs_ocr_doc,
        redaction_signals=_count_redactions(raw),
    )


def _ocr_pdf(pdf_path: Path) -> str:
    """OCR fallback for scanned PDFs (uses the shared easyocr singleton)."""
    reader = get_easyocr_reader()
    doc = fitz.open(pdf_path)
    chunks: list[str] = []
    try:
        for page in doc:
            pix = page.get_pixmap(dpi=OCR_DPI)
            png_bytes = pix.tobytes("png")
            results = reader.readtext(png_bytes, detail=0, paragraph=True)
            chunks.append("\n".join(results))
    finally:
        doc.close()
    return "\n\n".join(chunks)


def extract_to_dict(pdf_path: Path) -> dict[str, Any]:
    """Convenience wrapper: extract, return as dict."""
    return asdict(extract_text(pdf_path))


if __name__ == "__main__":
    import argparse
    import json

    from pipeline.logging_config import setup_logging
    setup_logging()

    p = argparse.ArgumentParser()
    p.add_argument("pdf_path", type=Path)
    args = p.parse_args()
    result = extract_text(args.pdf_path)
    summary = {
        "pdf_path": result.pdf_path,
        "page_count": result.page_count,
        "char_count": result.char_count,
        "extraction_method": result.extraction_method,
        "needs_ocr": result.needs_ocr,
        "redaction_signals": result.redaction_signals,
        "first_500_chars": result.raw_text[:500],
    }
    print(json.dumps(summary, indent=2))
