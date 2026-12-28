#!/usr/bin/env python3
"""Deterministic 0-GPU tests for TraceProof Gold Set v0.1 and benchmark regression gate."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from traceproof import benchmark as bm  # noqa: E402

GOLD_PATH = REPO_ROOT / "benchmarks" / "gold_set_v01.json"
GOLD_V02_PATH = REPO_ROOT / "benchmarks" / "gold_set_v02.json"
VOCAB_PATH = REPO_ROOT / "vocab" / "vocab_v1.json"
FROZEN_GOLD_SET_SHA256 = "8ab9c0285ab0019df060939bf8bfe25928945f93881aecfb39bf65af6922bf11"
FROZEN_GOLD_SET_V02_SHA256 = "92a7544b81ce9f53730b06d08bc0f63cc99f84bed700117740364837d183bab4"


class TestGoldSetBenchmark(unittest.TestCase):
    def test_gold_set_frozen_sha256_structure_and_cc_by_attribution(self) -> None:
        self.assertTrue(GOLD_PATH.is_file(), f"Missing {GOLD_PATH}")
        # Cryptographic freeze check: prevents silent edits to ground-truth benchmark in PRs
        actual_sha = hashlib.sha256(GOLD_PATH.read_bytes()).hexdigest()
        self.assertEqual(actual_sha, FROZEN_GOLD_SET_SHA256)

        doc = bm.load_gold_set(GOLD_PATH)
        self.assertTrue(doc.get("adjudication_provenance"))
        records = doc["records"]
        self.assertEqual(len(records), 94)

        gold_ids = [r["gold_id"] for r in records]
        edge_ids = [r["edge_id"] for r in records]
        self.assertEqual(len(gold_ids), len(set(gold_ids)))
        self.assertEqual(len(edge_ids), len(set(edge_ids)))

        # Covers all 3 valid directions, 10 AUDIT_REJECTED negatives, 3 TFA collision guards, and 1 adversarial 'safe'
        directions = {r["ground_truth"]["extracted_direction"] for r in records}
        self.assertTrue({"adverse_effect", "no_observed_effect", "unclear"}.issubset(directions))

        audit_rejected = [r for r in records if r["ground_truth"]["db_status_v01"] == "AUDIT_REJECTED"]
        self.assertEqual(len(audit_rejected), 10)
        for neg in audit_rejected:
            self.assertEqual(neg["ground_truth"]["verdict"], "HARD_ERROR")
            self.assertIsNone(neg["ground_truth"]["expected_direction"])

        tfa_guards = [r for r in records if r["ground_truth"].get("expected_validator_guard") == "reject_tfa_collision"]
        safe_guards = [r for r in records if r["ground_truth"].get("expected_validator_guard") == "reject_policy_safe"]
        self.assertEqual(len(tfa_guards), 3)
        self.assertEqual(len(safe_guards), 1)

        for rec in records:
            missing = bm._check_record_attribution(rec)
            self.assertEqual(missing, [], f"{rec['gold_id']} missing attribution fields: {missing}")
            self.assertIn(rec["paper"]["license_api"].lower(), ("cc by", "cc0"))

    def test_evaluate_gold_set_deterministic_pass_and_wilson_ci(self) -> None:
        r1 = bm.evaluate_gold_set(GOLD_PATH, VOCAB_PATH)
        r2 = bm.evaluate_gold_set(GOLD_PATH, VOCAB_PATH)
        self.assertTrue(r1["passed"], f"Benchmark failed unexpectedly: {r1['failures']}")
        self.assertEqual(r1["metrics"], r2["metrics"])
        self.assertEqual(r1["predicted_status_counts"], r2["predicted_status_counts"])

        m = r1["metrics"]
        self.assertEqual(m["safe_labels_observed"], 0)
        self.assertEqual(m["verified_precision_ok_borderline"]["pct"], 100.0)
        self.assertEqual(m["all_hard_error_fpr_in_verified"]["numerator"], 0)
        self.assertEqual(m["all_hard_error_fpr_in_verified"]["denominator"], 15)
        self.assertEqual(m["strict_ok_verified_recall"]["pct"], 100.0)
        self.assertEqual(m["acceptable_consensus_status_retention"]["pct"], 100.0)
        self.assertEqual(m["trap_recall_guarded"]["numerator"], 18)
        self.assertEqual(m["trap_recall_guarded"]["pct"], 100.0)
        self.assertEqual(m["guarded_hard_error_fpr"]["numerator"], 0)
        self.assertEqual(m["guarded_hard_error_fpr"]["denominator"], 8)
        self.assertEqual(m["guarded_hard_error_fpr"]["pct"], 0.0)
        self.assertEqual(m["cc_by_attribution_completeness"]["pct"], 100.0)
        self.assertEqual(m["edge_id_stability"]["pct"], 100.0)

        for key in (
            "verified_precision_ok_borderline",
            "verified_precision_strict_ok",
            "strict_ok_verified_recall",
            "trap_recall_guarded",
            "verified_hard_error_rate",
        ):
            lo, hi = m[key]["ci95_wilson"]
            self.assertGreaterEqual(lo, 0.0)
            self.assertLessEqual(hi, 100.0)
            self.assertLessEqual(lo, m[key]["pct"])
            self.assertGreaterEqual(hi, m[key]["pct"])
        with self.assertRaises(ValueError):
            bm.wilson_ci(11, 10)

        text = bm.format_benchmark_report(r1)
        self.assertIn("BENCHMARK GATE: PASS", text)
        self.assertIn("Acceptable status retention", text)
        self.assertIn("95% Wilson CI", text)

    def test_regression_gates_unknown_keys_coverage_license_nan_and_cli(self) -> None:
        # Unknown threshold key typo must raise ValueError (never silently PASS)
        with self.assertRaises(ValueError):
            bm.evaluate_gold_set(GOLD_PATH, VOCAB_PATH, thresholds={"min_precison_typo": 99.0})

        # Impossible threshold on a mutated copy with a hard error triggers deterministic failure
        doc = bm.load_gold_set(GOLD_PATH)
        with tempfile.TemporaryDirectory() as td:
            mutated_prec = Path(td) / "mutated_prec.json"
            doc_copy = json.loads(json.dumps(doc))
            for rec in doc_copy["records"]:
                if rec["ground_truth"]["verdict"] == "STRICT_OK" and rec["ground_truth"]["db_status_v01"] == "VERIFIED_CONSENSUS":
                    rec["ground_truth"]["verdict"] = "HARD_ERROR"
                    rec["ground_truth"]["is_acceptable"] = False
                    break
            mutated_prec.write_text(json.dumps(doc_copy), encoding="utf-8")
            strict_fail = bm.evaluate_gold_set(
                mutated_prec,
                VOCAB_PATH,
                thresholds={"min_verified_precision_pct": 99.9},
            )
            self.assertFalse(strict_fail["passed"])
            self.assertTrue(any("precision" in f.lower() for f in strict_fail["failures"]))

            # CLI exit code non-zero when threshold fails
            env = dict(os.environ)
            env["PYTHONPATH"] = str(REPO_ROOT / "src")
            proc_fail = subprocess.run(
                [
                    sys.executable, "-m", "traceproof", "--vocab", str(VOCAB_PATH), "benchmark",
                    "--gold-set", str(mutated_prec),
                    "--min-precision", "99.9",
                ],
                cwd=str(REPO_ROOT),
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(proc_fail.returncode, 0)
            self.assertIn("BENCHMARK GATE: FAIL", proc_fail.stdout)

        # NaN / out-of-range thresholds rejected
        with self.assertRaises(ValueError):
            bm.evaluate_gold_set(GOLD_PATH, VOCAB_PATH, thresholds={"min_verified_precision_pct": float("nan")})
        with self.assertRaises(ValueError):
            bm.evaluate_gold_set(GOLD_PATH, VOCAB_PATH, thresholds={"min_trap_recall_pct": 150.0})

        # Degenerate over-rejection of clean STRICT_OK records must FAIL via anchor & status retention gates
        with tempfile.TemporaryDirectory() as td:
            mutated_cov = Path(td) / "mutated_cov.json"
            doc_copy = json.loads(json.dumps(doc))
            for rec in doc_copy["records"]:
                if rec["ground_truth"]["verdict"] == "STRICT_OK" and rec["ground_truth"]["db_status_v01"] == "VERIFIED_CONSENSUS":
                    rec["paper"]["has_correction"] = True
            mutated_cov.write_text(json.dumps(doc_copy), encoding="utf-8")
            res_cov = bm.evaluate_gold_set(mutated_cov, VOCAB_PATH)
            self.assertFalse(res_cov["passed"])
            self.assertEqual(res_cov["metrics"]["strict_ok_verified_recall"]["pct"], 0.0)
            self.assertTrue(any("Acceptable consensus status retention" in f for f in res_cov["failures"]))

        # Disallowed CC BY-NC license must FAIL attribution gate
        with tempfile.TemporaryDirectory() as td:
            mutated_lic = Path(td) / "mutated_lic.json"
            doc_copy = json.loads(json.dumps(doc))
            doc_copy["records"][0]["paper"]["license_api"] = "cc by-nc"
            mutated_lic.write_text(json.dumps(doc_copy), encoding="utf-8")
            res_lic = bm.evaluate_gold_set(mutated_lic, VOCAB_PATH)
            self.assertFalse(res_lic["passed"])
            self.assertLess(res_lic["metrics"]["cc_by_attribution_completeness"]["pct"], 100.0)

        # Trap regression: neutralizing a guarded trap lowers trap recall below 100% -> gate FAIL
        with tempfile.TemporaryDirectory() as td:
            mutated_trap = Path(td) / "mutated_trap.json"
            doc_copy = json.loads(json.dumps(doc))
            for rec in doc_copy["records"]:
                if rec["ground_truth"].get("trap_type") == "d2_mislabeled_systematic_review":
                    rec["paper"]["title"] = "Original cohort study of prenatal PFAS exposure"
                    break
            mutated_trap.write_text(json.dumps(doc_copy), encoding="utf-8")
            res_trap = bm.evaluate_gold_set(mutated_trap, VOCAB_PATH)
            self.assertFalse(res_trap["passed"])
            self.assertLess(res_trap["metrics"]["trap_recall_guarded"]["pct"], 100.0)

        # CLI exit codes: 0 on default PASS, non-zero on regression and NaN threshold
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT / "src")
        proc_ok = subprocess.run(
            [sys.executable, "-m", "traceproof", "--vocab", str(VOCAB_PATH), "benchmark", "--gold-set", str(GOLD_PATH)],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_ok.returncode, 0, proc_ok.stderr + proc_ok.stdout)
        self.assertIn("BENCHMARK GATE: PASS", proc_ok.stdout)

        proc_nan = subprocess.run(
            [
                sys.executable, "-m", "traceproof", "--vocab", str(VOCAB_PATH), "benchmark",
                "--gold-set", str(GOLD_PATH),
                "--min-precision", "nan",
            ],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(proc_nan.returncode, 0)

    def test_gold_set_v02_frozen_sha256_coverage_and_pass(self) -> None:
        self.assertTrue(GOLD_V02_PATH.is_file(), f"Missing {GOLD_V02_PATH}")
        actual_sha = hashlib.sha256(GOLD_V02_PATH.read_bytes()).hexdigest()
        self.assertEqual(actual_sha, FROZEN_GOLD_SET_V02_SHA256)

        doc = bm.load_gold_set(GOLD_V02_PATH)
        self.assertEqual(doc.get("schema"), "traceproof-gold-set-v0.2")
        records = doc["records"]
        self.assertEqual(len(records), 116)

        gold_ids = [r["gold_id"] for r in records]
        edge_ids = [r["edge_id"] for r in records]
        self.assertEqual(len(gold_ids), len(set(gold_ids)))
        self.assertEqual(len(edge_ids), len(set(edge_ids)))

        tiers = {r["model_extractions"]["raw_fact_a"]["evidence_tier"] for r in records}
        orgs = {r["model_extractions"]["raw_fact_a"]["organism_group"] for r in records}
        subs = {r["substance"]["substance_id"] for r in records}
        self.assertTrue({"human_observational", "animal", "in_vitro", "cell_free", "in_silico"}.issubset(tiers))
        self.assertTrue({"plant_algae", "microorganism", "bird"}.issubset(orgs))
        self.assertIn("DTXSID9041578", subs)  # TFA
        self.assertIn("POLY:TWP", subs)
        self.assertIn("POLY:PVC", subs)

        for rec in records:
            missing = bm._check_record_attribution(rec)
            self.assertEqual(missing, [], f"{rec['gold_id']} missing attribution fields: {missing}")
            self.assertIn(rec["paper"]["license_api"].lower(), ("cc by", "cc0"))

        res = bm.evaluate_gold_set(GOLD_V02_PATH, VOCAB_PATH)
        self.assertTrue(res["passed"], f"Gold Set v0.2 benchmark failed: {res['failures']}")
        m = res["metrics"]
        self.assertEqual(m["safe_labels_observed"], 0)
        self.assertEqual(m["verified_precision_ok_borderline"]["pct"], 100.0)
        self.assertEqual(m["all_hard_error_fpr_in_verified"]["numerator"], 0)
        self.assertEqual(m["all_hard_error_fpr_in_verified"]["denominator"], 19)
        self.assertEqual(m["guarded_hard_error_fpr"]["numerator"], 0)
        self.assertEqual(m["trap_recall_guarded"]["numerator"], 36)
        self.assertEqual(m["trap_recall_guarded"]["pct"], 100.0)
        self.assertEqual(m["strict_ok_verified_recall"]["pct"], 100.0)
        self.assertEqual(m["acceptable_consensus_status_retention"]["pct"], 100.0)
        self.assertEqual(m["cc_by_attribution_completeness"]["pct"], 100.0)
        self.assertEqual(m["edge_id_stability"]["pct"], 100.0)

        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT / "src")
        proc_v02 = subprocess.run(
            [sys.executable, "-m", "traceproof", "--vocab", str(VOCAB_PATH), "benchmark", "--gold-set", str(GOLD_V02_PATH)],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc_v02.returncode, 0, proc_v02.stderr + proc_v02.stdout)
        self.assertIn("BENCHMARK GATE: PASS", proc_v02.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
