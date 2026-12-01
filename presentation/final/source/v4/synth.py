# -*- coding: utf-8 -*-
"""Synthesise the narration scene by scene and derive subtitle timings from word boundaries.

usage: python synth.py <voice_dir> [--engine edge|windows] [--voice fr-FR-HenriNeural] [--rate +0%]

engine "edge"    (default): Microsoft neural voices through edge-tts (online service, synthetic voice).
engine "windows"          : local Windows OneCore voice "Julie" (tts.ps1), the v4 first version.
Writes NNN.wav (one per scene, in narration.py order) and timing.json, read by build_video.py.
"""
import argparse, asyncio, json, os, re, subprocess, sys, unicodedata, wave
from xml.sax.saxutils import escape
from narration import SCENES, spoken
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
ap = argparse.ArgumentParser()
ap.add_argument("work")
ap.add_argument("--engine", default="edge")
ap.add_argument("--voice", default="fr-FR-HenriNeural")
ap.add_argument("--rate", default="+0%")
ap.add_argument("--scene-rate", action="append", default=[], help="key=+4%% : subtle speed-up for one scene only")
args = ap.parse_args()
WORK = args.work
os.makedirs(WORK, exist_ok=True)
SCENE_RATE = dict(x.split("=") for x in args.scene_rate)


def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(ch for ch in t if ch.isalnum())


def align(chunks, words):
    """Assign each word boundary to the chunk whose text contains it (letters/digits stream matching)."""
    stream, owner = "", []
    for k, c in enumerate(chunks):
        n = norm(spoken(c)); stream += n; owner += [k] * len(n)
    pos, out = 0, [[] for _ in chunks]
    for w in words:
        n = norm(w["text"])
        if not n:
            continue
        i = stream.find(n, pos)
        if i < 0 or i - pos > 40:        # synthesiser rewrote the token (e.g. a number): keep current chunk
            k = owner[min(pos, len(owner) - 1)]
        else:
            k = owner[i]; pos = i + len(n)
        out[k].append(w)
    return out


async def edge_scene(text, voice, rate, mp3):
    import edge_tts
    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append(dict(t=ch["offset"] / 1e4, e=(ch["offset"] + ch["duration"]) / 1e4, text=ch["text"]))
    return words


out = []
if args.engine == "edge":
    for i, sc in enumerate(SCENES, 1):
        text = " ".join(spoken(c) for c in sc["chunks"])
        mp3 = os.path.join(WORK, f"{i:03d}.mp3")
        rate = SCENE_RATE.get(sc["key"], args.rate)
        words = asyncio.run(edge_scene(text, args.voice, rate, mp3))
        subprocess.run([FF, "-loglevel", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "24000", os.path.join(WORK, f"{i:03d}.wav")], check=True)
        json.dump(words, open(os.path.join(WORK, f"{i:03d}.json"), "w", encoding="utf-8"), ensure_ascii=False)
else:
    lines, offsets = [], []
    for sc in SCENES:
        body = '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="fr-FR"><prosody rate="1.07">'
        offs = []
        for c in sc["chunks"]:
            offs.append(len(body)); body += escape(spoken(c)) + " "
        lines.append(body + "</prosody></speak>"); offsets.append(offs)
    open(os.path.join(WORK, "ssml.txt"), "w", encoding="utf-8-sig").write("\n".join(lines) + "\n")
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "tts.ps1"),
                    "-InFile", os.path.join(WORK, "ssml.txt"), "-OutDir", WORK], check=True)

for i, sc in enumerate(SCENES, 1):
    wpath = os.path.join(WORK, f"{i:03d}.wav")
    with wave.open(wpath) as w:
        dur = w.getnframes() / w.getframerate()
    words = json.load(open(os.path.join(WORK, f"{i:03d}.json"), encoding="utf-8-sig"))
    if isinstance(words, dict): words = [words]
    if args.engine == "edge":
        groups = align(sc["chunks"], words)
    else:
        offs = offsets[i - 1]
        groups = [[w for w in words if offs[k] <= w["pos"] < (offs[k + 1] if k + 1 < len(offs) else 10 ** 9)]
                  for k in range(len(offs))]
    chunks = []
    for k, (c, ws) in enumerate(zip(sc["chunks"], groups)):
        if not ws:
            raise SystemExit(f"no words for chunk {sc['key']} {k}: {c[0]}")
        chunks.append(dict(text=c[0], start=ws[0]["t"] / 1000, end=ws[-1]["e"] / 1000))
    nw = len(words)
    speech = chunks[-1]["end"] - chunks[0]["start"]
    gaps = [chunks[k + 1]["start"] - chunks[k]["end"] for k in range(len(chunks) - 1)]
    out.append(dict(key=sc["key"], wav=wpath, dur=dur, chunks=chunks))
    print(f"{sc['key']:12s} {dur:6.2f}s  {nw:3d} mots  {nw / speech * 60:5.0f} mots/min  "
          f"pauses {min(gaps, default=0):.2f}–{max(gaps, default=0):.2f}s")
json.dump(dict(engine=args.engine, voice=args.voice if args.engine == "edge" else "Microsoft Julie", scenes=out),
          open(os.path.join(WORK, "timing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total voix", round(sum(o["dur"] for o in out), 1))
