**Language:** **English** | [Polski](README.pl.md)

# TraceProof — Open Evidence Atlas for PFAS Replacements & Microplastics

> An open-access, zero-AI-prose evidence atlas indexing primary toxicology findings on **emerging PFAS replacements** (*regrettable substitutions*) and **microplastics/nanoplastics**, built at \$0 cloud cost using local open-weight models and 100% deterministic Python verification.

**Status:** **Stage 2a-release (`Public Preview v0.2`, `ADR-008`) — `Validator v2.0.0` frozen for external toxicological review** (frozen `v0.1` snapshot preserved under Git tag `v0.1-preview-frozen`). The bilingual (`EN | PL`) static Atlas in [`site/`](site/) indexes **`1,049`** screened open-access Europe PMC articles → **`706 PASS`** (`705` paired) → **`375` blind dual-model consensus records** (`254 VERIFIED_CONSENSUS` + `121 CONSENSUS_AUDIT_ONLY`) plus **`71 DISPUTED`** across **`124` unique studies**, **`31` substances**, and **`23` direct head-to-head Replacement vs. Legacy PFAS studies** (newly unlocking `TFA`, `PFHpS`, and `POLY:PVC` in `VERIFIED_CONSENSUS`, plus `PFMOBA` and `POLY:TWP` in `CONSENSUS_AUDIT_ONLY`; `Polystyrene (PS)` share reduced to `16.0%`), with **`0/15`** regression FPR on `Gold Set v0.1` (`n = 94`, AI-assisted, *in-sample* for `v2.0.0`, 95% Wilson upper bound `20.4%`), **`0/19`** regression FPR on `Gold Set v0.2` (`n = 116`, AI-assisted, partially *in-sample*, 95% Wilson upper bound `16.8%`), **`0`** AppSec/privacy findings, and a ready 25-edge Reviewer Pack ([EN](docs/20-pakiet-recenzenta-v0.2.md) | [PL](docs/20-pakiet-recenzenta-v0.2.pl.md)).

## At a Glance

Instead of trusting summaries from a single chatbot, **TraceProof** separates **document reading** from **deterministic verification**:
1. **Strictly open-access sources (`CC-BY` / `CC0`, `SRC:MED`):** full-text JATS XML articles from Europe PMC; retracted papers and systematic reviews are filtered out automatically, while published corrections (errata) and author manuscripts are visibly badged.
2. **Primary `Results` sections only:** zero extraction from `Introduction` or `Discussion` (preventing secondary-citation leaks).
3. **Blind consensus of two independent model families:** two independent open-weight LLM families read each paper locally without seeing each other's output; single-model claims are never promoted to public consensus.
4. **100% deterministic validator (`src/traceproof/validator.py`, frozen `v2.0.0`):** closed vocabulary `vocab/vocab_v1.json` (`EPA DTXSID` + `CAS` + `POLY:*`), character-verified 1:1 verbatim quote anchoring (`jats-canon-v1`), re-validation-stable 16-hex `edge_id`, follow-up null/wide-CI and `FDR`/`Bonferroni` guards, missing experimental dose guard, two-layer `TFA` disambiguation, and control/bidi & prompt-injection sanitization.
5. **Hard anti-"safe" invariant (`no_observed_effect != safe`) and zero AI prose:** the bilingual (`EN | PL`) static Atlas (`site/`) and open-data exports (`JSONL`, `CSV`) are rendered deterministically with full per-record CC-BY/CC0 attribution under a strict Content Security Policy (zero `'unsafe-inline'`, zero `innerHTML`, zero cookies, zero external CDNs). Structured fields (`dose_a`, `direction`, `evidence_tier`, `organism_group`, `endpoint_category`) are AI-extracted, may contain errors, and are subject to human review; only the quote is verified verbatim against source XML.

## Project Structure (`src/traceproof/`)

