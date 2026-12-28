"""Closed substance vocabulary loader and deterministic alias/TFA matcher."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .parser import _find_boundary_matches

LOCAL_POLYMER_CONTEXT_CI_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:microplastics?|nanoplastics?|polymers?|plastics?|particles?|"
    r"fibers?|fibres?|beads?|microbeads?|microfibers?|microfibres?|"
    r"polystyrene|polyethylene|polypropylene|polyamide|nylon|polyurethane|polylactic|polycarbonate)(?![A-Za-z0-9_])",
    re.I,
)
LOCAL_POLYMER_CONTEXT_CS_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:MPs|NPs|MNPs|PVC|PMMA|PBAT|PTFE|PA6|PA66|HDPE|LDPE|LLDPE|"
    r"PS-MPs?|PE-MPs?|PP-MPs?|PET-MPs?|PS-NPs?|PE-NPs?|PP-NPs?|PET-NPs?)(?![A-Za-z0-9_])"
)

# Author-year / citation-only paren heuristic (no doses, units, stats)

# TFA exposure proximity terms (within +/- 120 chars for bare "TFA")
TFA_EXPOSURE_PROXIMITY_CI_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:expos(?:ed|ure|ures|ing)|treat(?:ed|ment|ments)|dos(?:e|ed|es|ing)|"
    r"administer(?:ed|ing)|ingest(?:ed|ion)|drinking\s+water|rainwater|surface\s+water|groundwater|"
    r"toxicity|toxic|hepatotox\w*|immunotox\w*|developmental|reproductive|mortality|survival|serum|plasma|liver|"
    r"kidney|embryo|larva\w*|mice|mouse|rat|rats|zebrafish|human|cohort|concentration(?:s)?|"
    r"uptake|bioaccumulation|bioconcentration|BCF\w*|PFAS|ultra-?short[- ]chain|antibod\w*|IgG|IgM|"
    r"mg/kg|mg/L|\u03bcg/L|\u03bcg/mL|ng/L|ng/mL|\u03bcmol/L|mmol/L|ppm|ppb)(?![A-Za-z0-9_])",
    re.I,
)
TFA_EXPOSURE_PROXIMITY_CS_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:\u03bcM|uM|nM|mM|pM|fM)(?![A-Za-z0-9_])"
)


class Vocab:
    def __init__(self, path: Path) -> None:
        self.raw = json.loads(path.read_text(encoding="utf-8"))
        self.version: str = self.raw["vocab_version"]
        self.enums: dict[str, set[str]] = {k: set(v) for k, v in self.raw["enums"].items()}
        self.substances_by_id: dict[str, dict[str, Any]] = {}
        self.enabled_substances: dict[str, dict[str, Any]] = {}
        self._compiled: dict[str, dict[str, Any]] = {}

        self.pfas_ctx_re = self._compile_ci_list(self.raw["pfas_context_terms"])
        self.mp_ctx_re = self._compile_ci_list(self.raw["mp_np_context_terms"])

        for s in self.raw["substances"]:
            sid = s["id"]
            self.substances_by_id[sid] = s
            if s.get("enabled", s.get("enabled_v0", True)):
                self.enabled_substances[sid] = s
            self._compiled[sid] = self._compile_substance(s)

    @staticmethod
    def _word_pat(term: str) -> str:
        return r"(?<![A-Za-z0-9_])" + re.escape(term) + r"(?![A-Za-z0-9_])"

    @classmethod
    def _compile_ci_list(cls, terms: list[str]) -> re.Pattern[str]:
        parts = []
        for t in terms:
            if t.endswith("*"):
                parts.append(r"(?<![A-Za-z0-9_])" + re.escape(t[:-1]))
            else:
                parts.append(cls._word_pat(t))
        return re.compile("|".join(parts), re.I)

    def _compile_substance(self, s: dict[str, Any]) -> dict[str, Any]:
        cs_terms = list(s.get("aliases_cs", [])) + list(s.get("cas", []))
        for sf in s.get("salt_forms", []):
            if sf.get("cas"):
                cs_terms.append(sf["cas"])
        ci_terms = list(s.get("aliases_ci", []))
        mix_cs = list(s.get("mixture_aliases_cs", []))
        short_cs = list(s.get("short_aliases_cs", []))
        full_ci = list(s.get("full_names_ci", []))
        excl_ci = list(s.get("exclude_phrases_ci", []))

        cs_re = re.compile("|".join(self._word_pat(t) for t in cs_terms)) if cs_terms else None
        ci_re = re.compile("|".join(self._word_pat(t) for t in ci_terms), re.I) if ci_terms else None
        mix_re = re.compile("|".join(self._word_pat(t) for t in mix_cs)) if mix_cs else None
        short_re = re.compile("|".join(self._word_pat(t) for t in short_cs)) if short_cs else None
        full_re = re.compile("|".join(self._word_pat(t) for t in full_ci), re.I) if full_ci else None
        excl_re = re.compile("|".join(self._word_pat(t) for t in excl_ci), re.I) if excl_ci else None
        doc_excl_ci = list(s.get("doc_exclude_phrases_ci", []))
        doc_excl_re = re.compile("|".join(self._word_pat(t) for t in doc_excl_ci), re.I) if doc_excl_ci else None
        ctx_override = s.get("context_terms_override")
        ctx_re = self._compile_ci_list(ctx_override) if ctx_override else None
        return {
            "cs": cs_re,
            "ci": ci_re,
            "mix": mix_re,
            "short_cs": short_re,
            "full_ci": full_re,
            "excl_ci": excl_re,
            "doc_excl_ci": doc_excl_re,
            "ctx_override": ctx_re,
        }

    def has_domain_context(self, domain: str, full_text: str, substance_id: str | None = None) -> bool:
        if substance_id and substance_id in self._compiled and self._compiled[substance_id]["ctx_override"] is not None:
            return bool(self._compiled[substance_id]["ctx_override"].search(full_text))
        if domain == "pfas":
            return bool(self.pfas_ctx_re.search(full_text))
        if domain == "polymer":
            return bool(self.mp_ctx_re.search(full_text))
        return True

    @staticmethod
    def _has_clean_match_outside_exclusions(
        pat: re.Pattern[str],
        text: str,
        excl_re: re.Pattern[str] | None,
        window: int = 120,
        proximity_res: tuple[re.Pattern[str], ...] = (),
        local_src: str | None = None,
    ) -> bool:
        """True if at least one match of pat in text has no excl_re within +/-window (and matches proximity_res if given)."""
        if local_src is not None and local_src is not text:
            positions = _find_boundary_matches(text, local_src)
            if positions:
                src_for_window = local_src
            else:
                src_for_window = text
                positions = [0]
        else:
            src_for_window = text
            positions = [0]

        for m in pat.finditer(text):
            for pos in positions:
                abs_start = pos + m.start()
                abs_end = pos + m.end()
                win_text = src_for_window[max(0, abs_start - window) : min(len(src_for_window), abs_end + window)]
                if excl_re and excl_re.search(win_text):
                    continue
                if proximity_res and not any(pre.search(win_text) for pre in proximity_res):
                    continue
                return True
        return False

    def matches_substance(
        self,
        substance_id: str,
        text: str,
        doc_context_text: str | None = None,
        *,
        allow_short_aliases: bool = False,
        local_context_text: str | None = None,
    ) -> tuple[bool, bool]:
        """Return (matched, triggered_mixture_alias) for a given substance_id."""
        s = self.substances_by_id.get(substance_id)
        if not s:
            return False, False
        comp = self._compiled[substance_id]
        text_clean = comp["excl_ci"].sub(" ", text) if comp["excl_ci"] else text
        ctx_target = doc_context_text if doc_context_text is not None else text
        ctx_clean = comp["excl_ci"].sub(" ", ctx_target) if comp["excl_ci"] else ctx_target
        local_src = local_context_text if local_context_text is not None else text
        local_clean = comp["excl_ci"].sub(" ", local_src) if comp["excl_ci"] else local_src

        # Document-level veto (e.g., trans fatty acids / halothane / isoflurane veto TFA across entire paper)
        if comp["doc_excl_ci"] and comp["doc_excl_ci"].search(ctx_target):
            return False, False

        # Layer-2 strict full-name + local-exclusion guard (e.g. TFA vs HPLC / peptide cleavage)
        if s.get("require_full_name_in_doc") and comp["full_ci"]:
            if not self._has_clean_match_outside_exclusions(
                comp["full_ci"], ctx_target, comp["excl_ci"], window=120
            ):
                return False, False

        local_excl_blocks = bool(s.get("local_exclude_blocks_match"))
        prox_window = int(s.get("require_exposure_proximity_chars") or 0)

        if local_excl_blocks:
            hit_cs = bool(
                comp["cs"]
                and self._has_clean_match_outside_exclusions(comp["cs"], text, comp["excl_ci"], window=120, local_src=local_src)
            )
            hit_ci = bool(
                comp["ci"]
                and self._has_clean_match_outside_exclusions(comp["ci"], text, comp["excl_ci"], window=120, local_src=local_src)
            )
        else:
            hit_cs = bool(comp["cs"] and comp["cs"].search(text_clean))
            hit_ci = bool(comp["ci"] and comp["ci"].search(text_clean))

        hit_short = False
        if not (hit_cs or hit_ci) and allow_short_aliases and comp["short_cs"] and comp["full_ci"]:
            if prox_window > 0:
                # Strict exposure-proximity short alias (e.g., bare "TFA" within +/-120 chars of exposure term,
                # full name in document, domain context, and no collision phrases in +/-120 chars).
                if (
                    doc_context_text is not None
                    and self.has_domain_context(s["domain"], doc_context_text, substance_id=substance_id)
                    and self._has_clean_match_outside_exclusions(
                        comp["short_cs"],
                        text,
                        comp["excl_ci"],
                        window=prox_window,
                        proximity_res=(TFA_EXPOSURE_PROXIMITY_CI_RE, TFA_EXPOSURE_PROXIMITY_CS_RE),
                        local_src=local_src,
                    )
                ):
                    hit_short = True
            else:
                # Allow 2-3 letter polymer abbreviations (PS, PE, PP, ...) strictly case-sensitive
                # ONLY when: (1) biomedical collision phrases are stripped, (2) document has MP/NP context
                # AND the polymer's full name, AND (3) the local paragraph/heading has polymer/MP context.
                if (
                    doc_context_text is not None
                    and self.has_domain_context(s["domain"], doc_context_text, substance_id=substance_id)
                    and comp["full_ci"].search(ctx_clean)
                    and (LOCAL_POLYMER_CONTEXT_CI_RE.search(local_clean) or LOCAL_POLYMER_CONTEXT_CS_RE.search(local_clean))
                    and comp["short_cs"].search(text_clean)
                ):
                    hit_short = True

        if not (hit_cs or hit_ci or hit_short):
            return False, False
        if s.get("require_context"):
            if not self.has_domain_context(s["domain"], ctx_target, substance_id=substance_id):
                return False, False
        mix_hit = bool(s.get("default_is_mixture")) or bool(comp["mix"] and comp["mix"].search(text_clean))
        return True, mix_hit

    def detect_substances(self, text: str, full_doc_text: str) -> tuple[list[str], list[str]]:
        """Return (active_target_ids, legacy_comparator_ids)."""
        active: list[str] = []
        comparators: list[str] = []
        for sid, s in self.enabled_substances.items():
            ok, _ = self.matches_substance(sid, text, doc_context_text=full_doc_text)
            if not ok:
                continue
            if s.get("cohort") == "legacy_comparator":
                comparators.append(sid)
            else:
                active.append(sid)
        return active, comparators

    def compact_prompt_reference(self) -> str:
        lines = ["ALLOWED SUBSTANCE IDS (closed list — NEVER invent new IDs):"]
        for sid, s in self.enabled_substances.items():
            tag = f"[{s['cohort']}]"
            aliases = ", ".join((s.get("aliases_cs", []) + s.get("aliases_ci", []))[:4])
            lines.append(f"- {sid} | {s['label']} {tag} | aliases: {aliases}")
        lines.append("\nALLOWED ENUMS:")
        for k in (
            "study_scope",
            "endpoint_category",
            "direction",
            "evidence_tier",
            "organism_group",
            "particle_size_class",
        ):
            lines.append(f"- {k}: {', '.join(self.raw['enums'][k])}")
        lines.append(
            "\nPARTICLE_SIZE_CLASS GUIDE (CRITICAL):\n"
            "- For EVERY `DTXSID*` (PFAS) substance: `particle_size_class` MUST be `null`.\n"
            "- For EVERY `POLY:*` (micro/nanoplastic) substance: `particle_size_class` MUST NEVER be `null`! "
            "If size is not stated, use `\"unspecified\"`.\n"
            "- `nanoplastic_lt_1um`: exclusively particles < 1 μm (e.g., 50 nm, 100 nm, 500 nm).\n"
            "- `microplastic_1um_5mm`: exclusively particles 1 μm–5 mm, INCLUDING multiple sizes that are ALL >= 1 μm (e.g., 5 μm and 20 μm).\n"
            "- `mixed_size`: ONLY when the finding combines BOTH nanoplastic (< 1 μm) AND microplastic (1 μm–5 mm).\n"
            "- `unspecified`: for `POLY:*` when particle size is unknown or not reported.\n"
            "\nEVIDENCE_TIER GUIDE:\n"
            "- `in_silico`: molecular docking, MD simulation, QSAR/QSTR, PBPK/toxicokinetic modeling, or secondary RPF reanalysis.\n"
            "- `cell_free`: experimental cell-free biochemical/receptor/protein-binding assays (NOT computational docking).\n"
            "\nORGANISM_GROUP GUIDE:\n"
            "- Always verify `organism_group` from TITLE, ABSTRACT, and METHODS — never guess `mouse`.\n"
            "- Drosophila / fruit flies / C. elegans / rotifers / Daphnia / earthworms / mussels -> `invertebrate`; "
            "Danio rerio / zebrafish -> `fish`; mice -> `mouse`; rats -> `rat`; humans / patients / children -> `human`.\n"
            "\nENDPOINT BOUNDARY GUIDE:\n"
            "- oxidative_stress_inflammation: ROS, MDA, SOD/CAT/GSH, CRP, TNF-alpha, IL-6, IL-1beta, IL-10, local tissue inflammation/leukocyte infiltration.\n"
            "- immunotoxicity: adaptive immune response, vaccine antibody titers, lymphocyte subsets, spleen/thymus atrophy, infection susceptibility.\n"
            "- reproductive_developmental: sperm/egg quality, fertility, gonads, pregnancy, birth weight, malformations, hatching, AND embryo/larval mortality or developmental defects (e.g., zebrafish embryos/larvae 0-5 dpf).\n"
            "- gut_microbiome: gut/intestinal microbiota dysbiosis, intestinal barrier permeability/integrity, bowel wall thickness, strictures, bowel/colonic inflammation, IBD / Crohn's disease / ulcerative colitis severity or progression (do NOT put IBD/intestinal disease outcomes in other_biological).\n"
            "- tissue_accumulation_kinetics: organ/serum/tissue concentrations, half-life, urine/serum ratio, bioaccumulation factor (BCF/BAF), barrier translocation. For purely descriptive kinetic values (half-life, serum/urine ratio, clearance without explicit harm evaluation), set `direction` to `\"unclear\"` (NOT `no_observed_effect`).\n"
            "- general_toxicity_mortality: survival, lifespan, mortality, LD50, or body/organ weight alone in ADULT/JUVENILE organisms (NOT embryos/larvae) without specific organ injury.\n"
            "- other_biological: use ONLY as a last resort when no specific organ/system category above applies."
        )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
