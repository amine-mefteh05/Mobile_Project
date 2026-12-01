"""Turn a raw screenrecord + tap log into a phone-framed demo video with a visible cursor.

usage: python compose_video.py NAME BG_HEX OUT.mp4 POSTER.png
"""
import json, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw
import imageio_ffmpeg
import phone

FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
SCREEN_W = 468
DEV_W, DEV_H = 1080, 2400
MAX_IDLE = 1.5     # seconds of unchanged screen kept
HEAD, TAIL = 2.2, 2.2


def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def cursor_sprite(size=46):
    s = 4
    pts = [(0, 0), (0, 34), (8.5, 26.5), (14, 39), (19.5, 36.6), (14.2, 24.4), (25, 24.4)]
    sc = size / 40 * s
    im = Image.new("RGBA", (int(30 * sc) + 8, int(42 * sc) + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = [(4 + x * sc, 4 + y * sc) for x, y in pts]
    # soft shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + 2.5 * s, y + 3 * s) for x, y in P], fill=(0, 0, 0, 90))
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(2.5 * s))
    im = Image.alpha_composite(im, sh)
    d = ImageDraw.Draw(im)
    d.polygon(P, fill=(255, 255, 255, 255), outline=(15, 15, 15, 255))
    d.line(P + [P[0]], fill=(15, 15, 15, 255), width=int(1.6 * s), joint="curve")
    im = im.resize((im.width // s, im.height // s), Image.LANCZOS)
    return np.array(im).astype(np.float32) / 255.0, (1, 1)  # hotspot ~ top-left


def blend(dst, rgba, x, y):
    h, w = rgba.shape[:2]
    H, W = dst.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = src[..., 3:4]
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + src[..., :3] * 255 * a


def ease(t):
    t = min(1, max(0, t)); return t * t * (3 - 2 * t)


def main(name, bg_hex, out_mp4, poster_png):
    raw = os.path.join(HERE, "rec", name + ".mp4")
    log = json.load(open(os.path.join(HERE, "rec", name + ".json")))
    cfr = os.path.join(HERE, "rec", name + "_cfr.mp4")
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", raw, "-vf", f"fps={FPS}", "-an", "-c:v", "libx264", "-crf", "12", cfr], check=True)

    # ---- pass 1: thumbnails for activity + calibration
    cap = cv2.VideoCapture(cfr)
    thumbs = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        thumbs.append(cv2.resize(f, (108, 240), interpolation=cv2.INTER_AREA).astype(np.int16))
    cap.release()
    n = len(thumbs)
    diff = np.zeros(n)
    for i in range(1, n):
        diff[i] = np.abs(thumbs[i] - thumbs[i - 1]).mean()

    taps = [(t - log["t_start"], x, y, k) for t, x, y, k in log["taps"]]
    # calibrate with the show_touches dot of the first tap: first change near its location
    t0, x0, y0, _ = taps[0]
    est = int(t0 * FPS)
    cx, cy = int(x0 / DEV_W * 108), int(y0 / DEV_H * 240)
    off = 0.0
    for i in range(max(1, est - 20), min(n, est + 45)):
        reg = np.abs(thumbs[i][max(0, cy - 4):cy + 5, max(0, cx - 4):cx + 5] - thumbs[i - 1][max(0, cy - 4):cy + 5, max(0, cx - 4):cx + 5]).mean()
        if reg > 6:
            off = i / FPS - t0
            break
    print("calibration offset", round(off, 3))
    taps = [(t + off, x, y, k) for t, x, y, k in taps]

    # ---- choose frames to keep (compress idle stretches, keep motion around taps)
    active = diff > 0.35
    for t, *_ in taps:
        a, b = int((t - 0.9) * FPS), int((t + 0.5) * FPS)
        active[max(0, a):min(n, b)] = True
    end_src = min(n, int((taps[-1][0] + 3.2) * FPS))
    keep, idle_run = [], 0
    first_tap_f = int((taps[0][0] - 0.9) * FPS)
    for i in range(end_src):
        if i < first_tap_f:          # opening hold: keep only HEAD seconds before the cursor starts
            if i >= first_tap_f - HEAD * FPS:
                keep.append(i)
            continue
        if active[i]:
            idle_run = 0; keep.append(i)
        else:
            idle_run += 1
            if idle_run <= MAX_IDLE * FPS or i > taps[-1][0] * FPS:
                keep.append(i)
    # closing hold
    last_active = max(i for i in keep)
    keep = [i for i in keep if i <= last_active]

    # ---- phone overlay
    bg = hex2rgb(bg_hex)
    blank = Image.new("RGBA", (DEV_W, DEV_H), (0, 0, 0, 0))
    overlay, (sx, sy, sw, sh) = phone.compose(blank, SCREEN_W, shadow=False)
    W, H = overlay.size
    W2, H2 = W + (W % 2), H + (H % 2)
    ov = np.zeros((H2, W2, 4), np.float32)
    ov[:H, :W] = np.array(overlay).astype(np.float32) / 255.0
    base = np.zeros((H2, W2, 3), np.float32); base[:] = bg
    spr, _ = cursor_sprite(40)
    scale = sw / DEV_W

    # cursor path keyframes in source time
    def cursor_at(t):
        pts = []
        rest = (int(DEV_W * 0.78), int(DEV_H * 0.70))
        prev = rest
        for (tt, x, y, k) in taps:
            if x < 0:
                continue
            if k == "up":
                pts.append((tt, prev, (x, y), "drag")); prev = (x, y); continue
            pts.append((tt, prev, (x, y), k)); prev = (x, y)
        pos = rest
        for tt, a, b, k in pts:
            dur = 0.7 if k != "drag" else None
            if k == "drag":
                # drag happens between the previous 'down' time and tt
                continue
        # piecewise evaluation
        pos = rest
        last_t = -1
        for idx, (tt, a, b, k) in enumerate(pts):
            if k == "drag":
                t_down = pts[idx - 1][0]
                if t <= t_down:
                    break
                if t <= tt:
                    u = (t - t_down) / max(1e-3, tt - t_down)
                    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), None
                pos = b
                continue
            start = tt - 0.75
            if t < start:
                break
            if t < tt - 0.05:
                u = ease((t - start) / 0.70)
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), None
            pos = b
        return pos, None

    def clicks_at(t):
        out = []
        for (tt, x, y, k) in taps:
            if x < 0 or k == "up":
                continue
            dt = t - tt
            if 0 <= dt < 0.55:
                out.append((x, y, dt))
        return out

    # ---- pass 2: render
    tmp = out_mp4 + ".tmp.mp4"
    proc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W2}x{H2}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
                             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "-an", out_mp4],
                            stdin=subprocess.PIPE)
    keepset = set(keep)
    cap = cv2.VideoCapture(cfr)
    i = 0; first = None
    while True:
        ok, f = cap.read()
        if not ok or i > keep[-1]:
            break
        if i in keepset:
            t = i / FPS
            scr = cv2.cvtColor(cv2.resize(f, (sw, sh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32)
            fr = base.copy()
            fr[sy:sy + sh, sx:sx + sw] = scr
            a = ov[..., 3:4]
            fr = fr * (1 - a) + ov[..., :3] * 255 * a
            # click ripple
            for (x, y, dt) in clicks_at(t):
                px, py = sx + x * scale, sy + y * scale
                r = 10 + 34 * ease(dt / 0.55)
                alpha = 0.55 * (1 - dt / 0.55)
                ring = np.zeros_like(fr[..., 0])
                cv2.circle(ring, (int(px * 4), int(py * 4)), int(r * 4), 1.0, thickness=int(5 * 4), lineType=cv2.LINE_AA, shift=2)
                ring = ring[..., None] * alpha
                fr = fr * (1 - ring) + np.array([240, 181, 65], np.float32) * ring
            (cxp, cyp), _ = cursor_at(t)
            press = any(0 <= t - tt < 0.16 for (tt, x, y, k) in taps if x >= 0 and k != "up")
            sp = spr if not press else cv2.resize(spr, None, fx=0.86, fy=0.86, interpolation=cv2.INTER_AREA)
            blend(fr, sp, int(sx + cxp * scale) - 3, int(sy + cyp * scale) - 3)
            out = np.clip(fr, 0, 255).astype(np.uint8)
            if first is None:
                first = out
            proc.stdin.write(out.tobytes())
        i += 1
    cap.release()
    proc.stdin.close(); proc.wait()
    Image.fromarray(first).save(poster_png)
    dur = len(keep) / FPS
    print(f"{name}: kept {len(keep)} of {n} frames -> {dur:.1f}s, size {W2}x{H2}, screen box {(sx, sy, sw, sh)}")
    json.dump({"duration": dur, "size": [W2, H2], "screen": [sx, sy, sw, sh]}, open(out_mp4 + ".json", "w"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
