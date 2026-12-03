# Security and accessibility checks

**Status: not passing.** 2 of 3 checks have open items. Each one below has a recommended fix. Make the fixes, then re-run the explorer-checks skill. This file is replaced on every run.

| | |
|---|---|
| Explorer | https://github.com/internetarchivecanada/moonkam |
| Commit | `ebc7254f02` on `explorer-checks` |
| Date | 2026-12-02 |
| Pages checked | `public/`, `public/about.html`, `public/p/a1-2012092-110154080.html`, `public/?group=1` |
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
| Code validity | Pass | 0 | 0 | 5 |
| Code security | **Not passing** | 2 | 0 | 1 |
| Accessibility (WCAG 2.2 AA) | **Not passing** | 4 | 0 | 0 |

## What a pass means

Each check combines automated tools with a review of the code and pages against a written checklist. A pass means neither found anything open on the date and commit above. The standards are met as far as those checks can establish: it is a self-assessment, not third-party certification. Automated testing finds a minority of accessibility barriers. Testing with people who use assistive technology is still worth doing, and a change to the explorer needs a re-run.

## Code validity

No open items.

## Code security

### `S-4ef1cb` Build dependency (Pillow) is not pinned

- **Must fix** · found by review · OWASP A03:2025 · ASVS V15
- **Where:** `repository root (no requirements.txt)`

```text
tools/build.py imports PIL; the studio venv has Pillow 13.0.0 installed by hand, but no file records the version, so pip-audit had nothing to check.
```

**Recommended fix:** Add requirements.txt with pillow==13.0.0 and say in README to install from it.

### `S-26c204` Build does not check catalogue fields before writing them into pages

- **Must fix** · found by review · OWASP A08:2025 · ASVS V2
- **Where:** `tools/build.py:57-90 (load) and :236 (cam_line)`

```text
The camera value from the upstream CSV becomes part of the photo id (used in file names and hrefs) and is written unescaped into the Camera row of each photo page (cam_line when not Flow). Nothing checks that ids, cameras, times or request codes match their expected pattern.
```

**Recommended fix:** In load(), check each row: spacecraft in CRAFT, camera in {'', 'CAM1'..'CAM4'}, captured_utc matches the existing regex, request_code matches ^[0-9A-Z]{13}$, and the final id matches ^[ab][1-4]?-\d{7}-\d{9}$; stop the build with a message naming the bad row. Pass cam_line through esc() as well.

