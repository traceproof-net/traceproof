"""Local SQLite storage, schema migrations, retraction sync, and audit sheet exporter."""

from __future__ import annotations

import json
import random
import sqlite3
from pathlib import Path
from typing import Any

from .parser import ParsedPaper

# Database behind the published site/data (ADR-008). Change it together with the published snapshot.
DEFAULT_DB_NAME = "traceproof_v2_preview.sqlite"

def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS papers (
            pmcid TEXT PRIMARY KEY,
            doi TEXT,
            pmid TEXT,
            pub_year INTEGER,
            journal TEXT,
            title TEXT,
            xml_path TEXT,
            xml_sha256 TEXT,
            article_type TEXT,
            license_api TEXT,
            license_xml_flag TEXT,
            license_ok INTEGER,
            retraction_ok INTEGER,
            has_correction INTEGER,
            is_author_manuscript INTEGER,
            detected_substances_json TEXT,
            sieve_status TEXT,
            meta_json TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS paragraphs (
            pmcid TEXT NOT NULL,
            para_index INTEGER NOT NULL,
            section_origin TEXT NOT NULL,
            sec_path TEXT NOT NULL,
            canonical_sha256 TEXT NOT NULL,
            has_bibr_xref INTEGER NOT NULL,
            bibr_spans_json TEXT NOT NULL,
            text TEXT NOT NULL,
            PRIMARY KEY (pmcid, para_index)
        );
        CREATE TABLE IF NOT EXISTS extractions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pmcid TEXT NOT NULL,
            model_name TEXT NOT NULL,
            model_family TEXT NOT NULL,
            study_scope TEXT,
            was_truncated INTEGER DEFAULT 0,
            elapsed_s REAL,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            raw_json TEXT,
            validated_facts_json TEXT,
            valid_count INTEGER,
            rejected_count INTEGER,
            error_text TEXT,
            attempts INTEGER DEFAULT 1,
            prompt_sha256 TEXT,
            validator_version TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (pmcid, model_name)
        );
        CREATE TABLE IF NOT EXISTS consensus_edges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            edge_id TEXT,
            quote_verbatim_sha256 TEXT,
            pmcid TEXT NOT NULL,
            model_a TEXT NOT NULL,
            model_b TEXT NOT NULL,
            substance_id TEXT NOT NULL,
            substance_label TEXT,
            evidence_tier TEXT,
            organism_group TEXT,
            particle_size_class TEXT,
            endpoint_category TEXT,
            direction TEXT,
            is_mixture INTEGER,
            section_origin TEXT,
            para_index INTEGER,
            quote_iou REAL,
            quote_a TEXT,
            quote_b TEXT,
            dose_a TEXT,
            dose_b TEXT,
            flags_json TEXT,
            status TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS audit_rejections (
            edge_id TEXT PRIMARY KEY,
            rejected_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS pipeline_metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS epmc_denominators (
            substance_id TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            cohort TEXT NOT NULL,
            total_epmc_hits INTEGER NOT NULL,
            oa_cc_hits INTEGER NOT NULL,
            query_total TEXT NOT NULL,
            query_oa TEXT NOT NULL,
            fetched_utc TEXT NOT NULL
        );
        """
    )
    # Lightweight schema migration if opening an older pilot DB
    ext_cols = {r[1] for r in conn.execute("PRAGMA table_info(extractions)").fetchall()}
    if "was_truncated" not in ext_cols:
        conn.execute("ALTER TABLE extractions ADD COLUMN was_truncated INTEGER DEFAULT 0")
    if "attempts" not in ext_cols:
        conn.execute("ALTER TABLE extractions ADD COLUMN attempts INTEGER DEFAULT 1")
    if "prompt_sha256" not in ext_cols:
        conn.execute("ALTER TABLE extractions ADD COLUMN prompt_sha256 TEXT")
    if "validator_version" not in ext_cols:
        conn.execute("ALTER TABLE extractions ADD COLUMN validator_version TEXT")
    ce_cols = {r[1] for r in conn.execute("PRAGMA table_info(consensus_edges)").fetchall()}
    if "edge_id" not in ce_cols:
        conn.execute("ALTER TABLE consensus_edges ADD COLUMN edge_id TEXT")
    if "quote_verbatim_sha256" not in ce_cols:
        conn.execute("ALTER TABLE consensus_edges ADD COLUMN quote_verbatim_sha256 TEXT")
    if "flags_json" not in ce_cols:
        conn.execute("ALTER TABLE consensus_edges ADD COLUMN flags_json TEXT")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ce_edge_id ON consensus_edges(model_a, model_b, edge_id)")
    remember_audit_rejections(conn)
    conn.commit()
    return conn


def remember_audit_rejections(conn: sqlite3.Connection) -> None:
    """Record edges marked AUDIT_REJECTED so the verdict survives rebuilding consensus_edges.

    To withdraw a rejection, delete its row from audit_rejections as well as changing the edge status.
    """
    conn.execute(
        "INSERT OR IGNORE INTO audit_rejections (edge_id) "
        "SELECT edge_id FROM consensus_edges WHERE status = 'AUDIT_REJECTED' AND edge_id IS NOT NULL"
    )


def set_metadata(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        """
        INSERT INTO pipeline_metadata (key, value, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
        """,
        (key, value),
    )


def get_metadata(conn: sqlite3.Connection) -> dict[str, str]:
    rows = conn.execute("SELECT key, value FROM pipeline_metadata").fetchall()
    return {k: v for k, v in rows}


def save_parsed_paper(conn: sqlite3.Connection, paper: ParsedPaper, xml_path: Path | None, meta: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO papers (
            pmcid, doi, pmid, pub_year, journal, title, xml_path, xml_sha256,
            article_type, license_api, license_xml_flag, license_ok, retraction_ok,
            has_correction, is_author_manuscript, detected_substances_json, sieve_status, meta_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            paper.pmcid,
            paper.doi,
            paper.pmid,
            paper.pub_year,
            paper.journal,
            paper.title,
            str(xml_path) if xml_path is not None else None,
            paper.xml_sha256,
            paper.article_type,
            paper.license_api,
            paper.license_xml_flag,
            int(paper.license_ok),
            int(paper.retraction_ok),
            int(paper.has_correction),
            int(paper.is_author_manuscript),
            json.dumps(paper.detected_substances, ensure_ascii=False),
            paper.sieve_status,
            json.dumps(meta, ensure_ascii=False),
        ),
    )
    conn.execute("DELETE FROM paragraphs WHERE pmcid = ?", (paper.pmcid,))
    conn.executemany(
        """
        INSERT INTO paragraphs (
            pmcid, para_index, section_origin, sec_path, canonical_sha256, has_bibr_xref, bibr_spans_json, text
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                paper.pmcid,
                p.para_index,
                p.section_origin,
                p.sec_path,
                p.canonical_sha256,
                int(p.has_bibr_xref),
                json.dumps(p.bibr_sentence_spans),
                p.text,
            )
            for p in paper.paragraphs
        ],
    )
    conn.commit()


