**Language:** **English** | [Polski](SECURITY.pl.md)

# Security Policy

## Supported Versions

| Version | Status | Notes |
|---|---|---|
| `0.2.0-preview` (`Public Preview v0.2`) | Supported | Active public Atlas (`site/`), frozen `Validator v2.0.0`, CI hygiene checks |
| `v0.1-preview-frozen` (Git tag) | Archival only | Frozen historical snapshot; no backports |

## Architecture & Attack Surface

TraceProof is designed with a minimal attack surface:
- **100% static frontend (`site/`):** Served under a locked Content Security Policy (`default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'`) plus `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, `Cross-Origin-Opener-Policy: same-origin`, and HSTS (`site/_headers`).
- **Zero dangerous sinks or third-party assets:** Zero `'unsafe-inline'`, zero `innerHTML`/`outerHTML`/`insertAdjacentHTML`/`eval`, zero cookies, zero analytics or tracking scripts, zero external CDNs or web fonts. URL query (`?lang=`) and hash routing (`#substance/<id>`, `#edge/<id>`) use strict allowlists.
- **Zero backend & no user data collected by the project:** There are no user accounts, login flows, server-side sessions, or user databases. The Atlas displays only bibliographic author names required for CC-BY/CC0 attribution of publicly licensed Europe PMC scientific articles; hosting providers (Cloudflare Pages, GitHub) may process technical access data such as IP addresses under their own privacy policies.
- **No dynamic code execution by design & zero third-party Python dependencies:** The entire core package (`src/traceproof/`) runs on Python 3.10+ standard library only (zero `pip install` packages). Source XML/text is processed strictly as untrusted data with prompt-injection boundaries (`<PASSAGE_DATA>`), control/bidirectional Unicode stripping, ReDoS-hardened regexes, HTTPS scheme validation, and CSV spreadsheet formula-injection neutralization.
- **CI supply-chain hardening:** `.github/workflows/ci.yml` uses least-privilege `contents: read` permissions and pins all GitHub Actions to full 40-character commit SHAs (`persist-credentials: false`). The primary `verify` job runs 100% stdlib-only (zero `pip install`) and enforces unit tests, both Gold Set gates, UI sync, and AppSec/CSP/SVG/privacy scanning (`python -m traceproof check-hygiene`). A separate `e2e-ui` job runs browser Playwright checks against exact `site/_headers` using hash-verified pinned dependencies (`pip install --require-hashes`).

## Reporting a Security Vulnerability (AppSec)

If you discover a security issue in the TraceProof static Atlas (`site/`), CSP configuration, URL/DOM sanitization, CSV/JSONL export hardening, XML parser (e.g. ReDoS or XXE), or release/CI scripts:

- **Please report it privately via GitHub Security Advisories:** navigate to the repository's **Security → Advisories → Report a vulnerability** page on GitHub.
- Do **not** open a public issue for unpatched security vulnerabilities.
- Please include:
  - A concise description of the vulnerability and affected file, URL, or CLI command.
  - Step-by-step reproduction instructions (and proof-of-concept payload, if applicable).
  - Observed security impact (e.g., CSP bypass, DOM XSS, formula injection, path traversal, privacy leak).

*(No personal email address is published for maintainer privacy; GitHub Security Advisories provides an authenticated private reporting channel.)*

## Reporting Scientific Errors, Retractions, Attribution, or Legal Notices

- **Scientific extraction/classification errors, retracted articles, or missing errata:** Use the pre-filled **Challenge an Evidence Edge** issue template ([.github/ISSUE_TEMPLATE/challenge-edge.yml](.github/ISSUE_TEMPLATE/challenge-edge.yml)) or click **Report a mistake** on any Atlas card, citing the deterministic 16-hex `edge_id` and `PMCID`. See [CORRECTIONS.md](CORRECTIONS.md) for the audit trail and resolution workflow.
- **License, CC-BY/CC0 attribution, or legal takedown notices:** Public attribution requests may be submitted via `.github/ISSUE_TEMPLATE/challenge-edge.yml` (selecting *License / attribution concern*). If a legal or attribution notice requires private communication, please submit it through **GitHub Security Advisories** in this repository with the affected `PMCID` / `edge_id` and supporting reference.

## Response Expectations

TraceProof is an independent, volunteer *pro bono* open-science project without a commercial SLA. Valid reports are triaged on a best-effort basis:
- Confirmed AppSec / CSP / privacy vulnerabilities are prioritized for remediation before the next public release, with credit given upon request after disclosure.
- Confirmed retracted articles or verified extraction errors are permanently excluded (`retraction_ok = 0` or `AUDIT_REJECTED`) and documented in [CORRECTIONS.md](CORRECTIONS.md).

## Out of Scope

- Automated scanner warnings inherent to static sites (e.g., absence of authentication, CSRF cookies, or server-side rate limiting).
- Scientific disagreements within underlying peer-reviewed Europe PMC articles themselves (which belong in the source journal or via `challenge-edge.yml`, not as security vulnerabilities).
- Unpromoted single-model or `DISPUTED` LLM outputs already excluded from verified consensus.
