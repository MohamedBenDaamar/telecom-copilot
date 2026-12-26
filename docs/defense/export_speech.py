"""Print the French speaker script using the same fonts as the report."""

import argparse
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

root = Path(__file__).resolve().parents[2]
folder = Path(os.environ.get("REPORT_FONTS", "/System/Library/Fonts/Supplemental"))
for name in ("Georgia", "Arial", "Arial Bold"):
    pdfmetrics.registerFont(TTFont(name, str(folder / (name + ".ttf"))))
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--short", action="store_true", help="Print the one-page script")
short = parser.parse_args().short
source = "Discours-court.md" if short else "Discours.md"
sections = (root / "docs/defense" / source).read_text().split("\n## ")[1:]
assert len(sections) == 10
filename = "Discours_court_twilioCopilot.pdf" if short else "Discours_twilioCopilot.pdf"
out = root / "output/pdf" / filename
out.parent.mkdir(parents=True, exist_ok=True)
c = Canvas(str(out), pagesize=A4)
c.setTitle("twilioCopilot · Texte de soutenance")
c.setAuthor("Mohamed BEN DAAMAR")
navy, blue = map(HexColor, ("#0C213D", "#1856AC"))
body = ParagraphStyle("voice", fontName="Georgia", fontSize=12.2, leading=17.7, textColor=navy)
groups = (tuple(range(10)),) if short else ((0, 1, 2), (3, 4), (5, 6, 7), (8, 9))
if short:
    body.fontSize, body.leading = 12.6, 16.8
for page, group in enumerate(groups, 1):
    c.setFillColor(blue)
    c.setFont("Arial Bold", 10)
    c.drawString(48, 794, "twilioCopilot    /    SOUTENANCE")
    c.drawRightString(547, 794, "MOHAMED BEN DAAMAR")
    y = 757 if short else 752
    for index in group:
        title, *parts = sections[index].strip().split("\n\n")
        c.setFillColor(blue)
        c.setFont("Arial Bold", 13 if short else 14)
        assert c.stringWidth(title, "Arial Bold", 14) < 500
        c.drawString(48, y, title)
        y -= 6 if short else 12
        for part in parts:
            para = Paragraph(part, body)
            y -= para.wrap(499, 800)[1]
            para.drawOn(c, 48, y)
            y -= 7
        y -= 16 if short else 21
    print("Speech", page, "remaining", y)
    assert y > (38 if short else 24)
    c.setFillColor(navy)
    c.setFont("Arial", 10)
    c.drawString(
        48,
        30,
        "Environ 2 minutes   /   Un passage par diapositive"
        if short
        else "Exposé de 10 minutes   /   Temps indicatifs",
    )
    c.drawRightString(547, 30, f"{page}   /   {len(groups)}")
    c.showPage()
c.save()
