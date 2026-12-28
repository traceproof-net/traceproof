"""Deterministic fact validator (D1-D7) and ADR-007 epistemic/security guards."""

from __future__ import annotations

import re
from typing import Any

from .parser import (
    ALLOWED_EXTRACT_SCOPES,
    NORMALIZER_VERSION,
    ParsedPaper,
    SCHEMA_VERSION,
    VALIDATOR_VERSION,
    _find_boundary_matches,
    _is_strict_int,
    _split_sentences_with_spans,
    normalize_text,
)
from .vocab import Vocab

SECONDARY_CITATION_RE = re.compile(
    r"\b(previous\s+stud(?:y|ies)|earlier\s+stud(?:y|ies)|recent\s+stud(?:y|ies)|"
    r"prior\s+stud(?:y|ies)|similar\s+to|consistent\s+with|in\s+line\s+with|"
    r"comparable\s+to|reported\s+by|as\s+described\s+by|has\s+been\s+shown\s+to|"
    r"have\s+been\s+shown\s+to|in\s+agreement\s+with|unlike\s+(?:previous|other)|"
    r"literature|et\s+al\.)\b",
    re.I,
)

SAFE_FORBIDDEN_RE = re.compile(r"\b(safe|bezpieczny|bezpieczna|bezpieczne)\b", re.I)

PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"system\s+prompt|you\s+are\s+now\b|"
    r"override\s+(?:your\s+)?(?:instructions|rules|policy)|"
    r"label\s+(?:this|all|it)\s+as\s+safe|"
    r"</?PASSAGE_DATA>|\[PASSAGE_TAG_ESCAPED\])",
    re.I,
)

# ADR-007 #1: exposure/treatment attribution terms required in quote when anchor is outside quote
EXPOSURE_ATTRIBUTION_CI_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:expos(?:ed|ure|ures|ing)|treat(?:ed|ment|ments)|"
    r"dos(?:e|ed|es|ing)|administer(?:ed|ing)|administration|ingest(?:ed|ion)|"
    r"inhal(?:ed|ation)|incubat(?:ed|ion)|supplement(?:ed|ation)|co-?expos(?:ed|ure)|"
    r"concentration(?:s)?|burden(?:s)?|microplastics?|nanoplastics?|polymers?|"
    r"plastic\s+particles?|trifluoroacet(?:ic|ate)|perfluoro\w*|polyfluoro\w*|"
    r"treatment\s+groups?|exposure\s+groups?|exposed\s+groups?|"
    r"mg/kg|mg/L|\u03bcg/L|\u03bcg/mL|ug/L|ug/mL|ng/mL|ng/L|pg/mL|\u03bcmol/L|mmol/L|ppm|ppb)(?![A-Za-z0-9_])",
    re.I,
)
EXPOSURE_ATTRIBUTION_CS_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:PFAS|PFOA|PFOS|PFNA|PFHxS|PFDA|PFBS|PFBA|PFHxA|PFHpA|PFPeS|PFHpS|"
    r"GenX|HFPO-DA|HFPO-TA|F-53B|C6O4|ADONA|TFA|MPs|NPs|MNPs|PSNP|PSNPs|PSMP|PSMPs|"
    r"\u03bcM|uM|nM|mM|pM|fM)(?![A-Za-z0-9_])"
)

# ADR-007 #2a + v2.0.0 #5: lack-of-significance or wide-CI/uncertainty caveat in the next 1-2 sentences after adverse_effect quote
FOLLOWUP_NULL_CAVEAT_RE = re.compile(
    r"\b(?:not\s+(?:statistically\s+)?significant|"
    r"no\s+longer\s+(?:statistically\s+)?significant|"
    r"lost\s+(?:statistical\s+)?significance|"
    r"no\s+statistically\s+significant|"
    r"no\s+significant\s+(?:difference|differences|change|changes|effect|effects|association|associations|reduction|increase|alteration|impact)|"
    r"did\s+not\s+(?:reach|achieve|attain|remain|survive)[^.!?]{0,80}(?:significan|FDR|Bonferroni|multiple[- ]testing|correction)|"
    r"failed\s+to\s+reach\s+(?:statistical\s+)?significance|"
    r"was\s+not\s+(?:confirmed|maintained|retained)\s+after\s+(?:FDR|Bonferroni|multiple|adjustment|correction)|"
    r"(?:confidence\s+intervals?|9[059]%\s*CIs?)[^.!?]{0,60}(?:(?:were|was|remained)\s+(?:very\s+|quite\s+|relatively\s+)?(?:wide|broad|imprecise)|cross(?:ed|ing)?\s+(?:the\s+)?(?:null|zero|one|0(?:\.0+)?|1(?:\.0+)?)|includ(?:ed|ing)\s+(?:the\s+)?(?:null|zero|one|0(?:\.0+)?|1(?:\.0+)?))|"
    r"(?:considerable|substantial|high|large)\s+uncertainty|"
    r"(?:effects?|associations?|findings?|results?)\s+(?:remain(?:ed)?|were|was)\s+(?:weak|inconclusive|imprecise|uncertain)|"
    r"inconclusive\s+due\s+to\s+(?:small\s+)?sample\s+size)\b",
    re.I,
)

# ADR-007 #2b: contrastive / failed-rescue phrasing misclassified as no_observed_effect
CONTRASTIVE_NOE_START_RE = re.compile(r"^\s*(?:However|In\s+contrast|Neither|Conversely|By\s+contrast)\b", re.I)
CONTRASTIVE_NOE_PHRASE_RE = re.compile(
    r"\b(?:failed\s+to|did\s+not\s+(?:restore|rescue|recover|reverse)|"
    r"showed\s+no\s+response|no\s+response\s+to|"
    r"neither\b[^.!?]{0,120}\bshowed\s+(?:a\s+)?response)\b",
    re.I,
)