def apply_retraction_updates(conn: sqlite3.Connection, flagged: dict[str, dict[str, Any]]) -> None:
    """Propagate late retractions and corrections atomically to papers AND consensus_edges."""
    for pmcid, info in flagged.items():
        if info.get("retracted"):
            conn.execute(
                "UPDATE papers SET retraction_ok = 0, sieve_status = 'REJECT_RETRACTION_OR_TYPE' WHERE pmcid = ?",
                (pmcid,),
            )
            conn.execute("DELETE FROM consensus_edges WHERE pmcid = ?", (pmcid,))
        elif info.get("corrected"):
            conn.execute("UPDATE papers SET has_correction = 1 WHERE pmcid = ?", (pmcid,))
            conn.execute(
                "UPDATE consensus_edges SET status = 'CONSENSUS_AUDIT_ONLY' "
                "WHERE pmcid = ? AND status = 'VERIFIED_CONSENSUS'",
                (pmcid,),
            )
    conn.commit()


def export_audit_sample(conn: sqlite3.Connection, out_path: Path, sample_size: int = 30, seed: int = 42) -> int:
    """Export deterministic template-formatted audit sheet (only clean, non-retracted PASS papers)."""
    rows = conn.execute(
        """
        SELECT ce.pmcid, p.title, p.license_api, p.license_xml_flag, p.has_correction,
               ce.substance_id, ce.substance_label, ce.evidence_tier, ce.organism_group,
               ce.particle_size_class, ce.endpoint_category, ce.direction, ce.is_mixture,
               ce.section_origin, ce.para_index, ce.quote_iou, ce.quote_a, ce.quote_b,
               ce.dose_a, ce.dose_b, ce.status, par.sec_path, par.text
        FROM consensus_edges ce
        JOIN papers p ON p.pmcid = ce.pmcid
        LEFT JOIN paragraphs par ON par.pmcid = ce.pmcid AND par.para_index = ce.para_index
        WHERE p.sieve_status = 'PASS' AND p.retraction_ok = 1 AND p.license_ok = 1
          AND ce.status IN ('VERIFIED_CONSENSUS', 'CONSENSUS_AUDIT_ONLY', 'DISPUTED')
        ORDER BY ce.id
        """
    ).fetchall()
    rng = random.Random(seed)
    sample = rng.sample(rows, min(sample_size, len(rows)))
    lines = [
        "# RD-PFAS — Arkusz audytu próbki (wygenerowany deterministycznie z szablonu Python)",
        "",
        f"- Liczba wybranych rekordów: **{len(sample)}** (z {len(rows)} kandydatów)",
        "- Uwaga: brak etykiety „bezpieczny” — każdy wiersz zawiera wyłącznie cytowany wynik badania.",
        "",
    ]
    for i, r in enumerate(sample, 1):
        (
            pmcid, title, lic_api, lic_xml, has_corr, sid, slabel, tier, org, psc,
            ep, direction, is_mix, sec_orig, pidx, iou, qa, qb, da, db, status, sec_path, ptext
        ) = r
        lines.extend([
            f"## #{i} — `{pmcid}` | `{status}`",
            f"- **Tytuł:** {title}",
            f"- **Licencja:** `{lic_api}` (`{lic_xml}`) | **Korekta (Erratum):** `{bool(has_corr)}`",
            f"- **Substancja:** `{sid}` ({slabel}) | **Mieszanina:** `{bool(is_mix)}` | **Rozmiar:** `{psc}`",
            f"- **Poziom dowodu / organizm:** `{tier}` / `{org}`",
            f"- **Kategoria / kierunek:** `{ep}` → **`{direction}`**",
            f"- **Sekcja / akapit:** `{sec_orig}` (`{sec_path}`, `P{pidx}`) | **IoU cytatów:** `{iou}`",
            f"- **Dawka (A / B):** `{da}` / `{db}`",
            f"- **Cytat A:** > {qa}",
            f"- **Cytat B:** > {qb}",
            f"- **Pełny akapit źródłowy (`P{pidx}`):** {ptext}",
            f"- **Werdykt audytora:** `[ ] POPRAWNY`  `[ ] BŁĘDNY (powód: ...)`",
            "",
        ])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return len(sample)


# ---------------------------------------------------------------------------
