**Language:** **English** | [Polski](CORRECTIONS.pl.md)

# Corrections, Retractions & Challenge Policy

TraceProof treats every published evidence edge as an auditable index pointer to a primary open-access publication—never as an infallible verdict.

## 1. Automated Retraction & Erratum Synchronization
- Before every public snapshot, the pipeline runs `recheck-retractions` against Europe PMC across **all** `PASS` articles **without** `OPEN_ACCESS:y` filtering, ensuring that late retractions and de-OA'd papers are detected.
- **Retracted articles or Expressions of Concern:** permanently marked `retraction_ok = 0` (`REJECT_RETRACTION_OR_TYPE`) and all derived edges are deleted from public exports.
- **Published Corrections / Errata:** automatically flagged (`has_correction = true`), blocked from `VERIFIED_CONSENSUS` auto-promotion, and visibly badged in the Atlas UI and CSV/JSONL exports.
- The UTC timestamp of the latest synchronization (`last_recheck_utc`) is displayed in the Atlas status ribbon and recorded in `site/data/metadata.json`.

## 2. Challenging an Evidence Edge
- Every record in the Atlas, CSV, and JSONL exports carries a deterministic, re-validation-stable 16-hex `edge_id` and a pre-filled **Report a mistake** link pointing to the `.github/ISSUE_TEMPLATE/challenge-edge.yml` form.
- Anyone (toxicologists, study authors, NGOs, readers) may challenge a record for misclassified direction, substance misattribution, missing statistical caveats, secondary-citation leakage, wrong evidence tier/organism, or license/attribution concerns.

## 3. Resolution & Audit Trail
- Verified extraction or classification errors are marked `AUDIT_REJECTED` in the database (the verdict is stored by `edge_id` and survives recomputing the consensus), excluded from regenerated Atlas/CSV/JSONL snapshots, and logged in the **Changelog of Rejected Edges** below.
- Systemic failure modes are codified as deterministic validator rules and regression tests before subsequent snapshots.

## 4. Changelog of Rejected & Deterministically Degraded Edges

### 4a. Rejected Edges (`AUDIT_REJECTED` / Purged by D2 — excluded from public Atlas)

| Snapshot | PMCID | Location | Substance | Reason | Systemic Fix |
|---|---|---|---|---|---|
| Stage 0 / v0.1 | `PMC13723744` | `P14` | `POLY:PE` | Substance anchored outside quote on a biomarker sentence comparing ADHD vs control without PE exposure reference. | Validator v1.0.0 Rule 1 (`*_no_exposure_term`) + marked `AUDIT_REJECTED` |
| Stage 0 / v0.1 | `PMC10560979` | `P15` | `DTXSID8031865` (`PFOA`) | Contrastive failed-rescue finding (*"However, neither cells exposed to PFOS nor those exposed to PFOA showed a response..."*) misclassified as `no_observed_effect`. | Validator v1.0.0 Rule 2b (`contrastive_noe_caveat`) + marked `AUDIT_REJECTED` |
| Stage 0 / v0.1 | `PMC13287238` | `P15` | `DTXSID8031865` (`PFOA`) | Follow-up sentence in the same paragraph stated *"However, this reduction was not statistically significant"*. | Validator v1.0.0 Rule 2a (`followup_null_caveat`) + marked `AUDIT_REJECTED` |
| Stage 1a / v0.1 | `PMC12209754` | `P5–P7` (3 edges) | `PFHxS`, `PFOS` | Systematic review mislabeled as `article-type="research-article"` in PMC XML (secondary citation leak). | Validator v1.0.0 D2 title guard (`REJECT_TITLE_REVIEW_RE`) — purged from `PASS` corpus |
| Stage 1a / v0.1 | `PMC9320915` | `P39` (7 edges) | `HFPO-DA`, `PFBA`, `PFBS`, `PFHxA`, `PFHxS`, `PFNA`, `PFOS` | Secondary TK-RPF modeling reanalysis of previously published rat studies misclassified as primary `animal / rat` experiments. | Marked `AUDIT_REJECTED` (7/7 edges in `P39`) |