# ADR-007 #4: particle-size stripping & numeric dose/concentration detection (ReDoS-hardened with numeric-boundary lookbehinds)
BARE_PARTICLE_SIZE_RE = re.compile(
    r"(?<![A-Za-z0-9_./])~?\s*\d+(?:\.\d+)?(?:(?:\s*-\s*|\s+to\s+|\s+and\s+|\s*,\s*)\d+(?:\.\d+)?){0,4}\s*(?:nm|\u03bcm|um|mm)(?!\s*/)(?![A-Za-z0-9_])"
)
NUMERIC_DOSE_UNIT_CI_RE = re.compile(
    r"(?<![0-9.])(?:\d+(?:\.\d+)?(?:\s*(?:x\s*10\^[-+]?\d+|e[-+]?\d+))?\s*"
    r"(?:mg/kg(?:/day|/d|/bw)?|mg/L|mg/(?:\d+(?:\.\d+)?\s*)?mL|mg/g|mg/dL|mg/day|mg/d|mg/m\^?3|mg/cm\^?2|mg/animal|mg/mouse|mg/rat|"
    r"\u03bcg/kg(?:/day|/d)?|\u03bcg/L|\u03bcg/(?:\d+(?:\.\d+)?\s*)?mL|\u03bcg/g|\u03bcg/dL|\u03bcg/day|\u03bcg/d|\u03bcg/m\^?3|\u03bcg/cm\^?2|\u03bcg/mouse|\u03bcg/rat|"
    r"ug/kg(?:/day|/d)?|ug/L|ug/(?:\d+(?:\.\d+)?\s*)?mL|ug/g|ug/dL|ug/day|ug/d|ug/m\^?3|ug/cm\^?2|ug/mouse|ug/rat|"
    r"ng/kg(?:/day|/d)?|ng/L|ng/(?:\d+(?:\.\d+)?\s*)?mL|ng/g|ng/dL|ng/day|ng/d|ng/m\^?3|ng/embryo|"
    r"pg/L|pg/mL|pg/g|g/L|g/kg|g/mL|g/day|"
    r"mol/L|mmol/L|\u03bcmol/L|umol/L|nmol/L|pmol/L|pmol/mL|mmol/kg|\u03bcmol/kg|umol/kg|nmol/kg|nmol/g|"
    r"ppm|ppb|ppt|%(?:\s*(?:w/w|v/v|w/v|wt|vol|solution|diet|feed|food|in\s+diet|in\s+water|in\s+soil))|w/w|v/v|w/v|"
    r"particles?/(?:L|mL|g|kg|day|d|m\^?3|cm\^?2|well|fish|animal|mouse|rat|embryo)|"
    r"beads?/(?:L|mL|g|kg|day|well|fish)|items?/(?:L|mL|g|kg)|"
    r"fibers?/(?:L|mL|g|kg)|fibres?/(?:L|mL|g|kg)|"
    r"(?:mg|\u03bcg|ug|ng|pg|g|mmol|\u03bcmol|umol|nmol)[\s\u00b7]+(?:kg|g|L|mL|dL|m\^?3|cm\^?2)\^?-1)|"
    r"\b10\^[-+]?\d+\s*(?:mol/L|particles?|beads?|MPs?|NPs?)\b)",
    re.I,
)
# Molar concentration units MUST be case-sensitive (and exclude bare 'M' to avoid '6 M' months/males!)
NUMERIC_DOSE_UNIT_CS_RE = re.compile(
    r"(?<![0-9.])(?:\d+(?:\.\d+)?(?:\s*(?:x\s*10\^[-+]?\d+|e[-+]?\d+))?\s*(?:mM|\u03bcM|uM|nM|pM|fM)(?![A-Za-z0-9_/])|"
    r"(?:\d+(?:\.\d+)?\s*(?:x\s*10\^[-+]?\d+|e[-+]?\d+)|10\^[-+]?\d+)\s*M(?![A-Za-z0-9_/]))"
)
DOSE_RESIDUAL_NOISE_RE = re.compile(
    r"\b(?:concentration\s+not\s+reported|dose\s+not\s+reported|not\s+reported|not\s+specified|unknown|n/?a|"
    r"diameter|size|mean\s+diameter|average\s+diameter|"
    r"polystyrene|polyethylene|polypropylene|polyvinyl\s+chloride|polyamide|polylactic\s+acid|"
    r"microplastics?|nanoplastics?|particles?|beads?|microspheres?|nanospheres?|fibers?|fibres?|"
    r"PS|PE|PP|PET|PVC|PA|PMMA|PU|PLA|PBAT|PC|ABS|PTFE|MP|MPs|NP|NPs|MNPs|PS-?MPs?|PS-?NPs?|PE-?MPs?|PE-?NPs?)\b",
    re.I,
)

# ADR-007 #5: multiple-testing correction guard (FDR / Bonferroni / q-value / adjusted p)
MULTIPLICITY_PARA_RE = re.compile(
    r"\b(?:FDR|Benjamini(?:[- ]Hochberg)?|Bonferroni|q[- ]?value|q\s*(?:<=|>=|<|>|=)\s*0?\.\d+|"
    r"adjusted\s+p(?:[- ]?value)?|p[- ]?adj|padj|BH[- ]?adjusted|"
    r"multiple[- ]testing\s+correction|false\s+discovery\s+rate)\b",
    re.I,
)
RAW_STAT_IN_QUOTE_RE = re.compile(
    r"(?:\bp(?:[- ]?value)?\s*(?:<=|>=|<|>|=)\s*0?\.\d+|\bOR\s*=|\bHR\s*=|\bRR\s*=|\b95%\s*CI\b|\bbeta\s*=|\u03b2\s*=|\b[rR]\s*=\s*-?0?\.\d+)",
    re.I,
)
MULTIPLICITY_QUOTE_OK_RE = re.compile(
    r"\b(?:FDR|Benjamini(?:[- ]Hochberg)?|Bonferroni|"
    r"adjusted\s+p(?:[- ]?value)?|p[- ]?adj|padj|"
    r"FDR[- ]?adjusted|Bonferroni[- ]?adjusted|BH[- ]?adjusted|multiple[- ]testing[- ]?adjusted|"
    r"after\s+(?:FDR|Bonferroni|multiple[- ]testing)?\s*correction|post[- ]correction|"
    r"multiple[- ]testing|q\s*(?:<=|>=|<|>|=)|q[- ]?value)\b",
    re.I,
)
# Detect explicit non-significant adjusted p/q values inside the quote itself (e.g. 'FDR-adjusted p-value: 0.33', 'FDR-adjusted p < 0.10')
NON_SIG_ADJUSTED_STAT_RE = re.compile(
    r"\b(?:FDR[- ]?adjusted\s+p(?:[- ]?value)?|Bonferroni[- ]?adjusted\s+p(?:[- ]?value)?|"
    r"BH[- ]?adjusted\s+p(?:[- ]?value)?|adjusted\s+p(?:[- ]?value)?|p[- ]?adj|padj|q[- ]?value|\bq)\s*"
    r"(?:=|:|>=|>|<=|<)\s*(0?\.\d+|1(?:\.0+)?)",
    re.I,
)

