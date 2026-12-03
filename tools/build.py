#!/usr/bin/env python3
"""Build the MoonKAM Photo Explorer as a static site in public/.

Inputs
  data/moonkam_catalogue_public.csv   per-image catalogue (Swapnil Tamse, CC BY 4.0)
  data/moonkam_footprints.csv         computed ground footprints (same source)
  --src DIR                           folder holding the unzipped original .bmp files (searched recursively)
  --moon FILE                         equirectangular Moon map (NASA SVS CGI Moon Kit), any size, 2:1

Outputs (public/)
  index.html, about.html, p/<id>.html, img/<id>.jpg (720 px), th/<id>.jpg (360 px),
  data/photos.json, data/*.csv (copies), assets/moon.jpg

Images are converted only when the output file is missing, so re-runs are cheap.
Run:  python3 tools/build.py --src ~/moonkam-src/unzipped --moon ~/moonkam-src/lroc_color_poles_2k.tif
"""
import argparse
import csv
import datetime as dt
import html
import itertools
import json
import re
import shutil
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
DATA = ROOT / "data"
SITE = "https://wayback-labs.sf.archive.org/moonkam/"
TITLE = "MoonKAM Photo Explorer"
# The source material is linked through its Wayback Machine copies (saved 2026-12-03 UTC), not GitHub.
WB = "https://web.archive.org/web/"
UPSTREAM = "https://github.com/swapniltamse/moonkam-archive"
REPO = WB + "20261203013326/" + UPSTREAM
RELEASE = WB + "20261203013326/" + UPSTREAM + "/releases/tag/v1.0"
README_WB = WB + "20261203013408/" + UPSTREAM + "/blob/main/README.md"
SITE_WB = WB + "20261203013028/https://grail.swapniltamse.com/"
MAP_WB = WB + "2026/https://grail.swapniltamse.com/moonkam/map/"
ARTICLE_WB = WB + "20261202133241/https://americanbazaaronline.com/2026/12/02/indian-american-engineer-nasa-moon-photos-493562/"
FEEDBACK = "mailto:info@archive.org?subject=MoonKAM%20Photo%20Explorer"
ASSET_VER = "7"

CRAFT = {"GRAIL-A (Ebb)": ("A", "Ebb"), "GRAIL-B (Flow)": ("B", "Flow")}
GROUPS = {"1": "Shown in the 2012 public gallery", "2": "Request known", "3": "Not yet identified"}


def esc(s):
    return html.escape(str(s), quote=True)


def doy_to_date(year, doy):
    return dt.date(int(year), 1, 1) + dt.timedelta(days=int(doy) - 1)


def parse_utc(s):
    """'2012-075-02:03:13.573' -> datetime (UTC, naive)."""
    m = re.match(r"(\d{4})-(\d{3})-(\d\d):(\d\d):(\d\d)\.(\d+)", s)
    y, d, hh, mm, ss, frac = m.groups()
    day = doy_to_date(y, d)
    return dt.datetime(day.year, day.month, day.day, int(hh), int(mm), int(ss), int(frac.ljust(6, "0")[:6]))


def photo_id(row):
    letter = CRAFT[row["spacecraft"]][0].lower()
    cam = row["camera"].replace("CAM", "")
    t = re.sub(r"[^0-9]", "", row["captured_utc"])  # yyyydddhhmmssmmm
    return f"{letter}{cam}-{t[:7]}-{t[7:]}"


UTC_RE = re.compile(r"\d{4}-\d{3}-\d\d:\d\d:\d\d\.\d{3}")
ID_RE = re.compile(r"[ab][1-4]?-\d{7}-\d{9}")
REQUEST_RE = re.compile(r"[0-9A-Z]{13}")
CAMERAS = {"", "CAM1", "CAM2", "CAM3", "CAM4"}
STATUSES = {"", "footprint", "partial: horizon or sky in frame"}


def check_row(n, r, f):
    """Stop the build if a catalogue or footprint row does not have the expected shape."""
    problems = []
    if r["spacecraft"] not in CRAFT:
        problems.append(f"spacecraft {r['spacecraft']!r}")
    if r["camera"] not in CAMERAS or f.get("camera", "") not in CAMERAS:
        problems.append(f"camera {r['camera']!r}/{f.get('camera', '')!r}")
    if not UTC_RE.fullmatch(r["captured_utc"]):
        problems.append(f"captured_utc {r['captured_utc']!r}")
    if not REQUEST_RE.fullmatch(r["request_code"]):
        problems.append(f"request_code {r['request_code']!r}")
    if r["group"][:1] not in GROUPS:
        problems.append(f"group {r['group']!r}")
    if f.get("status", "") not in STATUSES:
        problems.append(f"status {f.get('status')!r}")
    for k in ("orbit", "image_no"):
        if r[k] and not r[k].isdigit():
            problems.append(f"{k} {r[k]!r}")
    if not problems and not ID_RE.fullmatch(photo_id(r)):
        problems.append(f"id {photo_id(r)!r}")
    if problems:
        sys.exit(f"catalogue row {n} ({r['filename']}): unexpected " + ", ".join(problems))


def fnum(v, nd=None):
    if v in ("", None):
        return None
    x = float(v)
    return round(x, nd) if nd is not None else x


