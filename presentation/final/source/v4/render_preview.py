# -*- coding: utf-8 -*-
"""Approximate PNG preview of chosen slides (PowerPoint is not installed on this machine).

Draws what the v4 slides use: solid backgrounds, rectangles / rounded rectangles / ovals, text frames
(font, size, colour, bold, italic, alignment, wrapping, vertical anchor), pictures and movie posters,
straight connectors with arrow heads. Charts, rotation and effects are ignored. Good enough to check
layout, clipping and overlap; the final look must still be checked once in PowerPoint.
usage: python render_preview.py deck.pptx out_dir 3,4,5,6
"""
import io, os, sys
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu

DPI = 144
FONTS = {("Georgia", False, False): "georgia.ttf", ("Georgia", False, True): "georgiai.ttf",
         ("Georgia", True, False): "georgiab.ttf", ("Calibri", False, False): "calibri.ttf",
         ("Calibri", True, False): "calibrib.ttf", ("Calibri", False, True): "calibrii.ttf",
         ("Consolas", False, False): "consola.ttf"}


def px(emu): return emu / 914400 * DPI


def font(name, bold, italic, size_pt):
    f = FONTS.get((name, bold, italic)) or FONTS.get((name, bold, False)) or FONTS[("Calibri", bold, False)]
    return ImageFont.truetype(os.path.join("C:/Windows/Fonts", f), max(6, round(size_pt * DPI / 72)))


def color_of(el):
    c = el.find(".//" + qn("a:srgbClr")) if el is not None else None
    return "#" + c.get("val") if c is not None else None


def draw_text(img, sh):
    d = ImageDraw.Draw(img)
    x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
    tf = sh.text_frame
    bp = tf._txBody.find(qn("a:bodyPr"))
    ins = {k: px(int(bp.get(k))) if bp.get(k) else px(91440 if k in ("lIns", "rIns") else 45720) for k in ("lIns", "rIns", "tIns", "bIns")}
    x0, wmax = x + ins["lIns"], w - ins["lIns"] - ins["rIns"]
    lines = []  # (runs[(text,font,color)], align, height)
    for p in tf.paragraphs:
        algn = p._p.find(qn("a:pPr")).get("algn") if p._p.find(qn("a:pPr")) is not None else "l"
        words, cur, curw, lh = [], [], 0, 0
        runs = p.runs or []
        toks = []
        for r in runs:
            sz = r.font.size.pt if r.font.size else 18
            f = font(r.font.name or "Calibri", bool(r.font.bold), bool(r.font.italic), sz)
            col = "#" + str(r.font.color.rgb) if r.font.color and r.font.color.type is not None else "#000000"
            for i, wd in enumerate(r.text.split(" ")):
                toks.append(((" " if i else "") + wd, f, col, sz))
        if not toks:
            lines.append(([], algn, 18 * DPI / 72)); continue
        line_, lw_ = [], 0
        for t, f, col, sz in toks:
            tw = f.getlength(t)
            if line_ and lw_ + tw > wmax + 1 and t.startswith(" "):
                lines.append((line_, algn, max(z[3] for z in line_) * 1.2 * DPI / 72)); line_, lw_ = [], 0; t = t[1:]; tw = f.getlength(t)
            line_.append((t, f, col, sz)); lw_ += tw
        lines.append((line_, algn, max(z[3] for z in line_) * 1.2 * DPI / 72))
    total = sum(l[2] for l in lines)
    anchor = bp.get("anchor", "t")
    yy = y + ins["tIns"] + ((h - ins["tIns"] - ins["bIns"] - total) / 2 if anchor == "ctr" else 0)
    for runs, algn, lh in lines:
        lw_ = sum(f.getlength(t) for t, f, c, s in runs)
        xx = x0 + ((wmax - lw_) / 2 if algn == "ctr" else (wmax - lw_) if algn == "r" else 0)
        for t, f, col, sz in runs:
            d.text((xx, yy + lh * 0.08), t, font=f, fill=col); xx += f.getlength(t)
        yy += lh
    if yy > y + h + 4:
        d.rectangle((x, y, x + w, y + h), outline="#FF00FF", width=2)   # text overflow marker


def render(slide, path):
    bgc = color_of(slide._element.find(".//" + qn("p:bg")))
    img = Image.new("RGB", (int(13.333 * DPI), int(7.5 * DPI)), bgc or "#FFFFFF")
    for sh in slide.shapes:
        tag = sh._element.tag
        x, y, w, h = px(sh.left), px(sh.top), px(sh.width), px(sh.height)
        if tag == qn("p:pic"):
            blip = sh._element.find(".//" + qn("a:blip"))
            part = slide.part.related_part(blip.get(qn("r:embed")))
            im = Image.open(io.BytesIO(part.blob)).convert("RGBA").resize((max(1, int(w)), max(1, int(h))))
            img.paste(im, (int(x), int(y)), im)
        elif tag == qn("p:cxnSp"):
            ln = sh._element.find(".//" + qn("a:ln"))
            col = color_of(ln) or "#000000"
            x1, y1, x2, y2 = px(sh.begin_x), px(sh.begin_y), px(sh.end_x), px(sh.end_y)
            d = ImageDraw.Draw(img); d.line((x1, y1, x2, y2), fill=col, width=3)
            import math
            a = math.atan2(y2 - y1, x2 - x1)
            d.polygon([(x2, y2), (x2 - 14 * math.cos(a - .45), y2 - 14 * math.sin(a - .45)),
                       (x2 - 14 * math.cos(a + .45), y2 - 14 * math.sin(a + .45))], fill=col)
        elif tag == qn("p:sp"):
            spPr = sh._element.find(qn("p:spPr"))
            geom = spPr.find(qn("a:prstGeom"))
            fill = color_of(spPr.find(qn("a:solidFill")))
            ln = spPr.find(qn("a:ln"))
            line = color_of(ln) if ln is not None and ln.find(qn("a:noFill")) is None else None
            d = ImageDraw.Draw(img)
            if fill or line:
                kind = geom.get("prst") if geom is not None else "rect"
                if kind == "ellipse":
                    d.ellipse((x, y, x + w, y + h), fill=fill, outline=line, width=2)
                elif kind == "roundRect":
                    r = min(w, h) * (sh.adjustments[0] if len(sh.adjustments) else 0.16)
                    d.rounded_rectangle((x, y, x + w, y + h), radius=r, fill=fill, outline=line, width=2)
                else:
                    d.rectangle((x, y, x + w, y + h), fill=fill, outline=line, width=2)
            if sh.has_text_frame and sh.text_frame.text.strip():
                draw_text(img, sh)
    if slide._element.get("show") == "0":
        ImageDraw.Draw(img).text((20, 10), "MASQUÉE", font=font("Calibri", True, False, 20), fill="#FF00FF")
    img.save(path)


if __name__ == "__main__":
    prs = Presentation(sys.argv[1]); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    for n in [int(v) for v in sys.argv[3].split(",")]:
        render(prs.slides[n - 1], os.path.join(out, f"slide-{n:02d}.png"))
    print("ok")
