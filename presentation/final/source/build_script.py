# -*- coding: utf-8 -*-
"""Presenter script PDF (French), generated from content.py so it always matches the deck."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle,
                                KeepTogether, PageBreak, CondPageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from content import SLIDES, QA

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out", "UniMate_Presenter_Script.pdf")
RENDER = os.path.join(HERE, "render")
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Georgia", F + "georgia.ttf"))
pdfmetrics.registerFont(TTFont("Georgia-Italic", F + "georgiai.ttf"))
pdfmetrics.registerFont(TTFont("Calibri", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("Calibri-Bold", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("Calibri-Italic", F + "calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Consolas", F + "consola.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Calibri", normal="Calibri", bold="Calibri-Bold", italic="Calibri-Italic", boldItalic="Calibri-Bold")

INK = colors.HexColor("#17423F"); SPARK = colors.HexColor("#F0B541"); OCHRE = colors.HexColor("#8A5B00")
TEXT = colors.HexColor("#1B2422"); TEXT2 = colors.HexColor("#5A615E"); PAPER = colors.HexColor("#F7F3EC")
SOFT = colors.HexColor("#FBEFD3"); STROKE = colors.HexColor("#E6DFD3")

st = dict(
    h1=ParagraphStyle("h1", fontName="Georgia", fontSize=26, leading=30, textColor=TEXT, spaceAfter=6),
    h2=ParagraphStyle("h2", fontName="Georgia", fontSize=17, leading=21, textColor=TEXT, spaceAfter=2),
    kick=ParagraphStyle("kick", fontName="Calibri-Bold", fontSize=9, leading=11, textColor=OCHRE, spaceAfter=2),
    label=ParagraphStyle("label", fontName="Calibri-Bold", fontSize=8.5, leading=11, textColor=OCHRE, spaceBefore=7, spaceAfter=2),
    body=ParagraphStyle("body", fontName="Calibri", fontSize=11.5, leading=16, textColor=TEXT, spaceAfter=5),
    speech=ParagraphStyle("speech", fontName="Georgia", fontSize=11.5, leading=17.5, textColor=TEXT, spaceAfter=6),
    small=ParagraphStyle("small", fontName="Calibri", fontSize=10, leading=13.5, textColor=TEXT2, spaceAfter=3),
    trans=ParagraphStyle("trans", fontName="Georgia-Italic", fontSize=11, leading=15.5, textColor=INK),
)


import re as _re


def fr(t):
    t = t.replace("« ", "« ").replace(" »", " »")
    return _re.sub(r" ([:;?!])", lambda m: " " + m.group(1), t)


def esc(t):
    return fr(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mmss(d):
    m, s = d.split(" ")[0].split(":"); return int(m) * 60 + int(s)


def on_page(c, doc):
    c.saveState()
    c.setFillColor(PAPER); c.rect(0, 0, A4[0], A4[1], stroke=0, fill=1)
    c.setFont("Calibri", 8.5); c.setFillColor(TEXT2)
    c.drawString(2 * cm, 1.2 * cm, "UniMate · Script de présentation orale")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, str(doc.page))
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                      title="UniMate — Script de présentation", author="Amine Mefteh & Chedi Dammek")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=on_page)])
W = doc.width
story = []

# ---------------- cover / overview
total = sum(mmss(d["duration"]) for d in SLIDES)
story += [Paragraph("DÉVELOPPEMENT MOBILE · LSI3 · 2026–2027", st["kick"]),
          Paragraph("UniMate — script de la présentation orale", st["h1"]),
          Paragraph("<b>Amine Mefteh &amp; Chedi Dammek</b> · LSI3 · Matière : Développement mobile · "
                    "Enseignante responsable : Rim Magdich · Faculté des Sciences de Sfax", st["body"]),
          Paragraph(f"{len(SLIDES)} diapositives · durée estimée : environ {total // 60} min {total % 60:02d} s, "
                    "hors questions. Le texte de chaque diapositive correspond exactement au fichier "
                    "<i>UniMate_Presentation.pptx</i> (mêmes titres, même ordre).", st["body"]),
          Spacer(1, 6)]
rows = [["N°", "Diapositive", "Partie", "Durée"]]
for i, d in enumerate(SLIDES, 1):
    rows.append([str(i), Paragraph(esc(d["title"]), st["small"]), Paragraph(esc(d["section"]), st["small"]), d["duration"].split(" ")[0]])
rows.append(["", Paragraph("<b>Total</b>", st["small"]), "", f"{total // 60}:{total % 60:02d}"])
t = Table(rows, colWidths=[1.0 * cm, 9.6 * cm, 4.6 * cm, 1.8 * cm], repeatRows=1)
t.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Calibri-Bold", 9), ("TEXTCOLOR", (0, 0), (-1, 0), OCHRE),
                       ("FONT", (0, 1), (-1, -1), "Calibri", 10), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                       ("LINEBELOW", (0, 0), (-1, -1), 0.4, STROKE), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4)]))
story += [t, Spacer(1, 12)]
story += [Paragraph("CONSEILS POUR LES DÉMONSTRATIONS", st["label"]),
          Paragraph("Diapositives 4, 5 et 6 : la vidéo démarre seule 4 s après l'affichage, sans son, puis la diapositive "
                    "avance toute seule. Pendant la vidéo, dites seulement la <b>phrase courte</b> (encadré jaune) et laissez "
                    "l'image parler. Le texte « Si on vous demande » ne se dit pas : il sert pour les questions.", st["body"]),
          Paragraph("Ton conseillé : parler à l'auditoire comme à un ami étudiant, poser la question de la diapositive 2 en "
                    "regardant la salle, et marquer une pause avant chaque démo.", st["body"]),
          CondPageBreak(12 * cm)]

# ---------------- one block per slide
for i, d in enumerate(SLIDES, 1):
    block = []
    block.append(Paragraph(f"DIAPOSITIVE {i:02d} · {esc(d['section']).upper()} · {esc(d['duration'])}", st["kick"]))
    block.append(Paragraph(esc(d["title"]), st["h2"]))
    png = os.path.join(RENDER, f"slide-{i:02d}.png")
    thumb_w = 8.2 * cm
    img = Image(png, width=thumb_w, height=thumb_w * 9 / 16)
    vis = [Paragraph("À L'ÉCRAN", st["label"]), Paragraph(esc(d["visual"]), st["small"])]
    head = Table([[img, vis]], colWidths=[thumb_w + 0.4 * cm, W - thumb_w - 0.4 * cm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 12)]))
    block += [Spacer(1, 4), head]
    story.append(KeepTogether(block))
    if d.get("short"):
        box = Table([[Paragraph("<b>Pendant la vidéo, dites seulement :</b><br/>" + esc(d["short"]), st["body"])]], colWidths=[W])
        box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                                 ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
        story += [Spacer(1, 6), box]
    story.append(Paragraph("DISCOURS" + (" (si vous parlez avant ou après la vidéo)" if d.get("short") else ""), st["label"]))
    for para in d["speech"].split("\n\n"):
        story.append(Paragraph(esc(para), st["speech"]))
    if d.get("tech"):
        story += [Paragraph("SI ON VOUS DEMANDE", st["label"]), Paragraph(esc(d["tech"]), st["small"])]
    if d.get("transition"):
        story += [Paragraph("TRANSITION", st["label"]), Paragraph("« " + esc(d["transition"]) + " »", st["trans"])]
    story.append(Spacer(1, 16))
    story.append(CondPageBreak(9 * cm))

# ---------------- Q&A annex
story += [PageBreak(), Paragraph("ANNEXE", st["kick"]), Paragraph("Questions probables du jury", st["h2"]), Spacer(1, 6)]
for q, a in QA:
    story += [Paragraph("<b>" + esc(q) + "</b>", st["body"]), Paragraph(esc(a), st["small"]), Spacer(1, 6)]

doc.build(story)
print("saved", OUT, "total", total)