def load():
    with open(DATA / "moonkam_catalogue_public.csv", newline="") as fh:
        cat = list(csv.DictReader(fh))
    with open(DATA / "moonkam_footprints.csv", newline="") as fh:
        fp = {r["filename"]: r for r in csv.DictReader(fh)}
    rows = []
    for n, r in enumerate(cat, start=2):  # start=2: line number in the CSV, after the header
        if r["filename"].endswith(".bin"):
            continue  # 7 small .bin files; each has a .bmp of the same frame (same name and time)
        f = fp.get(r["filename"], {})
        check_row(n, r, f)
        t_file = parse_utc(r["captured_utc"])
        off = fnum(f.get("clock_offset_s")) or 0.0
        t_true = t_file + dt.timedelta(seconds=off)
        letter, name = CRAFT[r["spacecraft"]]
        cam = r["camera"].replace("CAM", "") or f.get("camera", "").replace("CAM", "")
        rows.append({
            "id": photo_id(r),
            "file": r["filename"],
            "folder": r["folder"],
            "group": r["group"][:1],
            "craft": letter, "craft_name": name,
            "cam": cam,
            "cam_known": bool(r["camera"]),
            "cam_source": f.get("camera_source", ""),
            "request": r["request_code"],
            "t_file": t_file, "t_true": t_true, "offset": off,
            "orbit": r["orbit"], "album": r["album"], "image_no": r["image_no"],
            "status": f.get("status", ""),
            "surface_only": f.get("status", "") == "footprint",
            "lon": fnum(f.get("center_lon"), 3), "lat": fnum(f.get("center_lat"), 3),
            "sub_lon": fnum(f.get("sub_lon"), 3), "sub_lat": fnum(f.get("sub_lat"), 3),
            "alt": fnum(f.get("alt_km"), 1),
            "on_moon": fnum(f.get("on_moon_fraction"), 2),
            "sun": fnum(f.get("sun_incidence_deg"), 1),
            "feat": f.get("nearest_feature", ""),
            "feat_d": fnum(f.get("nearest_feature_diam_km"), 1),
            "feat_km": fnum(f.get("nearest_feature_dist_km"), 1),
            "corners": [[float(a) for a in p.split(",")] for p in f.get("corners", "").split(";") if p],
        })
    rows.sort(key=lambda x: (x["t_true"], x["craft"], x["cam"]))
    return rows


def convert_images(rows, src):
    from PIL import Image
    index = {}
    for p in Path(src).rglob("*.bmp"):
        index.setdefault(p.name, p)
    (PUB / "img").mkdir(parents=True, exist_ok=True)
    (PUB / "th").mkdir(parents=True, exist_ok=True)
    missing, made = [], 0
    for r in rows:
        big, th = PUB / "img" / f"{r['id']}.jpg", PUB / "th" / f"{r['id']}.jpg"
        if big.exists() and th.exists():
            continue
        p = index.get(r["file"])
        if not p:
            missing.append(r["file"])
            continue
        im = Image.open(p).convert("RGB")
        im.save(big, "JPEG", quality=90, optimize=True, progressive=True)
        w = 360
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(th, "JPEG", quality=80, optimize=True)
        made += 1
        if made % 500 == 0:
            print(f"  {made} converted", flush=True)
    print(f"images: {made} converted, {len(missing)} missing", flush=True)
    for m in missing[:20]:
        print("  missing:", m)
    return {r["id"] for r in rows if (PUB / "th" / f"{r['id']}.jpg").exists()}


def make_moon(src):
    from PIL import Image
    out = PUB / "assets" / "moon.jpg"
    if out.exists():
        return
    im = Image.open(src)
    im = im.convert("RGB").resize((1440, 720), Image.LANCZOS)
    im.save(out, "JPEG", quality=82, optimize=True, progressive=True)


# ---------- page pieces ----------

NAV = [("index.html", "Photos", "photos"), ("map.html", "Map", "map"), ("s/", "Sequences", "seq"),
       ("d/", "Days", "days"), ("about.html", "About", "about")]


def head(title, desc, depth, extra="", active=""):
    up = "../" * depth
    links = "".join(
        f'<a href="{up}{href}"{" aria-current=\"page\"" if key == active else ""}>{label}</a>' for href, label, key in NAV)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{up}assets/style.css?v={ASSET_VER}">
{extra}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site">
  <a class="ia" href="https://archive.org/"><img src="{up}assets/internet-archive.png" width="36" height="36" alt="Internet Archive"></a>
  <a class="brand" href="{up}index.html">MoonKAM Photo Explorer</a>
  <nav aria-label="Site">{links}</nav>
</header>
"""


# Accessibility statement: update the date after each passing /explorer-checks re-run;
# remove the note if a run stops passing.
A11Y_CHECKED = dt.date(2026, 12, 2)
BUILT = dt.datetime.now().astimezone().replace(second=0, microsecond=0)


def foot(depth):
    built = (f'<time datetime="{BUILT.isoformat()}">{BUILT.strftime("%B %-d, %Y, %-I:%M %p")} '
             f'{BUILT.strftime("%Z")}</time>')
    return f"""<footer class="site">
  <p>A Wayback Machine Labs experiment, Internet Archive; not an official NASA publication.</p>
  <p>Photos: NASA / Caltech-JPL / MIT / Sally Ride Science, GRAIL MoonKAM, 2012 (public domain).
  Recovered and catalogued in 2026 by Swapnil Tamse (catalogue CC BY 4.0).
  Moon map: NASA Scientific Visualization Studio, CGI Moon Kit (LRO data).</p>
  <p>Feedback? <a href="{FEEDBACK}">Email us</a></p>
  <p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham
  (Internet Archive). Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code.</p>
  <p>Last updated {built}</p>
<!-- explorer-checks:note -->
<p class="explorer-checks-note" style="font-size:clamp(0.8333rem, 0.875em, 1rem);margin:1em 0 0">
  Meets WCAG 2.2 Level AA accessibility (and WCAG 2.1 AA and 2.0 AA), checked
  <time datetime="{A11Y_CHECKED.isoformat()}">{A11Y_CHECKED.strftime("%B %-d, %Y")}</time> by automated tests and manual review.