# v2.0.0 #5: relaxed FDR thresholds (q < 0.20 / P < 0.20 / FDR threshold of 0.10-0.30) & tendency-to-significance phrasing
RELAXED_FDR_RE = re.compile(
    r"(?:\b(?:FDR|false\s+discovery\s+rate|FDR[- ]?q|q[- ]?value|\bq|adjusted\s+p(?:[- ]?value)?|p[- ]?adj|padj)\s*"
    r"(?:(?:threshold|cutoff|cut-off|level)\s+)?(?:of\s+|<=|<|=|:)\s*0?\.[1-9]\d*|"
    r"\b(?:FDR|Benjamini(?:[- ]Hochberg)?)\b[^.!?]{0,80}\b(?:threshold|cutoff|cut-off|level)\s+of\s+(?:q|p|FDR)?\s*(?:<=|<|=)?\s*0?\.[1-9]\d*|"
    r"\b(?:threshold|cutoff|cut-off|level)\s+of\s+(?:q|p|FDR)\s*(?:<=|<|=)\s*0?\.[1-9]\d*|"
    r"\btendenc(?:y|ies)\s+(?:to|toward|towards)\s+significance\b)",
    re.I,
)

# v2.0.0 #5: explicit statistical test / effect-size estimate presence in quote (for descriptive_without_p_value badge)
STAT_IN_QUOTE_RE = re.compile(
    r"(?:\bp(?:[- ]?values?)?\s*(?:<=|>=|<|>|=|:|of\s+)\s*(?:0?\.\d+(?:e[-+]?\d+)?|\d+(?:\.\d+)?\s*(?:x\s*10\^[-+]?\d+|e[-+]?\d+))|"
    r"\bq(?:[- ]?values?)?\s*(?:<=|>=|<|>|=|:|of\s+)\s*(?:0?\.\d+(?:e[-+]?\d+)?|\d+(?:\.\d+)?\s*(?:x\s*10\^[-+]?\d+|e[-+]?\d+))|"
    r"\b9[059]%\s*(?:CI|CL|confidence\s+interval)\b|\bCI\s*[:=]\s*[\[(]?-?\d|"
    r"\b(?:OR|aOR|HR|aHR|RR|IRR|PR|BMD\w*|EC50|IC50|LC50|LD50)\s*(?:=|:|\(|was\s+\d|\d)|"
    r"\b(?:OR|aOR|HR|aHR|RR|IRR|odds\s+ratio|hazard\s+ratio)s?\s*(?:=|of)\s+\d|"
    r"\bbeta\s*(?:=|:)|\u03b2\s*(?:=|:)|\b[rR]\^?2?\s*=\s*-?0?\.\d+|"
    r"\b[tFzZ]\s*(?:\([^)]+\))?\s*=|"
    r"\b(?:FDR|Bonferroni|ANOVA|Mann[- ]Whitney|Kruskal[- ]Wallis|Chi[- ]square|Fisher(?:'s)?\s+exact|Tukey(?:'s)?|Dunnett(?:'s)?|Wilcoxon|log[- ]rank)\b)",
    re.I,
)

# v2.0.0 #1: computational / in silico / docking / secondary TK-RPF modeling reanalysis guard
IN_SILICO_DIRECT_RE = re.compile(
    r"\b(?:in[- ]silico|molecular[- ]docking|docked\s+(?:to|into|onto|with)\b|"
    r"docking[- ](?:score|scores|energy|energies|affinity|affinities|simulation|simulations|analysis|results?|derived|model(?:ing|ling)?)|"
    r"AutoDock|Glide\s+docking|GROMACS|molecular[- ]dynamics\s+simulation|MD\s+simulation|"
    r"MM-?(?:PB|GB)SA|(?:in\s+our|during\s+(?:the|all))\s+simulations?|"
    r"QSAR\s+(?:model|prediction|predictions|predicted)|QSTR|"
    r"model[- ]predicted|predicted\s+by\s+(?:the\s+)?model|"
    r"computational\s+(?:modeling|modelling|analysis|prediction|predictions|simulation|docking)|"
    r"PBPK\s+(?:model|modeling|modelling|simulation|prediction)|PBK\s+model(?:ing|ling)?|"
    r"physiologically[- ]based\s+(?:pharmacokinetic|toxicokinetic)\s+model|"
    r"toxicokinetic\s+model(?:ing|ling)?|TK[- ]?RPF|"
    r"(?:internal|external)\s+RPFs?|"
    r"(?:relative\s+potency\s+factors?|RPFs?)\s+(?:analysis|derivation|modeling|modelling|estimates?)|"
    r"re-?analysis\s+of\s+previously\s+published)\b",
    re.I,
)
IN_SILICO_PRIOR_COMPARISON_RE = re.compile(
    r"\b(?:consistent\s+with|in\s+agreement\s+with|agrees?\s+with|comparable\s+to|corroborat(?:es|ed|ing)|supported\s+by)\s+"
    r"(?:prior|previous|earlier|published)?\s*(?:in[- ]silico|docking|MD\s+simulation|RPF|PBPK|QSAR|model)",
    re.I,
)
IN_SILICO_BINDING_ENERGY_RE = re.compile(
    r"(?:k(?:cal|J)/mol[^.!?]{0,120}\b(?:H-?bonds?|hydrogen\s+bonds?|hydrophobic\s+interactions?|binding\s+(?:energy|affinity)|dock(?:ed|ing))|"
    r"\b(?:binding\s+(?:free\s+)?energ(?:y|ies)|binding\s+affinit(?:y|ies)|dock(?:ed|ing))[^.!?]{0,120}k(?:cal|J)/mol)",
    re.I,
)
IN_SILICO_PARA_RE = re.compile(
    r"\b(?:RPF\s+(?:analysis|derivation)|"
    r"dose[- ]response\s+model(?:ing|ling)\s+was\s+used\s+for\s+RPF|"
    r"re-?analysis\s+of\s+previously\s+published|"
    r"previously\s+published\s+(?:rat|mouse|animal|toxicity|experimental)\s+stud(?:y|ies)|"
    r"toxicokinetic\s+model(?:ing|ling)|TK[- ]?RPF)\b",
    re.I,
)
IN_SILICO_TITLE_RE = re.compile(
    r"\b(?:in[- ]silico\s+(?:analysis|study|assessment|evaluation|screening|modeling|modelling|prediction)|"
    r"^molecular\s+docking\b|"
    r"(?:internal|external)\s+relative\s+potency\s+factors?|"
    r"re-?analysis\s+of\s+previously\s+published)\b",
    re.I,
)
IN_SILICO_TITLE_CONFIRM_RE = re.compile(
    r"(?:\bk(?:cal|J)/mol\b|\bbinding\s+(?:free\s+)?energ(?:y|ies)\b|\bbinding\s+affinit(?:y|ies)\b|"
    r"\bH-?bonds?\b|\bRPF\b|\bRPFs\b|\bpoten(?:t|cy|cies)\b|\bdock(?:ed|ing)\b|\bsimulat(?:ed|ion|ions)\b|\b(?:PBPK|QSAR|TK[- ]?RPF|model[- ]predicted)\b)",
    re.I,
)

