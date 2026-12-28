#!/usr/bin/env python3
"""Deterministic static Atlas (site/) & open-data exporter for TraceProof (ADR-007, ADR-010).

Zero external dependencies (Python 3.10+ stdlib only) and zero AI-generated prose:
- Copies strict-CSP static frontend assets from `src/traceproof/web/` (single source of truth):
  * index.html, atlas.css, i18n.js, atlas.js, site-config.json, _headers, icons/*.svg
- Supports `--ui-only` synchronization (`sync_site_ui`) that updates frontend files without
  touching a single byte of frozen `site/data/*` (ADR-008 / ADR-010).
- Full `build_site` also exports:
  * site/data/atlas.json
  * site/data/traceproof_edges.jsonl (canonical, lossless, with quote_verbatim_sha256)
  * site/data/traceproof_edges.csv (formula-injection hardened incl. leading whitespace)
  * site/data/traceproof_rollup.csv (deduplicated study-level rollup incl. 'mixed')
  * site/data/metadata.json (provenance, versions, funnel, audit scorecard)
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import sqlite3
import urllib.parse
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .consensus import aggregate_paper_directions, compute_edge_id
from .parser import (
    NORMALIZER_VERSION,
    SCHEMA_VERSION,
    VALIDATOR_VERSION,
    normalize_text,
    sha256_text,
    strip_control_and_bidi,
)
from .storage import DEFAULT_DB_NAME
from .validator import clean_dose_or_exposure
from .vocab import Vocab

PMCID_RE = re.compile(r"^PMC\d+$")
DOI_PREFIX_RE = re.compile(r"^10\.\d{4,9}/\S+$")
CSV_FORMULA_CHARS = frozenset({"=", "+", "-", "@"})
CSV_CONTROL_PREFIXES = ("\t", "\r", "\n")

WEB_DIR = Path(__file__).resolve().parent / "web"

# Explicit allowlist of static UI assets copied from src/traceproof/web/ into site/
# (deliberately excludes src/traceproof/web/README.md).
SITE_UI_FILES: tuple[str, ...] = (
    "index.html",
    "404.html",
    "atlas.css",
    "i18n.js",
    "atlas.js",
    "site-config.json",
    "_headers",
    "icons/logo.svg",
    "icons/tier-human-clinical.svg",
    "icons/tier-human-obs.svg",
    "icons/tier-animal.svg",
    "icons/tier-invitro.svg",
    "icons/tier-modeling.svg",
    "icons/tier-unclear.svg",
    "icons/social-github.svg",
    "icons/social-x.svg",
    "icons/social-linkedin.svg",
    "icons/social-bluesky.svg",
    "fonts/inter-latin.woff2",
    "fonts/inter-latin-ext.woff2",
    "fonts/newsreader-latin.woff2",
    "fonts/newsreader-latin-ext.woff2",
    "fonts/OFL-Inter.txt",
    "fonts/OFL-Newsreader.txt",
)

# Binary assets cannot be reviewed as text, so their exact bytes are pinned (ADR-012).
FONT_SHA256: dict[str, str] = {
    "fonts/inter-latin.woff2": "547e20084dd8c790810ed9d511253308763e1843eaf701fcb2119e6f317074fc",
    "fonts/inter-latin-ext.woff2": "94a98d06adb9dec204fdd3e93b5f4358959297d6757c6643a48b780ee71ffe4b",
    "fonts/newsreader-latin.woff2": "1324affc60532a1418ce00af89530b32dce822c048b93975aadef56807386d9d",
    "fonts/newsreader-latin-ext.woff2": "d999ca4a8c4bf2c4d712420c8e39fe9dfc835f1bacc8ca0909f4e981a269f73b",
}

ENDPOINT_LABELS = {
    "hepatotoxicity": "Liver (Hepatotoxicity)",
    "nephrotoxicity": "Kidney (Nephrotoxicity)",
    "pulmonary_respiratory": "Lung & Respiratory",
    "endocrine_disruption": "Endocrine System",
    "reproductive_developmental": "Reproductive & Developmental",
    "immunotoxicity": "Immune System",
    "neurotoxicity": "Nervous System & Behavior",
    "oxidative_stress_inflammation": "Oxidative Stress & Inflammation",
    "cardiovascular_metabolic": "Cardiovascular & Metabolic",
    "gut_microbiome": "Gut & Microbiome",
    "carcinogenicity_genotoxicity": "Genotoxicity & Carcinogenicity",
    "tissue_accumulation_kinetics": "Bioaccumulation & Kinetics",
    "general_toxicity_mortality": "Survival & General Toxicity",
    "other_biological": "Other Biological Endpoints",
}

ENDPOINT_SHORT_LABELS = {
    "hepatotoxicity": "Liver",
    "nephrotoxicity": "Kidney",
    "pulmonary_respiratory": "Respiratory",
    "endocrine_disruption": "Endocrine",
    "reproductive_developmental": "Repro / Dev",
    "immunotoxicity": "Immune",
    "neurotoxicity": "Neuro",
    "oxidative_stress_inflammation": "OxStress / Infl.",
    "cardiovascular_metabolic": "Cardio / Metab",
    "gut_microbiome": "Gut / Microb.",
    "carcinogenicity_genotoxicity": "Geno / Carc.",
    "tissue_accumulation_kinetics": "Kinetics",
    "general_toxicity_mortality": "Mortality / Gen.",
    "other_biological": "Other",
}

TIER_META = {
    "human_clinical": {"code": "H", "rank": 5, "label": "Human clinical (experimental)"},
    "human_observational": {"code": "H", "rank": 4, "label": "Human observational (association != causation)"},
    "animal": {"code": "A", "rank": 3, "label": "Animal (experimental in vivo)"},
    "in_vitro": {"code": "V", "rank": 2, "label": "In vitro (experimental cell assay)"},
    "cell_free": {"code": "CF", "rank": 1, "label": "Cell-free (molecular assay)"},
    "in_silico": {"code": "IS", "rank": 0, "label": "In silico / modeling (computational, non-empirical)"},
    "unclear": {"code": "U", "rank": -1, "label": "Evidence tier unclear"},
}

DISPLAY_LABEL_OVERRIDES = {
    "DTXSID80892506": "6:2 Cl-PFESA",
    "DTXSID40892507": "8:2 Cl-PFESA",
    "DTXSID70191136": "PFMOPrA",
}


def clean_display_label(substance_id: str, raw_label: str | None) -> str:
    """Return clean public display label without parenthetical commercial/brand aliases (CORRECTIONS.md §5.7)."""
    if substance_id in DISPLAY_LABEL_OVERRIDES:
        return DISPLAY_LABEL_OVERRIDES[substance_id]
    return str(raw_label or substance_id)


DEFAULT_REPO_ISSUES_URL = "https://github.com/traceproof-net/traceproof/issues/new"


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Compute 95% Wilson score interval as (low_pct, high_pct) in [0.0, 100.0]."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1)


def safe_epmc_url(pmcid: str) -> str:
    if pmcid and PMCID_RE.fullmatch(pmcid):
        return f"https://europepmc.org/article/PMC/{pmcid}"
    return ""


def safe_doi_url(doi: str | None) -> str:
    if not doi:
        return ""
    cleaned = strip_control_and_bidi(doi).strip()
    if not cleaned:
        return ""
    if ".." in cleaned or "\\" in cleaned or any(ord(ch) < 32 or ch in ('"', "'", "<", ">", " ") for ch in cleaned):
        return ""
    if cleaned.lower().startswith(("http://", "https://", "javascript:", "data:")):
        return ""
    if not DOI_PREFIX_RE.fullmatch(cleaned):
        return ""
    return "https://doi.org/" + urllib.parse.quote(cleaned, safe="/:._-()")


def safe_challenge_url(base_issues_url: str, edge_id: str, pmcid: str, substance_id: str) -> str:
    """Build a safely URL-encoded GitHub Issue link for 'Challenge an edge'."""
    if not base_issues_url.startswith("https://"):
        return ""
    params = urllib.parse.urlencode({
        "template": "challenge-edge.yml",
        "title": f"Challenge edge {edge_id} ({pmcid})",
        "edge_id": edge_id,
        "pmcid": pmcid,
        "substance_id": substance_id,
    })
    return f"{base_issues_url.rstrip('?')}?{params}"


def csv_safe_value(val: Any) -> Any:
    """Neutralize spreadsheet formula injection (=, +, -, @, TAB, CR, LF) including leading whitespace bypasses."""
    if not isinstance(val, str) or not val:
        return val
    cleaned = strip_control_and_bidi(val)
    stripped_lead = cleaned.lstrip(" \t\r\n")
    if cleaned[0] in CSV_CONTROL_PREFIXES or (stripped_lead and stripped_lead[0] in CSV_FORMULA_CHARS):
        return "'" + cleaned
    return cleaned


def _extract_authors(meta_json: str | None) -> str:
    if not meta_json:
        return ""
    try:
        meta = json.loads(meta_json)
    except Exception:
        return ""
    auth_str = strip_control_and_bidi(str(meta.get("authorString") or "")).strip()
    if auth_str:
        parts = [p.strip().rstrip(".") for p in auth_str.split(",") if p.strip()]
        if len(parts) > 3:
            return f"{parts[0]} et al."
        return auth_str.rstrip(".")
    authors = (meta.get("authorList") or {}).get("author") or []
    names = [
        strip_control_and_bidi(str(a.get("fullName") or a.get("lastName") or "")).strip()
        for a in authors
        if isinstance(a, dict)
    ]
    names = [n for n in names if n]
    if not names:
        return ""
    if len(names) > 3:
        return f"{names[0]} et al."
    return ", ".join(names)


def _load_optional_json(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_atlas_dataset(
    db_path: Path,
    vocab_path: Path,
    *,
    audit_scorecard_path: Path | None = None,
    repo_issues_url: str = DEFAULT_REPO_ISSUES_URL,
    release_label: str = "Public Preview v0.2",
) -> dict[str, Any]:
    if not str(repo_issues_url or "").strip().startswith("https://"):
        raise ValueError(f"repo_issues_url must use https:// scheme, got {repo_issues_url!r}")
    vocab = Vocab(vocab_path)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        pipe_meta: dict[str, str] = {}
        if "pipeline_metadata" in tables:
            pipe_meta = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM pipeline_metadata").fetchall()}

        denominators: dict[str, dict[str, Any]] = {}
        if "epmc_denominators" in tables:
            for r in conn.execute("SELECT * FROM epmc_denominators").fetchall():
                denominators[r["substance_id"]] = {
                    "substance_id": r["substance_id"],
                    "total_epmc_hits": int(r["total_epmc_hits"]),
                    "oa_cc_hits": int(r["oa_cc_hits"]),
                    "fetched_utc": r["fetched_utc"],
                }

        sieve_counts = dict(
            conn.execute("SELECT sieve_status, COUNT(*) FROM papers GROUP BY sieve_status").fetchall()
        )
        total_papers = sum(sieve_counts.values())
        pass_papers = sieve_counts.get("PASS", 0)

        screened_pass_by_sub: dict[str, int] = defaultdict(int)
        for (det_json,) in conn.execute(
            "SELECT detected_substances_json FROM papers WHERE sieve_status='PASS' AND retraction_ok=1 AND license_ok=1"
        ).fetchall():
            if not det_json:
                continue
            try:
                for sid in json.loads(det_json):
                    screened_pass_by_sub[sid] += 1
            except Exception:
                pass

        model_rows = conn.execute(
            "SELECT DISTINCT model_a, model_b FROM consensus_edges ORDER BY model_a, model_b"
        ).fetchall()
        model_pairs = [f"{r['model_a']} + {r['model_b']}" for r in model_rows]

        paired_papers = conn.execute(
            """
            SELECT COUNT(DISTINCT a.pmcid)
            FROM extractions a
            JOIN extractions b ON a.pmcid = b.pmcid AND a.model_family < b.model_family
            JOIN papers p ON p.pmcid = a.pmcid
            WHERE a.error_text IS NULL AND b.error_text IS NULL
              AND p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
            """
        ).fetchone()[0]

        scope_counts = dict(
            conn.execute(
                """
                SELECT study_scope, COUNT(*)
                FROM extractions
                WHERE error_text IS NULL AND study_scope IS NOT NULL
                GROUP BY study_scope
                """
            ).fetchall()
        )

        all_status_counts = dict(
            conn.execute(
                """
                SELECT ce.status, COUNT(*)
                FROM consensus_edges ce
                JOIN papers p ON p.pmcid = ce.pmcid
                WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
                GROUP BY ce.status
                """
            ).fetchall()
        )

        ce_cols = {r[1] for r in conn.execute("PRAGMA table_info(consensus_edges)").fetchall()}
        has_edge_id_col = "edge_id" in ce_cols
        has_qsha_col = "quote_verbatim_sha256" in ce_cols
        has_flags_col = "flags_json" in ce_cols

        sel_edge_id = "ce.edge_id" if has_edge_id_col else "NULL AS edge_id"
        sel_qsha = "ce.quote_verbatim_sha256" if has_qsha_col else "NULL AS quote_verbatim_sha256"
        sel_flags = "ce.flags_json" if has_flags_col else "NULL AS flags_json"

        edge_rows = conn.execute(
            f"""
            SELECT ce.id, {sel_edge_id}, {sel_qsha}, {sel_flags},
                   ce.pmcid, p.doi, p.pmid, p.pub_year, p.journal, p.title,
                   p.license_api, p.license_xml_flag, p.has_correction, p.is_author_manuscript,
                   p.meta_json,
                   ce.model_a, ce.model_b, ce.substance_id, ce.substance_label,
                   ce.evidence_tier, ce.organism_group, ce.particle_size_class,
                   ce.endpoint_category, ce.direction, ce.is_mixture, ce.section_origin,
                   ce.para_index, ce.quote_iou, ce.quote_a, ce.quote_b,
                   ce.dose_a, ce.dose_b, ce.status, par.sec_path, par.canonical_sha256
            FROM consensus_edges ce
            JOIN papers p ON p.pmcid = ce.pmcid
            LEFT JOIN paragraphs par ON par.pmcid = ce.pmcid AND par.para_index = ce.para_index
            WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
              AND ce.status IN ('VERIFIED_CONSENSUS', 'CONSENSUS_AUDIT_ONLY', 'DISPUTED')
            ORDER BY ce.pmcid, ce.para_index, ce.substance_id, ce.endpoint_category, ce.id
            """
        ).fetchall()

        validator_ver = pipe_meta.get("validator_version", VALIDATOR_VERSION)
        vocab_ver = pipe_meta.get("vocab_version", vocab.version)
        prompt_sha = pipe_meta.get("prompt_sha256", "")
        last_recheck_utc = pipe_meta.get("last_recheck_utc", "")

        edges: list[dict[str, Any]] = []
        author_cache: dict[str, str] = {}
        for r in edge_rows:
            pmcid = r["pmcid"]
            if pmcid not in author_cache:
                author_cache[pmcid] = _extract_authors(r["meta_json"])
            sid = r["substance_id"]
            sub_def = vocab.substances_by_id.get(sid, {})
            qa = normalize_text(r["quote_a"] or "")
            qb = normalize_text(r["quote_b"] or "")
            non_empty = [q for q in (qa, qb) if q]
            canon_quote = min(non_empty) if non_empty else ""
            edge_dir = r["direction"] or "unclear"
            eid = r["edge_id"] or compute_edge_id(
                pmcid,
                sid,
                r["evidence_tier"] or "unclear",
                r["organism_group"] or "unclear",
                r["particle_size_class"],
                r["endpoint_category"] or "other_biological",
                bool(r["is_mixture"]),
                int(r["para_index"] or 0),
                canon_quote,
                direction=edge_dir,
            )
            q_sha = r["quote_verbatim_sha256"] or sha256_text(canon_quote)
            try:
                flags = json.loads(r["flags_json"] or "[]")
            except Exception:
                flags = []
            cas_list = list(sub_def.get("cas") or [])
            edges.append({
                "edge_id": eid,
                "pmcid": pmcid,
                "authors": author_cache[pmcid],
                "doi": strip_control_and_bidi(r["doi"] or "").strip(),
                "pmid": strip_control_and_bidi(r["pmid"] or "").strip(),
                "pub_year": r["pub_year"],
                "journal": strip_control_and_bidi(r["journal"] or "").strip(),
                "title": normalize_text(r["title"] or ""),
                "license_api": r["license_api"] or "",
                "license_xml_flag": r["license_xml_flag"] or "",
                "has_correction": bool(r["has_correction"]),
                "is_author_manuscript": bool(r["is_author_manuscript"]),
                "model_a": r["model_a"],
                "model_b": r["model_b"],
                "validator_version": validator_ver,
                "vocab_version": vocab_ver,
                "normalizer_version": NORMALIZER_VERSION,
                "substance_id": sid,
                "substance_label": clean_display_label(sid, sub_def.get("label") or r["substance_label"] or sid),
                "cas": cas_list[0] if cas_list else "",
                "cas_note": sub_def.get("cas_note", ""),
                "domain": sub_def.get("domain", "unknown"),
                "cohort": sub_def.get("cohort", "unknown"),
                "evidence_tier": r["evidence_tier"] or "unclear",
                "organism_group": r["organism_group"] or "unclear",
                "particle_size_class": r["particle_size_class"],
                "endpoint_category": r["endpoint_category"] or "other_biological",
                "direction": edge_dir,
                "is_mixture": bool(r["is_mixture"]),
                "section_origin": r["section_origin"] or "",
                "sec_path": normalize_text(r["sec_path"] or ""),
                "para_index": int(r["para_index"] or 0),
                "canonical_sha256": r["canonical_sha256"] or "",
                "quote_verbatim_sha256": q_sha,
                "quote_iou": r["quote_iou"],
                "quote_a": qa,
                "quote_b": qb,
                "dose_a": clean_dose_or_exposure(r["dose_a"]) or "",
                "dose_b": clean_dose_or_exposure(r["dose_b"]) or "",
                "flags": flags,
                "status": r["status"],
                "epmc_url": safe_epmc_url(pmcid),
                "doi_url": safe_doi_url(r["doi"]),
                "challenge_url": safe_challenge_url(repo_issues_url, eid, pmcid, sid),
            })

        rollups_verified = aggregate_paper_directions(edges, include_audit_only=False)
        rollups_all = aggregate_paper_directions(edges, include_audit_only=True)

        verified_keys = {
            (
                r["pmcid"], r["substance_id"], r["evidence_tier"], r["organism_group"],
                r.get("particle_size_class"), r["endpoint_category"], bool(r["is_mixture"]),
            )
            for r in rollups_verified
        }
        verified_dir_map = {
            (
                r["pmcid"], r["substance_id"], r["evidence_tier"], r["organism_group"],
                r.get("particle_size_class"), r["endpoint_category"], bool(r["is_mixture"]),
            ): r["aggregated_direction"]
            for r in rollups_verified
        }

        paper_meta = {e["pmcid"]: e for e in edges}
        for row in rollups_all:
            k = (
                row["pmcid"], row["substance_id"], row["evidence_tier"], row["organism_group"],
                row.get("particle_size_class"), row["endpoint_category"], bool(row["is_mixture"]),
            )
            sub_def = vocab.substances_by_id.get(row["substance_id"], {})
            row["in_verified_only"] = k in verified_keys
            row["verified_only_direction"] = verified_dir_map.get(k, "")
            row["substance_label"] = clean_display_label(row["substance_id"], sub_def.get("label", row["substance_id"]))
            row["cas"] = (sub_def.get("cas") or [""])[0]
            row["cohort"] = sub_def.get("cohort", "unknown")
            row["domain"] = sub_def.get("domain", "unknown")
            pm = paper_meta.get(row["pmcid"], {})
            row["authors"] = pm.get("authors", "")
            row["pub_year"] = pm.get("pub_year")
            row["journal"] = pm.get("journal", "")
            row["doi"] = pm.get("doi", "")
            row["license_api"] = pm.get("license_api", "")
            row["title"] = pm.get("title", "")
            row["epmc_url"] = safe_epmc_url(row["pmcid"])

        catalog = []
        for sid, s in vocab.enabled_substances.items():
            den = denominators.get(sid) or {}
            catalog.append({
                "id": sid,
                "label": clean_display_label(sid, s["label"]),
                "cas": (s.get("cas") or [""])[0],
                "cas_note": s.get("cas_note", ""),
                "domain": s["domain"],
                "cohort": s["cohort"],
                "aliases_search": " ".join(list(s.get("aliases_cs", []))[:8] + list(s.get("aliases_ci", []))[:3]),
                "total_epmc_hits": den.get("total_epmc_hits"),
                "oa_cc_hits": den.get("oa_cc_hits"),
                "screened_pass_papers": screened_pass_by_sub.get(sid, 0),
            })

        by_paper: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for e in edges:
            if e["status"] in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY"):
                by_paper[e["pmcid"]].append(e)

        head_to_head: list[dict[str, Any]] = []
        for pmcid, pedges in sorted(by_paper.items()):
            pfas_only = [e for e in pedges if e["cohort"] in ("pfas_replacement", "legacy_comparator")]
            reps = sorted({e["substance_label"] for e in pfas_only if e["cohort"] == "pfas_replacement"})
            legs = sorted({e["substance_label"] for e in pfas_only if e["cohort"] == "legacy_comparator"})
            if reps and legs:
                ep_cohorts: dict[str, set[str]] = defaultdict(set)
                for e in pfas_only:
                    ep_cohorts[e["endpoint_category"]].add(e["cohort"])
                shared_eps = {ep for ep, cohs in ep_cohorts.items() if len(cohs) == 2}
                first = pfas_only[0]
                sorted_edges = sorted(
                    pfas_only,
                    key=lambda x: (0 if x["endpoint_category"] in shared_eps else 1, x["endpoint_category"], x["cohort"], x["substance_label"]),
                )
                head_to_head.append({
                    "pmcid": pmcid,
                    "authors": first["authors"],
                    "title": first["title"],
                    "pub_year": first["pub_year"],
                    "journal": first["journal"],
                    "doi": first["doi"],
                    "doi_url": first["doi_url"],
                    "license_api": first["license_api"],
                    "epmc_url": first["epmc_url"],
                    "replacements": reps,
                    "comparators": legs,
                    "shared_endpoints": sorted(shared_eps),
                    "edge_count": len(sorted_edges),
                    "edges": [
                        {
                            "edge_id": e["edge_id"],
                            "substance_id": e["substance_id"],
                            "substance_label": e["substance_label"],
                            "cohort": e["cohort"],
                            "endpoint_category": e["endpoint_category"],
                            "shared_endpoint": e["endpoint_category"] in shared_eps,
                            "direction": e["direction"],
                            "evidence_tier": e["evidence_tier"],
                            "organism_group": e["organism_group"],
                            "status": e["status"],
                            "dose_a": e["dose_a"],
                            "quote_a": e["quote_a"],
                        }
                        for e in sorted_edges
                    ],
                })
        head_to_head.sort(key=lambda h: (-len(h["shared_endpoints"]), -h["edge_count"], h["pmcid"]))

        consensus_edges_only = [e for e in edges if e["status"] in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY")]
        unique_consensus_studies = len({e["pmcid"] for e in consensus_edges_only})
        unique_substances_with_consensus = len({e["substance_id"] for e in consensus_edges_only})
        generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        audit_scorecard = _load_optional_json(audit_scorecard_path)

        metadata = {
            "project": "TraceProof",
            "release": release_label,
            "generated_utc": generated_utc,
            "last_recheck_utc": last_recheck_utc or "Not yet recorded",
            "denominators_fetched_utc": pipe_meta.get("denominators_fetched_utc", ""),
            "schema_version": SCHEMA_VERSION,
            "validator_version": validator_ver,
            "vocab_version": vocab_ver,
            "normalizer_version": NORMALIZER_VERSION,
            "prompt_sha256": prompt_sha,
            "model_pairs": model_pairs,
            "license_data": "CC-BY-4.0",
            "license_code": "MIT",
            "repo_issues_url": repo_issues_url,
            "summary": {
                "total_papers": total_papers,
                "pass_papers": pass_papers,
                "paired_papers": paired_papers,
                "unique_consensus_studies": unique_consensus_studies,
                "consensus_records": len(consensus_edges_only),
                "verified_count": sum(1 for e in edges if e["status"] == "VERIFIED_CONSENSUS"),
                "audit_only_count": sum(1 for e in edges if e["status"] == "CONSENSUS_AUDIT_ONLY"),
                "disputed_count": sum(1 for e in edges if e["status"] == "DISPUTED"),
                "single_model_count": all_status_counts.get("SINGLE_MODEL", 0),
                "audit_rejected_count": all_status_counts.get("AUDIT_REJECTED", 0),
                "unique_substances_with_consensus": unique_substances_with_consensus,
                "mixed_rollup_count": sum(1 for r in rollups_all if r["aggregated_direction"] == "mixed"),
                "head_to_head_papers": len(head_to_head),
                "sieve_counts": sieve_counts,
                "scope_counts": scope_counts,
                "edge_status_counts": all_status_counts,
            },
            "audit_scorecard": audit_scorecard,
        }

        return {
            "metadata": metadata,
            "endpoints": list(vocab.raw["enums"]["endpoint_category"]),
            "endpoint_labels": ENDPOINT_LABELS,
            "endpoint_short_labels": ENDPOINT_SHORT_LABELS,
            "evidence_tiers": list(vocab.raw["enums"]["evidence_tier"]),
            "tier_meta": TIER_META,
            "catalog": catalog,
            "edges": edges,
            "rollups": rollups_all,
            "head_to_head": head_to_head,
        }
    finally:
        conn.close()


def write_edges_jsonl(edges: list[dict[str, Any]], out_path: Path) -> int:
    """Write canonical, lossless JSON Lines export with quote_verbatim_sha256 and full CC-BY attribution."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as f:
        for e in edges:
            f.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
    return len(edges)


