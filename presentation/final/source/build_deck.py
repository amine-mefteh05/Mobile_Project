# -*- coding: utf-8 -*-
"""Build the editable UniMate deck (videos are inserted afterwards by PowerPoint itself, see finalize_ppt.py)."""
import copy, json, os, re
from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from PIL import Image

from content import SLIDES

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
A = os.path.join(OUT, "assets")
ICON = os.path.join(HERE, "icons")

# ---------------------------------------------------------------- design tokens (from res/values/colors.xml)
INK = "17423F"        # brand_fill / hero_bg
INK_DEEP = "0F2E2C"   # code surfaces
INK_LINE = "2B5753"   # hero_stroke
CREAM = "FBF6EE"      # on_brand
MUTED_ON_INK = "B9CFC9"
PAPER = "F7F3EC"      # bg
SURFACE = "FFFDF9"
SURF_MUTED = "EFE9DF"
STROKE = "E6DFD3"
STROKE2 = "D3CABB"
TEXT = "1B2422"
TEXT2 = "5A615E"
TEXT3 = "7E8582"
SPARK = "F0B541"      # marigold
SPARK_SOFT = "FBEFD3"
AI_SURF = "FBF3E1"
OCHRE = "8A5B00"      # spark_strong (brown)
ORANGE = "AD4E14"     # warning
PLUM = "6F5A8E"
BRICK = "A64B3A"
DENIM = "3F6487"
PINE = "2E7A70"
BRAND = "1D5C55"

HEAD = "Georgia"
BODY = "Calibri"
MONO = "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5


def rgb(h):
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- low-level helpers
def _strip_style(shape):
    st = shape._element.find(qn("p:style"))
    if st is not None:
        shape._element.remove(st)


def set_alpha(fill_fore_or_line_color_parent, alpha):
    """Add <a:alpha> to the first srgbClr under the given element."""
    clr = fill_fore_or_line_color_parent.find(".//" + qn("a:srgbClr"))
    if clr is not None:
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", str(int(alpha * 100000)))


def shadow(shape, blur=0.18, dist=0.04, alpha=0.13, color="000000"):
    spPr = shape._element.spPr
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"), blurRad=str(int(Inches(blur))), dist=str(int(Inches(dist))),
                          dir="5400000", algn="t", rotWithShape="0")
    c = etree.SubElement(sh, qn("a:srgbClr"), val=color)
    etree.SubElement(c, qn("a:alpha"), val=str(int(alpha * 100000)))


def box(s, x, y, w, h, fill=None, line=None, lw=0.75, radius=None, name=None, alpha=None, dash=None, shape=None):
    shp_type = shape or (MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE)
    sh = s.shapes.add_shape(shp_type, Inches(x), Inches(y), Inches(w), Inches(h))
    _strip_style(sh)
    if radius and shp_type == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = min(0.5, radius / min(w, h))
    if fill:
        sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            set_alpha(sh._element.spPr.find(qn("a:solidFill")), alpha)
    else:
        sh.fill.background()
    if line:
        sh.line.color.rgb = rgb(line); sh.line.width = Pt(lw)
        if dash:
            sh.line.dash_style = dash
    else:
        sh.line.fill.background()
    if name:
        sh.name = name
    sh.text_frame.text = ""
    return sh


def oval(s, x, y, d, fill, line=None, lw=1.0, name=None):
    return box(s, x, y, d, d, fill=fill, line=line, lw=lw, shape=MSO_SHAPE.OVAL, name=name)


def _apply_run(r, size=16, color=TEXT, font=BODY, bold=False, italic=False, spacing=None):
    f = r.font
    f.size = Pt(size); f.color.rgb = rgb(color); f.name = font; f.bold = bold; f.italic = italic
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:latin", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)
    if spacing is not None:
        rPr.set("spc", str(int(spacing * 100)))


def fr(t):
    t = t.replace("« ", "« ").replace(" »", " »")
    return re.sub(r" ([:;?!])", lambda m: " " + m.group(1), t)


