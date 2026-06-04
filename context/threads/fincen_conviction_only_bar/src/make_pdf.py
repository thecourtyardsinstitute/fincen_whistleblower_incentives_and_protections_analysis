"""
Export the filing-ready comment (02_conviction_comment_FILING.md) to a clean PDF
for upload to regulations.gov.

Reflows body paragraphs; preserves line breaks for the To/Re/Date/From header and
the signature block; renders numbered section headings bold. Strips the HTML
readiness marker so it never reaches the docket. Embeds a full Unicode font so
em-dash, section sign, ellipsis, and approx render correctly.

Mirrors context/threads/fincen_90day_window_no_goodcause/src/make_pdf.py.
"""
import re
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Times", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("Times-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
FONT, FONT_BOLD = "Times", "Times-Bold"

THREAD = Path(__file__).resolve().parents[1]
SRC = THREAD / "02_conviction_comment_FILING.md"
OUT = THREAD / "Courtyards_Institute_FinCEN_conviction_comment.pdf"

text = SRC.read_text(encoding="utf-8")
text = re.sub(r"<!--.*?-->", "", text, flags=re.S)  # drop the readiness marker
blocks = re.split(r"\n\s*\n", text.strip())

styles = getSampleStyleSheet()
body = ParagraphStyle("body", parent=styles["Normal"], fontName=FONT,
                      fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
head = ParagraphStyle("head", parent=styles["Normal"], fontName=FONT_BOLD,
                      fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=4)
plain = ParagraphStyle("plain", parent=body, alignment=0)

NAMES = {"Jenny Chan", "Praneel Patel", "Courtyards Institute", "Respectfully submitted,"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


story = []
for blk in blocks:
    lines = [ln.rstrip() for ln in blk.splitlines() if ln.strip()]
    if not lines:
        continue
    if all(set(ln) <= {"-"} for ln in lines):
        story.append(Spacer(1, 6)); story.append(HRFlowable(width="100%")); continue
    if all(re.match(r"^(To:|Re:|Date:|From:)", ln) for ln in lines):
        for ln in lines:
            story.append(Paragraph(esc(ln), plain))
        story.append(Spacer(1, 8)); continue
    if all(ln in NAMES for ln in lines):
        for ln in lines:
            story.append(Paragraph(esc(ln), plain))
        continue
    if len(lines) == 1 and re.match(r"^\d+\.\s+[A-Z]", lines[0]):
        story.append(Paragraph(esc(lines[0]), head)); continue
    story.append(Paragraph(esc(" ".join(lines)), body))

doc = SimpleDocTemplate(str(OUT), pagesize=letter,
                        leftMargin=1 * inch, rightMargin=1 * inch,
                        topMargin=1 * inch, bottomMargin=1 * inch,
                        title="Courtyards Institute comment on FinCEN NPRM 91 FR 16328 (conviction-only bar)",
                        author="Jenny Chan and Praneel Patel, Courtyards Institute")
doc.build(story)
print("WROTE", OUT, f"({OUT.stat().st_size} bytes)")