</p>
<!-- /explorer-checks:note -->
</footer>
</body>
</html>
"""


def fmt_t(t):
    return t.strftime("%-d %B %Y, %H:%M:%S") + f".{t.microsecond // 1000:03d} UTC"


def lonlat(lon, lat):
    if lon is None:
        return "not on the Moon"
    return f"{abs(lat):.2f}° {'N' if lat >= 0 else 'S'}, {abs(lon):.2f}° {'E' if lon >= 0 else 'W'}"


def moon_svg(r, zoom=False):
    """Equirectangular locator: footprint outline + centre dot over the Moon map.
    zoom=True crops to a 40° x 24° window around the picture (wider near the poles)."""
    W, H = 360, 180
    lon0, lat0 = (r["lon"], r["lat"]) if r["lon"] is not None else (r["sub_lon"], r["sub_lat"])
    if zoom and lon0 is None:
        return ""
    def xy(lon, lat):
        return (lon + 180) / 360 * W, (90 - lat) / 180 * H
    parts = []
    c = r["corners"]
    if len(c) == 4 and max(p[0] for p in c) - min(p[0] for p in c) < 180:
        pts = " ".join("{:.2f},{:.2f}".format(*xy(*p)) for p in c)
        parts.append(f'<polygon points="{pts}" class="fp"/>')
    if r["lon"] is not None:
        x, y = xy(r["lon"], r["lat"])
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" class="ring"/><circle cx="{x:.2f}" cy="{y:.2f}" r="1.6" class="dot"/>')
    elif r["sub_lon"] is not None:
        x, y = xy(r["sub_lon"], r["sub_lat"])
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" class="ring sub"/>')
    label = ("Map of the Moon marking where this picture was taken, " + lonlat(r["lon"], r["lat"])) if r["lon"] is not None \
        else "Map of the Moon marking the point below the spacecraft; the centre of this picture is off the Moon"
    vb = f"0 0 {W} {H}"
    if zoom:
        import math
        w = min(360, 40 / max(0.15, math.cos(math.radians(lat0))))
        h = 24
        cx, cy = xy(lon0, lat0)
        x0 = min(max(cx - w / 2, 0), W - w)
        y0 = min(max(cy - h / 2, 0), H - h)
        vb = f"{x0:.2f} {y0:.2f} {w:.2f} {h}"
        label = "Close-up of the same map"
        parts = [p.replace('r="5"', 'r="1.2"').replace('r="1.6"', 'r=".4"').replace('stroke-width', 'data-sw') for p in parts]
    return f"""<svg class="locator{' zoom' if zoom else ''}" viewBox="{vb}" preserveAspectRatio="none" role="img" aria-label="{esc(label)}">
<image href="../assets/moon.jpg" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none"/>
<g class="grid">{''.join(f'<line x1="{(lon+180)/360*W:.1f}" y1="0" x2="{(lon+180)/360*W:.1f}" y2="{H}"/>' for lon in range(-150,181,30))}{''.join(f'<line x1="0" y1="{(90-b)/180*H:.1f}" x2="{W}" y2="{(90-b)/180*H:.1f}"/>' for b in range(-60,61,30))}</g>
{''.join(parts)}
</svg>"""


def alt_text(r):
    s = f"Photo from {r['craft_name']}"
    if r["cam"]:
        s += f" camera {r['cam']}"
    s += f", {r['t_true'].strftime('%-d %B %Y %H:%M')} UTC"
    if r["feat"] and r["lon"] is not None:
        s += f", near {r['feat']}"
    if not r["surface_only"]:
        s += ", horizon or space in view"
    return s


FEATURED = "a3-2012075-000806581"  # 2012 gallery image 50, Emily Dickinson Elementary
STRIP_HALF = 6  # frames shown either side of the current one on a photo page


def short_place(r):
    return r["feat"] if r["feat"] and r["lon"] is not None else ("horizon or space" if not r["surface_only"] else "")


def thumb_li(r, up, extra_cap="", current=False):
    cap = f'{r["t_true"].strftime("%H:%M")} · {r["craft_name"]}{" " + esc(r["cam"]) if r["cam"] else ""}'
    place = short_place(r)
    if place:
        cap += " · " + esc(place)
    if extra_cap:
        cap = extra_cap
    cur = ' aria-current="true"' if current else ""
    return (f'<li id="p-{r["id"]}"><a href="{up}p/{r["id"]}.html"{cur}><img src="{up}th/{r["id"]}.jpg" width="360" height="243" '
            f'loading="lazy" decoding="async" alt="{esc(alt_text(r))}"><span class="cap">{cap}</span></a></li>')


def photo_page(r, prev, nxt, day_rows, seq):
    title = f"{r['craft_name']}{' camera ' + r['cam'] if r['cam'] else ''}, {r['t_true'].strftime('%-d %b %Y %H:%M:%S')} UTC"
    desc = f"MoonKAM student photo of the Moon taken by GRAIL {r['craft_name']} on {r['t_true'].strftime('%-d %B %Y')}" + (f", near {r['feat']}." if r["feat"] else ".")
    cam_line = esc(r["cam"] or "unknown")
    if r["craft"] == "B" and r["cam_source"]:
        cam_line = f"{esc(r['cam'] or '?')} ({esc(r['cam_source'])})"
    rows = [
        ("Spacecraft", f"GRAIL-{r['craft']} ({r['craft_name']})"),
        ("Camera", cam_line),
        ("Time taken (corrected)", fmt_t(r["t_true"])),
        ("Time in file name", fmt_t(r["t_file"]) + f" (the model puts the true time {abs(r['offset']):.2f} s earlier)"),
        ("Picture centre", lonlat(r["lon"], r["lat"])),
        ("Nearest named feature", f"{esc(r['feat'])} ({r['feat_d']} km across, {r['feat_km']} km from the centre)" if r["feat"] and r["lon"] is not None else "—"),
        ("What is in the picture", "Moon surface only" if r["surface_only"] else f"Horizon or space visible ({round((r['on_moon'] or 0)*100)}% Moon)"),
        ("Spacecraft height", f"{r['alt']} km above the Moon" if r["alt"] is not None else "—"),
        ("Point below the spacecraft", lonlat(r["sub_lon"], r["sub_lat"])),
        ("Sun angle", f"{r['sun']}° from overhead" if r["sun"] is not None else "—"),
        ("Request code", f"<code>{esc(r['request'])}</code>"),
    ]
    if r["group"] == "1":
        rows.append(("2012 gallery", f"Orbit {esc(r['orbit'])}, image {esc(r['image_no'])}" + (" (Emily Dickinson Elementary, Bozeman, Montana)" if r["album"] == "emily_dickinson" else "")))
    rows.append(("Catalogue status", esc(GROUPS[r["group"]])))
    rows.append(("Original file", f"<code>{esc(r['file'])}</code> in <a href=\"{RELEASE}\">the recovered collection's release v1.0</a> (Wayback Machine copy)"))
    dl = "".join(f"<tr><th scope=\"row\">{k}</th><td>{v}</td></tr>" for k, v in rows)
    pos = day_rows.index(r) + 1
    day = r["t_true"].date()
    prev_a = f'<a id="prev" rel="prev" href="{prev["id"]}.html">← Earlier</a>' if prev else '<span id="prev"></span>'
    next_a = f'<a id="next" rel="next" href="{nxt["id"]}.html">Later →</a>' if nxt else '<span id="next"></span>'
    ctx = f'<a id="ctx" href="../d/{day.isoformat()}.html#p-{r["id"]}">Picture {pos:,} of {len(day_rows):,} on {day.strftime("%-d %B")}</a>'
    key = []
    if r["feat"] and r["lon"] is not None:
        key.append(f'<li><span>Near</span> {esc(r["feat"])}</li>')
    key.append(f'<li><span>Where</span> {lonlat(r["lon"], r["lat"])}</li>')
    key.append(f'<li><span>View</span> {"Moon surface only" if r["surface_only"] else "Horizon or space in view"}</li>')
    if r["group"] == "1":
        key.append(f'<li><span>2012 gallery</span> image {esc(r["image_no"])}, Emily Dickinson Elementary</li>')
    # sequence strip: frames around this one
    frames = seq["rows"]
    k = frames.index(r)
    lo, hi = max(0, k - STRIP_HALF), min(len(frames), k + STRIP_HALF + 1)
    strip = "".join(thumb_li(f, "../", extra_cap=f"{i + 1}", current=(f is r)) for i, f in enumerate(frames[lo:hi], start=lo))
    seq_title = f"Frame {k + 1} of {len(frames)} in this sequence" if len(frames) > 1 else "A single frame"
    return head(title + " · MoonKAM", desc, 1, '<script src="../assets/photo.js?v=' + ASSET_VER + '" defer></script>\n') + f"""<main id="main" class="photo" data-id="{r['id']}">