def text(s, x, y, w, h, paras, size=16, color=TEXT, font=BODY, bold=False, italic=False, align="l",
         anchor="t", line=None, after=0, spacing=None, name=None, margin=0.0):
    """paras: str | list of paragraphs; paragraph: str | list of runs; run: str | (str, {style})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, "margin_" + side, Inches(margin))
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str):
        paras = paras.split("\n")
    base = dict(size=size, color=color, font=font, bold=bold, italic=italic, spacing=spacing)
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        if line:
            para.line_spacing = line
        para.space_after = Pt(after)
        runs = p if isinstance(p, list) else [p]
        for r in runs:
            st = dict(base)
            if isinstance(r, tuple):
                r, extra = r
                st.update(extra)
            run = para.add_run(); run.text = fr(r) if font != MONO else r
            _apply_run(run, **st)
    return tb


def img(s, path, x, y, w=None, h=None, name=None):
    pic = s.shapes.add_picture(path, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    if name:
        pic.name = name
    return pic


def img_h(path, h):
    im = Image.open(path); return h * im.width / im.height


def icon(s, name, color, x, y, d):
    return img(s, os.path.join(ICON, f"{name}_{color}.png"), x, y, d, d)


def arrow(s, x1, y1, x2, y2, color=TEXT3, width=1.5, dash=False, head=True, tail=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    _strip_style(c)
    c.line.color.rgb = rgb(color); c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    if dash:
        etree.SubElement(ln, qn("a:prstDash"), val="dash")
    if tail:
        etree.SubElement(ln, qn("a:headEnd"), type="triangle", w="med", len="med")
    if head:
        etree.SubElement(ln, qn("a:tailEnd"), type="triangle", w="med", len="med")
    return c


def elbow(s, pts, color=TEXT3, width=1.5, dash=False):
    """Polyline arrow through points (inches) built from straight connectors; head on last segment."""
    for i in range(len(pts) - 1):
        arrow(s, *pts[i], *pts[i + 1], color=color, width=width, dash=dash, head=(i == len(pts) - 2))


def transition(slide, kind="fade", adv_after=None):
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    tr = etree.Element(qn("p:transition"), spd="med")
    if adv_after is not None:
        tr.set("advTm", str(int(adv_after * 1000)))
    etree.SubElement(tr, qn("p:" + kind))
    clr = sld.find(qn("p:clrMapOvr"))
    clr.addnext(tr)


def bg(slide, color):
    f = slide.background.fill
    f.solid(); f.fore_color.rgb = rgb(color)


NOTE_HEADS = ("DIAPOSITIVE", "DISCOURS", "▶", "SI ON VOUS DEMANDE")


def notes(slide, t):
    tf = slide.notes_slide.notes_text_frame
    tf.text = ""
    for i, line in enumerate(t.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = line
        r.font.size = Pt(14)
        if line.startswith(NOTE_HEADS):
            r.font.bold = True
            r.font.color.rgb = rgb(OCHRE)


def header(s, kicker, title, dark=False, size=32, width=11.8):
    text(s, 0.75, 0.52, 10, 0.3, kicker.upper(), size=11.5, bold=True, color=(SPARK if dark else OCHRE), spacing=1.6)
    text(s, 0.75, 0.82, width, 0.95, title, size=size, font=HEAD, color=(CREAM if dark else TEXT), line=1.0)


def footer(s, n, dark=False):
    c = MUTED_ON_INK if dark else TEXT3
    text(s, 0.75, 7.02, 6, 0.25, "UniMate · Développement mobile LSI3", size=10, color=c)
    text(s, 11.6, 7.02, 1.0, 0.25, f"{n:02d}", size=10, color=c, align="r")


def mock(s, name, x, y, h, nm=None):
    p = os.path.join(A, "mockups", name + ".png")
    w = img_h(p, h)
    return img(s, p, x, y, w, h, name=nm or ("Écran " + name)), w


# mock geometry: screen box inside the shadowed mockup (from phone.compose with screen_w=540)
import phone as _ph
_fr, _box, _m, _c = _ph.build(540, 1200, True)
MOCK_W, MOCK_H = _fr.size
SCR_X, SCR_Y, SCR_W, SCR_H = _box


def mock_point(mx, my, mh, dev_x, dev_y):
    """Map a device pixel (1080x2400) inside a mockup placed at (mx,my) with height mh → slide inches."""
    k = mh / MOCK_H
    return mx + (SCR_X + dev_x / 1080 * SCR_W) * k, my + (SCR_Y + dev_y / 2400 * SCR_H) * k


# ---------------------------------------------------------------- code cards with Java/XML highlighting
KW = set("public private protected static final new return if else boolean long int void class extends "
         "implements this super null true false try catch for while String double float".split())
CODE_COLORS = dict(kw=SPARK, str="E9B48A", com="8FA9A4", typ="9ED3C7", num="E9B48A", txt=CREAM, ann="C9B3E6", xmlattr="9ED3C7")


def tokenize(line, lang):
    toks = []
    if lang == "xml":
        for m in re.finditer(r'("[^"]*")|(android:\w+|tools:\w+)|(<\/?[\w.]+|\/?>)|([^"<>/]+|.)', line):
            if m.group(1):
                toks.append((m.group(1), "str"))
            elif m.group(2):
                toks.append((m.group(2), "xmlattr"))
            elif m.group(3):
                toks.append((m.group(3), "kw"))
            else:
                toks.append((m.group(0), "txt"))
        return toks
    i = line.find("//")
    code, com = (line[:i], line[i:]) if i >= 0 else (line, "")
    for m in re.finditer(r'("(?:[^"\\]|\\.)*")|(@\w+)|(\b\d+\b)|(\b[A-Za-z_]\w*\b)|(\s+)|(.)', code):
        g = m.group(0)
        if m.group(1):
            toks.append((g, "str"))
        elif m.group(2):
            toks.append((g, "ann"))
        elif m.group(3):
            toks.append((g, "num"))
        elif m.group(4):
            if g in KW:
                toks.append((g, "kw"))
            elif g[0].isupper() and not g.isupper():
                toks.append((g, "typ"))
            else:
                toks.append((g, "txt"))
        else:
            toks.append((g, "txt"))
    if com:
        toks.append((com, "com"))
    return toks


LINE_H = 0.262   # inches per code line at 14pt


def code_card(s, x, y, w, label, code, lang="java", size=14, hl=(), name=None, label_color=MUTED_ON_INK, fill=INK_DEEP):
    lines = code.strip("\n").split("\n")
    lh = LINE_H * size / 14
    h = 0.52 + lh * len(lines) + 0.18
    card = box(s, x, y, w, h, fill=fill, radius=0.12, name=name or ("Code " + label))
    shadow(card, blur=0.2, dist=0.05, alpha=0.18)
    # label row: a small dot + file name (no stripe)
    oval(s, x + 0.25, y + 0.17, 0.1, SPARK)
    text(s, x + 0.43, y + 0.11, w - 0.6, 0.28, label, size=11, color=label_color, font=MONO)
    for i in hl:
        hb = box(s, x + 0.12, y + 0.5 + lh * i - 0.01, w - 0.24, lh + 0.02, fill=SPARK, radius=0.04, alpha=0.16, name="Ligne clé")
    paras = []
    for ln in lines:
        runs = []
        for t, kind in tokenize(ln, lang):
            st = {"color": CODE_COLORS[kind]}
            if kind == "com":
                st["italic"] = True
            runs.append((t, st))
        if not runs:
            runs = [(" ", {})]
        paras.append(runs)
    tb = text(s, x + 0.25, y + 0.5, w - 0.4, lh * len(lines) + 0.1, paras, size=size, font=MONO, color=CREAM, line=None)
    for p in tb.text_frame.paragraphs:
        p.line_spacing = Pt(size * 1.33)
    return h


def pill(s, x, y, label, fill, color, size=11, h=0.3, pad=0.14, font=BODY, bold=True, line=None):
    w = pad * 2 + len(label) * size * (0.0077 if font == MONO else 0.0063)
    box(s, x, y, w, h, fill=fill, radius=h / 2, line=line)
    text(s, x, y, w, h, label, size=size, color=color, bold=bold, align="c", anchor="m", font=font)
    return w


def step_list(s, x, y, w, steps, dark=True, gap=0.98):
    """Numbered steps: (title, technical detail)."""
    for i, (t, tech) in enumerate(steps):
        yy = y + i * gap
        oval(s, x, yy + 0.02, 0.36, SPARK)
        text(s, x, yy + 0.02, 0.36, 0.36, str(i + 1), size=14, bold=True, color=TEXT, align="c", anchor="m")
        text(s, x + 0.55, yy - 0.02, w - 0.55, 0.42, t, size=17, color=(CREAM if dark else TEXT), line=1.0)
        text(s, x + 0.55, yy + 0.4, w - 0.55, 0.32, tech, size=11.5, color=(MUTED_ON_INK if dark else TEXT2), font=MONO)


# ---------------------------------------------------------------- slides
VIDEO_META = {}
for v in ("demo_whatnow", "demo_opportunity", "demo_planweek"):
    VIDEO_META[v] = json.load(open(os.path.join(A, "videos", v + ".mp4.json")))

S = {d["key"]: d for d in SLIDES}
n = 0


def new(key, dark=False):
    global n
    n += 1
    s = prs.slides.add_slide(BLANK)
    bg(s, INK if dark else PAPER)
    transition(s, "fade")
    d = S[key]
    notes(s, presenter_notes(n, d))
    return s, d


def presenter_notes(num, d):
    """Full script for PowerPoint's Presenter View (same text as the PDF)."""
    parts = [f"DIAPOSITIVE {num:02d} · {d['section']} · durée {d['duration']}", ""]
    if d.get("short"):
        parts += ["▶ PENDANT LA VIDÉO (version courte)", d["short"], ""]
    parts += ["DISCOURS", d["speech"], ""]
    if d.get("tech"):
        parts += ["SI ON VOUS DEMANDE", d["tech"]]
    return fr("\n".join(parts).strip())


