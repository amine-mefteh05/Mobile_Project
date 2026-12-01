# -*- coding: utf-8 -*-
"""Render the UniMate presentation video (1920x1080, 30 fps) with French narration and subtitles.

Inputs : real emulator screenshots/mockups and demo recordings in ../../assets, narration timings
         produced by synth.py (timing.json + one WAV per scene).
Outputs: MP4 (H.264 + AAC, burned-in subtitles), SRT, VTT, and a few still frames for review.

usage: python build_video.py <voice_dir> <out_dir>
"""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg
from narration import fr

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.abspath(os.path.join(HERE, "..", ".."))
ASSETS = os.path.join(FINAL, "assets")
sys.path.insert(0, os.path.join(HERE, ".."))
VOICE, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FF = imageio_ffmpeg.get_ffmpeg_exe()
PREVIEW = os.environ.get("PREVIEW")          # "t1,t2,..." → only write those frames as PNG

W, H, FPS = 1920, 1080, 30
XF = 0.5                                     # cross-fade between scenes (s)

# ------------------------------------------------------------------ palette (res/values/colors.xml, as in the deck)
def hx(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
INK, INK_DEEP, INK_LINE = hx("17423F"), hx("0F2E2C"), hx("2B5753")
CREAM, MUTED = hx("FBF6EE"), hx("B9CFC9")
PAPER, SURFACE, SURF_MUTED, STROKE = hx("F7F3EC"), hx("FFFDF9"), hx("EFE9DF"), hx("E6DFD3")
TEXT, TEXT2, TEXT3 = hx("1B2422"), hx("5A615E"), hx("7E8582")
SPARK, SPARK_SOFT, OCHRE, BRICK, DENIM = hx("F0B541"), hx("FBEFD3"), hx("8A5B00"), hx("A64B3A"), hx("3F6487")

FONTS = {"serif": "georgia.ttf", "serif_i": "georgiai.ttf", "sans": "calibri.ttf", "sans_b": "calibrib.ttf",
         "mono": "consola.ttf"}
_fc = {}


def font(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(os.path.join("C:/Windows/Fonts", FONTS[name]), size)
    return _fc[k]


# ------------------------------------------------------------------ easing / timing helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def appear(t, t0, d=0.55): return ease((t - t0) / d)


# ------------------------------------------------------------------ cached RGBA elements
_tc = {}


def wrap(text, f, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split(" "):
            test = (cur + " " + w).strip()
            if cur and f.getlength(test) > maxw:
                lines.append(cur); cur = w
            else:
                cur = test
        lines.append(cur)
    return lines


def txt(text, fname, size, color, maxw=None, line=1.18, spacing=0, align="l"):
    """Text as an RGBA image (cached)."""
    k = (text, fname, size, color, maxw, line, spacing, align)
    if k in _tc:
        return _tc[k]
    f = font(fname, size)
    lines = wrap(text, f, maxw) if maxw else text.split("\n")
    lh = int(size * line)
    def lw(s): return f.getlength(s) + spacing * max(0, len(s) - 1)
    wmax = int(max(lw(s) for s in lines)) + 4
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (wmax, lh * (len(lines) - 1) + asc + desc + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(lines):
        x = 0 if align == "l" else (wmax - lw(s)) / 2 if align == "c" else wmax - lw(s)
        if spacing:
            for ch in s:
                d.text((x, i * lh), ch, font=f, fill=color + (255,)); x += f.getlength(ch) + spacing
        else:
            d.text((x, i * lh), s, font=f, fill=color + (255,))
    _tc[k] = im
    return im


def rrect(w, h, r, fill, outline=None, width=0, alpha=255):
    k = ("rr", w, h, r, fill, outline, width, alpha)
    if k in _tc:
        return _tc[k]
    s = 3
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, w * s - 1, h * s - 1), radius=r * s,
                                         fill=(fill + (alpha,)) if fill else None,
                                         outline=(outline + (255,)) if outline else None, width=width * s)
    im = im.resize((w, h), Image.LANCZOS)
    _tc[k] = im
    return im


def circle(d, fill):
    return rrect(d, d, d // 2, fill)


def load(path, h=None, w=None):
    k = ("img", path, h, w)
    if k in _tc:
        return _tc[k]
    im = Image.open(path).convert("RGBA")
    if h:
        im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    elif w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    _tc[k] = im
    return im


def mock(name, h): return load(os.path.join(ASSETS, "mockups", name + ".png"), h=h)
def icon(name, kind, d): return load(os.path.join(ASSETS, "icons", f"{name}_{kind}.png"), h=d)


def put(canvas, im, x, y, a=1.0, scale=1.0, rot=0, dy=0.0, anchor="tl"):
    """Composite RGBA `im` on `canvas` with opacity a (0..1), optional scale/rotation."""
    if a <= 0.003:
        return
    if scale != 1.0:
        im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if a < 0.999:
        im = im.copy(); al = im.getchannel("A").point(lambda v: int(v * a)); im.putalpha(al)
    if anchor == "c":
        x, y = x - im.width / 2, y - im.height / 2
    elif anchor == "tc":
        x = x - im.width / 2
    canvas.alpha_composite(im, (int(round(x)), int(round(y + dy))))


def rise(canvas, im, x, y, t, t0, d=0.6, dist=24, **kw):
    """Fade-in + short upward movement starting at t0."""
    a = appear(t, t0, d)
    put(canvas, im, x, y, a=a, dy=(1 - a) * dist, **kw)
    return a


def bg(color):
    return Image.new("RGBA", (W, H), color + (255,))


def kicker(c, text, x, y, color, t=99, t0=0):
    rise(c, txt(text.upper(), "sans_b", 26, color, spacing=4), x, y, t, t0, dist=10)


def line(c, p1, p2, color, width=3, a=1.0):
    if a <= 0: return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.line([p1, p2], fill=color + (int(255 * a),), width=width)
    c.alpha_composite(layer)


def arrow(c, p1, p2, color, width=3, a=1.0, head=14, progress=1.0):
    """Arrow drawn progressively from p1 to p2 (progress 0..1)."""
    if a <= 0 or progress <= 0: return
    x1, y1 = p1; x2, y2 = p2
    xe, ye = x1 + (x2 - x1) * progress, y1 + (y2 - y1) * progress
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = color + (int(255 * a),)
    ang = math.atan2(ye - y1, xe - x1)
    d.line([(x1, y1), (xe - math.cos(ang) * head * 0.6, ye - math.sin(ang) * head * 0.6)], fill=col, width=width)
    if progress > 0.6:
        pts = [(xe, ye), (xe - head * math.cos(ang - 0.45), ye - head * math.sin(ang - 0.45)),
               (xe - head * math.cos(ang + 0.45), ye - head * math.sin(ang + 0.45))]
        d.polygon(pts, fill=col)
    c.alpha_composite(layer)


def pill(text, fill, color, size=30, padx=26, h=60, bold=True):
    k = ("pill", text, fill, color, size, padx, h, bold)
    if k in _tc: return _tc[k]
    t = txt(text, "sans_b" if bold else "sans", size, color)
    im = rrect(int(t.width + 2 * padx), h, h // 2, fill).copy()
    im.alpha_composite(t, (padx, int((h - t.height) / 2) + 2))
    _tc[k] = im
    return im


# ------------------------------------------------------------------ phone mockup geometry (same as build_deck.py)
import phone as _ph
_fr, _box, _m, _c = _ph.build(540, 1200, True)
MOCK_W, MOCK_H = _fr.size
SCR_X, SCR_Y, SCR_W, SCR_H = _box


def mock_pt(mx, my, mh, dev_x, dev_y):
    """Device pixel (1080x2400) inside a mockup drawn at (mx, my) with height mh → frame pixel."""
    k = mh / MOCK_H
    return mx + (SCR_X + dev_x / 1080 * SCR_W) * k, my + (SCR_Y + dev_y / 2400 * SCR_H) * k


def highlight(c, x, y, w, h, a, color=SPARK):
    if a <= 0: return
    put(c, rrect(int(w), int(h), 18, None, outline=color, width=4), x, y, a=a)


# ------------------------------------------------------------------ demo clips (real emulator recordings)
class Clip:
    def __init__(self, name, speed, h, skip=0.0):
        path = os.path.join(ASSETS, "videos", name + ".mp4")
        self.h = h
        self.w = round(528 * h / 1100 / 2) * 2
        self.p = subprocess.Popen([FF, "-loglevel", "error", "-ss", f"{skip:.2f}", "-i", path, "-vf",
                                   f"setpts=PTS/{speed},fps={FPS},scale={self.w}:{h}:flags=lanczos",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        n = self.w * self.h * 3
        buf = self.p.stdout.read(n)
        if len(buf) == n:
            self.last = Image.frombuffer("RGB", (self.w, self.h), buf, "raw", "RGB", 0, 1).convert("RGBA")
        return self.last


def clip_len(name):
    out = subprocess.run([FF, "-i", os.path.join(ASSETS, "videos", name + ".mp4")], capture_output=True, text=True).stderr
    hms = out.split("Duration: ")[1].split(",")[0].split(":")
    return float(hms[0]) * 3600 + float(hms[1]) * 60 + float(hms[2])


# ------------------------------------------------------------------ timeline
_tj = json.load(open(os.path.join(VOICE, "timing.json"), encoding="utf-8"))
_scenes = _tj["scenes"] if isinstance(_tj, dict) else _tj
VOICE_NAME = _tj.get("voice", "Microsoft Julie") if isinstance(_tj, dict) else "Microsoft Julie"
TIM = {s["key"]: s for s in _scenes}
ORDER = [s["key"] for s in _scenes]
LEAD = {"title": 1.2, "problem": 0.5, "whatnow": 0.6, "opportunity": 0.6, "planweek": 0.6, "relations": 0.6}
TAIL = {"closing": 2.6, "relations": 1.6, "places": 1.0}
CLIPS = {"whatnow": dict(name="demo_whatnow", skip=0.0),
         "opportunity": dict(name="demo_opportunity", skip=3.8),
         "planweek": dict(name="demo_planweek", skip=0.0, max_speed=1.1)}

SC = {}
t0 = 0.0
for k in ORDER:
    lead, tail = LEAD.get(k, 0.6), TAIL.get(k, 0.8)
    dur = lead + TIM[k]["dur"] + tail
    if k in CLIPS:
        cl = CLIPS[k]
        length = clip_len(cl["name"]) - cl["skip"]
        speed = clamp(length / dur, 1.0, cl.get("max_speed", 1.6))
        cl["speed"] = speed
        dur = max(dur, length / speed + 0.3)
    SC[k] = dict(start=t0, dur=dur, lead=lead)
    t0 += dur - XF
TOTAL = t0 + XF
print("durée totale %.1f s" % TOTAL)
for k in ORDER:
    print(f"  {k:12s} {SC[k]['start']:6.1f} → {SC[k]['start'] + SC[k]['dur']:6.1f}" +
          (f"  (clip ×{CLIPS[k]['speed']:.2f})" if k in CLIPS else ""))


def cue(k, i):
    """Local time (s, within scene k) at which subtitle chunk i starts being spoken."""
    return SC[k]["lead"] + TIM[k]["chunks"][i]["start"]


# ------------------------------------------------------------------ scenes
def s_title(t):
    c = bg(INK); k = "title"
    a = rise(c, load(os.path.join(ASSETS, "app_icon.png"), h=150), 170, 300, t, 0.2)
    rise(c, txt("UniMate", "serif", 168, CREAM), 360, 262, t, 0.35)
    rise(c, txt("Savoir quoi faire, quand et où,\ndans une seule application Android", "sans", 46, MUTED, line=1.25),
         175, 520, t, cue(k, 0))
    bar = ease((t - cue(k, 1)) / 0.7)
    if bar > 0:
        put(c, rrect(max(2, int(90 * bar)), 6, 3, SPARK), 175, 690)
    rise(c, txt("Amine Mefteh & Chedi Dammek · LSI3 · Développement mobile", "sans", 30, MUTED), 175, 720, t, cue(k, 1) + 0.2)
    a = appear(t, 0.5, 0.9)
    put(c, mock("home", 960), 1170 + (1 - a) * 80, 20 + math.sin(t * 0.9) * 4, a=a)
    return c


TOOLS = [("Agenda", "ic_event", 1090, 190, -5), ("Notes", "ic_book", 1360, 160, 4), ("Tâches", "ic_tasks", 1600, 230, -3),
         ("Cartes", "ic_map", 1120, 450, 3), ("Budget", "ic_budget", 1400, 420, -4), ("Messages", "ic_inbox", 1250, 660, 5),
         ("Opportunités", "ic_trophy", 1540, 610, -2)]


def tool_card(label, ic):
    k = ("tool", label)
    if k in _tc: return _tc[k]
    im = rrect(200, 160, 22, SURFACE, outline=STROKE, width=2).copy()
    im.alpha_composite(icon(ic, "ink", 58), (71, 26))
    t = txt(label, "sans", 26, TEXT2)
    im.alpha_composite(t, (int((200 - t.width) / 2), 100))
    _tc[k] = im
    return im


def s_problem(t):
    c = bg(PAPER); k = "problem"
    kicker(c, "Le problème", 150, 110, OCHRE, t, 0.1)
    rise(c, txt("11:15", "serif", 230, SPARK), 140, 140, t, 0.15, d=0.8)
    rise(c, txt("Prochain cours : 14:00", "sans", 40, TEXT2), 152, 425, t, cue(k, 1))
    for i, lab in enumerate(["Examen samedi", "Projet vendredi", "Budget serré"]):
        rise(c, pill(lab, SPARK_SOFT, OCHRE, size=30), 152 + [0, 262, 538][i], 500, t, cue(k, 2) + i * 0.35)
    rise(c, txt("Vous faites quoi ?\nEt où ?", "serif", 64, BRICK, line=1.1), 150, 615, t, cue(k, 3))
    put(c, rrect(830, 760, 30, SURF_MUTED), 1010, 110, a=appear(t, 0.3, 0.8))
    drift = ease((t - cue(k, 5)) / 1.2)
    for i, (lab, ic, x, y, rot) in enumerate(TOOLS):
        a = appear(t, cue(k, 4) + i * 0.32, 0.5)
        cx, cy = x + 100 - 1425, y + 80 - 450
        dx, dy = cx * 0.06 * drift, cy * 0.06 * drift
        put(c, tool_card(lab, ic), x + dx, y + dy + (1 - a) * 18 + math.sin(t * 1.3 + i) * 3, a=a, rot=rot)
    rise(c, txt("7 outils · 0 lien entre eux", "serif_i", 40, BRICK), 1425, 800, t, cue(k, 5), anchor="tc")
    return c


def s_audience(t):
    c = bg(PAPER); k = "audience"
    z = 1.0 + 0.04 * ease_io(t / SC[k]["dur"])
    put(c, mock("home", 960), 560, 500, a=appear(t, 0.0, 0.6), scale=z, anchor="c")
    kicker(c, "Pour qui ?", 1000, 170, OCHRE, t, 0.1)
    rise(c, txt("Pour les étudiants", "serif", 76, TEXT), 995, 215, t, cue(k, 0))
    rows = [("ic_profile", "Pas de compte, pas de serveur", cue(k, 1) + 1.2),
            ("ic_home", "Tout reste sur le téléphone", cue(k, 1)),
            ("ic_check", "Fonctionne hors ligne (SQLite)", cue(k, 2))]
    for i, (ic, lab, tt) in enumerate(rows):
        y = 380 + i * 120
        a = rise(c, circle(84, SPARK), 1000, y, t, tt)
        put(c, icon(ic, "ink", 46), 1019, y + 19, a=a, dy=(1 - a) * 24)
        rise(c, txt(lab, "sans", 42, TEXT), 1112, y + 16, t, tt + 0.08)
    return c


TABS = [("home", "Accueil", "Home"), ("planner", "Planning", "Planner"), ("discover", "Découvrir", "Discover"),
        ("tasks", "Tâches", "Tasks"), ("profile", "Profil", "Profile")]
CHAIN = ["Opportunité", "Tâche", "Plan", "Planning", "Que faire ?"]


def chain_row(c, t, t0, y, dark=True, x0=None):
    pills = [pill(s, SPARK if i == 4 else (INK_LINE if dark else SURFACE), TEXT if (i == 4 or not dark) else CREAM, size=32, h=64)
             for i, s in enumerate(CHAIN)]
    gap = 70
    total = sum(p.width for p in pills) + gap * (len(pills) - 1)
    x = (W - total) / 2 if x0 is None else x0
    for i, p in enumerate(pills):
        ti = t0 + i * 0.4
        rise(c, p, x, y, t, ti, dist=12)
        if i < len(pills) - 1:
            arrow(c, (x + p.width + 12, y + 32), (x + p.width + gap - 10, y + 32), SPARK, width=4,
                  progress=ease((t - ti - 0.25) / 0.35))
        x += p.width + gap


def s_tabs(t):
    c = bg(INK); k = "tabs"
    kicker(c, "La solution · cinq espaces", 150, 70, SPARK, t, 0.0)
    words = TIM[k]["chunks"]
    # highlight follows the narration: one tab after another while they are named
    t_a, t_b = cue(k, 0) + 1.0, cue(k, 1) + (words[1]["end"] - words[1]["start"])
    focus = int(clamp((t - t_a) / max(0.1, (t_b - t_a)) * 5, 0, 4.999)) if t_a <= t <= t_b + 0.4 else None
    for i, (m, fr_, en) in enumerate(TABS):
        cx = 960 + (i - 2) * 345
        a = appear(t, 0.15 + i * 0.18, 0.6)
        dim = 1.0 if focus is None or focus == i else 0.45
        sc = 1.06 if focus == i else 1.0
        put(c, mock(m, 640), cx, 135 + 320 + (1 - a) * 30, a=a * dim, scale=sc, anchor="c")
        put(c, txt(fr_, "sans_b", 34, CREAM), cx, 760, a=a * dim, anchor="tc")
    chain_row(c, t, cue(k, 2), 845)
    return c


DEMOS = {
    "whatnow": dict(n=1, title="« Que faire maintenant ? »", sub="11 h 15 : l'accueil répond tout de suite.",
                    steps=[(1, "Une tâche, et la raison"), (2, "Libre jusqu'au prochain cours, à 14 h"),
                           (3, "Un lieu conseillé, noté 96/100"), (5, "La tâche, le lieu, la comparaison")]),
    "opportunity": dict(n=2, title="De l'opportunité à la tâche", sub="Ce qu'on aurait oublié devient une tâche.",
                        steps=[(0, "Un atelier ferme dans 5 jours"), (2, "« Add to tasks » : un clic"),
                               (3, "La date limite devient une tâche")]),
    "planweek": dict(n=3, title="Proposer sans imposer", sub="7 h 50 : « Plan week » organise la semaine.",
                     steps=[(1, "7 séances dans le temps libre"), (3, "Vous validez, rien n'est imposé"),
                            (5, "Les cours ne bougent jamais")]),
}
_clips = {}


def s_demo(key):
    d = DEMOS[key]

    def r(t):
        c = bg(INK)
        if key not in _clips:
            cl = CLIPS[key]
            _clips[key] = Clip(cl["name"], cl["speed"], 900, cl["skip"])
        fr_ = _clips[key].next()
        z = 1.0 + 0.03 * ease_io(t / SC[key]["dur"])
        put(c, fr_, 470, 500, a=appear(t, 0, 0.4), scale=z, anchor="c")
        kicker(c, f"Démo {d['n']}/3 · vidéo réelle de l'application", 860, 120, SPARK, t, 0.1)
        rise(c, txt(d["title"], "serif", 72, CREAM, maxw=980), 855, 165, t, 0.2)
        rise(c, txt(d["sub"], "sans", 38, MUTED, maxw=960), 860, 280, t, 0.4)
        for j, (ci, lab) in enumerate(d["steps"]):
            y = 400 + j * 105
            tt = cue(key, ci)
            a = rise(c, circle(62, SPARK), 860, y, t, tt, dist=16)
            put(c, txt(str(j + 1), "sans_b", 32, TEXT), 891, y + 13, a=a, dy=(1 - a) * 16, anchor="tc")
            rise(c, txt(lab, "sans", 42, CREAM, maxw=880), 950, y + 6, t, tt + 0.08, dist=16)
        return c
    return r


def timeline(c, x, y, w, t, t0):
    """90-min blocks and a 15-min pause (same rule as slide 7 of the deck)."""
    h = 54
    put(c, rrect(w, h, 10, SURF_MUTED), x, y, a=appear(t, t0, 0.4))
    unit = w / 240.0                          # 4 h shown
    segs = [(0, 90, SPARK, "90 min"), (90, 105, BRICK, ""), (105, 195, SPARK, "90 min"), (195, 210, BRICK, "")]
    for i, (a0, a1, col, lab) in enumerate(segs):
        p = ease((t - t0 - 0.3 - i * 0.35) / 0.45)
        if p <= 0: continue
        ww = max(2, int((a1 - a0) * unit * p) - 4)
        put(c, rrect(ww, h, 8, col), x + a0 * unit + 2, y)
        if lab and p > 0.9:
            put(c, txt(lab, "sans_b", 28, TEXT), x + (a0 + a1) / 2 * unit, y + 11, anchor="tc")
    rise(c, txt("pause 15 min", "sans_b", 28, BRICK), x + 97 * unit, y + h + 8, t, t0 + 0.9, anchor="tc")


def s_places(t):
    c = bg(PAPER); k = "places"
    put(c, mock("discover", 940), 70, 40, a=appear(t, 0.0, 0.5))
    # highlight the ranked scores while the criteria are named
    ha = appear(t, cue(k, 0) + 0.6, 0.4) * (1 - appear(t, cue(k, 2), 0.4))
    hx0, hy0 = 70 + 112 * 940 / 1408, 40 + 548 * 940 / 1408
    highlight(c, hx0, hy0, 535 * 940 / 1408, 520 * 940 / 1408, ha)
    a = appear(t, cue(k, 2), 0.6)
    put(c, mock("budget", 940), 560 + (1 - a) * 40, 40, a=a)
    hb = appear(t, cue(k, 2) + 0.5, 0.4) * (1 - appear(t, cue(k, 4), 0.4))
    highlight(c, 560 + 118 * 940 / 1408, 40 + 262 * 940 / 1408, 510 * 940 / 1408, 220 * 940 / 1408, hb)
    X = 1130
    kicker(c, "Où travailler, et comment", X, 120, OCHRE, t, 0.1)
    rise(c, txt("Des lieux classés pour vous", "serif", 56, TEXT, maxw=720), X, 165, t, cue(k, 0))
    xx = X
    for i, lab in enumerate(["Calme", "Wi-Fi", "Prix", "Distance"]):
        p = pill(lab, SURFACE, TEXT, size=28, h=56)
        rise(c, p, xx, 260, t, cue(k, 1) + i * 0.25, dist=12)
        xx += p.width + 14
    rise(c, txt("Budget dépensé à 80 % ou plus :\nles lieux gratuits remontent.", "sans", 38, TEXT2, line=1.2),
         X, 380, t, cue(k, 2))
    rise(c, txt("Concentration : 90 min au plus,\npuis une vraie pause.", "sans", 38, TEXT2, line=1.2),
         X, 545, t, cue(k, 4))
    timeline(c, X, 680, 690, t, cue(k, 4) + 0.3)
    return c


# Relations diagram, from the v1 deck (slide 6 "Relations entre les activités"), links checked in the code.
BW, BH = 270, 118
NODES = {  # key: (x, y, title, subtitle, style)
    "opp": (110, 250, "Opportunité", "Discover", "n"),
    "task": (470, 250, "Tâche", "Tasks", "n"),
    "plan": (830, 250, "Plan my week", "Planner", "n"),
    "sess": (1190, 250, "Séances au planning", "Planner", "n"),
    "now": (1550, 250, "Que faire maintenant ?", "Home", "h"),
    "rem": (470, 560, "Rappel", "notification le jour J", "n"),
    "prof": (830, 560, "Profil", "heures d'étude, poids", "b"),
    "bud": (1190, 560, "Budget", "dépenses de la semaine", "b"),
    "place": (1550, 560, "Lieu recommandé", "Discover", "h"),
}


def node_img(key):
    k = ("node", key)
    if k in _tc: return _tc[k]
    x, y, t1, t2, st = NODES[key]
    fill, line_ = {"n": (SURFACE, STROKE), "h": (hx("F8E9DF"), BRICK), "b": (hx("E3ECEA"), INK_LINE)}[st]
    im = rrect(BW, BH, 14, fill, outline=line_, width=2).copy()
    a = txt(t1, "sans_b", 31, TEXT, maxw=BW - 24, align="c", line=1.05)
    b = txt(t2, "sans", 25, TEXT2, maxw=BW - 20, align="c")
    hh = a.height + 4 + b.height
    y0 = (BH - hh) / 2
    im.alpha_composite(a, (int((BW - a.width) / 2), int(y0)))
    im.alpha_composite(b, (int((BW - b.width) / 2), int(y0 + a.height + 2)))
    _tc[k] = im
    return im


EDGES = [  # (from, to, note, note_pos, chunk)
    ("opp", "task", "« Add to tasks » :\nla date limite devient une tâche", "below", 0),
    ("task", "plan", "priorité, échéance,\ndurée estimée", "below", 1),
    ("task", "rem", "", None, 1),
    ("plan", "sess", "seulement après\nvalidation", "below", 1),
    ("sess", "now", "temps libre jusqu'au\nprochain événement", "below", 2),
    ("now", "place", "si 60 min\nlibres ou plus", "right", 2),
    ("prof", "plan", "les heures limitent Plan my week ;\nles poids classent les lieux", "under", 3),
    ("bud", "place", "budget serré (80 %) :\npoids du prix doublé", "under", 4),
]


def anchor_pts(a, b):
    ax, ay = NODES[a][:2]; bx, by = NODES[b][:2]
    if ay == by:                                   # same row → horizontal
        return (ax + BW + 8, ay + BH / 2), (bx - 8, by + BH / 2)
    if ax == bx:                                   # vertical
        if by > ay: return (ax + BW / 2, ay + BH + 8), (bx + BW / 2, by - 8)
        return (ax + BW / 2, ay - 8), (bx + BW / 2, by + BH + 8)
    return (ax + BW + 8, ay + BH / 2), (bx - 8, by + BH / 2)


def s_relations(t):
    c = bg(PAPER); k = "relations"
    kicker(c, "Relations entre les activités", 110, 70, OCHRE, t, 0.0)
    rise(c, txt("Chaque écran passe le relais au suivant", "serif", 58, TEXT), 105, 112, t, 0.15)
    shown = {}
    first = {"opp": 0, "task": 0, "plan": 1, "sess": 1, "rem": 1, "now": 2, "place": 2, "prof": 3, "bud": 4}
    order = {"opp": 0, "task": 0.5, "plan": 0, "sess": 0.6, "rem": 1.0, "now": 0, "place": 0.9, "prof": 0, "bud": 0}
    for n, ci in first.items():
        tt = cue(k, ci) + order[n]
        shown[n] = tt
        rise(c, node_img(n), NODES[n][0], NODES[n][1], t, tt, dist=14)
    for a, b, note, pos, ci in EDGES:
        tt = max(shown[a], shown[b]) + 0.25
        p1, p2 = anchor_pts(a, b)
        col = INK_LINE if a in ("prof", "bud") else TEXT3
        arrow(c, p1, p2, col, width=3, progress=ease((t - tt) / 0.45))
        if note:
            im = txt(note, "sans", 23, TEXT2, align="c", line=1.15)
            if pos == "below":
                x, y = (p1[0] + p2[0]) / 2, NODES[a][1] + BH + 22
                if a == "task": x += 40
            elif pos == "right":
                x, y = p1[0] + 95, (p1[1] + p2[1]) / 2 - 30
            else:
                x, y = NODES[a][0] + BW / 2, NODES[a][1] + BH + 14
            rise(c, im, x, y, t, tt + 0.3, dist=8, anchor="tc")
    # navigation between screens (slide 8 of the deck): explicit Intent carrying the record id
    t5 = cue(k, 5)
    if t >= t5 - 0.2:
        rise(c, pill("Changer d'écran : Intent explicite + identifiant (putExtra), puis relecture dans SQLite",
                     hx("E3ECEA"), INK, size=28, h=62), 960, 790, t, t5, anchor="tc")
    return c


def s_closing(t):
    c = bg(INK); k = "closing"
    a1 = appear(t, cue(k, 0), 0.6) * (1 - appear(t, cue(k, 1) - 0.3, 0.5))
    put(c, txt("L'application propose,\nl'étudiant décide.", "serif", 84, CREAM, line=1.15), 960, 380, a=a1, anchor="tc")
    t1 = cue(k, 1)
    a = rise(c, load(os.path.join(ASSETS, "app_icon.png"), h=120), 960 - 330, 300, t, t1)
    rise(c, txt("UniMate", "serif", 140, CREAM), 960 - 180, 270, t, t1 + 0.1)
    rise(c, txt("Savoir quoi faire, quand et où, dans une seule application.", "serif_i", 46, SPARK), 960, 490, t, t1 + 0.3, anchor="tc")
    rise(c, txt("Amine Mefteh & Chedi Dammek · LSI3 · Développement mobile · Faculté des Sciences de Sfax",
                "sans", 30, MUTED), 960, 600, t, t1 + 0.6, anchor="tc")
    end = SC[k]["dur"]
    fade = appear(t, end - 0.9, 0.9)
    if fade > 0:
        put(c, Image.new("RGBA", (W, H), INK + (255,)), 0, 0, a=fade)
    return c


RENDER = {"title": s_title, "problem": s_problem, "audience": s_audience, "tabs": s_tabs,
          "whatnow": s_demo("whatnow"), "opportunity": s_demo("opportunity"), "planweek": s_demo("planweek"),
          "places": s_places, "relations": s_relations, "closing": s_closing}

# ------------------------------------------------------------------ subtitles (one cue per chunk)
CUES = []
for k in ORDER:
    ch = TIM[k]["chunks"]
    base = SC[k]["start"] + SC[k]["lead"]
    for i, cc in enumerate(ch):
        st = base + cc["start"] - 0.05
        if i + 1 < len(ch):
            en = base + ch[i + 1]["start"] - 0.12
        else:
            en = base + max(cc["end"] + 1.0, TIM[k]["dur"] - 0.1)
        CUES.append([st, en, fr(cc["text"])])
for i in range(len(CUES) - 1):                     # never overlap, keep ≥ 1.0 s on screen when possible
    CUES[i][1] = min(CUES[i][1], CUES[i + 1][0] - 0.04)


def balance(text, measure, limit):
    """One line if it fits the limit, else two balanced lines (never an orphan word)."""
    if measure(text) <= limit:
        return [text]
    ws = text.split(" ")
    best = None
    for i in range(1, len(ws)):
        a, b = " ".join(ws[:i]), " ".join(ws[i:])
        m = max(measure(a), measure(b))
        if best is None or m < best[0]:
            best = (m, [a, b])
    return best[1]


def sub_lines(text):
    f = font("sans", 44)
    return balance(text, f.getlength, 1250)


def srt_lines(text):
    return balance(text, len, 42)


def sub_img(text):
    k = ("sub", text)
    if k in _tc: return _tc[k]
    f = font("sans", 44)
    lines = sub_lines(text)
    lh = 56
    tw = int(max(f.getlength(l) for l in lines))
    im = rrect(tw + 60, lh * len(lines) + 30, 14, hx("0B1A19"), alpha=200).copy()
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text(((im.width - f.getlength(l)) / 2, 17 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    _tc[k] = im
    return im


def overlay_subs(c, T):
    for st, en, text in CUES:
        if st <= T < en:
            a = min(appear(T, st, 0.12), 1 - appear(T, en - 0.12, 0.12))
            im = sub_img(text)
            put(c, im, 960, 1040 - im.height, a=a, anchor="tc")


def srt_time(s, sep=","):
    ms = int(round(s * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s_, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s_:02d}{sep}{ms:03d}"


def write_subs(base):
    srt, vtt = [], ["WEBVTT", ""]
    for i, (st, en, text) in enumerate(CUES, 1):
        body = "\n".join(srt_lines(text))
        srt += [str(i), f"{srt_time(st)} --> {srt_time(en)}", body, ""]
        vtt += [f"{srt_time(st, '.')} --> {srt_time(en, '.')}", body, ""]
    open(base + ".fr.srt", "w", encoding="utf-8").write("\n".join(srt))
    open(base + ".fr.vtt", "w", encoding="utf-8").write("\n".join(vtt))


# ------------------------------------------------------------------ audio track
def loudnorm(src, dst, I=-16.0, TP=-1.5, LRA=11.0):
    """Two-pass EBU R128 loudness normalisation (ffmpeg loudnorm) to -16 LUFS integrated."""
    flt = f"loudnorm=I={I}:TP={TP}:LRA={LRA}"
    r = subprocess.run([FF, "-hide_banner", "-i", src, "-af", flt + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    flt2 = (flt + f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", src, "-af", flt2, "-ar", "48000", "-ac", "1", dst], check=True)
    print(f"loudnorm: entrée {m['input_i']} LUFS → cible {I} LUFS")
    return dst


def build_audio(path):
    sr = None; chans = []
    for k in ORDER:
        with wave.open(TIM[k]["wav"]) as w:
            sr = sr or w.getframerate()
            assert w.getframerate() == sr and w.getsampwidth() == 2
            data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            if w.getnchannels() == 2: data = data.reshape(-1, 2).mean(axis=1).astype(np.int16)
        chans.append((SC[k]["start"] + SC[k]["lead"], data))
    out = np.zeros(int((TOTAL + 0.5) * sr), dtype=np.float32)
    for st, data in chans:
        i = int(st * sr); out[i:i + len(data)] += data.astype(np.float32)
    peak = np.abs(out).max() or 1
    out = (out / peak * 0.89 * 32767).astype(np.int16)    # normalise to about -1 dBFS
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(out.tobytes())


# ------------------------------------------------------------------ frame loop
def frame_at(T):
    act = [k for k in ORDER if SC[k]["start"] <= T < SC[k]["start"] + SC[k]["dur"]]
    if not act:
        act = [ORDER[-1]]
    imgs = []
    for k in act:
        imgs.append((k, RENDER[k](T - SC[k]["start"])))
    if len(imgs) == 1:
        c = imgs[0][1]
    else:
        (ka, a), (kb, b) = imgs[0], imgs[-1]
        f = ease_io((T - SC[kb]["start"]) / XF)
        c = Image.blend(a, b, f)
    overlay_subs(c, T)
    return c.convert("RGB")


def main():
    base = os.path.join(OUT, os.environ.get("NAME", "UniMate_Video"))
    if PREVIEW:
        # the clips are read sequentially, so previews of clip scenes show their first frame only
        for s in PREVIEW.split(","):
            T = float(s)
            frame_at(T).save(os.path.join(OUT, f"preview_{T:06.1f}.png"))
        print("previews written"); return
    write_subs(base)
    if os.environ.get("SUBS_ONLY"):
        print("subtitles written"); return
    wav = os.path.join(VOICE, "narration_full.wav")
    build_audio(wav)
    wav = loudnorm(wav, os.path.join(VOICE, "narration_full_-16LUFS.wav"))
    n = int(round(TOTAL * FPS))
    p = subprocess.Popen([FF, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", "-shortest",
                          base + ".mp4"], stdin=subprocess.PIPE)
    for i in range(n):
        T = i / FPS
        p.stdin.write(frame_at(T).tobytes())
        if i % 300 == 0:
            print(f"  frame {i}/{n}", flush=True)
    p.stdin.close(); p.wait()
    print("written", base + ".mp4")


if __name__ == "__main__":
    main()