<section class="stage">
  <div class="stage-in">
    <figure class="big" id="figure"><img src="../img/{r['id']}.jpg" width="720" height="486" alt="{esc(alt_text(r))}"></figure>
    <div class="side">
      <p class="crumbs"><a href="../d/{day.isoformat()}.html">{day.strftime("%-d %B %Y")}</a> · <a href="../s/{seq['id']}.html">{'Sequence of ' + str(len(frames)) + ' frames' if len(frames) > 1 else 'Single frame'}</a></p>
      <h1>{esc(title)}</h1>
      <ul class="keyfacts">{''.join(key)}</ul>
      <nav class="pager" aria-label="Neighbouring photos">{prev_a}{ctx}{next_a}</nav>
      <p class="hint" id="hint">Use the ← and → keys to step through photos.</p>
      <p class="actions"><a class="btn" href="../img/{r['id']}.jpg" download>Download JPEG</a>
      <button id="fs" class="btn ghost" type="button" hidden>Full screen</button></p>
    </div>
  </div>
</section>
<section class="seqstrip" aria-labelledby="seqh">
  <h2 id="seqh">{seq_title}</h2>
  <ol class="strip">{strip}</ol>
  <p><a href="../s/{seq['id']}.html">{'Play the whole sequence' if len(frames) > 1 else 'Sequence page'}</a> · request code <code>{esc(r['request'])}</code></p>
</section>
<div class="photo-meta">
  <section><h2>Details</h2><table class="facts">{dl}</table></section>
  <section class="where">
    <h2>Where on the Moon</h2>
    {moon_svg(r)}
    {moon_svg(r, zoom=True)}
    <p class="small">The outline is the computed ground area of the picture and the dot is its centre, from the footprint model in
    <a href="{README_WB}">Swapnil Tamse's catalogue</a> (NASA navigation and pointing data, LRO terrain).
    The model's tested error is about 1 to 5 km; it has not been peer reviewed. <a href="../map.html">See all photos on the map</a>.</p>
  </section>
</div>
</main>
""" + foot(1)


def index_page(rows, days, seqs):
    n = len(rows)
    ebb = sum(r["craft"] == "A" for r in rows)
    first, last = rows[0]["t_true"], rows[-1]["t_true"]
    byid = {r["id"]: r for r in rows}
    feat = byid.get(FEATURED, rows[0])
    gallery = [r for r in rows if r["group"] == "1"]
    gal = "".join(thumb_li(r, "", extra_cap=f"Image {esc(r['image_no'])} · {r['t_true'].strftime('%-d %b %H:%M')}") for r in gallery)
    day_opts = "".join(f'<option value="{d.isoformat()}">{d.strftime("%a %-d %b %Y")} ({c:,})</option>' for d, c in days)
    return head(TITLE, f"Browse {n:,} photos of the Moon that middle-school students requested from NASA's GRAIL spacecraft in 2012.", 0,
                '<script src="assets/app.js?v=' + ASSET_VER + '" defer></script>\n', active="photos") + f"""<main id="main" class="home">
<section class="hero">
  <div class="hero-in">
    <div class="hero-text">
      <h1>Photos of the Moon, requested by students</h1>
      <p>In 2012, middle-school classes picked places on the Moon for cameras on NASA's twin GRAIL spacecraft, Ebb and Flow,
      to photograph. The program's gallery later went offline. These pictures were recovered in 2026 from a mission backup drive.</p>
      <p class="stats"><strong>{n:,}</strong> photos · <strong>{len(seqs)}</strong> sequences · <strong>{len(days)}</strong> days,
      {first.strftime('%-d %B')} to {last.strftime('%-d %B %Y')} · {ebb:,} by Ebb, {n - ebb:,} by Flow</p>
      <p class="hero-links"><a class="btn" href="map.html">Explore the map</a> <a class="btn ghost-dark" href="s/">Play a sequence</a>
      <a href="about.html">How they were recovered</a></p>
    </div>
    <figure class="hero-photo">
      <a href="p/{feat['id']}.html"><img src="img/{feat['id']}.jpg" width="720" height="486" alt="{esc(alt_text(feat))}"></a>
      <figcaption>Image {esc(feat['image_no'])} in the 2012 gallery, requested by Emily Dickinson Elementary, Bozeman, Montana:
      the first MoonKAM photo of the lunar surface, according to the recovery project.</figcaption>
    </figure>
  </div>
</section>
<section class="gallery" aria-labelledby="galh">
  <h2 id="galh">From the 2012 gallery</h2>
  <p class="sub">The {len(gallery)} recovered photos that can be matched to a numbered picture in the original gallery, all requested by one class.</p>
  <ol class="strip">{gal}</ol>
