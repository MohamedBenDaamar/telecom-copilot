"""Print the French speaker script using the same fonts as the report."""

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
sections = (root / "docs/defense/Discours.md").read_text().split("\n## ")[1:]
assert len(sections) == 10
out = root / "output/pdf/Discours_twilioCopilot.pdf"
out.parent.mkdir(parents=True, exist_ok=True)
c = Canvas(str(out), pagesize=A4)
c.setTitle("twilioCopilot · Texte de soutenance")
c.setAuthor("Mohamed BEN DAAMAR")
navy, blue = map(HexColor, ("#0C213D", "#1856AC"))
body = ParagraphStyle("voice", fontName="Georgia", fontSize=12.2, leading=17.7, textColor=navy)
for page, group in enumerate(((0, 1, 2), (3, 4), (5, 6, 7), (8, 9)), 1):
    c.setFillColor(blue)
    c.setFont("Arial Bold", 10)
    c.drawString(48, 794, "twilioCopilot    /    SOUTENANCE")
    c.drawRightString(547, 794, "MOHAMED BEN DAAMAR")
    y = 752
    for index in group:
        title, *parts = sections[index].strip().split("\n\n")
        c.setFillColor(blue)
        c.setFont("Arial Bold", 14)
        assert c.stringWidth(title, "Arial Bold", 14) < 500
        c.drawString(48, y, title)
        y -= 12
        for part in parts:
            para = Paragraph(part, body)
            y -= para.wrap(499, 800)[1]
            para.drawOn(c, 48, y)
            y -= 7
        y -= 21
    print("Speech", page, "remaining", y)
    assert y > 24
    c.setFillColor(navy)
    c.setFont("Arial", 10)
    c.drawString(48, 30, "Exposé de 10 minutes   /   Temps indicatifs")
    c.drawRightString(547, 30, f"{page}   /   4")
    c.showPage()
c.save()
