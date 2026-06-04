"""
Shared comment -> PDF renderer for every thread's filing copy.

Usage:
    uv run --with reportlab python context/src/render_comment_pdf.py <input_FILING.md> <output.pdf>

Generalizes the per-thread make_pdf.py into ONE renderer so every Courtyards
comment ships with the same standardized front/back matter. It:
  * strips HTML verification/readiness markers and internal-only matter (a
    "### FILING COPY ..." subtitle, and any "Filing-prep residuals (not part of
    the comment body)" section through end-of-file) so none reach the docket;
  * is markdown-aware: '#'..'######' headings, **bold** / *italic* emphasis, and
    house-style "1. CAPS" section headings all render correctly;
  * reflows body paragraphs; renders the To/Re/Date/From header as left-aligned
    lines; embeds a Unicode Times font so em-dash / section sign / ellipsis render;
  * applies the GLOBAL CONVENTIONS (single source of truth, below):
      - author titles in the signature block (Jenny Chan = Research Fellow;
        Praneel Patel = Director of Strategy), accepting both the standalone-name
        signature and the inline "Jenny Chan and Praneel Patel, Courtyards Institute" form,
      - the standardized OSS-availability footer (replaces "available on request"),
      - an "About the Courtyards Institute" mission paragraph.
"""
import re
import sys
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, KeepTogether, Table, TableStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- GLOBAL CONVENTIONS (edit here; propagates to every comment PDF) -----------
TITLES = {"Jenny Chan": "Research Fellow", "Praneel Patel": "Director of Strategy"}
INLINE_SIG = "Jenny Chan and Praneel Patel, Courtyards Institute"
SIG_EXPANDED = ["Jenny Chan, Research Fellow", "Praneel Patel, Director of Strategy", "Courtyards Institute"]
OSS_URL = "https://github.com/thecourtyardsinstitute/fincen_whistleblower_incentives_and_protections_analysis"
OSS_FOOTER = (
    "Our underlying data and analysis are openly available for public review, discussion, and "
    "verification at " + OSS_URL + ". This comment draws on the Courtyards Institute's federal "
    "whistleblower-program research — the largest and most comprehensive analysis of federal "
    "whistleblower programs to date, covering the SEC, IRS, DOL, and CFTC. We welcome scrutiny and "
    "independent replication of every figure cited above."
)
ABOUT_COURTYARDS = (
    "About the Courtyards Institute: Our singular goal is to deliver the most impactful policies "
    "with the least amount of bureaucracy. We do this by developing policy that requires the least "
    "quantity of funding and leads to the least amount of red-tape. There is a Pareto frontier "
    "between impact and bureaucracy — all of our work intentionally dedicates substantial study "
    "and resources into finding it."
)
# ------------------------------------------------------------------------------

