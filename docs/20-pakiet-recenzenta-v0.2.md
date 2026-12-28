**Language:** **English** | [Polski](20-pakiet-recenzenta-v0.2.pl.md)

# TraceProof Public Preview v0.2 — External Toxicological Reviewer Pack (25 `VERIFIED_CONSENSUS` Edges)

- **Snapshot:** `TraceProof Public Preview v0.2` (`Validator v2.0.0`, `vocab_v1.json`, `2026-12-26`)
- **Sample:** 25 deterministically sampled `VERIFIED_CONSENSUS` records (`seed = 20261226`, stratified across PFAS replacements, `TFA`, microplastics/nanoplastics, all 3 directions, and all 4 evidence tiers present in `VERIFIED_CONSENSUS`, spanning 24 unique CC-BY/CC0 Europe PMC studies and 17 substances)
- **Estimated review time:** ~30–40 minutes (~1.5 min per edge)
- **Companion spreadsheet:** a formula-hardened CSV version ([reviewer_pack_25_v0.2.csv](reviewer_pack_25_v0.2.csv), ready for Yes / Partial / No scoring) sits directly alongside this Markdown file in `docs/` and is also attached to outreach emails.

---

## 1-Page Reviewer Instructions

### What TraceProof Does (and Does Not Do)
TraceProof indexes primary toxicology findings on emerging PFAS replacements and microplastics/nanoplastics strictly from open-access (`CC-BY` / `CC0`) Europe PMC full-text XML articles. Every consensus record below was extracted independently by two open-weight language models running blind (without seeing each other's output) and checked against the primary `Results` section by deterministic Python code (`Validator v2.0.0`).

- **Verbatim quote vs. AI-extracted fields:** `quote_a` is verified deterministically character-by-character against the source XML (zero AI-written narrative prose). By contrast, structured metadata fields—`dose_a`, `direction`, `evidence_tier`, `organism_group`, and `endpoint_category`—are **extracted by the AI models** and may contain inaccuracies (for example, correlation coefficients or clearance metrics placed in `dose_a`). Catching such extraction errors is a core goal of this review.
- **Hard anti-"safe" invariant:** `no_observed_effect` means *no statistically/biologically observed effect at the tested endpoint, model, and dose*—never that a chemical is "safe."
- **Why we need your critique & sample scope:** All validation benchmarks to date (`Gold Set v0.1` and `Gold Set v0.2`) are AI-assisted, and no external toxicologist has adjudicated the dataset yet. Note that this 25-edge pack samples only `VERIFIED_CONSENSUS` records with their assigned labels visible—it evaluates precision of promoted records (and may be subject to anchoring), not recall of omitted findings. Your adjudication will directly guide `Validator v2.1` (see [CORRECTIONS.md §6](../CORRECTIONS.md) for already-disclosed open items, such as terrestrial plant/ecotoxicity tiering).

### How to Score Each Edge (3 Closed Questions)
For each record (`RP-01` through `RP-25`), read the verbatim `quote_a` (and open the Europe PMC link if the surrounding paragraph context looks ambiguous) and answer three closed questions:

1. **Q1 — Direction support:** Does the verbatim quote support the assigned `direction` (`adverse_effect` / `no_observed_effect` / `unclear`)? → **`Yes`** / **`Partial`** / **`No`**
2. **Q2 — Evidence tier & organism:** Are `evidence_tier` and `organism_group` accurate for the study design described? → **`Yes`** / **`Partial`** / **`No`**
3. **Q3 — Missing material caveat:** Is a material caveat missing (dose/concentration, mixture/co-exposure attribution, statistical multiplicity/null follow-up, or secondary citation leak)? → **`No (adequate)`** / **`Partial`** / **`Yes (missing caveat)`**

You may return either the filled CSV (`reviewer_pack_25_v0.2.csv`), inline notes in this Markdown file, or individual GitHub issues via the Atlas *"Report a mistake"* link. Partial reviews (even 5–10 edges) are equally valuable.

---

## Sample Stratification Summary (`n = 25`, all `VERIFIED_CONSENSUS`)

- **Directions:** `adverse_effect`: `15`, `no_observed_effect`: `6`, `unclear`: `4`
- **Evidence tiers:** `animal`: `8`, `human_observational`: `7`, `in_vitro`: `8`, `unclear`: `2` *(terrestrial plant studies — open `v2.1` schema item)*
- **Organism groups:** `human`: `8`, `cell_line_human`: `5`, `mouse`: `4`, `invertebrate`: `2`, `plant_algae`: `2`, `rat`: `2`, `cell_line_animal`: `1`, `fish`: `1`
- **Substances covered (17):** `6:2 Cl-PFESA` (`DTXSID80892506`), `6:2 FTS` (`DTXSID6067331`), `8:2 Cl-PFESA` (`DTXSID40892507`), `C6O4` (`DTXSID60882627`), `HFPO-DA` (`DTXSID70880215`), `HFPO-TA` (`DTXSID00892442`), `PFBA` (`DTXSID4059916`), `PFHpA` (`DTXSID1037303`), `PFHpS` (`DTXSID8059920`), `PFHxA` (`DTXSID3031862`), `PFOS` (`DTXSID3031864`), `Polyethylene (PE)` (`POLY:PE`), `Polyethylene terephthalate (PET)` (`POLY:PET`), `Polypropylene (PP)` (`POLY:PP`), `Polystyrene (PS)` (`POLY:PS`), `Polyvinyl chloride (PVC)` (`POLY:PVC`), `TFA` (`DTXSID9041578`)

---

## 25 Edges for Toxicological Adjudication

### RP-01 · `6:2 Cl-PFESA` (`DTXSID80892506`, CAS `756426-58-1`) — `adverse_effect`

- **Edge ID:** `b76e34f34d600aea` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 13`)
- **Source:** [PMC11359344](https://europepmc.org/article/PMC/PMC11359344) · Mao W et al. (2024), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `carcinogenicity_genotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** top vs. bottom quartile of 6:2 Cl-PFESA among smokers
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > Among smokers, the risk of lung cancer demonstrated a significant increase with rising quartiles of 6:2 Cl-PFESA, yielding an adjusted OR of 2.48 (95% CI: 1.25, 4.89) for the top vs. bottom quartile (p for trend = 0.003).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-02 · `6:2 Cl-PFESA` (`DTXSID80892506`, CAS `756426-58-1`) — `unclear`

- **Edge ID:** `f76512ce51d74971` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 25`)
- **Source:** [PMC9980344](https://europepmc.org/article/PMC/PMC9980344) · Yao J et al. (2023), *Environ Health Perspect* · License: `cc0`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `tissue_accumulation_kinetics` · `direction`: `unclear`
- **Dose / exposure (`dose_a`):** median CL_renal = 0.009 mL/kg BW per day (lowest among measured PFAS)
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > Overall, PFCAs were preferentially excreted via urine compared with PFSAs with the same perfluoroalkyl chain length, especially 6:2 Cl-PFESA, with the lowest CL_renal (0.009mL/kg BW per day).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-03 · `6:2 FTS` (`DTXSID6067331`, CAS `27619-97-2`) — `adverse_effect`

- **Edge ID:** `ee32e49e0e95a09a` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 13`)
- **Source:** [PMC11857074](https://europepmc.org/article/PMC/PMC11857074) · Currie SD et al. (2025), *J Xenobiot* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `invertebrate` · `endpoint_category`: `neurotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 100, 1, and 0 μmol/L
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Among the PFAS tested, 6:2 FTS, HFPO-DA, PFBA, PFBS, PFHxA, NEtFOSAA, and PFOS were identified as the most toxic, as they consistently caused significant reductions in intact neurons at both 24 and 48 h, indicating a substantial and immediate impact on dopaminergic neuron morphology.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-04 · `8:2 Cl-PFESA` (`DTXSID40892507`, CAS `763051-92-9`) — `no_observed_effect`

- **Edge ID:** `521ae284d9ea7596` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 18`)
- **Source:** [PMC13086658](https://europepmc.org/article/PMC/PMC13086658) · Alker W et al. (2026), *Arch Toxicol* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_human` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** up to a concentration of 50 μM
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > PFO2DA, PFO3TriDA, PFoxaOA, branched ADONA and 8:2 Cl-PFESA were not cytotoxic up to a concentration of 50 μM

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-05 · `C6O4` (`DTXSID60882627`, CAS `1190931-41-9`) — `adverse_effect`

- **Edge ID:** `1370df8d8aa88a85` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 21`)
- **Source:** [PMC8402315](https://europepmc.org/article/PMC/PMC8402315) · Fabrello J et al. (2021), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `invertebrate` · `endpoint_category`: `carcinogenicity_genotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 0.05, 0.5, 5 μg/mL, 30 and 60 min
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Lastly, significant increases in the frequency of chromosomal aberrations (Figure 2G and Figure 4A,B) were observed in haemocytes treated for 30 and 60 min with all the concentrations of C6O4.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-06 · `C6O4` (`DTXSID60882627`, CAS `1190931-41-9`) — `no_observed_effect`

- **Edge ID:** `89997dab215ebe96` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 17`)
- **Source:** [PMC9259843](https://europepmc.org/article/PMC/PMC9259843) · De Toni L et al. (2022), *Front Endocrinol (Lausanne)* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_animal` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** C6O4, PFOA, or PFOS 0.1-100 ng/mL for 24 h (MTT assay)
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Compared to unexposed control, the exposure to C6O4, PFOA, or PFOS for 24 hours at a concentration ranging from 0.1 to 100 ng/mL was associated with non significant variation of cell viability at any tested condition.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-07 · `HFPO-DA` (`DTXSID70880215`, CAS `13252-13-6`) — `adverse_effect`

- **Edge ID:** `0b86d75e3bde4fd0` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 18`)
- **Source:** [PMC12389976](https://europepmc.org/article/PMC/PMC12389976) · Zhang JJ et al. (2025), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `mouse` · `endpoint_category`: `hepatotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 2 mg/kg/day oral gavage from GD0 to parturition
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Compared with the control, GenX treatment significantly increased the protein expression of CYP4A and decreased the protein expression of EGFR, suggesting disruption of hepatic lipid metabolism.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-08 · `HFPO-DA` (`DTXSID70880215`, CAS `13252-13-6`) — `unclear`

- **Edge ID:** `91c521b3770a8759` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 26`)
- **Source:** [PMC12568254](https://europepmc.org/article/PMC/PMC12568254) · Peng J et al. (2025), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `mouse` · `endpoint_category`: `tissue_accumulation_kinetics` · `direction`: `unclear`
- **Dose / exposure (`dose_a`):** 30 mg·kg^-1 single oral dose
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > HFPO-DA was quickly absorbed in mice, reaching a peak concentration (Cmax) of 9066.67 ng·mL^-1 in an average of 0.5 h (Tmax). The elimination half-life (t1/2) was 7.95 h, and the clearance rate (CLz/F) was 330.06 mL·h^-1·kg^-1.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-09 · `HFPO-TA` (`DTXSID00892442`, CAS `13252-14-7`) — `adverse_effect`

- **Edge ID:** `b4ca950219686bf8` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 10`)
- **Source:** [PMC10976438](https://europepmc.org/article/PMC/PMC10976438) · Janssen AWF et al. (2024), *Front Toxicol* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_human` · `endpoint_category`: `immunotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** concentration range up to 33 μM, 48 h
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Contrary to HFPO-DA, HFPO-TA caused a reduction in RAG1 and RAG2 expression (Figure 2).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-10 · `PFBA` (`DTXSID4059916`, CAS `375-22-4`) — `adverse_effect`

- **Edge ID:** `93ac983727163104` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 42`)
- **Source:** [PMC12069088](https://europepmc.org/article/PMC/PMC12069088) · Li S et al. (2025), *J Expo Sci Environ Epidemiol* · License: `cc by`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `carcinogenicity_genotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** detection of PFBA in UCMR5
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > Detection of PFBA and MCL violations of PFHxS in UCMR5 were positively associated with digestive system cancers. Specifically, these cancers were located in the large intestine (IRR: 1.20 [1.07, 1.34]) and liver (IRR: 1.10 [1.03, 1.18]) for PFBA.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-11 · `PFBA` (`DTXSID4059916`, CAS `375-22-4`) — `adverse_effect`

- **Edge ID:** `97d93e1517eb4158` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 28`)
- **Source:** [PMC12215884](https://europepmc.org/article/PMC/PMC12215884) · Amstutz VH et al. (2025), *Sci Rep* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_human` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 24 h exposure (up to 800 μM)
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > After 24 h, reduced cell viability was observed for PFBA, PFHxA, and PFOA.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-12 · `PFHpA` (`DTXSID1037303`, CAS `375-85-9`) — `no_observed_effect`

- **Edge ID:** `b7f6265a0af143bd` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 2`)
- **Source:** [PMC13331740](https://europepmc.org/article/PMC/PMC13331740) · Pan X et al. (2026), *J Expo Sci Environ Epidemiol* · License: `cc by`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `neurotoxicity` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** PFHpA
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > PFOA, PFNA, PFDA, PFHpA, or PFHxS was not individually associated with either cognitive domain.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-13 · `PFHpS` (`DTXSID8059920`, CAS `375-92-8`) — `unclear`

- **Edge ID:** `783bff11625c1f40` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 37`)
- **Source:** [PMC7351026](https://europepmc.org/article/PMC/PMC7351026) · Xu Y et al. (2020), *Environ Health Perspect* · License: `cc0`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `tissue_accumulation_kinetics` · `direction`: `unclear`
- **Dose / exposure (`dose_a`):** comparison of half-lives for PFAS with same number of carbon atoms
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > For the PFAS with same number of carbon atoms in the molecule, PFSAs showed longer half-lives than PFCAs, for example, PFHpS had on average about a 1.3-y longer half-life than the corresponding PFHpA, and PFOS had on average about a 1.2-y longer half-life than PFOA.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-14 · `PFHxA` (`DTXSID3031862`, CAS `307-24-4`) — `no_observed_effect`

- **Edge ID:** `de551f948cfd5925` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 17`)
- **Source:** [PMC7228129](https://europepmc.org/article/PMC/PMC7228129) · Gaballah S et al. (2020), *Environ Health Perspect* · License: `cc0`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `fish` · `endpoint_category`: `reproductive_developmental` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** 0.04-80.0 μM
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > In comparison, exposure to PFHxA, PFOA, ADONA, or PFESA1 did not cause concentration-dependent effects on survival or development (Figure 2E-H).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-15 · `TFA` (`DTXSID9041578`, CAS `76-05-1`) — `adverse_effect`

- **Edge ID:** `a53d4e3546fa039e` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 13`)
- **Source:** [PMC12672224](https://europepmc.org/article/PMC/PMC12672224) · Iulini M et al. (2025), *Front Toxicol* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `human` · `endpoint_category`: `immunotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** higher concentrations (up to 10 μg/mL)
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > TFA induces a comparable reduction in the release of both IgG and IgM, with significant inhibition occurring at higher concentrations.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-16 · `PFOS` (`DTXSID3031864`, CAS `1763-23-1`) — `adverse_effect`

- **Edge ID:** `93a6159b030d6756` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 19`)
- **Source:** [PMC12551669](https://europepmc.org/article/PMC/PMC12551669) · Jiang Y et al. (2025), *Brain Behav* · License: `cc by`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `cardiovascular_metabolic` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** serum PFOS above segmented breakpoint at log10-transformed concentration of 1.1
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > This analysis identified a significant breakpoint at a log10-transformed PFOS concentration of 1.1. Concentrations exceeding this threshold were significantly associated with higher odds of stroke (OR = 1.22, 95% CI: 1.04-1.44, p = 0.017).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-17 · `Polyethylene (PE)` (`POLY:PE`, CAS `9002-88-4`, representative polymer CAS) — `unclear`

- **Edge ID:** `7dd00da60feaba3b` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 13`)
- **Source:** [PMC13305154](https://europepmc.org/article/PMC/PMC13305154) · Ribas-Taberner MDM et al. (2026), *Nutrients* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `rat` · `endpoint_category`: `oxidative_stress_inflammation` · `direction`: `unclear`
- **Dose / exposure (`dose_a`):** single acute oral dose: 0.22 g PE MPs/kg bw + 0.67 mg BPA/kg bw
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > CAT activity demonstrated a significant increase in the BPA + MPs group relative to the Control (p = 0.007, Cohen's d = 2.04).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-18 · `Polyethylene (PE)` (`POLY:PE`, CAS `9002-88-4`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `e281c327c150ed6a` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 17`)
- **Source:** [PMC13305154](https://europepmc.org/article/PMC/PMC13305154) · Ribas-Taberner MDM et al. (2026), *Nutrients* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `rat` · `endpoint_category`: `neurotoxicity` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** single acute oral dose: 0.22 g PE MPs/kg bw + 0.67 mg BPA/kg bw
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > BDNF expression remained stable in the MPs group (p = 0.814), whereas the BPA + MPs group (reaching 0.68-fold of control values) showed a significant decrease compared with the Control (p = 0.046, Cohen's d = 1.76) and BPA groups (p = 0.046, Cohen's d = 1.11).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-19 · `Polyethylene terephthalate (PET)` (`POLY:PET`, CAS `25038-59-9`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `377f915299df8506` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 37`)
- **Source:** [PMC13366829](https://europepmc.org/article/PMC/PMC13366829) · Khan Z et al. (2026), *BMC Plant Biol* · License: `cc by`
- **Classification:** `evidence_tier`: `unclear` · `organism_group`: `plant_algae` · `endpoint_category`: `oxidative_stress_inflammation` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** PET-MPs exposure
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > A significant decrease in AsA was observed in shoots (- 54%), while roots showed a slight increase (+ 16%), accompanied by a significant accumulation of DHA (+ 319% in shoots; + 112% in roots), compared to non - stressed control (no PET-MPs; Figure. A - D). Consequently, the AsA/DHA ratio were drastically decreased (- 89% in shoots; - 45% in roots), relative to control (no PET-MPs; Fig. 3E - F).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-20 · `Polyethylene terephthalate (PET)` (`POLY:PET`, CAS `25038-59-9`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `b7c5dba63237b841` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 25`)
- **Source:** [PMC13365120](https://europepmc.org/article/PMC/PMC13365120) · Li Z et al. (2026), *Front Pharmacol* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_human` · `endpoint_category`: `oxidative_stress_inflammation` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** LPS + PET-MP treatment
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Compared with the control group, LPS + PET-MP treatment significantly increased the mRNA expression of AKR1A1, MMP1, KCNN4, KIF11, and TK1, whereas INSR expression was significantly decreased.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-21 · `Polypropylene (PP)` (`POLY:PP`, CAS `9003-07-0`, representative polymer CAS) — `no_observed_effect`

- **Edge ID:** `5c33aa4fd1ab7848` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 16`)
- **Source:** [PMC13517389](https://europepmc.org/article/PMC/PMC13517389) · Xu D, Liu Y, Xu D (2026), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `mouse` · `endpoint_category`: `reproductive_developmental` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** PP-MPs oral gavage daily for 5 weeks
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > The wet mass of the uterus (F(1, 7) = 3.650, p = 0.098, η^2p = 0.343), ovary (F(1, 7) = 0.185, p = 0.680, η^2p = 0.026), testis (F(1, 11) = 0.076, p = 0.788, η^2p = 0.007), and seminal vesicle (F(1, 11) = 1.066, p = 0.324, η^2p = 0.088), as well as the concentrations of serum estradiol

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-22 · `Polystyrene (PS)` (`POLY:PS`, CAS `9003-53-6`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `10c0424a94a0b397` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 28`)
- **Source:** [PMC13874749](https://europepmc.org/article/PMC/PMC13874749) · Li X et al. (2026), *Adv Sci (Weinh)* · License: `cc by`
- **Classification:** `evidence_tier`: `human_observational` · `organism_group`: `human` · `endpoint_category`: `gut_microbiome` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** overall: r = 0.26, p = 0.004; CD: r = 0.30, p = 0.004
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > Serum PS was positively correlated with LPS in both the overall population (r = 0.26, p = 0.004) and patients with CD (r = 0.30, p = 0.004), and similar correlations were observed for DAO (overall: r = 0.31, p<0.001; CD: r = 0.35, p<0.001).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-23 · `Polystyrene (PS)` (`POLY:PS`, CAS `9003-53-6`, representative polymer CAS) — `no_observed_effect`

- **Edge ID:** `7887c2ae908268cc` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 13`)
- **Source:** [PMC13854472](https://europepmc.org/article/PMC/PMC13854472) · Rigo GMO et al. (2027), *Environ Toxicol* · License: `cc by`
- **Classification:** `evidence_tier`: `animal` · `organism_group`: `mouse` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `no_observed_effect`
- **Dose / exposure (`dose_a`):** 0.1 mg/day (PS-NP1X) or 1 mg/day (PS-NP10X) for 50 days
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > After exposure, no differences were observed in body weights (Figure 1B, p = 0.322) or epididymis weights (Figure 1C, p = 0.639). Similarly, relative epididymal weight was not altered among the groups (Figure 1D, p = 0.80).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-24 · `Polyvinyl chloride (PVC)` (`POLY:PVC`, CAS `9002-86-2`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `590d154d113c20e2` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 7`)
- **Source:** [PMC11209221](https://europepmc.org/article/PMC/PMC11209221) · Liu C et al. (2024), *Toxics* · License: `cc by`
- **Classification:** `evidence_tier`: `in_vitro` · `organism_group`: `cell_line_human` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 100, 200, 400, 600, and 800 μg/mL for 24 h; cytotoxicity at 200 μg/mL
- **Flags:** `none`
- **Verbatim quote (`quote_a`):**
  > cell viability experiments showed that PVC-MPs significantly induced cytotoxicity at 200 μg/mL in a dose-dependent manner (p-value < 0.05). Overall, the above results indicated that the PVC-MPs adversely affected the BEAS-2B cells.

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 

### RP-25 · `Polyvinyl chloride (PVC)` (`POLY:PVC`, CAS `9002-86-2`, representative polymer CAS) — `adverse_effect`

- **Edge ID:** `d5112e185831b02f` · **Status:** `VERIFIED_CONSENSUS` · **Location:** `results` (`para 21`)
- **Source:** [PMC12147067](https://europepmc.org/article/PMC/PMC12147067) · Dainelli M et al. (2025), *Physiol Plant* · License: `cc by`
- **Classification:** `evidence_tier`: `unclear` · `organism_group`: `plant_algae` · `endpoint_category`: `general_toxicity_mortality` · `direction`: `adverse_effect`
- **Dose / exposure (`dose_a`):** 0.2% and 0.5% (w/w) PVC MPs in soil
- **Flags:** `descriptive_without_p_value`
- **Verbatim quote (`quote_a`):**
  > Conversely, PVC-treated plants showed a reduced rosette area with respect to both control and PET-treated plants, statistically significant 21 days after germination (-11% and -13% reduction in 0.2% and 0.5% PVC samples, respectively, compared to the control).

**Reviewer scoring:**
- [ ] **Q1.** Does `quote_a` support `direction`? `Yes` / `Partial` / `No`
- [ ] **Q2.** Are `evidence_tier` and `organism_group` accurate? `Yes` / `Partial` / `No`
- [ ] **Q3.** Is a material caveat missing (dose, mixture, statistics, or secondary citation)? `No (adequate)` / `Partial` / `Yes (missing caveat)`
- **Notes:** 