</section>
<section class="browse" aria-labelledby="allh">
  <h2 id="allh">All photos</h2>
  <details class="filterbox" id="filterbox" open>
  <summary>Filters</summary>
  <form class="filters" id="filters" role="search" aria-label="Filter photos">
    <label>Day<select name="day"><option value="">All days</option>{day_opts}</select></label>
    <label>Spacecraft<select name="craft"><option value="">Both</option><option value="A">Ebb (GRAIL-A)</option><option value="B">Flow (GRAIL-B)</option></select></label>
    <label>Camera<select name="cam"><option value="">Any</option><option value="1">1</option><option value="2">2</option><option value="3">3</option></select></label>
    <label>In the picture<select name="view"><option value="">Anything</option><option value="surface">Moon surface only</option><option value="horizon">Horizon or space visible</option></select></label>
    <label>Near a crater or feature<input name="feat" list="feats" placeholder="e.g. Tycho" autocomplete="off"></label>
    <label>Catalogue<select name="group"><option value="">All photos</option><option value="1">Shown in the 2012 gallery</option><option value="12">Request known</option></select></label>
    <label>Order<select name="sort"><option value="asc">Earliest first</option><option value="desc">Latest first</option></select></label>
    <button type="reset" class="btn ghost">Clear</button>
    <datalist id="feats"></datalist>
  </form>
  </details>
  <p id="count" class="count" aria-live="polite">{n:,} photos</p>
  <ol id="grid" class="grid"></ol>
  <p class="more"><button id="more" class="btn" type="button" hidden>Show more</button></p>
  <noscript><p>The filterable grid needs JavaScript. Without it, browse <a href="d/">the photos day by day</a> or <a href="s/">by sequence</a>.</p></noscript>
</section>
</main>
""" + foot(0)


# ---------- sequences ----------

SEQ_GAP_S = 600  # a new sequence starts after a gap of more than 10 minutes within one request


def make_sequences(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["craft"], r["cam"], r["request"]), []).append(r)
    seqs = []
    for (craft, cam, req), frs in groups.items():
        frs.sort(key=lambda x: x["t_true"])
        runs, cur = [], [frs[0]]
        for a, b in itertools.pairwise(frs):
            if (b["t_true"] - a["t_true"]).total_seconds() > SEQ_GAP_S:
                runs.append(cur)
                cur = []
            cur.append(b)
        runs.append(cur)
        for i, run in enumerate(runs, start=1):
            sid = f"{craft.lower()}{cam}-{req}" + (f"-{i}" if len(runs) > 1 else "")
            seqs.append({"id": sid, "rows": run})
    seqs.sort(key=lambda s: s["rows"][0]["t_true"])
    for s in seqs:
        for k, r in enumerate(s["rows"]):
            r["seq"] = s
            r["seq_pos"] = k
    return seqs


def seq_label(s):
    a, b = s["rows"][0], s["rows"][-1]
    cam = f" camera {a['cam']}" if a["cam"] else ""
    span = a["t_true"].strftime("%H:%M") + ("–" + b["t_true"].strftime("%H:%M") if len(s["rows"]) > 1 else "")
    return f"{a['craft_name']}{cam}, {a['t_true'].strftime('%-d %B %Y')}, {span} UTC"


def seq_places(s):
    names = []
    for r in s["rows"]:
        p = r["feat"] if r["feat"] and r["lon"] is not None else ""
        if p and (not names or names[-1] != p):
            names.append(p)
    if not names:
        return "horizon or space"
    return names[0] if len(names) == 1 else f"{names[0]} to {names[-1]}"


def seq_track_svg(s):
    W, H = 360, 180
    pts = [((r["lon"] + 180) / 360 * W, (90 - r["lat"]) / 180 * H) for r in s["rows"] if r["lon"] is not None]
    if not pts:
        return ""
    segs, cur = [], [pts[0]]
    for a, b in itertools.pairwise(pts):
        if abs(a[0] - b[0]) > W / 2:
            segs.append(cur)
            cur = []
        cur.append(b)
    segs.append(cur)
    lines = "".join('<polyline class="track" points="' + " ".join(f"{x:.2f},{y:.2f}" for x, y in sg) + '"/>' for sg in segs)
    x0, y0 = pts[0]
    x1, y1 = pts[-1]
    return f"""<svg class="locator" viewBox="0 0 {W} {H}" role="img" aria-label="Map of the Moon showing the ground track of this sequence, from {lonlat(s['rows'][0]['lon'], s['rows'][0]['lat'])}">
<image href="../assets/moon.jpg" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none"/>
{lines}<circle cx="{x0:.2f}" cy="{y0:.2f}" r="3" class="ring"/><circle cx="{x1:.2f}" cy="{y1:.2f}" r="2" class="dot"/>
</svg>"""


def seq_page(s, prev_s, next_s):
    frs = s["rows"]
    label = seq_label(s)
    data = [[r["id"], r["t_true"].strftime("%H:%M:%S"), r["feat"] if r["feat"] and r["lon"] is not None else ("horizon or space" if not r["surface_only"] else "")] for r in frs]
    strip = "".join(thumb_li(r, "../", extra_cap=f"{i} · {r['t_true'].strftime('%H:%M:%S')}") for i, r in enumerate(frs, start=1))
    nav = [f'<a rel="prev" href="{prev_s["id"]}.html">← Earlier sequence</a>' if prev_s else "<span></span>",
           '<a href="./">All sequences</a>',
           f'<a rel="next" href="{next_s["id"]}.html">Later sequence →</a>' if next_s else "<span></span>"]
    first = frs[0]
    player = ""
    if len(frs) > 1:
        player = f"""<div class="player" id="player">
  <figure class="big"><img id="frame" src="../img/{first['id']}.jpg" width="720" height="486" alt="{esc(alt_text(first))}"></figure>
  <div class="controls">
    <button type="button" class="btn ghost" id="back" aria-label="Previous frame">◀</button>
    <button type="button" class="btn" id="play">Play</button>
    <button type="button" class="btn ghost" id="fwd" aria-label="Next frame">▶</button>
    <label class="scrub">Frame <input type="range" id="scrub" min="1" max="{len(frs)}" value="1"></label>
    <label>Speed <select id="speed"><option value="1">1 per second</option><option value="3" selected>3 per second</option><option value="6">6 per second</option></select></label>
  </div>
  <p class="frameinfo" id="frameinfo" aria-live="polite">Frame 1 of {len(frs)} · {first['t_true'].strftime('%H:%M:%S')} UTC</p>
  <p><a id="framelink" href="../p/{first['id']}.html">Open this frame's page</a></p>
