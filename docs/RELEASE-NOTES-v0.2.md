**Language:** **English** | [Polski](RELEASE-NOTES-v0.2.pl.md)

# TraceProof Public Preview `v0.2` — Release Summary & Audit Disclosure

- **Release version:** `0.2.0-preview` (`Public Preview v0.2`, frozen `Validator v2.0.0`)
- **Archival baseline:** frozen `v0.1` snapshot preserved under Git tag `v0.1-preview-frozen`
- **Licensing:** Code `MIT` · Dataset, vocabulary & benchmarks `CC-BY 4.0` (with full attribution to underlying `CC-BY` / `CC0` Europe PMC primary studies)

---

## 1. What Changed from `v0.1` to `v0.2`

| Metric | `v0.1` (frozen baseline) | `v0.2` (`Public Preview v0.2`) | Delta |
|---|---:|---:|---|
| Deterministic Validator | `1.0.0` | `2.0.0` (frozen for review) | Closed 6/6 open `v0.1` targets (`CORRECTIONS.md §5`) + `in_silico` tier |
| Screened primary OA studies (`PASS`) | `608` (`607` paired) | `706` (`705` paired) | `+98` (`+16.1%`) |
| Unique studies with dual-model consensus | `92` | `124` | `+32` (`+34.8%`) |
| `VERIFIED_CONSENSUS` records | `204` | `254` | `+50` (`+24.5%`) |
| `CONSENSUS_AUDIT_ONLY` records | `81` | `121` | `+40` (`+49.4%`) |
| **Total confirmed consensus records** | **`285`** | **`375`** | **`+90` (`+31.6%`)** |
| `DISPUTED` records (explicitly flagged, excluded from consensus) | `56` | `71` | `+15` |
| `AUDIT_REJECTED` records (excluded from public Atlas) | `10` | `10` | `10/10` now deterministically caught |
| Unique substances with consensus | `26` | `31` | `+5` (`TFA`, `PFMOBA`, `PFHpS`, `POLY:PVC`, `POLY:TWP`) |
| Direct Head-to-Head Replacement vs. Legacy PFAS studies | `19` | `23` | `+4` |
| `Polystyrene (PS)` share of consensus | `19.3%` (`55/285`) | `16.0%` (`60/375`) | `-3.3 pp` |
| Non-PS microplastics (`PE+PET+PVC+PP+PLA+TWP`) | `14` | `65` | `+51` (`+364.3%`) |

### Key Engine & UI Additions
- **Validator `v2.0.0` hardening (`CORRECTIONS.md §5`):** dedicated `in_silico` tier and computational/modeling guard (`in_silico_or_modeling`), multi-pollutant mixture attribution guard (`mixture_component_attribution`), biological/clinical endpoint requirement for `human_observational` + `other_biological`, analytical non-detection guard (`non_detection_not_toxicological`), relaxed FDR and wide-CI checks, `combined_results_discussion` caveat, non-blocking `descriptive_without_p_value` transparency badge, and ReDoS-hardened experimental dose checking.
- **Retraction & erratum synchronization:** all `706 PASS` articles were rechecked against Europe PMC without `OPEN_ACCESS` filtering → `0` retractions; `9` articles with published errata (3 of which contribute edges to `v0.2`) remain blocked from `VERIFIED_CONSENSUS` and visibly badged.
- **New Atlas interface (`src/traceproof/web/` → `site/`):** a map of all findings and a substance finder on the start page, substance profiles, a matrix whose panel groups sentences by study, comparisons that say what was tested on, visible caveats next to findings, plain language in `EN | PL`, a locked CSP (`site/_headers`), and automated Playwright E2E tests in CI.

---

## 2. Quality Audits & CI Regression Benchmarks (Transparent Disclosure)

> **Important methodological disclosure:** Dual-model agreement filters extraction noise, **not** correlated model errors. All audits and Gold Set benchmarks below were produced with AI assistance and have **not yet undergone independent external toxicological peer review**. External human review starts with the 25-edge Reviewer Pack ([EN](20-pakiet-recenzenta-v0.2.md) | [PL](20-pakiet-recenzenta-v0.2.pl.md)).

