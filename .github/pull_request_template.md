## Summary

<!-- Briefly describe what changed and why. -->

## Scope & Frozen Artifacts

- [ ] Does **not** alter frozen `Validator v2.0.0`, `vocab/vocab_v1.json`, `benchmarks/gold_set_v01.json`, `benchmarks/gold_set_v02.json`, or `site/data/*` (or change is explicitly approved for `v2.1`).
- [ ] Core package (`src/traceproof/`) remains 100% Python 3.10+ stdlib-only (`dependencies = []`).
- [ ] UI edits were made in `src/traceproof/web/` and synchronized via `python -m traceproof render-site --ui-only`.

## Security, Scientific & Privacy Invariants

- [ ] `no_observed_effect != safe` invariant preserved (NOE is never green).
- [ ] Strict CSP (`site/_headers`) preserved: zero `'unsafe-inline'`, zero `innerHTML`/`eval`, zero external CDNs/fonts, zero cookies/`localStorage`.
- [ ] Bilingual `EN | PL` parity verified (if UI text changed).
- [ ] Zero personal paths, secrets, emails, or chemical-manufacturer attributions.

## Verification

- [ ] `PYTHONPATH=src python -m unittest discover -s tests -p "test_*.py" -v`
- [ ] `PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v01.json`
- [ ] `PYTHONPATH=src python -m traceproof benchmark --gold-set benchmarks/gold_set_v02.json`
- [ ] `PYTHONPATH=src python -m traceproof check-hygiene`
- [ ] `python tests_e2e/test_atlas_e2e.py` (when UI or `_headers` changed)
