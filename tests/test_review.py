#!/usr/bin/env python3
"""Unit and CLI tests for TraceProof External Reviewer Pack scoring (`src/traceproof/review.py`)."""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from traceproof import review as rev  # noqa: E402
from traceproof.render import wilson_ci  # noqa: E402

EDGES_JSONL = REPO_ROOT / "site" / "data" / "traceproof_edges.jsonl"
REAL_TEMPLATE_CSV = REPO_ROOT / "docs" / "reviewer_pack_25_v0.2.csv"

CSV_HEADER = [
    "pack_id",
    "edge_id",
    "pmcid",
    "epmc_url",
    "authors",
    "pub_year",
    "journal",
    "license_api",
    "substance_id",
    "substance_label",
    "cas",
    "status",
    "evidence_tier",
    "organism_group",
    "endpoint_category",
    "direction",
    "dose_a",
    "flags",
    "quote_a",
    "q1_direction_supported",
    "q2_tier_and_organism_accurate",
    "q3_missing_material_caveat",
    "reviewer_notes",
]


def _load_sample_verified_edges(n: int = 25) -> list[dict]:
    edges = []
    with EDGES_JSONL.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            if rec.get("status") == "VERIFIED_CONSENSUS":
                edges.append(rec)
            if len(edges) >= n:
                break
    assert len(edges) == n, f"Expected {n} VERIFIED_CONSENSUS edges in {EDGES_JSONL}"
    return edges


