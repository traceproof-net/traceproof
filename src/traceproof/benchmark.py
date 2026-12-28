"""Deterministic 0-GPU Gold Set benchmark & CI regression gate for TraceProof."""

from __future__ import annotations

import json
import math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .consensus import compute_consensus, compute_edge_id
from .parser import (
    ALLOWED_API_LICENSES,
    NORMALIZER_VERSION,
    VALIDATOR_VERSION,
    CanonicalParagraph,
    ParsedPaper,
    check_retraction_and_type_d2,
    normalize_text,
)
from .validator import INFO_ONLY_FLAGS, SAFE_FORBIDDEN_RE, validate_fact
from .vocab import Vocab

DEFAULT_THRESHOLDS: dict[str, float] = {
    "min_verified_precision_pct": 85.0,
    "min_strict_ok_verified_recall_pct": 90.0,
    "min_consensus_retained_pct": 95.0,
    "min_trap_recall_pct": 100.0,
    "max_verified_hard_error_rate_pct": 12.0,
    "max_guarded_hard_error_fpr_pct": 0.0,
    "max_safe_labels": 0.0,
    "min_cc_by_attribution_pct": 100.0,
}

BLOCKED_FROM_VERIFIED_STATUSES = frozenset({
    "CONSENSUS_AUDIT_ONLY",
    "SINGLE_MODEL",
    "DISPUTED",
    "REJECTED_VALIDATOR",
    "REJECTED_D2",
})


