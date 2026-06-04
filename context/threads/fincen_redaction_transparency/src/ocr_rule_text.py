"""
Step 1: pull VERBATIM §1010.930(e)(4) + (f) codified text from the NPRM PDF.

The local PDF (context/src/nprm_91fr16328.pdf) is a web-PRINT that is image-based:
pymupdf get_text() returns ~30K chars over 148 pages and 0 hits for 'Confidentiality'
/ '1010.930' / 'disclose'. So the codified rule text lives in the page images and
must be OCR'd. The section index says (e)(4) text ~PDF p.96-99, (f) text ~PDF p.100-102;
we OCR a slightly wider net (p.94-104) and dump text for grepping.

Output -> ../data/nprm_rule_text_ocr.txt (raw OCR, page-delimited).
"""
import fitz
from pathlib import Path

try:
    import easyocr
except ImportError:
    easyocr = None

PDF = Path(__file__).resolve().parents[4] / "context" / "src" / "nprm_91fr16328.pdf"
OUT = Path(__file__).resolve().parents[1] / "data" / "nprm_rule_text_ocr.txt"
PAGES = range(93, 104)  # 0-indexed; covers PDF p.94-104

doc = fitz.open(PDF)
reader = easyocr.Reader(["en"], gpu=False, verbose=False) if easyocr else None
chunks = []
for i in PAGES:
    if i >= doc.page_count:
        break
    page = doc[i]
    # render at 200 dpi for OCR legibility
    pix = page.get_pixmap(dpi=200)
    img = pix.tobytes("png")
    if reader:
        lines = reader.readtext(img, detail=0, paragraph=True)
        text = "\n".join(lines)
    else:
        text = page.get_text()
    chunks.append(f"\n===== PDF page index {i} (p.{i+1}) =====\n{text}")
    print(f"OCR'd page {i+1}", flush=True)

OUT.write_text("\n".join(chunks), encoding="utf-8")
print("WROTE", OUT)
