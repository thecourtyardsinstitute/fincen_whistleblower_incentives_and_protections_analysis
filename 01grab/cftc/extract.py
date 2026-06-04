"""CFTC extract stage.

ONE canonical path (no fallback chain):
  1. PyMuPDF text extraction across all pages.
  2. If doc-level density < `MIN_CHARS_PER_PAGE`/page -> re-extract via easyocr.
  3. Count redaction markers (text patterns).

Threshold and OCR singleton come from `pipeline.ocr`. The OCR sidecar cache
is keyed by the PDF's SHA-256 hash (NOT mtime), so a `touch`-preserved rsync
that updates a PDF in place will invalidate the cache correctly.
"""

from __future__ import annotations

import io
import re
from pathlib import Path

import fitz  # PyMuPDF

from pipeline.logging_config import get_logger
from pipeline.ocr import (
    MIN_CHARS_PER_PAGE,
    OCR_DPI,
    get_easyocr_reader,
    should_ocr,
)
from pipeline.text_utils import sha256_file

log = get_logger(__name__)

# Per-pattern redaction counters. Order matters: more-specific patterns first.
_REDACTION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bRedacted\b", re.IGNORECASE), "text_placeholder"),
    (re.compile(r"\[(?:Redacted|REDACTED)\]"), "text_placeholder"),
    (re.compile(r"\((?:Redacted|REDACTED)\)"), "text_placeholder"),
    (re.compile(r"\*{3,}"), "text_placeholder"),
    (re.compile(r"_{5,}"), "text_placeholder"),
    (re.compile(r"[█▉▊▋▌▍▎▏]{2,}"), "unicode_block"),
]


def _pymupdf_text(doc: fitz.Document) -> str:
    return "\n".join(page.get_text("text") for page in doc)


def _ocr_text(doc: fitz.Document) -> tuple[str, list[int]]:
    """Render every page at OCR_DPI and OCR via easyocr.

    Returns (joined_text, failed_page_indices). Per-page OCR failures are
    surfaced via the failed-page list so the caller can set needs_review=True
    on the resulting row instead of silently swallowing them.
    """
    reader = get_easyocr_reader()
    chunks: list[str] = []
    failed: list[int] = []
    for page_num, page in enumerate(doc):
        try:
            pix = page.get_pixmap(dpi=OCR_DPI)
            png = pix.tobytes("png")
            import numpy as np
            from PIL import Image
            arr = np.array(Image.open(io.BytesIO(png)))
            fragments = reader.readtext(arr, detail=0)
            chunks.append(" ".join(fragments))
        except Exception as exc:
            log.warning(
                "cftc_ocr_page_failed",
                page=page_num + 1, error=str(exc)[:200],
            )
            failed.append(page_num)
            chunks.append("")
    return "\n".join(chunks), failed


def _count_redactions(text: str, *, source_id: str) -> tuple[int, list[dict]]:
    """Count text-pattern redaction markers. Returns (count, redaction rows)."""
    # 80 char context window: a single line of typical PDF text is ~70-90 chars;
    # 80 captures the redacted phrase plus the cue word on either side without
    # bleeding into adjacent paragraphs. Empirically tuned on a sample of CFTC
    # PDFs.
    ctx_window = 80
    # 500 char surrounding-text cap and 100 char raw-pattern cap are storage
    # bounds for the redactions table; the markers themselves are short so
    # this is rarely exercised.
    text_cap = 500
    pat_cap = 100

    redactions: list[dict] = []
    for pattern, rtype in _REDACTION_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            ctx_start = max(0, start - ctx_window)
            ctx_end = min(len(text), end + ctx_window)
            redactions.append({
                "agency": "CFTC",
                "source_id": source_id,
                "page_number": None,
                "redaction_type": rtype,
                "inferred_field": None,
                "bbox_x0": None, "bbox_y0": None,
                "bbox_x1": None, "bbox_y1": None,
                "surrounding_text": text[ctx_start:ctx_end].strip()[:text_cap],
                "raw_pattern": match.group()[:pat_cap],
            })
    return len(redactions), redactions


