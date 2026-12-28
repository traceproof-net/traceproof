**Language:** **English** | [Polski](CONTRIBUTING.pl.md)

# Contributing to TraceProof

Thank you for helping make open-access toxicology evidence verifiable word for word. You can contribute without writing a single line of code — or by improving the UI, documentation, and deterministic verification tooling.

## Ways to Contribute

### 1. Audit a Single Quote (2 minutes)
- Open any card in the TraceProof Atlas and click **Report a mistake**.
- This opens a pre-filled [Challenge an Evidence Edge](.github/ISSUE_TEMPLATE/challenge-edge.yml) issue with the deterministic `edge_id` and `PMCID`.
- Confirmed errors are marked `AUDIT_REJECTED`, removed from the public Atlas, and recorded in [CORRECTIONS.md](CORRECTIONS.md).

### 2. Complete the 25-Edge Reviewer Pack (~30 minutes)
- Designed for toxicologists, study authors, environmental-health researchers, NGOs, and science journalists.
- Review instructions and 25 stratified `VERIFIED_CONSENSUS` records are in [docs/20-pakiet-recenzenta-v0.2.md](docs/20-pakiet-recenzenta-v0.2.md) ([Polski](docs/20-pakiet-recenzenta-v0.2.pl.md)).
- Reviewers may opt in to public credit in the project Acknowledgments.

### 3. Improve the Static Atlas UI (`src/traceproof/web/`)
- Edit files only in [`src/traceproof/web/`](src/traceproof/web/) (never hand-edit `site/` directly — see [src/traceproof/web/README.md](src/traceproof/web/README.md)).
- Synchronize UI changes to `site/` **without modifying frozen `site/data/*`**:
  ```bash
  PYTHONPATH=src python -m traceproof render-site --ui-only
  ```

### 4. Code, Tests & Documentation
- Keep the core package (`src/traceproof/`) **100% Python 3.10+ standard library only** (`dependencies = []` in `pyproject.toml`).
- Do **not** modify frozen `Validator v2.0.0` (`src/traceproof/validator.py`), `vocab/vocab_v1.json`, `benchmarks/gold_set_v01.json`, `benchmarks/gold_set_v02.json`, or `site/data/*` unless working on an explicitly approved `v2.1` milestone.

## Hard Project Invariants

Every pull request must preserve:
1. **Anti-"safe" invariant (`no_observed_effect != safe`):** never label any chemical or polymer as "safe", and never render `no_observed_effect` in green.
2. **Strict Content Security Policy (`site/_headers`):** zero `'unsafe-inline'`, zero inline `<style>`/`style=`/`on*=`, zero external CDNs or fonts, zero dangerous DOM sinks (`innerHTML`, `eval`, `DOMParser`, `srcdoc`, etc.), zero cookies or `localStorage`.
3. **Zero AI-written prose in Atlas records:** every claim anchors to a verbatim `Results` quote from a `CC-BY` / `CC0` Europe PMC study.
4. **Privacy & neutrality:** zero personal paths, emails, secrets, API tokens, or chemical-manufacturer attributions.

## Local Verification Before Opening a PR

```bash
# 1. Core unit, regression, AppSec, and UI sync tests (stdlib-only)
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v

# 2. Deterministic Gold Set regression gates
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v01.json
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v02.json

# 3. Full AppSec, CSP, SVG allowlist, UI sync, and privacy scan
PYTHONPATH=src python -m traceproof check-hygiene

# 4. Browser E2E suite against exact site/_headers (install hash-verified Playwright once in a venv)
python -m pip install --require-hashes -r tests_e2e/requirements-e2e.txt
python -m playwright install chromium
python tests_e2e/test_atlas_e2e.py
```

> **Production deployment note:** Always publish the clean bundle built by `python -m traceproof package-release --final --repo-url ... --site-url ...` rather than deploying raw repository placeholder defaults directly.

## Security & Legal Reports

For security vulnerabilities (AppSec, CSP bypass, XSS, formula injection, privacy leaks), do **not** open a public issue — please follow [SECURITY.md](SECURITY.md) and report privately via GitHub Security Advisories.
