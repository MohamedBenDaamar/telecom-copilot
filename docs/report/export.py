"""Build the jury edition from Rapport.md and the archived browser captures."""

import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

root = Path(__file__).resolve().parents[2]
author = "Mohamed BEN DAAMAR"
fonts = Path(os.environ.get("REPORT_FONTS", "/System/Library/Fonts/Supplemental"))
for key, file in [("Body", "Georgia"), ("Sans", "Arial"), ("Bold", "Arial Bold")]:
    pdfmetrics.registerFont(TTFont(key, str(fonts / (file + ".ttf"))))
W, H = A4
L = 50
B = W - 2 * L
navy = "#0C213D"
blue = "#1856AC"
gray = "#425D76"
target = root / "output/pdf" / "Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf"
target.parent.mkdir(exist_ok=True, parents=True)
c = Canvas(str(target), pagesize=A4)
c.setTitle("TelecomCopilot · Diagnostic des échecs de livraison SMS")
c.setAuthor(author)
c.setCreator(author)
c.setSubject("Projet fédérateur individuel · BI-AI-3")


def label(x, y, text, size=10, color=gray, font="Sans", right=False):
    c.setFont(font, size)
    c.setFillColor(HexColor(color))
    (c.drawRightString if right else c.drawString)(x, y, text)


def block(text, y, size=11.5, leading=16.6, font="Body", color=navy, width=B):
    p = Paragraph(
        escape(text),
        ParagraphStyle(
            "body", fontName=font, fontSize=size, leading=leading, textColor=HexColor(color)
        ),
    )
    _, h = p.wrap(width, H)
    p.drawOn(c, L, y - h)
    return y - h


def folio(i):
    c.setFillColor(HexColor("#D2DEEB"))
    c.rect(L, 49, B, 0.7, fill=1, stroke=0)
    label(L, 30, "TelecomCopilot", 9.5, navy, "Bold")
    label(W - L, 30, f"{i:02d}", 10, blue, "Bold", True)
    c.linkRect("", "contents", (L, 22, L + 105, 44), relative=0, thickness=0)


def table(lines, y, num):
    rows = [[s.strip() for s in line.strip("|").split("|")] for line in lines]
    align = rows.pop(1)
    widths = {
        1: [0.18, 0.42, 0.40],
        2: [0.24, 0.48, 0.28],
        3: [0.25, 0.15, 0.17, 0.15, 0.28],
        4: [0.54, 0.23, 0.23],
        5: [0.27, 0.18, 0.17, 0.18, 0.20],
        6: [0.49, 0.24, 0.27],
        7: [0.24, 0.76],
        9: [0.39, 0.18, 0.43],
        10: [0.30, 0.70],
        11: [0.38, 0.32, 0.30],
    }[num]
    data = []
    for i, row in enumerate(rows):
        data.append(
            [
                Paragraph(
                    escape(value),
                    ParagraphStyle(
                        "cell",
                        fontName="Bold" if i == 0 else "Sans",
                        fontSize=10.5,
                        leading=13.5,
                        alignment=2 if align[j].endswith(":") else 0,
                        textColor=HexColor("#ffffff" if i == 0 else navy),
                    ),
                )
                for j, value in enumerate(row)
            ]
        )
    t = Table(data, colWidths=[v * B for v in widths])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), HexColor(navy)),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#E9F1FA"), HexColor("#F5F8FC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    _, h = t.wrap(B, H)
    t.drawOn(c, L, y - h)
    return y - h - 15


chapters = re.split(r"^# ", (root / "docs/report/Rapport.md").read_text(), flags=re.M)[1:]
c.setFillColor(HexColor(navy))
c.rect(0, 0, W, H, fill=1, stroke=0)
label(L, 770, "Projet fédérateur individuel     ·     BI-AI-3", 11, "#97C7FF", "Bold")
label(L, 682, "TelecomCopilot", 50, "#FFFFFF", "Bold")
block(
    "Diagnostic des échecs de livraison SMS à partir de la documentation Twilio",
    652,
    23,
    31,
    "Sans",
    "#EAF2FF",
    466,
)
c.drawImage(str(root / "docs/benchmarks/m6-final/accueil.png"), L, 217, B, B * 900 / 1440)
label(L, 146, author, 19, "#FFFFFF", "Bold")
label(L, 108, "Décembre 2026", 12, "#B9D6FF")
c.showPage()
c.bookmarkPage("contents")
c.addOutlineEntry("Résumé et sommaire", "contents")
label(L, 771, "Résumé", 26, navy, "Bold")
y = block(
    "Pour un même symptôme, un SMS non livré, le support doit distinguer un téléphone indisponible d’un message filtré. TelecomCopilot cherche les passages utiles parmi 34 fiches Twilio puis propose en français une vérification accompagnée de ses sources.",
    740,
)
y = block(
    "Les essais de production et les captures concernent la version antérieure. La V2 introduit un plan de lecture, un reclassement systématique des diagnostics et un flux provisoire. Sa validation en conditions réelles, la relecture humaine et les mesures Ragas restent ouvertes.",
    y - 12,
)
label(L, y - 49, "Sommaire", 19, navy, "Bold")
y -= 85
for i, ch in enumerate(chapters):
    n, title = ch.splitlines()[0].split(" ", 1)
    label(L, y, n, 11, blue, "Bold")
    label(L + 40, y, title, 11.8, navy, "Sans")
    label(W - L, y, str(i + 3), 11, blue, "Bold", True)
    c.linkRect("", f"ch{i}", (L, y - 6, W - L, y + 13), relative=0, thickness=0)
    y -= 29
block(
    "Les références en bas de page renvoient aux fichiers du dépôt fournis avec le rapport. La grille de relecture sépare les décisions humaines des annotations techniques.",
    y - 9,
    10,
    14,
    "Sans",
    gray,
)
folio(2)
c.showPage()
for i, ch in enumerate(chapters):
    title, body = ch.strip().split("\n", 1)
    c.bookmarkPage(f"ch{i}")
    c.addOutlineEntry(title, f"ch{i}")
    label(L, 792, "PROJET FÉDÉRATEUR INDIVIDUEL     BI-AI-3", 9, blue, "Bold")
    label(W - L, 792, "DÉCEMBRE 2026", 9, gray, "Sans", True)
    y = block(title, 764, 22.5, 26, "Bold") - 18
    for s in body.strip().split("\n\n"):
        s = s.strip()
        if s.startswith("## "):
            y = block(s[3:], y - 4, 14, 17, "Bold", blue) - 7
        elif s.startswith("|"):
            y = table(s.splitlines(), y - 2, i + 1)
        elif s.startswith("> "):
            foot = block(s[2:], 98, 9, 11.5, "Sans", gray)
            assert foot > 52
        elif s.startswith("!["):
            img = (root / "docs/report" / s.splitlines()[0].split("](")[1].rstrip(")")).resolve()
            w = 400
            c.drawImage(str(img), (W - w) / 2, y - w * 0.625, w, w * 0.625)
            y -= w * 0.625 + 7
            y = block(s.splitlines()[-1], y, 9.5, 12, "Sans", gray) - 11
        else:
            y = block(s, y) - 11
    print(f"Page {i + 3} · espace disponible {y - 98:.0f} pt")
    folio(i + 3)
    c.showPage()
    if y < 98:
        raise ValueError(title)
c.save()
