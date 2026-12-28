"""Deterministic scoring & aggregation for TraceProof External Reviewer Pack CSVs.

Zero external dependencies (Python 3.10+ stdlib only).
Reads one or more filled `reviewer_pack_25_v0.2.csv` sheets (UTF-8 / UTF-8-SIG),
validates `edge_id` against `traceproof_edges.jsonl`, computes human precision
metrics with 95% Wilson confidence intervals (strictly per independent unique-edge
sample — never misleadingly pooled across dependent multi-reviewer ratings),
inter-rater exact agreement, a ready-to-paste `CORRECTIONS.md` candidate table,
and an optional candidate export for future `gold_set_v03` curation (never
overwriting frozen Gold Sets or input files).
"""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

from .parser import strip_control_and_bidi
from .render import csv_safe_value, wilson_ci

DEFAULT_PACK_SIZE = 25
EDGE_ID_RE = re.compile(r"^[0-9a-f]{16}$")

REQUIRED_COLUMNS: frozenset[str] = frozenset({
    "edge_id",
    "q1_direction_supported",
    "q2_tier_and_organism_accurate",
    "q3_missing_material_caveat",
})

FROZEN_GOLD_SET_NAMES: frozenset[str] = frozenset({
    "gold_set_v01.json",
    "gold_set_v02.json",
})

Q12_MAP: dict[str, str] = {
    "yes": "yes",
    "partial": "partial",
    "no": "no",
}

Q3_MAP: dict[str, str] = {
    "no": "no",
    "no (adequate)": "no",
    "no(adequate)": "no",
    "partial": "partial",
    "yes": "yes",
    "yes (missing caveat)": "yes",
    "yes(missing caveat)": "yes",
}


def sanitize_text(val: Any) -> str:
    """Strip control/bidi characters and collapse internal whitespace safely."""
    if val is None:
        return ""
    cleaned = strip_control_and_bidi(str(val))
    return re.sub(r"\s+", " ", cleaned).strip()


def md_safe_cell(val: Any) -> str:
    """Sanitize a value for safe Markdown table rendering (blocks HTML, links, images, mentions, and raw pipes)."""
    cleaned = sanitize_text(val)
    for ch, esc in (
        ("\\", "\\\\"),
        ("|", "\\|"),
        ("<", "&lt;"),
        (">", "&gt;"),
        ("[", "\\["),
        ("]", "\\]"),
        ("!", "\\!"),
        ("@", "\\@"),
        ("`", "'"),
    ):
        cleaned = cleaned.replace(ch, esc)
    return cleaned


def md_safe_code(val: Any) -> str:
    """Sanitize a value placed inside Markdown inline backticks."""
    cleaned = sanitize_text(val)
    return cleaned.replace("|", "\\|").replace("`", "'").replace("<", "&lt;").replace(">", "&gt;")


def csv_safe_text(val: Any) -> str:
    """Apply control/bidi stripping plus spreadsheet formula hardening."""
    return str(csv_safe_value(sanitize_text(val)))


def _assert_safe_output_path(out_path: Path, protected_paths: set[Path] | None = None) -> None:
    """Hard safety guard: never overwrite frozen Gold Sets, symlinks to them, or input/reference files."""
    raw_name = out_path.name.rstrip(".").lower()
    resolved = out_path.resolve()
    resolved_name = resolved.name.rstrip(".").lower()
    if raw_name in FROZEN_GOLD_SET_NAMES or resolved_name in FROZEN_GOLD_SET_NAMES:
        raise ValueError(
            f"Refusing to overwrite frozen Gold Set benchmark file: {out_path.name}. "
            "Export candidates to a separate path (e.g., data/gold_candidates_v03.json)."
        )
    if protected_paths and resolved in protected_paths:
        raise ValueError(
            f"Refusing to overwrite input or reference file: {out_path.name}."
        )


def _normalize_q12(raw: str) -> str | None:
    """Return canonical 'yes'|'partial'|'no', '' if blank, or None if malformed/unknown."""
    cleaned = sanitize_text(raw).lstrip("'").strip().lower()
    if not cleaned:
        return ""
    return Q12_MAP.get(cleaned)


def _normalize_q3(raw: str) -> str | None:
    """Return canonical 'no'|'partial'|'yes', '' if blank, or None if malformed/unknown."""
    cleaned = sanitize_text(raw).lstrip("'").strip().lower()
    if not cleaned:
        return ""
    norm = re.sub(r"\s*\(\s*", " (", cleaned)
    norm = re.sub(r"\s*\)", ")", norm)
    return Q3_MAP.get(norm)