def logos_tile(s, x, y, h=0.78):
    a = os.path.join(A, "logos", "universite_sfax.png"); b = os.path.join(A, "logos", "fss.jpg")
    wa, wb = img_h(a, h * 0.78), img_h(b, h * 0.9)
    W = 0.2 + wa + 0.2 + wb + 0.2
    t = box(s, x, y, W, h, fill=SURFACE, radius=0.12, name="Logos")
    img(s, a, x + 0.2, y + h * 0.11, wa, h * 0.78, name="Logo Université de Sfax")
    img(s, b, x + 0.4 + wa, y + h * 0.05, wb, h * 0.9, name="Logo FSS")
    return W



# ============================================================== 12 slides, story-driven
# 1 — Cover -----------------------------------------------------------------
s, d = new("cover", dark=True)
logos_tile(s, 0.75, 0.6)
text(s, 0.75, 1.95, 7, 0.3, "DÉVELOPPEMENT MOBILE · LSI3 · 2026–2027", size=12, bold=True, color=SPARK, spacing=1.8)
img(s, os.path.join(A, "app_icon.png"), 0.75, 2.55, 1.05, 1.05, name="Icône UniMate")
text(s, 1.95, 2.35, 6.5, 1.4, "UniMate", size=80, font=HEAD, color=CREAM, anchor="m")
text(s, 0.75, 3.95, 6.8, 1.1, ["Savoir quoi faire, quand et où,", "dans une seule application Android"], size=24, color=MUTED_ON_INK, line=1.1)
box(s, 0.75, 5.3, 0.55, 0.04, fill=SPARK)
text(s, 0.75, 5.45, 7.2, 0.45, "Amine Mefteh  &  Chedi Dammek", size=20, font=HEAD, color=CREAM, name="Auteurs")
text(s, 0.75, 5.98, 7.2, 0.9, ["LSI3 · Matière : Développement mobile",
                              "Enseignante responsable : Rim Magdich · Faculté des Sciences de Sfax"], size=13, color=MUTED_ON_INK, after=3)
