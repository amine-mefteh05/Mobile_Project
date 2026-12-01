"""Realistic smartphone mockup (Pixel-style) rendered with Pillow.

frame(screen_w) returns (rgba_frame_with_shadow, screen_box, screen_mask) where the screen
area is transparent so a screenshot / video frame can be composited underneath.
"""
from PIL import Image, ImageDraw, ImageFilter

SS = 3  # supersampling for smooth edges


def _rr(draw, box, r, fill):
    draw.rounded_rectangle(box, radius=r, fill=fill)


def build(screen_w=540, screen_h=1200, shadow=True):
    s = SS
    bez = int(screen_w * 0.035)          # bezel thickness
    body_w, body_h = screen_w + 2 * bez, screen_h + 2 * bez
    pad = int(screen_w * 0.16) if shadow else int(screen_w * 0.03)  # room for shadow + buttons
    W, H = body_w + 2 * pad, body_h + 2 * pad
    bx, by = pad, pad
    R_body = int(screen_w * 0.13)
    R_scr = R_body - bez

    big = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    # side buttons (right edge): power + volume
    btn = (58, 62, 61, 255)
    bwid = int(screen_w * 0.012) * s
    for top, length in ((0.20, 0.07), (0.31, 0.14)):
        y0 = (by + int(body_h * top)) * s
        d.rounded_rectangle(((bx + body_w) * s - bwid // 2, y0, (bx + body_w) * s + bwid, y0 + int(body_h * length) * s),
                            radius=bwid, fill=btn)
    # outer metallic rim, then dark body
    _rr(d, (bx * s, by * s, (bx + body_w) * s, (by + body_h) * s), R_body * s, (74, 78, 77, 255))
    rim = int(screen_w * 0.006) * s + 2
    _rr(d, (bx * s + rim, by * s + rim, (bx + body_w) * s - rim, (by + body_h) * s - rim), R_body * s - rim, (14, 16, 16, 255))
    # screen cut-out
    sx, sy = bx + bez, by + bez
    mask_big = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask_big).rounded_rectangle((sx * s, sy * s, (sx + screen_w) * s, (sy + screen_h) * s), radius=R_scr * s, fill=255)
    frame = big.resize((W, H), Image.LANCZOS)
    mask = mask_big.resize((W, H), Image.LANCZOS)
    # punch-hole camera drawn later on top of the screen (it sits inside the display)
    cam_r = int(screen_w * 0.022)
    cam = (sx + screen_w // 2, sy + int(screen_w * 0.045))

    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        off = int(screen_w * 0.035)
        sd.rounded_rectangle((bx + off * 0.3, by + off, bx + body_w - off * 0.3, by + body_h + off * 0.6), radius=R_body, fill=(20, 30, 28, 95))
        sh = sh.filter(ImageFilter.GaussianBlur(screen_w * 0.05))
        frame = Image.alpha_composite(sh, frame)
    return frame, (sx, sy, screen_w, screen_h), mask, (cam, cam_r)


def compose(screen_img, screen_w=540, shadow=True, bg=None):
    """Return the phone with `screen_img` (PIL) displayed. bg=(r,g,b) flattens onto a colour."""
    screen_h = int(round(screen_w * screen_img.height / screen_img.width))
    frame, (sx, sy, w, h), mask, (cam, cr) = build(screen_w, screen_h, shadow)
    out = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    # frame first (the screen hole is just the dark body), then paste screen through the mask
    out = Image.alpha_composite(out, frame)
    scr = screen_img.convert("RGBA").resize((w, h), Image.LANCZOS)
    layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    layer.paste(scr, (sx, sy))
    m = Image.new("L", frame.size, 0)
    m.paste(mask.crop((sx, sy, sx + w, sy + h)), (sx, sy))
    out.paste(layer, (0, 0), m)
    # punch-hole camera
    s = 4
    cam_l = Image.new("RGBA", (cr * 2 * s, cr * 2 * s), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cam_l)
    cd.ellipse((0, 0, cr * 2 * s - 1, cr * 2 * s - 1), fill=(10, 11, 12, 255))
    cd.ellipse((cr * s * 0.55, cr * s * 0.55, cr * s * 1.0, cr * s * 1.0), fill=(40, 48, 60, 255))
    cam_l = cam_l.resize((cr * 2, cr * 2), Image.LANCZOS)
    out.alpha_composite(cam_l, (cam[0] - cr, cam[1] - cr))
    if bg is not None:
        flat = Image.new("RGBA", out.size, bg + (255,))
        out = Image.alpha_composite(flat, out)
    return out, (sx, sy, w, h)


if __name__ == "__main__":
    import sys
    im = Image.open(sys.argv[1])
    compose(im)[0].save(sys.argv[2])