### 4b. Deterministically Degraded Borderline Edges (`CONSENSUS_AUDIT_ONLY` — blocked from `VERIFIED_CONSENSUS`)

| Snapshot | PMCID | Location | Substance | Reason | Systemic Fix |
|---|---|---|---|---|---|
| Stage 1a / v0.1 | `PMC12069088` | `P41` (2 edges) | `PFBS`, `PFNA` | Nominally significant ecological IRRs whose quotes explicitly reported non-significant `FDR-adjusted p-value: 0.33 / 0.18`. | Validator v1.0.0 Rule 5 (`NON_SIG_ADJUSTED_STAT_RE`) — degraded to `CONSENSUS_AUDIT_ONLY` (`multiplicity_caveat`) |

## 5. Validation Targets for `v0.2` (Disclosed Prior to `v0.1` Release & Implemented in Engine `v0.2` / Validator `v2.0.0`)

To support external toxicological review, known validator limitations identified during Stage 1a and Stage 1b audits—and not yet blocked automatically in `v0.1`—were disclosed prior to release and subsequently implemented in **Validator `v2.0.0`** (verified against frozen `benchmarks/gold_set_v01.json` with `0/15` open FPR and expanded `benchmarks/gold_set_v02.json` with `0/19` FPR; the frozen `v0.1` snapshot is preserved under Git tag `v0.1-preview-frozen`, while `site/` now serves `Public Preview v0.2`):

1. **Computational / `in silico` / secondary modeling reanalyses — *Implemented in `v2.0.0`*:** Added dedicated `evidence_tier = "in_silico"` and deterministic `in_silico_or_modeling` guard (`in silico`, `docking`, `simulation`, `model-predicted`, `reanalysis of previously published`, `TK-RPF`, `MM-PBSA`, `kcal/mol`). Deterministically catches 7/7 `PMC9320915 P39` TK-RPF edges and molecular docking outputs (`PMC9968702`).
2. **Mixture-component attribution (sPCA / BKMR / WQS / quantile g-computation) — *Implemented in `v2.0.0`*:** Degrades any `adverse_effect` anchored in a multi-pollutant mixture-component sentence citing ≥ 2 substances (or an explicit aggregate mixture index) to `CONSENSUS_AUDIT_ONLY` (`mixture_component_attribution`).
3. **Exposure-only / demographic articles leaking into `human_observational` + `other_biological` — *Implemented in `v2.0.0`*:** Enforces an explicit biological or clinical endpoint term inside the quote after stripping covariate-adjustment clauses (`REJECT_MISSING_BIOLOGICAL_ENDPOINT`), eliminating demographic/redlining and age-correlation leaks (`PMC12982754`, `PMC12234353 P16`) without overblocking epidemiology that adjusts for socioeconomic covariates.
4. **Analytical non-detection in kinetics (`tissue_accumulation_kinetics`) — *Implemented in `v2.0.0`*:** Flags non-control analytical non-detections (e.g., *"not detected in plant material"*) with `non_detection_not_toxicological` and blocks auto-promotion to `VERIFIED_CONSENSUS`.
5. **Descriptive findings without a significance test, relaxed FDR (`q < 0.20`), wide CI, and combined Results & Discussion — *Implemented in `v2.0.0`*:** Expanded `multiplicity_caveat` (relaxed BH-FDR `q/P < 0.20` and `FDR > 0.05`) and `followup_null_caveat` (wide/imprecise CI); added explicit `combined_results_discussion` caveat and non-blocking `descriptive_without_p_value` transparency badge (`INFO_ONLY_FLAGS`).
6. **Missing numeric dose for experimental `adverse_effect` — *Implemented in `v2.0.0`*:** Extended `missing_dose_caveat` from experimental `no_observed_effect` to experimental `adverse_effect` (with ReDoS-hardened numeric dose/unit regexes and negative-exponent unit support).
7. **Nomenclature policy note — *Implemented in `v0.2` renderer*:** TraceProof contains zero manufacturer attributions. Widely used scientific-literature identifiers (such as `F-53B` or `GenX`) remain in vocabulary detection aliases and verbatim quotes from source papers; `v0.2` Atlas display labels drop parenthetical aliases (`6:2 Cl-PFESA`, `8:2 Cl-PFESA`, `PFMOPrA`) while preserving the frozen `v0.1` snapshot under Git tag `v0.1-preview-frozen`.