mock(s, "home", 8.15, 0.25, 7.0)

# 2 — Problem: the hook ----------------------------------------------------------
s, d = new("problem")
text(s, 0.75, 0.6, 6, 0.3, "LE PROBLÈME", size=11.5, bold=True, color=OCHRE, spacing=1.6)
text(s, 0.75, 0.95, 6.4, 1.6, "11:15", size=110, font=HEAD, color=SPARK, name="Heure")
text(s, 0.75, 2.75, 6.2, 1.9, ["Vous avez du temps libre.", [("Vous faites quoi ?", {"color": BRICK})]], size=36, font=HEAD, color=TEXT, line=1.05)
text(s, 0.75, 4.75, 5.8, 1.3, "Un examen samedi, un projet vendredi, un budget serré… et aucune application pour tout relier.",
     size=17, color=TEXT2, line=1.15)
# scattered tools on the right
box(s, 7.15, 0.75, 5.5, 5.9, fill=SURF_MUTED, radius=0.2, name="Outils séparés")
tools = [("Agenda", "ic_event", 7.65, 1.35, -5), ("Notes", "ic_book", 9.55, 1.15, 4), ("Tâches", "ic_tasks", 11.1, 1.65, -3),
         ("Cartes", "ic_map", 7.85, 3.35, 3), ("Budget", "ic_budget", 9.9, 3.1, -4), ("Messages", "ic_inbox", 8.9, 4.75, 5),
         ("Opportunités", "ic_trophy", 10.95, 4.35, -2)]
