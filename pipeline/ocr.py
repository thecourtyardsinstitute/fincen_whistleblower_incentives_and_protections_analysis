"""Shared OCR fallback logic.

Single canonical decision function (should_ocr) plus a single easyocr
singleton (get_easyocr_reader). Every agency that needs OCR MUST use these.

Threshold rationale
-------------------
The threshold below is per-page: any PDF page with fewer than
`MIN_CHARS_PER_PAGE` characters of text-layer content is treated as scanned
(or broken-CMap) and routed through easyocr.

100 chars/page was chosen after hands-on inspection of the small-N samples
across all five agencies (SEC: 13 PDFs, CFTC: 12 PDFs, DOL: 14 PDFs, IRS: 8
PDFs). The smallest first-page char count from a known-good born-digital
decision was ~400 (the 1-page "ORDER APPROVING WITHDRAWAL OF CLAIM" template
in DOL). A genuinely scanned PDF returns 0 chars. A broken-CMap PDF (SEC's
final-order-07302025.pdf) returned 45 chars of shifted-ASCII gibberish.

100 chars sits in a wide no-mans-land between the two: ≥4x lower than the
smallest good page (so we don't false-positive on terse orders) and ≥2x
higher than the broken-CMap case (so we still trigger on it).

If a future PDF returns 50-99 chars and IS in fact text-layer (i.e. we
false-positive OCR on it), bump this constant up to 50 — the marginal cost is
~3s of OCR per false-positive page; we OCR conservatively, never aggressively.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .logging_config import get_logger

log = get_logger(__name__)

# Per-page character threshold below which OCR is triggered.
# See module docstring for calibration rationale.
MIN_CHARS_PER_PAGE = 100

# DPI for rasterizing PDF pages before OCR.
# 200 DPI matches what easyocr was originally calibrated against in our small-N
# tests and is a good speed/quality tradeoff. Higher (300+) gives marginal
# accuracy gains at 2x time cost.
OCR_DPI = 200

# Module-level singleton; loading easyocr's English model takes ~3s and
# consumes ~64MB. Sharing across agencies prevents redundant loads.
_easyocr_reader: Any = None

# GPU acceleration for easyocr. Requires CUDA-enabled torch
# (install via `uv pip install torch --index-url https://download.pytorch.org/whl/cu124`).
# Falls back to CPU automatically if CUDA isn't available at runtime.
_USE_GPU = True


def should_ocr(text: str, page_count: int, *, threshold_per_page: int = MIN_CHARS_PER_PAGE) -> bool:
    """Return True if a PDF should be re-extracted via OCR.

    The decision is at document level: total stripped text length divided by
    page_count is compared against `threshold_per_page`. This matches the
    rationale documented in this module's docstring.

    For per-page granularity (extract text page-by-page and OCR individual
    pages below threshold), the caller should compute their own per-page
    check and use this function's threshold constant.
    """
    if page_count <= 0:
        return False
    density = len(text.strip()) / page_count
    return density < threshold_per_page


def get_easyocr_reader() -> Any:
    """Return a process-wide easyocr.Reader singleton (lazy-loaded).

    Loads on first call; subsequent calls return the same instance.
    Importing easyocr is itself heavy (~2s) so we defer the import too.

    Raises RuntimeError with a clear message if easyocr is not installed —
    we do NOT silently fall back to "no OCR" because that would let scanned
    PDFs through with empty text.
    """
    global _easyocr_reader
    if _easyocr_reader is None:
        try:
            import easyocr  # noqa: PLC0415
        except ImportError as exc:
            raise RuntimeError(
                "easyocr is not installed in the active environment — "
                "OCR fallback unavailable. Install with `uv add easyocr`."
            ) from exc
        # Detect CUDA availability so we don't hard-fail on systems without GPU.
        try:
            import torch  # noqa: PLC0415
            gpu_available = bool(_USE_GPU and torch.cuda.is_available())
        except ImportError:
            gpu_available = False
        log.info("ocr_reader_loading", gpu=gpu_available)
        _easyocr_reader = easyocr.Reader(["en"], gpu=gpu_available, verbose=False)
        log.info("ocr_reader_loaded", gpu=gpu_available)
    return _easyocr_reader


def ocr_pdf_page(page: Any, *, dpi: int = OCR_DPI) -> str:
    """Render one PyMuPDF page at `dpi` and return its OCR'd text.

    The caller is responsible for opening/closing the PDF. We accept a
    fitz/pymupdf `Page` object and return the OCR'd text directly.
    Raises on OCR failure — caller must handle, decide whether to mark
    needs_review, etc. We do NOT swallow OCR errors silently.
    """
    reader = get_easyocr_reader()
    pix = page.get_pixmap(dpi=dpi)
    png_bytes = pix.tobytes("png")
    lines = reader.readtext(png_bytes, detail=0, paragraph=True)
    return "\n".join(lines)
