# -*- coding: utf-8 -*-
"""Put the two-student script (Discours_UniMate_v5_deux_etudiants.md) into the speaker notes.

Reads UniMate_Presentation_v5.pptx, writes UniMate_Presentation_v6.pptx. Slides themselves are not touched:
only the notes pages (ppt/notesSlides/*.xml), which PowerPoint shows in Presenter View and never projects.
usage: python add_notes.py
"""
import os, re
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor

FINAL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC = os.path.join(FINAL, "UniMate_Presentation_v5.pptx")
DST = os.path.join(FINAL, "UniMate_Presentation_v6.pptx")
MD = os.path.join(FINAL, "Discours_UniMate_v5_deux_etudiants.md")
NB = " "
COL = {"Étudiant 1": RGBColor(0x8A, 0x5B, 0x00), "Étudiant 2": RGBColor(0x17, 0x42, 0x3F)}


def fr(t):
    t = t.replace("« ", "«" + NB).replace(" »", NB + "»")
    return re.sub(r" ([;:!?])(?=\s|$)", lambda m: NB + m.group(1), t)


def clean(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"\*(.+?)\*", r"\1", t)
    return t.replace("`", "")


md = open(MD, encoding="utf-8").read()
notes = {}   # slide number -> dict(who, time, title, speech[list], transition)
for m in re.finditer(r"### Diapositive (\d+) : (.+?)\n\*\*(Étudiant \d)\*\* · (.+?)\n(.*?)(?=\n### |\n---|\n## |\Z)", md, re.S):
    n, title, who, dur, body = int(m.group(1)), m.group(2).strip(), m.group(3), m.group(4).strip(), m.group(5)
    trans = None
    speech = []
    for para in [p.strip() for p in body.strip().split("\n\n") if p.strip()]:
        if para.startswith("> **Transition :**"):
            trans = clean(para[len("> **Transition :**"):].strip())
        else:
            speech.append(clean(para))
    notes[n] = dict(who=who, dur=dur, title=title, speech=speech, trans=trans)

# backup demo slides (hidden) — one line each, said by Student 1 only if the video fails
for m in re.finditer(r"- \*\*Diapositive (\d+) : (.+?)\*\* — (.+)", md):
    n = int(m.group(1))
    notes[n] = dict(who="Étudiant 1", dur="10 s", title=m.group(2), speech=[clean(m.group(3)).strip("« »")],
                    trans="Revenir à la diapositive 6 (taper 6 puis Entrée).",
                    pre="SECOURS : seulement si la vidéo ne marche pas.")

qa = re.search(r"## Si on vous pose une question\n\n(.*)\Z", md, re.S).group(1).strip()
qa_lines = [clean(l[2:]) for l in qa.split("\n") if l.startswith("- ")]

prs = Presentation(SRC)
assert len(prs.slides) == 15
for i, slide in enumerate(prs.slides, 1):
    d = notes[i]
    tf = slide.notes_slide.notes_text_frame
    tf.text = ""
    lines = []   # (text, size, bold, color, italic)
    who_part = "PARTIE 1" if d["who"] == "Étudiant 1" else "PARTIE 2"
    lines.append((f"{d['who'].upper()} · {who_part} · Diapositive {i} : {d['title']} · {d['dur']}", 15, True, COL[d["who"]], False))
    if d.get("pre"):
        lines.append((d["pre"], 13, True, RGBColor(0xA6, 0x4B, 0x3A), False))
    if i == 11:
        lines.append(("(Changement de voix : l'étudiant 2 prend la parole ici.)", 13, False, RGBColor(0x5A, 0x61, 0x5E), True))
    lines.append(("", 8, False, None, False))
    for p in d["speech"]:
        lines.append((p, 18, False, None, False))
    if d["trans"]:
        lines.append(("", 8, False, None, False))
        lines.append(("→ Transition : " + d["trans"], 16, False, RGBColor(0x5A, 0x61, 0x5E), True))
    if i == 15:
        lines.append(("", 8, False, None, False))
        lines.append(("SI ON VOUS POSE UNE QUESTION", 13, True, COL["Étudiant 2"], False))
        for q in qa_lines:
            lines.append(("• " + q, 14, False, None, False))
    for k, (t, size, bold, color, italic) in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = fr(t)
        r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
        if color is not None: r.font.color.rgb = color

prs.save(DST)
print("saved", DST)