for t, ic, x, y, rot in tools:
    b = box(s, x, y, 1.35, 1.1, fill=SURFACE, line=STROKE, radius=0.16, name="Outil " + t)
    b.rotation = rot
    shadow(b, blur=0.12, dist=0.04, alpha=0.10)
    icon(s, ic, "gray", x + 0.47, y + 0.16, 0.42)
    text(s, x, y + 0.66, 1.35, 0.3, t, size=12.5, color=TEXT2, align="c")
text(s, 7.15, 6.0, 5.5, 0.4, "7 outils · 0 lien entre eux", size=15, italic=True, color=BRICK, align="c", font=HEAD)
footer(s, n)

# 3 — Solution ---------------------------------------------------------------------
s, d = new("solution", dark=True)
header(s, "La solution", d["title"], dark=True, width=7.0)
promises = [("ic_sparkle", "Il vous dit quoi faire maintenant", "et explique pourquoi"),
            ("ic_planner", "Il planifie votre semaine", "vous validez, il enregistre"),
            ("ic_location", "Il trouve où travailler", "calme, Wi-Fi, prix")]
for i, (ic, t, sub) in enumerate(promises):
    yy = 2.25 + i * 1.05
    oval(s, 0.75, yy, 0.62, SPARK)
    icon(s, ic, "ink", 0.89, yy + 0.14, 0.34)
    text(s, 1.6, yy - 0.02, 5.4, 0.42, t, size=20, color=CREAM, bold=True)
    text(s, 1.6, yy + 0.38, 5.4, 0.35, sub, size=14, color=MUTED_ON_INK)
# the relay chain
chain = ["Opportunité", "Tâche", "Plan", "Planning", "Que faire ?"]
xx, cy = 0.75, 5.75
text(s, 0.75, 5.32, 6.5, 0.3, "LES MODULES SE PASSENT LE RELAIS", size=10.5, bold=True, color=SPARK, spacing=1.4)
for i, c in enumerate(chain):
    w = pill(s, xx, cy, c, (SPARK if i == 4 else INK_LINE), (TEXT if i == 4 else CREAM), size=12.5, h=0.42)
    xx += w
    if i < 4:
        arrow(s, xx + 0.04, cy + 0.21, xx + 0.26, cy + 0.21, color=SPARK, width=1.5)
        xx += 0.3
text(s, 0.75, 6.4, 6.6, 0.3, "Hors ligne · sans compte · données sur le téléphone (SQLite)", size=12, color=MUTED_ON_INK)
mock(s, "planner", 7.45, 1.35, 5.0)
mock(s, "discover", 10.15, 1.35, 5.0)
mock(s, "home", 8.55, 0.75, 6.2)
footer(s, n, dark=True)


# 4–6 — Demos ----------------------------------------------------------------------
def demo_slide(key, num, steps, sub, under):
    s, d = new(key, dark=True)
    meta = VIDEO_META[d["video"]]
    vh = 6.35
    vw = vh * meta["size"][0] / meta["size"][1]
    vx, vy = 1.35, (SH - vh) / 2 - 0.05
    sp = os.path.join(A, "videos", "phone_shadow.png")
    k = vh / meta["size"][1]
    off = (int(468 * 0.16) - int(468 * 0.03)) * k
    shw, shh = Image.open(sp).size
    img(s, sp, vx - off, vy - off, shw * k, shh * k, name="Ombre téléphone")
    box(s, vx, vy, vw, vh, fill=INK_DEEP, name="VIDEO|" + d["video"])
    text(s, 5.75, 0.75, 6.8, 0.3, f"DÉMO {num}/3", size=11.5, bold=True, color=SPARK, spacing=1.6)
    text(s, 5.75, 1.05, 6.9, 1.0, d["title"], size=34, font=HEAD, color=CREAM, line=1.0)
    text(s, 5.75, 2.05, 6.7, 0.8, sub, size=17, color=MUTED_ON_INK, line=1.1)
    for i, t in enumerate(steps):
        yy = 3.2 + i * 0.85
        oval(s, 5.75, yy, 0.42, SPARK)
        text(s, 5.75, yy, 0.42, 0.42, str(i + 1), size=15, bold=True, color=TEXT, align="c", anchor="m")
        text(s, 6.4, yy - 0.03, 6.2, 0.5, t, size=19, color=CREAM, anchor="m")
    text(s, 5.75, 6.3, 6.9, 0.3, under, size=11.5, color=MUTED_ON_INK, font=MONO)
    return s