pdfmetrics.registerFont(TTFont("Times", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("Times-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
pdfmetrics.registerFont(TTFont("Times-Italic", r"C:\Windows\Fonts\timesi.ttf"))
FONT, FONT_BOLD, FONT_ITAL = "Times", "Times-Bold", "Times-Italic"

SIG_LINES = {"Respectfully submitted,", "Jenny Chan", "Praneel Patel", "Courtyards Institute"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def emph(s):
    """esc, then convert markdown **bold** / *italic* to reportlab tags."""
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", s)
    return s


def clean(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)                 # HTML readiness markers
    # cut internal "Filing-prep residuals (not part of the comment body)" section to EOF
    text = re.split(r"(?im)^\s*#{0,6}\s*filing-prep residuals.*$", text)[0]
    text = re.split(r"(?im)^\s*#{0,6}\s*.*\(not part of the comment body\).*$", text)[0]
    # drop an internal "### FILING COPY (...)" subtitle line if present
    text = re.sub(r"(?im)^\s*#{1,6}\s*FILING COPY.*$\n?", "", text)
    # remove the old "available on request" closer (exact phrasings only -> no over-match);
    # \s+ so a hard-wrap newline between words doesn't defeat the match.
    text = re.sub(r"Underlying\s+(?:data\s+and\s+analysis\s+are|analysis\s+is)\s+"
                  r"available\s+on\s+request\.\s*", "", text)
    return text.strip()


def build(src_md: Path, out_pdf: Path):
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["Normal"], fontName=FONT, fontSize=11,
                          leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
    title = ParagraphStyle("title", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=13.5,
                           leading=17, spaceBefore=2, spaceAfter=8)
    head = ParagraphStyle("head", parent=styles["Normal"], fontName=FONT_BOLD, fontSize=11.5,
                          leading=15, spaceBefore=10, spaceAfter=4)
    plain = ParagraphStyle("plain", parent=body, alignment=0)
    quote = ParagraphStyle("quote", parent=body, leftIndent=22, rightIndent=10,
                           fontName=FONT_ITAL, spaceBefore=4, spaceAfter=6)
    cell = ParagraphStyle("cell", parent=styles["Normal"], fontName=FONT, fontSize=8.5, leading=11)
    cellb = ParagraphStyle("cellb", parent=cell, fontName=FONT_BOLD)
    small = ParagraphStyle("small", parent=body, fontName=FONT_ITAL, fontSize=9.5,
                           leading=12.5, textColor="#333333")

    lines = clean(src_md.read_text(encoding="utf-8")).splitlines()
    story, para, quoted = [], [], []

    def flush():
        if para:
            story.append(Paragraph(emph(" ".join(para)), body)); para.clear()
        if quoted:
            story.append(Paragraph(emph(" ".join(quoted)), quote)); quoted.clear()

    def is_table_row(x):
        return x.lstrip().startswith("|") and x.count("|") >= 2

    def is_delim_row(x):
        return bool(re.match(r"^\|?[\s:|-]+\|?$", x.strip())) and "-" in x

    def split_row(x):
        return [c.strip() for c in x.strip().strip("|").split("|")]

    i, n = 0, len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:                                                      # blank -> paragraph break
            flush(); i += 1; continue
        if set(s) <= {"-", "="} and len(s) >= 3:                       # horizontal rule
            flush(); story.append(Spacer(1, 6)); story.append(HRFlowable(width="100%")); i += 1; continue
        if is_table_row(s) and i + 1 < n and is_delim_row(lines[i + 1]):  # GFM pipe table
            flush()
            header = split_row(s); i += 2; rows = []
            while i < n and is_table_row(lines[i].strip()):
                rows.append(split_row(lines[i].strip())); i += 1
            ncol = len(header)
            data = [[Paragraph(emph(c), cellb) for c in header]] + \
                   [[Paragraph(emph(c if k < len(r) else ""), cell) for k, c in enumerate(r[:ncol] + [""] * (ncol - len(r)))] for r in rows]
            tbl = Table(data, colWidths=[6.5 * inch / ncol] * ncol, hAlign="LEFT")
            tbl.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#888888")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(Spacer(1, 4)); story.append(tbl); story.append(Spacer(1, 6)); continue
        if s.startswith(">"):                                          # blockquote
            if para: flush()
            quoted.append(re.sub(r"^>\s?", "", s)); i += 1; continue
        if quoted: flush()
        m = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", s)                    # markdown heading
        if m:
            flush(); txt, lvl = m.group(2), len(m.group(1))
            story.append(Paragraph(emph(txt), title if lvl == 1 else head)); i += 1; continue
        if re.match(r"^\d+\.\s+[A-Z]", s) and len(s) < 90:            # house "1. CAPS" heading
            flush(); story.append(Paragraph(emph(s), head)); i += 1; continue
        if re.match(r"^(To:|Re:|Date:|From:)", s):                    # header line (left-aligned)
            flush(); story.append(Paragraph(emph(s), plain)); i += 1; continue
        bare = s.strip("*").strip()
        if bare == INLINE_SIG:                                         # inline signature -> titled block
            flush()
            for nm in SIG_EXPANDED:
                story.append(Paragraph(esc(nm), plain))
            i += 1; continue
        if bare in SIG_LINES:                                         # standalone signature line
            flush()
            label = bare if bare not in TITLES else f"{bare}, {TITLES[bare]}"
            story.append(Paragraph(esc(label), plain)); i += 1; continue
        para.append(s); i += 1
    flush()

    # Standardized OSS-availability footer + About-Courtyards mission paragraph (kept together).
    story.append(Spacer(1, 8))
    story.append(KeepTogether([
        HRFlowable(width="100%"), Spacer(1, 4),
        Paragraph(esc(OSS_FOOTER), small), Spacer(1, 4),
        Paragraph(esc(ABOUT_COURTYARDS), small),
    ]))

    doc = SimpleDocTemplate(
        str(out_pdf), pagesize=letter,
        leftMargin=1 * inch, rightMargin=1 * inch, topMargin=1 * inch, bottomMargin=1 * inch,
        title=f"Courtyards Institute comment on FinCEN NPRM 91 FR 16328 ({src_md.parent.name})",
        author="Jenny Chan (Research Fellow) and Praneel Patel (Director of Strategy), Courtyards Institute")
    doc.build(story)
    print(f"WROTE {out_pdf} ({out_pdf.stat().st_size} bytes)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: render_comment_pdf.py <input.md> <output.pdf>")
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
