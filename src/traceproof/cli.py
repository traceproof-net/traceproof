"""Command-line interface for TraceProof evidence pipeline and static Atlas builder."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .benchmark import DEFAULT_THRESHOLDS, evaluate_gold_set, format_benchmark_report
from .consensus import compute_consensus
from .epmc import IncompleteRecheckError, PoliteEPMCClient, build_epmc_query, build_substance_denominator_query
from .llm import build_paper_user_prompt, build_static_system_prompt, call_local_llm
from .release import (
    DEFAULT_PLACEHOLDER_REPO_URL,
    DEFAULT_PLACEHOLDER_SITE_URL,
    DEFAULT_RELEASE_VERSION,
    check_repo_hygiene,
    package_release,
)
from .parser import (
    ALLOWED_EXTRACT_SCOPES,
    NORMALIZER_VERSION,
    ParsedPaper,
    SCHEMA_VERSION,
    VALIDATOR_VERSION,
    parse_jats_xml,
    read_xml_bounded,
    sha256_text,
    validate_pmcid,
)
from .render import DEFAULT_REPO_ISSUES_URL, build_site, sync_site_ui
from .review import (
    DEFAULT_PACK_SIZE,
    assign_anonymous_reviewer_ids,
    format_review_markdown,
    score_review_files,
    write_review_outputs,
)
from .storage import (
    DEFAULT_DB_NAME,
    apply_retraction_updates,
    export_audit_sample,
    init_db,
    remember_audit_rejections,
    save_parsed_paper,
    set_metadata,
)
from .validator import validate_fact
from .vocab import Vocab

def cmd_fetch(args: argparse.Namespace, vocab: Vocab, conn: sqlite3.Connection) -> None:
    client = PoliteEPMCClient()
    xml_dir = Path(args.xml_dir)
    xml_dir.mkdir(parents=True, exist_ok=True)
    if args.custom_terms:
        raw_terms = [t.strip().strip('"') for t in args.custom_terms.split(",") if t.strip()]
        if not raw_terms:
            sys.exit("--custom-terms must contain at least one search term")
        for t in raw_terms:
            if any(ch in t for ch in '()"\\\n\r') or re.search(r"\b(?:LICENSE|OPEN_ACCESS|SRC|PUB_TYPE|IN_EPMC):", t, re.I):
                sys.exit(f"Unsafe term in --custom-terms: {t!r}")
        terms_clause = " OR ".join(f'"{t}"' for t in raw_terms)
        clean = (
            'OPEN_ACCESS:y AND IN_EPMC:y AND SRC:MED AND (LICENSE:"cc by" OR LICENSE:"cc0") '
            'NOT (PUB_TYPE:"retracted publication" OR PUB_TYPE:"retraction of publication" '
            'OR PUB_TYPE:"published erratum" OR PUB_TYPE:"review" OR PUB_TYPE:"review-article")'
        )
        tox = (
            '("toxicity" OR "toxic" OR "hepatotoxicity" OR "endocrine" OR "thyroid" OR "reproductive" '
            'OR "developmental" OR "immunotoxicity" OR "neurotoxicity" OR "oxidative stress" '
            'OR "inflammation" OR "genotoxicity" OR "microbiome" OR "bioaccumulation" OR "in vivo" OR "in vitro")'
        )
        query = f"({terms_clause}) AND {tox} AND {clean}"
    else:
        query = build_epmc_query(args.cohort)
    existing = (
        {r[0] for r in conn.execute("SELECT pmcid FROM papers").fetchall()}
        if args.skip_existing
        else set()
    )
    print(
        f"Fetching up to {args.limit} papers for cohort={args.cohort} (skip_existing={args.skip_existing}, known={len(existing)})...",
        flush=True,
    )

    fetched = 0
    passed_new = 0
    target_pass = getattr(args, "target_pass", 0) or 0
    cursor = "*"
    while fetched < args.limit and (target_pass <= 0 or passed_new < target_pass):
        page_size = min(100, max(args.limit - fetched, 50) if args.skip_existing else (args.limit - fetched))
        res = client.search(query, page_size=page_size, cursor=cursor)
        items = res.get("resultList", {}).get("result", [])
        if not items:
            break
        for r in items:
            if fetched >= args.limit or (target_pass > 0 and passed_new >= target_pass):
                break
            pmcid = r.get("pmcid")
            if not pmcid or pmcid in existing:
                continue
            try:
                validate_pmcid(pmcid)
            except ValueError as exc:
                print(f"  WARN skipping invalid PMCID: {exc}", flush=True)
                continue
            xml_path = xml_dir / f"{pmcid}.xml"
            if xml_path.exists():
                try:
                    xml_bytes = read_xml_bounded(xml_path)
                except ValueError as exc:
                    print(f"  WARN {pmcid}: local XML skipped ({exc})", flush=True)
                    continue
            else:
                try:
                    xml_bytes = client.fetch_xml(pmcid)
                except Exception as exc:
                    print(f"  WARN {pmcid}: XML fetch failed ({exc})", flush=True)
                    continue
            # Parse and verify license IN MEMORY before writing to disk
            paper = parse_jats_xml(xml_bytes, r, vocab)
            saved_path: Path | None = None
            if paper.license_ok and paper.sieve_status not in ("REJECT_MALFORMED_XML", "REJECT_XML_TOO_LARGE"):
                if not xml_path.exists():
                    xml_path.write_bytes(xml_bytes)
                saved_path = xml_path
            save_parsed_paper(conn, paper, saved_path, r)
            existing.add(pmcid)
            fetched += 1
            if paper.sieve_status == "PASS":
                passed_new += 1
            print(
                f"  [{fetched}/{args.limit} pass={passed_new}] {pmcid} sieve={paper.sieve_status} paras={len(paper.paragraphs)} subs={len(paper.detected_substances)}",
                flush=True,
            )
        nxt = res.get("nextCursorMark", "")
        if not nxt or nxt == cursor:
            break
        cursor = nxt


def cmd_ingest_dir(args: argparse.Namespace, vocab: Vocab, conn: sqlite3.Connection) -> None:
    xml_dir = Path(args.xml_dir)
    manifest_path = xml_dir / "manifest.json"
    if not manifest_path.exists():
        sys.exit(f"Missing manifest.json in {xml_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    counts: dict[str, int] = {}
    for item in manifest:
        pmcid = validate_pmcid(str(item["pmcid"]))
        xml_path = xml_dir / f"{pmcid}.xml"
        if not xml_path.exists():
            continue
        paper = parse_jats_xml(read_xml_bounded(xml_path), item, vocab)
        save_parsed_paper(conn, paper, xml_path if paper.license_ok else None, item)
        counts[paper.sieve_status] = counts.get(paper.sieve_status, 0) + 1
        print(
            f"  {pmcid:12s} sieve={paper.sieve_status:25s} lic={paper.license_xml_flag:26s} "
            f"corr={int(paper.has_correction)} ms={int(paper.is_author_manuscript)} "
            f"paras={len(paper.paragraphs):3d} subs={paper.detected_substances[:4]}",
            flush=True,
        )
    print(f"\nIngest summary: {json.dumps(counts)}", flush=True)


def cmd_extract(args: argparse.Namespace, vocab: Vocab, conn: sqlite3.Connection) -> None:
    api_key = args.api_key or os.environ.get("RDPFAS_API_KEY") or ""
    chat_template_kwargs: dict[str, Any] | None = None
    raw_ctk = getattr(args, "chat_template_kwargs", "") or ""
    if raw_ctk.strip():
        try:
            parsed_ctk = json.loads(raw_ctk)
        except json.JSONDecodeError as exc:
            sys.exit(f"Invalid --chat-template-kwargs JSON: {exc}")
        if not isinstance(parsed_ctk, dict):
            sys.exit("--chat-template-kwargs must be a JSON object")
        chat_template_kwargs = parsed_ctk
    sys_prompt = build_static_system_prompt(vocab)
    prompt_hash = sha256_text(sys_prompt)
    set_metadata(conn, "prompt_sha256", prompt_hash)
    set_metadata(conn, "validator_version", VALIDATOR_VERSION)
    set_metadata(conn, "schema_version", SCHEMA_VERSION)
    set_metadata(conn, "normalizer_version", NORMALIZER_VERSION)
    set_metadata(conn, "vocab_version", vocab.version)
    conn.commit()

    if args.pmcids:
        if args.retry_errors:
            print("WARN: --pmcids overrides --retry-errors", flush=True)
        target_ids = [validate_pmcid(p.strip()) for p in args.pmcids.split(",") if p.strip()]
        placeholders = ",".join("?" for _ in target_ids)
        rows = conn.execute(
            f"""
            SELECT p.pmcid, p.xml_path, p.meta_json
            FROM papers p
            WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
              AND p.pmcid IN ({placeholders})
            ORDER BY p.pmcid
            """,
            tuple(target_ids),
        ).fetchall()
    elif args.retry_errors:
        rows = conn.execute(
            """
            SELECT p.pmcid, p.xml_path, p.meta_json
            FROM papers p
            LEFT JOIN extractions e ON e.pmcid = p.pmcid AND e.model_name = ?
            WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
              AND (e.id IS NULL OR (e.error_text IS NOT NULL AND COALESCE(e.attempts, 1) < ?))
            ORDER BY p.pmcid
            LIMIT ?
            """,
            (args.model, args.max_attempts, args.limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT p.pmcid, p.xml_path, p.meta_json
            FROM papers p
            WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
              AND NOT EXISTS (
                SELECT 1 FROM extractions e WHERE e.pmcid = p.pmcid AND e.model_name = ?
              )
            ORDER BY p.pmcid
            LIMIT ?
            """,
            (args.model, args.limit),
        ).fetchall()

    print(f"Extracting {len(rows)} PASS papers using model={args.model} (family={args.family})...", flush=True)
    for i, (pmcid, xml_path_str, meta_json) in enumerate(rows, 1):
        validate_pmcid(pmcid)
        meta = json.loads(meta_json)
        paper = parse_jats_xml(read_xml_bounded(Path(xml_path_str)), meta, vocab)
        user_prompt, was_trunc = build_paper_user_prompt(paper, vocab=vocab)
        prev = conn.execute(
            "SELECT attempts FROM extractions WHERE pmcid = ? AND model_name = ?",
            (pmcid, args.model),
        ).fetchone()
        attempts = (prev[0] + 1) if prev and prev[0] else 1
        try:
            parsed, lmeta = call_local_llm(
                args.api_url,
                args.model,
                sys_prompt,
                user_prompt,
                api_key=api_key,
                chat_template_kwargs=chat_template_kwargs,
            )
            scope = str(parsed.get("study_scope") or "out_of_scope")
            raw_facts = parsed.get("facts") if isinstance(parsed.get("facts"), list) else []
            validated = [validate_fact(f, paper, vocab, scope) for f in raw_facts if isinstance(f, dict)]
            n_valid = sum(1 for v in validated if v["validation_status"] == "VALID")
            n_rej = len(validated) - n_valid
            conn.execute(
                """
                INSERT OR REPLACE INTO extractions (
                    pmcid, model_name, model_family, study_scope, was_truncated, elapsed_s,
                    prompt_tokens, completion_tokens, raw_json, validated_facts_json,
                    valid_count, rejected_count, error_text, attempts, prompt_sha256, validator_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?)
                """,
                (
                    pmcid, args.model, args.family, scope, int(was_trunc), lmeta["elapsed_s"],
                    lmeta["prompt_tokens"], lmeta["completion_tokens"],
                    json.dumps(parsed, ensure_ascii=False),
                    json.dumps(validated, ensure_ascii=False),
                    n_valid, n_rej, attempts, prompt_hash, VALIDATOR_VERSION,
                ),
            )
            conn.commit()
            print(
                f"  [{i}/{len(rows)}] {pmcid} scope={scope} valid={n_valid} rej={n_rej} "
                f"trunc={int(was_trunc)} time={lmeta['elapsed_s']}s",
                flush=True,
            )
        except Exception as exc:
            conn.execute(
                """
                INSERT OR REPLACE INTO extractions (
                    pmcid, model_name, model_family, study_scope, was_truncated,
                    valid_count, rejected_count, error_text, attempts, prompt_sha256, validator_version
                ) VALUES (?, ?, ?, NULL, ?, 0, 0, ?, ?, ?, ?)
                """,
                (pmcid, args.model, args.family, int(was_trunc), repr(exc), attempts, prompt_hash, VALIDATOR_VERSION),
            )
            conn.commit()
            print(f"  [{i}/{len(rows)}] {pmcid} ERROR (attempt {attempts}): {exc}", flush=True)