demo_slide("demo1", 1, ["Une tâche, et la raison", "Le temps libre jusqu'au prochain cours", "Un lieu conseillé, noté 96/100"],
           "11 h 15 : l'accueil répond tout de suite.", "RecommendationEngine.whatNow()")
demo_slide("demo2", 2, ["Un atelier ferme dans 5 jours", "« Add to tasks »", "La tâche est déjà dans la liste"],
           "Ce qu'on aurait oublié devient une tâche, en un clic.", "OpportunityController.addDeadlineAsTask()")
demo_slide("demo3", 3, ["7 séances dans le temps libre", "Vous validez, rien n'est imposé", "Les cours ne bougent jamais"],
           "7 h 50 : la semaine s'organise toute seule.", "ScheduleOptimizer.planWeek()")

# 7 — Concentration (chart + real day) ----------------------------------------------
s, d = new("focus")
header(s, "La concentration", d["title"])
box(s, 0.75, 2.0, 5.75, 4.75, fill=SURFACE, line=STROKE, radius=0.14, name="Panneau lieu")
icon(s, "ic_volume", "ochre", 1.05, 2.22, 0.36)
text(s, 1.52, 2.17, 4.8, 0.45, "Le lieu : le calme compte", size=20, font=HEAD, color=TEXT)
cd = CategoryChartData()
cd.categories = ["Coworking (bruyant)", "Café", "Lounge calme", "Bibliothèque"]
cd.add_series("Score affiché dans l'app", (70, 83, 96, 96))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.95), Inches(2.75), Inches(5.4), Inches(3.4), cd)
gf.name = "Graphique score des lieux"
ch = gf.chart
ch.has_legend = False
ch.has_title = False
plot = ch.plots[0]; plot.gap_width = 45
plot.has_data_labels = True
dl = plot.data_labels; dl.font.size = Pt(15); dl.font.bold = True; dl.font.name = BODY; dl.position = XL_LABEL_POSITION.OUTSIDE_END; dl.font.color.rgb = rgb(TEXT)
ser = plot.series[0]
ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(SPARK)
for idx in (2, 3):
    pt = ser.points[idx]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(INK)
va = ch.value_axis; va.maximum_scale = 110; va.minimum_scale = 0; va.has_major_gridlines = False; va.visible = False
ca = ch.category_axis; ca.tick_labels.font.size = Pt(13); ca.tick_labels.font.color.rgb = rgb(TEXT); ca.tick_labels.font.name = BODY
ca.format.line.color.rgb = rgb(STROKE2)
text(s, 1.05, 6.2, 5.3, 0.4, "Scores réels des 4 lieux d'exemple, sur 100.", size=11.5, color=TEXT3)
# time panel
X0, X1 = 7.15, 12.4
box(s, 6.85, 2.0, 5.75, 4.75, fill=SURFACE, line=STROKE, radius=0.14, name="Panneau temps")
icon(s, "ic_timer", "denim", 7.15, 2.22, 0.36)
text(s, 7.62, 2.17, 4.8, 0.45, "Le temps : des pauses", size=20, font=HEAD, color=TEXT)


def tx(hh, mm=0):
    return X0 + ((hh + mm / 60) - 8) / 12 * (X1 - X0)


for lab, yy in [("Cours (inchangés)", 3.2), ("Séances proposées", 4.2)]:
    text(s, X0, yy - 0.35, 3, 0.3, lab.upper(), size=10, bold=True, color=TEXT3, spacing=1.2)
    box(s, X0, yy, X1 - X0, 0.55, fill=SURF_MUTED, radius=0.06)
for h1, m1, h2, m2 in [(9, 0, 11, 0), (14, 0, 15, 30), (16, 0, 18, 0)]:
    box(s, tx(h1, m1), 3.2, tx(h2, m2) - tx(h1, m1), 0.55, fill="C9CFCC", radius=0.06)
for h1, m1, h2, m2, db in [(8, 0, 9, 0, False), (11, 0, 12, 0, False), (12, 0, 13, 30, True), (15, 30, 16, 0, True), (18, 0, 19, 0, True), (19, 0, 20, 0, False)]:
    box(s, tx(h1, m1) + 0.015, 4.2, tx(h2, m2) - tx(h1, m1) - 0.03, 0.55, fill=(SPARK if db else "F6DDA0"), radius=0.06)