</div>
<script type="application/json" id="frames">{json.dumps(data)}</script>"""
    else:
        player = f'<figure class="big"><a href="../p/{first["id"]}.html"><img src="../img/{first["id"]}.jpg" width="720" height="486" alt="{esc(alt_text(first))}"></a></figure>'
    return head(f"{label} · {TITLE}", f"A sequence of {len(frs)} MoonKAM photos: {label}, over {seq_places(s)}.", 1,
                '<script src="../assets/seq.js?v=' + ASSET_VER + '" defer></script>\n', active="seq") + f"""<main id="main" class="sequence">
<p class="crumbs"><a href="./">Sequences</a> · <a href="../d/{first['t_true'].date().isoformat()}.html">{first['t_true'].strftime('%-d %B %Y')}</a></p>
<h1>{esc(label)}</h1>
<p class="sub">{len(frs)} frame{'s' if len(frs) != 1 else ''} from request <code>{esc(first['request'])}</code>, over {esc(seq_places(s))}.
Frames in a sequence were taken about 40 seconds apart as the spacecraft flew over the Moon.</p>
<nav class="pager" aria-label="Other sequences">{''.join(nav)}</nav>
<div class="seq-layout">
  <section class="stage-dark">{player}</section>
  <section class="where"><h2>Ground track</h2>{seq_track_svg(s)}
  <p class="small">The line joins the picture centres; the ring marks the first frame.</p></section>
</div>
<section aria-labelledby="allf"><h2 id="allf">All frames</h2><ol class="grid">{strip}</ol></section>
</main>
""" + foot(1)


def seq_index_page(seqs):
    by_day = {}
    for s in seqs:
        by_day.setdefault(s["rows"][0]["t_true"].date(), []).append(s)
    parts = []
    for d, ss in sorted(by_day.items()):
        cards = "".join(
            f'<li><a href="{s["id"]}.html"><img src="../th/{s["rows"][len(s["rows"]) // 2]["id"]}.jpg" width="360" height="243" loading="lazy" decoding="async" alt="">'
            f'<span class="cap"><strong>{len(s["rows"])} frame{"s" if len(s["rows"]) != 1 else ""}</strong> · {esc(s["rows"][0]["craft_name"])}'
            f'{" " + esc(s["rows"][0]["cam"]) if s["rows"][0]["cam"] else ""} · {s["rows"][0]["t_true"].strftime("%H:%M")} UTC<br>{esc(seq_places(s))}</span></a></li>'
            for s in ss)
        parts.append(f'<section aria-labelledby="d{d.isoformat()}"><h2 id="d{d.isoformat()}">{d.strftime("%A %-d %B %Y")}</h2><ol class="grid seqgrid">{cards}</ol></section>')
    return head(f"Sequences · {TITLE}", f"The {len(seqs)} sequences of MoonKAM photos: runs of frames taken about 40 seconds apart, each playable as a flipbook.", 1,
                active="seq") + f"""<main id="main">
<h1>Sequences</h1>
<p class="sub">Each class request produced a run of frames taken about 40 seconds apart as Ebb or Flow passed over the Moon.
There are {len(seqs)} runs here; open one to play it as a flipbook and see its ground track.</p>
{''.join(parts)}
</main>
""" + foot(1)


# ---------- map ----------

def map_page(rows, days):
    counts = {}
    for r in rows:
        if r["feat"] and r["lon"] is not None:
            counts[r["feat"]] = counts.get(r["feat"], 0) + 1
    top = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:40]
    places = "".join(f'<li><a href="index.html?feat={urllib.parse.quote(n)}">{esc(n)}</a> <span>{c}</span></li>' for n, c in top)
    on_map = sum(1 for r in rows if r["lon"] is not None)
    day_opts = "".join(f'<option value="{d.isoformat()}">{d.strftime("%-d %b")}</option>' for d, _ in days)
    return head(f"Map · {TITLE}", f"Where on the Moon the {on_map:,} MoonKAM photos were taken, on an interactive map.", 0,
                '<script src="assets/map.js?v=' + ASSET_VER + '" defer></script>\n', active="map") + f"""<main id="main" class="mappage">
<h1>Where the photos were taken</h1>
<p class="sub">Each dot is the centre of one of the {on_map:,} photos; the lines they form are the spacecraft's paths over the Moon.
Select a spot to see the photos taken there. Drag to move; zoom with the buttons, a pinch, or Ctrl/⌘ and scroll.
With the keyboard: arrow keys move, + and − zoom, Enter shows the photos at the centre.</p>
<form class="filters compact" id="mapfilters" aria-label="Filter the map">
  <label>Spacecraft<select name="craft"><option value="">Both</option><option value="A">Ebb</option><option value="B">Flow</option></select></label>
  <label>Day<select name="day"><option value="">All days</option>{day_opts}</select></label>
  <label>In the picture<select name="view"><option value="">Anything</option><option value="surface">Moon surface only</option><option value="horizon">Horizon or space visible</option></select></label>
  <span class="legend" aria-hidden="true"><i class="ebb"></i>Ebb <i class="flow"></i>Flow</span>
</form>
<div class="mapwrap">
  <canvas id="moonmap" width="1440" height="720" tabindex="0" role="img" aria-label="Map of the Moon with a dot for each photo. Use the list of places below the map for a text version."></canvas>
  <div class="mapzoom"><button type="button" class="btn ghost" id="zin" aria-label="Zoom in">+</button><button type="button" class="btn ghost" id="zout" aria-label="Zoom out">−</button><button type="button" class="btn ghost" id="zreset">Reset</button></div>
</div>
<p id="mapcount" class="count" aria-live="polite"></p>
<section id="picked" class="picked" aria-live="polite" hidden></section>
<section aria-labelledby="placesh"><h2 id="placesh">Most-photographed places</h2>
<p class="sub">The named craters and features nearest to the most photo centres. Each opens those photos in the grid.</p>
<ol class="places">{places}</ol></section>
<noscript><p>The map needs JavaScript; the list of places above works without it.</p></noscript>
</main>
""" + foot(0)


def day_index_page(days):
    items = "".join(f'<li><a href="{d.isoformat()}.html">{d.strftime("%A %-d %B %Y")}</a>: {c:,} photos</li>' for d, c in days)
    return head("Photos by day · " + TITLE, "MoonKAM photos of the Moon, listed by the day they were taken in 2012.", 1, active="days") + f"""<main id="main" class="prose">
