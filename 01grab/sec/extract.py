"""SEC PDF extraction.

Canonical path: PyMuPDF -> per-page text. ONE allowed fallback: easyocr,
triggered per-page when PyMuPDF returns suspiciously little text (silent
extraction failure or broken CMap).

The known broken-CMap case (final-order-07302025.pdf, 45 chars on 1
page of shifted-ASCII gibberish): caught by the per-page char threshold (45 <
100) and additionally by `_looks_like_broken_cmap()`.

Per-page char threshold (`pipeline.ocr.MIN_CHARS_PER_PAGE = 100`) is shared
across all agencies and documented in pipeline/ocr.py.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz  # PyMuPDF

from pipeline.logging_config import get_logger
from pipeline.ocr import MIN_CHARS_PER_PAGE, ocr_pdf_page

log = get_logger(__name__)


@dataclass
class PageExtraction:
    page_index: int                     # 0-based
    text: str
    method: str                         # 'pymupdf' or 'easyocr'
    char_count: int
    image_count: int


@dataclass
class ExtractionResult:
    path: Path
    page_count: int
    pages: list[PageExtraction]
    raw_text: str                       # concatenation of pages separated by \f
    cover_page_text: str                # just page 1
    extraction_method: str              # 'pymupdf' or 'pymupdf+easyocr'
    warnings: list[str] = field(default_factory=list)

    @property
    def total_chars(self) -> int:
        return sum(p.char_count for p in self.pages)


def _looks_like_broken_cmap(text: str) -> bool:
    """Heuristic for broken CMap font encoding where digits/letters render
    as shifted-ASCII gibberish, e.g. '3 F G F S F O D F  / P' which is
    '2 E F E R E N C E / N o' under a -1 shift.

    Signature: short text dominated by spaced single letters/digits.

    Thresholds (text length < 400, alternating-token count >= 5) are
    empirical, calibrated against a hand-verified sample of SEC orders. The
    broken-CMap page in `final-order-07302025.pdf` produces 45 chars of
    single-letter output; the smallest valid text-layer page in that sample is
    ~600 chars of dense prose. The 400-char ceiling is set conservatively to
    avoid classifying terse but valid orders as broken.
    """
    if len(text.strip()) > 400:
        return False
    # Pattern: >=5 alternating "letter space" groups
    if re.search(r"(?:[A-Za-z0-9]\s){5,}", text):
        return True
    return False


def extract(pdf_path: Path, allow_ocr: bool = True) -> ExtractionResult:
    """Extract text from a SEC whistleblower PDF.

    Per-page strategy:
      1. Try PyMuPDF get_text("text").
      2. If page has < MIN_CHARS_PER_PAGE chars OR looks like broken CMap,
         AND allow_ocr=True, OCR the page raster via easyocr.

    Always returns the full text (best-effort). Pages where OCR was needed
    but unavailable (or failed) are recorded in `warnings` AND mark the
    document as needs-review at the caller. Never silently emits empty text
    without surfacing the reason.
    """
    doc = fitz.open(pdf_path)
    page_count = doc.page_count
    pages: list[PageExtraction] = []
    warnings: list[str] = []
    used_ocr = False

    try:
        for i in range(page_count):
            page = doc[i]
            text = page.get_text("text") or ""
            imgs = page.get_images()
            char_count = len(text.strip())

            needs_ocr_reasons = []
            if char_count < MIN_CHARS_PER_PAGE:
                needs_ocr_reasons.append(f"low_chars:{char_count}")
            if _looks_like_broken_cmap(text):
                needs_ocr_reasons.append("broken_cmap")

            if needs_ocr_reasons and allow_ocr:
                log.info(
                    "sec_ocr_page", path=str(pdf_path.name), page=i,
                    reasons=needs_ocr_reasons,
                )
                try:
                    ocr_text = ocr_pdf_page(page)
                except RuntimeError as e:
                    # easyocr not installed -- raise so the caller knows the
                    # pipeline is partially broken; don't quietly fall back.
                    raise
                except Exception as e:
                    # OCR failed on THIS page (corrupted raster, etc.) -- log
                    # explicitly and mark the warning so downstream code can
                    # set needs_review=True on the document row.
                    log.warning(
                        "sec_ocr_page_failed", path=str(pdf_path.name), page=i,
                        error=str(e),
                    )
                    warnings.append(f"ocr_failed_page_{i}:{type(e).__name__}:{e}")
                    pages.append(PageExtraction(
                        page_index=i, text=text, method="pymupdf",
                        char_count=char_count, image_count=len(imgs),
                    ))
                    continue
                pages.append(PageExtraction(
                    page_index=i, text=ocr_text, method="easyocr",
                    char_count=len(ocr_text.strip()), image_count=len(imgs),
                ))
                used_ocr = True
            else:
                if needs_ocr_reasons and not allow_ocr:
                    warnings.append(f"page_{i}_low_chars_ocr_disabled:{char_count}")
                pages.append(PageExtraction(
                    page_index=i, text=text, method="pymupdf",
                    char_count=char_count, image_count=len(imgs),
                ))
    finally:
        doc.close()

    raw_text = "\f".join(p.text for p in pages)
    extraction_method = "pymupdf+easyocr" if used_ocr else "pymupdf"

    return ExtractionResult(
        path=pdf_path,
        page_count=page_count,
        pages=pages,
        raw_text=raw_text,
        cover_page_text=pages[0].text if pages else "",
        extraction_method=extraction_method,
        warnings=warnings,
    )


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python extract.py <pdf_path>", file=sys.stderr)
        sys.exit(2)

    path = Path(sys.argv[1])
    allow_ocr = "--no-ocr" not in sys.argv
    result = extract(path, allow_ocr=allow_ocr)
    print(f"path={result.path}", file=sys.stderr)
    print(f"page_count={result.page_count}", file=sys.stderr)
    print(f"extraction_method={result.extraction_method}", file=sys.stderr)
    print(f"total_chars={result.total_chars}", file=sys.stderr)
    print(f"warnings={result.warnings}", file=sys.stderr)
    print("--- text ---")
    print(result.raw_text[:5000])