<details><summary>Manual checklist (6 pass, 3 fail, 12 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| No secrets | pass | gitleaks/scanner found nothing; the repo holds only build code, CSS/JS and two CSV data files. No config with keys. |
| Untrusted data is escaped | fail | Client side clear (textContent / properties only). Server-side build escapes most CSV text with esc() but not the camera value in cam_line; see review finding on harvested data. |
| URLs from data are safe | pass | No URL comes from data. External links are constants (REPO, RELEASE) in build.py; internal hrefs are built from the photo id. |
| Harvested data is validated | fail | No field checks in load(); see review finding. |
| Third-party code is pinned | n/a | No CDN or third-party scripts; app.js and style.css are served from the explorer. |
| No mixed content | pass | All resources same-origin over HTTPS; external links are https. |
| Dependencies are pinned and maintained | fail | Pillow unpinned (no requirements.txt); see review finding. Python 3.14 on the studio is supported. |
| Dependencies have no known vulnerabilities | pass | No front-end libraries. Pillow 13.0.0 (studio) has no advisory listed at github.com/advisories as of 2026-12-02; pip-audit could not run without a requirements file, which the pinning fix adds. |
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

<details><summary>Cleared on review (2)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `S-fab14f` | String rendered as markup or code (innerHTML) | `public/assets/app.js:49` | The only innerHTML assignment is grid.innerHTML = "" (app.js:49), a literal empty string used to clear the grid. All data from photos.json is written with textContent (caption, app.js:72-73) or DOM properties (img.alt, img.src, a.href built from the photo id). |
| `S-d10643` | String rendered as markup or code (innerHTML) | `src/app.js:49` | Same file as S-fab14f (src/app.js is the source copied to public/assets/app.js by tools/build.py). The only innerHTML assignment is the literal empty string. |

</details>

## Accessibility (WCAG 2.2 AA)

### `A-8b3f8f` Elements must meet minimum color contrast ratio thresholds

- **Must fix** · found by axe-core 4.14.1 · WCAG 1.4.3
- **Where:** `/public/ color-contrast`

```text
1 element(s): #more
Fix any of the following:
  Element has insufficient color contrast of 4.32 (foreground color: #ffffff, background color: #a86d00, font size: 12.0pt (16px), font weight: normal). Expected contrast ratio of 4.5:1
```

**Recommended fix:** Ensure the contrast between foreground and background colors meets WCAG 2 AA minimum contrast ratio thresholds See https://dequeuniversity.com/rules/axe/4.14/color-contrast?application=axeAPI

### `A-c79917` Page scrolls sideways at 320 px wide

- **Must fix** · found by explorer-checks · WCAG 1.4.10
- **Where:** `/public/about.html`

```text
24px wider than the viewport
```

**Recommended fix:** Let content wrap at narrow widths: max-width:100% on media and tables in a scrolling container, no fixed widths over 320px. Data tables may scroll inside their own container.

### `A-fd12e1` Elements must meet minimum color contrast ratio thresholds

- **Must fix** · found by axe-core 4.14.1 · WCAG 1.4.3
- **Where:** `/public/p/a1-2012092-110154080.html color-contrast`

```text
1 element(s): .btn
Fix any of the following:
  Element has insufficient color contrast of 4.32 (foreground color: #ffffff, background color: #a86d00, font size: 12.0pt (16px), font weight: normal). Expected contrast ratio of 4.5:1
```

**Recommended fix:** Ensure the contrast between foreground and background colors meets WCAG 2 AA minimum contrast ratio thresholds See https://dequeuniversity.com/rules/axe/4.14/color-contrast?application=axeAPI

### `A-bf3078` Filter boxes and the Clear button have borders too faint to see (1.44:1)

- **Must fix** · found by review · WCAG 1.4.11
- **Where:** `src/style.css (.filters select, .filters input, .btn.ghost use --line)`

```text
Measured in the browser: select border rgb(217,215,207) on the filter panel #ffffff = 1.44:1; the control fill differs from the panel by 1.09:1. WCAG 1.4.11 needs 3:1 for the boundary that identifies a control.
```

**Recommended fix:** Add a --control-border token (#8a8984 light, 3.50:1 on #fff and 3.21:1 on #f6f5f1; #6e707b dark, 3.60:1 on #17181e) and use it for .filters select, .filters input and .btn.ghost borders in src/style.css. Also set ::placeholder colour to var(--muted).

<details><summary>Manual checklist (33 pass, 3 fail, 16 n/a)</summary>

| Item | Result | Note |
|---|---|---|
| 1.1.1 Non-text content | pass | Every thumbnail and full image has alt text built from spacecraft, camera, time, nearest feature and whether horizon or space is visible (not file names). Maps are role=img with aria-label giving the coordinates. The decorative moon dot is aria-hidden. |
| 1.3.1 Info and relationships | pass | One h1 per page, h2s on About and photo pages; grid is an ol; facts table uses th scope=row; filters are a form with role=search and each control wrapped in its label. |
| 1.3.2 Meaningful sequence | pass | DOM order matches visual order; the photo page's two-column grid stacks facts then map. |
| 1.4.1 Use of color | pass | No information carried by colour alone; links are underlined. |
| 1.4.11 Non-text contrast | fail | Filter control borders 1.44:1; see review finding. Focus ring #0b5fff passes. |
| 1.4.4 Resize text / 1.4.12 Text spacing | pass | At 200% zoom the filters wrap and the grid drops to fewer columns; nothing clipped. |
| 1.4.10 Reflow | fail | Index and photo page fit 320 px; About page 24 px too wide (A-c79917). |
| 1.4.3 Contrast (minimum) | fail | Amber buttons (Show more, Download JPEG) 4.33:1, under 4.5 (A-8b3f8f, A-fd12e1). Muted text measured 6.70:1 light, 8.04:1 dark; links 5.43:1 light, 10.7:1 dark. |
| 2.4.4 Link purpose | pass | Grid links contain the image alt plus caption; pager links say Earlier, Later and 'Picture n of N that day'. |
| 2.4.6 Headings and labels | pass | Filter labels name what they filter (Day, Spacecraft, Camera, In the picture, Near a crater or feature, Catalogue, Order). |
| 3.1.1 Language of page | pass | lang=en on every page. |
| 2.1.1 Keyboard | pass | All filters are native select/input/button; grid items are links; Show more is a button. |
| 2.1.2 No keyboard trap | pass | No widgets that hold focus. |
| 2.4.1 Bypass blocks | pass | Skip link to #main, visible on focus; header nav and main landmarks. |
| 2.4.3 Focus order | pass | Tab order follows reading order; Show more moves focus to the first newly added photo. |
| 2.4.7 Focus visible | pass | 3 px blue outline on links, selects, inputs and buttons, seen in the browser. |
| 2.4.11 Focus not obscured | pass | No sticky header or footer. |
| 2.5.8 Target size | pass | Smallest controls are the selects (~36 px tall) and header links with spacing over 24 px. |
| 1.4.13 Content on hover or focus | n/a | No tooltips or popups. |
| 2.2.2 Pause, stop, hide | n/a | Nothing moves or auto-updates. |
| 3.2.2 On input | pass | Changing a filter re-filters the grid in place; focus stays on the control. |
| 3.3.2 Labels or instructions | pass | Every control has a visible label; the feature box also has a placeholder example. |
| 4.1.2 Name, role, value | pass | Only native controls; no custom widgets. |
| 4.1.3 Status messages | pass | Result count #count has aria-live=polite and updates on every filter change. |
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
| 2.4.5 Multiple ways | pass | Photo pages reachable from the filtered grid and by stepping Earlier/Later. |
| 2.5.1 Pointer gestures | n/a | No gestures. |
| 2.5.2 Pointer cancellation | pass | Native links and buttons act on release. |
| 2.5.3 Label in name | pass | Accessible names are the visible labels. |
| 2.5.4 Motion actuation | n/a | No motion input. |
| 2.5.7 Dragging movements | n/a | No dragging. |
| 3.1.2 Language of parts | pass | Feature names are proper nouns; no passages in other languages. |
| 3.2.1 On focus | pass | Focus changes nothing. |
| 3.2.3 Consistent navigation | pass | Same header nav (Photos, About) on every page. |
| 3.2.4 Consistent identification | pass | Same names for the same things across pages. |
| 3.2.6 Consistent help | pass | About link in the same header place on every page. |
| 3.3.1 Error identification | pass | A filter with no matches shows '0 photos' in text; a failed data load shows a text message. |
| 3.3.3 Error suggestion | n/a | No input errors with a known correction. |
| 3.3.4 Error prevention (legal, financial, data) | n/a | Read-only. |
| 3.3.7 Redundant entry | n/a | No multi-step process. |
| 3.3.8 Accessible authentication (minimum) | n/a | No sign-in. |

</details>

<details><summary>Cleared on review (2)</summary>

| Id | Item | Where | Why cleared |
|---|---|---|---|
| `A-bd24b1` | Elements must meet minimum color contrast ratio thresholds | `/public/p/a1-2012092-110154080.html color-contrast` | axe could not see the background because the .small paragraph sits under the SVG map. Measured: text #55565c on page #f6f5f1 is 6.70:1 in light mode. |
| `A-1e9686` | Elements must meet minimum color contrast ratio thresholds (dark mode) | `/public/p/a1-2012092-110154080.html color-contrast (dark mode)` | Same element in dark mode. Measured: #a9a8a2 on #0e0f13 is 8.04:1. |

</details>

## Fixed since the last run

- `A-df1fb0` Long link text on the About page does not wrap at 320 px

## Advisory (6)

Optional. These items never block a pass.

| Id | Check | Item | Where | Reference | Suggestion |
|---|---|---|---|---|---|
| `V-c5de8e` | validity | No "Last updated" date and time in the footer's HTML | `public/index.html` |  | Write the line into the footer at build time, not by script, so it shows even if JavaScript fails: <p>Last updated <time datetime="2026-11-14T11:51-05:00">November 14, 2026, 11:51 AM EST</time></p>. Explorers are rebuilt as data arrives, so readers need to know how fresh the counts are. A best pract |
| `V-d75d1d` | validity | Multiple imports on one line | `tools/build.py:17` |  | Split imports |
| `V-0f85b0` | validity | `os` imported but unused | `tools/build.py:17` |  | Remove unused import: `os` |
| `V-bb3307` | validity | Multiple statements on one line (semicolon) | `tools/build.py:116` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `V-4629d7` | validity | Ambiguous variable name: `l` | `tools/build.py:219` |  | See https://docs.astral.sh/ruff/rules/ for this rule. |
| `S-6b42ed` | security | No content-security-policy header | `https://wayback-labs.sf.archive.org/moonkam/` | A02:2025 · ASVS V3 | Set it; it limits the damage of any XSS that gets through; a <meta http-equiv> CSP works on static hosts. |

<!-- explorer-checks:state {"passing": false, "date": "2026-12-02", "commit": "ebc7254f0235d13db9fd98060529d19f4cfd6c4e", "open": ["A-8b3f8f", "A-bf3078", "A-c79917", "A-fd12e1", "S-26c204", "S-4ef1cb"], "titles": {"A-c79917": "Page scrolls sideways at 320 px wide", "A-fd12e1": "Elements must meet minimum color contrast ratio thresholds", "A-8b3f8f": "Elements must meet minimum color contrast ratio thresholds", "A-bf3078": "Filter boxes and the Clear button have borders too faint to see (1.44:1)", "S-26c204": "Build does not check catalogue fields before writing them into pages", "S-4ef1cb": "Build dependency (Pillow) is not pinned"}} -->