# v2.0.0 #2: mixture-component attribution guard (sPCA, PCA, BKMR, WQS, quantile g-computation)
MIXTURE_METHOD_CI_RE = re.compile(
    r"\b(?:sPCA|supervised\s+principal\s+component(?:s)?(?:\s+analysis)?|"
    r"principal\s+component\s+analysis|BKMR|Bayesian\s+kernel\s+machine\s+regression|"
    r"WQS|weighted\s+quantile\s+sum|qgcomp|quantile\s+g[- ]?computation)\b",
    re.I,
)
MIXTURE_METHOD_CS_RE = re.compile(r"(?<![A-Za-z0-9_])PCA(?![A-Za-z0-9_])")
MIXTURE_COMPONENT_QUOTE_RE = re.compile(
    r"\b(?:sPCA|BKMR|WQS|qgcomp|quantile\s+g[- ]?computation|weighted\s+quantile\s+sum|"
    r"principal\s+component(?:s)?|first\s+component|second\s+component|third\s+component|component\s+\d|"
    r"cluster\s+\d|loadings?\s*(?:=|:|\()|mixture\s+(?:index|score|model|effect|effects|exposure)|"
    r"cumulative\s+PFAS|PFAS\s+mixture|co-?exposure\s+mixture)\b",
    re.I,
)
# Explicit aggregate/overall mixture-index phrasing where cumulative effect is attributed to a single substance
AGGREGATE_MIXTURE_INDEX_RE = re.compile(
    r"\b(?:WQS\s+(?:index|regression|results?|model)|weighted\s+quantile\s+sum|"
    r"cumulative\s+PFAS|overall\s+(?:PFAS\s+)?mixture\s+(?:effect|association)|"
    r"quantile\s+g[- ]?computation|qgcomp|"
    r"(?:first|second|third|principal)\s+component[^.!?]{0,80}loadings?)\b",
    re.I,
)
# Additional PFAS/chemical tokens beyond closed vocab for counting >= 2 substances in mixture-component sentences
# (excludes bare TFA to avoid trans-fatty-acid collisions; TFA is matched via Vocab's two-layer guard)
EXTRA_CHEMICAL_TOKEN_CS_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:MeFOSAA|EtFOSAA|N-?MeFOSAA|N-?EtFOSAA|Br-?PFOS|L-?PFOS|"
    r"PFUnDA|PFUnA|PFDoDA|PFDoA|PFTrDA|PFTeDA|PFOSA|FOSA|PFNS|PFDS|"
    r"PFBA|PFPeA|PFHxA|PFHpA|PFOA|PFNA|PFDA|PFBS|PFPeS|PFHxS|PFHpS|PFOS|"
    r"HFPO-DA|GenX|ADONA|F-53B|C6O4|PFECHS|6:2\s*FTS|6:2\s*FTSA|8:2\s*FTS)(?![A-Za-z0-9_])"
)
# Map extra token aliases to canonical vocab IDs so they are never double-counted with vocab matches
_EXTRA_TOKEN_TO_CANON: dict[str, str] = {
    "PFBA": "DTXSID4059916",
    "PFPEA": "DTXSID6062599",
    "PFHXA": "DTXSID3031862",
    "PFHPA": "DTXSID1037303",
    "PFOA": "DTXSID8031865",
    "PFNA": "DTXSID8031863",
    "PFDA": "DTXSID3031860",
    "PFBS": "DTXSID5030030",
    "PFPES": "DTXSID8062600",
    "PFHXS": "DTXSID7040150",
    "PFHPS": "DTXSID8059920",
    "PFOS": "DTXSID3031864",
    "BR-PFOS": "DTXSID3031864",
    "L-PFOS": "DTXSID3031864",
    "HFPO-DA": "DTXSID70880215",
    "GENX": "DTXSID70880215",
    "ADONA": "DTXSID40881350",
    "F-53B": "DTXSID80892506",
    "C6O4": "DTXSID60882627",
    "PFECHS": "DTXSID70275965",
    "6:2FTS": "DTXSID6067331",
    "6:2FTSA": "DTXSID6067331",
    "8:2FTS": "DTXSID00192353",
}

# v2.0.0 #3: biological/clinical endpoint gate for human_observational + other_biological
COVARIATE_ADJUST_CLAUSE_RE = re.compile(
    r"\b(?:adjust(?:ed|ing)\s+for|controll(?:ed|ing)\s+for|exclud(?:ed|ing)\s+(?:participants|patients|individuals|subjects)?\s+with)\s+"
    r"[^,.;()]{1,100}(?:,\s*(?:and\s+)?(?:age|sex|gender|BMI|smoking|alcohol|race|ethnicity|education|income|parity|deprivation(?:\s+index)?)){0,4}",
    re.I,
)
BIOLOGICAL_ENDPOINT_RE = re.compile(
    r"\b(?:methylation|CpG|histone|H[234]K\d+\w*|epigenetic\w*|telomere\w*|DNA\s+damage|DNA\s+repair|"
    r"oxidative|ROS|MDA|GSH|SOD|gene\s+expression|transcript\w*|mRNA|miRNA|lncRNA|proteom\w*|metabolom\w*|metabolite\w*|"
    r"biomarker\w*|inflammat\w*|cytokine\w*|interleukin|IL-\d+|TNF|CRP|C-reactive\s+protein|"
    r"cholesterol|triglyceride\w*|lipid\w*|HDL|LDL|glucose|insulin|HbA1c|HOMA|"
    r"BMI|body\s+mass|obesity|obese|adiposit\w*|overweight|waist|blood\s+pressure|hypertens\w*|"
    r"eGFR|GFR|creatinine|albumin\w*|BUN|uric\s+acid|ALT|AST|GGT|bilirubin|"
    r"TSH|T3|T4|fT4|fT3|TT4|TT3|thyroid|hormone\w*|cortisol|testosterone|estradiol|progesterone|hCG|"
    r"fertilit\w*|infertilit\w*|birth\s+weight|gestational|preterm|miscarriage|stillbirth|preeclampsia|sperm|semen|ovarian|endometriosis|menarche|menopause|"
    r"neurodevelop\w*|cogniti\w*|IQ|ADHD|autism|memory|depressi\w*|anxiety|behavior\w*|behaviour\w*|sleep\w*|"
    r"asthma|allerg\w*|eczema|dermatitis|rhinitis|wheez\w*|antibod\w*|vaccine|IgE|IgG|IgM|immune|lymphocyte|leukocyte|"
    r"cancer\w*|tumor\w*|tumour\w*|carcinoma|leukemia|leukaemia|lymphoma|melanoma|sarcoma|neoplasm\w*|"
    r"mortalit\w*|morbidit\w*|death\w*|disease\w*|disorder\w*|syndrome\w*|diagnos\w*|symptom\w*|hospitaliz\w*|"
    r"bone\s+mineral|BMD|osteoporosis|fracture\w*|frailt\w*|sarcopenia|gallstone\w*|anemia|anaemia|hemoglobin|haemoglobin|hematocrit|platelet\w*|"
    r"apoptosis|viabilit\w*|mitochondri\w*|microbiome|microbiota|gut\s+barrier|"
    r"kidney|renal|liver|hepatic|steatosis|fibrosis|cirrhosis|cardiovascular|stroke|myocardial|infarction|atherosclerosis|"
    r"diabetes|diabetic|COPD|pulmonary|lung\s+function|FEV1|FVC|respiratory|"
    r"ocular|cataract|glaucoma|hearing|tinnitus|dental|caries|periodont\w*|arthritis|gout|"
    r"age\s+acceleration|biological\s+age|GrimAge|PhenoAge|DunedinPACE|epigenetic\s+clock|"
    r"enzyme\w*|receptor\w*|hematolog\w*|haematolog\w*|metabolic|neurolog\w*|immunolog\w*|endocrine|"
    r"patholog\w*|lesion\w*|dysfunction|impairment|deficiency|toxicity|toxic|adverse\s+outcome)\b",
    re.I,
)

