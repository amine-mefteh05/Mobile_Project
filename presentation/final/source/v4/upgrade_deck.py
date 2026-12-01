# -*- coding: utf-8 -*-
"""UniMate_Presentation_v3.pptx → UniMate_Presentation_v4.pptx (v3 is left untouched).

Changes:
  * slide 3 (solution): the three real screens and the relay chain fade in, one after another;
  * new slide 4: lead-in to the video, with the five real tab screens playing in a looping phone clip;
  * new slide 5: the narrated video, full screen, starts by itself and advances to the next slide at the end;
  * new slide 6: "Relations entre les activités" diagram (from the 28 Nov deck), built step by step;
  * v3 demo slides (4–6) kept as hidden backup slides, right after slide 6;
  * the timing XML for media is the one PowerPoint itself wrote in v3 (delayed autoplay), adapted.
usage: python upgrade_deck.py <video.mp4> <video_poster.png> <video_seconds>
"""
import copy, os, re, sys
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", ".."))
A = os.path.join(FINAL, "assets")
SRC = os.path.join(FINAL, "UniMate_Presentation_v3.pptx")
DST = os.path.join(FINAL, os.environ.get("DECK_NAME", "UniMate_Presentation_v4") + ".pptx")
VOICE_NOTE = os.environ.get("VOICE_NOTE", "la voix française « Julie » de Windows (synthèse locale)")
VIDEO, VIDEO_POSTER, VIDEO_SEC = sys.argv[1], sys.argv[2], float(sys.argv[3])

INK, INK_LINE, CREAM, MUTED = "17423F", "2B5753", "FBF6EE", "B9CFC9"
PAPER, SURFACE, STROKE = "F7F3EC", "FFFDF9", "E6DFD3"
TEXT, TEXT2, TEXT3 = "1B2422", "5A615E", "7E8582"
SPARK, OCHRE, BRICK = "F0B541", "8A5B00", "A64B3A"
HEAD, BODY = "Georgia", "Calibri"
PX = 144.0  # the video is drawn at 144 px per inch: diagram coordinates are shared with the video scene

prs = Presentation(SRC)
BLANK = prs.slide_layouts[6]


def rgb(h): return RGBColor.from_string(h)


def _strip(sh):
    st = sh._element.find(qn("p:style"))
    if st is not None: sh._element.remove(st)


def box(s, x, y, w, h, fill=None, line=None, lw=1.0, radius=None, name=None):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                            Inches(x), Inches(y), Inches(w), Inches(h))
    _strip(sh)
    if radius: sh.adjustments[0] = min(0.5, radius / min(w, h))
    if fill: sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
    else: sh.fill.background()
    if line: sh.line.color.rgb = rgb(line); sh.line.width = Pt(lw)
    else: sh.line.fill.background()
    if name: sh.name = name
    return sh


def fr(t):
    t = t.replace("« ", "« ").replace(" »", " »")
    return re.sub(r" ([:;?!])", " \\1", t)


def runs_into(tf, paras, size, color, font, bold=False, italic=False, align="l", spacing=None, line=None):
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER}[align]
        if line: para.line_spacing = line
        for r in (p if isinstance(p, list) else [p]):
            st = dict(size=size, color=color, font=font, bold=bold, italic=italic)
            if isinstance(r, tuple): r, extra = r; st.update(extra)
            run = para.add_run(); run.text = fr(r)
            f = run.font; f.size = Pt(st["size"]); f.color.rgb = rgb(st["color"]); f.name = st["font"]
            f.bold = st["bold"]; f.italic = st["italic"]
            rPr = run._r.get_or_add_rPr()
            for tag in ("a:latin", "a:cs"):
                el = rPr.find(qn(tag))
                if el is None: el = etree.SubElement(rPr, qn(tag))
                el.set("typeface", st["font"])
            if spacing: rPr.set("spc", str(int(spacing * 100)))


def text(s, x, y, w, h, paras, size=16, color=TEXT, font=BODY, bold=False, italic=False, align="l", anchor="t",
         spacing=None, line=None, name=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = None
    for side in ("left", "right", "top", "bottom"): setattr(tf, "margin_" + side, 0)
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE}[anchor]
    runs_into(tf, paras if isinstance(paras, list) else paras.split("\n"), size, color, font, bold, italic, align, spacing, line)
    if name: tb.name = name
    return tb


