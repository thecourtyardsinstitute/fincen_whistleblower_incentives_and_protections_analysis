"""Export the filing-ready 120-day comment to a clean regulations.gov PDF (house style).
Footer convention (matches fincen_anti_impeding_21f17): the body ends with a single
"Sources: ..." paragraph (body font); a horizontal rule follows; then two standardized
paragraphs (data-availability + about-the-Institute) render in a smaller italic font.
"""
import re
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont("Times", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("Times-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
pdfmetrics.registerFont(TTFont("Times-Italic", r"C:\Windows\Fonts\timesi.ttf"))
FONT, FONT_BOLD, FONT_IT = "Times", "Times-Bold", "Times-Italic"

THREAD = Path(__file__).resolve().parents[1]
SRC = THREAD / "02_120day_comment_FILING.md"
OUT = THREAD / "Courtyards_Institute_FinCEN_120day_comment.pdf"
TITLE = "Courtyards Institute comment on FinCEN NPRM 91 FR 16328 (120-day insider wait)"

# Standardized footer boilerplate, rendered in smaller italic font on every comment.
FOOTER = [
    "Our underlying data and analysis are openly available for public review, discussion, and "
    "verification at https://github.com/thecourtyardsinstitute/fincen_whistleblower_incentives_and_protections_analysis. "
    "This comment draws on the Courtyards Institute's federal whistleblower-program research — the "
    "largest and most comprehensive analysis of federal whistleblower programs to date, covering the "
    "SEC, IRS, DOL, and CFTC. We welcome scrutiny and independent replication of every figure cited above.",
    "About the Courtyards Institute: Our singular goal is to deliver the most impactful policies with "
    "the least amount of bureaucracy. We do this by developing policy that requires the least quantity "
    "of funding and leads to the least amount of red-tape. There is a Pareto frontier between impact and "
    "bureaucracy — all of our work intentionally dedicates substantial study and resources into finding it.",
]

text = re.sub(r"<!--.*?-->", "", SRC.read_text(encoding="utf-8"), flags=re.S)
blocks = re.split(r"\n\s*\n", text.strip())
styles = getSampleStyleSheet()
body = ParagraphStyle("body", parent=styles["Normal"], fontName=FONT, fontSize=11, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
head = ParagraphStyle("head", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=4)
plain = ParagraphStyle("plain", parent=body, alignment=0)
small = ParagraphStyle("small", parent=styles["Normal"], fontName=FONT_IT, fontSize=8.5, leading=11.5, alignment=TA_JUSTIFY, spaceAfter=6, textColor=HexColor("#333333"))
NAMES = {"Jenny Chan", "Praneel Patel", "Courtyards Institute", "Respectfully submitted,"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


story = []
for blk in blocks:
    lines = [ln.rstrip() for ln in blk.splitlines() if ln.strip()]
    if not lines:
        continue
    joined = " ".join(lines)
    if all(set(ln) <= {"-"} for ln in lines):
        continue  # literal "---" ignored; the footer rule is emitted programmatically
    if re.match(r"^(To:|Re:|Date:|From:)", lines[0]):
        story.append(Paragraph("<br/>".join(esc(ln) for ln in lines), plain))
        story.append(Spacer(1, 8)); continue
    if all(ln in NAMES for ln in lines):
        for ln in lines:
            story.append(Paragraph(esc(ln), plain))
        continue
    if joined.startswith("Sources:"):
        story.append(Spacer(1, 4)); story.append(Paragraph(esc(joined), body)); continue
    if len(lines) == 1 and re.match(r"^\d+\.\s+[A-Z]", lines[0]):
        story.append(Paragraph(esc(lines[0]), head)); continue
    story.append(Paragraph(esc(joined), body))

# standardized smaller-italic footer
story.append(Spacer(1, 8)); story.append(HRFlowable(width="100%")); story.append(Spacer(1, 4))
for para in FOOTER:
    story.append(Paragraph(esc(para), small))

SimpleDocTemplate(str(OUT), pagesize=letter, leftMargin=1 * inch, rightMargin=1 * inch,
                  topMargin=1 * inch, bottomMargin=1 * inch, title=TITLE,
                  author="Jenny Chan and Praneel Patel, Courtyards Institute").build(story)
print("WROTE", OUT, f"({OUT.stat().st_size} bytes)")