<h1>Photos by day</h1>
<ul class="daylist">{items}</ul>
</main>
""" + foot(1)


def day_page(d, rows, prev_d, next_d):
    lis = "".join(f'<li id="p-{r["id"]}"><a href="../p/{r["id"]}.html"><img src="../th/{r["id"]}.jpg" width="360" height="243" loading="lazy" decoding="async" alt="{esc(alt_text(r))}">'
                  f'<span class="cap">{r["t_true"].strftime("%H:%M")} · {r["craft_name"]}{" " + esc(r["cam"]) if r["cam"] else ""}'
                  f'{" · " + esc(r["feat"]) if r["feat"] and r["lon"] is not None else ""}</span></a></li>' for r in rows)
    nav = [f'<a rel="prev" href="{prev_d.isoformat()}.html">← {prev_d.strftime("%-d %B")}</a>' if prev_d else "<span></span>",
           '<a href="./">All days</a>',
           f'<a rel="next" href="{next_d.isoformat()}.html">{next_d.strftime("%-d %B")} →</a>' if next_d else "<span></span>"]
    title = d.strftime("%A %-d %B %Y")
    return head(f"{title} · {TITLE}", f"{len(rows):,} MoonKAM photos of the Moon taken on {title} (UTC).", 1, active="days") + f"""<main id="main">
<h1>{title}</h1>
<p class="count">{len(rows):,} photos, in the order they were taken (UTC). <a href="../index.html?day={d.isoformat()}">Filter this day</a></p>
<nav class="pager" aria-label="Other days">{"".join(nav)}</nav>
<ol class="grid">{lis}</ol>
</main>
""" + foot(1)


def sitemap(rows, days, seqs):
    urls = (["", "about.html", "map.html", "d/", "s/"] + [f"d/{d.isoformat()}.html" for d, _ in days]
            + [f"s/{s['id']}.html" for s in seqs] + [f"p/{r['id']}.html" for r in rows])
    body = "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'


def about_page(rows):
    n = len(rows)
    g1 = sum(r["group"] == "1" for r in rows)
    g2 = sum(r["group"] == "2" for r in rows)
    return head("About · MoonKAM Photo Explorer", "Where these MoonKAM photos came from and how they were recovered.", 0, active="about") + f"""<main id="main" class="prose">
<h1>About these photos</h1>
<p>This explorer makes the recovered MoonKAM pictures easy to browse: by day, spacecraft, camera and place on the Moon,
each with its own page. It was built at the Internet Archive so the collection, rescued with help from Wayback Machine copies of
the lost gallery, can be seen and checked by anyone.</p>

<h2>MoonKAM</h2>
<p>MoonKAM (Moon Knowledge Acquired by Middle school students) was the education part of NASA's GRAIL mission, which mapped the
Moon's gravity in 2012 with two spacecraft, GRAIL-A ("Ebb") and GRAIL-B ("Flow"). Each spacecraft carried small cameras.
Classes picked places on the Moon, sent requests, and got the pictures back through a website run by Sally Ride Science
at UC San Diego. That gallery later went offline.</p>

<h2>How the pictures came back</h2>
<p>Swapnil Tamse recovered this set in 2026. According to <a href="{README_WB}">his project's README</a> (read 2 December 2026) and an
<a href="{ARTICLE_WB}">American Bazaar article of 2 December 2026</a>:</p>
<ul>
<li>Wayback Machine copies of the old gallery pages gave 181 original file names, each with an orbit, an image number and a capture time.</li>
<li>The pictures themselves came from a backup drive kept by Chris Leong, MoonKAM's former technical lead; Margaret King at Sally Ride Science made the connection.</li>
<li>Files were matched on request code and exact capture time, then duplicates and damaged files were removed. The released
catalogue lists 5,797 files: {n:,} pictures (BMP) plus 7 small <code>.bin</code> files, each with the same name and time as one of
the BMP pictures. This site shows the {n:,} pictures.</li>
<li>File-name times turned out to be late (23.44 s for Ebb, 61.5 s for Flow). Times on this site are corrected; each photo page also shows the file-name time.</li>
<li>Cornell University's Spacecraft Planetary Image Facility has agreed to be the collection's permanent home.</li>
</ul>
<p>Of the {n:,} pictures, {g1} can be tied to a numbered picture in the 2012 gallery and {g2} more to a known request.
The rest are "not yet identified": the picture is real, but which class asked for it is not known yet.
A small number of pictures tagged with students' names were left out of the public release on purpose.</p>

<h2>Where on the Moon</h2>
<p>Locations come from Tamse's footprint model (<code>moonkam_footprints.csv</code>), which traces each pixel from NASA's
spacecraft navigation and pointing data onto a Lunar Reconnaissance Orbiter (LRO) elevation model. On test pictures not used to
build it, the model was off by about 0.3 to 4.6 km. It has not been peer reviewed. Flow did not record which camera took each picture;
the model works it out from where the sky appears, and pictures with no sky are placed as camera 1.</p>

<h2>Ways to explore</h2>
<ul>
<li><a href="index.html">Photos</a>: every picture in a grid, with filters. A photo page's Earlier and Later links (and the ← → keys) step through the results you came from.</li>
<li><a href="map.html">Map</a>: the centre of every picture on a map of the Moon; select a spot to see the pictures taken there.</li>
<li><a href="s/">Sequences</a>: the frames of one request, taken about 40 seconds apart, played as a flipbook with their ground track.
Sequences are grouped by this site, not by the catalogue: same spacecraft, camera and request code, split wherever more than 10 minutes pass between frames.</li>
<li><a href="d/">Days</a>: every picture, day by day.</li>
</ul>

