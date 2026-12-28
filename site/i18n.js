/* TraceProof dictionary (EN | PL). Plain language first: say what a reader sees, not how the pipeline names it.
 * Raw audit_scorecard keys from frozen site/data/metadata.json are mapped to public labels.
 */
(function (global) {
  "use strict";

  /* Polish plural: 1 wynik, 2 wyniki, 5 wyników */
  const plForm = (n, one, few, many) => {
    const a = n % 10;
    const b = n % 100;
    if (n === 1) return one;
    return a >= 2 && a <= 4 && (b < 12 || b > 14) ? few : many;
  };

  const en = {
    docTitle: "TraceProof: what studies say about PFAS replacements and microplastics",
    brandHomeAria: "TraceProof, go to the start page",
    langAria: "Language",
    profilesAria: "Project profiles",
    ribbonDefaultRelease: "Public Preview v0.2",
    ribbonMeta: (d)=>"We last checked whether any of these papers had been retracted on "+d+".",
    ribbonLoading: "Loading data…",
    notRecorded: "Not recorded",
    invariantLead: "“No observed effect” does not mean “safe”.",
    invariantBody: "This is a research index, not medical advice or a risk assessment.",
    footerDisclaimer: "The Atlas helps you find studies. It is not medical advice, a hazard classification or an official risk assessment. We list substances by the names used in science, with DTXSID and CAS numbers. Names such as GenX appear in quotes and paper titles, and work in search.",
    footerProfilesLbl: "Follow us",
    profileLabels: {
      github: "GitHub",
      x: "X",
      linkedin: "LinkedIn",
      bluesky: "Bluesky"
    },
    profileSoon: "soon",
    profileReservedTitle: (name) => name + " profile reserved (coming soon)",
    tabBarAria: "Atlas views",
    tabs: {
      overview: "Start",
      matrix: "Atlas",
      compare: "Comparisons",
      cards: "Findings",
      gaps: "Gaps",
      methodology: "Method"
    },
    heroEyebrow: "An open atlas of research on PFAS and microplastics",
    heroTitle: "Open science, quoted word for word.",
    heroSubtitle: "“Forever chemicals” (PFAS) are being replaced by newer ones we know less about. We gather what studies found and show the exact sentence behind every result. A program checks that the sentence is real. AI judges what it means, and can be wrong.",
    ctaExplore: "Explore the Atlas",
    ctaJoin: "How to help",
    kpiAria: "Corpus summary",
    kpiStudies: "studies with findings",
    kpiRecords: "findings, each with its source sentence",
    kpiRecordsSub: (v,a)=>v+" without major caveats, "+a+" with one",
    kpiSubstances: (t)=>"of "+t+" substances we track have findings",
    kpiH2H: "studies tested a replacement and an older PFAS side by side",
    visionHeading: "How a finding gets into the Atlas",
    visionSub: "Followed on one real sentence.",
    visionCards: [
      {
        step: "1",
        title: "We take a published study",
        body: "Only papers anyone can read for free. We skip retracted papers and reviews of other people’s studies."
      },
      {
        step: "2",
        title: "Two AIs read it separately",
        body: "Each looks for the sentence that states the result and judges what it says, without seeing the other’s answer. A finding counts only if both pick it out. If they judge it differently, we mark it as disputed."
      },
      {
        step: "3",
        title: "A program checks the sentence exists",
        body: "AI can make up quotes. So an ordinary program looks for that sentence in the paper, character by character. If it is not there, it does not get in."
      }
    ],
    liveExampleHeading: "Does the replacement behave any differently?",
    liveExampleSub: "A single study that looked at both gives the fairer comparison. Here is one.",
    liveExampleBadge: "One study, one area",
    liveExampleSeeAll: (n)=>"See all "+n+" comparisons",
    liveExampleEmpty: "No comparison is available in this dataset.",
    roadmapHeading: "What is done and what comes next",
    roadmapSub: "Some stages run in parallel.",
    roadmapSteps: [
      {
        num: "1",
        title: "Atlas v0.2",
        status: "Done",
        statusKind: "done",
        body: "Findings on PFAS replacements and microplastics, with data to download."
      },
      {
        num: "2",
        title: "Expert review",
        status: "Starts at launch",
        statusKind: "now",
        body: "We will ask toxicologists to check a sample of findings. The next version depends on what they say."
      },
      {
        num: "3",
        title: "VeraHub",
        status: "In development",
        statusKind: "building",
        body: "A tool that lets volunteers help read papers on their own computers."
      },
      {
        num: "4",
        title: "The next subject",
        status: "Not decided",
        statusKind: "planned",
        body: "The same method can work in other fields. We have not chosen one yet, and suggestions are welcome."
      }
    ],
    joinHeading: "We need your help",
    joinSub: "No toxicologist has reviewed the Atlas yet. Until that happens, treat it as a good starting point, not a verdict.",
    joinCards: {
      reviewers: {
        step: "For toxicologists, researchers and NGOs",
        title: "Review our findings",
        body: "We need people who know the field to tell us where we are wrong. Your comments decide what changes in the next version, and with your consent we will credit you by name.",
        ctaPrimary: "Open the review pack",
        ctaMail: "Email us",
        ctaSecondary: "Discuss on GitHub",
        ways: [
          "Review a pack of 25 findings, about 30–40 minutes",
          "Report a mistake in any finding",
          "Tell us which studies or substances are missing"
        ],
        ctaFallback: "Contact details will appear here at launch"
      },
      agents: {
        step: "For volunteers",
        title: "Help read the next papers",
        body: "Thousands of papers are still unread, and one team will not get through them. We are building VeraHub, where volunteers’ computers and AI agents will share the reading. It is not open to the public yet.",
        ctaPrimary: "Follow progress on GitHub",
        ctaFallback: "In development"
      },
      sponsors: {
        step: "For supporters",
        title: "Keep the project independent",
        body: "The domain, servers and computing time cost money. Support keeps the Atlas free and without ads.",
        policy: "We take no money from makers of chemicals or plastics, or from their lobby groups.",
        ctaPrimary: "Support the project",
        ctaComingSoon: "Opening soon"
      }
    },
    controlsAria: "Atlas filters",
    lblCohort: "Group",
    lblSubstance: "Substance",
    lblMixture: "How it was tested",
    lblStatus: "Agreement between AIs",
    lblDirection: "Result",
    lblSearch: "Search sentences, titles, authors and identifiers",
    searchPlaceholder: "Search quotes, titles, authors, CAS…",
    lblTier: "Evidence from",
    btnMoreFilters: "More filters",
    btnLessFilters: "Fewer filters",
    btnReset: "Clear",
    optCohort: {
      all: "All",
      pfas_replacement: "PFAS replacements",
      legacy_comparator: "Older PFAS",
      micro_nanoplastic: "Microplastics"
    },
    optSubstanceAll: "All substances",
    optMixture: {
      all: "Alone and in mixtures",
      single: "Tested alone",
      mixture: "Tested in a mixture"
    },
    optStatus: {
      consensus_all: "All agreed findings",
      verified_only: "Without major caveats",
      with_disputed: "Include disputed"
    },
    optDirection: {
      all: "All results",
      adverse_effect: "Adverse effect",
      no_observed_effect: "No observed effect (≠ safe)",
      unclear: "Unclear",
      disputed: "Disputed"
    },
    cohorts: {
      pfas_replacement: "PFAS replacement",
      legacy_comparator: "Older PFAS",
      micro_nanoplastic: "Microplastic"
    },
    directions: {
      adverse_effect: "Adverse effect",
      no_observed_effect: "No observed effect (≠ safe)",
      mixed: "Mixed results",
      unclear: "Unclear",
      disputed: "Disputed (models disagree)"
    },
    flags: {
      multiplicity_caveat: "The authors tested many hypotheses at once (FDR/Bonferroni)",
      missing_dose_caveat: "No numeric dose",
      followup_null_caveat: "The next sentence weakens this result (not significant or a wide confidence interval)",
      contrastive_noe_caveat: "The no-effect sentence comes with a reservation",
      sec_heading_no_exposure_term: "Substance named only in the section heading",
      same_paragraph_no_exposure_term: "Substance named in the paragraph, not in this sentence",
      methods_no_exposure_term: "Substance named only in the methods",
      in_silico_or_modeling: "Result from a computer model",
      mixture_component_attribution: "One component of a mixture",
      non_detection_not_toxicological: "Substance not detected (not a toxicity test)",
      combined_results_discussion: "From a section that combines results and discussion",
      descriptive_without_p_value: "No p-value in the sentence"
    },
    organisms: {
      human: "Human",
      mouse: "Mouse",
      rat: "Rat",
      other_mammal: "Other mammal",
      fish: "Fish",
      bird: "Bird",
      amphibian: "Amphibian",
      invertebrate: "Invertebrate",
      plant_algae: "Plant / Algae",
      microorganism: "Microorganism",
      cell_line_human: "Human cell line",
      cell_line_animal: "Animal cell line",
      cell_free_molecular: "Cell-free molecular",
      unclear: "Unspecified organism"
    },
    endpoints: {
      hepatotoxicity: "Liver",
      nephrotoxicity: "Kidneys",
      pulmonary_respiratory: "Lungs and breathing",
      endocrine_disruption: "Hormones",
      reproductive_developmental: "Reproduction and development",
      immunotoxicity: "Immune system",
      neurotoxicity: "Nervous system and behaviour",
      oxidative_stress_inflammation: "Oxidative stress and inflammation",
      cardiovascular_metabolic: "Heart, circulation and metabolism",
      gut_microbiome: "Gut and microbiome",
      carcinogenicity_genotoxicity: "DNA damage and cancer",
      tissue_accumulation_kinetics: "Build-up in the body",
      general_toxicity_mortality: "General toxicity and mortality",
      other_biological: "Other biological effects"
    },
    endpointShort: {
      hepatotoxicity: "Liver",
      nephrotoxicity: "Kidneys",
      pulmonary_respiratory: "Lungs",
      endocrine_disruption: "Hormones",
      reproductive_developmental: "Reprod. & growth",
      immunotoxicity: "Immune system",
      neurotoxicity: "Nervous system",
      oxidative_stress_inflammation: "Oxidative stress",
      cardiovascular_metabolic: "Heart & metab.",
      gut_microbiome: "Gut",
      carcinogenicity_genotoxicity: "DNA & cancer",
      tissue_accumulation_kinetics: "Build-up in body",
      general_toxicity_mortality: "General toxicity",
      other_biological: "Other"
    },
    tiers: {
      human_clinical: {
        label: "People, clinical experiment",
        short: "Clinical",
        cell: "clinical study"
      },
      human_observational: {
        label: "People, observational (association, not cause)",
        short: "People",
        cell: "study in people"
      },
      animal: {
        label: "Animals, experiment",
        short: "Animals",
        cell: "study in animals"
      },
      in_vitro: {
        label: "Cells in the lab",
        short: "Cells",
        cell: "study in cells"
      },
      cell_free: {
        label: "Molecular test without cells",
        short: "Molecular",
        cell: "test without cells"
      },
      in_silico: {
        label: "Computer model",
        short: "Model",
        cell: "computer model"
      },
      unclear: {
        label: "Other, for example plants",
        short: "Other or plants",
        cell: "other"
      }
    },
    ladderHeading: "Evidence from",
    ladderAria: "Filter by type of evidence",
    ladderModelingCombined: "Models",
    matrixHeading: "What was studied and what was found",
    matrixIntroParts: [
      "The number is how many studies we have. Select it to read their sentences. An empty cell means we have no finding, not that there is no effect."
    ],
    legendAdv: "Adverse effect",
    legendMix: "Mixed results",
    legendNoePre: "No observed effect (",
    legendNoePost: ")",
    legendUnc: "Unclear or disputed",
    legendSingle: "Only one study",
    matrixEmptyNoTiers: "Every type of evidence is switched off. Switch at least one back on.",
    matrixEmptyNoMatches: "Nothing matches these filters.",
    matrixColSubstance: "Substance",
    matrixDirUnclearOrDisputed: "Unclear or disputed",
    matrixCellTitle: (s,e,n,r,t,d,one)=>s+", "+e.toLowerCase()+": "+n+(n===1?" study, ":" studies, ")+r+(r===1?" finding. ":" findings. ")+d+". Strongest evidence: "+t+"."+(one?" Only one study.":""),
    drawerEyebrow: "What the studies say",
    drawerSubtitle: (s,r)=>r+(r===1?" sentence":" sentences")+" from "+s+(s===1?" study":" studies"),
    drawerCloseAria: "Close panel",
    compareH2HHeading: "Replacement and older PFAS in one study",
    compareH2HIntroParts: [
      "When one study looks at both, the comparison is fairer, though doses and exposure levels may still differ. Select a result to read its sentence."
    ],
    h2hFiltersAria: "Head-to-head comparison filters",
    lblH2HRep: "Replacement",
    lblH2HLeg: "Older PFAS",
    optH2HRepAll: "All replacements",
    optH2HLegAll: "All older PFAS",
    lblH2HShared: "Same area tested for both",
    h2hEmpty: "No study matches this choice.",
    compareProfileHeading: "Number of studies for each PFAS",
    compareProfileWarnParts: [
      "These counts show how often a substance was studied, not how harmful it is."
    ],
    compareProfileEmpty: "No data.",
    compareProfileHeaders: ["Substance", "Group", "Studies", "With an adverse effect", "With no observed effect", "In people", "In animals", "In cells", "Areas studied"],
    gapsHeading: "What we do not know yet",
    gapsCalloutParts: [
      "A gap means we have no confirmed finding. It does not mean the substance is harmless or that nobody has studied it: many papers sit behind paywalls or are still waiting to be read."
    ],
    gapsHeaders: [
      {
        text: "Substance"
      },
      {
        text: "Published papers",
        num: true,
        title: "Primary studies in Europe PMC under any licence"
      },
      {
        text: "Openly licensed",
        num: true,
        title: "Papers under CC-BY or CC0"
      },
      {
        text: "Read by AI",
        num: true,
        title: "Papers that met our criteria"
      },
      {
        text: "In people"
      },
      {
        text: "In animals"
      },
      {
        text: "In cells"
      }
    ],
    gapsHumanPresent: (n) => "Human consensus present (" + n + " study/ies)",
    gapsNoHuman: "No human studies in OA consensus (animal/in vitro only)",
    gapsZero: "Zero consensus studies in OA corpus",
    cardsHeading: "All findings",
    cardsIntroParts: [
      "Each finding is a sentence copied from a study. A program checked that the sentence is there. An AI judged what it says and read the dose, so those can be wrong."
    ],
    cardsEmpty: "Nothing matches these filters.",
    statusVerified: "Two AIs agree",
    statusAuditOnly: "Two AIs agree, with a caveat",
    statusDisputed: "Disputed: the AIs disagree",
    tagMixture: "Tested in a mixture",
    tagCorrection: "The paper has a published correction",
    tagManuscript: "Author’s version of the paper",
    cardIdTitle: "Permanent link to this finding",
    cardLicensePrefix: "License: ",
    licenseXmlFlags: {
      verified_cc_by: "verified CC-BY",
      verified_cc0: "verified CC0",
      cc_by_third_party_caveat: "CC-BY (third-party content note)"
    },
    factOrganism: "Tested on",
    factSubId: "Substance ID",
    factDose: "Dose or concentration",
    factDoseB: "Dose read by the second AI",
    factParticleSize: "Particle size",
    notReported: "Not given",
    quoteModelBNote: ()=>"The second AI picked a slightly different passage",
    actionEpmc: ()=>"Open the study",
    actionChallenge: "Report a mistake",
    provSummary: "Technical details",
    pageAll: (t)=>t+(t===1?" finding":" findings"),
    pageRange: (a,b,t)=>a+"–"+b+" of "+t+" findings",
    pagePrev: "Previous",
    pageNext: "Next",
    dlActivePrefix: "You opened a link to finding ",
    dlClear: "Show all",
    dlHidden: ()=>"This finding exists, but your filters hide it. Clear the filters to see it.",
    dlNotFound: (id)=>"There is no finding "+id+" in this version.",
    subBannerShowAll: "Back to all substances",
    methHeading: "Method and quality",
    methSub: "The short version is at the top. Full tables for specialists are below.",
    methFlowSteps: [
      {
        num: "1",
        title: "Choosing papers",
        body: "We download full texts under CC-BY or CC0 licences from Europe PMC. We leave out retracted papers and systematic reviews."
      },
      {
        num: "2",
        title: "Two separate readings",
        body: "Two different, publicly available AI models read the Results section. If results and discussion share one section, the finding gets a caveat."
      },
      {
        num: "3",
        title: "Checking by program",
        body: "The program compares each sentence with the source, character by character, and accepts only substances from a closed list."
      },
      {
        num: "4",
        title: "Corrections",
        body: "Every finding has a permanent number and a link to its study. Confirmed mistakes are removed and written down."
      }
    ],
    methQualityCards: {
      screenedLbl: "papers screened",
      screenedNote: (p,s)=>p+" met the basic criteria, but about half of those do not study harm, only for example how much of a substance is in water. "+s+" papers have a finding in the Atlas: both AIs picked the same passage in them and judged it the same way.",
      auditLbl: "findings in a sample were fully correct",
      auditOf: (a,n)=>a+" of "+n,
      auditNote: (border,hard,lo,hi)=>border+" more were partly correct, for example with the wrong type of study. "+hard+" were wrong and we removed them. The sample is small, so treat this as an estimate: the true share of fully correct findings could be anywhere from "+lo+" to "+hi+"%. AI helped with this check, and no expert has confirmed it yet.",
      safeLbl: "substances labelled “safe”",
      safeNote: "The program blocks that label (no_observed_effect != safe).",
      retractLbl: "papers checked for retraction",
      retractNote: (d)=>"We look them up in Europe PMC and remove any that were retracted. Last checked on "+d+"."
    },
    dlStripTitle: "Download the data",
    dlStripSub: "All findings with sentences, sources and authors. CC-BY 4.0 licence.",
    dlJsonl: "JSONL, complete",
    dlEdgesCsv: "CSV, findings",
    dlRollupCsv: "CSV, studies",
    dlMetadata: "JSON, metadata",
    expertAccAuditTitle: "For specialists: audit results and types of errors",
    expertAccFunnelTitle: "For specialists: how many papers remained after each stage",
    expertAccProvTitle: "For specialists: models, versions, limitations and corrections",
    methColStage: "Stage",
    methColCount: "Count",
    methFunnelRows: [
      "Open-access XML articles fetched (Europe PMC CC-BY/CC0, SRC:MED)",
      "Passed deterministic sieve (open license, non-retracted primary research, Results section, target substance)",
      "Blindly extracted by 2 independent open-weight model families",
      "VERIFIED_CONSENSUS (2-model exact match, Results only, zero blocking caveat flags; transparency badges may still appear)",
      "CONSENSUS_AUDIT_ONLY (2-model match with caveat flag, combined Results & Discussion, or published erratum)",
      "DISPUTED (2 models disagree on direction — never auto-promoted)",
      "SINGLE_MODEL (extracted by 1 model only — excluded from public consensus)",
      "AUDIT_REJECTED (hard errors removed after audit)"
    ],
    methProvHeading: "Pipeline Provenance & Cryptographic Integrity",
    methProvRelease: (rel, gen) => "Release: " + rel + " (generated " + gen + ")",
    methProvRecheck: (d)=>"Last retraction check in Europe PMC: "+d,
    methProvModels: (mp) => "Models (blind independent families): " + mp,
    methProvVersions: (sv, vv, val, nv) => "Versions: schema " + sv + " · vocab " + vv + " · validator " + val + " · normalizer " + nv,
    methProvPrompt: (sha) => "System prompt SHA-256: " + sha,
    methProvLicense: "Licensing: Data CC-BY 4.0 (with source author attribution) · Code MIT",
    methScorecardWarnLead: "Model agreement != scientific accuracy: ",
    methScorecardWarnBody: "Dual-model consensus filters extraction noise, but both models can share correlated errors. Metrics below come from pooled random and targeted AI-assisted audits (awaiting independent external toxicological peer review).",
    methScorecardHeaders: ["Audit Slice / Direction", "Audited (n)", "Strictly OK", "OK + Borderline", "Hard Errors", "Strict Precision (95% Wilson CI)", "OK+Borderline (95% Wilson CI)"],
    methTaxHeading: "Rejection & Error Taxonomy (Removed as AUDIT_REJECTED)",
    methTaxHeaders: ["Error Category", "Count", "Deterministic Mitigation"],
    scorecardLabels: {
      "adverse_effect (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "Adverse effect (pooled random & targeted AI-assisted audits, 4 rounds)",
      "no_observed_effect (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "No observed effect (pooled random & targeted AI-assisted audits, 4 rounds)",
      "unclear (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "Unclear / non-monotonic (pooled random & targeted AI-assisted audits, 4 rounds)",
      "ALL PROMOTED CONSENSUS (M3 + M5 + Stage 1a + Stage 2a G4)": "All promoted consensus records (pooled random & targeted, AI-assisted)",
      "Stage 2a+ G4 White-Spot Delta only (n=25, Validator v2.0.0)": "Latest targeted coverage wave only (n=25, Validator v2.0.0, AI-assisted)"
    },
    scorecardFallbackLabel: "Audited consensus slice (AI-assisted)",
    rejectionCategories: {
      "Secondary TK-RPF modeling reanalysis misclassified as primary animal/rat study (PMC9320915 P39)": "Secondary modeling reanalysis (TK-RPF) misclassified as a primary rat experiment (PMC9320915)",
      "Systematic review mislabeled as research-article in PMC XML (PMC12209754 — secondary citation leak)": "Systematic review mislabeled as a primary research article in PMC XML (PMC12209754)",
      "Non-quote substance anchor without exposure term in quote (PMC13723744 P14)": "Substance anchored outside the quote without an exposure reference inside the quote (PMC13723744)",
      "Follow-up sentence 'not statistically significant' after adverse_effect quote (PMC13287238 P15)": "Follow-up sentence stating 'not statistically significant' immediately after an adverse_effect quote (PMC13287238)",
      "Contrastive failed-rescue quote misclassified as no_observed_effect (PMC10560979 P15)": "Contrastive failed-rescue finding misclassified as no_observed_effect (PMC10560979)"
    },
    rejectionMitigations: {
      "Auto-caught deterministically by Validator v2.0.0 (in_silico_or_modeling) & all 7 edges preserved as AUDIT_REJECTED.": "Caught automatically by Validator v2.0.0 (in_silico_or_modeling); all 7 records kept as AUDIT_REJECTED.",
      "Blocked deterministically via D2 title review guard (REJECT_TITLE_REVIEW_RE); 3 edges purged.": "Blocked automatically by the systematic-review title guard; 3 records purged.",
      "Caught deterministically by Validator v1.0.0 Rule 1 (*_no_exposure_term) & marked AUDIT_REJECTED.": "Caught automatically by the quote exposure-term guard and marked AUDIT_REJECTED.",
      "Caught deterministically by Validator v1.0.0 Rule 2a (followup_null_caveat) & marked AUDIT_REJECTED.": "Caught automatically by the follow-up non-significance guard and marked AUDIT_REJECTED.",
      "Caught deterministically by Validator v1.0.0 Rule 2b (contrastive_noe_caveat) & marked AUDIT_REJECTED.": "Caught automatically by the contrastive NOE guard and marked AUDIT_REJECTED."
    },
    methScorecardMissing: "Cumulative audit scorecard JSON not attached to this build.",
    methLimHeading: (rel) => "Explicit Limitations of " + rel,
    methLimItems: [
      "External human toxicological peer review has not yet been completed: all audit numbers above are AI-assisted (and benchmark Gold Sets are partially in-sample regression gates, not generalization estimates).",
      "No formal Risk-of-Bias scoring (e.g., OHAT or ToxRTool) is performed in this preview; study quality must be appraised in the original publication.",
      "No dose unit harmonization or human extrapolation is computed; doses are preserved verbatim as reported by the authors.",
      "Open-access coverage bias: only CC-BY / CC0 articles in Europe PMC (SRC:MED) are extracted. Paywalled literature is quantified only as an aggregate denominator in the Corpus Gaps tab.",
      "Observational human studies measure statistical association, never causation, and remain subject to confounding and multiple-testing caveats.",
      "Microplastics / nanoplastics coverage reflects targeted open-access waves rather than exhaustive indexing; dedicated terrestrial plant / ecotoxicity tiering is planned for v2.1 after schema review."
    ],
    methCorrHeading: "Corrections, Retractions & Challenge Policy",
    methCorrItems: [
      "Before every release we check Europe PMC again for retractions and remove any retracted papers.",
      "Papers with a published correction always carry a visible caveat.",
      "Every finding has a permanent number you can quote in a report. Confirmed mistakes are permanently marked AUDIT_REJECTED and recorded in CORRECTIONS.md."
    ],
    footerProv: (r,d)=>"TraceProof "+r+", data from "+d,
    footerLicense: "Data: CC-BY 4.0. Code: MIT. Source of papers: Europe PMC.",
    loadError: (msg) => "Failed to load data/atlas.json (" + msg + "). Serve site/ over HTTP (e.g., python -m http.server 8000 --bind 127.0.0.1 -d site).",
    finderLabel: "What do you want to look up?",
    finderPlaceholder: "Substance, CAS number or keyword",
    finderStudies: (n) => n === 0 ? "no findings yet" : n + (n === 1 ? " study" : " studies"),
    finderFullText: (q) => "Search all findings for “" + q + "”",
    finderTry: "Try",
    fieldAria: "Map of all consensus findings, grouped by substance. The same data is available as a table in the Atlas tab.",
    fieldHint: "Each dot is one finding. A bigger cluster has been studied more; it is not more dangerous. Studies also report effects more often than their absence, so this is not a tally of harm.",
    fieldLegend: {
      adverse_effect: "Adverse effect",
      no_observed_effect: "No observed effect",
      unclear: "Unclear"
    },
    fieldCaption: (label, studies, a, n, u) => label + ": " + studies + (studies === 1 ? " study" : " studies") + ". " + a + " adverse, " + n + " no observed effect, " + u + " unclear.",
    fieldGroups: {
      pfas_replacement: "PFAS replacements",
      legacy_comparator: "Older PFAS",
      micro_nanoplastic: "Micro- and nanoplastics"
    },
    checkHeading: "Try it: what does this sentence say?",
    checkSub: "This is the call the AIs make thousands of times. The sentence comes from a real study.",
    checkQuestion: (s,e)=>"What does this sentence say about "+s+"? Area: "+e.toLowerCase()+".",
    checkOptions: {
      adverse_effect: "An adverse effect",
      no_observed_effect: "No observed effect",
      unclear: "It is unclear"
    },
    checkSame: "You and the Atlas read it the same way.",
    checkDiffers: "The Atlas reads it differently.",
    checkAtlasSays: "Atlas entry: ",
    checkDiffersHelp: "One of the two may be wrong. Open the study to see the sentence in context.",
    checkOpenSource: "Read it in the paper",
    checkOpenFinding: "Open this finding",
    checkNext: "Next sentence",
    checkSkip: "Skip",
    checkPrivacy: "This is only a demonstration. Your answers are not saved.",
    chipRemove: (t) => "Remove filter " + t,
    profileEyebrow: "Substance profile",
    profileFindings: "What the findings say",
    profileEvidence: "Where the evidence comes from",
    profileTiers: {
      human: "People",
      animal: "Animals",
      cells: "Cells",
      other: "Other / unclear"
    },
    profileStudies: (s,r)=>r+(r===1?" finding":" findings")+" from "+s+(s===1?" study":" studies"),
    profileNone: "We have no findings on this substance yet. That says something about the open literature and our search, and nothing about whether the substance is harmful.",
    profileNoHuman: "No study in people among these findings.",
    profileReadAll: "Read all findings",
    h2hEndpointCol: "Area",
    h2hRepCol: "Replacement",
    h2hLegCol: "Older PFAS",
    h2hNotTested: "no finding",
    h2hShowSingle: (n) => "Show " + n + (n === 1 ? " area" : " areas") + " reported for one side only",
    gapsStats: [
      (n,t)=>"of "+t+" replacements and plastics have no finding from people",
      ()=>"have no finding at all yet",
      ()=>"have at least one study in people"
    ],
    gapsNone: "none",
    factEvidence: "Type of evidence",
    factStatus: "Agreement",
    actionCopy: "Copy quote and source",
    actionCopied: "Copied",
    actionCopyFailed: "Copying is blocked in this browser",
    headerCta: "Help us",
    heroMark: "word for word",
    kpiSubstancesLink: "What about the rest?",
    checkScore: (n,k)=>"Read: "+n+". Same reading as the Atlas: "+k+".",
    checkReport: "Report this difference",
    reachHeading: (n)=>n+" papers screened. Thousands to go.",
    reachSub: "Each square is one paper we have already screened.",
    reachLegend: [
      (n)=>[n," papers have a finding in the Atlas, because both AIs agreed on a sentence about effects"],
      (n)=>[n," fit our criteria but have no finding. More than half of them do not study harm at all, only for example how much of a substance is in water. In the rest, the AIs did not agree on a sentence or the program rejected it"],
      (n)=>[n," did not fit, for example because they reviewed other studies or covered a different substance"]
    ],
    reachGoal: (n)=>"The goal is every open study on PFAS and microplastics. A single Europe PMC search on the toxicity of microplastics returns more than "+n+" openly licensed papers.",
    reachCta: "See how to help",
    reachAria: "Squares showing how many papers were screened and how many gave findings",
    visionReader: (n)=>"AI "+n,
    visionMatch: (n)=>"All "+n+" characters match the paper",
    visionLimit: "What this does not guarantee: both AIs can misjudge a sentence in the same way, and a change seen in cells or animals does not have to mean illness in people. That is why we need experts.",
    visionLimitCta: "See how to help",
    faqHeading: "Questions people ask",
    faqItems: (d)=>[
  ["What are PFAS, and what are “replacements”?","PFAS are a large family of fluorine compounds used in things like non-stick coatings and water-repellent fabrics. They break down very slowly. Some older ones have been restricted, so industry turned to newer, similar compounds. Those are what we call replacements."],
  ["If no effect was observed, is the substance safe?","No. It only means that one study, under its own conditions, did not see an effect. The Atlas never calls a substance safe."],
  ["Why do only "+d.withFindings+" of "+d.tracked+" substances have findings?","For the others we have not yet found a sentence that meets every condition: an open paper, a clearly stated result, and two AIs that agree. It does not mean nobody has studied them."],
  ["Are two AIs enough?", "They help catch random slips, but not a sentence both misread in the same way. In a sample of " + d.auditN + " findings, " + d.auditStrict + " were fully correct, " + d.auditBorder + " partly correct and " + d.auditHard + " wrong, and we removed those. AI helped with that check too, which is why we need independent experts."],
  ["What does “dose or concentration” mean?","How much of the substance animals or cells were given, or what level was measured in people. An AI copied the value from the paper in its original units. “μM” means micromoles per litre."],
  ["Can I use this data?","Yes, also commercially, as long as you credit the source (CC-BY 4.0 licence). The files are in the Method tab."]],
    resultCount: (r,s)=>r+(r===1?" finding":" findings")+" from "+s+(s===1?" study":" studies"),
    showMoreSubstances: (n)=>"Show "+n+" more",
    showFewer: "Show fewer",
    drawerStudy: (i,n)=>"Study "+i+" of "+n,
    profileAreas: "What was studied",
    profileAreasHint: "Each dot is one finding. Select a row to read it.",
    h2hShowMore: (n)=>"Show "+n+" more studies",
    gapsZeroHeading: (n)=>"No findings yet: "+n+" substances",
    gapsZeroNote: "The number next to a name is how many papers mention it in Europe PMC.",
    cardOpen: "Read more",
    hintDose: "How much of the substance animals or cells were given, or what level was measured in people. An AI copied it from the paper, in the original units.",
    hintStatus: "Two AIs read the paper separately. A caveat means something needs a closer look, for example the sentence comes from a section that mixes results with discussion.",
    hintEvidence: "Studies in people say most about people, but they usually show an association, not a cause. Studies in animals and cells show what can happen under set conditions.",
    hintAria: (t)=>"What does “"+t+"” mean?",
    footerAtlas: "Atlas",
    footerHelp: "Get involved",
    footerData: "Download the data",
    footerSupport: "Support the project",
    judgeHeading: "How the AIs decide what a sentence says",
    judgeSub: "Both AIs follow the same written rules and choose one of three answers. This is the most important step, and the one most likely to go wrong.",
    judgeRules: {
      adverse_effect: "The study found a change for the worse, for example damaged cells, weaker immunity or a higher risk of disease.",
      no_observed_effect: "The researchers looked for a specific effect and did not find one under the conditions they tested. It does not mean the substance is safe.",
      unclear: "Something changed, but it is not clear that it was for the worse. This includes changes that look beneficial, because one such result proves nothing about safety."
    },
    judgeExample: "From the Atlas",
    footerReview: "Review our findings",
    skipLink: "Skip to content",
    notABalance: "This is not a harm score. Studies report effects more often than their absence.",
    caveatShort: "With a caveat",
    caveatMultiplicity: "May not be significant after correction",
    legendCaveat: "Only findings with a caveat",
    legendIcon: "Strongest type of evidence, with its number of studies",
    quoteLangNote: "",
    profileCompareRep: "Compare with older PFAS",
    profileCompareLeg: "Compare with replacements",
    gapsFootnote: "The columns come from separate searches, so they do not have to add up. * We read more papers than this search finds, because the substance also appears in papers fetched for other topics.",
    aboutHeading: "Who is behind this",
    aboutText: [
      "TraceProof is an after-work experiment.",
      "It started with a question: can many ordinary people help explain and verify knowledge on difficult, specialist subjects? After some searching I decided to begin with the chemicals that are replacing restricted PFAS. I would like this to be the start of explaining, verifying and bringing together scattered knowledge, not only on this subject, for everyone’s benefit.",
      "I am not a toxicologist. If you are, and you spot nonsense here, write to me. Welcome to v0.2!",
      "And no, I have no professional or financial ties to the chemical or plastics industry. I’m in IT."
    ],
    citeHeading: "How to cite",
    citeText: (r,d,u)=>"TraceProof, "+r+", data from "+d+". DOI: 10.5281/zenodo.25730747. "+u,
    citeCopy: "Copy citation",
    citeNote: "Numbers describe the papers we have screened, not the whole literature. To cite a result, cite the original study."
  };

  const pl = {
    docTitle: "TraceProof: co badania mówią o zamiennikach PFAS i mikroplastiku",
    brandHomeAria: "TraceProof, przejdź na stronę startową",
    langAria: "Język interfejsu",
    profilesAria: "Profile projektu",
    ribbonDefaultRelease: "Public Preview v0.2",
    ribbonMeta: (d)=>"Ostatnio sprawdziliśmy, czy którejś z tych prac nie wycofano: "+d+".",
    ribbonLoading: "Wczytywanie danych…",
    notRecorded: "Brak zapisu",
    invariantLead: "„Nie zaobserwowano efektu” nie znaczy „bezpieczne”.",
    invariantBody: "To indeks badań, nie porada medyczna ani ocena ryzyka.",
    footerDisclaimer: "Atlas pomaga znaleźć badania. Nie jest poradą medyczną, klasyfikacją zagrożeń ani urzędową oceną ryzyka. Substancje podajemy pod nazwami używanymi w nauce oraz numerami DTXSID i CAS. Nazwy takie jak GenX pojawiają się w cytatach i tytułach prac oraz działają w wyszukiwarce.",
    footerProfilesLbl: "Obserwuj nas",
    profileLabels: {
      github: "GitHub",
      x: "X",
      linkedin: "LinkedIn",
      bluesky: "Bluesky"
    },
    profileSoon: "wkrótce",
    profileReservedTitle: (name) => "Profil " + name + " — miejsce zarezerwowane (wkrótce)",
    tabBarAria: "Widoki Atlasu",
    tabs: {
      overview: "Start",
      matrix: "Atlas",
      compare: "Porównania",
      cards: "Wyniki",
      gaps: "Białe plamy",
      methodology: "Metoda"
    },
    heroEyebrow: "Otwarty atlas badań o PFAS i mikroplastiku",
    heroTitle: "Otwarta nauka, cytowana słowo w słowo.",
    heroSubtitle: "„Wieczne chemikalia” (PFAS) zastępuje się nowszymi, o których wiemy mniej. Zbieramy, co wykazały badania, i przy każdym wyniku pokazujemy dokładne zdanie z publikacji. To, że zdanie istnieje, sprawdza program. To, co znaczy, ocenia AI i może się mylić.",
    ctaExplore: "Przeglądaj Atlas",
    ctaJoin: "Jak pomóc",
    kpiAria: "Podsumowanie bazy",
    kpiStudies: "badania z wynikami w Atlasie",
    kpiRecords: "wyników, każdy ze zdaniem z publikacji",
    kpiRecordsSub: (v,a)=>v+" bez istotnych zastrzeżeń, "+a+" z zastrzeżeniem",
    kpiSubstances: (t)=>"z "+t+" śledzonych substancji ma już wyniki",
    kpiH2H: "badania sprawdziły zamiennik i starszy PFAS obok siebie",
    visionHeading: "Skąd się bierze wynik w Atlasie",
    visionSub: "Na przykładzie jednego prawdziwego zdania.",
    visionCards: [
      {
        step: "1",
        title: "Bierzemy opublikowane badanie",
        body: "Tylko prace, które każdy może przeczytać za darmo. Pomijamy prace wycofane i przeglądy cudzych badań."
      },
      {
        step: "2",
        title: "Dwie AI czytają je osobno",
        body: "Każda szuka zdania, które podaje wynik, i ocenia, co z niego wynika. Nie widzi odpowiedzi drugiej. Wynik liczy się tylko wtedy, gdy wskażą go obie. Gdy ocenią go różnie, oznaczamy go jako sporny."
      },
      {
        step: "3",
        title: "Program sprawdza, czy to zdanie istnieje",
        body: "AI potrafi zmyślić cytat. Dlatego zwykły program szuka tego zdania w pracy, znak po znaku. Jeśli go tam nie ma, wynik odpada."
      }
    ],
    liveExampleHeading: "Czy zamiennik wypada inaczej?",
    liveExampleSub: "Najuczciwiej porównać substancje, które zbadano w tej samej pracy. Oto przykład.",
    liveExampleBadge: "Jedno badanie, jeden obszar",
    liveExampleSeeAll: (n)=>"Zobacz wszystkie porównania ("+n+")",
    liveExampleEmpty: "W tych danych nie ma porównania.",
    roadmapHeading: "Co już jest i co dalej",
    roadmapSub: "Część etapów biegnie równolegle.",
    roadmapSteps: [
      {
        num: "1",
        title: "Atlas v0.2",
        status: "Gotowe",
        statusKind: "done",
        body: "Wyniki o zamiennikach PFAS i mikroplastiku oraz dane do pobrania."
      },
      {
        num: "2",
        title: "Recenzja ekspertów",
        status: "Rusza z premierą",
        statusKind: "now",
        body: "Poprosimy toksykologów o sprawdzenie próbki wyników. Od ich uwag zależy następna wersja."
      },
      {
        num: "3",
        title: "VeraHub",
        status: "W budowie",
        statusKind: "building",
        body: "Narzędzie, dzięki któremu ochotnicy pomogą czytać prace na własnych komputerach."
      },
      {
        num: "4",
        title: "Następny temat",
        status: "Do ustalenia",
        statusKind: "planned",
        body: "Ta sama metoda może działać w innych dziedzinach. Jeszcze żadnej nie wybraliśmy i chętnie poznamy propozycje."
      }
    ],
    joinHeading: "Potrzebujemy Twojej pomocy",
    joinSub: "Atlasu nie ocenił jeszcze żaden toksykolog. Dopóki to się nie zmieni, jest dobrym punktem wyjścia, a nie wyrocznią.",
    joinCards: {
      reviewers: {
        step: "Dla toksykologów, badaczy i organizacji",
        title: "Zrecenzuj nasze wyniki",
        body: "Potrzebujemy ludzi, którzy znają się na rzeczy i powiedzą, gdzie się mylimy. Od Twoich uwag zależy, co zmienimy w następnej wersji. Jeśli się zgodzisz, wymienimy Cię z nazwiska.",
        ctaPrimary: "Otwórz pakiet do recenzji",
        ctaMail: "Napisz e-mail",
        ctaSecondary: "Porozmawiaj na GitHubie",
        ways: [
          "Oceń pakiet 25 wyników, około 30–40 minut",
          "Zgłoś błąd w dowolnym wyniku",
          "Podpowiedz, jakich badań lub substancji brakuje"
        ],
        ctaFallback: "Kontakt pojawi się tu razem z premierą"
      },
      agents: {
        step: "Dla ochotników",
        title: "Pomóż przeczytać kolejne prace",
        body: "Zostały tysiące nieprzeczytanych prac i sami im nie podołamy. Budujemy VeraHub, w którym podzielą się nimi komputery i agenci AI ochotników. Nie jest jeszcze publicznie dostępny.",
        ctaPrimary: "Śledź postępy na GitHubie",
        ctaFallback: "W budowie"
      },
      sponsors: {
        step: "Dla wspierających",
        title: "Pomóż zachować niezależność",
        body: "Domena, serwery i obliczenia kosztują. Dzięki wsparciu Atlas pozostaje darmowy i bez reklam.",
        policy: "Nie bierzemy pieniędzy od producentów chemikaliów i tworzyw ani od ich lobbystów.",
        ctaPrimary: "Wesprzyj projekt",
        ctaComingSoon: "Wkrótce"
      }
    },
    controlsAria: "Filtry Atlasu",
    lblCohort: "Grupa",
    lblSubstance: "Substancja",
    lblMixture: "Jak badano",
    lblStatus: "Zgodność ocen AI",
    lblDirection: "Wynik",
    lblSearch: "Szukaj w zdaniach, tytułach, autorach i identyfikatorach",
    searchPlaceholder: "Szukaj w zdaniach, tytułach, autorach…",
    lblTier: "Rodzaj badań",
    btnMoreFilters: "Więcej filtrów",
    btnLessFilters: "Mniej filtrów",
    btnReset: "Wyczyść",
    optCohort: {
      all: "Wszystkie",
      pfas_replacement: "Zamienniki PFAS",
      legacy_comparator: "Starsze PFAS",
      micro_nanoplastic: "Mikroplastik"
    },
    optSubstanceAll: "Wszystkie substancje",
    optMixture: {
      all: "Osobno i w mieszaninach",
      single: "Badana osobno",
      mixture: "Badana w mieszaninie"
    },
    optStatus: {
      consensus_all: "Wszystkie zgodne wyniki",
      verified_only: "Bez istotnych zastrzeżeń",
      with_disputed: "Także sporne"
    },
    optDirection: {
      all: "Wszystkie wyniki",
      adverse_effect: "Efekt szkodliwy",
      no_observed_effect: "Nie zaobserwowano efektu (≠ bezpieczne)",
      unclear: "Niejednoznaczne",
      disputed: "Sporne"
    },
    cohorts: {
      pfas_replacement: "Zamiennik PFAS",
      legacy_comparator: "Starszy PFAS",
      micro_nanoplastic: "Mikroplastik"
    },
    directions: {
      adverse_effect: "Efekt szkodliwy",
      no_observed_effect: "Nie zaobserwowano efektu (≠ bezpieczne)",
      mixed: "Wyniki mieszane",
      unclear: "Niejednoznaczne",
      disputed: "Sporne (modele się różnią)"
    },
    flags: {
      multiplicity_caveat: "Autorzy testowali wiele hipotez naraz (FDR/Bonferroni)",
      missing_dose_caveat: "Brak liczbowej dawki",
      followup_null_caveat: "Następne zdanie osłabia wynik (brak istotności lub szeroki przedział ufności)",
      contrastive_noe_caveat: "Zdanie o braku efektu zawiera zastrzeżenie",
      sec_heading_no_exposure_term: "Substancja nazwana tylko w nagłówku sekcji",
      same_paragraph_no_exposure_term: "Substancja nazwana w akapicie, nie w tym zdaniu",
      methods_no_exposure_term: "Substancja nazwana tylko w opisie metod",
      in_silico_or_modeling: "Wynik z modelu komputerowego",
      mixture_component_attribution: "Składnik mieszaniny",
      non_detection_not_toxicological: "Nie wykryto substancji (to nie test szkodliwości)",
      combined_results_discussion: "Zdanie z sekcji łączącej wyniki z dyskusją",
      descriptive_without_p_value: "W zdaniu nie ma wartości p"
    },
    organisms: {
      human: "ludziach",
      mouse: "myszach",
      rat: "szczurach",
      other_mammal: "innych ssakach",
      fish: "rybach",
      bird: "ptakach",
      amphibian: "płazach",
      invertebrate: "bezkręgowcach",
      plant_algae: "roślinach lub glonach",
      microorganism: "mikroorganizmach",
      cell_line_human: "komórkach ludzkich",
      cell_line_animal: "komórkach zwierzęcych",
      cell_free_molecular: "cząsteczkach, bez komórek",
      unclear: "nieokreślonym organizmie"
    },
    endpoints: {
      hepatotoxicity: "Wątroba",
      nephrotoxicity: "Nerki",
      pulmonary_respiratory: "Płuca i oddychanie",
      endocrine_disruption: "Hormony",
      reproductive_developmental: "Rozrodczość i rozwój",
      immunotoxicity: "Odporność",
      neurotoxicity: "Układ nerwowy i zachowanie",
      oxidative_stress_inflammation: "Stres oksydacyjny i stany zapalne",
      cardiovascular_metabolic: "Serce, krążenie i metabolizm",
      gut_microbiome: "Jelita i mikrobiom",
      carcinogenicity_genotoxicity: "Uszkodzenia DNA i nowotwory",
      tissue_accumulation_kinetics: "Gromadzenie się w organizmie",
      general_toxicity_mortality: "Ogólna toksyczność i śmiertelność",
      other_biological: "Inne skutki biologiczne"
    },
    endpointShort: {
      hepatotoxicity: "Wątroba",
      nephrotoxicity: "Nerki",
      pulmonary_respiratory: "Płuca",
      endocrine_disruption: "Hormony",
      reproductive_developmental: "Rozród i rozwój",
      immunotoxicity: "Odporność",
      neurotoxicity: "Układ nerwowy",
      oxidative_stress_inflammation: "Stres oksyd.",
      cardiovascular_metabolic: "Serce i metab.",
      gut_microbiome: "Jelita",
      carcinogenicity_genotoxicity: "DNA i nowotwory",
      tissue_accumulation_kinetics: "Kumulacja",
      general_toxicity_mortality: "Ogólna toks.",
      other_biological: "Inne"
    },
    tiers: {
      human_clinical: {
        label: "Ludzie, badanie kliniczne",
        short: "Kliniczne",
        cell: "badanie kliniczne"
      },
      human_observational: {
        label: "Ludzie, badanie obserwacyjne (związek, nie przyczyna)",
        short: "Ludzie",
        cell: "badanie na ludziach"
      },
      animal: {
        label: "Zwierzęta, eksperyment",
        short: "Zwierzęta",
        cell: "badanie na zwierzętach"
      },
      in_vitro: {
        label: "Komórki w laboratorium",
        short: "Komórki",
        cell: "badanie na komórkach"
      },
      cell_free: {
        label: "Test molekularny bez komórek",
        short: "Molekularne",
        cell: "test bez komórek"
      },
      in_silico: {
        label: "Model komputerowy",
        short: "Model",
        cell: "model komputerowy"
      },
      unclear: {
        label: "Inne, na przykład rośliny",
        short: "Inne lub rośliny",
        cell: "inne"
      }
    },
    ladderHeading: "Rodzaj badań",
    ladderAria: "Filtr rodzaju badań",
    ladderModelingCombined: "Modele",
    matrixHeading: "Co zbadano i co wykazano",
    matrixIntroParts: [
      "Liczba mówi, ile mamy badań. Wybierz ją, aby przeczytać zdania z tych badań. Puste pole oznacza, że nie mamy wyniku, a nie że nie ma efektu."
    ],
    legendAdv: "Efekt szkodliwy",
    legendMix: "Wyniki mieszane",
    legendNoePre: "Nie zaobserwowano efektu (",
    legendNoePost: ")",
    legendUnc: "Niejednoznaczne lub sporne",
    legendSingle: "Tylko jedno badanie",
    matrixEmptyNoTiers: "Wszystkie rodzaje badań są wyłączone. Włącz co najmniej jeden.",
    matrixEmptyNoMatches: "Nic nie pasuje do tych filtrów.",
    matrixColSubstance: "Substancja",
    matrixDirUnclearOrDisputed: "Niejednoznaczne lub sporne",
    matrixCellTitle: (s,e,n,r,t,d,one)=>s+", "+e.toLowerCase()+": "+n+" "+plForm(n,"badanie","badania","badań")+", "+r+" "+plForm(r,"wynik","wyniki","wyników")+". "+d+". Najmocniejszy dowód: "+t+"."+(one?" Tylko jedno badanie.":""),
    drawerEyebrow: "Co mówią badania",
    drawerSubtitle: (s,r)=>r+" "+plForm(r,"zdanie","zdania","zdań")+" z "+s+" "+(s===1?"badania":"badań"),
    drawerCloseAria: "Zamknij panel",
    compareH2HHeading: "Zamiennik i starszy PFAS w jednym badaniu",
    compareH2HIntroParts: [
      "Gdy jedno badanie obejmuje obie substancje, porównanie jest uczciwsze, choć dawki i stężenia mogą się różnić. Wybierz wynik, aby przeczytać zdanie."
    ],
    h2hFiltersAria: "Filtry porównań bezpośrednich",
    lblH2HRep: "Zamiennik",
    lblH2HLeg: "Starszy PFAS",
    optH2HRepAll: "Wszystkie zamienniki",
    optH2HLegAll: "Wszystkie starsze PFAS",
    lblH2HShared: "Ten sam obszar u obu",
    h2hEmpty: "Żadne badanie nie pasuje do tego wyboru.",
    compareProfileHeading: "Ile badań ma każdy PFAS",
    compareProfileWarnParts: [
      "Te liczby mówią, jak często substancję badano, a nie jak bardzo szkodzi."
    ],
    compareProfileEmpty: "Brak danych.",
    compareProfileHeaders: ["Substancja", "Grupa", "Badania", "Z efektem szkodliwym", "Bez zaobserwowanego efektu", "Na ludziach", "Na zwierzętach", "Na komórkach", "Zbadane obszary"],
    gapsHeading: "Czego jeszcze nie wiemy",
    gapsCalloutParts: [
      "Biała plama oznacza, że nie mamy potwierdzonego wyniku. Nie oznacza, że substancja jest nieszkodliwa ani że nikt jej nie badał: wiele prac jest płatnych albo czeka na przeczytanie."
    ],
    gapsHeaders: [
      {
        text: "Substancja"
      },
      {
        text: "Opublikowane prace",
        num: true,
        title: "Badania w Europe PMC na dowolnej licencji"
      },
      {
        text: "Na otwartej licencji",
        num: true,
        title: "Prace na licencji CC-BY lub CC0"
      },
      {
        text: "Przeczytane przez AI",
        num: true,
        title: "Prace, które spełniły kryteria"
      },
      {
        text: "Na ludziach"
      },
      {
        text: "Na zwierzętach"
      },
      {
        text: "Na komórkach"
      }
    ],
    gapsHumanPresent: (n) => "Są badania na ludziach (" + n + ")",
    gapsNoHuman: "Brak badań na ludziach (tylko zwierzęta / in vitro)",
    gapsZero: "Brak potwierdzonych badań w zbiorze OA",
    cardsHeading: "Wszystkie wyniki",
    cardsIntroParts: [
      "Każdy wynik to zdanie skopiowane z badania. Program sprawdził, że takie zdanie tam jest. To, co z niego wynika, oraz dawkę odczytała AI, więc mogą się tu zdarzyć błędy."
    ],
    cardsEmpty: "Nic nie pasuje do tych filtrów.",
    statusVerified: "Dwie AI są zgodne",
    statusAuditOnly: "Dwie AI są zgodne, ale jest zastrzeżenie",
    statusDisputed: "Sporne: AI oceniły różnie",
    tagMixture: "Badana w mieszaninie",
    tagCorrection: "Do tej pracy opublikowano poprawkę",
    tagManuscript: "Autorska wersja pracy",
    cardIdTitle: "Stały link do tego wyniku",
    cardLicensePrefix: "Licencja: ",
    licenseXmlFlags: {
      verified_cc_by: "zweryfikowane CC-BY",
      verified_cc0: "zweryfikowane CC0",
      cc_by_third_party_caveat: "CC-BY (uwaga dot. materiałów osób trzecich)"
    },
    factOrganism: "Badano na",
    factSubId: "ID substancji",
    factDose: "Dawka lub stężenie",
    factDoseB: "Dawka według drugiej AI",
    factParticleSize: "Wielkość cząstek",
    notReported: "Nie podano",
    quoteModelBNote: ()=>"Druga AI wskazała nieco inny fragment",
    actionEpmc: ()=>"Otwórz badanie",
    actionChallenge: "Zgłoś błąd",
    provSummary: "Dane techniczne",
    pageAll: (t)=>t+" "+plForm(t,"wynik","wyniki","wyników"),
    pageRange: (a,b,t)=>a+"–"+b+" z "+t+" wyników",
    pagePrev: "Poprzednie",
    pageNext: "Następne",
    dlActivePrefix: "Otwarto link do wyniku ",
    dlClear: "Pokaż wszystkie",
    dlHidden: ()=>"Ten wynik istnieje, ale ukrywają go filtry. Wyczyść je, aby go zobaczyć.",
    dlNotFound: (id)=>"W tej wersji nie ma wyniku "+id+".",
    subBannerShowAll: "Wróć do wszystkich substancji",
    methHeading: "Metoda i jakość",
    methSub: "Na górze krótko i po ludzku. Pełne tabele dla specjalistów są niżej.",
    methFlowSteps: [
      {
        num: "1",
        title: "Wybór prac",
        body: "Pobieramy z Europe PMC pełne teksty na licencjach CC-BY i CC0. Pomijamy prace wycofane i przeglądy systematyczne."
      },
      {
        num: "2",
        title: "Dwa osobne odczyty",
        body: "Dwa różne, publicznie dostępne modele AI czytają sekcję z wynikami. Jeśli wyniki i dyskusja są w jednej sekcji, dodajemy zastrzeżenie."
      },
      {
        num: "3",
        title: "Kontrola przez program",
        body: "Program porównuje każde zdanie z oryginałem znak po znaku i dopuszcza tylko substancje z zamkniętej listy."
      },
      {
        num: "4",
        title: "Poprawki",
        body: "Każdy wynik ma stały numer i link do badania. Potwierdzone błędy usuwamy i zapisujemy w rejestrze."
      }
    ],
    methQualityCards: {
      screenedLbl: "przejrzanych prac",
      screenedNote: (p,s)=>p+" spełniło podstawowe kryteria, ale około połowa z nich nie bada szkodliwości, tylko na przykład ilość substancji w wodzie. Wynik w Atlasie mają "+s+" prace: obie AI wskazały w nich ten sam fragment i tak samo go oceniły.",
      auditLbl: "wyników z próbki było w pełni poprawnych",
      auditOf: (a,n)=>a+" na "+n,
      auditNote: (border,hard,lo,hi)=>"Kolejne "+border+" było poprawnych częściowo, na przykład miało źle podany rodzaj badania. Błędnych było "+hard+" i te usunęliśmy. Próbka jest mała, więc traktuj to jako przybliżenie: prawdziwy odsetek w pełni poprawnych może wynosić od "+lo+" do "+hi+"%. W sprawdzaniu pomagała AI, a ekspert jeszcze tego nie potwierdził.",
      safeLbl: "substancji z etykietą „bezpieczna”",
      safeNote: "Program blokuje taką etykietę (no_observed_effect != safe).",
      retractLbl: "prac sprawdzonych pod kątem wycofania",
      retractNote: (d)=>"Sprawdzamy je w Europe PMC i usuwamy wycofane. Ostatnie sprawdzenie: "+d+"."
    },
    dlStripTitle: "Pobierz dane",
    dlStripSub: "Wszystkie wyniki ze zdaniami, źródłami i autorami. Licencja CC-BY 4.0.",
    dlJsonl: "JSONL, komplet",
    dlEdgesCsv: "CSV, wyniki",
    dlRollupCsv: "CSV, badania",
    dlMetadata: "JSON, metadane",
    expertAccAuditTitle: "Dla specjalistów: wyniki audytu i rodzaje błędów",
    expertAccFunnelTitle: "Dla specjalistów: ile prac zostało po każdym etapie",
    expertAccProvTitle: "Dla specjalistów: modele, wersje, ograniczenia i poprawki",
    methColStage: "Etap",
    methColCount: "Liczba",
    methFunnelRows: [
      "Pobrane otwarte prace (Europe PMC, CC-BY/CC0)",
      "Prace, które spełniły kryteria (otwarta licencja, niewycofane, własne badanie, sekcja z wynikami, szukana substancja)",
      "Prace przeczytane osobno przez dwa modele",
      "VERIFIED_CONSENSUS (dwa modele zgodne, tylko sekcja z wynikami, bez blokujących zastrzeżeń)",
      "CONSENSUS_AUDIT_ONLY (dwa modele zgodne, ale z zastrzeżeniem, wspólną sekcją wyników i dyskusji lub erratą)",
      "DISPUTED (modele oceniły wynik różnie)",
      "SINGLE_MODEL (wskazane tylko przez jeden model, niepublikowane w Atlasie)",
      "AUDIT_REJECTED (błędy usunięte po audycie)"
    ],
    methProvHeading: "Pochodzenie danych",
    methProvRelease: (rel, gen) => "Wydanie: " + rel + " (wygenerowano " + gen + ")",
    methProvRecheck: (d)=>"Ostatnie sprawdzenie wycofanych prac w Europe PMC: "+d,
    methProvModels: (m)=>"Modele (dwie niezależne rodziny): "+m,
    methProvVersions: (a,b,c,d)=>"Wersje: schemat "+a+", słownik "+b+", walidator "+c+", normalizator "+d,
    methProvPrompt: (sha) => "Suma SHA-256 promptu systemowego: " + sha,
    methProvLicense: "Licencje: Dane CC-BY 4.0 (z podaniem autorów źródeł) · Kod MIT",
    methScorecardWarnLead: "Zgodność modeli to nie to samo co trafność naukowa. ",
    methScorecardWarnBody: "Oba modele mogą popełnić ten sam błąd. Poniższe wartości pochodzą z próbek losowych i celowanych ocenianych z pomocą AI. Czekają na sprawdzenie przez toksykologów.",
    methScorecardHeaders: [
      "Grupa",
      "Sprawdzono",
      "Poprawne",
      "Poprawne i graniczne",
      "Poważne błędy",
      "Poprawne (95% przedział ufności Wilsona)",
      "Poprawne i graniczne (95% przedział ufności Wilsona)"
    ],
    methTaxHeading: "Rodzaje błędów, przez które usunięto wyniki",
    methTaxHeaders: ["Błąd", "Liczba", "Co go teraz wyłapuje"],
    scorecardLabels: {
      "adverse_effect (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "Efekt szkodliwy (łączne próby losowe i celowane, 4 rundy, audyt wspomagany AI)",
      "no_observed_effect (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "Brak zaobserwowanego efektu (łączne próby losowe i celowane, 4 rundy, audyt wspomagany AI)",
      "unclear (cumulative M3 + M5 + Stage 1a + Stage 2a G4)": "Niejednoznaczny (łączne próby losowe i celowane, 4 rundy, audyt wspomagany AI)",
      "ALL PROMOTED CONSENSUS (M3 + M5 + Stage 1a + Stage 2a G4)": "Wszystkie promowane wpisy (łączne próby losowe i celowane, audyt wspomagany AI)",
      "Stage 2a+ G4 White-Spot Delta only (n=25, Validator v2.0.0)": "Tylko ostatnia celowana fala pokrycia (n=25, Validator v2.0.0, audyt wspomagany AI)"
    },
    scorecardFallbackLabel: "Zaudytowana próba konsensusu (audyt wspomagany AI)",
    rejectionCategories: {
      "Secondary TK-RPF modeling reanalysis misclassified as primary animal/rat study (PMC9320915 P39)": "Wtórna reanaliza modelowania TK-RPF błędnie oznaczona jako pierwotne badanie na szczurach (PMC9320915)",
      "Systematic review mislabeled as research-article in PMC XML (PMC12209754 — secondary citation leak)": "Przegląd systematyczny błędnie oznaczony jako praca badawcza w XML PMC (PMC12209754)",
      "Non-quote substance anchor without exposure term in quote (PMC13723744 P14)": "Substancja wspomniana poza cytatem, bez wzmianki o narażeniu w cytacie (PMC13723744)",
      "Follow-up sentence 'not statistically significant' after adverse_effect quote (PMC13287238 P15)": "Kolejne zdanie z zastrzeżeniem 'not statistically significant' po cytacie o efekcie szkodliwym (PMC13287238)",
      "Contrastive failed-rescue quote misclassified as no_observed_effect (PMC10560979 P15)": "Kontrastowe zdanie o braku efektu ochronnego błędnie oznaczone jako brak efektu (PMC10560979)"
    },
    rejectionMitigations: {
      "Auto-caught deterministically by Validator v2.0.0 (in_silico_or_modeling) & all 7 edges preserved as AUDIT_REJECTED.": "Wyłapywane automatycznie w Validator v2.0.0 (in_silico_or_modeling); wszystkie 7 wpisów zachowano jako AUDIT_REJECTED.",
      "Blocked deterministically via D2 title review guard (REJECT_TITLE_REVIEW_RE); 3 edges purged.": "Blokowane automatycznie przez filtr tytułów przeglądów systematycznych; 3 wpisy usunięte.",
      "Caught deterministically by Validator v1.0.0 Rule 1 (*_no_exposure_term) & marked AUDIT_REJECTED.": "Wyłapywane automatycznie przez strażnik wzmianki o narażeniu w cytacie i oznaczone jako AUDIT_REJECTED.",
      "Caught deterministically by Validator v1.0.0 Rule 2a (followup_null_caveat) & marked AUDIT_REJECTED.": "Wyłapywane automatycznie przez strażnik braku istotności w kolejnym zdaniu i oznaczone jako AUDIT_REJECTED.",
      "Caught deterministically by Validator v1.0.0 Rule 2b (contrastive_noe_caveat) & marked AUDIT_REJECTED.": "Wyłapywane automatycznie przez strażnik kontrastowych zdań NOE i oznaczone jako AUDIT_REJECTED."
    },
    methScorecardMissing: "Do tego wydania nie dołączono zbiorczego pliku JSON z wynikami audytów.",
    methLimHeading: (rel) => "Ograniczenia wydania " + rel,
    methLimItems: [
      "Wyników nie sprawdzili jeszcze niezależni toksykolodzy. Wszystkie wskaźniki audytu powstały z pomocą AI, a zbiory testowe (Gold Set) częściowo pokrywają się z danymi, na których poprawiano reguły.",
      "Nie oceniamy formalnie jakości badań (na przykład metodą OHAT lub ToxRTool). Trzeba ją ocenić w oryginalnej pracy.",
      "Nie przeliczamy jednostek ani nie przenosimy dawek ze zwierząt na ludzi.",
      "Czytamy tylko prace na licencjach CC-BY i CC0 z Europe PMC. Prace płatne pojawiają się jedynie w liczbach w zakładce Białe plamy.",
      "Badania obserwacyjne na ludziach pokazują związek statystyczny, nie przyczynę, i mogą na nie wpływać inne czynniki.",
      "Mikroplastik obejmuje wybrane pule prac, a nie całą literaturę. Osobny poziom dowodu dla roślin i ekotoksykologii planujemy w wersji 2.1."
    ],
    methCorrHeading: "Poprawki i zgłaszanie błędów",
    methCorrItems: [
      "Przed każdym wydaniem sprawdzamy ponownie w Europe PMC, czy którejś z prac nie wycofano, i usuwamy takie prace.",
      "Prace, do których opublikowano poprawkę, zawsze mają widoczne zastrzeżenie.",
      "Każdy wynik ma stały numer, który można podać w zgłoszeniu. Potwierdzone błędy oznaczamy trwale jako AUDIT_REJECTED i zapisujemy w CORRECTIONS.md."
    ],
    footerProv: (r,d)=>"TraceProof "+r+", dane z "+d,
    footerLicense: "Dane: CC-BY 4.0. Kod: MIT. Źródło prac: Europe PMC.",
    loadError: (msg) => "Nie udało się wczytać data/atlas.json (" + msg + "). Uruchom katalog site/ przez lokalny serwer HTTP (np. python -m http.server 8000 --bind 127.0.0.1 -d site).",
    finderLabel: "Co chcesz sprawdzić?",
    finderPlaceholder: "Substancja, numer CAS lub słowo",
    finderStudies: (n)=>n===0?"brak wyników":n+" "+plForm(n,"badanie","badania","badań"),
    finderFullText: (q) => "Szukaj „" + q + "” we wszystkich wynikach",
    finderTry: "Na przykład",
    fieldAria: "Mapa wszystkich wyników w podziale na substancje. Te same dane są w tabeli w zakładce Atlas.",
    fieldHint: "Każda kropka to jeden wynik. Większe skupisko oznacza więcej badań, a nie większe zagrożenie. Badania częściej opisują znalezione efekty niż ich brak, więc to nie jest bilans szkodliwości.",
    fieldLegend: {
      adverse_effect: "Efekt szkodliwy",
      no_observed_effect: "Nie zaobserwowano efektu",
      unclear: "Niejednoznaczne"
    },
    fieldCaption: (l,s,a,n,u)=>l+": "+s+" "+plForm(s,"badanie","badania","badań")+". Efekt szkodliwy: "+a+", nie zaobserwowano efektu: "+n+", niejednoznaczne: "+u+".",
    fieldGroups: {
      pfas_replacement: "Zamienniki PFAS",
      legacy_comparator: "Starsze PFAS",
      micro_nanoplastic: "Mikro- i nanoplastik"
    },
    checkHeading: "Spróbuj: co mówi to zdanie?",
    checkSub: "Taką ocenę AI wydają tysiące razy. Zdanie pochodzi z prawdziwego badania.",
    checkQuestion: (s,e)=>"Co to zdanie mówi o "+s+"? Obszar: "+e.toLowerCase()+".",
    checkOptions: {
      adverse_effect: "Jest efekt szkodliwy",
      no_observed_effect: "Nie zaobserwowano efektu",
      unclear: "Nie da się rozstrzygnąć"
    },
    checkSame: "Oceniasz to tak samo jak Atlas.",
    checkDiffers: "W Atlasie zapisano to inaczej.",
    checkAtlasSays: "W Atlasie: ",
    checkDiffersHelp: "Jedna z tych ocen może być błędna. Otwórz badanie i zobacz zdanie w kontekście.",
    checkOpenSource: "Otwórz badanie",
    checkOpenFinding: "Otwórz ten wynik",
    checkNext: "Następne zdanie",
    checkSkip: "Pomiń",
    checkPrivacy: "To tylko pokaz. Odpowiedzi nie są zapisywane.",
    chipRemove: (t) => "Usuń filtr " + t,
    profileEyebrow: "Profil substancji",
    profileFindings: "Co mówią wyniki",
    profileEvidence: "Na czym badano",
    profileTiers: {
      human: "Ludzie",
      animal: "Zwierzęta",
      cells: "Komórki",
      other: "Inne / niejasne"
    },
    profileStudies: (s,r)=>r+" "+plForm(r,"wynik","wyniki","wyników")+" z "+s+" "+(s===1?"badania":"badań"),
    profileNone: "Nie mamy jeszcze wyników dla tej substancji. To mówi coś o otwartych publikacjach i o naszych poszukiwaniach, a nic o tym, czy substancja szkodzi.",
    profileNoHuman: "Wśród tych wyników nie ma badań na ludziach.",
    profileReadAll: "Czytaj wszystkie wyniki",
    h2hEndpointCol: "Obszar",
    h2hRepCol: "Zamiennik",
    h2hLegCol: "Starszy PFAS",
    h2hNotTested: "brak wyniku",
    h2hShowSingle: (n)=>"Pokaż obszary zbadane tylko dla jednej strony ("+n+")",
    gapsStats: [
      (n,t)=>"z "+t+" zamienników i tworzyw nie ma wyniku z badań na ludziach",
      ()=>"nie ma jeszcze żadnego wyniku",
      ()=>"ma co najmniej jedno badanie na ludziach"
    ],
    gapsNone: "brak",
    factEvidence: "Rodzaj badania",
    factStatus: "Zgodność ocen",
    actionCopy: "Kopiuj zdanie i źródło",
    actionCopied: "Skopiowano",
    actionCopyFailed: "Przeglądarka blokuje kopiowanie",
    headerCta: "Pomóż nam",
    heroMark: "słowo w słowo",
    kpiSubstancesLink: "A co z resztą?",
    checkScore: (n,k)=>"Przeczytane: "+n+". Zgodne z Atlasem: "+k+".",
    checkReport: "Zgłoś tę rozbieżność",
    reachHeading: (n)=>n+" prac za nami. Tysiące przed nami.",
    reachSub: "Każdy kwadrat to jedna praca, którą już przejrzeliśmy.",
    reachLegend: [
      (n)=>[n," "+plForm(n,"praca ma","prace mają","prac ma")+" wynik w Atlasie, bo obie AI zgodnie wskazały w nich zdanie o skutkach"],
      (n)=>[n," "+plForm(n,"praca spełniła","prace spełniły","prac spełniło")+" kryteria, ale nie "+plForm(n,"ma","mają","ma")+" wyniku. Ponad połowa w ogóle nie bada szkodliwości, tylko na przykład ilość substancji w wodzie. W pozostałych AI nie wskazały zgodnie zdania albo program je odrzucił"],
      (n)=>[n," "+plForm(n,"praca nie pasowała","prace nie pasowały","prac nie pasowało")+", na przykład dlatego, że omawiały cudze badania albo inną substancję"]
    ],
    reachGoal: (n)=>"Cel to wszystkie otwarte badania o PFAS i mikroplastiku. Jedno wyszukiwanie o toksyczności mikroplastiku w bazie Europe PMC zwraca ponad "+n+" prac na otwartej licencji.",
    reachCta: "Zobacz, jak pomóc",
    reachAria: "Kwadraty pokazujące, ile prac przejrzano i ile z nich dało wyniki",
    visionReader: (n)=>"AI "+n,
    visionMatch: (n)=>plForm(n,"Zgadza się "+n+" znak","Zgadzają się wszystkie "+n+" znaki","Zgadza się wszystkie "+n+" znaków"),
    visionLimit: "Czego to nie gwarantuje: obie AI mogą tak samo źle ocenić zdanie, a zmiana u zwierząt lub w komórkach nie musi oznaczać choroby u ludzi. Dlatego potrzebujemy ekspertów.",
    visionLimitCta: "Zobacz, jak pomóc",
    faqHeading: "Częste pytania",
    faqItems: (d)=>[
  ["Co to są PFAS i „zamienniki”?","PFAS to duża grupa związków fluoru, używanych między innymi w powłokach nieprzywierających i tkaninach odpornych na wodę. Rozkładają się bardzo wolno. Część starszych ograniczono, więc przemysł sięgnął po nowsze, podobne związki. To właśnie zamienniki."],
  ["Skoro nie zaobserwowano efektu, to substancja jest bezpieczna?","Nie. To znaczy tylko, że w jednym badaniu i w jego warunkach efektu nie zauważono. Atlas nigdy nie nazywa substancji bezpieczną."],
  ["Dlaczego wyniki ma tylko "+d.withFindings+" z "+d.tracked+" substancji?","Dla pozostałych nie mamy jeszcze zdania, które spełnia wszystkie warunki: otwarta praca, jasno podany wynik i zgodna ocena dwóch AI. Nie znaczy to, że nikt ich nie badał."],
  ["Czy dwie AI wystarczą?", "Pomagają wyłapać przypadkowe pomyłki, ale nie zdanie, które obie zrozumiały tak samo źle. W próbce " + d.auditN + " wyników " + d.auditStrict + " było w pełni poprawnych, " + d.auditBorder + " częściowo, a " + d.auditHard + " błędnych i te usunęliśmy. W sprawdzaniu też pomagała AI, dlatego potrzebujemy niezależnych ekspertów."],
  ["Co znaczy „dawka lub stężenie”?","Ile substancji podano zwierzętom lub komórkom albo jaki jej poziom zmierzono u ludzi. Wartość przepisała z pracy AI, w oryginalnych jednostkach. „μM” to mikromole na litr."],
  ["Czy mogę korzystać z tych danych?","Tak, także komercyjnie, pod warunkiem podania źródła (licencja CC-BY 4.0). Pliki są w zakładce Metoda."]],
    resultCount: (r,s)=>r+" "+plForm(r,"wynik","wyniki","wyników")+" z "+s+" "+(s===1?"badania":"badań"),
    showMoreSubstances: (n)=>"Pokaż jeszcze "+n,
    showFewer: "Pokaż mniej",
    drawerStudy: (i,n)=>"Badanie "+i+" z "+n,
    profileAreas: "Co zbadano",
    profileAreasHint: "Każda kropka to jeden wynik. Wybierz wiersz, aby go przeczytać.",
    h2hShowMore: (n)=>"Pokaż jeszcze "+n+" "+plForm(n,"badanie","badania","badań"),
    gapsZeroHeading: (n)=>"Substancje bez wyników: "+n,
    gapsZeroNote: "Liczba przy nazwie mówi, ile prac w Europe PMC ją wymienia.",
    cardOpen: "Czytaj więcej",
    hintDose: "Ile substancji podano zwierzętom lub komórkom albo jaki jej poziom zmierzono u ludzi. Wartość przepisała z pracy AI, w oryginalnych jednostkach.",
    hintStatus: "Pracę czytały osobno dwie AI. Zastrzeżenie oznacza, że coś warto sprawdzić dokładniej, na przykład gdy zdanie pochodzi z sekcji łączącej wyniki z dyskusją.",
    hintEvidence: "Badania na ludziach mówią o ludziach najwięcej, ale zwykle pokazują związek, a nie przyczynę. Badania na zwierzętach i komórkach pokazują, co może się stać w określonych warunkach.",
    hintAria: (t)=>"Co znaczy „"+t+"”?",
    footerAtlas: "Atlas",
    footerHelp: "Dołącz",
    footerData: "Pobierz dane",
    footerSupport: "Wesprzyj projekt",
    judgeHeading: "Skąd wiadomo, czy zdanie mówi o szkodzie",
    judgeSub: "Obie AI dostają te same spisane zasady i wybierają jedną z trzech odpowiedzi. To najważniejszy krok i najłatwiej tu o pomyłkę.",
    judgeRules: {
      adverse_effect: "Badanie wykazało zmianę na gorsze, na przykład uszkodzone komórki, słabszą odporność albo wyższe ryzyko choroby.",
      no_observed_effect: "Badacze szukali konkretnego efektu i w swoich warunkach go nie znaleźli. Nie znaczy to, że substancja jest bezpieczna.",
      unclear: "Coś się zmieniło, ale nie wiadomo, czy na gorsze. Trafiają tu też zmiany, które wyglądają na korzystne, bo jeden taki wynik nie dowodzi bezpieczeństwa."
    },
    judgeExample: "Z Atlasu",
    footerReview: "Zrecenzuj wyniki",
    skipLink: "Przejdź do treści",
    notABalance: "To nie jest miara szkodliwości. Badania częściej opisują znalezione efekty niż ich brak.",
    caveatShort: "Z zastrzeżeniem",
    caveatMultiplicity: "Po korekcie może być nieistotny",
    legendCaveat: "Tylko wyniki z zastrzeżeniem",
    legendIcon: "Najmocniejszy rodzaj badania i liczba takich badań",
    quoteLangNote: "Zdanie w oryginale, po angielsku",
    profileCompareRep: "Porównaj ze starszymi PFAS",
    profileCompareLeg: "Porównaj z zamiennikami",
    gapsFootnote: "Kolumny pochodzą z osobnych wyszukiwań, więc nie muszą się sumować. * Przeczytaliśmy więcej prac, niż znajduje to wyszukiwanie, bo substancja pojawia się też w pracach pobranych przy innych tematach.",
    aboutHeading: "Kto to robi",
    aboutText: [
      "TraceProof to eksperyment „po pracy”.",
      "Zaczęło się od pytania, czy wielu zwykłych ludzi jest w stanie przybliżać i weryfikować wiedzę na trudne, specjalistyczne tematy. Po poszukiwaniach uznałem, że na pierwszy ogień pójdą związki, którymi zastępuje się ograniczane PFAS. Chciałbym, żeby był to początek przybliżania, weryfikowania i skupiania rozproszonej wiedzy, nie tylko w tym temacie, dla dobra ogółu.",
      "Nie jestem toksykologiem. Jeśli Ty nim jesteś i widzisz tu bzdurę, napisz do mnie. Witaj w wersji v0.2!",
      "Nie, nie mam powiązań ani zawodowych, ani finansowych z branżą chemiczną ani tworzyw sztucznych. Jestem z IT."
    ],
    citeHeading: "Jak cytować",
    citeText: (r,d,u)=>"TraceProof, "+r+", dane z "+d+". DOI: 10.5281/zenodo.25730747. "+u,
    citeCopy: "Kopiuj",
    citeNote: "Liczby opisują prace, które przejrzeliśmy, a nie całą literaturę. Cytując wynik, podaj oryginalne badanie."
  };

  Object.freeze(en);
  Object.freeze(pl);
  global.TRACEPROOF_I18N = Object.freeze({ en: en, pl: pl });
})(window);
