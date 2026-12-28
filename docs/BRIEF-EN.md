**Language:** **English** | [Polski](BRIEF-PL.md)

# Open Evidence Atlas: PFAS Replacements and Microplastics

> **In short:** We are building a free, open, and verifiable catalog of scientific findings on the health and environmental effects of **emerging PFAS replacements** ("forever chemical" substitutes) and **microplastics/nanoplastics**. Every entry is anchored to a verbatim quote from the Results section of an open-access study—complete with species, dose, evidence level, and a direct link to the original paper—never an AI-written summary.

---

## What We Do

When regulators restrict well-studied toxic chemicals such as PFOA or PFOS, manufacturers often switch to newer, less-studied substitutes (such as HFPO-DA, 6:2 Cl-PFESA, 6:2 FTS, or C6O4). At the same time, research on microplastics and nanoplastics in water, food, and human tissues is expanding rapidly.

New papers appear faster than any human team can read and organize by hand. Our goal is to turn this scattered stream of open-access research into a **clear, clickable map of verified findings**—freely available to scientists, NGOs, journalists, engineers, and the public.

---

## What We Build and How It Works

Instead of trusting a single chatbot's summary, our system separates **reading** from **verification**:

1. **Open, legally reusable sources only.** We pull full-text articles strictly under open licenses (CC-BY / CC0) from Europe PMC. Retracted papers are filtered out automatically, and published corrections (errata) are explicitly flagged.
2. **Primary results only.** The pipeline excludes Introductions and Discussions, where papers routinely repeat claims from other studies. Only the authors' own empirical findings are extracted.
3. **Blind verification by independent AI models.** In the current pilot phase, each paper is read independently by two different open-weight language models running locally on a single consumer GPU—without seeing each other's output.
4. **Deterministic, non-AI verification.** Plain code checks character-by-character that every quote exists verbatim in the source article, refers to the right substance, and matches across models. A claim extracted by only one model is never promoted to the verified graph.
5. **No "safe" label—ever.** The system never labels any chemical or plastic as "safe." It records only what the cited test actually showed: an observed adverse effect, no observed effect in that specific test and dose, an unclear/ambiguous result, or missing data.

---

## Why This Is Useful

- **Exposes "regrettable substitutions."** A dedicated view highlights studies that tested a new replacement **side by side** with a legacy banned chemical (such as PFOA or PFOS) in the exact same experiment—the fairest comparison available.
- **Stops mixing cell dishes with human cohorts.** Headlines routinely blur high-dose cell experiments with human population studies. Every entry separates the level of evidence (cell / animal / human) and preserves the original dose.
- **Surfaces evidence gaps ("white spots").** Having zero results in a table does not mean a chemical is harmless—it means we lack data. A dedicated view explicitly lists replacements that still have zero confirmed human studies in the corpus.
- **Saves weeks of manual literature triage.** Instead of opening hundreds of PDFs, a researcher or reporter can scan a clickable Substance × Outcome matrix in minutes and jump straight to the exact source quote in Europe PMC.

---

## How TraceProof Complements Existing Resources

Several established resources serve complementary roles in chemical and literature triage:

- **Regulatory databases (e.g., US EPA CompTox, EU ECHA/EFSA):** authoritative reference sources for formal hazard and risk assessment, anchored to regulatory review cycles.
- **Commercial literature discovery platforms:** broad search and synthesis tools across paywalled and open literature, optimized for rapid discovery rather than code-verified open-data graphs.
- **Expert-curated NGO watchlists (e.g., ChemSec SIN List):** high-value policy prioritization grounded in expert judgment.

**Design choices specific to TraceProof:**
- **Zero AI-generated prose**—every record links to a character-verified verbatim quote from primary Results sections with full CC-BY/CC0 author attribution and source links.
- **Blind multi-model consensus** prioritizing precision over recall (only claims independently agreed upon by two open-weight model families are promoted).
- **Dedicated "Replacement vs. Legacy" comparisons** and an explicit **Open-Access Gaps** tracker with total Europe PMC all-license denominators.
- **100% open code (MIT) and open data (CC-BY 4.0)**, exported as a strict-CSP offline HTML atlas, lossless JSONL, and formula-hardened CSV tables.
- **Neutral chemical nomenclature:** zero manufacturer attributions; chemicals are indexed by chemical name, EPA DTXSID, and CAS number (widely used literature abbreviations appear only in detection aliases and verbatim quotes).

---

## Our Motivation and Funding Model

This is an **independent, pro bono open-science initiative**. We believe publicly funded research should not stay locked inside thousands of dense articles, and that public debate on chemicals and plastics deserves verifiable primary facts rather than hype or dismissal.

**Funding and independence principles:**
- **100% open access forever**—no paywalls, no cryptocurrencies or tokens, and no programmatic ad networks (which undermine scientific credibility).
- **No venture capital (VC)** that would pressure the project into closing the data or selling access to chemical manufacturers.
- **Transparent infrastructure funding only:** hosting, servers, and compute for stronger models will be supported strictly through **open-science grants, voluntary community donations, and clearly labeled technology/infrastructure sponsors** under a strict **Conflict-of-Interest Policy** (zero funding from chemical or plastics manufacturers/lobby groups, and zero editorial influence over results).

---

## Who Benefits—and How?

