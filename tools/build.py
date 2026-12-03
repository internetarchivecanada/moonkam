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
import json
import re
import shutil
import sys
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
ASSET_VER = "4"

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

def head(title, desc, depth, extra=""):
    up = "../" * depth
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
  <nav aria-label="Site"><a href="{up}index.html">Photos</a><a href="{up}d/">Days</a><a href="{up}about.html">About</a></nav>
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


def photo_page(r, prev, nxt, day_rows):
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
    nav = []
    nav.append(f'<a rel="prev" href="{prev["id"]}.html">← Earlier</a>' if prev else '<span></span>')
    nav.append(f'<a href="../d/{r["t_true"].date().isoformat()}.html#p-{r["id"]}">Picture {pos:,} of {len(day_rows):,} on {r["t_true"].strftime("%-d %B")}</a>')
    nav.append(f'<a rel="next" href="{nxt["id"]}.html">Later →</a>' if nxt else '<span></span>')
    return head(title + " · MoonKAM", desc, 1) + f"""<main id="main" class="photo">
<h1>{esc(title)}</h1>
<nav class="pager" aria-label="Neighbouring photos">{''.join(nav)}</nav>
<figure class="big"><img src="../img/{r['id']}.jpg" width="720" height="486" alt="{esc(alt_text(r))}"></figure>
<div class="photo-meta">
  <table class="facts">{dl}</table>
  <div class="where">
    <h2>Where on the Moon</h2>
    {moon_svg(r)}
    {moon_svg(r, zoom=True)}
    <p class="small">The outline is the computed ground area of the picture and the dot is its centre, from the footprint model in
    <a href="{README_WB}">Swapnil Tamse's catalogue</a> (NASA navigation and pointing data, LRO terrain).
    The model's tested error is about 1 to 5 km; it has not been peer reviewed.</p>
    <p><a class="btn" href="../img/{r['id']}.jpg" download>Download JPEG</a></p>
  </div>
</div>
</main>
""" + foot(1)


def index_page(rows, days):
    n = len(rows)
    ebb = sum(r["craft"] == "A" for r in rows)
    first, last = rows[0]["t_true"], rows[-1]["t_true"]
    day_links = "".join(f'<li><a href="d/{d.isoformat()}.html">{d.strftime("%-d %b")}</a> <span>{c:,}</span></li>' for d, c in days)
    day_opts = "".join(f'<option value="{d.isoformat()}">{d.strftime("%a %-d %b %Y")} ({c:,})</option>' for d, c in days)
    return head("MoonKAM Photo Explorer", f"Browse {n:,} photos of the Moon that middle-school students requested from NASA's GRAIL spacecraft in 2012.", 0,
                '<script src="assets/app.js?v=' + ASSET_VER + '" defer></script>\n') + f"""<main id="main">
<section class="intro">
  <h1>Photos of the Moon, requested by students</h1>
  <p>In 2012, middle-school classes chose places on the Moon for cameras on NASA's twin GRAIL spacecraft, Ebb and Flow, to photograph.
  The program's public gallery went offline and most of its pictures were lost from the web. These {n:,} pictures were recovered in 2026
  from a mission backup drive. They were taken between {first.strftime('%-d %B')} and {last.strftime('%-d %B %Y')}: {ebb:,} by Ebb and {n-ebb:,} by Flow.
  <a href="about.html">How they were recovered</a>.</p>
  <nav class="days" aria-label="Photos by day"><h2>By day</h2><ul>{day_links}</ul></nav>
</section>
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
<p id="count" class="count" aria-live="polite">{n:,} photos</p>
<ol id="grid" class="grid"></ol>
<p class="more"><button id="more" class="btn" type="button" hidden>Show more</button></p>
<noscript><p>The filterable grid needs JavaScript. Without it, browse <a href="d/">the photos day by day</a>.</p></noscript>
</main>
""" + foot(0)


def day_index_page(days):
    items = "".join(f'<li><a href="{d.isoformat()}.html">{d.strftime("%A %-d %B %Y")}</a>: {c:,} photos</li>' for d, c in days)
    return head("Photos by day · " + TITLE, "MoonKAM photos of the Moon, listed by the day they were taken in 2012.", 1) + f"""<main id="main" class="prose">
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
    return head(f"{title} · {TITLE}", f"{len(rows):,} MoonKAM photos of the Moon taken on {title} (UTC).", 1) + f"""<main id="main">
<h1>{title}</h1>
<p class="count">{len(rows):,} photos, in the order they were taken (UTC). <a href="../index.html?day={d.isoformat()}">Filter this day</a></p>
<nav class="pager" aria-label="Other days">{"".join(nav)}</nav>
<ol class="grid">{lis}</ol>
</main>
""" + foot(1)


def sitemap(rows, days):
    urls = ["", "about.html", "d/"] + [f"d/{d.isoformat()}.html" for d, _ in days] + [f"p/{r['id']}.html" for r in rows]
    body = "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>\n'


def about_page(rows):
    n = len(rows)
    g1 = sum(r["group"] == "1" for r in rows)
    g2 = sum(r["group"] == "2" for r in rows)
    return head("About · MoonKAM Photo Explorer", "Where these MoonKAM photos came from and how they were recovered.", 0) + f"""<main id="main" class="prose">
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
    for d in ("p", "d", "data", "assets"):
        (PUB / d).mkdir(parents=True, exist_ok=True)
    have = convert_images(rows, a.src) if a.src else {r["id"] for r in rows if (PUB / "th" / f"{r['id']}.jpg").exists()}
    if a.moon:
        make_moon(a.moon)
    rows = [r for r in rows if r["id"] in have] if have else rows
    if len(have) < len(load()):
        print(f"warning: only {len(have)} photos have images; pages built for those", file=sys.stderr)
    for f in ("style.css", "app.js", "internet-archive.png"):
        shutil.copy(ROOT / "src" / f, PUB / "assets" / f)
    for f in ("moonkam_catalogue_public.csv", "moonkam_footprints.csv"):
        shutil.copy(DATA / f, PUB / "data" / f)

    by_day = {}
    for r in rows:
        by_day.setdefault(r["t_true"].date(), []).append(r)
    for i, r in enumerate(rows):
        prev = rows[i - 1] if i else None
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        (PUB / "p" / f"{r['id']}.html").write_text(photo_page(r, prev, nxt, by_day[r["t_true"].date()]))
    days = [(d, len(v)) for d, v in sorted(by_day.items())]
    (PUB / "index.html").write_text(index_page(rows, days))
    (PUB / "about.html").write_text(about_page(rows))
    dl = [d for d, _ in days]
    for i, d in enumerate(dl):
        (PUB / "d" / f"{d.isoformat()}.html").write_text(
            day_page(d, by_day[d], dl[i - 1] if i else None, dl[i + 1] if i + 1 < len(dl) else None))
    (PUB / "d" / "index.html").write_text(day_index_page(days))
    (PUB / "sitemap.xml").write_text(sitemap(rows, days))

    # compact data for the grid: one array per photo
    fields = ["id", "t", "day", "craft", "cam", "view", "feat", "group", "alt"]
    out = []
    for r in rows:
        out.append([r["id"], r["t_true"].strftime("%H:%M:%S"), r["t_true"].date().isoformat(), r["craft"], r["cam"],
                    1 if r["surface_only"] else 0, r["feat"] if r["lon"] is not None else "", int(r["group"]), alt_text(r)])
    (PUB / "data" / "photos.json").write_text(json.dumps({"fields": fields, "rows": out}, separators=(",", ":")))
    print(f"built {len(rows)} photo pages, {len(days)} days")


if __name__ == "__main__":
    main()