text(s, tx(12), 4.2, tx(13, 30) - tx(12), 0.55, "90", size=13, bold=True, color=TEXT, align="c", anchor="m")
box(s, tx(13, 30), 4.13, tx(13, 45) - tx(13, 30), 0.69, fill=BRICK, name="Pause 15 min")
text(s, tx(13, 37) - 0.9, 4.88, 1.8, 0.3, "pause 15 min", size=12, bold=True, color=BRICK, align="c")
for hh in range(8, 21, 4):
    text(s, tx(hh) - 0.3, 5.3, 0.6, 0.25, f"{hh:02d}h", size=11, color=TEXT3, align="c")
text(s, 7.15, 5.75, 5.3, 0.8, [[("Révision de 3 h", {"bold": True, "color": TEXT}), (" → jamais d'un bloc : 90 min maximum, puis une pause.", {})]],
     size=14, color=TEXT2, line=1.1)
footer(s, n)

# 8 — Intent + extra ---------------------------------------------------------------
s, d = new("intent")
header(s, "Sous le capot · Intent", d["title"])
h1 = code_card(s, 0.75, 2.0, 7.0, "DiscoverFragment.java · on envoie",
               "Intent intent = new Intent(requireContext(),\n        StudySpotDetailsActivity.class);\nintent.putExtra(StudySpotDetailsActivity.EXTRA_PLACE_ID,\n        place.getId());\nstartActivity(intent);", size=14, hl=(2, 4))
yb = 2.0 + h1 + 0.45
arrow(s, 1.5, 2.0 + h1 + 0.04, 1.5, yb - 0.04, color=OCHRE, width=2.5)
text(s, 1.75, 2.0 + h1 + 0.05, 5.8, 0.35, "l'identifiant du lieu voyage avec l'Intent", size=13, italic=True, color=OCHRE)
code_card(s, 0.75, yb, 7.0, "StudySpotDetailsActivity.java · on reçoit",
          "placeId = getIntent().getLongExtra(EXTRA_PLACE_ID, -1);\nif (placeId > 0) {\n    loadPlaceDetails();\n}", size=14, hl=(0,))
mock(s, "discover", 8.2, 2.0, 4.6)
mock(s, "spot_details", 10.15, 1.6, 5.1)
px, py = mock_point(8.2, 2.0, 4.6, 540, 1395)
footer(s, n)

# 9 — MVC ---------------------------------------------------------------------------
s, d = new("mvc")
header(s, "Sous le capot · MVC (TP4)", d["title"], size=30)
layers = [("Vue", "TaskFormActivity", "TP4 : MainActivity", BRICK),
          ("Contrôleur", "TaskController", "TP4 : Controller", DENIM),
          ("Repository", "TaskRepository", "notre ajout", PINE),
          ("SQLite", "unimate.db", "", TEXT3)]
for i, (role, cls, tp, col) in enumerate(layers):
    yy = 2.0 + i * 1.12
    b = box(s, 0.75, yy, 4.7, 0.82, fill=SURFACE, line=STROKE, radius=0.12, name="Couche " + role)
    shadow(b, blur=0.1, dist=0.03, alpha=0.08)
    oval(s, 0.98, yy + 0.31, 0.2, col)
    text(s, 1.35, yy + 0.08, 2.0, 0.35, role, size=17, bold=True, color=TEXT)
    text(s, 1.35, yy + 0.45, 3.0, 0.3, cls, size=12.5, font=MONO, color=TEXT2)
    if tp:
        text(s, 3.3, yy + 0.25, 2.0, 0.35, tp, size=12, color=OCHRE, align="r", bold=True)
    if i < 3:
        arrow(s, 3.1, yy + 0.84, 3.1, yy + 1.1, color=TEXT2, width=1.5)
text(s, 0.75, 6.55, 4.7, 0.35, [[("Modèle : ", {"bold": True, "color": TEXT}), ("Task", {"font": MONO, "color": OCHRE, "bold": True}),
                               ("  (le Patient du TP4)", {"color": TEXT3})]], size=13.5, color=TEXT2)
h1 = code_card(s, 5.85, 2.0, 6.75, "TaskFormActivity.java · la Vue demande",
               "String error = taskController.validateTaskInput(\n        title, deadlineIso, durationStr);\nif (error != null) { … return; }\n…\nboolean success = taskController.saveTask(currentTask);",
               size=14, hl=(0, 4))