def arrow(s, x1, y1, x2, y2, color=TEXT3, width=1.5, name=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    _strip(c)
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"), type="triangle", w="med", len="med")
    if name: c.name = name
    return c


def bg(s, color):
    f = s.background.fill; f.solid(); f.fore_color.rgb = rgb(color)


def fade_transition(s, adv_after=None):
    sld = s._element
    for old in sld.findall(qn("p:transition")): sld.remove(old)
    tr = etree.Element(qn("p:transition"), spd="med")
    if adv_after is not None: tr.set("advTm", str(int(adv_after * 1000)))
    etree.SubElement(tr, qn("p:fade"))
    timing = sld.find(qn("p:timing"))
    (timing.addprevious if timing is not None else sld.find(qn("p:clrMapOvr")).addnext)(tr)


def footer(s, n, dark=False):
    c = MUTED if dark else TEXT3
    text(s, 0.75, 7.02, 6, 0.25, "UniMate · Développement mobile LSI3", size=10, color=c)
    tb = text(s, 11.6, 7.02, 1.0, 0.25, f"{n:02d}", size=10, color=c)
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT


NOTE_HEADS = ("DIAPOSITIVE", "DISCOURS", "▶", "SI ON VOUS DEMANDE")


def notes(s, t):
    ns = s.notes_slide
    if ns.notes_text_frame is None:
        # the notes master of v3 has no body placeholder: copy the one PowerPoint wrote on slide 1's notes
        src = prs.slides[0].notes_slide.notes_placeholder._element
        ns.shapes._spTree.append(copy.deepcopy(src))
    tf = ns.notes_text_frame; tf.text = ""
    for i, ln in enumerate(fr(t).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = ln; r.font.size = Pt(14)
        if ln.startswith(NOTE_HEADS): r.font.bold = True; r.font.color.rgb = rgb(OCHRE)


# ------------------------------------------------------------------ timing XML
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


def _root_open():
    return ('<p:timing xmlns:p="%s"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
            '<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
            '<p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/>'
            '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>'
            '<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>' % P_NS)


_ROOT_CLOSE_SEQ = ('</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
                   '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
                   '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>')


def set_timing(s, xml):
    sld = s._element
    for old in sld.findall(qn("p:timing")): sld.remove(old)
    el = etree.fromstring(xml)
    ext = sld.find(qn("p:extLst"))
    if ext is not None: ext.addprevious(el)
    else: sld.append(el)
    # transition must come before timing
    tr = sld.find(qn("p:transition"))
    if tr is not None: el.addprevious(tr)


def fades_timing(items):
    """items: list of (shape, delay_ms, dur_ms). All start automatically when the slide appears ("With previous" + delay)."""
    ids = [5]
    def nid():
        ids[0] += 1; return ids[0] - 1
    body, bld = [], []
    for i, (sh, delay, dur) in enumerate(items):
        spid = sh.shape_id
        is_sp = sh._element.tag == qn("p:sp")
        grp = ' grpId="0"' if is_sp else ""
        node = "afterEffect" if i == 0 else "withEffect"
        a, b, c = nid(), nid(), nid()
        body.append(
            f'<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold"{grp} nodeType="{node}">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
            f'<p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
            f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>')
        if is_sp:
            bld.append(f'<p:bldP spid="{spid}" grpId="0" animBg="1"/>')
    xml = _root_open() + "".join(body) + _ROOT_CLOSE_SEQ + "</p:childTnLst></p:cTn></p:par></p:tnLst>"
    if bld: xml += "<p:bldLst>" + "".join(bld) + "</p:bldLst>"
    return xml + "</p:timing>"


def media_timing(spid, delay_ms, loop=False, vol=80000):
    """Same structure PowerPoint wrote in v3 (mediacall playFrom after previous, then the media node)."""
    rep = ' repeatCount="indefinite"' if loop else ""
    return (_root_open() +
            f'<p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect">'
            f'<p:stCondLst><p:cond delay="{delay_ms}"/></p:stCondLst><p:childTnLst><p:cmd type="call" cmd="playFrom(0.0)">'
            f'<p:cBhvr><p:cTn id="6" dur="1" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>'
            f'</p:childTnLst></p:cTn></p:par>' + _ROOT_CLOSE_SEQ +
            f'<p:video><p:cMediaNode vol="{vol}"><p:cTn id="7"{rep} fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/>'
            f'</p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')


def movie(s, path, poster, x, y, w, h, name):
    mv = s.shapes.add_movie(path, Inches(x), Inches(y), Inches(w), Inches(h), poster_frame_image=poster, mime_type="video/mp4")
    mv.name = name
    return mv


# ------------------------------------------------------------------ 3: solution → staggered entrance of screens + chain
s3 = prs.slides[2]
named = {sh.name: sh for sh in s3.shapes}
phones = [named[n] for n in ("Écran planner", "Écran discover", "Écran home")]
chain = [sh for sh in s3.shapes if sh.top >= Inches(5.7) and sh.top <= Inches(6.25) and sh.left < Inches(7.3)]
items = [(phones[0], 300, 600), (phones[1], 550, 600), (phones[2], 850, 700)]
for i, sh in enumerate(sorted(chain, key=lambda z: z.left)):
    items.append((sh, 1600 + int((sh.left - Inches(0.75)) / Inches(1)) * 180, 400))
set_timing(s3, fades_timing(items))

# ------------------------------------------------------------------ new 4: lead-in
mins, secs = divmod(int(round(VIDEO_SEC)), 60)
dur_label = f"{mins} min {secs:02d}"
s4 = prs.slides.add_slide(BLANK); bg(s4, INK); fade_transition(s4)
text(s4, 0.75, 0.75, 7, 0.3, f"DÉMONSTRATION · VIDÉO DE {dur_label.upper()}", size=11.5, bold=True, color=SPARK, spacing=1.6)
text(s4, 0.75, 1.1, 7.2, 1.0, "UniMate, en vrai", size=40, font=HEAD, color=CREAM, name="Titre")
text(s4, 0.75, 2.0, 7.0, 0.9, "Une vidéo de l'application réelle, commentée et sous-titrée en français.", size=18, color=MUTED, line=1.1)
watch = ["« Que faire maintenant ? »", "De l'opportunité à la tâche", "Proposer sans imposer : « Plan week »",
         "Où travailler, et les liens entre les écrans"]
lead_items = []
for i, t in enumerate(watch):
    yy = 3.15 + i * 0.78
    o = s4.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.75), Inches(yy), Inches(0.42), Inches(0.42)); _strip(o)
    o.fill.solid(); o.fill.fore_color.rgb = rgb(SPARK); o.line.fill.background()
    tf = o.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    runs_into(tf, [str(i + 1)], 15, TEXT, BODY, bold=True, align="c")
    lb = text(s4, 1.4, yy - 0.01, 6.2, 0.45, t, size=19, color=CREAM, anchor="m")
    lead_items += [(o, 300 + i * 250, 400), (lb, 300 + i * 250, 400)]
text(s4, 0.75, 6.35, 7.2, 0.4, "À droite, en boucle et sans son : les cinq écrans réels (Home, Planner, Discover, Tasks, Profile).",
     size=11, color=MUTED)
tour = os.path.join(A, "videos", "screen_tour.mp4")
th = 6.6; tw = th * 748 / 1408
mv = movie(s4, tour, os.path.join(A, "videos", "screen_tour_poster.png"), 8.6, (7.5 - th) / 2 - 0.05, tw, th, "Boucle écrans réels")
footer(s4, 4, dark=True)
set_timing(s4, media_timing(mv.shape_id, 0, loop=True, vol=0))
notes(s4, "DIAPOSITIVE 04 · Démonstration · durée 0:15\n\n"
          "DISCOURS\nPlutôt qu'un long discours, voici l'application en vrai. La vidéo dure " + dur_label +
          " ; elle montre les trois usages principaux, puis la façon dont les écrans se passent le relais.\n\n"
          "La boucle à droite démarre seule (écrans réels, sans son). Cliquez pour lancer la vidéo.")

# ------------------------------------------------------------------ new 5: the video, full screen
s5 = prs.slides.add_slide(BLANK); bg(s5, INK)
v = movie(s5, VIDEO, VIDEO_POSTER, 0, 0, 13.333, 7.5, "Vidéo UniMate (narration FR, sous-titres incrustés)")
fade_transition(s5, adv_after=VIDEO_SEC + 1.5)
set_timing(s5, media_timing(v.shape_id, 500, loop=False, vol=100000))
notes(s5, f"DIAPOSITIVE 05 · Vidéo · durée {dur_label}\n\n"
          "▶ PENDANT LA VIDÉO\nNe rien dire : la narration et les sous-titres sont dans la vidéo. Elle démarre seule 0,5 s "
          "après l'apparition de la diapositive ; la suivante arrive automatiquement à la fin.\n"
          "Un clic sur la vidéo la met en pause ; un clic ailleurs passe à la diapositive suivante.\n\n"
          "SI ON VOUS DEMANDE\nLa voix est synthétique : " + VOICE_NOTE + ". Captures et vidéos : "
          "émulateur Pixel 6, application compilée depuis ce dépôt.")

# ------------------------------------------------------------------ new 6: relations between activities (return slide)
s6 = prs.slides.add_slide(BLANK); bg(s6, PAPER); fade_transition(s6)
text(s6, 0.75, 0.48, 11, 0.3, "RETOUR À LA PRÉSENTATION · RELATIONS ENTRE LES ACTIVITÉS", size=11.5, bold=True, color=OCHRE, spacing=1.6)
text(s6, 0.75, 0.78, 11.8, 0.8, "Chaque écran passe le relais au suivant", size=32, font=HEAD, color=TEXT)
BW, BH = 270 / PX, 118 / PX
NODES = {"opp": (110, 250, "Opportunité", "Discover", "n"), "task": (470, 250, "Tâche", "Tasks", "n"),
         "plan": (830, 250, "Plan my week", "Planner", "n"), "sess": (1190, 250, "Séances au planning", "Planner", "n"),
         "now": (1550, 250, "Que faire maintenant ?", "Home", "h"), "rem": (470, 560, "Rappel", "notification le jour J", "n"),
         "prof": (830, 560, "Profil", "heures d'étude, poids", "b"), "bud": (1190, 560, "Budget", "dépenses de la semaine", "b"),
         "place": (1550, 560, "Lieu recommandé", "Discover", "h")}
STY = {"n": (SURFACE, STROKE), "h": ("F8E9DF", BRICK), "b": ("E3ECEA", INK_LINE)}
shp = {}
for k, (x, y, t1, t2, st) in NODES.items():
    fill, ln = STY[st]
    b = box(s6, x / PX, y / PX, BW, BH, fill=fill, line=ln, lw=1.25, radius=0.1, name="Activité " + t1)
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for side in ("left", "right", "top", "bottom"): setattr(tf, "margin_" + side, Inches(0.06))
    runs_into(tf, [[(t1, {"bold": True})], [(t2, {"size": 12.5, "color": TEXT2})]], 15.5, TEXT, BODY, align="c", line=1.0)
    shp[k] = b


def pts(a, b):
    ax, ay = NODES[a][:2]; bx, by = NODES[b][:2]
    ax, ay, bx, by = ax / PX, ay / PX, bx / PX, by / PX
    g = 0.06
    if ay == by: return ax + BW + g, ay + BH / 2, bx - g, by + BH / 2
    if by > ay: return ax + BW / 2, ay + BH + g, bx + BW / 2, by - g
    return ax + BW / 2, ay - g, bx + BW / 2, by + BH + g


EDGES = [("opp", "task", "« Add to tasks » :\nla date limite devient une tâche", "below"),
         ("task", "plan", "priorité, échéance,\ndurée estimée", "below"),
         ("task", "rem", "", None),
         ("plan", "sess", "seulement après\nvalidation", "below"),
         ("sess", "now", "temps libre jusqu'au\nprochain événement", "below"),
         ("now", "place", "si 60 min\nlibres ou plus", "right"),
         ("prof", "plan", "les heures limitent Plan my week ;\nles poids classent les lieux", "under"),
         ("bud", "place", "budget serré (80 %) :\npoids du prix doublé", "under")]
edge_shapes = []
for a, b_, note, pos in EDGES:
    x1, y1, x2, y2 = pts(a, b_)
    col = INK_LINE if a in ("prof", "bud") else TEXT3
    ar = arrow(s6, x1, y1, x2, y2, color=col, width=1.5, name=f"Lien {a} → {b_}")
    nt = None
    if note:
        if pos == "below":
            cx = (x1 + x2) / 2 + (40 / PX if a == "task" else 0); ty = NODES[a][1] / PX + BH + 0.14
        elif pos == "right":
            cx = x1 + 95 / PX; ty = (y1 + y2) / 2 - 0.22
        else:
            cx = NODES[a][0] / PX + BW / 2; ty = NODES[a][1] / PX + BH + 0.1
        nt = text(s6, cx - 1.35, ty, 2.7, 0.45, note.split("\n"), size=11.5, color=TEXT2, align="c", line=1.0,
                  name="Note " + a + "→" + b_)
    edge_shapes.append((a, b_, ar, nt))
nav = box(s6, 1.9, 5.43, 9.53, 0.43, fill="E3ECEA", radius=0.21, name="Navigation Intent")
tf = nav.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
for side in ("top", "bottom"): setattr(tf, "margin_" + side, 0)
runs_into(tf, ["Changer d'écran : Intent explicite + identifiant (putExtra), puis relecture dans SQLite"], 13.5, INK, BODY,
          bold=True, align="c")
src = text(s6, 0.75, 6.3, 11.8, 0.5, "Liens vérifiés dans le code : OpportunityController.addDeadlineAsTask, ScheduleOptimizer.planWeek, "
           "RecommendationEngine.whatNow, StudySpotScorer, BudgetAnalyzer. Schéma repris de la présentation du 28 novembre.",
           size=10.5, color=TEXT3)
footer(s6, 6)
# build order follows the relay, about 5 s in total
order = [("opp", 300), ("task", 750), ("plan", 1350), ("rem", 1500), ("sess", 1950), ("now", 2550), ("place", 3150),
         ("prof", 3750), ("bud", 4250)]
items = [(shp[k], d, 450) for k, d in order]
start = dict(order)
for a, b_, ar, nt in edge_shapes:
    d = max(start[a], start[b_]) + 250
    items.append((ar, d, 350))
    if nt is not None: items.append((nt, d + 150, 400))
items.append((nav, 5000, 500))
items.sort(key=lambda z: z[1])
set_timing(s6, fades_timing(items))
notes(s6, "DIAPOSITIVE 06 · Retour · durée 0:40\n\n"
          "DISCOURS\nCe que la vidéo a montré tient dans ce schéma. Une opportunité devient une tâche ; la tâche est "
          "planifiée, seulement après validation ; et l'accueil dit quoi faire pendant le temps libre, avec un lieu si l'on "
          "a au moins une heure.\n\nEn dessous, ce qui règle tout ça : le profil fixe les heures d'étude et les poids des "
          "critères, et un budget presque épuisé double le poids du prix.\n\nPour passer d'un écran à l'autre, on utilise un "
          "Intent : c'est la diapositive suivante.\n\n"
          "SI ON VOUS DEMANDE\nLe schéma s'affiche tout seul en 5 secondes. Les trois démos détaillées de la v3 sont "
          "gardées en diapositives masquées juste après (clic droit → Afficher la diapositive, ou les appeler pendant les questions).")

# ------------------------------------------------------------------ reorder: new slides after 3; hide v3 demos (4–6)
lst = prs.slides._sldIdLst
ids = list(lst)
old, new = ids[:12], ids[12:]
order_ids = old[:3] + new + old[3:6] + old[6:]
for el in ids: lst.remove(el)
for el in order_ids: lst.append(el)
for sl in list(prs.slides)[6:9]:
    sl._element.set("show", "0")

prs.core_properties.title = "UniMate"
prs.core_properties.author = "Amine Mefteh & Chedi Dammek"
prs.save(DST)
print("saved", DST, "slides:", len(prs.slides))