def write_edges_csv(edges: list[dict[str, Any]], out_path: Path) -> int:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "edge_id", "pmcid", "authors", "pub_year", "journal", "title", "doi",
        "license_api", "license_xml_flag", "has_correction", "is_author_manuscript",
        "domain", "cohort", "substance_id", "substance_label", "cas",
        "evidence_tier", "organism_group", "particle_size_class",
        "endpoint_category", "direction", "is_mixture",
        "section_origin", "sec_path", "para_index",
        "model_a", "model_b", "validator_version", "vocab_version", "normalizer_version",
        "quote_iou", "canonical_sha256", "quote_verbatim_sha256", "flags", "status",
        "dose_a", "dose_b", "quote_a", "quote_b", "epmc_url", "doi_url", "challenge_url",
    ]
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for e in edges:
            row = dict(e)
            row["flags"] = "; ".join(e.get("flags") or [])
            w.writerow({k: csv_safe_value(row.get(k)) for k in fields})
    return len(edges)


def write_rollup_csv(rollups: list[dict[str, Any]], out_path: Path) -> int:
    """Write deduplicated paper-level rollup (1 row per study x substance x endpoint x context) with CC-BY attribution."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "pmcid", "authors", "pub_year", "journal", "doi", "license_api",
        "domain", "cohort", "substance_id", "substance_label", "cas",
        "evidence_tier", "organism_group", "particle_size_class",
        "endpoint_category", "is_mixture",
        "aggregated_direction", "in_verified_only", "verified_only_direction",
        "title", "epmc_url",
    ]
    with out_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rollups:
            w.writerow({k: csv_safe_value(r.get(k)) for k in fields})
    return len(rollups)


def sync_site_ui(site_dir: Path, *, web_dir: Path = WEB_DIR) -> dict[str, Any]:
    """Synchronize explicit static UI assets from src/traceproof/web/ to site/ without touching site/data/*."""
    site_dir.mkdir(parents=True, exist_ok=True)
    synced: list[str] = []
    for rel in SITE_UI_FILES:
        src = web_dir / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing required web UI source asset: {src}")
        dst = site_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in FONT_SHA256:
            dst.write_bytes(src.read_bytes())
        else:
            content = src.read_text(encoding="utf-8").replace("\r\n", "\n")
            dst.write_text(content, encoding="utf-8", newline="\n")
        synced.append(rel)
    return {
        "site_dir": str(site_dir),
        "ui_files_synced": len(synced),
        "data_touched": False,
    }


def check_site_ui_sync(site_dir: Path, *, web_dir: Path = WEB_DIR) -> list[str]:
    """Verify byte-level (LF-normalized) synchronization between src/traceproof/web/ and site/ UI files."""
    errors: list[str] = []
    for rel in SITE_UI_FILES:
        src = web_dir / rel
        dst = site_dir / rel
        if not src.is_file():
            errors.append(f"Missing web source file: src/traceproof/web/{rel}")
            continue
        if not dst.is_file():
            errors.append(f"Missing synced site UI file: site/{rel}")
            continue
        if rel in FONT_SHA256:
            for where, p in (("src/traceproof/web", src), ("site", dst)):
                if hashlib.sha256(p.read_bytes()).hexdigest() != FONT_SHA256[rel]:
                    errors.append(f"Font does not match its pinned SHA-256: {where}/{rel}")
            continue
        src_norm = src.read_bytes().replace(b"\r\n", b"\n")
        dst_norm = dst.read_bytes().replace(b"\r\n", b"\n")
        if src_norm != dst_norm:
            errors.append(f"Out-of-sync UI file between src/traceproof/web/{rel} and site/{rel} (run render-site --ui-only)")
    return errors


def build_site(
    db_path: Path,
    vocab_path: Path,
    site_dir: Path,
    *,
    audit_scorecard_path: Path | None = None,
    repo_issues_url: str = DEFAULT_REPO_ISSUES_URL,
    release_label: str = "Public Preview v0.2",
    overwrite_data: bool = True,
) -> dict[str, Any]:
    """Generate the complete strict-CSP static TraceProof site directory."""
    site_dir.mkdir(parents=True, exist_ok=True)
    data_dir = site_dir / "data"
    if not overwrite_data and (data_dir / "atlas.json").is_file():
        raise RuntimeError(
            f"Refusing to overwrite frozen data files in {data_dir}. "
            "Use --ui-only to sync frontend assets safely, or pass --overwrite-data explicitly for a full data rebuild."
        )
    data_dir.mkdir(parents=True, exist_ok=True)

    dataset = load_atlas_dataset(
        db_path,
        vocab_path,
        audit_scorecard_path=audit_scorecard_path,
        repo_issues_url=repo_issues_url,
        release_label=release_label,
    )

    sync_site_ui(site_dir)

    (data_dir / "atlas.json").write_text(
        json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    (data_dir / "metadata.json").write_text(
        json.dumps(dataset["metadata"], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    n_jsonl = write_edges_jsonl(dataset["edges"], data_dir / "traceproof_edges.jsonl")
    n_csv = write_edges_csv(dataset["edges"], data_dir / "traceproof_edges.csv")
    n_roll = write_rollup_csv(dataset["rollups"], data_dir / "traceproof_rollup.csv")

    return {
        "site_dir": str(site_dir),
        "edges_jsonl": n_jsonl,
        "edges_csv": n_csv,
        "rollup_csv": n_roll,
        "consensus_records": dataset["metadata"]["summary"]["consensus_records"],
        "unique_consensus_studies": dataset["metadata"]["summary"]["unique_consensus_studies"],
    }


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(description="Deterministic static Atlas (site/) generator for TraceProof")
    parser.add_argument("--db", default=str(repo_root / "data" / DEFAULT_DB_NAME))
    parser.add_argument("--vocab", default=str(repo_root / "vocab" / "vocab_v1.json"))
    parser.add_argument("--site-dir", default=str(repo_root / "site"))
    parser.add_argument("--audit-scorecard", default="", help="Optional path to audit scorecard JSON")
    parser.add_argument("--repo-issues-url", default=DEFAULT_REPO_ISSUES_URL)
    parser.add_argument("--ui-only", action="store_true", help="Sync only static UI files from src/traceproof/web/ without touching site/data/*")
    parser.add_argument("--overwrite-data", action="store_true", help="Allow overwriting existing site/data/* files during full rebuild")
    args = parser.parse_args()

    if args.ui_only:
        res = sync_site_ui(Path(args.site_dir))
        print(json.dumps(res, ensure_ascii=False), flush=True)
        return

    sc_path = Path(args.audit_scorecard) if args.audit_scorecard else None
    res = build_site(
        Path(args.db),
        Path(args.vocab),
        Path(args.site_dir),
        audit_scorecard_path=sc_path,
        repo_issues_url=args.repo_issues_url,
        overwrite_data=args.overwrite_data,
    )
    print(json.dumps(res, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
