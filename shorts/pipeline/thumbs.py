#!/usr/bin/env python3
"""Build 1280x720 thumbnails from the same spec used for the video."""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
BG, PANEL, GREEN, WHITE, GREY = (8,10,9), (18,22,20), (60,220,130), (240,245,242), (150,160,155)
FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def f(s): return ImageFont.truetype(FD, s)

def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def build(spec, out):
    hero = spec["beats"][1]
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for r in range(600, 0, -14):
        a = int(18 * (1 - r / 600) ** 2)
        d.ellipse([W//2 - r, H//2 - r, W//2 + r, H//2 + r], fill=(8+a, 10+a*3, 9+a))
    kick = spec["beats"][0].get("kicker", "")
    d.text((70, 70), kick.upper(), font=f(34), fill=GREEN)
    l1 = hero.get("l1", ""); l2 = hero.get("l2", "")
    y = 300
    for line in wrap(d, l1, f(78), 1080):
        d.text((70, y), line, font=f(78), fill=WHITE); y += 92
    for line in wrap(d, l2, f(78), 1080):
        d.text((70, y), line, font=f(78), fill=GREEN); y += 92
    badge = "CC" if spec.get("channel") == "CC" else "ML"
    d.ellipse([W-130, H-130, W-50, H-50], fill=(30,36,33), outline=GREEN, width=3)
    d.text((W-90, H-90), badge, font=f(30), fill=GREEN, anchor="mm")
    img.save(out, quality=92)
    print("WROTE", out)

if __name__ == "__main__":
    for path in sys.argv[1:]:
        spec = json.load(open(path))
        out = os.path.join(os.path.dirname(os.path.abspath(path)), "thumbs", spec["slug"] + ".jpg")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        build(spec, out)
