"""Deterministic edge_id, span IoU, blind 2-model consensus (D8), and study-level rollup."""

from __future__ import annotations

import hashlib
from typing import Any

from .parser import normalize_text, sha256_text
from .validator import INFO_ONLY_FLAGS, clean_dose_or_exposure, has_numeric_dose_or_concentration

def compute_edge_id(
    pmcid: str,
    substance_id: str,
    evidence_tier: str,
    organism_group: str,
    particle_size_class: str | None,
    endpoint_category: str,
    is_mixture: bool,
    para_index: int,
    canonical_quote: str,
    direction: str = "",
) -> str:
    """Deterministic, order-independent, re-validation-stable 16-hex edge_id (ADR-007)."""
    parts = [
        str(pmcid or ""),
        str(substance_id or ""),
        str(evidence_tier or ""),
        str(organism_group or ""),
        str(particle_size_class or ""),
        str(endpoint_category or ""),
        "1" if bool(is_mixture) else "0",
        str(int(para_index)),
    ]
    if direction:
        parts.append(str(direction))
    parts.append(normalize_text(canonical_quote or ""))
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]



def span_iou(a: tuple[int, int], b: tuple[int, int]) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    union = max(a[1], b[1]) - min(a[0], b[0])
    return (inter / union) if union > 0 else 0.0



