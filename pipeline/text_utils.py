"""Shared text + filesystem helpers used by every agency.

Single source of truth for:
  - normalize_filename: sanitize a string for use as an on-disk filename
  - sha256_file: hash a file's bytes
  - mtime_or_zero: stat().st_mtime with a None-safe default
  - normalize_dashes: replace unicode dashes with ASCII hyphens
  - federal_fiscal_year: federal FY (Oct 1 - Sep 30) from a date

All five agencies' code MUST use these. Per-agency duplicates are deleted.
"""

from __future__ import annotations

import hashlib
import re
from datetime import date
from pathlib import Path

# Forbidden filename chars on Windows + most POSIX expectations.
# The \x00-\x1f range covers control characters that break some filesystems.
_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def normalize_filename(source: str, *, suffix: str = "") -> str:
    """Return a filesystem-safe filename derived from `source`.

    Steps:
      1. Replace any forbidden char (`<>:"/\\|?*` and control chars) with `_`.
      2. Collapse whitespace + repeated underscores to a single `_`.
      3. Strip leading/trailing underscores.
      4. Append `suffix` if provided and not already present.

    Examples:
      normalize_filename("No. 24-WB-09", suffix=".pdf") -> "No_24-WB-09.pdf"
      normalize_filename("Final Order 165.7(e)(2)") -> "Final_Order_165.7_e_2"

    `source` is treated as the desired filename; if it already ends with
    the suffix (case-insensitive), the suffix is NOT duplicated.
    """
    cleaned = _INVALID_FILENAME_CHARS.sub("_", source.strip())
    cleaned = re.sub(r"[\s_]+", "_", cleaned).strip("_")
    if suffix and not cleaned.lower().endswith(suffix.lower()):
        cleaned = cleaned + suffix
    return cleaned


def sha256_file(path: Path) -> str:
    """Return the hex SHA-256 of the file at `path`. Reads in 64KB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def mtime_or_zero(path: Path) -> float:
    """Return `path.stat().st_mtime` or `0.0` if the file does not exist.

    Useful for cache-validity checks where a missing file should compare
    older-than every other file.
    """
    if not path.exists():
        return 0.0
    return path.stat().st_mtime


# Unicode dash variants → ASCII hyphen. Older PDFs (Tax Court 13399–10W,
# FTC industry strings with en-dashes) otherwise break `\d+-\d+` regexes.
_DASH_VARIANTS = {
    "–": "-",  # EN DASH
    "—": "-",  # EM DASH
    "−": "-",  # MINUS SIGN
    "­": "-",  # SOFT HYPHEN
}


def normalize_dashes(text: str) -> str:
    """Replace every unicode dash variant in `text` with ASCII hyphen.

    Pure function — does not modify the input. Idempotent.
    """
    for src, dst in _DASH_VARIANTS.items():
        text = text.replace(src, dst)
    return text


def federal_fiscal_year(d: date) -> int:
    """Federal fiscal year: Oct 1 (year N-1) - Sep 30 (year N) = FY N.

    Used by SEC, CFTC, IRS, FTC, DOL — every agency in scope shares this
    convention. October dates of year N belong to FY N+1.
    """
    return d.year + 1 if d.month >= 10 else d.year