code_card(s, 5.85, 2.0 + h1 + 0.3, 6.75, "TaskController.java · le Contrôleur décide",
          "if (task.getId() <= 0) {\n    long id = taskRepo.insert(task);\n} else {\n    success = taskRepo.update(task);\n}",
          size=14, hl=(1, 3))
footer(s, n)

# 10 — From TPs to the project ------------------------------------------------------
s, d = new("tps")
header(s, "Lien avec les TP", d["title"])
cards = [("TP2", "Interfaces XML", "26 écrans et éléments\ndécrits en XML", "ic_book", PINE, "pine"),
         ("TP3", "Écouteurs", "SeekBar du TP3 →\nnos curseurs de préférences", "ic_check", DENIM, "denim"),
         ("TP4", "MVC", "Vue, Contrôleur, Modèle\n+ un Repository", "ic_tasks", BRICK, "brick"),
         ("TP5", "Intents", "20 changements d'écran,\n10 données transmises", "ic_compare", PLUM, "plum")]
for i, (tp, t, body, ic, col, cn) in enumerate(cards):
    xx = 0.75 + i * 3.0
    b = box(s, xx, 2.05, 2.75, 3.3, fill=SURFACE, line=STROKE, radius=0.16, name="TP " + tp)
    shadow(b, blur=0.12, dist=0.04, alpha=0.08)
    text(s, xx + 0.3, 2.3, 2.2, 0.6, tp, size=30, font=HEAD, color=col)
    icon(s, ic, cn, xx + 2.0, 2.4, 0.45)
    text(s, xx + 0.3, 3.15, 2.3, 0.45, t, size=21, bold=True, color=TEXT)
    text(s, xx + 0.3, 3.7, 2.35, 1.5, body.split("\n"), size=16, color=TEXT2, line=1.1)
text(s, 0.75, 5.75, 3, 0.35, "ET EN PLUS", size=11, bold=True, color=OCHRE, spacing=1.4)
xx = 0.75
for lab in ("Base SQLite", "Listes RecyclerView", "Rappels (AlarmManager)", "7 tests JUnit"):
    xx += pill(s, xx, 6.1, lab, SPARK_SOFT, OCHRE, size=13, h=0.42) + 0.18
footer(s, n)

# 11 — Conclusion -------------------------------------------------------------------
s, d = new("conclusion", dark=True)
text(s, 0.75, 0.8, 6, 0.3, "CONCLUSION", size=11.5, bold=True, color=SPARK, spacing=1.6)
text(s, 0.75, 1.2, 11.8, 1.6, [["Savoir quoi faire, quand et où,"], [("dans une seule application.", {"color": SPARK, "italic": True})]],
     size=44, font=HEAD, color=CREAM, line=1.05)
items = [("ic_inbox", "Une seule app", "tâches, planning, lieux, opportunités, budget"),
         ("ic_sparkle", "Une réponse claire", "quoi faire maintenant, et pourquoi"),
         ("ic_check", "L'étudiant décide", "l'app propose, rien n'est imposé")]
for i, (ic, t, sub) in enumerate(items):
    xx = 0.75 + i * 4.05
    oval(s, xx, 3.75, 0.7, SPARK)
    icon(s, ic, "ink", xx + 0.16, 3.91, 0.38)
    text(s, xx, 4.65, 3.8, 0.5, t, size=22, font=HEAD, color=CREAM)
    text(s, xx, 5.2, 3.6, 0.8, sub, size=15, color=MUTED_ON_INK, line=1.1)
footer(s, n, dark=True)

# 12 — Thanks ------------------------------------------------------------------------
s, d = new("thanks", dark=True)
text(s, 0.75, 1.9, 7, 1.6, "Merci.", size=88, font=HEAD, color=CREAM)
text(s, 0.75, 3.55, 7, 0.6, "Des questions ?", size=30, font=HEAD, color=SPARK)
text(s, 0.75, 4.4, 6.5, 0.8, "Démo en direct possible sur l'émulateur.", size=16, color=MUTED_ON_INK)
text(s, 0.75, 5.15, 6.8, 0.5, "Amine Mefteh  &  Chedi Dammek · LSI3", size=15, color=CREAM, name="Auteurs")
logos_tile(s, 0.75, 5.95, h=0.7)
mock(s, "discover", 8.15, 0.25, 7.0)

prs.core_properties.author = "Amine Mefteh & Chedi Dammek"
prs.core_properties.title = "UniMate"
out = os.path.join(OUT, "UniMate_Presentation_base.pptx")
prs.save(out)
print("saved", out, "slides:", n)
