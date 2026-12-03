#!/usr/bin/env python3
"""Make the Wayback Labs tile cover (1200 x 630) from the built thumbnails.

    python3 tools/make_cover.py out.jpg

Layout follows the other Wayback Labs covers (ECD, NeglectedDiseases): label, serif title and a
short line on the left, a grid of pictures on the right, a rule with a source line at the bottom.
Picks 16 photos: 10 Moon-surface shots and 6 with the horizon in view, from the middle of the
range of brightness spread (the extremes are deep shadow or washed-out frames), spread across days.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
W, H = 1200, 630
BG, INK, MUTED, ACCENT, RULE = "#f8f6f0", "#1d1d1f", "#4a4a4f", "#8a5a00", "#8a5a00"
FONTS = "/System/Library/Fonts/Supplemental/"


def font(name, size):
    return ImageFont.truetype(FONTS + name, size)


def pick_kind(rows, surface, n, per_day):
    scored = []
    for r in rows:
        if r[5] != (1 if surface else 0):
            continue
        st = ImageStat.Stat(Image.open(PUB / "th" / f"{r[0]}.jpg").convert("L"))
        if 70 < st.mean[0] < 150:
            scored.append((st.stddev[0], r))
    scored.sort(key=lambda x: x[0])
    mid = scored[len(scored) * 55 // 100: len(scored) * 85 // 100][::-1]
    out, days = [], {}
    for _, r in mid:
        if days.get(r[2], 0) >= per_day:
            continue
        days[r[2]] = days.get(r[2], 0) + 1
        out.append(r)
        if len(out) == n:
            break
    return out


def pick():
    rows = json.loads((PUB / "data" / "photos.json").read_text())["rows"]
    surf = pick_kind(rows, True, 10, 1)
    hor = pick_kind(rows, False, 6, 1)
    out = []
    for i in range(16):  # surface, surface, horizon pattern
        src = hor if i % 3 == 2 and hor else surf if surf else hor
        out.append(src.pop(0))
    return out


def main(out):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 8], fill="#1d1d1f")
    # left column
    x = 56
    d.text((x, 62), "GRAIL MOONKAM · 2012", font=font("Arial Bold.ttf", 17), fill=MUTED)
    ty = 100
    for line in ("Students’ photos", "of the Moon,", "recovered"):
        d.text((x, ty), line, font=font("Georgia Bold.ttf", 46), fill=INK)
        ty += 56
    body = ["5,790 pictures middle-school classes", "requested from NASA’s GRAIL spacecraft,",
            "Ebb and Flow, lost when the program’s", "gallery went offline and found again", "on a mission backup drive"]
    by = ty + 22
    for line in body:
        d.text((x, by), line, font=font("Arial.ttf", 21), fill=MUTED)
        by += 29
    # photo grid, 4 x 3, aspect 720:486
    gx0, gy0, cols, gap = 520, 48, 4, 8
    cw = (W - 48 - gx0 - gap * (cols - 1)) // cols
    ch = round(cw * 486 / 720)
    for i, r in enumerate(pick()):
        th = Image.open(PUB / "th" / f"{r[0]}.jpg").convert("RGB").resize((cw, ch), Image.LANCZOS)
        cx, cy = gx0 + (i % cols) * (cw + gap), gy0 + (i // cols) * (ch + gap)
        img.paste(th, (cx, cy))
    # bottom rule and source line
    d.line([56, 562, W - 56, 562], fill=RULE, width=2)
    small = font("Arial Bold.ttf", 15)
    d.text((56, 578), "5,790 PHOTOS · 15 MARCH – 6 APRIL 2012", font=small, fill=INK)
    d.text((56 + d.textlength("5,790 PHOTOS · 15 MARCH – 6 APRIL 2012 ", font=small), 578),
           "· GALLERY OFFLINE, RECOVERED 2026", font=small, fill=ACCENT)
    label = "INTERNET ARCHIVE"
    d.text((W - 56 - d.textlength(label, font=small), 578), label, font=small, fill=INK)
    img.save(out, "JPEG", quality=88, optimize=True, progressive=True)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "moonkam-cover.jpg")