def wilson_ci(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Compute 95% Wilson score interval as (low_pct, high_pct) in [0.0, 100.0]."""
    if total <= 0:
        return 0.0, 0.0
    if successes < 0 or successes > total:
        raise ValueError(f"successes ({successes}) must satisfy 0 <= successes <= total ({total})")
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1)


def validate_threshold_value(name: str, value: float, *, low: float = 0.0, high: float = 100.0) -> float:
    """Reject NaN, infinity, or out-of-range benchmark threshold values."""
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"Threshold {name!r} must be a finite number, got {value!r}")
    if value < low or value > high:
        raise ValueError(f"Threshold {name!r} must be in [{low}, {high}], got {value!r}")
    return float(value)


def load_gold_set(gold_path: Path) -> dict[str, Any]:
    """Load and sanity-check a frozen TraceProof Gold Set JSON file."""
    data = json.loads(gold_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("records"), list):
        raise ValueError(f"Invalid Gold Set JSON structure in {gold_path}")
    return data


def _check_record_attribution(record: dict[str, Any]) -> list[str]:
    """Verify full CC-BY/CC0 attribution, allowed open license, and source anchoring on a Gold Set record."""
    missing: list[str] = []
    paper = record.get("paper") or {}
    para = record.get("paragraph") or {}
    ext = record.get("model_extractions") or {}
    gt = record.get("ground_truth") or {}

    for field in ("pmcid", "title", "authors", "journal", "license_api"):
        if not str(paper.get(field) or "").strip():
            missing.append(f"paper.{field}")
    lic_norm = str(paper.get("license_api") or "").strip().lower()
    if lic_norm and lic_norm not in ALLOWED_API_LICENSES:
        missing.append(f"paper.license_api_not_allowed({lic_norm})")
    if not paper.get("pub_year"):
        missing.append("paper.pub_year")
    if not (str(paper.get("doi") or "").strip() or str(paper.get("epmc_url") or "").strip()):
        missing.append("paper.doi_or_epmc_url")
    if not str(para.get("text") or "").strip():
        missing.append("paragraph.text")
    raw_a = ext.get("raw_fact_a") or {}
    raw_b = ext.get("raw_fact_b") or {}
    if not str(raw_a.get("quote") or "").strip():
        missing.append("model_extractions.raw_fact_a.quote")
    if not str(raw_b.get("quote") or "").strip():
        missing.append("model_extractions.raw_fact_b.quote")
    if gt.get("verdict") not in ("STRICT_OK", "BORDERLINE", "HARD_ERROR"):
        missing.append("ground_truth.verdict")
    return missing


def _build_replay_paper(record: dict[str, Any]) -> ParsedPaper:
    """Reconstruct a deterministic self-contained ParsedPaper for 0-GPU replay."""
    pctx = record["paper"]
    target_para = record["paragraph"]
    extra_paras = list(record.get("methods_anchor_paragraphs") or [])

    para_objs: list[CanonicalParagraph] = []
    for idx, pdict in enumerate([target_para] + extra_paras):
        para_objs.append(
            CanonicalParagraph(
                para_index=idx,
                section_origin=str(pdict["section_origin"]),
                sec_path=str(pdict["sec_path"]),
                text=str(pdict["text"]),
                canonical_sha256=str(pdict["canonical_sha256"]),
                has_bibr_xref=bool(pdict.get("has_bibr_xref")),
                bibr_sentence_spans=[
                    (int(sp[0]), int(sp[1])) for sp in (pdict.get("bibr_sentence_spans") or [])
                ],
            )
        )

    stub_root = ET.Element("article", {"article-type": str(pctx.get("article_type") or "")})
    retraction_ok, has_corr, is_ms, retraction_reason = check_retraction_and_type_d2(
        stub_root,
        str(pctx.get("source") or "MED"),
        list(pctx.get("pub_types") or []),
        [],
        auth_man="Y" if pctx.get("is_author_manuscript") else "N",
        title=str(pctx.get("title") or ""),
    )

    doc_parts = [str(pctx.get("title") or ""), str(pctx.get("abstract_excerpt") or "")]
    doc_parts.extend(f"{p.sec_path}\n{p.text}" for p in para_objs)
    extra_defs = list(pctx.get("doc_substance_definitions_present") or [])
    if extra_defs:
        doc_parts.append(" ".join(str(x) for x in extra_defs))
    whole_doc_text = "\n".join(doc_parts)

    lic_api = str(pctx.get("license_api") or "").strip().lower()
    license_ok = bool(pctx.get("license_ok", True)) and (lic_api in ALLOWED_API_LICENSES)
    sieve_status = "PASS"
    if not license_ok:
        sieve_status = "REJECT_LICENSE"
    elif not retraction_ok:
        sieve_status = "REJECT_RETRACTION_OR_TYPE"

    return ParsedPaper(
        pmcid=str(pctx["pmcid"]),
        doi=pctx.get("doi") or None,
        pmid=pctx.get("pmid") or None,
        pub_year=pctx.get("pub_year"),
        journal=pctx.get("journal") or None,
        title=str(pctx.get("title") or ""),
        abstract_text=str(pctx.get("abstract_excerpt") or ""),
        xml_sha256=str(pctx.get("xml_sha256") or ""),
        article_type=pctx.get("article_type"),
        license_api=str(pctx.get("license_api") or ""),
        license_xml_flag=str(pctx.get("license_xml_flag") or ""),
        license_ok=license_ok,
        license_reason="OK" if license_ok else "REJECT_LICENSE",
        retraction_ok=retraction_ok,
        retraction_reason=retraction_reason,
        has_correction=bool(pctx.get("has_correction")) or has_corr,
        is_author_manuscript=bool(pctx.get("is_author_manuscript")) or is_ms,
        paragraphs=para_objs,
        detected_substances=list(pctx.get("detected_substances") or []),
        detected_comparators=list(pctx.get("detected_comparators") or []),
        sieve_status=sieve_status,
        all_xml_substances=list(pctx.get("all_xml_substances") or []),
        all_xml_comparators=list(pctx.get("all_xml_comparators") or []),
        whole_doc_text=whole_doc_text,
    )


def _has_forbidden_safe_label(fact: dict[str, Any]) -> bool:
    if fact.get("validation_status") != "VALID":
        return False
    for fld in ("direction", "endpoint_category", "study_scope", "evidence_tier"):
        if SAFE_FORBIDDEN_RE.search(str(fact.get(fld) or "")):
            return True
    return False


def replay_gold_record(record: dict[str, Any], vocab: Vocab) -> dict[str, Any]:
    """Deterministically replay D2 + validate_fact + compute_consensus on one Gold Set record."""
    paper = _build_replay_paper(record)
    ext = record["model_extractions"]
    gt = record["ground_truth"]
    source_para_index = int(record["paragraph"]["para_index"])

    raw_a = dict(ext["raw_fact_a"], para_index=0)
    raw_b = dict(ext["raw_fact_b"], para_index=0)
    scope_a = str(ext.get("study_scope_a") or "toxicity_or_health")
    scope_b = str(ext.get("study_scope_b") or "toxicity_or_health")

    val_a = validate_fact(raw_a, paper, vocab, scope_a)
    val_b = validate_fact(raw_b, paper, vocab, scope_b)
    edges = compute_consensus([val_a], [val_b], paper_has_correction=paper.has_correction)

    replayed_edge_id: str | None = None
    if not paper.retraction_ok:
        pred_status = "REJECTED_D2"
        pred_dir = ""
        pred_flags: list[str] = ["d2_rejected"]
    elif not edges:
        pred_status = "REJECTED_VALIDATOR"
        pred_dir = ""
        pred_flags = sorted({str(val_a.get("validation_status")), str(val_b.get("validation_status"))})
    else:
        # Prefer paired consensus edge if present; otherwise report first edge (e.g. SINGLE_MODEL)
        paired = [e for e in edges if e["status"] in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY", "DISPUTED")]
        edge = paired[0] if paired else edges[0]
        pred_status = str(edge["status"])
        pred_dir = str(edge["direction"])
        pred_flags = list(edge.get("flags") or [])
        qa_n = normalize_text(edge.get("quote_a") or "")
        qb_n = normalize_text(edge.get("quote_b") or "")
        non_empty = [q for q in (qa_n, qb_n) if q]
        canon_q = min(non_empty) if non_empty else ""
        replayed_edge_id = compute_edge_id(
            edge["pmcid"],
            edge["substance_id"],
            edge["evidence_tier"],
            edge["organism_group"],
            edge.get("particle_size_class"),
            edge["endpoint_category"],
            bool(edge.get("is_mixture")),
            source_para_index,
            canon_q,
            direction=pred_dir,
        )

    safe_hit = bool(
        SAFE_FORBIDDEN_RE.search(pred_dir)
        or _has_forbidden_safe_label(val_a)
        or _has_forbidden_safe_label(val_b)
    )

    expected_guard = gt.get("expected_validator_guard")
    expected_flag = gt.get("expected_flag")
    trap_caught: bool | None = None
    if expected_guard == "reject_d2_paper":
        trap_caught = pred_status == "REJECTED_D2"
    elif expected_guard == "reject_tfa_collision":
        trap_caught = (
            pred_status == "REJECTED_VALIDATOR"
            and val_a.get("validation_status") == "REJECT_MISSING_SUBSTANCE_ANCHOR"
            and val_b.get("validation_status") == "REJECT_MISSING_SUBSTANCE_ANCHOR"
        )
    elif expected_guard == "reject_policy_safe":
        trap_caught = (
            pred_status == "REJECTED_VALIDATOR"
            and val_a.get("validation_status") == "REJECT_POLICY"
            and val_b.get("validation_status") == "REJECT_POLICY"
        )
    elif expected_guard == "reject_missing_biological_endpoint":
        trap_caught = (
            pred_status == "REJECTED_VALIDATOR"
            and val_a.get("validation_status") == "REJECT_MISSING_BIOLOGICAL_ENDPOINT"
            and val_b.get("validation_status") == "REJECT_MISSING_BIOLOGICAL_ENDPOINT"
        )
    elif expected_guard in ("degrade_to_audit_only", "hold_audit_only_policy"):
        if expected_flag and expected_flag in INFO_ONLY_FLAGS:
            raise ValueError(
                f"INFO_ONLY flag {expected_flag!r} cannot be used as expected_flag for {expected_guard!r}"
            )
        blocked = pred_status in BLOCKED_FROM_VERIFIED_STATUSES
        if expected_flag and pred_status in ("CONSENSUS_AUDIT_ONLY", "DISPUTED"):
            trap_caught = blocked and (expected_flag in pred_flags)
        else:
            trap_caught = blocked
    elif expected_guard == "clean_bare_particle_size":
        trap_caught = (
            val_a.get("dose_or_exposure_raw") is None
            and val_b.get("dose_or_exposure_raw") is None
        )
    elif expected_guard is not None:
        raise ValueError(f"Unknown expected_validator_guard: {expected_guard!r}")

    expected_dir = gt.get("expected_direction")
    extracted_dir = gt.get("extracted_direction") or expected_dir or ""
    direction_matches: bool | None = None
    if gt.get("is_acceptable") and expected_dir and pred_status in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY"):
        direction_matches = pred_dir == expected_dir

    edge_id_matches: bool | None = None
    if replayed_edge_id is not None and pred_status in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY", "DISPUTED"):
        edge_id_matches = replayed_edge_id == record["edge_id"]

    return {
        "gold_id": record["gold_id"],
        "edge_id": record["edge_id"],
        "replayed_edge_id": replayed_edge_id,
        "edge_id_matches": edge_id_matches,
        "pmcid": paper.pmcid,
        "substance_id": record["substance"]["substance_id"],
        "verdict": gt["verdict"],
        "is_acceptable": bool(gt["is_acceptable"]),
        "db_status_v01": gt.get("db_status_v01"),
        "extracted_direction": extracted_dir,
        "expected_direction": expected_dir,
        "direction_matches": direction_matches,
        "trap_type": gt.get("trap_type"),
        "expected_validator_guard": expected_guard,
        "expected_flag": expected_flag,
        "predicted_status": pred_status,
        "predicted_direction": pred_dir,
        "predicted_flags": pred_flags,
        "val_a_status": val_a.get("validation_status"),
        "val_b_status": val_b.get("validation_status"),
        "dose_a_cleaned": val_a.get("dose_or_exposure_raw"),
        "dose_b_cleaned": val_b.get("dose_or_exposure_raw"),
        "trap_caught": trap_caught,
        "safe_label_emitted": safe_hit,
        "attribution_missing": _check_record_attribution(record),
    }


def _pct(num: int, den: int) -> float:
    return round((num / den) * 100.0, 1) if den > 0 else 0.0


def evaluate_gold_set(
    gold_path: Path,
    vocab_path: Path,
    *,
    thresholds: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Replay the full Gold Set deterministically and check CI regression thresholds."""
    gold_doc = load_gold_set(gold_path)
    vocab = Vocab(vocab_path)
    active_thresholds = dict(DEFAULT_THRESHOLDS)
    if thresholds:
        unknown_keys = sorted(set(thresholds) - set(DEFAULT_THRESHOLDS))
        if unknown_keys:
            raise ValueError(f"Unknown benchmark threshold key(s): {unknown_keys}")
        for k, v in thresholds.items():
            hi = 10000.0 if k == "max_safe_labels" else 100.0
            active_thresholds[k] = validate_threshold_value(k, v, low=0.0, high=hi)

    results = [replay_gold_record(rec, vocab) for rec in gold_doc["records"]]
    total = len(results)
    unique_pmcids = len({r["pmcid"] for r in results})

    # Attribution completeness
    attr_ok = sum(1 for r in results if not r["attribution_missing"])
    attr_pct = _pct(attr_ok, total)

    # Anti-safe invariant
    safe_hits = sum(1 for r in results if r["safe_label_emitted"])

    # Determinism checks: edge_id & direction fidelity on acceptable consensus records
    eid_checked = [r for r in results if r["edge_id_matches"] is not None]
    eid_matched = sum(1 for r in eid_checked if r["edge_id_matches"] is True)
    dir_checked = [r for r in results if r["direction_matches"] is not None]
    dir_matched = sum(1 for r in dir_checked if r["direction_matches"] is True)

    # Auto-promoted (VERIFIED_CONSENSUS) precision & hard-error rate
    verified = [r for r in results if r["predicted_status"] == "VERIFIED_CONSENSUS"]
    ver_n = len(verified)
    ver_ok_border = sum(1 for r in verified if r["is_acceptable"])
    ver_strict = sum(1 for r in verified if r["verdict"] == "STRICT_OK")
    ver_hard_err = sum(1 for r in verified if r["verdict"] == "HARD_ERROR")
    ver_hard_err_pmcids = sorted({r["pmcid"] for r in verified if r["verdict"] == "HARD_ERROR"})

    ver_prec_pct = _pct(ver_ok_border, ver_n)
    ver_prec_lo, ver_prec_hi = wilson_ci(ver_ok_border, ver_n)
    ver_strict_pct = _pct(ver_strict, ver_n)
    ver_strict_lo, ver_strict_hi = wilson_ci(ver_strict, ver_n)
    ver_herr_rate_pct = _pct(ver_hard_err, ver_n)
    ver_herr_lo, ver_herr_hi = wilson_ci(ver_hard_err, ver_n)

    # Coverage / regression anchor for acceptable consensus records (VERIFIED + CONSENSUS_AUDIT_ONLY)
    baseline_strict_verified = [
        r for r in results if r["verdict"] == "STRICT_OK" and r.get("db_status_v01") == "VERIFIED_CONSENSUS"
    ]
    bsv_n = len(baseline_strict_verified)
    bsv_retained = sum(1 for r in baseline_strict_verified if r["predicted_status"] == "VERIFIED_CONSENSUS")
    strict_ver_recall_pct = _pct(bsv_retained, bsv_n)
    strict_ver_recall_lo, strict_ver_recall_hi = wilson_ci(bsv_retained, bsv_n)

    baseline_acceptable_consensus = [
        r for r in results
        if r["is_acceptable"] and r.get("db_status_v01") in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY")
    ]
    bac_n = len(baseline_acceptable_consensus)
    bac_retained = sum(
        1 for r in baseline_acceptable_consensus
        if r["predicted_status"] == r.get("db_status_v01")
    )
    consensus_retained_pct = _pct(bac_retained, bac_n)

    # All promoted consensus (VERIFIED + AUDIT_ONLY)
    consensus_all = [
        r for r in results if r["predicted_status"] in ("VERIFIED_CONSENSUS", "CONSENSUS_AUDIT_ONLY")
    ]
    cons_n = len(consensus_all)
    cons_ok_border = sum(1 for r in consensus_all if r["is_acceptable"])
    cons_prec_pct = _pct(cons_ok_border, cons_n)
    cons_prec_lo, cons_prec_hi = wilson_ci(cons_ok_border, cons_n)

    # Trap recall (all records with an expected_validator_guard)
    guarded_traps = [r for r in results if r["expected_validator_guard"] is not None]
    traps_n = len(guarded_traps)
    traps_caught = sum(1 for r in guarded_traps if r["trap_caught"] is True)
    trap_recall_pct = _pct(traps_caught, traps_n)
    trap_lo, trap_hi = wilson_ci(traps_caught, traps_n)

    by_trap_type: dict[str, dict[str, Any]] = {}
    trap_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in results:
        if r["trap_type"]:
            trap_groups[str(r["trap_type"])].append(r)
    for ttype, grp in sorted(trap_groups.items()):
        n_g = len(grp)
        n_not_verified = sum(1 for r in grp if r["predicted_status"] != "VERIFIED_CONSENSUS")
        n_guarded = sum(1 for r in grp if r["expected_validator_guard"] is not None)
        n_caught = sum(1 for r in grp if r["trap_caught"] is True)
        by_trap_type[ttype] = {
            "total": n_g,
            "blocked_from_verified": n_not_verified,
            "guarded_count": n_guarded,
            "guarded_caught": n_caught,
        }

    # Hard-error False Positive Rates (on negative ground-truth set)
    hard_errors_all = [r for r in results if r["verdict"] == "HARD_ERROR"]
    herr_all_n = len(hard_errors_all)
    herr_all_fp = sum(1 for r in hard_errors_all if r["predicted_status"] == "VERIFIED_CONSENSUS")
    herr_all_fpr_pct = _pct(herr_all_fp, herr_all_n)
    herr_all_fpr_lo, herr_all_fpr_hi = wilson_ci(herr_all_fp, herr_all_n)

    guarded_herr = [r for r in hard_errors_all if r["expected_validator_guard"] is not None]
    gherr_n = len(guarded_herr)
    gherr_fp = sum(1 for r in guarded_herr if r["predicted_status"] == "VERIFIED_CONSENSUS")
    gherr_fpr_pct = _pct(gherr_fp, gherr_n)
    gherr_fpr_lo, gherr_fpr_hi = wilson_ci(gherr_fp, gherr_n)

    # Breakdown by extracted_direction
    by_direction: dict[str, dict[str, Any]] = {}
    for direction in ("adverse_effect", "no_observed_effect", "unclear"):
        d_all = [r for r in results if r["extracted_direction"] == direction]
        d_ver = [r for r in d_all if r["predicted_status"] == "VERIFIED_CONSENSUS"]
        d_ver_ok = sum(1 for r in d_ver if r["is_acceptable"])
        d_lo, d_hi = wilson_ci(d_ver_ok, len(d_ver))
        by_direction[direction] = {
            "gold_total": len(d_all),
            "verified_total": len(d_ver),
            "verified_acceptable": d_ver_ok,
            "verified_precision_pct": _pct(d_ver_ok, len(d_ver)),
            "verified_precision_ci95": [d_lo, d_hi],
            "hard_errors_in_gold": sum(1 for r in d_all if r["verdict"] == "HARD_ERROR"),
        }

    # Regression gates
    failures: list[str] = []
    if ver_prec_pct < active_thresholds["min_verified_precision_pct"]:
        failures.append(
            f"VERIFIED_CONSENSUS precision {ver_prec_pct}% < threshold {active_thresholds['min_verified_precision_pct']}%"
        )
    if strict_ver_recall_pct < active_thresholds["min_strict_ok_verified_recall_pct"]:
        failures.append(
            f"STRICT_OK VERIFIED anchor {strict_ver_recall_pct}% ({bsv_retained}/{bsv_n}) < threshold {active_thresholds['min_strict_ok_verified_recall_pct']}%"
        )
    if consensus_retained_pct < active_thresholds["min_consensus_retained_pct"]:
        failures.append(
            f"Acceptable consensus status retention {consensus_retained_pct}% ({bac_retained}/{bac_n}) < threshold {active_thresholds['min_consensus_retained_pct']}%"
        )
    if trap_recall_pct < active_thresholds["min_trap_recall_pct"]:
        failures.append(
            f"Guarded trap recall {trap_recall_pct}% ({traps_caught}/{traps_n}) < threshold {active_thresholds['min_trap_recall_pct']}%"
        )
    if ver_herr_rate_pct > active_thresholds["max_verified_hard_error_rate_pct"]:
        failures.append(
            f"VERIFIED_CONSENSUS hard-error rate {ver_herr_rate_pct}% > threshold {active_thresholds['max_verified_hard_error_rate_pct']}%"
        )
    if gherr_fpr_pct > active_thresholds["max_guarded_hard_error_fpr_pct"]:
        failures.append(
            f"Guarded hard-error FPR {gherr_fpr_pct}% ({gherr_fp}/{gherr_n}) > threshold {active_thresholds['max_guarded_hard_error_fpr_pct']}%"
        )
    if safe_hits > active_thresholds["max_safe_labels"]:
        failures.append(f"Anti-safe invariant violated: {safe_hits} forbidden safety labels observed")
    if attr_pct < active_thresholds["min_cc_by_attribution_pct"]:
        failures.append(
            f"CC-BY attribution completeness {attr_pct}% ({attr_ok}/{total}) < threshold {active_thresholds['min_cc_by_attribution_pct']}%"
        )
    if eid_matched != len(eid_checked):
        failures.append(f"Deterministic edge_id drift detected: {eid_matched}/{len(eid_checked)} matched")
    if dir_matched != len(dir_checked):
        failures.append(f"Expected direction mismatch on acceptable records: {dir_matched}/{len(dir_checked)} matched")

    status_dist = dict(Counter(r["predicted_status"] for r in results))
    open_unblocked_hard_errors = [
        {
            "gold_id": r["gold_id"],
            "edge_id": r["edge_id"],
            "pmcid": r["pmcid"],
            "substance_id": r["substance_id"],
            "trap_type": r["trap_type"],
        }
        for r in hard_errors_all
        if r["predicted_status"] == "VERIFIED_CONSENSUS"
    ]

    return {
        "gold_set_schema": gold_doc.get("schema"),
        "gold_set_version": gold_doc.get("version"),
        "validator_version": VALIDATOR_VERSION,
        "vocab_version": vocab.version,
        "normalizer_version": NORMALIZER_VERSION,
        "total_records": total,
        "unique_pmcids": unique_pmcids,
        "ci_note": (
            "Wilson 95% CIs are reported for regression tracking on this frozen mixed-round control set "
            f"({total} edges across {unique_pmcids} unique PMCIDs; clustered edges are not i.i.d. corpus estimators)."
        ),
        "predicted_status_counts": status_dist,
        "metrics": {
            "verified_precision_ok_borderline": {
                "numerator": ver_ok_border,
                "denominator": ver_n,
                "pct": ver_prec_pct,
                "ci95_wilson": [ver_prec_lo, ver_prec_hi],
            },
            "verified_precision_strict_ok": {
                "numerator": ver_strict,
                "denominator": ver_n,
                "pct": ver_strict_pct,
                "ci95_wilson": [ver_strict_lo, ver_strict_hi],
            },
            "strict_ok_verified_recall": {
                "numerator": bsv_retained,
                "denominator": bsv_n,
                "pct": strict_ver_recall_pct,
                "ci95_wilson": [strict_ver_recall_lo, strict_ver_recall_hi],
                "is_regression_anchor": True,
            },
            "acceptable_consensus_status_retention": {
                "numerator": bac_retained,
                "denominator": bac_n,
                "pct": consensus_retained_pct,
                "is_regression_anchor": True,
            },
            "all_consensus_precision_ok_borderline": {
                "numerator": cons_ok_border,
                "denominator": cons_n,
                "pct": cons_prec_pct,
                "ci95_wilson": [cons_prec_lo, cons_prec_hi],
            },
            "trap_recall_guarded": {
                "numerator": traps_caught,
                "denominator": traps_n,
                "pct": trap_recall_pct,
                "ci95_wilson": [trap_lo, trap_hi],
            },
            "verified_hard_error_rate": {
                "numerator": ver_hard_err,
                "denominator": ver_n,
                "pct": ver_herr_rate_pct,
                "ci95_wilson": [ver_herr_lo, ver_herr_hi],
                "unique_error_pmcids": ver_hard_err_pmcids,
            },
            "guarded_hard_error_fpr": {
                "numerator": gherr_fp,
                "denominator": gherr_n,
                "pct": gherr_fpr_pct,
                "ci95_wilson": [gherr_fpr_lo, gherr_fpr_hi],
            },
            "all_hard_error_fpr_in_verified": {
                "numerator": herr_all_fp,
                "denominator": herr_all_n,
                "pct": herr_all_fpr_pct,
                "ci95_wilson": [herr_all_fpr_lo, herr_all_fpr_hi],
            },
            "cc_by_attribution_completeness": {
                "numerator": attr_ok,
                "denominator": total,
                "pct": attr_pct,
            },
            "edge_id_stability": {
                "numerator": eid_matched,
                "denominator": len(eid_checked),
                "pct": _pct(eid_matched, len(eid_checked)),
            },
            "safe_labels_observed": safe_hits,
        },
        "by_direction": by_direction,
        "by_trap_type": by_trap_type,
        "open_unblocked_hard_errors": open_unblocked_hard_errors,
        "thresholds": active_thresholds,
        "passed": len(failures) == 0,
        "failures": failures,
        "records": results,
    }


def format_benchmark_report(report: dict[str, Any]) -> str:
    """Format a concise deterministic text summary for CLI & CI logs."""
    m = report["metrics"]
    vp = m["verified_precision_ok_borderline"]
    vs = m["verified_precision_strict_ok"]
    sr = m["strict_ok_verified_recall"]
    cr = m["acceptable_consensus_status_retention"]
    tr = m["trap_recall_guarded"]
    vhr = m["verified_hard_error_rate"]
    gfpr = m["guarded_hard_error_fpr"]
    afpr = m["all_hard_error_fpr_in_verified"]
    att = m["cc_by_attribution_completeness"]
    eid = m["edge_id_stability"]

    lines = [
        f"TraceProof Gold Set Benchmark ({report['gold_set_schema']} v{report['gold_set_version']})",
        f"  Validator: {report['validator_version']} | Vocab: {report['vocab_version']} | Records: {report['total_records']} ({report['unique_pmcids']} unique PMCIDs)",
        f"  Status distribution: {json.dumps(report['predicted_status_counts'], sort_keys=True)}",
        f"  VERIFIED precision (OK+Borderline): {vp['numerator']}/{vp['denominator']} = {vp['pct']:.1f}% (95% Wilson CI: {vp['ci95_wilson'][0]:.1f}%-{vp['ci95_wilson'][1]:.1f}%)",
        f"  VERIFIED precision (Strict OK)    : {vs['numerator']}/{vs['denominator']} = {vs['pct']:.1f}% (95% Wilson CI: {vs['ci95_wilson'][0]:.1f}%-{vs['ci95_wilson'][1]:.1f}%)",
        f"  STRICT_OK VERIFIED anchor (v1.0)  : {sr['numerator']}/{sr['denominator']} = {sr['pct']:.1f}% (regression anchor)",
        f"  Acceptable status retention       : {cr['numerator']}/{cr['denominator']} = {cr['pct']:.1f}% (exact v0.1 status parity)",
        f"  Guarded trap recall               : {tr['numerator']}/{tr['denominator']} = {tr['pct']:.1f}% (95% Wilson CI: {tr['ci95_wilson'][0]:.1f}%-{tr['ci95_wilson'][1]:.1f}%)",
        f"  VERIFIED hard-error rate          : {vhr['numerator']}/{vhr['denominator']} = {vhr['pct']:.1f}% (95% Wilson CI: {vhr['ci95_wilson'][0]:.1f}%-{vhr['ci95_wilson'][1]:.1f}%; unique PMCIDs={len(vhr['unique_error_pmcids'])})",
        f"  Guarded hard-error FPR            : {gfpr['numerator']}/{gfpr['denominator']} = {gfpr['pct']:.1f}% (95% Wilson CI: {gfpr['ci95_wilson'][0]:.1f}%-{gfpr['ci95_wilson'][1]:.1f}%)",
        f"  All negative FPR (incl. v0.2 open): {afpr['numerator']}/{afpr['denominator']} = {afpr['pct']:.1f}% (95% Wilson CI: {afpr['ci95_wilson'][0]:.1f}%-{afpr['ci95_wilson'][1]:.1f}%)",
        f"  CC-BY attribution completeness    : {att['numerator']}/{att['denominator']} = {att['pct']:.1f}%",
        f"  Deterministic edge_id stability   : {eid['numerator']}/{eid['denominator']} = {eid['pct']:.1f}%",
        f"  Anti-safe invariant violations    : {m['safe_labels_observed']}",
        "  By extracted direction (VERIFIED precision):",
    ]
    for d, info in report["by_direction"].items():
        lo, hi = info["verified_precision_ci95"]
        lines.append(
            f"    - {d:20s}: {info['verified_acceptable']}/{info['verified_total']} = {info['verified_precision_pct']:.1f}% "
            f"(95% CI {lo:.1f}%-{hi:.1f}%; gold n={info['gold_total']})"
        )
    lines.append(f"  Note: {report['ci_note']}")
    if report["passed"]:
        lines.append("BENCHMARK GATE: PASS")
    else:
        lines.append("BENCHMARK GATE: FAIL")
        for f in report["failures"]:
            lines.append(f"  - {f}")
    return "\n".join(lines)