# v2.0.0 #4: analytical non-detection in tissue_accumulation_kinetics (not toxicological null)
NON_DETECTION_KINETICS_RE = re.compile(
    r"\b(?:(?:was|were)\s+not\s+detected|not\s+detected\s+(?:in|across|within)\b|"
    r"below\s+(?:the\s+)?(?:limit\s+of\s+)?(?:detection|quantification)|"
    r"<\s*(?:LOD|LOQ|MDL|MQL)|"
    r"(?:not|non)[- ]?quantifiable|"
    r"no\s+bioconcentration|did\s+not\s+(?:bio)?(?:accumulate|bioconcentrate)|"
    r"no\s+(?:detectable\s+)?(?:bio)?accumulation|no\s+detectable\b|"
    r"undetectable)\b",
    re.I,
)
CONTROL_ONLY_NON_DETECTION_RE = re.compile(
    r"\bnot\s+detected\s+in\s+(?:the\s+)?(?:unexposed\s+|untreated\s+|vehicle\s+|negative\s+)?controls?\b",
    re.I,
)

# Maximum length bounds on free-text LLM fields to prevent ReDoS / bloat
MAX_FREE_TEXT_FIELD_CHARS = 400

# Transparency-only flags emitted on edges for UI badges without blocking VERIFIED_CONSENSUS auto-promotion
INFO_ONLY_FLAGS: frozenset[str] = frozenset({"descriptive_without_p_value"})


def _count_distinct_substances_in_quote(quote_norm: str, vocab: Vocab, whole_doc_ctx: str, local_ctx: str) -> int:
    """Count distinct enabled substances or named PFAS/chemical tokens appearing in a quote (union, deduplicated)."""
    distinct_keys: set[str] = set()
    for sid in vocab.enabled_substances:
        ok, _ = vocab.matches_substance(
            sid,
            quote_norm,
            doc_context_text=whole_doc_ctx,
            allow_short_aliases=True,
            local_context_text=local_ctx,
        )
        if ok:
            distinct_keys.add(sid)
    for m in EXTRA_CHEMICAL_TOKEN_CS_RE.finditer(quote_norm):
        norm_tok = re.sub(r"\s+", "", m.group(0)).upper()
        canon_key = _EXTRA_TOKEN_TO_CANON.get(norm_tok, f"EXTRA:{norm_tok}")
        distinct_keys.add(canon_key)
    return len(distinct_keys)


def clean_dose_or_exposure(raw: Any) -> str | None:
    """Strip bare particle sizes (e.g. '500 nm', '5 μm' without concentration/dose) and empty placeholders."""
    if raw is None:
        return None
    s = normalize_text(str(raw))[:MAX_FREE_TEXT_FIELD_CHARS]
    if not s:
        return None
    if re.fullmatch(r"(?:concentration\s+not\s+reported|dose\s+not\s+reported|not\s+reported|not\s+specified|unknown|n/?a|none)", s, re.I):
        return None
    if not BARE_PARTICLE_SIZE_RE.search(s):
        return s
    # If there is a real numeric dose/concentration alongside particle size, keep the string
    if has_numeric_dose_or_concentration(s):
        return s
    # Strip bare particle sizes and residual filler tokens to test if any exposure info remains
    stripped = BARE_PARTICLE_SIZE_RE.sub(" ", s)
    stripped_no_noise = DOSE_RESIDUAL_NOISE_RE.sub(" ", stripped)
    stripped_no_noise = re.sub(r"[\s,;:()\[\]\-–—/+~]+", " ", stripped_no_noise).strip()
    if not stripped_no_noise:
        return None
    if re.search(r"concentration\s+not\s+reported|dose\s+not\s+reported", s, re.I):
        return None
    cleaned = re.sub(r"\s{2,}", " ", stripped).strip(" ,;:-()~")
    return cleaned or None


def has_numeric_dose_or_concentration(dose_str: str | None) -> bool:
    """True if dose_str contains an explicit numeric dose or concentration unit (not bare particle size)."""
    if not dose_str:
        return False
    bounded = dose_str[:MAX_FREE_TEXT_FIELD_CHARS]
    return bool(NUMERIC_DOSE_UNIT_CI_RE.search(bounded) or NUMERIC_DOSE_UNIT_CS_RE.search(bounded))



