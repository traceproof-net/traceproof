#!/usr/bin/env python3
"""Pipeline safeguards: permanent audit rejections, complete retraction checks, and the release database."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from traceproof import cli, epmc, render, storage  # noqa: E402

QUOTE = "Exposure to PFOA at 5 mg/kg increased liver weight (p < 0.01)."
FACT = {
    "pmcid": "PMC1", "substance_id": "DTXSID8031865", "substance_label": "PFOA", "evidence_tier": "animal",
    "organism_group": "mouse", "particle_size_class": None, "endpoint_category": "hepatotoxicity",
    "direction": "adverse_effect", "is_mixture": False, "para_index": 0, "section_origin": "results",
    "quote": QUOTE, "quote_char_start": 0, "quote_char_end": len(QUOTE), "dose_or_exposure_raw": "5 mg/kg",
    "validation_status": "VALID",
}


class PipelineGuardTestCase(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "t.sqlite"
        conn = storage.init_db(self.db)
        conn.execute("INSERT INTO papers (pmcid, sieve_status, retraction_ok, license_ok, has_correction) VALUES ('PMC1', 'PASS', 1, 1, 0)")
        for model, family in (("a", "fam_a"), ("b", "fam_b")):
            conn.execute(
                "INSERT INTO extractions (pmcid, model_name, model_family, study_scope, validated_facts_json) VALUES ('PMC1', ?, ?, 'toxicity_or_health', ?)",
                (model, family, json.dumps([FACT])),
            )
        conn.commit()
        conn.close()


class TestAuditRejections(PipelineGuardTestCase):
    def _consensus_statuses(self) -> list[str]:
        conn = storage.init_db(self.db)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                cli.cmd_consensus(argparse.Namespace(model_a="a", model_b="b"), conn)
            return [r[0] for r in conn.execute("SELECT status FROM consensus_edges").fetchall()]
        finally:
            conn.close()

    def test_rejection_survives_consensus_rebuild(self) -> None:
        self.assertEqual(self._consensus_statuses(), ["VERIFIED_CONSENSUS"])
        conn = storage.init_db(self.db)
        conn.execute("UPDATE consensus_edges SET status = 'AUDIT_REJECTED'")
        conn.commit()
        conn.close()
        self.assertEqual(self._consensus_statuses(), ["AUDIT_REJECTED"])
        self.assertEqual(self._consensus_statuses(), ["AUDIT_REJECTED"])


class TestRetractionRecheck(PipelineGuardTestCase):
    def _recheck(self, results: list[dict]) -> tuple[str | None, str | None, int]:
        """Run the command against a fake Europe PMC; return (exit message, recorded date, retraction_ok of PMC1)."""
        body = json.dumps({"resultList": {"result": results}} if results else {"hitCount": 0}).encode()
        conn = storage.init_db(self.db)
        message = None
        try:
            with mock.patch.object(epmc.PoliteEPMCClient, "_get", return_value=body), contextlib.redirect_stdout(io.StringIO()):
                try:
                    cli.cmd_recheck(conn)
                except SystemExit as exc:
                    message = str(exc.code)
            ok = conn.execute("SELECT retraction_ok FROM papers WHERE pmcid = 'PMC1'").fetchone()[0]
            return message, storage.get_metadata(conn).get("last_recheck_utc"), ok
        finally:
            conn.close()

    def _add_paper(self, pmcid: str) -> None:
        conn = storage.init_db(self.db)
        conn.execute("INSERT INTO papers (pmcid, sieve_status, retraction_ok, license_ok) VALUES (?, 'PASS', 1, 1)", (pmcid,))
        conn.commit()
        conn.close()

    def test_complete_check_records_date(self) -> None:
        message, date, ok = self._recheck([{"pmcid": "PMC1"}])
        self.assertIsNone(message)
        self.assertIsNotNone(date)
        self.assertEqual(ok, 1)

    def test_empty_response_fails_and_records_no_date(self) -> None:
        message, date, _ = self._recheck([])
        self.assertIn("PMC1", message or "")
        self.assertIsNone(date)

    def test_partial_response_applies_found_retraction_but_fails(self) -> None:
        self._add_paper("PMC2")
        message, date, ok = self._recheck([{"pmcid": "PMC1", "pubTypeList": {"pubType": ["Retracted Publication"]}}])
        self.assertIn("PMC2", message or "")
        self.assertIsNone(date)
        self.assertEqual(ok, 0)

    def test_database_without_papers_fails(self) -> None:
        conn = storage.init_db(self.db)
        conn.execute("DELETE FROM papers")
        conn.commit()
        with self.assertRaises(SystemExit):
            cli.cmd_recheck(conn)
        conn.close()


class TestDefaultDatabase(unittest.TestCase):
    def test_commands_default_to_the_published_database(self) -> None:
        class Opened(Exception):
            pass

        expected = REPO_ROOT / "data" / "traceproof_v2_preview.sqlite"
        for module, opener, argv in (
            (cli, "init_db", ["traceproof", "recheck-retractions"]),
            (render, "build_site", ["render"]),
        ):
            with self.subTest(module=module.__name__), mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(module, opener, side_effect=Opened) as opened:
                with self.assertRaises(Opened):
                    module.main()
                self.assertEqual(Path(opened.call_args.args[0]), expected)


class TestExtractApiKey(unittest.TestCase):
    def test_extract_ignores_openai_api_key_env(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            db = Path(td) / "t.sqlite"
            conn = storage.init_db(db)
            conn.close()
            args = argparse.Namespace(
                api_key="", api_url="http://127.0.0.1:1/v1/chat/completions", model="m", family="f",
                pmcids="", retry_errors=False, max_attempts=1, limit=1, chat_template_kwargs="",
            )
            fake_vocab = mock.MagicMock(version="v1")
            conn = storage.init_db(db)
            try:
                with mock.patch.dict("os.environ", {"OPENAI_API_KEY": "sk-should-not-leak"}, clear=True), \
                        mock.patch.object(cli, "build_static_system_prompt", return_value="sys"), \
                        mock.patch.object(cli, "parse_jats_xml"), \
                        mock.patch.object(cli, "read_xml_bounded"), \
                        mock.patch.object(cli, "build_paper_user_prompt", return_value=("u", False)), \
                        mock.patch.object(cli, "call_local_llm", return_value=({"study_scope": "out_of_scope", "facts": []}, {"elapsed_s": 0, "prompt_tokens": 0, "completion_tokens": 0})) as llm_mock, \
                        contextlib.redirect_stdout(io.StringIO()):
                    conn.execute(
                        "INSERT INTO papers (pmcid, sieve_status, retraction_ok, license_ok, xml_path, meta_json) VALUES ('PMC1', 'PASS', 1, 1, 'x.xml', '{}')"
                    )
                    conn.commit()
                    cli.cmd_extract(args, fake_vocab, conn)
                    self.assertEqual(llm_mock.call_args.kwargs["api_key"], "")

                with mock.patch.dict("os.environ", {"RDPFAS_API_KEY": "rdpfas-key-ok"}, clear=True), \
                        mock.patch.object(cli, "build_static_system_prompt", return_value="sys"), \
                        mock.patch.object(cli, "parse_jats_xml"), \
                        mock.patch.object(cli, "read_xml_bounded"), \
                        mock.patch.object(cli, "build_paper_user_prompt", return_value=("u", False)), \
                        mock.patch.object(cli, "call_local_llm", return_value=({"study_scope": "out_of_scope", "facts": []}, {"elapsed_s": 0, "prompt_tokens": 0, "completion_tokens": 0})) as llm_mock, \
                        contextlib.redirect_stdout(io.StringIO()):
                    conn.execute("DELETE FROM extractions")
                    conn.commit()
                    cli.cmd_extract(args, fake_vocab, conn)
                    self.assertEqual(llm_mock.call_args.kwargs["api_key"], "rdpfas-key-ok")
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
