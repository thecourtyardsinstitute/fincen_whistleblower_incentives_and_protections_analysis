"""
Export the filing-ready comment (02_redaction_comment_FILING.md) to a clean PDF
for upload to regulations.gov.

The source is near-plain-text. We reflow body paragraphs (joining hard-wrapped
lines), but PRESERVE line breaks for the To/Re/Date/From header and the signature
block. Section headings ("1. THE PROVISION AT ISSUE") render bold.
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

# Embed a full Unicode font so em-dash (—), section sign (§), ellipsis (…),
# and approx (≈) render correctly (reportlab's base Times cannot).
pdfmetrics.registerFont(TTFont("Times", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("Times-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
FONT, FONT_BOLD = "Times", "Times-Bold"

THREAD = Path(__file__).resolve().parents[1]
SRC = THREAD / "02_redaction_comment_FILING.md"
OUT = THREAD / "Courtyards_Institute_FinCEN_comment.pdf"

text = SRC.read_text(encoding="utf-8")
blocks = re.split(r"\n\s*\n", text.strip())

styles = getSampleStyleSheet()
body = ParagraphStyle("body", parent=styles["Normal"], fontName=FONT,
                      fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
head = ParagraphStyle("head", parent=styles["Normal"], fontName=FONT_BOLD,
                      fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=4)
plain = ParagraphStyle("plain", parent=body, alignment=0)  # left, for header/sig

NAMES = {"Jenny Chan", "Praneel Patel", "Courtyards Institute", "Respectfully submitted,"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


story = []
for blk in blocks:
    lines = [ln.rstrip() for ln in blk.splitlines() if ln.strip()]
    if not lines:
        continue
    # horizontal rule
    if all(set(ln) <= {"-"} for ln in lines):
        story.append(Spacer(1, 6)); story.append(HRFlowable(width="100%")); continue
    # header block (To/Re/Date/From) -> preserve each line
    if all(re.match(r"^(To:|Re:|Date:|From:)", ln) for ln in lines):
        for ln in lines:
            story.append(Paragraph(esc(ln), plain))
        story.append(Spacer(1, 8)); continue
    # signature / name block -> preserve each line
    if all(ln in NAMES for ln in lines):
        for ln in lines:
            story.append(Paragraph(esc(ln), plain))
        continue
    # single-line ALL-CAPS-ish numbered heading
    if len(lines) == 1 and re.match(r"^\d+\.\s+[A-Z]", lines[0]):
        story.append(Paragraph(esc(lines[0]), head)); continue
    # default: reflow into one justified paragraph
    para = " ".join(lines)
    story.append(Paragraph(esc(para), body))

doc = SimpleDocTemplate(str(OUT), pagesize=letter,
                        leftMargin=1 * inch, rightMargin=1 * inch,
                        topMargin=1 * inch, bottomMargin=1 * inch,
                        title="Courtyards Institute comment on FinCEN NPRM 91 FR 16328",
                        author="Jenny Chan and Praneel Patel, Courtyards Institute")
doc.build(story)
print("WROTE", OUT, f"({OUT.stat().st_size} bytes)")