### Pooled Sampled Audits (`n = 110` promoted consensus records, AI-assisted)

The pooled summary combines four audit rounds (random and targeted delta samples across `v0.1` and `v0.2` development; descriptive rather than a pure random estimate for `v0.2` alone):

| Slice / Direction | Audited (`n`) | Strictly OK | OK + Borderline | Hard Errors | Strictly OK (95% Wilson CI) | OK + Borderline (95% Wilson CI) |
|---|---:|---:|---:|---:|---:|---:|
| `adverse_effect` (4 rounds pooled) | 75 | 58 | 70 | 5 | 77.3% (66.7%–85.3%) | 93.3% (85.3%–97.1%) |
| `no_observed_effect` (4 rounds pooled) | 16 | 10 | 15 | 1 | 62.5% (38.6%–81.5%) | 93.8% (71.7%–98.9%) |
| `unclear` (4 rounds pooled) | 19 | 19 | 19 | 0 | 100.0% (83.2%–100.0%) | 100.0% (83.2%–100.0%) |
| **All promoted records pooled** | **110** | **87** | **104** | **6** | **79.1% (70.6%–85.6%)** | **94.5% (88.6%–97.5%)** |
| Latest targeted coverage wave only (`Validator v2.0.0`) | 25 | 22 | 25 | 0 | 88.0% (70.0%–95.8%) | 100.0% (86.7%–100.0%) |

- On the latest targeted coverage wave (`n = 25`), `0/25` hard errors corresponds to a **95% Wilson upper confidence bound of `13.3%`** — it does not imply a zero error rate across the full corpus.
- Across all audits: **`0` "safe" labels**, **`0` TFA false positives** (trans fatty acids / HPLC reagents), and **`0` review-type secondary-citation leaks** after title-guard hardening.

### Deterministic 0-GPU CI Regression Gates (`benchmarks/`)
Both Gold Sets are AI-assisted and partially or fully *in-sample* for `Validator v2.0.0` (which was developed to close known failure modes) — they act as **CI regression gates**, not out-of-sample generalization estimates:
- **`benchmarks/gold_set_v01.json` (`n = 94`):** `VERIFIED` precision `58/58 (100.0%)`, trap recall `18/18 (100.0%)`, negative FPR reduced from `7/15 (46.7%)` to **`0/15 (0.0%)`** (95% Wilson upper bound **`20.4%`**), `0` "safe" labels.
- **`benchmarks/gold_set_v02.json` (`n = 116`):** `VERIFIED` precision `64/64 (100.0%)`, trap recall `36/36 (100.0%)`, negative FPR **`0/19 (0.0%)`** (95% Wilson upper bound **`16.8%`**), `109/109 (100.0%)` `edge_id` stability, `0` "safe" labels.

---

## 3. Known Open Items Scheduled for `v2.1`

`Validator v2.0.0` is intentionally frozen during external toxicological review so every Reviewer Pack score and `edge_id` refers to an immutable snapshot. Five open items are disclosed in full in [CORRECTIONS.md §6](../CORRECTIONS.md):
1. External human toxicological adjudication and calibration of future `gold_set_v03`.
2. Dedicated `plant` / `ecotoxicity` evidence tier (`19` `plant_algae` records currently split across `unclear`, `animal`, and `in_vitro`).
3. Expanding numeric dose recognition in `missing_dose_caveat` for `% (w/w)` / `% by mass` microplastic doses (`14/24` conservative fail-closed flags).
4. Refining `3` minor false positives in the non-blocking `descriptive_without_p_value` transparency badge.
5. Evaluating selective third-family tie-breaker routing strictly to `CONSENSUS_AUDIT_ONLY` (`DISPUTED -> unclear`, never auto-promoting `adverse_effect`) after initial expert feedback.