<h2>Sources and copies</h2>
<ul>
<li>Photos, catalogue and footprints: the recovered collection published by Swapnil Tamse,
<a href="{RELEASE}">release v1.0</a> (<a href="{REPO}">project page</a>), as saved in the Wayback Machine on 3 December 2026 (UTC).
All eight release files were saved and their sizes checked against the originals. His project site,
<a href="{SITE_WB}">grail.swapniltamse.com</a>, with its <a href="{MAP_WB}">Moon map</a>, was saved the same day.</li>
<li>Copies of the catalogue used here: <a href="data/moonkam_catalogue_public.csv">catalogue CSV</a>,
<a href="data/moonkam_footprints.csv">footprints CSV</a> (CC BY 4.0, Swapnil Tamse).</li>
<li>Pictures on this site are JPEG copies of the original 720 × 486 BMP files. The originals are in the release's zip files.</li>
<li>The <a href="https://web.archive.org/">Wayback Machine</a> is a service of the <a href="https://archive.org/">Internet Archive</a>.</li>
</ul>

<h2>Dates, counts and what is left out</h2>
<ul>
<li>The pictures were taken between {rows[0]["t_true"].strftime("%-d %B")} and {rows[-1]["t_true"].strftime("%-d %B %Y")} (UTC), on {len({r["t_true"].date() for r in rows})} days.</li>
<li>Counts are from release v1.0 of the catalogue, read on 2 December 2026, and the footprints file of 17 November 2026.</li>
<li>Left out: the pictures with students' names (withheld from the public release), the 7 <code>.bin</code> files, and any MoonKAM
pictures not on the recovered backup drive. Pictures from the mission's last day, 17 December 2012, are not in this set.</li>
</ul>

<h2>How it was built</h2>
<p>Python turns the catalogue into static HTML pages and converts each BMP to JPEG with Pillow; a small JavaScript file filters the photo grid.</p>
<p>This site was made by Claude, an AI model made by Anthropic, working in Claude Code at the direction of Mark Graham
(Internet Archive). Mark Graham decided what it should be and what it should cover; Claude did the research and wrote the code.</p>

<h2>Accessibility</h2>
<p>Meets WCAG 2.2 Level AA accessibility (and WCAG 2.1 AA and 2.0 AA), checked
<time datetime="{A11Y_CHECKED.isoformat()}">{A11Y_CHECKED.strftime("%B %-d, %Y")}</time> by automated tests and manual review.</p>

<h2>Web archives</h2>
<p>Web archives are welcome to capture this site. If your crawler has trouble capturing it, contact info@archive.org.</p>

<h2>Rights</h2>
<p>The pictures are NASA mission material (credit NASA / Caltech-JPL / MIT / Sally Ride Science). The catalogue and footprints are
CC BY 4.0, credit Swapnil Tamse. The Moon map is from NASA's Scientific Visualization Studio CGI Moon Kit. This explorer is a
Wayback Machine Labs experiment from the Internet Archive and is not affiliated with or endorsed by NASA.</p>
</main>
""" + foot(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="folder of unzipped .bmp files")
    ap.add_argument("--moon", help="equirectangular Moon map image")
    a = ap.parse_args()
    rows = load()
    for d in ("p", "d", "s", "data", "assets"):
        (PUB / d).mkdir(parents=True, exist_ok=True)
    have = convert_images(rows, a.src) if a.src else {r["id"] for r in rows if (PUB / "th" / f"{r['id']}.jpg").exists()}
    if a.moon:
        make_moon(a.moon)
    total = len(rows)
    rows = [r for r in rows if r["id"] in have] if have else rows
    if len(rows) < total:
        print(f"warning: only {len(rows)} photos have images; pages built for those", file=sys.stderr)
    for f in ("style.css", "app.js", "photo.js", "seq.js", "map.js", "internet-archive.png"):
        shutil.copy(ROOT / "src" / f, PUB / "assets" / f)
    for f in ("moonkam_catalogue_public.csv", "moonkam_footprints.csv"):
        shutil.copy(DATA / f, PUB / "data" / f)

    seqs = make_sequences(rows)
    by_day = {}
    for r in rows:
        by_day.setdefault(r["t_true"].date(), []).append(r)
    for i, r in enumerate(rows):
        prev = rows[i - 1] if i else None
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        (PUB / "p" / f"{r['id']}.html").write_text(photo_page(r, prev, nxt, by_day[r["t_true"].date()], r["seq"]))
    days = [(d, len(v)) for d, v in sorted(by_day.items())]
    (PUB / "index.html").write_text(index_page(rows, days, seqs))
    (PUB / "about.html").write_text(about_page(rows))
    (PUB / "map.html").write_text(map_page(rows, days))
    dl = [d for d, _ in days]
    for i, d in enumerate(dl):
        (PUB / "d" / f"{d.isoformat()}.html").write_text(
            day_page(d, by_day[d], dl[i - 1] if i else None, dl[i + 1] if i + 1 < len(dl) else None))
    (PUB / "d" / "index.html").write_text(day_index_page(days))
    for f in (PUB / "s").glob("*.html"):
        f.unlink()
    for i, s in enumerate(seqs):
        (PUB / "s" / f"{s['id']}.html").write_text(
            seq_page(s, seqs[i - 1] if i else None, seqs[i + 1] if i + 1 < len(seqs) else None))
    (PUB / "s" / "index.html").write_text(seq_index_page(seqs))
    (PUB / "sitemap.xml").write_text(sitemap(rows, days, seqs))

    # compact data for the grid and map: one array per photo
    fields = ["id", "t", "day", "craft", "cam", "view", "feat", "group", "alt", "lon", "lat", "seq"]
    seq_index = {s["id"]: i for i, s in enumerate(seqs)}
    out = []
    for r in rows:
        out.append([r["id"], r["t_true"].strftime("%H:%M:%S"), r["t_true"].date().isoformat(), r["craft"], r["cam"],
                    1 if r["surface_only"] else 0, r["feat"] if r["lon"] is not None else "", int(r["group"]), alt_text(r),
                    r["lon"], r["lat"], seq_index[r["seq"]["id"]]])
    (PUB / "data" / "photos.json").write_text(json.dumps(
        {"fields": fields, "rows": out, "seqs": [[s["id"], len(s["rows"])] for s in seqs]}, separators=(",", ":")))
    print(f"built {len(rows)} photo pages, {len(days)} days, {len(seqs)} sequences")


if __name__ == "__main__":
    main()