- `src/traceproof/` — Python 3.10+ package with **zero third-party dependencies** (`stdlib` only):
  - `vocab.py` — closed substance vocabulary and two-layer `TFA` / polymer matcher
  - `epmc.py` — polite Europe PMC client (≥ 1.05 s/req) and cohort/denominator queries
  - `parser.py` — deterministic JATS XML parser (`jats-canon-v1`), `D1`/`D2` gates, and input sanitization
  - `validator.py` — frozen `Validator v2.0.0` (`D3–D7` gates, `in_silico` tier, mixture/biological-endpoint/non-detection/dose guards)
  - `consensus.py` — deterministic `edge_id`, `span_iou`, blind `D8` consensus, and study-level rollup
  - `llm.py` — OpenAI-compatible extractor with prompt caching and `<PASSAGE_DATA>` isolation
  - `storage.py` — local SQLite (WAL) store, metadata, `recheck-retractions`, and audit sample export. Default database: `data/traceproof_v2_preview.sqlite` (the published snapshot); choose another with `--db <path>` placed before the command name.
  - `render.py` — deterministic generator & UI synchronizer (`--ui-only`) copying modular assets from `src/traceproof/web/` (`index.html`, `atlas.css`, `i18n.js`, `atlas.js`, `site-config.json`, `icons/*.svg`, `_headers`) and exporting `JSONL`, `CSV`, `metadata.json`
  - `web/` — single source of truth for the bilingual (`EN | PL`) strict-CSP editorial Atlas frontend (see [src/traceproof/web/README.md](src/traceproof/web/README.md))
  - `benchmark.py` — 0-GPU deterministic runner and CI regression gate on SHA-256-pinned `gold_set_v01.json` (`n = 94`, `0/15` FPR) and `gold_set_v02.json` (`n = 116`, `0/19` FPR)
  - `release.py` — clean public-repo exporter (`public_repo/`, running unit tests and both Gold Set gates), Zenodo `v0.2` archival bundler (`.zenodo.json`, `datapackage.json`, dataset `CITATION.cff`, `SHA256SUMS.txt`, `traceproof-data-v0.2.zip`), and AppSec/privacy CI scanner
  - `review.py` — deterministic scorer for returned 25-edge Reviewer Pack CSVs (`score-review`: 95% Wilson CIs for Q1–Q3 and `STRICT_OK`/`OK_OR_PARTIAL`/`HARD_FLAGGED`, inter-reviewer agreement, `CORRECTIONS.md` candidate table, and non-destructive `gold_set_v03` candidate export)
  - `cli.py`, `__main__.py` — command-line interface `python -m traceproof`
- `benchmarks/gold_set_v01.json` — frozen 94-record regression benchmark (SHA-256 pinned in tests/CI; AI-assisted and *in-sample* for `Validator v2.0.0`: `0/15` negative FPR, 95% Wilson upper bound `20.4%`, `100%` `VERIFIED` precision, `18/18` trap recall — regression check, not a generalization estimate)
- `benchmarks/gold_set_v02.json` — expanded 116-record regression benchmark (`87` unchanged from `v01` + `7` `PMC9320915` `in_silico_or_modeling` + `22` Stage 2a+ records covering `in_silico`, `cell_free`, `plant_algae`, `microorganism`, `bird`, real `TFA`, `PFMOBA`, `TWP`, `PVC`, mixtures, and demographic leaks; SHA-256 pinned; AI-assisted, partially *in-sample*, `0/19` FPR with 95% Wilson upper bound `16.8%`, awaiting external toxicological review)
- `vocab/vocab_v1.json` — closed vocabulary of 55 substances (PFAS replacements, `TFA`, 5 additional emerging ether/fluoroalkyl PFAS, 5 legacy comparators, 15 MP/NP polymers) and 14 frozen `endpoint_category` classes
- `site/` — static bilingual (`EN | PL`, supports `?lang=en` / `?lang=pl` and `#substance/<id>` / `#edge/<id>` deep-links) Atlas `TraceProof Public Preview v0.2` (`index.html`, `atlas.css`, `i18n.js`, `atlas.js`, `site-config.json`, `icons/*.svg`, `_headers`, `data/*`; frozen `v0.1` preserved under tag `v0.1-preview-frozen`)
- `tests/` — stdlib-only unit, regression, benchmark, release/Zenodo, review-scoring, UI sync, and AppSec/CSP test suite
- `tests_e2e/` — browser E2E Playwright test suite running against a local HTTP server enforcing exact `site/_headers`
- `.github/workflows/ci.yml` — GitHub Actions CI (SHA-pinned actions, `contents: read`, `timeout-minutes: 10`): core `verify` job (Python `3.10`/`3.12`, 100% stdlib-only, zero `pip install`: tests + Gold Set v0.1 & v0.2 + AppSec/UI-sync/privacy scan) plus separate `e2e-ui` browser Playwright job
- `LICENSE` (Code: MIT / Data, vocabulary & `benchmarks/`: CC-BY 4.0), `CITATION.cff` (`0.2.0-preview`), `CONTRIBUTING.md` / `CONTRIBUTING.pl.md`, `CORRECTIONS.md` / `CORRECTIONS.pl.md`, `SECURITY.md` / `SECURITY.pl.md`, `.github/ISSUE_TEMPLATE/challenge-edge.yml`, `.github/pull_request_template.md`, `.github/FUNDING.yml`, `.gitattributes`, `pyproject.toml`