def load_edges_index(edges_path: Path) -> dict[str, dict[str, Any]]:
    """Load canonical edge records indexed by 16-hex `edge_id` from `traceproof_edges.jsonl`."""
    if not edges_path.is_file():
        raise FileNotFoundError(f"Edges JSONL file not found: {edges_path}")
    index: dict[str, dict[str, Any]] = {}
    with edges_path.open("r", encoding="utf-8-sig") as f:
        for line_no, raw_line in enumerate(f, 1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in {edges_path.name} line {line_no}: {exc}") from exc
            eid = str(rec.get("edge_id") or "").strip().lower()
            if not EDGE_ID_RE.fullmatch(eid):
                raise ValueError(f"Invalid edge_id in {edges_path.name} line {line_no}: {eid!r}")
            index[eid] = rec
    if not index:
        raise ValueError(f"Edges JSONL file is empty: {edges_path.name}")
    return index


def _rate_block(successes: int, total: int, *, include_ci: bool = True) -> dict[str, Any]:
    pct = round((successes / total) * 100.0, 1) if total > 0 else 0.0
    if include_ci:
        ci_low: float | None
        ci_high: float | None
        ci_low, ci_high = wilson_ci(successes, total)
    else:
        ci_low, ci_high = None, None
    return {
        "count": successes,
        "total": total,
        "pct": pct,
        "ci_low": ci_low,
        "ci_high": ci_high,
    }


def _classify_joint(q1: str, q2: str, q3: str) -> str:
    if q1 == "yes" and q2 == "yes" and q3 == "no":
        return "STRICT_OK"
    if q1 == "no" or q2 == "no" or q3 == "yes":
        return "HARD_FLAGGED"
    return "PARTIAL_OK"


def _compute_slice_metrics(records: list[dict[str, Any]], *, include_ci: bool = True) -> dict[str, Any]:
    n_total = len(records)
    strict_ok = sum(1 for r in records if r["verdict"] == "STRICT_OK")
    hard_flagged = sum(1 for r in records if r["verdict"] == "HARD_FLAGGED")
    ok_or_partial = n_total - hard_flagged
    return {
        "n": n_total,
        "strict_ok": _rate_block(strict_ok, n_total, include_ci=include_ci),
        "ok_or_partial": _rate_block(ok_or_partial, n_total, include_ci=include_ci),
        "hard_flagged": _rate_block(hard_flagged, n_total, include_ci=include_ci),
    }


def _compute_breakdown(
    records: list[dict[str, Any]],
    key: str,
    *,
    include_ci: bool = True,
) -> dict[str, dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        groups[str(r.get(key) or "unknown")].append(r)
    return {k: _compute_slice_metrics(groups[k], include_ci=include_ci) for k in sorted(groups)}


def _compute_metrics_from_observations(
    q1_vals: list[str],
    q2_vals: list[str],
    q3_vals: list[str],
    complete_records: list[dict[str, Any]],
    *,
    include_ci: bool = True,
) -> dict[str, Any]:
    n_q1 = len(q1_vals)
    n_q2 = len(q2_vals)
    n_q3 = len(q3_vals)
    q1_yes = sum(1 for v in q1_vals if v == "yes")
    q1_partial = sum(1 for v in q1_vals if v == "partial")
    q1_no = sum(1 for v in q1_vals if v == "no")

    q2_yes = sum(1 for v in q2_vals if v == "yes")
    q2_partial = sum(1 for v in q2_vals if v == "partial")
    q2_no = sum(1 for v in q2_vals if v == "no")

    q3_no = sum(1 for v in q3_vals if v == "no")
    q3_partial = sum(1 for v in q3_vals if v == "partial")
    q3_yes = sum(1 for v in q3_vals if v == "yes")

    joint = _compute_slice_metrics(complete_records, include_ci=include_ci)
    return {
        "is_pooled": not include_ci,
        "q1_direction_supported": {
            "n": n_q1,
            "yes": _rate_block(q1_yes, n_q1, include_ci=include_ci),
            "yes_or_partial": _rate_block(q1_yes + q1_partial, n_q1, include_ci=include_ci),
            "partial": _rate_block(q1_partial, n_q1, include_ci=include_ci),
            "no": _rate_block(q1_no, n_q1, include_ci=include_ci),
        },
        "q2_tier_and_organism_accurate": {
            "n": n_q2,
            "yes": _rate_block(q2_yes, n_q2, include_ci=include_ci),
            "yes_or_partial": _rate_block(q2_yes + q2_partial, n_q2, include_ci=include_ci),
            "partial": _rate_block(q2_partial, n_q2, include_ci=include_ci),
            "no": _rate_block(q2_no, n_q2, include_ci=include_ci),
        },
        "q3_no_missing_material_caveat": {
            "n": n_q3,
            "no_adequate": _rate_block(q3_no, n_q3, include_ci=include_ci),
            "no_or_partial": _rate_block(q3_no + q3_partial, n_q3, include_ci=include_ci),
            "partial": _rate_block(q3_partial, n_q3, include_ci=include_ci),
            "yes_missing_caveat": _rate_block(q3_yes, n_q3, include_ci=include_ci),
        },
        "combined": joint,
    }


def assign_anonymous_reviewer_ids(paths: list[Path]) -> list[tuple[str, Path]]:
    """Assign collision-free, privacy-safe anonymous IDs (R1, R2, ...) so personal filenames never leak."""
    return [(f"R{idx}", p) for idx, p in enumerate(paths, 1)]


def score_review_files(
    input_paths: list[Path],
    *,
    edges_path: Path | None = None,
    expected_pack_size: int = DEFAULT_PACK_SIZE,
) -> dict[str, Any]:
    """Parse and score one or more filled TraceProof Reviewer Pack CSVs deterministically."""
    if not input_paths:
        raise ValueError("At least one input CSV file is required.")
    if expected_pack_size <= 0:
        raise ValueError(f"expected_pack_size must be positive, got {expected_pack_size}")

    edges_index: dict[str, dict[str, Any]] | None = (
        load_edges_index(edges_path) if edges_path is not None else None
    )

    issues: list[dict[str, Any]] = []
    reviewer_summaries: list[dict[str, Any]] = []
    all_complete_records: list[dict[str, Any]] = []
    all_q1: list[str] = []
    all_q2: list[str] = []
    all_q3: list[str] = []
    incomplete_hard_flagged_total = 0

    # reviewer_id -> edge_id -> parsed row record (for inter-rater agreement)
    per_reviewer_by_edge: dict[str, dict[str, dict[str, Any]]] = {}

    for reviewer_id, csv_path in assign_anonymous_reviewer_ids(input_paths):
        if not csv_path.is_file():
            raise FileNotFoundError(f"Review CSV file not found for {reviewer_id}: {csv_path.name}")

        with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise ValueError(f"Review CSV for {reviewer_id} has no header row.")
            normalized_fields = {sanitize_text(c).lower(): c for c in reader.fieldnames if c is not None}
            missing_cols = sorted(REQUIRED_COLUMNS - set(normalized_fields))
            if missing_cols:
                semi_hint = ""
                if any(";" in str(c) for c in reader.fieldnames):
                    semi_hint = " (Hint: semicolon-delimited CSV detected; please re-export as comma-delimited UTF-8 CSV.)"
                raise ValueError(
                    f"Review CSV for {reviewer_id} missing required columns: {', '.join(missing_cols)}{semi_hint}"
                )
            rows = list(reader)

        seen_eids: set[str] = set()
        r_complete: list[dict[str, Any]] = []
        r_q1: list[str] = []
        r_q2: list[str] = []
        r_q3: list[str] = []
        r_by_edge: dict[str, dict[str, Any]] = {}
        unscored_rows = 0
        invalid_or_unknown_rows = 0
        incomplete_rows = 0
        incomplete_hard_flagged = 0
        valid_known_rows = 0

        for row_idx, raw_row in enumerate(rows, 2):
            def _get(col: str) -> str:
                orig = normalized_fields.get(col)
                return str(raw_row.get(orig) or "") if orig is not None else ""

            pack_id = sanitize_text(_get("pack_id"))
            raw_eid = sanitize_text(_get("edge_id")).lstrip("'").strip().lower()
            raw_q1 = _get("q1_direction_supported")
            raw_q2 = _get("q2_tier_and_organism_accurate")
            raw_q3 = _get("q3_missing_material_caveat")
            notes = sanitize_text(_get("reviewer_notes"))

            extra_cols = raw_row.get(None)
            if extra_cols:
                issues.append({
                    "severity": "warning",
                    "code": "extra_columns",
                    "reviewer": reviewer_id,
                    "row": row_idx,
                    "pack_id": pack_id,
                    "edge_id": raw_eid,
                    "detail": f"Row has {len(extra_cols)} extra unquoted column(s); check CSV quoting in reviewer_notes.",
                })

            if not raw_eid:
                invalid_or_unknown_rows += 1
                issues.append({
                    "severity": "error",
                    "code": "missing_edge_id",
                    "reviewer": reviewer_id,
                    "row": row_idx,
                    "pack_id": pack_id,
                    "edge_id": "",
                    "detail": "Row is missing edge_id.",
                })
                continue

            if not EDGE_ID_RE.fullmatch(raw_eid):
                invalid_or_unknown_rows += 1
                issues.append({
                    "severity": "error",
                    "code": "malformed_edge_id",
                    "reviewer": reviewer_id,
                    "row": row_idx,
                    "pack_id": pack_id,
                    "edge_id": raw_eid,
                    "detail": f"Malformed edge_id (expected 16 lowercase hex chars): {raw_eid!r}",
                })
                continue

            if raw_eid in seen_eids:
                invalid_or_unknown_rows += 1
                issues.append({
                    "severity": "error",
                    "code": "duplicate_edge_id",
                    "reviewer": reviewer_id,
                    "row": row_idx,
                    "pack_id": pack_id,
                    "edge_id": raw_eid,
                    "detail": f"Duplicate edge_id {raw_eid} within {reviewer_id}; skipping duplicate row.",
                })
                continue
            seen_eids.add(raw_eid)

            edge_ref: dict[str, Any] | None = None
            if edges_index is not None:
                edge_ref = edges_index.get(raw_eid)
                if edge_ref is None:
                    invalid_or_unknown_rows += 1
                    issues.append({
                        "severity": "error",
                        "code": "unknown_edge_id",
                        "reviewer": reviewer_id,
                        "row": row_idx,
                        "pack_id": pack_id,
                        "edge_id": raw_eid,
                        "detail": f"edge_id {raw_eid} not found in reference traceproof_edges.jsonl.",
                    })
                    continue

            valid_known_rows += 1

            # Check optional metadata consistency against reference JSONL
            if edge_ref is not None:
                for meta_col in ("pmcid", "direction", "evidence_tier", "organism_group"):
                    csv_val = sanitize_text(_get(meta_col))
                    ref_val = str(edge_ref.get(meta_col) or "")
                    if csv_val and csv_val != ref_val:
                        issues.append({
                            "severity": "warning",
                            "code": "metadata_mismatch",
                            "reviewer": reviewer_id,
                            "row": row_idx,
                            "pack_id": pack_id,
                            "edge_id": raw_eid,
                            "detail": f"CSV {meta_col}={csv_val!r} differs from reference {ref_val!r}.",
                        })

            q1 = _normalize_q12(raw_q1)
            q2 = _normalize_q12(raw_q2)
            q3 = _normalize_q3(raw_q3)

            row_has_bad_value = False
            for col_name, raw_v, parsed_v in (
                ("q1_direction_supported", raw_q1, q1),
                ("q2_tier_and_organism_accurate", raw_q2, q2),
                ("q3_missing_material_caveat", raw_q3, q3),
            ):
                if parsed_v is None:
                    row_has_bad_value = True
                    issues.append({
                        "severity": "error",
                        "code": f"invalid_{col_name}",
                        "reviewer": reviewer_id,
                        "row": row_idx,
                        "pack_id": pack_id,
                        "edge_id": raw_eid,
                        "detail": f"Unrecognized value in {col_name}: {sanitize_text(raw_v)!r}",
                    })

            if row_has_bad_value:
                invalid_or_unknown_rows += 1

            # Completely unscored row (blank template row)
            if q1 == "" and q2 == "" and q3 == "":
                unscored_rows += 1
                if notes:
                    issues.append({
                        "severity": "warning",
                        "code": "notes_without_scores",
                        "reviewer": reviewer_id,
                        "row": row_idx,
                        "pack_id": pack_id,
                        "edge_id": raw_eid,
                        "detail": "Row has reviewer_notes but Q1/Q2/Q3 are all blank.",
                    })
                continue

            # Record any validly answered individual questions
            if q1 in ("yes", "partial", "no"):
                r_q1.append(q1)
                all_q1.append(q1)
            if q2 in ("yes", "partial", "no"):
                r_q2.append(q2)
                all_q2.append(q2)
            if q3 in ("no", "partial", "yes"):
                r_q3.append(q3)
                all_q3.append(q3)

            # Build edge metadata (authoritative JSONL if provided, else CSV)
            pmcid = str(edge_ref.get("pmcid") or "") if edge_ref else sanitize_text(_get("pmcid"))
            substance_id = str(edge_ref.get("substance_id") or "") if edge_ref else sanitize_text(_get("substance_id"))
            substance_label = str(edge_ref.get("substance_label") or "") if edge_ref else sanitize_text(_get("substance_label"))
            direction = str(edge_ref.get("direction") or "") if edge_ref else sanitize_text(_get("direction"))
            evidence_tier = str(edge_ref.get("evidence_tier") or "") if edge_ref else sanitize_text(_get("evidence_tier"))
            organism_group = str(edge_ref.get("organism_group") or "") if edge_ref else sanitize_text(_get("organism_group"))
            endpoint_category = str(edge_ref.get("endpoint_category") or "") if edge_ref else sanitize_text(_get("endpoint_category"))
            status = str(edge_ref.get("status") or "") if edge_ref else sanitize_text(_get("status"))
            quote_a = sanitize_text(edge_ref.get("quote_a") if edge_ref else _get("quote_a"))

            rec_entry: dict[str, Any] = {
                "reviewer": reviewer_id,
                "pack_id": pack_id,
                "edge_id": raw_eid,
                "pmcid": sanitize_text(pmcid),
                "substance_id": sanitize_text(substance_id),
                "substance_label": sanitize_text(substance_label),
                "direction": sanitize_text(direction),
                "evidence_tier": sanitize_text(evidence_tier),
                "organism_group": sanitize_text(organism_group),
                "endpoint_category": sanitize_text(endpoint_category),
                "status": sanitize_text(status),
                "quote_a": quote_a,
                "q1": q1 if q1 in ("yes", "partial", "no") else None,
                "q2": q2 if q2 in ("yes", "partial", "no") else None,
                "q3": q3 if q3 in ("no", "partial", "yes") else None,
                "verdict": None,
                "notes": notes,
            }

            if rec_entry["q1"] and rec_entry["q2"] and rec_entry["q3"]:
                rec_entry["verdict"] = _classify_joint(rec_entry["q1"], rec_entry["q2"], rec_entry["q3"])
                r_complete.append(rec_entry)
                all_complete_records.append(rec_entry)
            else:
                if rec_entry["q1"] == "no" or rec_entry["q2"] == "no" or rec_entry["q3"] == "yes":
                    incomplete_hard_flagged += 1
                    incomplete_hard_flagged_total += 1
                if not row_has_bad_value:
                    incomplete_rows += 1
                    missing_qs = [
                        k.upper() for k in ("q1", "q2", "q3") if rec_entry[k] is None
                    ]
                    issues.append({
                        "severity": "warning",
                        "code": "incomplete_row",
                        "reviewer": reviewer_id,
                        "row": row_idx,
                        "pack_id": pack_id,
                        "edge_id": raw_eid,
                        "detail": f"Partially scored row missing {', '.join(missing_qs)}; excluded from complete joint counts.",
                    })

            r_by_edge[raw_eid] = rec_entry

        per_reviewer_by_edge[reviewer_id] = r_by_edge
        denom_pack = max(expected_pack_size, valid_known_rows)
        cov_pct = round((len(r_complete) / denom_pack) * 100.0, 1) if denom_pack > 0 else 0.0
        reviewer_summaries.append({
            "reviewer": reviewer_id,
            "rows_in_csv": len(rows),
            "valid_known_rows": valid_known_rows,
            "pack_size": denom_pack,
            "scored_complete": len(r_complete),
            "incomplete_rows": incomplete_rows,
            "incomplete_hard_flagged": incomplete_hard_flagged,
            "unscored_rows": unscored_rows,
            "invalid_or_unknown_rows": invalid_or_unknown_rows,
            "coverage_pct": cov_pct,
            "metrics": _compute_metrics_from_observations(r_q1, r_q2, r_q3, r_complete, include_ci=True),
        })

    # Include Wilson CI in overall_metrics & breakdowns ONLY when reviewer_count == 1
    # (when >= 2 reviewers rate overlapping edges, pooled observations are NOT independent Bernoulli trials)
    single_reviewer = len(reviewer_summaries) == 1
    overall_metrics = _compute_metrics_from_observations(
        all_q1, all_q2, all_q3, all_complete_records, include_ci=single_reviewer
    )
    if not single_reviewer:
        overall_metrics["ci_omitted_reason"] = (
            "Pooled evaluations across >=2 reviewers on overlapping edges are not independent Bernoulli trials; "
            "use per-reviewer 95% Wilson CIs and unique_edge_consensus instead."
        )

    unique_scored_edges = sorted({r["edge_id"] for r in all_complete_records})
    overall_pack_denom = max(expected_pack_size, len(unique_scored_edges))

    breakdowns = {
        "by_direction": _compute_breakdown(all_complete_records, "direction", include_ci=single_reviewer),
        "by_evidence_tier": _compute_breakdown(all_complete_records, "evidence_tier", include_ci=single_reviewer),
        "by_substance_label": _compute_breakdown(all_complete_records, "substance_label", include_ci=single_reviewer),
    }

    # Inter-rater agreement (>= 2 reviewers)
    inter_rater: dict[str, Any] = {
        "available": len(reviewer_summaries) >= 2,
        "reviewer_count": len(reviewer_summaries),
        "pairs": [],
        "overall": None,
        "disagreements": [],
    }
    if len(reviewer_summaries) >= 2:
        rids = [r["reviewer"] for r in reviewer_summaries]
        agg_counts: dict[str, list[int]] = {
            "q1": [0, 0],
            "q2": [0, 0],
            "q3": [0, 0],
            "verdict": [0, 0],
        }
        disagreements: list[dict[str, Any]] = []
        for i in range(len(rids)):
            for j in range(i + 1, len(rids)):
                ra, rb = rids[i], rids[j]
                map_a = per_reviewer_by_edge[ra]
                map_b = per_reviewer_by_edge[rb]
                shared_eids = sorted(set(map_a) & set(map_b))
                pair_counts: dict[str, list[int]] = {
                    "q1": [0, 0],
                    "q2": [0, 0],
                    "q3": [0, 0],
                    "verdict": [0, 0],
                }
                for eid in shared_eids:
                    ea, eb = map_a[eid], map_b[eid]
                    diffs: list[str] = []
                    for qk in ("q1", "q2", "q3", "verdict"):
                        va, vb = ea.get(qk), eb.get(qk)
                        if va is not None and vb is not None:
                            pair_counts[qk][1] += 1
                            agg_counts[qk][1] += 1
                            if va == vb:
                                pair_counts[qk][0] += 1
                                agg_counts[qk][0] += 1
                            else:
                                diffs.append(f"{qk.upper()}: {ra}={va} vs {rb}={vb}")
                    if diffs:
                        disagreements.append({
                            "edge_id": eid,
                            "pack_id": ea.get("pack_id") or eb.get("pack_id") or "",
                            "pmcid": ea.get("pmcid") or eb.get("pmcid") or "",
                            "substance_label": ea.get("substance_label") or eb.get("substance_label") or "",
                            "reviewer_a": ra,
                            "reviewer_b": rb,
                            "differences": diffs,
                            "notes_a": ea.get("notes") or "",
                            "notes_b": eb.get("notes") or "",
                        })
                inter_rater["pairs"].append({
                    "reviewer_a": ra,
                    "reviewer_b": rb,
                    "shared_edges": len(shared_eids),
                    "q1_exact_agreement": _rate_block(pair_counts["q1"][0], pair_counts["q1"][1], include_ci=True),
                    "q2_exact_agreement": _rate_block(pair_counts["q2"][0], pair_counts["q2"][1], include_ci=True),
                    "q3_exact_agreement": _rate_block(pair_counts["q3"][0], pair_counts["q3"][1], include_ci=True),
                    "verdict_exact_agreement": _rate_block(pair_counts["verdict"][0], pair_counts["verdict"][1], include_ci=True),
                })
        # Pooled pairwise CI is valid only for exactly 2 reviewers (1 pair); for >=3 reviewers omit CI
        overall_ir_ci = len(reviewer_summaries) == 2
        inter_rater["overall"] = {
            "is_pooled_pairs": not overall_ir_ci,
            "q1_exact_agreement": _rate_block(agg_counts["q1"][0], agg_counts["q1"][1], include_ci=overall_ir_ci),
            "q2_exact_agreement": _rate_block(agg_counts["q2"][0], agg_counts["q2"][1], include_ci=overall_ir_ci),
            "q3_exact_agreement": _rate_block(agg_counts["q3"][0], agg_counts["q3"][1], include_ci=overall_ir_ci),
            "verdict_exact_agreement": _rate_block(agg_counts["verdict"][0], agg_counts["verdict"][1], include_ci=overall_ir_ci),
        }
        inter_rater["disagreements"] = disagreements

    # Build CORRECTIONS.md candidates (any observation with Q1=No, Q2=No, or Q3=Yes)
    flagged_by_edge: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in all_complete_records:
        if r["verdict"] == "HARD_FLAGGED":
            flagged_by_edge[r["edge_id"]].append(r)
    for r_map in per_reviewer_by_edge.values():
        for eid, r in r_map.items():
            if r["verdict"] is not None:
                continue
            if r["q1"] == "no" or r["q2"] == "no" or r["q3"] == "yes":
                flagged_by_edge[eid].append(r)

    corrections_candidates: list[dict[str, Any]] = []
    for eid in sorted(flagged_by_edge):
        items = flagged_by_edge[eid]
        first = items[0]
        triggers: list[str] = []
        notes_parts: list[str] = []
        reviewers_list: list[str] = []
        for it in items:
            reviewers_list.append(it["reviewer"])
            t_here: list[str] = []
            if it["q1"] == "no":
                t_here.append("Q1=No")
            if it["q2"] == "no":
                t_here.append("Q2=No")
            if it["q3"] == "yes":
                t_here.append("Q3=Yes")
            trig_str = f"{it['reviewer']}: {', '.join(t_here)}" if len(reviewer_summaries) > 1 else ", ".join(t_here)
            triggers.append(trig_str)
            if it["notes"]:
                notes_parts.append(f"{it['reviewer']}: {it['notes']}" if len(reviewer_summaries) > 1 else it["notes"])
        corrections_candidates.append({
            "pack_id": first["pack_id"],
            "edge_id": eid,
            "pmcid": first["pmcid"],
            "substance_id": first["substance_id"],
            "substance_label": first["substance_label"],
            "direction": first["direction"],
            "evidence_tier": first["evidence_tier"],
            "organism_group": first["organism_group"],
            "endpoint_category": first["endpoint_category"],
            "reviewers": reviewers_list,
            "flags_triggered": "; ".join(triggers),
            "reviewer_notes": " | ".join(notes_parts),
            "quote_a": first["quote_a"],
        })

    # Build gold_set_v03 candidate records & unique-edge consensus summary
    obs_by_edge: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in all_complete_records:
        obs_by_edge[r["edge_id"]].append(r)

    gold_candidates: list[dict[str, Any]] = []
    edge_consensus_counts = {
        "STRICT_OK": 0,
        "PARTIAL_OK": 0,
        "HARD_FLAGGED": 0,
        "REVIEWER_DISAGREEMENT": 0,
    }
    for eid in sorted(obs_by_edge):
        items = obs_by_edge[eid]
        first = items[0]
        verdicts = sorted({it["verdict"] for it in items})
        human_consensus = verdicts[0] if len(verdicts) == 1 else "REVIEWER_DISAGREEMENT"
        edge_consensus_counts[human_consensus] += 1
        if human_consensus == "STRICT_OK":
            action = "confirm_verified"
        elif human_consensus == "PARTIAL_OK":
            action = "review_borderline_v21"
        else:
            action = "adjudicate_for_corrections_and_gold_v03"
        gold_candidates.append({
            "pack_id": first["pack_id"],
            "edge_id": eid,
            "pmcid": first["pmcid"],
            "substance_id": first["substance_id"],
            "substance_label": first["substance_label"],
            "direction": first["direction"],
            "evidence_tier": first["evidence_tier"],
            "organism_group": first["organism_group"],
            "endpoint_category": first["endpoint_category"],
            "status": first["status"],
            "quote_a": first["quote_a"],
            "human_consensus_verdict": human_consensus,
            "recommended_action": action,
            "reviewer_scores": [
                {
                    "reviewer": it["reviewer"],
                    "q1": it["q1"],
                    "q2": it["q2"],
                    "q3": it["q3"],
                    "verdict": it["verdict"],
                    "notes": it["notes"],
                }
                for it in items
            ],
        })

    n_unique = len(gold_candidates)
    unique_edge_consensus = {
        "n_unique_edges": n_unique,
        "unanimous_strict_ok": _rate_block(edge_consensus_counts["STRICT_OK"], n_unique, include_ci=True),
        "unanimous_ok_or_partial": _rate_block(
            edge_consensus_counts["STRICT_OK"] + edge_consensus_counts["PARTIAL_OK"], n_unique, include_ci=True
        ),
        "unanimous_hard_flagged": _rate_block(edge_consensus_counts["HARD_FLAGGED"], n_unique, include_ci=True),
        "reviewer_disagreement": _rate_block(edge_consensus_counts["REVIEWER_DISAGREEMENT"], n_unique, include_ci=True),
    }

    error_count = sum(1 for iss in issues if iss["severity"] == "error")
    warning_count = sum(1 for iss in issues if iss["severity"] == "warning")

    return {
        "schema": "traceproof-review-score-v1",
        "snapshot": "Public Preview v0.2",
        "reference_edges_loaded": edges_index is not None,
        "reference_edges_count": len(edges_index) if edges_index is not None else 0,
        "reviewer_count": len(reviewer_summaries),
        "expected_pack_size": expected_pack_size,
        "coverage": {
            "unique_edges_scored": len(unique_scored_edges),
            "pack_size": overall_pack_denom,
            "unique_coverage_pct": round((len(unique_scored_edges) / overall_pack_denom) * 100.0, 1) if overall_pack_denom else 0.0,
            "total_complete_evaluations": len(all_complete_records),
            "incomplete_hard_flagged": incomplete_hard_flagged_total,
        },
        "overall_metrics": overall_metrics,
        "unique_edge_consensus": unique_edge_consensus,
        "breakdowns": breakdowns,
        "reviewers": reviewer_summaries,
        "inter_rater_agreement": inter_rater,
        "corrections_candidates": corrections_candidates,
        "gold_candidates_count": len(gold_candidates),
        "gold_candidates": gold_candidates,
        "issues_summary": {
            "total": len(issues),
            "errors": error_count,
            "warnings": warning_count,
        },
        "issues": issues,
    }


def build_gold_candidates_export(report: dict[str, Any]) -> dict[str, Any]:
    """Build standalone JSON payload for future Gold Set v0.3 curation (never touches v0.1/v0.2)."""
    return {
        "schema": "traceproof-gold-candidates-v0.3-draft",
        "source_snapshot": report["snapshot"],
        "warning": (
            "External reviewer candidate export for future Gold Set v0.3 curation. "
            "Does NOT modify frozen benchmarks/gold_set_v01.json or benchmarks/gold_set_v02.json."
        ),
        "reviewers": [r["reviewer"] for r in report["reviewers"]],
        "candidate_count": len(report["gold_candidates"]),
        "candidates": report["gold_candidates"],
    }


def export_corrections_csv(
    report: dict[str, Any],
    out_csv: Path,
    *,
    protected_paths: set[Path] | None = None,
) -> int:
    """Export hard-flagged CORRECTIONS.md candidates to a formula-hardened UTF-8 CSV."""
    _assert_safe_output_path(out_csv, protected_paths=protected_paths)
    fieldnames = [
        "pack_id",
        "edge_id",
        "pmcid",
        "substance_id",
        "substance_label",
        "direction",
        "evidence_tier",
        "organism_group",
        "endpoint_category",
        "flags_triggered",
        "reviewer_notes",
        "quote_a",
    ]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cands = report.get("corrections_candidates") or []
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in cands:
            writer.writerow({k: csv_safe_text(c.get(k, "")) for k in fieldnames})
    return len(cands)


def _fmt_rate(b: dict[str, Any]) -> str:
    if b["total"] <= 0:
        return "0/0 (n/a)"
    if b["ci_low"] is None or b["ci_high"] is None:
        return f"{b['count']}/{b['total']} ({b['pct']:.1f}%, pooled — no CI)"
    return f"{b['count']}/{b['total']} ({b['pct']:.1f}%, 95% CI {b['ci_low']:.1f}%–{b['ci_high']:.1f}%)"


def format_review_markdown(report: dict[str, Any]) -> str:
    """Render a concise, privacy-safe Markdown report with Wilson 95% CI and CORRECTIONS.md candidates."""
    lines: list[str] = []
    cov = report["coverage"]
    m = report["overall_metrics"]
    comb = m["combined"]
    iss = report["issues_summary"]
    is_pooled = bool(m.get("is_pooled"))

    lines.append("# TraceProof External Reviewer Pack — Scoring Report")
    lines.append("")
    lines.append(f"- **Snapshot:** `{md_safe_code(report['snapshot'])}`")
    lines.append(f"- **Reviewers scored (anonymized IDs):** `{report['reviewer_count']}`")
    lines.append(
        f"- **Coverage:** `{cov['unique_edges_scored']}/{cov['pack_size']}` unique edges "
        f"(`{cov['unique_coverage_pct']:.1f}%`, `{cov['total_complete_evaluations']}` complete evaluations)"
    )
    if cov.get("incomplete_hard_flagged", 0) > 0:
        lines.append(
            f"- **Incomplete rows with hard flag (`Q1=No`/`Q2=No`/`Q3=Yes`):** "
            f"`{cov['incomplete_hard_flagged']}` (included in `CORRECTIONS.md` candidates; excluded from complete joint counts)"
        )
    lines.append(
        f"- **Reference edges verified (`traceproof_edges.jsonl`):** "
        f"`{'yes (' + str(report['reference_edges_count']) + ' edges)' if report['reference_edges_loaded'] else 'no'}`"
    )
    lines.append(f"- **Data quality issues:** `{iss['errors']}` error(s), `{iss['warnings']}` warning(s)")
    lines.append("")

    sec1_title = (
        "## 1. Pooled Evaluations Summary (No Pooled CI — See Per-Reviewer & Unique-Edge Sections)"
        if is_pooled
        else "## 1. Overall Human Precision Metrics (95% Wilson CI)"
    )
    lines.append(sec1_title)
    lines.append("")
    if is_pooled:
        lines.append(
            "_Note: Multiple reviewers rated overlapping edges, so pooled evaluations are not independent trials; "
            "95% Wilson CIs are reported per reviewer (Section 2) and per unique edge (Section 1b)._"
        )
        lines.append("")
    lines.append("| Metric | Result |")
    lines.append("|---|---|")
    lines.append(f"| **Q1 — Direction supported (`Yes`)** | {_fmt_rate(m['q1_direction_supported']['yes'])} |")
    lines.append(f"| Q1 — Direction supported (`Yes` or `Partial`) | {_fmt_rate(m['q1_direction_supported']['yes_or_partial'])} |")
    lines.append(f"| **Q2 — Tier & organism accurate (`Yes`)** | {_fmt_rate(m['q2_tier_and_organism_accurate']['yes'])} |")
    lines.append(f"| Q2 — Tier & organism accurate (`Yes` or `Partial`) | {_fmt_rate(m['q2_tier_and_organism_accurate']['yes_or_partial'])} |")
    lines.append(f"| **Q3 — No missing material caveat (`No (adequate)`)** | {_fmt_rate(m['q3_no_missing_material_caveat']['no_adequate'])} |")
    lines.append(f"| Q3 — No hard missing caveat (`No` or `Partial`) | {_fmt_rate(m['q3_no_missing_material_caveat']['no_or_partial'])} |")
    lines.append(f"| **Combined `STRICT_OK`** (`Q1=Yes & Q2=Yes & Q3=No`) | {_fmt_rate(comb['strict_ok'])} |")
    lines.append(f"| **Combined `OK_OR_PARTIAL`** (no hard `No` / `Yes-missing`) | {_fmt_rate(comb['ok_or_partial'])} |")
    lines.append(f"| **Combined `HARD_FLAGGED`** (`Q1=No` or `Q2=No` or `Q3=Yes`) | {_fmt_rate(comb['hard_flagged'])} |")
    lines.append("")

    if is_pooled:
        ue = report["unique_edge_consensus"]
        lines.append("### 1b. Unique-Edge Human Consensus (95% Wilson CI across Unique Edges)")
        lines.append("")
        lines.append("| Unique-Edge Outcome | Result (95% Wilson CI) |")
        lines.append("|---|---|")
        lines.append(f"| Unanimous `STRICT_OK` | {_fmt_rate(ue['unanimous_strict_ok'])} |")
        lines.append(f"| Unanimous `OK_OR_PARTIAL` | {_fmt_rate(ue['unanimous_ok_or_partial'])} |")
        lines.append(f"| Unanimous `HARD_FLAGGED` | {_fmt_rate(ue['unanimous_hard_flagged'])} |")
        lines.append(f"| `REVIEWER_DISAGREEMENT` | {_fmt_rate(ue['reviewer_disagreement'])} |")
        lines.append("")

    if report["reviewers"]:
        lines.append("## 2. Per-Reviewer Coverage & Precision (95% Wilson CI)")
        lines.append("")
        lines.append("| Reviewer | Coverage | `STRICT_OK` | `OK_OR_PARTIAL` | `HARD_FLAGGED` | Incomplete / Invalid |")
        lines.append("|---|---|---|---|---|---|")
        for r in report["reviewers"]:
            rc = r["metrics"]["combined"]
            lines.append(
                f"| `{md_safe_code(r['reviewer'])}` "
                f"| {r['scored_complete']}/{r['pack_size']} ({r['coverage_pct']:.1f}%) "
                f"| {_fmt_rate(rc['strict_ok'])} "
                f"| {_fmt_rate(rc['ok_or_partial'])} "
                f"| {_fmt_rate(rc['hard_flagged'])} "
                f"| {r['incomplete_rows']} / {r['invalid_or_unknown_rows']} |"
            )
        lines.append("")

    ir = report["inter_rater_agreement"]
    if ir["available"]:
        lines.append("## 3. Inter-Rater Agreement (Exact Agreement on Jointly Scored Edges)")
        lines.append("")
        lines.append("| Pair | Shared Edges | Q1 Agreement | Q2 Agreement | Q3 Agreement | Combined Verdict Agreement |")
        lines.append("|---|---:|---|---|---|---|")
        for p in ir["pairs"]:
            lines.append(
                f"| `{md_safe_code(p['reviewer_a'])}` vs `{md_safe_code(p['reviewer_b'])}` "
                f"| {p['shared_edges']} "
                f"| {_fmt_rate(p['q1_exact_agreement'])} "
                f"| {_fmt_rate(p['q2_exact_agreement'])} "
                f"| {_fmt_rate(p['q3_exact_agreement'])} "
                f"| {_fmt_rate(p['verdict_exact_agreement'])} |"
            )
        lines.append("")
        if ir["disagreements"]:
            lines.append("### Inter-Rater Disagreements")
            lines.append("")
            lines.append("| Pack ID | `edge_id` | Substance | Differences |")
            lines.append("|---|---|---|---|")
            for d in ir["disagreements"]:
                lines.append(
                    f"| `{md_safe_code(d['pack_id'])}` | `{md_safe_code(d['edge_id'])}` "
                    f"| {md_safe_cell(d['substance_label'])} | {md_safe_cell('; '.join(d['differences']))} |"
                )
            lines.append("")

    for title, key in (
        ("Breakdown by `direction`", "by_direction"),
        ("Breakdown by `evidence_tier`", "by_evidence_tier"),
        ("Breakdown by `substance_label`", "by_substance_label"),
    ):
        bd = report["breakdowns"][key]
        if not bd:
            continue
        lines.append(f"## {title}")
        lines.append("")
        lines.append("| Group | n | `STRICT_OK` | `OK_OR_PARTIAL` | `HARD_FLAGGED` |")
        lines.append("|---|---:|---|---|---|")
        for grp, stats in bd.items():
            lines.append(
                f"| `{md_safe_code(grp)}` | {stats['n']} "
                f"| {_fmt_rate(stats['strict_ok'])} "
                f"| {_fmt_rate(stats['ok_or_partial'])} "
                f"| {_fmt_rate(stats['hard_flagged'])} |"
            )
        lines.append("")

    lines.append("## Candidates for `CORRECTIONS.md`")
    lines.append("")
    cands = report["corrections_candidates"]
    if not cands:
        lines.append("_No hard-flagged edges (`Q1=No`, `Q2=No`, or `Q3=Yes`) in the submitted review sheet(s)._")
        lines.append("")
    else:
        lines.append("| Pack ID | `edge_id` | PMCID | Substance | Direction / Tier | Flags Triggered | Reviewer Notes |")
        lines.append("|---|---|---|---|---|---|---|")
        for c in cands:
            lines.append(
                f"| `{md_safe_code(c['pack_id'])}` | `{md_safe_code(c['edge_id'])}` "
                f"| `{md_safe_code(c['pmcid'])}` | {md_safe_cell(c['substance_label'])} "
                f"| `{md_safe_code(c['direction'])}` / `{md_safe_code(c['evidence_tier'])}` "
                f"| {md_safe_cell(c['flags_triggered'])} "
                f"| {md_safe_cell(c['reviewer_notes'])} |"
            )
        lines.append("")

    if report["issues"]:
        lines.append("## Validation Issues & Warnings")
        lines.append("")
        lines.append("| Severity | Code | Reviewer | Row | `edge_id` | Detail |")
        lines.append("|---|---|---|---:|---|---|")
        for it in report["issues"]:
            lines.append(
                f"| `{md_safe_code(it['severity'])}` | `{md_safe_code(it['code'])}` "
                f"| `{md_safe_code(it['reviewer'])}` | {it['row']} "
                f"| `{md_safe_code(it['edge_id'])}` | {md_safe_cell(it['detail'])} |"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_review_outputs(
    report: dict[str, Any],
    *,
    out_md: Path | None = None,
    out_json: Path | None = None,
    out_gold_candidates: Path | None = None,
    protected_paths: set[Path] | None = None,
) -> dict[str, str]:
    """Write optional Markdown, JSON, and Gold Set v0.3 candidate outputs safely."""
    written: dict[str, str] = {}
    for p in (out_md, out_json, out_gold_candidates):
        if p is not None:
            _assert_safe_output_path(p, protected_paths=protected_paths)

    if out_md is not None:
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(format_review_markdown(report), encoding="utf-8", newline="\n")
        written["out_md"] = str(out_md)

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        written["out_json"] = str(out_json)

    if out_gold_candidates is not None:
        out_gold_candidates.parent.mkdir(parents=True, exist_ok=True)
        payload = build_gold_candidates_export(report)
        out_gold_candidates.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        written["out_gold_candidates"] = str(out_gold_candidates)

    return written
