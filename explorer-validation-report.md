# Explorer validation report: MoonKAM Photo Explorer

| | |
|---|---|
| Explorer | MoonKAM Photo Explorer |
| Live | https://wayback-labs.sf.archive.org/moonkam/ |
| Repository | https://github.com/internetarchivecanada/moonkam, commit `286385f` (first run at `ebc7254f02`) |
| Date | 2026-12-02 |
| Checker | explorer-checks 2026.11.30.1 (axe-core 4.14.1, html5lib, ruff, bandit, pip-audit, headless Chromium) |
| Pages checked | `public/` (index), `public/?group=1`, `public/d/`, `public/d/2012-03-15.html`, `public/about.html`, `public/p/a1-2012092-110154080.html` (built site copied from the studio) |

## Summary

| Category | Must fix | Issues filed |
|---|---:|---|
| Accessibility | 0 (4 found, all fixed in 7d465c6) | none |
| Security | 0 (2 found, both fixed in 8484c07) | none |
| Code validity | 0 | none |
| Best practices: missing element | not checked (`/explorer-design-checker` not run); the "Last updated" advisory was fixed in 800f7e2 | none |

Status after fixes: **all three checks pass** (re-run 2026-12-02 at 286385f, with the footer accessibility statement and the Wayback Labs tile elements).

## Findings

| What | Category | Where | Status |
|---|---|---|---|
| "Show more" button text is 4.33:1 against its amber background (needs 4.5:1) | Accessibility, WCAG 1.4.3 | `src/style.css` `--accent-bg` | fixed |
| "Download JPEG" button, same colour problem | Accessibility, WCAG 1.4.3 | `src/style.css` `--accent-bg` | fixed |
| About page is 24 px wider than a 320 px screen (long link text does not wrap) | Accessibility, WCAG 1.4.10 | `src/style.css`; about page from `tools/build.py` | fixed |
| Filter box and Clear button borders 1.44:1 (needs 3:1) | Accessibility, WCAG 1.4.11 | `src/style.css` `.filters select/input`, `.btn.ghost` | fixed |
| Build writes catalogue fields into pages without checking them; camera value not escaped | Security, OWASP A08:2025 · ASVS V2 | `tools/build.py` `load()`, `photo_page()` | fixed |
| Pillow version not recorded (no requirements.txt) | Security, OWASP A03:2025 · ASVS V15 | repository root | fixed |
| No "Last updated" date in the footer | Best practices: missing element (advisory) | `tools/build.py` `foot()` | fixed |

Code validity advisories: the four ruff style notes in `tools/build.py` were also cleared (8484c07).
Security advisory: no Content-Security-Policy header on the live site.

## Looked at, not failing

- **Code validity:** all generated HTML parses, photos.json loads, local links resolve, no JavaScript errors or failed requests on the four pages.
- **Security:** the one `innerHTML` use clears the grid with an empty string; all photo data reaches the page through `textContent` or DOM properties. No secrets, no third-party scripts, nothing over `http:`, no server code.
- **Accessibility:** alt text describes each photo (spacecraft, camera, time, nearby feature); maps have text labels with coordinates; the result count is announced (`aria-live`); skip link, landmarks and a visible focus ring work from the keyboard; the index and photo pages fit 320 px. The small grey note under the map was measured at 6.70:1 (light) and 8.04:1 (dark).

## Not decided, for the owners

- A Content-Security-Policy header or `<meta>` would need to allow whatever the studio's Caddy injects (the analytics tag), so it is a studio-level decision.

## Could not check

- The studio host itself (ports, TLS on Caddy, service account): outside this checker.
- Only four of the 5,790 photo pages were checked; they all come from one template.
