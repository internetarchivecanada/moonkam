# Security and accessibility checks

**Status: passing.** All three checks passed on 2026-12-02 at commit `d3e9d922e3`. Nothing is open. Advisory items below are optional.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/moonkam |
| Commit | `d3e9d922e3` on `main` |
| Date | 2026-12-02 |
| Pages checked | `public/`, `public/about.html`, `public/map.html`, `public/s/`, `public/s/a3-0XR20XUY00000.html`, `public/p/a1-2012092-110154080.html`, `public/d/2012-03-15.html`, `public/d/`, `public/?group=1` |
| Served from | repository root, served locally |
| Live site (headers) | https://wayback-labs.sf.archive.org/moonkam/ |
| Standard | WCAG 2.2 Level AA |
| Security references | OWASP Top 10:2025 and ASVS 5.0.0 |
| Tools | axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium |
| Reviewed by | Claude (claude-opus-5-5) via the explorer-checks skill |
| Skill version | 2026.11.30.1 |

## Summary

| Check | Result | Must fix | Needs review | Advisory |
|---|---|---:|---:|---:|
| Code validity | Pass | 0 | 0 | 0 |
| Code security | Pass | 0 | 0 | 1 |
| Accessibility (WCAG 2.2 AA) | Pass | 0 | 0 | 0 |

## Standards met

Checked December 2, 2026 at commit `d3e9d922e3`, on the pages listed above:

- **WCAG 2.2 Level AA**: every Level A and AA success criterion, by automated tests and a manual review of each criterion (checklists under each check below).
- **WCAG 2.1 Level AA** and **WCAG 2.0 Level AA**, which WCAG 2.2 includes. 4.1.1 Parsing, dropped from 2.2 but still in 2.0 and 2.1, is covered by the code validity check (no HTML parse errors, no duplicate ids).
- These are the web content requirements of **Section 508** (US federal; WCAG 2.0 AA) and **EN 301 549** clause 9 (WCAG 2.1 AA).
- Security was checked against the OWASP Top 10:2025 risks and ASVS 5.0.0 chapters that apply to an explorer; each finding and checklist item names its category. That is not an ASVS verification at any level.

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

No open items.