def _dedup_valid_facts(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    unique: list[dict[str, Any]] = []
    for f in facts:
        if f.get("validation_status") != "VALID":
            continue
        sig = (
            f["para_index"],
            f["substance_id"],
            f["evidence_tier"],
            f["organism_group"],
            f.get("particle_size_class"),
            f["endpoint_category"],
            f["direction"],
            bool(f.get("is_mixture")),
            int(f["quote_char_start"]),
            int(f["quote_char_end"]),
        )
        if sig not in seen:
            seen.add(sig)
            unique.append(f)
    return unique


def compute_consensus(
    facts_a: list[dict[str, Any]],
    facts_b: list[dict[str, Any]],
    iou_threshold: float = 0.5,
    paper_has_correction: bool = False,
) -> list[dict[str, Any]]:
    """Order-independent blind 2-model consensus (D8) across two independent model families."""
    valid_a = _dedup_valid_facts(facts_a)
    valid_b = _dedup_valid_facts(facts_b)

    def key6(f: dict[str, Any]) -> tuple[Any, ...]:
        return (
            f["substance_id"],
            f["evidence_tier"],
            f["organism_group"],
            f.get("particle_size_class"),
            f["endpoint_category"],
            f["direction"],
            bool(f.get("is_mixture")),
        )

    def key5(f: dict[str, Any]) -> tuple[Any, ...]:
        return (
            f["substance_id"],
            f["evidence_tier"],
            f["organism_group"],
            f.get("particle_size_class"),
            f["endpoint_category"],
            bool(f.get("is_mixture")),
        )

    # Collect all eligible candidate pairs, sort globally by (exact_match DESC, iou DESC)
    candidates: list[tuple[int, float, int, int]] = []
    for ia, fa in enumerate(valid_a):
        span_a = (int(fa["quote_char_start"]), int(fa["quote_char_end"]))
        for ib, fb in enumerate(valid_b):
            if fa["para_index"] != fb["para_index"]:
                continue
            if key5(fa) != key5(fb):
                continue
            span_b = (int(fb["quote_char_start"]), int(fb["quote_char_end"]))
            iou = span_iou(span_a, span_b)
            if iou < iou_threshold:
                continue
            exact = 1 if key6(fa) == key6(fb) else 0
            candidates.append((exact, iou, ia, ib))

    candidates.sort(key=lambda t: (t[0], t[1]), reverse=True)

    used_a: set[int] = set()
    used_b: set[int] = set()
    edges: list[dict[str, Any]] = []

    for exact, iou, ia, ib in candidates:
        if ia in used_a or ib in used_b:
            continue
        used_a.add(ia)
        used_b.add(ib)
        fa = valid_a[ia]
        fb = valid_b[ib]
        has_corr = paper_has_correction or bool(fa.get("has_correction")) or bool(fb.get("has_correction"))
        flags_a = set(fa.get("audit_only_reasons") or [])
        flags_b = set(fb.get("audit_only_reasons") or [])
        edge_flags = flags_a | flags_b
        # For missing_dose_caveat on a paired edge, waive if either model captured a cleaned numeric experimental dose
        if "missing_dose_caveat" in edge_flags and (
            has_numeric_dose_or_concentration(clean_dose_or_exposure(fa.get("dose_or_exposure_raw")))
            or has_numeric_dose_or_concentration(clean_dose_or_exposure(fb.get("dose_or_exposure_raw")))
        ):
            edge_flags.discard("missing_dose_caveat")
        sorted_flags = sorted(edge_flags)
        blocking_flags = [f for f in sorted_flags if f not in INFO_ONLY_FLAGS]

        can_auto_promote = (
            bool(exact)
            and not has_corr
            and not blocking_flags
            and fa.get("section_origin") == "results"
            and fb.get("section_origin") == "results"
            and fa.get("endpoint_category") != "other_biological"
        )
        if exact:
            status = "VERIFIED_CONSENSUS" if can_auto_promote else "CONSENSUS_AUDIT_ONLY"
        else:
            status = "DISPUTED"
        qa_norm = normalize_text(fa["quote"] or "")
        qb_norm = normalize_text(fb["quote"] or "")
        # Order-independent canonical quote selection (symmetric across model A/B)
        non_empty_quotes = [q for q in (qa_norm, qb_norm) if q]
        canon_quote = min(non_empty_quotes) if non_empty_quotes else ""
        edge_dir = fa["direction"] if exact else "disputed"
        eid = compute_edge_id(
            fa["pmcid"],
            fa["substance_id"],
            fa["evidence_tier"],
            fa["organism_group"],
            fa.get("particle_size_class"),
            fa["endpoint_category"],
            bool(fa.get("is_mixture")),
            int(fa["para_index"]),
            canon_quote,
            direction=edge_dir,
        )
        edges.append({
            "edge_id": eid,
            "quote_verbatim_sha256": sha256_text(canon_quote),
            "pmcid": fa["pmcid"],
            "substance_id": fa["substance_id"],
            "substance_label": fa["substance_label"],
            "evidence_tier": fa["evidence_tier"],
            "organism_group": fa["organism_group"],
            "particle_size_class": fa.get("particle_size_class"),
            "endpoint_category": fa["endpoint_category"],
            "direction": edge_dir,
            "is_mixture": bool(fa.get("is_mixture")),
            "section_origin": fa["section_origin"],
            "para_index": fa["para_index"],
            "quote_iou": round(iou, 4),
            "quote_a": fa["quote"],
            "quote_b": fb["quote"],
            "dose_a": fa.get("dose_or_exposure_raw"),
            "dose_b": fb.get("dose_or_exposure_raw"),
            "flags": sorted_flags,
            "status": status,
        })

    for ia, fa in enumerate(valid_a):
        if ia not in used_a:
            canon_quote = normalize_text(fa["quote"] or "")
            edges.append({
                "edge_id": compute_edge_id(
                    fa["pmcid"], fa["substance_id"], fa["evidence_tier"], fa["organism_group"],
                    fa.get("particle_size_class"), fa["endpoint_category"], bool(fa.get("is_mixture")),
                    int(fa["para_index"]), canon_quote, direction=fa["direction"],
                ),
                "quote_verbatim_sha256": sha256_text(canon_quote),
                "pmcid": fa["pmcid"],
                "substance_id": fa["substance_id"],
                "substance_label": fa["substance_label"],
                "evidence_tier": fa["evidence_tier"],
                "organism_group": fa["organism_group"],
                "particle_size_class": fa.get("particle_size_class"),
                "endpoint_category": fa["endpoint_category"],
                "direction": fa["direction"],
                "is_mixture": bool(fa.get("is_mixture")),
                "section_origin": fa["section_origin"],
                "para_index": fa["para_index"],
                "quote_iou": 0.0,
                "quote_a": fa["quote"],
                "quote_b": None,
                "dose_a": fa.get("dose_or_exposure_raw"),
                "dose_b": None,
                "flags": sorted(set(fa.get("audit_only_reasons") or [])),
                "status": "SINGLE_MODEL",
            })

    for ib, fb in enumerate(valid_b):
        if ib not in used_b:
            canon_quote = normalize_text(fb["quote"] or "")
            edges.append({
                "edge_id": compute_edge_id(
                    fb["pmcid"], fb["substance_id"], fb["evidence_tier"], fb["organism_group"],
                    fb.get("particle_size_class"), fb["endpoint_category"], bool(fb.get("is_mixture")),
                    int(fb["para_index"]), canon_quote, direction=fb["direction"],
                ),
                "quote_verbatim_sha256": sha256_text(canon_quote),
                "pmcid": fb["pmcid"],
                "substance_id": fb["substance_id"],
                "substance_label": fb["substance_label"],
                "evidence_tier": fb["evidence_tier"],
                "organism_group": fb["organism_group"],
                "particle_size_class": fb.get("particle_size_class"),
                "endpoint_category": fb["endpoint_category"],
                "direction": fb["direction"],
                "is_mixture": bool(fb.get("is_mixture")),
                "section_origin": fb["section_origin"],
                "para_index": fb["para_index"],
                "quote_iou": 0.0,
                "quote_a": None,
                "quote_b": fb["quote"],
                "dose_a": None,
                "dose_b": fb.get("dose_or_exposure_raw"),
                "flags": sorted(set(fb.get("audit_only_reasons") or [])),
                "status": "SINGLE_MODEL",
            })
    return edges


def aggregate_paper_directions(edges: list[dict[str, Any]], include_audit_only: bool = False) -> list[dict[str, Any]]:
    """Deterministically compute paper-level direction (including 'mixed' across doses/sexes)."""
    allowed_statuses = {"VERIFIED_CONSENSUS"} | ({"CONSENSUS_AUDIT_ONLY"} if include_audit_only else set())
    groups: dict[tuple[Any, ...], set[str]] = {}
    for e in edges:
        if e["status"] not in allowed_statuses:
            continue
        k = (
            e["pmcid"],
            e["substance_id"],
            e["evidence_tier"],
            e["organism_group"],
            e.get("particle_size_class"),
            e["endpoint_category"],
            bool(e.get("is_mixture")),
        )
        groups.setdefault(k, set()).add(e["direction"])

    rollups = []
    for k, dirs in groups.items():
        if "adverse_effect" in dirs and "no_observed_effect" in dirs:
            agg = "mixed"
        elif "adverse_effect" in dirs:
            agg = "adverse_effect"
        elif "no_observed_effect" in dirs:
            agg = "no_observed_effect"
        else:
            agg = "unclear"
        rollups.append({
            "pmcid": k[0],
            "substance_id": k[1],
            "evidence_tier": k[2],
            "organism_group": k[3],
            "particle_size_class": k[4],
            "endpoint_category": k[5],
            "is_mixture": k[6],
            "aggregated_direction": agg,
        })
    return rollups


# ---------------------------------------------------------------------------