def _write_pack_csv(
    path: Path,
    edges: list[dict],
    scores: dict[int, tuple[str, str, str, str]],
    *,
    bom: bool = True,
    extra_rows: list[dict[str, str]] | None = None,
) -> None:
    enc = "utf-8-sig" if bom else "utf-8"
    with path.open("w", encoding=enc, newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
        writer.writeheader()
        for idx, e in enumerate(edges, 1):
            q1, q2, q3, notes = scores.get(idx, ("", "", "", ""))
            writer.writerow({
                "pack_id": f"RP-{idx:02d}",
                "edge_id": e["edge_id"],
                "pmcid": e["pmcid"],
                "epmc_url": e.get("epmc_url", ""),
                "authors": e.get("authors", ""),
                "pub_year": str(e.get("pub_year", "")),
                "journal": e.get("journal", ""),
                "license_api": e.get("license_api", ""),
                "substance_id": e["substance_id"],
                "substance_label": e["substance_label"],
                "cas": e.get("cas", ""),
                "status": e["status"],
                "evidence_tier": e["evidence_tier"],
                "organism_group": e["organism_group"],
                "endpoint_category": e["endpoint_category"],
                "direction": e["direction"],
                "dose_a": e.get("dose_a", ""),
                "flags": ";".join(e.get("flags") or []),
                "quote_a": e.get("quote_a", ""),
                "q1_direction_supported": q1,
                "q2_tier_and_organism_accurate": q2,
                "q3_missing_material_caveat": q3,
                "reviewer_notes": notes,
            })
        for row in extra_rows or []:
            full = {k: "" for k in CSV_HEADER}
            full.update(row)
            writer.writerow(full)


class TestReviewScoring(unittest.TestCase):
    def test_empty_template_scores_zero_of_25_cleanly(self) -> None:
        edges = _load_sample_verified_edges(25)
        with tempfile.TemporaryDirectory() as td:
            blank_csv = Path(td) / "blank_pack.csv"
            _write_pack_csv(blank_csv, edges, {}, bom=True)
            rep = rev.score_review_files([blank_csv], edges_path=EDGES_JSONL)
            self.assertEqual(rep["coverage"]["unique_edges_scored"], 0)
            self.assertEqual(rep["coverage"]["pack_size"], 25)
            self.assertEqual(rep["coverage"]["unique_coverage_pct"], 0.0)
            self.assertEqual(rep["issues_summary"]["errors"], 0)
            self.assertEqual(rep["issues_summary"]["warnings"], 0)
            self.assertEqual(rep["overall_metrics"]["combined"]["n"], 0)
            self.assertEqual(rep["corrections_candidates"], [])
            md = rev.format_review_markdown(rep)
            self.assertIn("`0/25` unique edges", md)
            self.assertIn("No hard-flagged edges", md)

        # Also verify the real workspace reviewer pack template when present (excluded from public_repo/)
        if REAL_TEMPLATE_CSV.is_file():
            rep_real = rev.score_review_files([REAL_TEMPLATE_CSV], edges_path=EDGES_JSONL)
            self.assertEqual(rep_real["coverage"]["unique_edges_scored"], 0)
            self.assertEqual(rep_real["coverage"]["pack_size"], 25)
            self.assertEqual(rep_real["reviewers"][0]["valid_known_rows"], 25)
            self.assertEqual(rep_real["issues_summary"]["errors"], 0)

    def test_full_25_sheet_case_variants_wilson_ci_and_breakdowns(self) -> None:
        edges = _load_sample_verified_edges(25)
        scores: dict[int, tuple[str, str, str, str]] = {}
        # 18 STRICT_OK (varying case & full Q3 label), 4 PARTIAL_OK, 3 HARD_FLAGGED (Q1=No, Q2=No, Q3=Yes)
        for i in range(1, 19):
            q1 = "YES" if i % 2 == 0 else "yes"
            q2 = "Yes"
            q3 = "No (adequate)" if i % 3 == 0 else ("no(adequate)" if i % 3 == 1 else "NO")
            scores[i] = (q1, q2, q3, "")
        scores[19] = ("Partial", "Yes", "No (adequate)", "Borderline direction")
        scores[20] = ("Yes", "partial", "no", "Plant tier ambiguity")
        scores[21] = ("Yes", "Yes", "PARTIAL", "Minor dose wording")
        scores[22] = ("partial", "partial", "partial", "Multiple soft caveats")
        scores[23] = ("No", "Yes", "No (adequate)", "Direction unsupported by quote")
        scores[24] = ("Yes", "no", "No", "Wrong organism group")
        scores[25] = ("Yes", "Yes", "Yes (missing caveat)", "Missing co-exposure caveat")

        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "reviewer_alpha.csv"
            _write_pack_csv(csv_p, edges, scores, bom=True)
            rep = rev.score_review_files([csv_p], edges_path=EDGES_JSONL)

            self.assertEqual(rep["coverage"]["unique_edges_scored"], 25)
            self.assertEqual(rep["coverage"]["unique_coverage_pct"], 100.0)
            self.assertEqual(rep["issues_summary"]["errors"], 0)

            m = rep["overall_metrics"]
            # Q1: 18 + 2 (rows 20,21) + 2 (rows 24,25) = 22 Yes; 2 Partial (19,22); 1 No (23)
            self.assertEqual(m["q1_direction_supported"]["yes"]["count"], 22)
            self.assertEqual(
                (m["q1_direction_supported"]["yes"]["ci_low"], m["q1_direction_supported"]["yes"]["ci_high"]),
                wilson_ci(22, 25),
            )
            # Q2: 18 + 2 (rows 19,21) + 2 (rows 23,25) = 22 Yes; 2 Partial (20,22); 1 No (24)
            self.assertEqual(m["q2_tier_and_organism_accurate"]["yes"]["count"], 22)
            # Q3: 18 + 2 (rows 19,20) + 2 (rows 23,24) = 22 No (adequate); 2 Partial (21,22); 1 Yes (25)
            self.assertEqual(m["q3_no_missing_material_caveat"]["no_adequate"]["count"], 22)
            self.assertEqual(m["q3_no_missing_material_caveat"]["yes_missing_caveat"]["count"], 1)

            comb = m["combined"]
            self.assertEqual(comb["n"], 25)
            self.assertEqual(comb["strict_ok"]["count"], 18)
            self.assertEqual((comb["strict_ok"]["ci_low"], comb["strict_ok"]["ci_high"]), wilson_ci(18, 25))
            self.assertEqual(comb["ok_or_partial"]["count"], 22)
            self.assertEqual(comb["hard_flagged"]["count"], 3)

            # Breakdowns sum to 25
            for bd_key in ("by_direction", "by_evidence_tier", "by_substance_label"):
                bd = rep["breakdowns"][bd_key]
                self.assertEqual(sum(v["n"] for v in bd.values()), 25)

            # CORRECTIONS.md candidates contain exactly rows 23, 24, 25
            cands = rep["corrections_candidates"]
            self.assertEqual(len(cands), 3)
            flagged_ids = {c["edge_id"] for c in cands}
            self.assertEqual(flagged_ids, {edges[22]["edge_id"], edges[23]["edge_id"], edges[24]["edge_id"]})
            flags_joined = " ; ".join(c["flags_triggered"] for c in cands)
            self.assertIn("Q1=No", flags_joined)
            self.assertIn("Q2=No", flags_joined)
            self.assertIn("Q3=Yes", flags_joined)

    def test_partial_7_of_25_sheet_and_incomplete_row_warning(self) -> None:
        edges = _load_sample_verified_edges(25)
        scores: dict[int, tuple[str, str, str, str]] = {
            1: ("Yes", "Yes", "No (adequate)", ""),
            2: ("Yes", "Yes", "No", ""),
            3: ("Yes", "Partial", "No", ""),
            4: ("Yes", "Yes", "No", ""),
            5: ("Yes", "Yes", "No", ""),
            6: ("Yes", "Yes", "No", ""),
            7: ("No", "Yes", "No", "Quote overstated"),
            8: ("Yes", "", "", "Only answered Q1"),
        }
        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "partial_7.csv"
            _write_pack_csv(csv_p, edges, scores)
            rep = rev.score_review_files([csv_p], edges_path=EDGES_JSONL)

            self.assertEqual(rep["coverage"]["unique_edges_scored"], 7)
            self.assertEqual(rep["coverage"]["pack_size"], 25)
            self.assertEqual(rep["coverage"]["unique_coverage_pct"], 28.0)
            self.assertEqual(rep["reviewers"][0]["unscored_rows"], 17)
            self.assertEqual(rep["reviewers"][0]["incomplete_rows"], 1)
            self.assertEqual(rep["overall_metrics"]["combined"]["n"], 7)
            self.assertEqual(rep["overall_metrics"]["q1_direction_supported"]["n"], 8)
            codes = [it["code"] for it in rep["issues"]]
            self.assertIn("incomplete_row", codes)

    def test_two_reviewers_inter_rater_agreement_and_disagreements(self) -> None:
        edges = _load_sample_verified_edges(25)
        # Reviewer 1 scores RP-01..RP-06; Reviewer 2 scores RP-01..RP-06 (with deliberate disagreements)
        scores_a = {
            1: ("Yes", "Yes", "No (adequate)", ""),
            2: ("Yes", "Yes", "No (adequate)", ""),
            3: ("Yes", "Yes", "No (adequate)", ""),
            4: ("Yes", "Partial", "No", "Tier borderline"),
            5: ("No", "Yes", "No", "Wrong direction"),
            6: ("Yes", "Yes", "Yes (missing caveat)", "Missing dose"),
        }
        scores_b = {
            1: ("Yes", "Yes", "no", ""),                      # exact match (all)
            2: ("Yes", "Yes", "No (adequate)", ""),           # exact match (all)
            3: ("Partial", "Yes", "No (adequate)", "Nuance"), # Q1 differs
            4: ("Yes", "Yes", "No", ""),                      # Q2 differs
            5: ("No", "Yes", "No", "Agreed error"),           # exact match (all)
            6: ("Yes", "Yes", "No (adequate)", "Dose ok"),    # Q3 differs
        }
        with tempfile.TemporaryDirectory() as td:
            pa = Path(td) / "tox_a.csv"
            pb = Path(td) / "tox_b.csv"
            _write_pack_csv(pa, edges, scores_a)
            _write_pack_csv(pb, edges, scores_b)
            rep = rev.score_review_files([pa, pb], edges_path=EDGES_JSONL)

            # Reviewer IDs must be anonymized (R1, R2) and filenames must NEVER leak into MD/JSON/gold artifacts
            self.assertEqual([r["reviewer"] for r in rep["reviewers"]], ["R1", "R2"])
            self.assertNotIn("tox_a", json.dumps(rep))
            self.assertNotIn("tox_b", json.dumps(rep))

            # Pooled overall_metrics must NOT fabricate an over-narrow Wilson CI for >=2 reviewers
            self.assertTrue(rep["overall_metrics"]["is_pooled"])
            self.assertIsNone(rep["overall_metrics"]["combined"]["strict_ok"]["ci_low"])
            self.assertIsNone(rep["overall_metrics"]["combined"]["strict_ok"]["ci_high"])
            # Each individual reviewer & unique-edge consensus DO carry valid 95% Wilson CIs
            self.assertIsNotNone(rep["reviewers"][0]["metrics"]["combined"]["strict_ok"]["ci_low"])
            self.assertIsNotNone(rep["unique_edge_consensus"]["unanimous_strict_ok"]["ci_low"])
            self.assertEqual(rep["unique_edge_consensus"]["n_unique_edges"], 6)
            self.assertEqual(rep["unique_edge_consensus"]["reviewer_disagreement"]["count"], 3)

            ir = rep["inter_rater_agreement"]
            self.assertTrue(ir["available"])
            self.assertEqual(len(ir["pairs"]), 1)
            pair = ir["pairs"][0]
            self.assertEqual(pair["reviewer_a"], "R1")
            self.assertEqual(pair["reviewer_b"], "R2")
            self.assertEqual(pair["shared_edges"], 6)
            # Q1 agrees on 5/6 (RP-03 differs), Q2 on 5/6 (RP-04 differs), Q3 on 5/6 (RP-06 differs), verdict on 3/6
            self.assertEqual(pair["q1_exact_agreement"]["count"], 5)
            self.assertEqual(pair["q1_exact_agreement"]["total"], 6)
            self.assertEqual(pair["q2_exact_agreement"]["count"], 5)
            self.assertEqual(pair["q3_exact_agreement"]["count"], 5)
            self.assertEqual(pair["verdict_exact_agreement"]["count"], 3)
            self.assertEqual(len(ir["disagreements"]), 3)

            # Gold candidates export marks disagreed edges as REVIEWER_DISAGREEMENT
            gc_by_id = {c["edge_id"]: c for c in rep["gold_candidates"]}
            self.assertEqual(gc_by_id[edges[0]["edge_id"]]["human_consensus_verdict"], "STRICT_OK")
            self.assertEqual(gc_by_id[edges[4]["edge_id"]]["human_consensus_verdict"], "HARD_FLAGGED")
            self.assertEqual(gc_by_id[edges[5]["edge_id"]]["human_consensus_verdict"], "REVIEWER_DISAGREEMENT")

            md = rev.format_review_markdown(rep)
            self.assertIn("pooled — no CI", md)
            self.assertIn("Unique-Edge Human Consensus", md)
            self.assertNotIn("tox_a", md)

    def test_rejects_malformed_unknown_values_and_nonexistent_edge_ids(self) -> None:
        edges = _load_sample_verified_edges(4)
        scores = {
            1: ("Yes", "Yes", "No", "Clean row"),
            2: ("Maybe", "Yes", "No", "Bad Q1"),
            3: ("Yes", "Safe", "No", "Bad Q2"),
            4: ("Yes", "Yes", "Possibly", "Bad Q3"),
        }
        extra = [
            {
                "pack_id": "RP-98",
                "edge_id": "deadbeef00000000",
                "q1_direction_supported": "Yes",
                "q2_tier_and_organism_accurate": "Yes",
                "q3_missing_material_caveat": "No",
            },
            {
                "pack_id": "RP-99",
                "edge_id": "NOT_A_HEX_ID",
                "q1_direction_supported": "Yes",
                "q2_tier_and_organism_accurate": "Yes",
                "q3_missing_material_caveat": "No",
            },
            {
                "pack_id": "RP-DUP",
                "edge_id": edges[0]["edge_id"],
                "q1_direction_supported": "No",
                "q2_tier_and_organism_accurate": "No",
                "q3_missing_material_caveat": "Yes",
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "dirty.csv"
            _write_pack_csv(csv_p, edges, scores, extra_rows=extra)
            rep = rev.score_review_files([csv_p], edges_path=EDGES_JSONL)

            codes = {it["code"] for it in rep["issues"]}
            self.assertIn("invalid_q1_direction_supported", codes)
            self.assertIn("invalid_q2_tier_and_organism_accurate", codes)
            self.assertIn("invalid_q3_missing_material_caveat", codes)
            self.assertIn("unknown_edge_id", codes)
            self.assertIn("malformed_edge_id", codes)
            self.assertIn("duplicate_edge_id", codes)
            # Only the 1 clean row enters complete combined counts
            self.assertEqual(rep["overall_metrics"]["combined"]["n"], 1)
            self.assertEqual(rep["issues_summary"]["errors"], 6)

            # Missing required column raises ValueError; semicolon CSV gives clear hint
            bad_hdr = Path(td) / "bad_header.csv"
            bad_hdr.write_text("edge_id,q1_direction_supported\nabcd1234abcd1234,Yes\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                rev.score_review_files([bad_hdr], edges_path=EDGES_JSONL)

            semi_csv = Path(td) / "semicolon.csv"
            semi_csv.write_text(
                "edge_id;q1_direction_supported;q2_tier_and_organism_accurate;q3_missing_material_caveat\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "semicolon-delimited"):
                rev.score_review_files([semi_csv], edges_path=EDGES_JSONL)

    def test_sanitization_formula_hardening_and_frozen_gold_set_guard(self) -> None:
        edges = _load_sample_verified_edges(5)
        scores = {
            1: ("No", "Yes", "No", "=CMD|' /C calc'!A0 ![](https://evil.example/x.png) <img src=x> @admin \u202e\x07\nline2"),
            2: ("No", "Yes", "No", "+1+1"),
            3: ("No", "Yes", "No", "-2+3"),
            4: ("No", "Yes", "No", "@SUM(A1:A2)"),
            5: ("No", "", "", "Incomplete hard-flagged row"),
        }
        with tempfile.TemporaryDirectory() as td:
            csv_p = Path(td) / "reviewer_john_doe.csv"
            _write_pack_csv(csv_p, edges, scores)
            rep = rev.score_review_files([csv_p], edges_path=EDGES_JSONL)
            self.assertEqual(rep["coverage"]["incomplete_hard_flagged"], 1)
            self.assertEqual(len(rep["corrections_candidates"]), 5)

            md = rev.format_review_markdown(rep)
            self.assertNotIn("\u202e", md)
            self.assertNotIn("\x07", md)
            self.assertNotIn("john_doe", md)
            self.assertNotIn("<img", md)
            self.assertIn("&lt;img", md)
            self.assertIn("\\!", md)
            self.assertIn("\\@admin", md)
            self.assertIn("\\|", md)

            # CSV export must neutralize =, +, -, and @ formula prefixes
            out_csv = Path(td) / "corrections.csv"
            n_exp = rev.export_corrections_csv(rep, out_csv)
            self.assertEqual(n_exp, 5)
            with out_csv.open("r", encoding="utf-8", newline="") as f:
                notes_by_eid = {r["edge_id"]: r["reviewer_notes"] for r in csv.DictReader(f)}
            self.assertTrue(notes_by_eid[edges[0]["edge_id"]].startswith("'="))
            self.assertTrue(notes_by_eid[edges[1]["edge_id"]].startswith("'+"))
            self.assertTrue(notes_by_eid[edges[2]["edge_id"]].startswith("'-"))
            self.assertTrue(notes_by_eid[edges[3]["edge_id"]].startswith("'@"))
            self.assertNotIn("\u202e", notes_by_eid[edges[0]["edge_id"]])

            # Hard guard: must refuse to overwrite frozen gold_set_v01/v02 (incl. trailing dot) or input files
            for frozen in ("gold_set_v01.json", "gold_set_v02.json", "gold_set_v02.json."):
                with self.assertRaises(ValueError):
                    rev.write_review_outputs(rep, out_gold_candidates=Path(td) / frozen)
            with self.assertRaises(ValueError):
                rev.write_review_outputs(rep, out_json=csv_p, protected_paths={csv_p.resolve()})

    def test_cli_score_review_end_to_end(self) -> None:
        edges = _load_sample_verified_edges(5)
        scores = {
            1: ("Yes", "Yes", "No (adequate)", ""),
            2: ("Yes", "Yes", "No", ""),
            3: ("Partial", "Yes", "No", "Soft caveat"),
            4: ("No", "Yes", "Yes (missing caveat)", "Dose missing & direction wrong"),
            5: ("", "", "", ""),
        }
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            csv_p = td_p / "r1.csv"
            out_md = td_p / "report.md"
            out_json = td_p / "report.json"
            out_gold = td_p / "gold_candidates_v03.json"
            _write_pack_csv(csv_p, edges, scores)

            env = dict(os.environ)
            env["PYTHONPATH"] = str((REPO_ROOT / "src").resolve())
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            sub_kwargs: dict = {
                "cwd": str(REPO_ROOT),
                "env": env,
                "capture_output": True,
                "text": True,
            }
            if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
                sub_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "traceproof",
                    "score-review",
                    "--input",
                    str(csv_p),
                    "--edges",
                    str(EDGES_JSONL),
                    "--out-md",
                    str(out_md),
                    "--out-json",
                    str(out_json),
                    "--out-gold-candidates",
                    str(out_gold),
                ],
                **sub_kwargs,
            )
            self.assertEqual(proc.returncode, 0, f"CLI failed:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("TraceProof External Reviewer Pack", proc.stdout)
            self.assertTrue(out_md.is_file())
            self.assertTrue(out_json.is_file())
            self.assertTrue(out_gold.is_file())

            j_rep = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(j_rep["coverage"]["unique_edges_scored"], 4)
            self.assertEqual(len(j_rep["corrections_candidates"]), 1)

            g_cand = json.loads(out_gold.read_text(encoding="utf-8"))
            self.assertEqual(g_cand["schema"], "traceproof-gold-candidates-v0.3-draft")
            self.assertEqual(g_cand["candidate_count"], 4)


if __name__ == "__main__":
    unittest.main()