def _cache_path_for(pdf_path: Path) -> Path:
    """Sidecar cache path: <pdf>.ocr.txt (text) + <pdf>.ocr.sha256 (key)."""
    return pdf_path.with_suffix(pdf_path.suffix + ".ocr.txt")


def _cache_key_path_for(pdf_path: Path) -> Path:
    return pdf_path.with_suffix(pdf_path.suffix + ".ocr.sha256")


def _cache_load(pdf_path: Path, expected_sha: str) -> str | None:
    """Return the cached OCR text iff the cache key matches `expected_sha`.

    Returns None if either sidecar is missing or the hash differs (cache miss).
    """
    text_path = _cache_path_for(pdf_path)
    key_path = _cache_key_path_for(pdf_path)
    if not (text_path.exists() and key_path.exists()):
        return None
    cached_sha = key_path.read_text(encoding="utf-8").strip()
    if cached_sha != expected_sha:
        log.info(
            "cftc_ocr_cache_stale", pdf=pdf_path.name,
            cached_sha=cached_sha[:12], expected_sha=expected_sha[:12],
        )
        return None
    return text_path.read_text(encoding="utf-8")


def _cache_save(pdf_path: Path, sha: str, text: str) -> None:
    """Write the OCR text + the SHA that produced it.

    Cache write failures are logged at WARNING (they signal a disk problem
    the operator should know about) but do not crash extraction.
    """
    try:
        _cache_path_for(pdf_path).write_text(text, encoding="utf-8")
        _cache_key_path_for(pdf_path).write_text(sha, encoding="utf-8")
    except OSError as exc:
        log.warning(
            "cftc_ocr_cache_write_failed",
            pdf=str(pdf_path), error=str(exc),
        )


def extract_pdf(pdf_path: Path, *, force: bool = False) -> dict:
    """Extract a CFTC PDF using the canonical pipeline.

    Forces easyocr when the PyMuPDF text density falls below
    `MIN_CHARS_PER_PAGE` chars/page. If `force=True`, the sidecar cache is
    ignored even when its hash matches (used to re-run extraction when the
    extractor changes).
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)

    doc = fitz.open(pdf_path)
    page_count = doc.page_count
    raw_text = _pymupdf_text(doc)

    extraction_method = "pymupdf"
    failed_ocr_pages: list[int] = []

    if should_ocr(raw_text, page_count):
        pdf_sha = sha256_file(pdf_path)
        cached: str | None = None
        if not force:
            cached = _cache_load(pdf_path, pdf_sha)
        if cached is not None:
            raw_text = cached
            extraction_method = "pymupdf+easyocr"
            log.info(
                "cftc_ocr_cache_hit", pdf=pdf_path.name, chars=len(raw_text),
            )
        else:
            density = len(raw_text.strip()) / max(1, page_count)
            log.info(
                "cftc_ocr_triggered",
                pdf=pdf_path.name, pages=page_count,
                text_density_per_page=round(density, 1),
            )
            ocr_text, failed_ocr_pages = _ocr_text(doc)
            raw_text = ocr_text
            extraction_method = "pymupdf+easyocr"
            _cache_save(pdf_path, pdf_sha, raw_text)

    doc.close()

    source_id = pdf_path.stem
    redaction_count, redactions = _count_redactions(raw_text, source_id=source_id)

    log.info(
        "cftc_extract_complete",
        pdf=pdf_path.name, pages=page_count, chars=len(raw_text),
        method=extraction_method, redaction_count=redaction_count,
    )
    return {
        "raw_text": raw_text,
        "page_count": page_count,
        "extraction_method": extraction_method,
        "redaction_count": redaction_count,
        "redactions": redactions,
        "failed_ocr_pages": failed_ocr_pages,
    }


if __name__ == "__main__":
    import sys
    p = Path(sys.argv[1] if len(sys.argv) > 1 else "01grab/cftc/pdfs/No._24-WB-09.pdf")
    r = extract_pdf(p)
    print(f"method={r['extraction_method']}")
    print(f"pages={r['page_count']} chars={len(r['raw_text'])}")
    print(f"redaction markers: {r['redaction_count']}")
    print(f"failed_ocr_pages: {r['failed_ocr_pages']}")
    print("---first 1000 chars---")
    print(r["raw_text"][:1000])
