# TraceProof Web UI (`src/traceproof/web/`)

This directory is the **single source of truth** for the static TraceProof Atlas frontend (`ADR-011`: "highlighter on paper" — the yellow marker is reserved for sentences checked against their source).

## Structure

- `index.html` — semantic HTML shell (zero inline `<style>`, zero `style=`, zero `on*=`, strictly loads `i18n.js` and `atlas.js` from `'self'`).
- `atlas.css` — stylesheet (cool paper, dark top bar, colorblind-safe direction encoding, isolated `.hero-backdrop`, slide-over `<dialog>` drawer / mobile bottom sheet). Full-bleed sections use `box-shadow` + `clip-path`, never `100vw`, which includes the scrollbar and causes sideways scrolling.
- `i18n.js` — bilingual (`EN | PL`) dictionary (`window.TRACEPROOF_I18N`). Plain language first; keys must match in both languages. Audit scorecard keys from frozen `site/data/*` are mapped to public labels here.
- `atlas.js` — zero-dependency UI controller: hero map, substance finder and profile, matrix, drawer grouped by study, comparisons, gaps, findings, `#view/<tab>` / `#substance/<id>` / `#edge/<id>` routing. The SVG namespace is read from an empty `<svg>` in `index.html`, because URLs are not allowed in JS.
- `site-config.json` — configurable external links (`repo_url`, `contact_email` — a role mailbox on the project's own domain, private inboxes are rejected — `maintainer` — the signature in "Who is behind this", set only at packaging so no name lives in this repository — `sponsors_url`, and 4 profile slots: `github`, `x`, `linkedin`, `bluesky`), strictly host-validated in both Python (`release.py`) and JS (`atlas.js`).
- `icons/*.svg` — minimal static SVG icons (logo, evidence ladder icons, 4 profile icons), validated against a strict element/attribute allowlist.
- `fonts/*.woff2` — self-hosted Newsreader and Inter subsets (`latin`, `latin-ext`) with their `OFL-*.txt` licences. Update them only together with the SHA-256 pins in `render.py`.
- `_headers` — locked Cloudflare Pages security headers and Content Security Policy.

## How to Edit & Sync UI Without Touching Frozen Data

Edit files in `src/traceproof/web/`, then synchronize them to `site/` without modifying a single byte of `site/data/*`:

```bash
PYTHONPATH=src python -m traceproof render-site --ui-only
```

Verify AppSec, CSP, UI sync, unit tests, and E2E browser tests:

```bash
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v
PYTHONPATH=src python -m traceproof check-hygiene
python tests_e2e/test_atlas_e2e.py
```

## Non-Negotiable Invariants

1. **Strict CSP (`site/_headers`):** `default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'`.
   - Zero `'unsafe-inline'`, zero inline `<style>` / `style=` / `on*=`, zero external CDNs. Fonts are self-hosted (`fonts/`, `font-src 'self'`, `ADR-012`).
   - Zero dangerous DOM sinks (`innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval`, `Function`, `setHTMLUnsafe`, `createContextualFragment`, `DOMParser`, `srcdoc`).
   - Zero cookies, `localStorage`, or `sessionStorage`.
2. **Scientific anti-"safe" invariant:** the sentence "No observed effect does not mean safe" must remain visible across all Atlas views (the code form `no_observed_effect != safe` lives in Method), and `no_observed_effect` is **never** rendered in green (neutral slate only).
3. **Hero decorative motif isolation:** All hero background ornamentation lives exclusively in `<div class="hero-backdrop" aria-hidden="true"></div>` and the `.hero-backdrop` CSS block so it can be removed in seconds with zero layout shift.
4. **Frozen data protection & final release:** `site/data/*` is never modified by `--ui-only` (and full `render-site` refuses to overwrite existing data unless `--overwrite-data` is passed). Always deploy production builds generated via `package-release --final --repo-url ... --site-url ...` so `site-config.json` and links point to verified public URLs.