def cmd_revalidate(args: argparse.Namespace, vocab: Vocab, conn: sqlite3.Connection) -> None:
    """Deterministic 0-GPU re-validation of stored raw_json extractions under current validator/vocab."""
    rows = conn.execute(
        """
        SELECT e.id, e.pmcid, e.model_name, e.raw_json, p.xml_path, p.meta_json
        FROM extractions e
        JOIN papers p ON p.pmcid = e.pmcid
        WHERE e.error_text IS NULL AND e.raw_json IS NOT NULL AND p.xml_path IS NOT NULL
          AND p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
        ORDER BY e.pmcid, e.model_name
        """
    ).fetchall()
    paper_cache: dict[str, ParsedPaper] = {}
    reval_count = 0
    total_valid = 0
    total_rej = 0
    for ext_id, pmcid, _mname, raw_json, xml_path_str, meta_json in rows:
        validate_pmcid(pmcid)
        if pmcid not in paper_cache:
            meta = json.loads(meta_json)
            paper = parse_jats_xml(read_xml_bounded(Path(xml_path_str)), meta, vocab)
            paper_cache[pmcid] = paper
            # Keep paragraphs, retraction_ok, sieve_status & detected_substances_json strictly synchronized
            conn.execute(
                """
                UPDATE papers
                SET detected_substances_json = ?, retraction_ok = ?, sieve_status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE pmcid = ?
                """,
                (
                    json.dumps(paper.detected_substances, ensure_ascii=False),
                    int(paper.retraction_ok),
                    paper.sieve_status,
                    pmcid,
                ),
            )
            conn.execute("DELETE FROM paragraphs WHERE pmcid = ?", (pmcid,))
            conn.executemany(
                """
                INSERT INTO paragraphs (
                    pmcid, para_index, section_origin, sec_path, canonical_sha256, has_bibr_xref, bibr_spans_json, text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        paper.pmcid, p.para_index, p.section_origin, p.sec_path,
                        p.canonical_sha256, int(p.has_bibr_xref), json.dumps(p.bibr_sentence_spans), p.text,
                    )
                    for p in paper.paragraphs
                ],
            )
        paper = paper_cache[pmcid]
        parsed = json.loads(raw_json)
        scope = str(parsed.get("study_scope") or "out_of_scope")
        raw_facts = parsed.get("facts") if isinstance(parsed.get("facts"), list) else []
        validated = [validate_fact(f, paper, vocab, scope) for f in raw_facts if isinstance(f, dict)]
        n_valid = sum(1 for v in validated if v["validation_status"] == "VALID")
        n_rej = len(validated) - n_valid
        conn.execute(
            """
            UPDATE extractions
            SET study_scope = ?, validated_facts_json = ?, valid_count = ?, rejected_count = ?, validator_version = ?
            WHERE id = ?
            """,
            (scope, json.dumps(validated, ensure_ascii=False), n_valid, n_rej, VALIDATOR_VERSION, ext_id),
        )
        reval_count += 1
        total_valid += n_valid
        total_rej += n_rej

    set_metadata(conn, "validator_version", VALIDATOR_VERSION)
    set_metadata(conn, "schema_version", SCHEMA_VERSION)
    set_metadata(conn, "normalizer_version", NORMALIZER_VERSION)
    set_metadata(conn, "vocab_version", vocab.version)
    conn.commit()
    print(
        f"Re-validated {reval_count} extractions across {len(paper_cache)} papers (0s GPU): "
        f"valid={total_valid}, rejected={total_rej}, validator={VALIDATOR_VERSION}",
        flush=True,
    )


def cmd_consensus(args: argparse.Namespace, conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        """
        SELECT a.pmcid, a.study_scope, b.study_scope, a.validated_facts_json, b.validated_facts_json, p.has_correction
        FROM extractions a
        JOIN extractions b ON a.pmcid = b.pmcid
        JOIN papers p ON p.pmcid = a.pmcid
        WHERE a.model_name = ? AND b.model_name = ?
          AND a.model_family != b.model_family
          AND a.error_text IS NULL AND b.error_text IS NULL
          AND p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
        """,
        (args.model_a, args.model_b),
    ).fetchall()
    remember_audit_rejections(conn)
    rejected_ids = {r[0] for r in conn.execute("SELECT edge_id FROM audit_rejections").fetchall()}
    conn.execute("DELETE FROM consensus_edges WHERE model_a = ? AND model_b = ?", (args.model_a, args.model_b))
    totals: dict[str, int] = {}
    for pmcid, scope_a, scope_b, fa_json, fb_json, has_corr in rows:
        facts_a = json.loads(fa_json or "[]") if scope_a in ALLOWED_EXTRACT_SCOPES else []
        facts_b = json.loads(fb_json or "[]") if scope_b in ALLOWED_EXTRACT_SCOPES else []
        edges = compute_consensus(facts_a, facts_b, paper_has_correction=bool(has_corr))
        for e in edges:
            if e["edge_id"] in rejected_ids:
                e["status"] = "AUDIT_REJECTED"
            totals[e["status"]] = totals.get(e["status"], 0) + 1
            conn.execute(
                """
                INSERT INTO consensus_edges (
                    edge_id, quote_verbatim_sha256, pmcid, model_a, model_b, substance_id, substance_label,
                    evidence_tier, organism_group, particle_size_class, endpoint_category, direction,
                    is_mixture, section_origin, para_index, quote_iou, quote_a, quote_b,
                    dose_a, dose_b, flags_json, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    e["edge_id"], e["quote_verbatim_sha256"],
                    pmcid, args.model_a, args.model_b, e["substance_id"], e["substance_label"],
                    e["evidence_tier"], e["organism_group"], e["particle_size_class"],
                    e["endpoint_category"], e["direction"], int(e["is_mixture"]),
                    e["section_origin"], e["para_index"], e["quote_iou"],
                    e["quote_a"], e["quote_b"], e["dose_a"], e["dose_b"],
                    json.dumps(e.get("flags") or [], ensure_ascii=False),
                    e["status"],
                ),
            )
    conn.commit()
    print(f"Consensus computed across {len(rows)} paired papers: {json.dumps(totals)}", flush=True)