## 6. Known Open Items for `v2.1` (Disclosed for `Public Preview v0.2`)

Validator `v2.0.0` is intentionally frozen for `Public Preview v0.2` so that external toxicologists review a stable, reproducible snapshot. Five known residual limitations are explicitly disclosed here and scheduled for `v2.1` / Stage 2b after initial expert feedback:

1. **No external toxicological peer review yet (AI-assisted audits, *in-sample* regression sets & 95% CI upper bounds):** Both `benchmarks/gold_set_v01.json` (`n = 94`, *in-sample* for `Validator v2.0.0`, which was developed specifically to close its six known failures; `0/15` negative FPR has a 95% Wilson upper bound of **`20.4%`**) and `benchmarks/gold_set_v02.json` (`n = 116`, partially *in-sample* on its `22` new Stage 2a+ records; `0/19` negative FPR has a 95% Wilson upper bound of **`16.8%`**) are AI-assisted regression suites—not generalization estimates. Likewise, the Stage 2a+ G4 white-spot delta audit (`n = 25`: `22/25` `STRICT_OK`, `0/25` `HARD_ERROR`) is AI-assisted, with a 95% Wilson upper confidence bound of **`13.3%`**—this does not imply a zero population error rate. External human review begins with the 25-edge Reviewer Pack distributed alongside `v0.2`.
2. **No dedicated `plant`/`ecotoxicity` evidence tier in the frozen `v0.2` schema:** Across `19` `organism_group="plant_algae"` consensus records in `v0.2`, terrestrial-plant and algal studies split into `7` edges with `evidence_tier="unclear"` (`PMC12147067` and `PMC13366829`, including `4 VERIFIED_CONSENSUS` and `1` soil-enzyme record in `CONSENSUS_AUDIT_ONLY`), `8` edges with `evidence_tier="animal"` (`PMC13259241`, all held in `CONSENSUS_AUDIT_ONLY`), and `4` `in_vitro` *Chlorella vulgaris* edges (`PMC13308118`). Adding an explicit plant/ecotoxicity tier is deferred to `v2.1` pending schema review.
3. **Fail-closed over-flagging in `missing_dose_caveat` for `% (w/w)` / `% by mass` doses:** Out of `24` consensus edges carrying `missing_dose_caveat` in `v0.2`, **`14/24`** are conservative fail-closed flags on mass-percentage microplastic doses (`% w/w`, `% by mass`) or hyphenated units (`100-μM`) / empty extracted parentheses. Expanding the dose regex safely is deferred to `v2.1`.
4. **Minor false positives in `descriptive_without_p_value` (`No p-value in quote`):** The non-blocking transparency badge appears on `171/375` (`45.6%`) consensus records (`111/254` `VERIFIED_CONSENSUS`) whenever no explicit `p`-value appears inside the quoted sentence itself (not necessarily absent from the full paper). **`3` known false-positive flags** on valid statistical notation will be refined in `v2.1`.
5. **Third-family tie-breaker (`glimmer-30b` `medium`) deferred to Stage 2b (`CONDITIONAL GO`):** Retesting `glimmer-30b` at `reasoning_effort="medium"` improved safety and speed over `"low"`, but independent review retained `CONDITIONAL GO` (prohibiting auto-promotion of `2-of-3 -> adverse_effect`, requiring an explicit `THREE_WAY_DISAGREEMENT` terminal state and three additional caveat guards). `Public Preview v0.2` therefore remains 100% blind dual-model consensus, with selective tie-breaker integration deferred to Stage 2b.