## Quick Start (Zero `pip` Dependencies, Python 3.10+)

```bash
# 1. Unit, regression & AppSec tests (70 tests), Gold Set v0.1 + v0.2 gates, and CI hygiene scan
PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v01.json
PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v02.json
PYTHONPATH=src python -m traceproof check-hygiene

# 2. Local preview of the bilingual static Atlas in site/ (default EN; append ?lang=pl for Polish)
python -m http.server 8000 --bind 127.0.0.1 -d site

# 3. Build final public repo and Zenodo v0.2 archive (--final rejects placeholder URLs)
PYTHONPATH=src python -m traceproof package-release --final \
  --repo-url https://github.com/<owner>/<repo> \
  --site-url https://<domain>

# 4. Run the extraction pipeline (Windows PowerShell: $env:PYTHONPATH="src")
PYTHONPATH=src python -m traceproof fetch --cohort pfas --limit 100 --skip-existing
PYTHONPATH=src python -m traceproof fetch --cohort pfas_tfa --limit 40 --target-pass 40 --skip-existing
PYTHONPATH=src python -m traceproof fetch-denominators --out data/epmc_denominators.json

# 5. Blind extraction with 2 independent model families (pass API key via RDPFAS_API_KEY env var)
PYTHONPATH=src python -m traceproof extract --model <model_A> --family qwen --api-url http://127.0.0.1:8080/v1 --limit 500
PYTHONPATH=src python -m traceproof extract --model <model_B> --family gemma --api-url http://127.0.0.1:8080/v1 --limit 500

# 6. Deterministic re-validation (0 s GPU), retraction check, D8 consensus, and site/ build
PYTHONPATH=src python -m traceproof revalidate
PYTHONPATH=src python -m traceproof recheck-retractions
PYTHONPATH=src python -m traceproof consensus --model-a <model_A> --model-b <model_B>
PYTHONPATH=src python -m traceproof render-site --site-dir site --audit-scorecard data/audit_scorecard_v2.json --release-label "Public Preview v0.2"

# 7. Score returned 25-edge Reviewer Pack CSVs (95% Wilson CI + CORRECTIONS.md candidates)
PYTHONPATH=src python -m traceproof score-review \
  --input data/reviews/reviewer_01.csv \
  --edges site/data/traceproof_edges.jsonl \
  --out-md data/reviews/score_report.md \
  --out-json data/reviews/score_report.json \
  --out-gold-candidates data/reviews/gold_candidates_v03.json
```

## Documentation & Policies

- **Static Atlas (`EN | PL`):** [`site/`](site/) (open via local HTTP server or deployed Cloudflare Pages URL; switch language in the top bar or via `?lang=pl`)
- **Project Overview / Brief:** [docs/BRIEF-EN.md](docs/BRIEF-EN.md) (EN) · [docs/BRIEF-PL.md](docs/BRIEF-PL.md) (PL)
- **External Toxicological Reviewer Pack (25 `VERIFIED_CONSENSUS` edges):** [docs/20-pakiet-recenzenta-v0.2.md](docs/20-pakiet-recenzenta-v0.2.md) (EN) · [docs/20-pakiet-recenzenta-v0.2.pl.md](docs/20-pakiet-recenzenta-v0.2.pl.md) (PL)
- **Corrections, Retractions & Open `v2.1` Items (`§6`):** [CORRECTIONS.md](CORRECTIONS.md) (EN) · [CORRECTIONS.pl.md](CORRECTIONS.pl.md) (PL)
- **Security Policy (AppSec, CSP, Retractions & Legal Notices):** [SECURITY.md](SECURITY.md) (EN) · [SECURITY.pl.md](SECURITY.pl.md) (PL)
- **Release Summary & Audit Disclosure (`v0.2`):** [docs/RELEASE-NOTES-v0.2.md](docs/RELEASE-NOTES-v0.2.md) (EN) · [docs/RELEASE-NOTES-v0.2.pl.md](docs/RELEASE-NOTES-v0.2.pl.md) (PL)
- **Contributing Guide & UI Editing:** [CONTRIBUTING.md](CONTRIBUTING.md) (EN) · [CONTRIBUTING.pl.md](CONTRIBUTING.pl.md) (PL) · [src/traceproof/web/README.md](src/traceproof/web/README.md)
- **License:** [LICENSE](LICENSE) · **Citation:** [CITATION.cff](CITATION.cff) · **Challenge an Edge:** [.github/ISSUE_TEMPLATE/challenge-edge.yml](.github/ISSUE_TEMPLATE/challenge-edge.yml)