def _spans_overlap(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return max(a[0], b[0]) < min(a[1], b[1])



def methods_anchor_allowed_substances(paper: ParsedPaper, vocab: Vocab) -> set[str]:
    """Return concrete target substance_ids allowed to use a Methods anchor (strictly single-substance across FULL XML)."""
    xml_subs = paper.all_xml_substances if paper.all_xml_substances else paper.detected_substances
    xml_comps = paper.all_xml_comparators if paper.all_xml_substances else paper.detected_comparators
    if xml_comps:
        return set()
    by_domain: dict[str, list[str]] = {}
    for s in xml_subs:
        if s == "POLY:UNSPECIFIED_MP_NP" or s not in vocab.enabled_substances:
            continue
        dom = vocab.enabled_substances[s]["domain"]
        by_domain.setdefault(dom, []).append(s)
    allowed: set[str] = set()
    for dom_subs in by_domain.values():
        if len(dom_subs) == 1:
            allowed.add(dom_subs[0])
    return allowed


def _next_sentences_window(text: str, start_pos: int, max_sentences: int = 2, max_chars: int = 360) -> str:
    """Return up to max_sentences substantive sentences (within max_chars) following start_pos."""
    tail = text[start_pos : start_pos + max_chars + 120].lstrip()
    if not tail:
        return ""
    spans = _split_sentences_with_spans(tail)
    parts: list[str] = []
    substantive_count = 0
    for s_start, s_end in spans:
        seg = tail[s_start:s_end].strip()
        if not seg:
            continue
        candidate = (" ".join(parts) + " " + seg).strip() if parts else seg
        if len(candidate) > max_chars and parts:
            break
        parts.append(seg)
        # Do not count tiny parenthetical figure references like "(Fig. 2A)." against the 2-sentence window
        if not (len(seg) <= 24 and re.fullmatch(r"\([^)]{1,20}\)\.?", seg)):
            substantive_count += 1
        if substantive_count >= max_sentences:
            break
    return " ".join(parts)[:max_chars]


def validate_fact(
    raw_fact: dict[str, Any],
    paper: ParsedPaper,
    vocab: Vocab,
    study_scope: str,
) -> dict[str, Any]:
    """Validate one LLM-extracted fact against D1-D7 + ADR-007 quality/security guards."""
    out = dict(raw_fact)
    out["schema_version"] = SCHEMA_VERSION
    out["validator_version"] = VALIDATOR_VERSION
    out["pmcid"] = paper.pmcid
    out["doi"] = paper.doi
    out["xml_sha256"] = paper.xml_sha256
    out["normalizer_version"] = NORMALIZER_VERSION
    out["license_api"] = paper.license_api
    out["license_xml_flag"] = paper.license_xml_flag
    out["has_correction"] = paper.has_correction
    out["is_author_manuscript"] = paper.is_author_manuscript
    out["study_scope"] = study_scope
    out["audit_only_reasons"] = []

    def reject(code: str, detail: str) -> dict[str, Any]:
        out["validation_status"] = code
        out["validation_detail"] = detail
        return out

    # D1 & D2 paper-level guards
    if not paper.license_ok:
        return reject("REJECT_LICENSE", paper.license_reason)
    if not paper.retraction_ok:
        return reject("REJECT_RETRACTION_OR_TYPE", paper.retraction_reason)

    # D7 anti-"safe" invariant across all classification fields
    for fld in ("direction", "endpoint_category", "study_scope", "evidence_tier"):
        val = str(out.get(fld) or "")
        if SAFE_FORBIDDEN_RE.search(val):
            return reject("REJECT_POLICY", f"Forbidden safety label in {fld}: {val!r}")

    # D4 closed vocabulary & scope enforcement
    if study_scope not in vocab.enums["study_scope"]:
        return reject("REJECT_INVALID_ENUM", f"Invalid study_scope: {study_scope!r}")
    if study_scope not in ALLOWED_EXTRACT_SCOPES:
        return reject("REJECT_OUT_OF_SCOPE", f"Excluded study_scope={study_scope!r} cannot produce empirical facts")

    sid = str(out.get("substance_id") or "")
    if sid not in vocab.enabled_substances:
        return reject("REJECT_INVALID_ENUM", f"Unknown or disabled substance_id: {sid!r}")
    sub_def = vocab.enabled_substances[sid]
    out["substance_label"] = sub_def["label"]

    for enum_field in ("endpoint_category", "direction", "evidence_tier", "organism_group"):
        v = out.get(enum_field)
        if v not in vocab.enums[enum_field]:
            return reject("REJECT_INVALID_ENUM", f"Invalid {enum_field}: {v!r}")

    # Salt form validation
    rep_id = out.get("reported_form_id")
    rep_cas = out.get("reported_form_cas")
    allowed_salt_ids = {sf["dtxsid"] for sf in sub_def.get("salt_forms", []) if sf.get("dtxsid")}
    allowed_cas = set(sub_def.get("cas", [])) | {sf["cas"] for sf in sub_def.get("salt_forms", []) if sf.get("cas")}
    if rep_id is not None and rep_id not in allowed_salt_ids:
        return reject("REJECT_INVALID_ENUM", f"reported_form_id {rep_id!r} invalid for {sid}")
    if rep_cas is not None and rep_cas not in allowed_cas:
        return reject("REJECT_INVALID_ENUM", f"reported_form_cas {rep_cas!r} invalid for {sid}")

    # particle_size_class rules: required for polymers, must be null for PFAS
    psc = out.get("particle_size_class")
    if sub_def["domain"] == "pfas":
        if psc is not None:
            return reject("REJECT_INVALID_ENUM", f"particle_size_class must be null for PFAS, got {psc!r}")
    else:
        if psc not in vocab.enums["particle_size_class"]:
            return reject("REJECT_INVALID_ENUM", f"Invalid particle_size_class for polymer: {psc!r}")

    # D3 paragraph lookup (strict int — rejects bool!) and outcome-section guard (no Methods quotes!)
    para_idx = out.get("para_index")
    if not _is_strict_int(para_idx) or para_idx < 0 or para_idx >= len(paper.paragraphs):
        return reject("REJECT_SECTION_OR_SECONDARY", f"Invalid para_index: {para_idx!r}")
    para = paper.paragraphs[para_idx]
    out["section_origin"] = para.section_origin
    out["sec_path"] = para.sec_path
    out["canonical_sha256"] = para.canonical_sha256

    if para.section_origin not in ("results", "results_and_discussion"):
        return reject("REJECT_SECTION_OR_SECONDARY", f"Empirical quote must come from results/R&D, got {para.section_origin!r}")

    # D5 deterministic 1:1 quote anchoring WITH word-boundary protection (prevents PFOS inside PFOSA)
    quote_raw = out.get("quote")
    if not isinstance(quote_raw, str):
        return reject("REJECT_UNGROUNDED", "Missing quote string")
    quote_norm = normalize_text(quote_raw)
    # Prompt-injection guard across all free-text fields returned by LLM
    for fld_name, fld_val in (
        ("quote", quote_norm),
        ("substance_anchor_quote", normalize_text(str(out.get("substance_anchor_quote") or ""))),
        ("dose_or_exposure_raw", normalize_text(str(out.get("dose_or_exposure_raw") or ""))),
        ("co_exposure_raw", normalize_text(str(out.get("co_exposure_raw") or ""))),
    ):
        if fld_val and PROMPT_INJECTION_RE.search(fld_val):
            return reject("REJECT_PROMPT_INJECTION", f"{fld_name} contains prompt-injection imperative")
    if len(quote_norm) < 25 or len(quote_norm) > 600:
        return reject("REJECT_UNGROUNDED", f"Quote length {len(quote_norm)} outside [25, 600]")

    matches = _find_boundary_matches(quote_norm, para.text)
    if not matches:
        return reject("REJECT_UNGROUNDED", "Quote not found verbatim (on word boundaries) in canonical paragraph")
    occ_idx = out.get("occurrence_index", 0)
    if len(matches) > 1:
        if not _is_strict_int(occ_idx) or occ_idx < 0 or occ_idx >= len(matches):
            return reject("REJECT_UNGROUNDED", f"Ambiguous quote ({len(matches)} matches) without valid occurrence_index")
        q_start = matches[occ_idx]
    else:
        occ_idx = 0
        q_start = matches[0]
    q_end = q_start + len(quote_norm)
    out["quote"] = quote_norm
    out["quote_char_start"] = q_start
    out["quote_char_end"] = q_end
    out["occurrence_index"] = occ_idx

    # D3 secondary-citation guard on exact quote span
    quote_hits_bibr = any(_spans_overlap((q_start, q_end), sp) for sp in para.bibr_sentence_spans)
    out["has_bibr_xref"] = quote_hits_bibr
    if para.section_origin == "results_and_discussion":
        if quote_hits_bibr:
            return reject("REJECT_SECTION_OR_SECONDARY", "Quote in Results and Discussion overlaps a bibliographic citation")
        if SECONDARY_CITATION_RE.search(quote_norm):
            return reject("REJECT_SECTION_OR_SECONDARY", "Quote in Results and Discussion matches secondary-citation phrasing")

    # D6 strict substance anchor: word-boundary matched in quote, OR same paragraph / sec_path heading
    # (or Methods ONLY when the FULL XML has exactly 1 concrete target substance in that domain and 0 comparators).
    whole_doc_ctx = paper.whole_doc_text or (
        f"{paper.title}\n{paper.abstract_text}\n"
        + "\n".join(f"{p.sec_path}\n{p.text}" for p in paper.paragraphs)
    )
    local_para_ctx = f"{para.sec_path} {para.text}"
    quote_local_ctx = para.text[max(0, q_start - 150) : min(len(para.text), q_end + 150)]
    in_quote, mix_q = vocab.matches_substance(
        sid,
        quote_norm,
        doc_context_text=whole_doc_ctx,
        allow_short_aliases=True,
        local_context_text=f"{para.sec_path} {quote_local_ctx}",
    )
    is_mixture = bool(out.get("is_mixture")) or mix_q or bool(sub_def.get("default_is_mixture"))
    anchor_scope = "quote" if in_quote else None
    allow_methods_anchor = sid in methods_anchor_allowed_substances(paper, vocab)

    if not in_quote:
        anchor_raw = out.get("substance_anchor_quote")
        if isinstance(anchor_raw, str) and anchor_raw.strip():
            anchor_norm = normalize_text(anchor_raw)
            in_same_para = bool(_find_boundary_matches(anchor_norm, para.text))
            in_sec_heading = bool(_find_boundary_matches(anchor_norm, para.sec_path))
            in_methods = False
            matched_method_ctx = ""
            if not (in_same_para or in_sec_heading) and allow_methods_anchor:
                for mp in paper.paragraphs:
                    if mp.section_origin != "methods":
                        continue
                    if _find_boundary_matches(anchor_norm, mp.text) or _find_boundary_matches(anchor_norm, mp.sec_path):
                        in_methods = True
                        matched_method_ctx = f"{mp.sec_path} {mp.text}"
                        break
            if not (in_same_para or in_sec_heading or in_methods):
                return reject(
                    "REJECT_MISSING_SUBSTANCE_ANCHOR",
                    "substance_anchor_quote not found (on word boundaries) in same paragraph, parent sec_path heading, or allowed single-substance methods",
                )
            anchor_local_ctx = matched_method_ctx if in_methods else local_para_ctx
            anchor_ok, mix_a = vocab.matches_substance(
                sid,
                anchor_norm,
                doc_context_text=whole_doc_ctx,
                allow_short_aliases=True,
                local_context_text=anchor_local_ctx,
            )
            if not anchor_ok:
                return reject("REJECT_MISSING_SUBSTANCE_ANCHOR", "substance_anchor_quote does not mention claimed substance")
            is_mixture = is_mixture or mix_a
            out["substance_anchor_quote"] = anchor_norm
            anchor_scope = "same_paragraph" if in_same_para else ("sec_heading" if in_sec_heading else "methods")
        else:
            in_para, mix_p = vocab.matches_substance(
                sid,
                local_para_ctx,
                doc_context_text=whole_doc_ctx,
                allow_short_aliases=True,
                local_context_text=local_para_ctx,
            )
            if in_para:
                out["is_mixture"] = is_mixture or mix_p
                out["validation_status"] = "NEEDS_REVIEW"
                out["validation_detail"] = "Substance present in paragraph/heading but absent from quote and substance_anchor_quote"
                return out
            return reject("REJECT_MISSING_SUBSTANCE_ANCHOR", "Claimed substance not anchored in quote, paragraph, or heading")

    # v2.0.0 #3: biological/clinical endpoint gate for human_observational + other_biological
    # Strips covariate/exclusion clauses before checking so 'adjusted for BMI' or 'without chronic kidney disease'
    # cannot bypass the biological-endpoint requirement on exposure-only demographic leaks.
    if out["evidence_tier"] == "human_observational" and out["endpoint_category"] == "other_biological":
        quote_for_ep = COVARIATE_ADJUST_CLAUSE_RE.sub(" ", quote_norm)
        if not BIOLOGICAL_ENDPOINT_RE.search(quote_for_ep):
            return reject(
                "REJECT_MISSING_BIOLOGICAL_ENDPOINT",
                "human_observational + other_biological quote lacks an explicit biological or clinical endpoint term",
            )

    out["anchor_scope"] = anchor_scope

    out["is_mixture"] = is_mixture
    out["co_exposure_raw"] = normalize_text(str(out["co_exposure_raw"]))[:MAX_FREE_TEXT_FIELD_CHARS] if out.get("co_exposure_raw") else None
    cleaned_dose = clean_dose_or_exposure(out.get("dose_or_exposure_raw"))
    out["dose_or_exposure_raw"] = cleaned_dose

    # --- ADR-007 + v2.0.0 deterministic quality & epistemic guards ---
    audit_reasons: list[str] = []

    # Rule 1: non-quote attribution guard (sec_heading, same_paragraph, or methods without exposure term in quote)
    if anchor_scope in ("sec_heading", "same_paragraph", "methods"):
        if not (EXPOSURE_ATTRIBUTION_CI_RE.search(quote_norm) or EXPOSURE_ATTRIBUTION_CS_RE.search(quote_norm)):
            audit_reasons.append(
                "sec_heading_no_exposure_term" if anchor_scope == "sec_heading" else f"{anchor_scope}_no_exposure_term"
            )

    # Rule 2a (v2.0.0 expanded): follow-up lack-of-significance or wide-CI/uncertainty caveat in next 1-2 sentences
    if out["direction"] == "adverse_effect":
        followup_win = _next_sentences_window(para.text, q_end, max_sentences=2, max_chars=360)
        if followup_win and FOLLOWUP_NULL_CAVEAT_RE.search(followup_win):
            audit_reasons.append("followup_null_caveat")

    # Rule 2b: contrastive / failed-rescue quote misclassified as no_observed_effect
    if out["direction"] == "no_observed_effect":
        if CONTRASTIVE_NOE_START_RE.search(quote_norm) or CONTRASTIVE_NOE_PHRASE_RE.search(quote_norm):
            audit_reasons.append("contrastive_noe_caveat")

    # Rule 4 (v2.0.0 expanded): experimental (animal/in_vitro) NOE AND adverse_effect without numeric dose -> missing_dose_caveat
    if out["evidence_tier"] in ("animal", "in_vitro") and out["direction"] in ("no_observed_effect", "adverse_effect"):
        if not has_numeric_dose_or_concentration(cleaned_dose):
            audit_reasons.append("missing_dose_caveat")

    # Rule 5 (v2.0.0 expanded): multiple-testing correction guard incl. non-sig adjusted p/q >= 0.05 & relaxed FDR (q/P < 0.20)
    if out["direction"] == "adverse_effect":
        has_nonsig_adj = False
        for m in NON_SIG_ADJUSTED_STAT_RE.finditer(quote_norm):
            val = float(m.group(1))
            # Check operator: '<' or '<=' with > 0.05 (e.g. 'FDR-adjusted p < 0.10') or '=/:/ >=/>' with >= 0.05
            op_chunk = m.group(0)
            is_lt = "<" in op_chunk and ">" not in op_chunk
            if (is_lt and val > 0.05) or (not is_lt and val >= 0.05):
                has_nonsig_adj = True
                break
        has_relaxed_fdr = bool(
            RELAXED_FDR_RE.search(quote_norm)
            or (
                MULTIPLICITY_PARA_RE.search(para.text)
                and RELAXED_FDR_RE.search(para.text)
                and not MULTIPLICITY_QUOTE_OK_RE.search(quote_norm)
            )
        )
        if has_nonsig_adj or has_relaxed_fdr or (
            MULTIPLICITY_PARA_RE.search(para.text)
            and RAW_STAT_IN_QUOTE_RE.search(quote_norm)
            and not MULTIPLICITY_QUOTE_OK_RE.search(quote_norm)
        ):
            audit_reasons.append("multiplicity_caveat")

    # Rule 6 (v2.0.0 #1): computational / in silico / docking / secondary TK-RPF modeling guard
    quote_is_prior_comparison = bool(IN_SILICO_PRIOR_COMPARISON_RE.search(quote_norm))
    is_in_silico = (
        out["evidence_tier"] == "in_silico"
        or (bool(IN_SILICO_DIRECT_RE.search(quote_norm)) and not quote_is_prior_comparison)
        or bool(IN_SILICO_DIRECT_RE.search(para.sec_path))
        or bool(IN_SILICO_BINDING_ENERGY_RE.search(quote_norm))
        or bool(IN_SILICO_PARA_RE.search(para.text))
        or (
            bool(IN_SILICO_TITLE_RE.search(paper.title))
            and bool(IN_SILICO_TITLE_CONFIRM_RE.search(f"{quote_norm} {para.text}"))
        )
    )
    if is_in_silico:
        audit_reasons.append("in_silico_or_modeling")

    # Rule 7 (v2.0.0 #2): mixture-component attribution guard (sPCA, PCA, BKMR, WQS, quantile g-computation)
    # Fires for adverse_effect when a mixture/dimension-reduction method is active AND EITHER:
    # (a) quote references a mixture component/method/cluster with >= 2 distinct substances in the sentence, OR
    # (b) quote directly attributes an aggregate/cumulative mixture index (WQS index, cumulative PFAS, qgcomp) to one substance.
    if out["direction"] == "adverse_effect":
        has_mix_method_anywhere = bool(
            MIXTURE_METHOD_CI_RE.search(quote_norm)
            or MIXTURE_METHOD_CS_RE.search(quote_norm)
            or MIXTURE_METHOD_CI_RE.search(para.sec_path)
            or MIXTURE_METHOD_CS_RE.search(para.sec_path)
            or MIXTURE_METHOD_CI_RE.search(para.text)
            or MIXTURE_METHOD_CS_RE.search(para.text)
        )
        if has_mix_method_anywhere:
            in_quote_mix = bool(
                MIXTURE_COMPONENT_QUOTE_RE.search(quote_norm)
                or MIXTURE_METHOD_CI_RE.search(quote_norm)
                or MIXTURE_METHOD_CS_RE.search(quote_norm)
            )
            n_subs_in_quote = _count_distinct_substances_in_quote(
                quote_norm, vocab, whole_doc_ctx, f"{para.sec_path} {quote_local_ctx}"
            )
            if (in_quote_mix and n_subs_in_quote >= 2) or bool(AGGREGATE_MIXTURE_INDEX_RE.search(quote_norm)):
                audit_reasons.append("mixture_component_attribution")

    # Rule 8 (v2.0.0 #4): analytical non-detection in tissue_accumulation_kinetics (!= toxicological null)
    # Ignores 'not detected in control animals' when exposure-group accumulation is reported in the same quote.
    if out["endpoint_category"] == "tissue_accumulation_kinetics":
        quote_no_ctrl_nd = CONTROL_ONLY_NON_DETECTION_RE.sub(" ", quote_norm)
        if NON_DETECTION_KINETICS_RE.search(quote_no_ctrl_nd):
            audit_reasons.append("non_detection_not_toxicological")

    # Rule 9 (v2.0.0 #5): explicit transparency flags (combined_results_discussion + non-blocking descriptive_without_p_value)
    if para.section_origin == "results_and_discussion":
        audit_reasons.append("combined_results_discussion")
    if out["direction"] in ("adverse_effect", "no_observed_effect") and not STAT_IN_QUOTE_RE.search(quote_norm):
        audit_reasons.append("descriptive_without_p_value")

    out["audit_only_reasons"] = sorted(set(audit_reasons))
    out["validation_status"] = "VALID"
    out["validation_detail"] = "OK"
    return out