def cmd_recheck(conn: sqlite3.Connection) -> None:
    pmcids = [r[0] for r in conn.execute("SELECT pmcid FROM papers WHERE sieve_status = 'PASS'").fetchall()]
    if not pmcids:
        sys.exit("No PASS papers in this database, nothing was rechecked. Check the --db path.")
    client = PoliteEPMCClient()
    try:
        flagged = client.recheck_retractions(pmcids)
    except IncompleteRecheckError as exc:
        # Keep the retractions that were found, but never record an incomplete check as done.
        apply_retraction_updates(conn, exc.flagged)
        sys.exit(f"Retraction check incomplete, date not updated: {exc}")
    apply_retraction_updates(conn, flagged)
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    set_metadata(conn, "last_recheck_utc", ts_utc)
    conn.commit()
    print(
        f"Rechecked {len(pmcids)} PASS papers at {ts_utc}; flagged={len(flagged)}: {json.dumps(flagged, ensure_ascii=False)}",
        flush=True,
    )


def cmd_fetch_denominators(args: argparse.Namespace, vocab: Vocab, conn: sqlite3.Connection) -> None:
    """Fetch total Europe PMC hitCount (all licenses incl. paywall) and OA CC-BY/CC0 hitCount per active substance."""
    client = PoliteEPMCClient()
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    results: list[dict[str, Any]] = []
    subs = list(vocab.enabled_substances.values())
    print(f"Fetching Europe PMC denominators (all licenses vs CC-BY/CC0) for {len(subs)} active substances...", flush=True)
    for idx, s in enumerate(subs, 1):
        sid = s["id"]
        q_total = build_substance_denominator_query(s, oa_cc_only=False)
        q_oa = build_substance_denominator_query(s, oa_cc_only=True)
        res_total = client.search(q_total, page_size=1, sort="", require_oa=False, result_type="lite")
        res_oa = client.search(q_oa, page_size=1, sort="", require_oa=False, result_type="lite")
        hit_total = int(res_total.get("hitCount") or 0)
        hit_oa = int(res_oa.get("hitCount") or 0)
        row = {
            "substance_id": sid,
            "label": s["label"],
            "cohort": s["cohort"],
            "total_epmc_hits": hit_total,
            "oa_cc_hits": hit_oa,
            "query_total": q_total,
            "query_oa": q_oa,
            "fetched_utc": ts_utc,
        }
        results.append(row)
        conn.execute(
            """
            INSERT OR REPLACE INTO epmc_denominators (
                substance_id, label, cohort, total_epmc_hits, oa_cc_hits, query_total, query_oa, fetched_utc
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (sid, s["label"], s["cohort"], hit_total, hit_oa, q_total, q_oa, ts_utc),
        )
        conn.commit()
        print(f"  [{idx}/{len(subs)}] {sid:18s} {s['label']:32s} total={hit_total:6d}  oa_cc={hit_oa:5d}", flush=True)
    set_metadata(conn, "denominators_fetched_utc", ts_utc)
    conn.commit()
    if getattr(args, "out", ""):
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps({"fetched_utc": ts_utc, "substances": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"Saved denominators JSON to {out_p}", flush=True)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent.parent
    parser = argparse.ArgumentParser(description="TraceProof / RD-PFAS evidence pipeline")
    parser.add_argument("--vocab", default=str(repo_root / "vocab" / "vocab_v1.json"))
    parser.add_argument("--db", default=str(repo_root / "data" / DEFAULT_DB_NAME))
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_f = sub.add_parser("fetch", help="Fetch OA CC-BY/CC0 MED XMLs from Europe PMC")
    p_f.add_argument("--cohort", choices=["pfas", "pfas_tfa", "mp_np"], required=True)
    p_f.add_argument("--limit", type=int, default=100)
    p_f.add_argument("--target-pass", type=int, default=0, help="Optional stop threshold on newly fetched PASS papers")
    p_f.add_argument("--xml-dir", default=str(repo_root / "data" / "raw_xml"))
    p_f.add_argument("--skip-existing", action="store_true", help="Skip PMCIDs already stored in DB")
    p_f.add_argument("--custom-terms", default="", help="Optional custom EPMC substance query clause (keeps CC-BY/CC0 + MED + tox guards)")

    p_i = sub.add_parser("ingest-dir", help="Ingest local XML directory with manifest.json")
    p_i.add_argument("--xml-dir", required=True)

    p_e = sub.add_parser("extract", help="Run local OpenAI-compatible LLM extractor on PASS papers")
    p_e.add_argument("--model", required=True)
    p_e.add_argument("--family", required=True, help="Model family label (e.g. qwen, gemma)")
    p_e.add_argument("--api-url", default=os.environ.get("RDPFAS_API_URL", "http://127.0.0.1:8080/v1"))
    p_e.add_argument("--api-key", default="")
    p_e.add_argument("--limit", type=int, default=50)
    p_e.add_argument("--pmcids", default="", help="Optional comma-separated PMCIDs to extract/re-extract")
    p_e.add_argument("--retry-errors", action="store_true", help="Retry previously errored extractions")
    p_e.add_argument("--max-attempts", type=int, default=3)
    p_e.add_argument("--chat-template-kwargs", default="", help='Optional JSON object for chat_template_kwargs (e.g. \'{"reasoning_effort":"low"}\')')

    sub.add_parser("revalidate", help="Deterministically re-validate stored raw_json extractions (0s GPU)")

    p_c = sub.add_parser("consensus", help="Compute blind 2-model consensus (D8)")
    p_c.add_argument("--model-a", required=True)
    p_c.add_argument("--model-b", required=True)

    p_a = sub.add_parser("export-audit", help="Export deterministic audit markdown sample")
    p_a.add_argument("--out", default=str(repo_root / "data" / "audit_sample_30.md"))
    p_a.add_argument("--size", type=int, default=30)
    p_a.add_argument("--seed", type=int, default=42)

    sub.add_parser("recheck-retractions", help="Recheck PASS papers in Europe PMC for late retractions")

    p_d = sub.add_parser("fetch-denominators", help="Fetch total vs OA CC-BY/CC0 Europe PMC hitCounts per active substance")
    p_d.add_argument("--out", default="", help="Optional JSON output path")

    p_r = sub.add_parser("render-site", help="Build strict-CSP static TraceProof Atlas directory (site/)")
    p_r.add_argument("--site-dir", default=str(repo_root / "site"))
    p_r.add_argument("--audit-scorecard", default="", help="Optional audit scorecard JSON path")
    p_r.add_argument("--repo-issues-url", default=DEFAULT_REPO_ISSUES_URL)
    p_r.add_argument("--release-label", default="Public Preview v0.2")
    p_r.add_argument("--ui-only", action="store_true", help="Sync only static UI assets from src/traceproof/web/ without touching site/data/*")
    p_r.add_argument("--overwrite-data", action="store_true", help="Explicitly allow overwriting existing frozen site/data/* files")

    p_b = sub.add_parser("benchmark", help="Run deterministic 0-GPU Gold Set regression benchmark")
    p_b.add_argument("--gold-set", default=str(repo_root / "benchmarks" / "gold_set_v01.json"))
    p_b.add_argument("--json", action="store_true", help="Print machine-readable JSON summary")
    p_b.add_argument("--out", default="", help="Optional path to write full JSON benchmark report")
    p_b.add_argument("--min-precision", type=float, default=DEFAULT_THRESHOLDS["min_verified_precision_pct"])
    p_b.add_argument("--min-strict-recall", type=float, default=DEFAULT_THRESHOLDS["min_strict_ok_verified_recall_pct"])
    p_b.add_argument("--min-trap-recall", type=float, default=DEFAULT_THRESHOLDS["min_trap_recall_pct"])
    p_b.add_argument("--max-hard-error-rate", type=float, default=DEFAULT_THRESHOLDS["max_verified_hard_error_rate_pct"])
    p_b.add_argument("--max-guarded-fpr", type=float, default=DEFAULT_THRESHOLDS["max_guarded_hard_error_fpr_pct"])

    p_h = sub.add_parser("check-hygiene", help="Run CI AppSec, JSON/JSONL/CSV, and privacy hygiene checks")
    p_h.add_argument("--root", default=str(repo_root))

    p_pkg = sub.add_parser("package-release", help="Build clean public_repo/ and Zenodo v0.2 archival bundle")
    p_pkg.add_argument("--root", default=str(repo_root))
    p_pkg.add_argument("--out-dir", default=str(repo_root / "data" / "release_v0.2"))
    p_pkg.add_argument("--version", default=DEFAULT_RELEASE_VERSION)
    p_pkg.add_argument("--repo-url", default=DEFAULT_PLACEHOLDER_REPO_URL, help="Target GitHub repository URL")
    p_pkg.add_argument("--site-url", default=DEFAULT_PLACEHOLDER_SITE_URL, help="Target public Atlas domain URL")
    p_pkg.add_argument("--x-url", default="", help="Optional project X profile URL (https://x.com/<handle>)")
    p_pkg.add_argument("--linkedin-url", default="", help="Optional project LinkedIn company URL (https://www.linkedin.com/company/<slug>)")
    p_pkg.add_argument("--bluesky-url", default="", help="Optional project Bluesky profile URL (https://bsky.app/profile/<handle>)")
    p_pkg.add_argument("--sponsors-url", default="", help="Optional GitHub Sponsors URL (https://github.com/sponsors/<handle>)")
    p_pkg.add_argument("--contact-email", default="", help="Optional public project mailbox on the project's own domain (contact@<domain>)")
    p_pkg.add_argument("--maintainer", default="", help="Optional public signature for the About section (first name and nickname)")
    p_pkg.add_argument("--final", action="store_true", help="Fail if placeholder URLs are used")
    p_pkg.add_argument("--skip-subtests", action="store_true", help="Skip running unittest+benchmark inside exported public_repo")

    p_sr = sub.add_parser("score-review", help="Score filled External Reviewer Pack CSV file(s) with 95%% Wilson CI")
    p_sr.add_argument("--input", nargs="+", required=True, help="One or more filled reviewer_pack CSV files")
    p_sr.add_argument(
        "--edges",
        default=str(repo_root / "site" / "data" / "traceproof_edges.jsonl"),
        help="Reference traceproof_edges.jsonl path (pass empty string '' to skip reference lookup)",
    )
    p_sr.add_argument("--pack-size", type=int, default=DEFAULT_PACK_SIZE, help="Expected pack size denominator (default: 25)")
    p_sr.add_argument("--out-md", default="", help="Optional path to write Markdown scoring report")
    p_sr.add_argument("--out-json", default="", help="Optional path to write full JSON scoring report")
    p_sr.add_argument(
        "--out-gold-candidates",
        default="",
        help="Optional path to export future gold_set_v03 candidate JSON (never overwrites gold_set_v01/v02)",
    )
    p_sr.add_argument("--json", action="store_true", help="Print JSON summary to stdout instead of Markdown")

    args = parser.parse_args()
    if args.cmd == "render-site" and getattr(args, "ui_only", False):
        res = sync_site_ui(Path(args.site_dir))
        print(json.dumps(res, ensure_ascii=False), flush=True)
        return
    if args.cmd == "check-hygiene":
        res = check_repo_hygiene(Path(args.root))
        print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
        if not res["passed"]:
            sys.exit(1)
        return
    if args.cmd == "score-review":
        input_paths = [Path(p) for p in args.input]
        edges_p = Path(args.edges) if str(args.edges or "").strip() else None
        protected = {p.resolve() for p in input_paths}
        if edges_p is not None:
            protected.add(edges_p.resolve())
        try:
            report = score_review_files(
                input_paths,
                edges_path=edges_p,
                expected_pack_size=args.pack_size,
            )
            written = write_review_outputs(
                report,
                out_md=Path(args.out_md) if args.out_md else None,
                out_json=Path(args.out_json) if args.out_json else None,
                out_gold_candidates=Path(args.out_gold_candidates) if args.out_gold_candidates else None,
                protected_paths=protected,
            )
        except (ValueError, FileNotFoundError, PermissionError, OSError, UnicodeDecodeError, csv.Error) as exc:
            sys.exit(f"score-review error: {exc}")
        if hasattr(sys.stdout, "reconfigure"):
            try:
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
        # Emit local anonymous-ID mapping strictly to stderr (never written into MD/JSON/gold artifacts)
        for rid, p in assign_anonymous_reviewer_ids(input_paths):
            print(f"[score-review] {rid} <- {p.name}", file=sys.stderr)
        if args.json:
            out_obj = dict(report)
            if written:
                out_obj["written_files"] = written
            print(json.dumps(out_obj, ensure_ascii=False, indent=2), flush=True)
        else:
            print(format_review_markdown(report), flush=True)
        return
    if args.cmd == "package-release":
        try:
            res = package_release(
                Path(args.root),
                Path(args.out_dir),
                version=args.version,
                repo_url=args.repo_url,
                site_url=args.site_url,
                x_url=args.x_url,
                linkedin_url=args.linkedin_url,
                bluesky_url=args.bluesky_url,
                sponsors_url=args.sponsors_url,
                contact_email=args.contact_email,
                maintainer=args.maintainer,
                run_checks=not args.skip_subtests,
                final=args.final,
            )
        except ValueError as exc:
            sys.exit(f"Invalid release configuration: {exc}")
        print(json.dumps(res, ensure_ascii=False, indent=2), flush=True)
        return
    if args.cmd == "benchmark":
        thresholds = {
            "min_verified_precision_pct": args.min_precision,
            "min_strict_ok_verified_recall_pct": args.min_strict_recall,
            "min_trap_recall_pct": args.min_trap_recall,
            "max_verified_hard_error_rate_pct": args.max_hard_error_rate,
            "max_guarded_hard_error_fpr_pct": args.max_guarded_fpr,
        }
        try:
            report = evaluate_gold_set(Path(args.gold_set), Path(args.vocab), thresholds=thresholds)
        except ValueError as exc:
            sys.exit(f"Invalid benchmark configuration: {exc}")
        if args.out:
            out_p = Path(args.out)
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if args.json:
            slim = {k: v for k, v in report.items() if k != "records"}
            print(json.dumps(slim, ensure_ascii=False, indent=2), flush=True)
        else:
            print(format_benchmark_report(report), flush=True)
        if not report["passed"]:
            sys.exit(1)
        return

    vocab = Vocab(Path(args.vocab))
    conn = init_db(Path(args.db))
    try:
        if args.cmd == "fetch":
            cmd_fetch(args, vocab, conn)
        elif args.cmd == "ingest-dir":
            cmd_ingest_dir(args, vocab, conn)
        elif args.cmd == "extract":
            cmd_extract(args, vocab, conn)
        elif args.cmd == "revalidate":
            cmd_revalidate(args, vocab, conn)
        elif args.cmd == "consensus":
            cmd_consensus(args, conn)
        elif args.cmd == "export-audit":
            n = export_audit_sample(conn, Path(args.out), sample_size=args.size, seed=args.seed)
            print(f"Exported {n} audit items to {args.out}", flush=True)
        elif args.cmd == "recheck-retractions":
            cmd_recheck(conn)
        elif args.cmd == "fetch-denominators":
            cmd_fetch_denominators(args, vocab, conn)
        elif args.cmd == "render-site":
            sc_p = Path(args.audit_scorecard) if args.audit_scorecard else None
            try:
                res = build_site(
                    Path(args.db),
                    Path(args.vocab),
                    Path(args.site_dir),
                    audit_scorecard_path=sc_p,
                    repo_issues_url=args.repo_issues_url,
                    release_label=args.release_label,
                    overwrite_data=args.overwrite_data,
                )
            except RuntimeError as exc:
                sys.exit(str(exc))
            print(json.dumps(res, ensure_ascii=False), flush=True)
    finally:
        conn.close()