| Audience | Practical Benefit |
|---|---|
| **Toxicologists & researchers** | Rapid triage of emerging literature and a clear map of evidence gaps showing where human studies are most urgently needed. |
| **NGOs & environmental advocates** | Audit-ready tables backed by verbatim quotes and source links for public consultations and policy briefs—resistant to claims of "AI hallucination." |
| **Science & investigative journalists** | Instant verification of whether a viral claim about a PFAS substitute or microplastic comes from a human cohort or a single in vitro assay. |
| **Materials engineers & responsible companies** | Early warning before adopting a substitute that could face restrictions a few years later for the same reasons as legacy PFAS. |
| **Regulators & policymakers** | A structured index of recent open-access studies to help prioritize chemical groups for formal risk assessment. |
| **Everyday people (consumers, parents)** | Indirectly: faster phase-out of regrettable substitutes from food packaging, cookware, textiles, and everyday products, plus less media confusion. Directly: a transparent place to see what science actually knows today—and what it does not yet know—without panic or greenwashing. |

---

## Where We Are Today and What Comes Next

### Current Status (`Public Preview v0.2`)
Running locally at \$0 cloud cost, the pipeline screened **1,049 open-access articles** from Europe PMC (`CC-BY` / `CC0`, `SRC:MED`), yielding **706 primary research papers (`PASS`)** processed independently by two open-weight model families (`705` paired; `1,411/1,412` = `99.93%` extraction completion rate across both models).

Blind dual-model agreement is intentionally selective: out of **3,092** active candidate edges (`2,646 SINGLE_MODEL`, `71 DISPUTED`, `375` confirmed consensus; plus `10` preserved `AUDIT_REJECTED` records excluded from public views), roughly **12.1%** reached dual-model consensus—prioritizing precision over full literature recall. **TraceProof Public Preview v0.2** (Validator `v2.0.0`) indexes **375 confirmed consensus records** (`254 VERIFIED_CONSENSUS` + `121 CONSENSUS_AUDIT_ONLY`) plus `71 DISPUTED` records across **124 unique studies and 31 substances**, including **23 direct head-to-head Replacement vs. Legacy PFAS studies** (newly unlocking `TFA`, `PFHpS`, and `POLY:PVC` in `VERIFIED_CONSENSUS`, plus `PFMOBA` and `POLY:TWP` held in `CONSENSUS_AUDIT_ONLY` due to published errata, and reducing `Polystyrene (PS)` share from `19.3%` to `16.0%`). Every consensus record anchors a character-verified verbatim Results quote, while structured fields (`dose_a`, `direction`, `evidence_tier`, `organism_group`, `endpoint_category`) are AI-extracted and subject to human review.

- **Quality & transparent disclosure of limitations:**
  - **Cumulative AI-assisted audits (`n = 110` promoted edges pooled across Stages 0, 1a, and 2a+ and validator versions; descriptive, not an estimate for the `v0.2` corpus alone):** **104/110 (`94.5%`, 95% Wilson CI `88.6%–97.5%`)** were rated `STRICT_OK` or `BORDERLINE` (`87/110 = 79.1%` `STRICT_OK`), with `0` "safe" labels, `0` retractions in `recheck-retractions` (`2026-12-26`), and `0` review-type leaks after D2 title hardening.
  - **Stage 2a+ G4 white-spot delta audit (`n = 25`, AI-assisted):** **22/25 (`88.0%`)** `STRICT_OK`, **25/25 (`100.0%`)** `OK+BORDERLINE`, and **0/25 (`0.0%`)** `HARD_ERROR`. Because the sample size is `n = 25` and AI-assisted, the **95% Wilson upper confidence bound on hard error rate is `13.3%`**—this does not imply a zero error rate in the full corpus.
  - **Deterministic CI regression benchmarks (0 s GPU):** Both Gold Sets are AI-assisted, and `Gold Set v0.1` is *in-sample* for `Validator v2.0.0` (which was developed specifically to close its six known failures)—so these are **regression results, not generalization estimates**. On the frozen **94-record `Gold Set v0.1`**, Validator `v2.0.0` closed all 6/6 open `v0.1` targets, reducing overall negative FPR from **`7/15 (46.7%)` to `0/15 (0.0%)`** (95% Wilson upper bound **`20.4%`**; `58/58 = 100.0%` `VERIFIED` precision, `18/18 = 100%` trap recall). On the expanded **116-record `Gold Set v0.2`** (partially *in-sample* on its 22 new Stage 2a+ records, awaiting external human toxicological adjudication), `VERIFIED` precision is **64/64 (`100.0%`)**, trap recall is **36/36 (`100.0%`)**, and negative FPR is **0/19 (`0.0%`)** (95% Wilson upper bound **`16.8%`**). Residual `v2.1` items (including plant/ecotoxicity tiering and fail-closed `% w/w` dose flagging) are documented in [CORRECTIONS.md §6](../CORRECTIONS.md).

### Next Steps
1. **Stage 2a-release (now) — External toxicological review of `Public Preview v0.2`:** Publish `Public Preview v0.2` (frozen Validator `v2.0.0`) with its Zenodo `v0.2` DOI archive, share a structured 25-edge Reviewer Pack (~30–40 min) with independent toxicologists, study authors, NGOs, and science journalists, and collect critiques via *"Report a mistake"*.
2. **Stage 2b (planned after initial expert feedback) — Validator `v2.1`, selective tie-breaker & contributor network:** Incorporate human toxicological feedback into `v2.1` (plant/ecotoxicity tiering, `% w/w` dose patterns, minor transparency-badge refinements), selectively integrate the retested third-family tie-breaker (`glimmer-30b` `medium`, currently `CONDITIONAL GO`—routed strictly to `CONSENSUS_AUDIT_ONLY` for `DISPUTED -> unclear`, never auto-promoting `adverse_effect`), and open a lightweight voluntary contributor network while preserving 100% deterministic server-side quote verification.
