# -*- coding: utf-8 -*-
"""Silent looping clip for the lead-in slide: the five real tab screens, one after the other.

Each step shows a touch indicator on the bottom-navigation tab that opens the next screen (as Android's
"show touches" does), then a short cross-fade to that screen. Screens are the real emulator screenshots.
usage: python build_screen_tour.py <out.mp4> <poster.png>
"""
import os, subprocess, sys
from PIL import Image, ImageDraw
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import phone

SHOTS = os.path.join(HERE, "..", "..", "assets", "screenshots")
ORDER = ["home", "planner", "discover", "tasks", "profile"]
FPS, HOLD, TAP, FADE = 30, 2.0, 0.45, 0.35
INK = (23, 66, 63)
SW = 540

frame, (sx, sy, w, h), mask, (cam, cr) = phone.build(SW, 1200, True)
FW, FH = frame.size
FW2, FH2 = FW // 2 * 2, FH // 2 * 2
screens = [Image.open(os.path.join(SHOTS, n + ".png")).convert("RGB").resize((w, h), Image.LANCZOS) for n in ORDER]
scr_mask = mask.crop((sx, sy, sx + w, sy + h))
base = Image.new("RGBA", (FW, FH), INK + (255,))
base.alpha_composite(frame)
cam_layer = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
ImageDraw.Draw(cam_layer).ellipse((cam[0] - cr, cam[1] - cr, cam[0] + cr, cam[1] + cr), fill=(10, 11, 12, 255))


def tab_center(i):
    return (i + 0.5) / 5 * w, 2222 / 2400 * h


def compose(scr, touch=None):
    out = base.copy()
    out.paste(scr, (sx, sy), scr_mask)
    if touch:
        (tx, ty), a = touch
        t = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        r = 22
        ImageDraw.Draw(t).ellipse((sx + tx - r, sy + ty - r, sx + tx + r, sy + ty + r), fill=(255, 255, 255, int(150 * a)),
                                  outline=(120, 120, 120, int(160 * a)), width=2)
        out.alpha_composite(t)
    out.alpha_composite(cam_layer)
    return out.convert("RGB").crop((0, 0, FW2, FH2))


def frames():
    n = len(ORDER)
    for i in range(n):
        cur, nxt = screens[i], screens[(i + 1) % n]
        for f in range(int(HOLD * FPS)):
            yield compose(cur)
        tc = tab_center((i + 1) % n)
        for f in range(int(TAP * FPS)):
            a = 1.0 - abs(f / (TAP * FPS) - 0.5) * 1.2
            yield compose(cur, (tc, max(0.0, a)))
        for f in range(int(FADE * FPS)):
            yield compose(Image.blend(cur, nxt, (f + 1) / (FADE * FPS)))


out, poster = sys.argv[1], sys.argv[2]
p = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                      "-s", f"{FW2}x{FH2}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "slow",
                      "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
first = None
for im in frames():
    first = first or im
    p.stdin.write(im.tobytes())
p.stdin.close(); p.wait()
first.save(poster)
print("written", out, f"{FW2}x{FH2}")
