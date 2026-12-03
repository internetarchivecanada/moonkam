# MoonKAM Photo Explorer

A browsable, filterable copy of the 5,790 GRAIL MoonKAM pictures recovered in 2026 by Swapnil Tamse
([swapniltamse/moonkam-archive](https://github.com/swapniltamse/moonkam-archive), release v1.0).
In 2012 middle-school classes requested these pictures of the Moon from cameras on NASA's GRAIL spacecraft Ebb and Flow.

Live: https://wayback-labs.sf.archive.org/moonkam/ (studio service `moonkam`, static, port 8407).

## Build

```
python3 tools/build.py --src <folder of unzipped .bmp files> --moon <equirectangular Moon map>
```

- The build checks every catalogue row (spacecraft, camera, time, request code, id) and stops with the row number if one does not fit.
- `data/moonkam_catalogue_public.csv` and `data/moonkam_footprints.csv` are copies of the upstream catalogue and
  footprints (CC BY 4.0, Swapnil Tamse). Refresh them from the upstream repo when it changes.
- The catalogue lists 5,797 files: 5,790 BMP pictures and 7 `.bin` files that share a name and time with a BMP. Only the BMPs are shown.
- Images: each BMP (720 × 486) becomes `public/img/<id>.jpg` and a 360 px thumbnail `public/th/<id>.jpg`.
  Conversion is skipped when the output exists. Needs Pillow: `pip install -r requirements.txt`.
- Moon map: NASA SVS CGI Moon Kit `lroc_color_poles_2k.tif` (https://svs.gsfc.nasa.gov/4720), resized to `public/assets/moon.jpg`.
- Photo ids: `<a|b><camera>-<yyyyddd>-<hhmmssmmm>` from the file-name time (for example `a1-2012075-020313573`).
  Displayed times are corrected by the footprint model's clock offset (Ebb −23.44 s, Flow −61.5 s).
- Output is all static (`public/`, not in git): `index.html` (grid, `src/app.js` reads `data/photos.json`), `about.html`,
  `p/<id>.html` (one per photo), `d/<date>.html` (one per day, plain links for crawlers) and `sitemap.xml`.
- `src/internet-archive.png` is the logo from Documentation-Explorer-Best-Practices/logos.

## Studio

```
ssh studioj
cd /opt/services/moonkam && git pull
~/moonkam-src/venv/bin/python tools/build.py --src ~/moonkam-src/unzipped --moon ~/moonkam-src/lroc_color_poles_2k.tif
```

Source zips and the unzipped BMPs live in `~/moonkam-src` on the studio.

## Who built it

Made by Claude (Anthropic's AI model, in Claude Code) at the direction of Mark Graham, Internet Archive, December 2026.
Source data: the catalogue, footprints and photos of release v1.0 of swapniltamse/moonkam-archive, downloaded 2 December 2026
and saved in the Wayback Machine on 3 December 2026 (UTC). The site links to those Wayback copies, not to GitHub.

## Tile

`tools/make_cover.py <out.jpg>` makes the 1200 × 630 Wayback Labs tile cover from the built thumbnails.
The tile itself (`tiles/moonkam.menu`, `covers/moonkam-cover.jpg`) lives in internetarchivecanada/waybacklabs.

## Rights

Pictures: NASA / Caltech-JPL / MIT / Sally Ride Science, public domain. Catalogue and footprints: CC BY 4.0, Swapnil Tamse.
Code in this repo: MIT. Not affiliated with or endorsed by NASA.