<details><summary>Manual checklist (9 pass, 0 fail, 12 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | gitleaks/scanner found nothing; the repo holds only build code, CSS/JS and two CSV data files. No config with keys. |
| Untrusted data is escaped | pass | Client side: textContent / DOM properties only. Build: every CSV-derived string on photo pages goes through esc() (html.escape, quote=True), including the camera value (fixed in 8484c07). |
| URLs from data are safe | pass | No URL comes from data. External links are constants (REPO, RELEASE) in build.py; internal hrefs are built from the photo id. |
| Harvested data is validated | pass | check_row() in tools/build.py (8484c07) checks spacecraft, camera, capture time, request code, group, footprint status, orbit, image number and the resulting id against fixed patterns and stops the build naming the row. Tested with a camera value containing <script>: build stopped. |
| Third-party code is pinned | n/a | No CDN or third-party scripts; app.js and style.css are served from the explorer. |
| No mixed content | pass | All resources same-origin over HTTPS; external links are https. |
| Dependencies are pinned and maintained | pass | requirements.txt pins pillow==13.0.0 (8484c07); Python 3.14 is supported. |
| Dependencies have no known vulnerabilities | pass | pip-audit ran on requirements.txt (pillow==13.0.0) with no findings; no front-end libraries. |
| Third parties a visitor's browser contacts | pass | None from the explorer's own code. The studio's Caddy may inject its analytics tag, which is the host's, not the repo's. |
| What Pages publishes | n/a | Not served by GitHub Pages; served from the studio. public/ is gitignored. |
| Server input is validated | n/a | Static files only; no server code. |
| Response headers reflect no CR or LF | n/a | Static files only. |
| Configuration is safe to serve | n/a | Static files served by the studio's shared Caddy; no app config. |
| Errors are handled and do not leak | pass | If photos.json fails to load, app.js shows a plain message; no server errors. |
| Commands built from data | n/a | No subprocess calls. |
| Who can write | n/a | Read-only site; no contributions. |
| Fetches of submitted URLs | n/a | No submitted URLs. |
| Scope of writes | n/a | No uploads. |
| Limits | n/a | No queue anyone can feed. |
| Model output is untrusted | n/a | No AI components. |
| Models are pinned | n/a | No AI components. |

</details>

<details><summary>Cleared on review (5)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-fab14f` | String rendered as markup or code (innerHTML) | `public/assets/app.js:49` | The only innerHTML assignment is grid.innerHTML = "" (app.js:49), a literal empty string used to clear the grid. All data from photos.json is written with textContent (caption, app.js:72-73) or DOM properties (img.alt, img.src, a.href built from the photo id). |
| `S-d22705` | String rendered as markup or code (innerHTML) | `public/assets/map.js:92` | map.js:92 assigns the literal empty string to clear the results panel. Everything added after it is built with createElement, textContent (heading, captions) and DOM properties (a.href from the photo id, img.src, img.alt). |
| `S-d10643` | String rendered as markup or code (innerHTML) | `src/app.js:49` | Same file as S-fab14f (src/app.js is the source copied to public/assets/app.js by tools/build.py). The only innerHTML assignment is the literal empty string. |
| `S-ceefb6` | String rendered as markup or code (innerHTML) | `src/map.js:92` | map.js:92 assigns the literal empty string to clear the results panel. Everything added after it is built with createElement, textContent (heading, captions) and DOM properties (a.href from the photo id, img.src, img.alt). |
| `S-9a906c` | Possible SQL injection vector through string-based query construction. | `tools/build.py:679` | False positive: bandit B608 matched the words 'from'/'where' inside the About page's HTML f-string (build.py about_page). The build has no database or SQL. |

</details>

## Accessibility (WCAG 2.2 AA)

No open items.

<details><summary>Manual checklist (39 pass, 0 fail, 13 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Every thumbnail and full image has alt text built from spacecraft, camera, time, nearest feature and whether horizon or space is visible (not file names). Maps are role=img with aria-label giving the coordinates. The decorative moon dot is aria-hidden. The Internet Archive logo has alt="Internet Arc |
| 1.3.1 Info and relationships | pass | One h1 per page, h2s on About and photo pages; grid is an ol; facts table uses th scope=row; filters are a form with role=search and each control wrapped in its label. |
| 1.3.2 Meaningful sequence | pass | DOM order matches visual order; the photo page's two-column grid stacks facts then map. |
| 1.4.1 Use of color | pass | No information carried by colour alone; links are underlined. |
| 1.4.11 Non-text contrast | pass | Fixed in 7d465c6: control borders #8a8984 = 3.50:1 on the #fff panel (light), #6e707b = 3.60:1 on #17181e (dark). Focus ring #0b5fff / #8ab4ff. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | At 200% zoom the filters wrap and the grid drops to fewer columns; nothing clipped. |
| 1.4.10 Reflow | pass | Index, About and photo pages fit 320 px in the re-run (About fixed by overflow-wrap: anywhere, 7d465c6). |
| 1.4.3 Contrast (minimum) | pass | axe finds no contrast failure after 7d465c6: amber buttons now #8a5a00 behind white, 5.93:1. Muted text measured 6.70:1 light, 8.04:1 dark; links 5.43:1 light, 10.7:1 dark. |
| 2.4.4 Link purpose | pass | Grid links contain the image alt plus caption; pager links say Earlier, Later and 'Picture n of N that day'. |
| 2.4.6 Headings and labels | pass | Filter labels name what they filter (Day, Spacecraft, Camera, In the picture, Near a crater or feature, Catalogue, Order). |
| 3.1.1 Language of page | pass | lang=en on every page. |
| 2.1.1 Keyboard | pass | All filters are native select/input/button; grid items are links; Show more is a button. Map: the canvas is focusable; arrow keys pan, + and − zoom, Enter lists the photos at the centre (crosshair shows the centre). Flipbook: buttons, a range input and ← → keys. Photo pages: ← → step through results |
| 2.1.2 No keyboard trap | pass | No widgets that hold focus. |
| 2.4.1 Bypass blocks | pass | Skip link to #main, visible on focus; header nav and main landmarks. |
| 2.4.3 Focus order | pass | Tab order follows reading order; Show more moves focus to the first newly added photo. |
| 2.4.7 Focus visible | pass | 3 px blue outline on links, selects, inputs and buttons, seen in the browser. |
| 2.4.11 Focus not obscured | pass | No sticky header or footer. |
| 2.5.8 Target size | pass | Smallest controls are the selects (~36 px tall) and header links with spacing over 24 px. |
| 1.4.13 Content on hover or focus | n/a | No tooltips or popups. |
| 2.2.2 Pause, stop, hide | pass | The sequence flipbook starts paused, plays only after Play, and has a Pause button; the frame counter stops announcing while playing. |
| 3.2.2 On input | pass | Changing a filter re-filters the grid in place; focus stays on the control. |
| 3.3.2 Labels or instructions | pass | Every control has a visible label; the feature box also has a placeholder example. |
| 4.1.2 Name, role, value | pass | Only native controls; no custom widgets. |
| 4.1.3 Status messages | pass | Result count #count has aria-live=polite and updates on every filter change. Map: photo count and the results panel are aria-live=polite; flipbook frame counter is aria-live=polite when paused. |
| 1.2.2 Captions | n/a | No audio or video on the site. |
| 1.2.3 / 1.2.5 Audio description | n/a | No video. |
| 1.2.4 Captions (live) | n/a | No live media. |
| 1.4.2 Audio control | n/a | No audio. |
| 1.3.3 Sensory characteristics | pass | The map note refers to 'the outline' and 'the dot', which the aria-label also states in words (coordinates). |
| 1.3.4 Orientation | pass | No orientation lock. |
| 1.3.5 Identify input purpose | n/a | No fields for the visitor's own details. |
| 1.4.5 Images of text | pass | All text is text. |
| 2.1.4 Character key shortcuts | n/a | No keyboard shortcuts. |
| 2.2.1 Timing adjustable | n/a | No time limits. |
| 2.3.1 Three flashes or below threshold | pass | Nothing flashes. |
| 2.4.2 Page titled | pass | Index, About and each photo page have distinct titles (photo pages name spacecraft, camera and time). |
| 2.4.5 Multiple ways | pass | Photo pages are reached from the filterable grid, from the day pages (d/), by stepping Earlier/Later, and through sitemap.xml. Plus the map and the sequence pages. |
| 2.5.1 Pointer gestures | pass | Pinch-to-zoom on the map has single-tap alternatives (+ and − buttons); swipe on photo pages has Earlier/Later links. |
| 2.5.2 Pointer cancellation | pass | Native links and buttons act on release. |
| 2.5.3 Label in name | pass | Accessible names are the visible labels. |
| 2.5.4 Motion actuation | n/a | No motion input. |
| 2.5.7 Dragging movements | pass | Map panning by drag has keyboard and button alternatives (zoom buttons, Enter on a spot via click); the flipbook slider has Previous/Next frame buttons. |
| 3.1.2 Language of parts | pass | Feature names are proper nouns; no passages in other languages. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | Same header (logo, Photos, Days, About) on every page. Header nav is now Photos, Map, Sequences, Days, About on every page, with aria-current on the page in view. |
| 3.2.4 Consistent identification | pass | Same names for the same things across pages. |
| 3.2.6 Consistent help | pass | About link in the same header place on every page. |
| 3.3.1 Error identification | pass | A filter with no matches shows '0 photos' in text; a failed data load shows a text message. |
| 3.3.3 Error suggestion | n/a | No input errors with a known correction. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only. |
| 3.3.7 Redundant entry | n/a | No multi-step process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (6)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-04bec7` | Elements must meet minimum color contrast ratio thresholds | `/public/map.html color-contrast` | The zoom buttons sit over the canvas map, so axe could not resolve the background. Their background is rgba(14,15,19,.85); over the brightest map pixels (#fff) that is about #323232, so white text is about 12.6:1 at worst. |
| `A-1fb723` | Elements must have their visible text as part of their accessible name | `/public/map.html label-content-name-mismatch` | The buttons' visible text is a symbol (+, −, ◀, ▶). WCAG 2.5.3 Understanding: symbolic characters are not treated as text labels, so the accessible names 'Zoom in', 'Zoom out', 'Previous frame', 'Next frame' meet Label in Name. 'Reset' has no aria-label, so its name is its visible text. |
| `A-8c7f6c` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/public/map.html color-contrast (dark mode)` | The zoom buttons sit over the canvas map, so axe could not resolve the background. Their background is rgba(14,15,19,.85); over the brightest map pixels (#fff) that is about #323232, so white text is about 12.6:1 at worst. |
| `A-d46ab1` | Elements must have their visible text as part of their accessible name | `/public/s/a3-0XR20XUY00000.html label-content-name-mismatch` | The buttons' visible text is a symbol (+, −, ◀, ▶). WCAG 2.5.3 Understanding: symbolic characters are not treated as text labels, so the accessible names 'Zoom in', 'Zoom out', 'Previous frame', 'Next frame' meet Label in Name. 'Reset' has no aria-label, so its name is its visible text. |
| `A-bd24b1` | Elements must meet minimum color contrast ratio thresholds | `/public/p/a1-2012092-110154080.html color-contrast` | axe could not see the background because the SVG maps overlap the right column. Measured in light mode: .small text #55565c on #f6f5f1 = 6.70:1; the 'Original file' cell is #1d1d1f on #f6f5f1 (about 15.6:1) with its link #8a5a00 at 5.43:1. |
| `A-1e9686` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/public/p/a1-2012092-110154080.html color-contrast (dark mode)` | Same elements in dark mode: .small #a9a8a2 on #0e0f13 = 8.04:1; cell text #ecebe6 on #0e0f13 (about 16:1); link #f2b84b = 10.7:1. |

</details>

## Fixed since the last run

- `A-8b3f8f` Elements must meet minimum color contrast ratio thresholds
- `A-bf3078` Filter boxes and the Clear button have borders too faint to see (1.44:1)
- `A-c79917` Page scrolls sideways at 320 px wide
- `A-fd12e1` Elements must meet minimum color contrast ratio thresholds
- `S-26c204` Build does not check catalogue fields before writing them into pages
- `S-4ef1cb` Build dependency (Pillow) is not pinned

## Advisory (1)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `S-6b42ed` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/moonkam/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |

<!-- explorer-checks:state {"passing": true, "date": "2026-12-02", "commit": "d3e9d922e39d8aab02e222d2ec9413aa6460fd16", "open": [], "titles": {}} -->
