#!/usr/bin/env python3
"""Render a vertical Short from a JSON spec.

Durable on purpose: the sandbox gets wiped, so this file is the pipeline. Spec shape:

{
  "slug": "coffee-shelf",
  "channel": "CC",                 # CC -> Capital Collapse badge, ML -> Macro Lens
  "voice": "bm_george",
  "beats": [ {"kicker": "...", "l1": "...", "l2": "...", "vo": "...", "chart": "..."} ]
}

Run: python3 render.py spec.json  ->  output/<slug>.mp4
"""
import json, os, subprocess, sys, hashlib
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
BG = (8, 10, 9)
PANEL = (18, 22, 20)
GREEN = (60, 220, 130)
WHITE = (240, 245, 242)
GREY = (150, 160, 155)
FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

def font(size):
    for p in FONT_DIRS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def wrap(draw, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def frame(spec, beat, out_png):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # soft glow behind the text block
    for r in range(420, 0, -12):
        a = int(14 * (1 - r / 420) ** 2)
        d.ellipse([W//2 - r, 520 - r, W//2 + r, 520 + r], fill=(8 + a, 10 + a * 3, 9 + a))
    fk, fl, fsub = font(30), font(52), font(26)
    y = 300
    if beat.get("kicker"):
        for i, line in enumerate(wrap(d, beat["kicker"].upper(), fk, 560)):
            d.text((W//2, y + i * 40), line, font=fk, fill=GREEN, anchor="mm")
        y += 40 * len(wrap(d, beat["kicker"].upper(), fk, 560)) + 40
    lines = wrap(d, beat.get("l1", ""), fl, 570)
    l2 = beat.get("l2")
    l2lines = wrap(d, l2, fl, 570) if l2 else []
    total = len(lines) + len(l2lines)
    block_h = total * 68 + 120
    top = y
    d.rounded_rectangle([50, top - 45, W - 50, top - 45 + block_h], radius=28, fill=PANEL)
    ty = top
    for line in lines:
        d.text((W//2, ty), line, font=fl, fill=WHITE, anchor="mm"); ty += 68
    for line in l2lines:
        d.text((W//2, ty), line, font=fl, fill=GREEN, anchor="mm"); ty += 68
    if beat.get("sub"):
        d.text((W//2, ty + 30), beat["sub"], font=fsub, fill=GREY, anchor="mm")
    # channel badge
    badge = "CC" if spec.get("channel") == "CC" else "ML"
    d.ellipse([W - 110, H - 110, W - 40, H - 40], fill=(30, 36, 33), outline=GREEN, width=2)
    d.text((W - 75, H - 75), badge, font=font(26), fill=GREEN, anchor="mm")
    img.save(out_png)

_PIPE = {}

def voice(text, out_wav, voice_name):
    import numpy as np
    import soundfile as sf
    # Build the pipeline once. Rebuilding per beat reloads the model and costs more than
    # the synthesis itself.
    if voice_name not in _PIPE:
        from kokoro import KPipeline
        _PIPE[voice_name] = KPipeline(lang_code="b")
    pipe = _PIPE[voice_name]
    chunks = []
    for _, _, audio in pipe(text, voice=voice_name, speed=1.0):
        chunks.append(audio.numpy() if hasattr(audio, "numpy") else np.asarray(audio))
    data = np.concatenate(chunks) if chunks else np.zeros(24000, dtype="float32")
    sf.write(out_wav, data, 24000)

def main():
    spec = json.load(open(sys.argv[1]))
    slug = spec["slug"]
    outdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "output")
    build = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "build", slug)
    os.makedirs(outdir, exist_ok=True); os.makedirs(build, exist_ok=True)
    segs = []
    for i, beat in enumerate(spec["beats"]):
        png = os.path.join(build, "%02d.png" % i)
        wav = os.path.join(build, "%02d.wav" % i)
        frame(spec, beat, png)
        voice(beat["vo"], wav, spec.get("voice", "bm_george"))
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                    "-of", "default=nw=1:nk=1", wav], capture_output=True, text=True).stdout.strip())
        seg = os.path.join(build, "%02d.mp4" % i)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", png, "-i", wav,
                        "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "128k",
                        "-pix_fmt", "yuv420p", "-r", "30", "-shortest", seg], check=True)
        segs.append((seg, dur))
    lst = os.path.join(build, "list.txt")
    with open(lst, "w") as f:
        for s, _ in segs:
            f.write("file '%s'\n" % s)
    out = os.path.join(outdir, slug + ".mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", out], check=True)
    print("WROTE", out, os.path.getsize(out))

if __name__ == "__main__":
    main()
