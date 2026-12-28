#!/usr/bin/env python3
"""Unit & AppSec tests for TraceProof static Atlas generator (`render.py` / `src/traceproof/web/`)."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import traceproof as pl  # noqa: E402
from traceproof import render as rr  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
VOCAB_PATH = REPO_ROOT / "vocab" / "vocab_v1.json"
INTERNAL_CODE_RE = re.compile(r"(?<!\w)(?:M3|M4|M5|G4|Stage\s+0|Stage\s+1a|Stage\s+2a\+|Gate\s+#2A)(?!\w)")
FROZEN_SITE_DATA_SHA256_LF = {
    "atlas.json": "1581c335d23110e2e1beaee36256b037b4166e622b5bb4ea9af5aaebd0a84197",
    "metadata.json": "21fa76246b23e84057eac949ca308f1b15faa79bca200612001cc3ba6e324167",
    "traceproof_edges.jsonl": "95cc2dac09b0c667634beb3668406c5d60c381a6e498a44ccdfeb411268b0c9d",
    "traceproof_edges.csv": "5eee0733164b5c1c8705e4ff46b950bd4a0bee3f6b90c235551dac5788d298e4",
    "traceproof_rollup.csv": "33e5b6870dcb09b32e4d557f4ba473226f7814622c819dc9fb9cc5a98883a86e",
}


class TestTraceProofSiteGenerator(unittest.TestCase):
    def test_url_sanitizers_challenge_url_wilson_and_csv_formula_guard(self) -> None:
        self.assertEqual(rr.safe_epmc_url("PMC123456"), "https://europepmc.org/article/PMC/PMC123456")
        self.assertEqual(rr.safe_epmc_url("PMC123456\n"), "")
        self.assertEqual(rr.safe_epmc_url("javascript:alert(1)"), "")
        self.assertEqual(rr.safe_epmc_url("PMC123/../../evil"), "")

        self.assertEqual(rr.safe_doi_url("10.1000/xyz.2026"), "https://doi.org/10.1000/xyz.2026")
        self.assertEqual(rr.safe_doi_url("javascript:alert(1)"), "")
        self.assertEqual(rr.safe_doi_url("10.1000/../../evil"), "")
        self.assertEqual(rr.safe_doi_url('10.1000/" onclick="alert(1)'), "")
        self.assertEqual(rr.safe_doi_url("https://evil.example/x"), "")

        chall = rr.safe_challenge_url("https://github.com/org/repo/issues/new", "0123456789abcdef", "PMC123456", "DTXSID70880215")
        self.assertTrue(chall.startswith("https://github.com/org/repo/issues/new?"))
        self.assertIn("edge_id=0123456789abcdef", chall)
        self.assertIn("pmcid=PMC123456", chall)
        self.assertEqual(rr.safe_challenge_url("javascript:alert(1)", "abc", "PMC1", "DTXSID1"), "")

        for dangerous in (
            "=CMD|' /C calc'!A0",
            "   =SUM(A1:A5)",
            "\t+2.5 mg/L",
            "  -20% decrease",
            ' @HYPERLINK("http://evil")',
            "\r=1+1",
        ):
            self.assertTrue(rr.csv_safe_value(dangerous).startswith("'"), f"Failed to neutralize {dangerous!r}")
        self.assertEqual(rr.csv_safe_value("Normal quote text"), "Normal quote text")
        self.assertNotIn("\u202e", rr.csv_safe_value("Text\u202e clean"))

        lo, hi = rr.wilson_ci(23, 26)
        self.assertGreater(lo, 69.0)
        self.assertLess(lo, 73.0)
        self.assertGreater(hi, 95.0)
        self.assertLess(hi, 98.0)

    def _create_sample_db(self, db_path: Path) -> None:
        conn = pl.init_db(db_path)
        pl.set_metadata(conn, "validator_version", pl.VALIDATOR_VERSION)
        pl.set_metadata(conn, "vocab_version", "1.0.0")
        pl.set_metadata(conn, "prompt_sha256", "a" * 64)
        pl.set_metadata(conn, "last_recheck_utc", "2026-12-24T12:00:00Z")
        conn.execute(
            """
            INSERT INTO epmc_denominators (substance_id, label, cohort, total_epmc_hits, oa_cc_hits, query_total, query_oa, fetched_utc)
            VALUES ('DTXSID70880215', 'HFPO-DA', 'pfas_replacement', 420, 95, 'q1', 'q2', '2026-12-24T12:00:00Z')
            """
        )
        conn.execute(
            """
            INSERT INTO papers (
                pmcid, doi, pmid, pub_year, journal, title, license_api, license_xml_flag,
                license_ok, retraction_ok, has_correction, is_author_manuscript,
                detected_substances_json, sieve_status, meta_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1, 0, 0, ?, 'PASS', ?)
            """,
            (
                "PMC111222", "10.1234/test.1", "111", 2026, "Env Tox",
                '  =HYPERLINK("http://evil") Study </script><script>alert(1)</script> on HFPO-DA vs PFOS',
                "cc by", "verified_cc_by",
                json.dumps(["DTXSID70880215"]),
                json.dumps({"authorString": "Smith J, Doe A, Lee K, Park M."}),
            ),
        )
        conn.execute(
            """
            INSERT INTO paragraphs (pmcid, para_index, section_origin, sec_path, canonical_sha256, has_bibr_xref, bibr_spans_json, text)
            VALUES ('PMC111222', 1, 'results', 'Results/Tox', 'abc123def456', 0, '[]', 'HFPO-DA and PFOS text.')
            """
        )
        q1 = "  -20% ALT change </script><img src=x onerror=alert(1)>"
        q2 = "Low dose HFPO-DA did not alter ALT in zebrafish liver."
        q3 = "PFOS increased ALT at 1 mg/L in zebrafish liver."
        rows = [
            (
                pl.compute_edge_id("PMC111222", "DTXSID70880215", "animal", "fish", None, "hepatotoxicity", False, 1, q1, direction="adverse_effect"),
                pl.sha256_text(pl.normalize_text(q1)),
                "PMC111222", "qwen4-35b-rd", "medgemma2-26b-rd", "DTXSID70880215", "HFPO-DA",
                "animal", "fish", None, "hepatotoxicity", "adverse_effect", 0, "results", 1, 1.0,
                q1, q1, " +10 mg/L", " +10 mg/L", "[]", "VERIFIED_CONSENSUS",
            ),
            (
                pl.compute_edge_id("PMC111222", "DTXSID70880215", "animal", "fish", None, "hepatotoxicity", False, 1, q2, direction="no_observed_effect"),
                pl.sha256_text(pl.normalize_text(q2)),
                "PMC111222", "qwen4-35b-rd", "medgemma2-26b-rd", "DTXSID70880215", "HFPO-DA",
                "animal", "fish", None, "hepatotoxicity", "no_observed_effect", 0, "results", 1, 1.0,
                q2, q2, "0.1 mg/L", "0.1 mg/L", "[]", "VERIFIED_CONSENSUS",
            ),
            (
                pl.compute_edge_id("PMC111222", "DTXSID3031864", "animal", "fish", None, "hepatotoxicity", False, 1, q3, direction="adverse_effect"),
                pl.sha256_text(pl.normalize_text(q3)),
                "PMC111222", "qwen4-35b-rd", "medgemma2-26b-rd", "DTXSID3031864", "PFOS",
                "animal", "fish", None, "hepatotoxicity", "adverse_effect", 0, "results", 1, 1.0,
                q3, q3, "1 mg/L", "1 mg/L", '["multiplicity_caveat"]', "CONSENSUS_AUDIT_ONLY",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO consensus_edges (
                edge_id, quote_verbatim_sha256, pmcid, model_a, model_b, substance_id, substance_label,
                evidence_tier, organism_group, particle_size_class, endpoint_category, direction,
                is_mixture, section_origin, para_index, quote_iou, quote_a, quote_b,
                dose_a, dose_b, flags_json, status
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            rows,
        )
        conn.commit()
        conn.close()

    def test_sync_site_ui_never_modifies_data_and_repo_site_is_in_sync(self) -> None:
        self.assertEqual(rr.check_site_ui_sync(REPO_ROOT / "site"), [])

        # Verify frozen v0.2 site/data/* SHA-256 (LF-normalized; normalizes repo URL back to baseline for exported public_repo)
        baseline_repo_url = "https://github.com/traceproof-open/traceproof"
        meta_obj = json.loads((REPO_ROOT / "site" / "data" / "metadata.json").read_text(encoding="utf-8"))
        issues_url = str(meta_obj.get("repo_issues_url") or "")
        actual_repo_url = issues_url[: -len("/issues/new")] if issues_url.endswith("/issues/new") else ""
        for fname, expected_sha in FROZEN_SITE_DATA_SHA256_LF.items():
            raw_bytes = (REPO_ROOT / "site" / "data" / fname).read_bytes().replace(b"\r\n", b"\n")
            if actual_repo_url and actual_repo_url != baseline_repo_url:
                raw_bytes = raw_bytes.replace(actual_repo_url.encode("utf-8"), baseline_repo_url.encode("utf-8"))
            self.assertEqual(
                hashlib.sha256(raw_bytes).hexdigest(),
                expected_sha,
                f"Frozen site/data/{fname} changed unexpectedly!",
            )

        with tempfile.TemporaryDirectory() as td:
            site_dir = Path(td) / "site"
            data_dir = site_dir / "data"
            data_dir.mkdir(parents=True)
            sentinel = b'{"frozen": true}\n'
            sentinel_path = data_dir / "atlas.json"
            sentinel_path.write_bytes(sentinel)

            res = rr.sync_site_ui(site_dir)
            self.assertFalse(res["data_touched"])
            self.assertEqual(res["ui_files_synced"], len(rr.SITE_UI_FILES))
            self.assertEqual(sentinel_path.read_bytes(), sentinel)
            self.assertFalse((site_dir / "README.md").exists(), "web/README.md must never be copied into site/")
            self.assertEqual(rr.check_site_ui_sync(site_dir), [])

            # build_site with overwrite_data=False must refuse to clobber existing frozen data
            db_path = Path(td) / "sample.sqlite"
            self._create_sample_db(db_path)
            with self.assertRaises(RuntimeError):
                rr.build_site(db_path, VOCAB_PATH, site_dir, overwrite_data=False)
            self.assertEqual(sentinel_path.read_bytes(), sentinel)

    def test_build_site_appsec_csp_no_inline_no_external_assets_and_exports(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            db = tdir / "traceproof.sqlite"
            self._create_sample_db(db)

            site1 = tdir / "site1"
            site2 = tdir / "site2"
            rr.build_site(db, VOCAB_PATH, site1)
            rr.build_site(db, VOCAB_PATH, site2)

            for rel in rr.SITE_UI_FILES + (
                "data/atlas.json", "data/metadata.json",
                "data/traceproof_edges.jsonl", "data/traceproof_edges.csv", "data/traceproof_rollup.csv",
            ):
                self.assertTrue((site1 / rel).is_file(), f"Missing {rel}")

            index_html = (site1 / "index.html").read_text(encoding="utf-8")
            atlas_css = (site1 / "atlas.css").read_text(encoding="utf-8")
            i18n_js = (site1 / "i18n.js").read_text(encoding="utf-8")
            atlas_js = (site1 / "atlas.js").read_text(encoding="utf-8")
            headers_txt = (site1 / "_headers").read_text(encoding="utf-8")

            for name, txt in (
                ("index.html", index_html),
                ("atlas.css", atlas_css),
                ("i18n.js", i18n_js),
                ("atlas.js", atlas_js),
                ("_headers", headers_txt),
            ):
                self.assertNotIn("unsafe-inline", txt.lower(), f"Found unsafe-inline in {name}")

            self.assertNotRegex(index_html, r"<style\b", "Inline <style> forbidden")
            self.assertNotRegex(index_html, r'\bstyle\s*=', "Inline style attribute forbidden")
            script_tags = re.findall(r"<script\b[^>]*>", index_html, re.I)
            self.assertEqual(script_tags, ['<script src="i18n.js" defer>', '<script src="atlas.js" defer>'])

            for forbidden in (
                "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write",
                "eval(", "Function(", "setHTMLUnsafe", "createContextualFragment",
                "DOMParser", "srcdoc", "document.cookie", "localStorage", "sessionStorage",
            ):
                self.assertNotIn(forbidden, atlas_js, f"Forbidden sink {forbidden} in atlas.js")
                self.assertNotIn(forbidden, i18n_js, f"Forbidden sink {forbidden} in i18n.js")
                self.assertNotIn(forbidden, index_html, f"Forbidden sink {forbidden} in index.html")

            self.assertNotRegex(index_html, r"https?://", "External URL found in index.html")
            self.assertNotRegex(atlas_css, r"https?://", "External URL found in atlas.css")
            self.assertNotRegex(i18n_js, r"https?://", "External URL found in i18n.js")
            self.assertNotRegex(atlas_js, r"https?://", "External URL found in atlas.js")

            for required_hdr in (
                "Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'; object-src 'none'",
                "X-Content-Type-Options: nosniff",
                "X-Frame-Options: DENY",
                "Referrer-Policy: no-referrer",
                "Permissions-Policy:",
                "Cross-Origin-Opener-Policy: same-origin",
                "Strict-Transport-Security:",
            ):
                self.assertIn(required_hdr, headers_txt)

            atlas1 = json.loads((site1 / "data/atlas.json").read_text(encoding="utf-8"))
            atlas2 = json.loads((site2 / "data/atlas.json").read_text(encoding="utf-8"))
            meta = json.loads((site1 / "data/metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["last_recheck_utc"], "2026-12-24T12:00:00Z")
            self.assertEqual(meta["summary"]["verified_count"], 2)
            self.assertEqual(meta["summary"]["audit_only_count"], 1)
            self.assertEqual(meta["summary"]["head_to_head_papers"], 1)
            self.assertEqual([e["edge_id"] for e in atlas1["edges"]], [e["edge_id"] for e in atlas2["edges"]])

            jsonl_lines = (site1 / "data/traceproof_edges.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(jsonl_lines), 3)
            for line in jsonl_lines:
                rec = json.loads(line)
                self.assertRegex(rec["edge_id"], r"^[0-9a-f]{16}$")
                self.assertRegex(rec["quote_verbatim_sha256"], r"^[0-9a-f]{64}$")
                self.assertTrue(rec["authors"])
                self.assertTrue(rec["license_api"])
                self.assertTrue(rec["title"])
                self.assertTrue(rec["epmc_url"].startswith("https://europepmc.org/article/PMC/"))
                self.assertTrue(rec["challenge_url"].startswith("https://github.com/"))

            with (site1 / "data/traceproof_edges.csv").open("r", encoding="utf-8-sig", newline="") as f:
                erows = list(csv.DictReader(f))
            self.assertEqual(len(erows), 3)
            for r in erows:
                self.assertTrue(r["authors"])
                self.assertTrue(r["license_api"])
                self.assertTrue(r["edge_id"])
                self.assertTrue(r["quote_verbatim_sha256"])
                self.assertTrue(r["title"].startswith("'="))
            self.assertTrue(any(r["quote_a"].startswith("'-") for r in erows))
            self.assertTrue(any(r["dose_a"].startswith("'+") for r in erows))

            with (site1 / "data/traceproof_rollup.csv").open("r", encoding="utf-8-sig", newline="") as f:
                rrows = list(csv.DictReader(f))
            self.assertEqual(len(rrows), 2)
            dirs = {r["substance_id"]: (r["aggregated_direction"], r["in_verified_only"]) for r in rrows}
            self.assertEqual(dirs["DTXSID70880215"], ("mixed", "True"))
            self.assertEqual(dirs["DTXSID3031864"], ("adverse_effect", "False"))
            self.assertEqual(pl.scan_site_appsec_and_data(site1), [])

    def test_v02_clean_labels_h2h_filters_substance_deeplinks_in_silico_and_drawer_markup(self) -> None:
        self.assertEqual(rr.clean_display_label("DTXSID80892506", "6:2 Cl-PFESA (F-53B major)"), "6:2 Cl-PFESA")
        self.assertEqual(rr.clean_display_label("DTXSID40892507", "8:2 Cl-PFESA (F-53B minor)"), "8:2 Cl-PFESA")
        self.assertEqual(rr.clean_display_label("DTXSID70191136", "PFMOPrA (PFMPA / PF4OPeA)"), "PFMOPrA")
        self.assertIn("in_silico", rr.TIER_META)
        self.assertEqual(rr.TIER_META["in_silico"]["code"], "IS")

        with tempfile.TemporaryDirectory() as td:
            tdir = Path(td)
            db = tdir / "traceproof_v2.sqlite"
            self._create_sample_db(db)
            site_v2 = tdir / "site_v0.2"
            rr.build_site(db, VOCAB_PATH, site_v2, release_label="Public Preview v0.2")

            html = (site_v2 / "index.html").read_text(encoding="utf-8")
            i18n = (site_v2 / "i18n.js").read_text(encoding="utf-8")
            js = (site_v2 / "atlas.js").read_text(encoding="utf-8")
            atlas = json.loads((site_v2 / "data/atlas.json").read_text(encoding="utf-8"))

            f53b_cat = [c for c in atlas["catalog"] if c["id"] == "DTXSID80892506"][0]
            self.assertEqual(f53b_cat["label"], "6:2 Cl-PFESA")
            self.assertIn("F-53B", f53b_cat["aliases_search"])

            self.assertIn('id="panel-overview"', html)
            self.assertIn('id="matrix-drawer"', html)
            self.assertIn("f-h2h-rep", html)
            self.assertIn("f-h2h-shared", html)
            self.assertIn("#substance/", js)
            self.assertIn("DATA.catalog.some", js)
            self.assertIn('"in_silico"', js)
            for badge_text in ("combines results and discussion", "No p-value in the sentence", "Result from a computer model", "Substance not detected"):
                self.assertIn(badge_text, i18n)

            with self.assertRaises(ValueError):
                rr.load_atlas_dataset(db, VOCAB_PATH, repo_issues_url="javascript:alert(1)")

            self.assertEqual(pl.scan_site_appsec_and_data(site_v2), [])

    def test_atlas_js_reads_only_fields_that_exist_in_exported_edges(self) -> None:
        """A counter over a field missing from the export would always show 0 (e.g. retracted papers)."""
        first = (REPO_ROOT / "site" / "data" / "traceproof_edges.jsonl").read_text(encoding="utf-8").splitlines()[0]
        self.assertNotIn("retraction_ok", json.loads(first))
        atlas_js = (REPO_ROOT / "src" / "traceproof" / "web" / "atlas.js").read_text(encoding="utf-8")
        self.assertNotIn("retraction_ok", atlas_js)

    def test_bilingual_en_pl_i18n_parity_clean_scorecard_labels_and_csp_hygiene(self) -> None:
        html = (rr.WEB_DIR / "index.html").read_text(encoding="utf-8")
        css = (rr.WEB_DIR / "atlas.css").read_text(encoding="utf-8")
        i18n = (rr.WEB_DIR / "i18n.js").read_text(encoding="utf-8")
        js = (rr.WEB_DIR / "atlas.js").read_text(encoding="utf-8")

        self.assertIn('id="lang-switch"', html)
        self.assertIn('data-lang="en"', html)
        self.assertIn('data-lang="pl"', html)
        self.assertIn(".lang-switch", css)
        self.assertIn(".hero-backdrop", css)
        self.assertIn("dialog.drawer", css)

        self.assertIn('new Set(["en", "pl"])', js)
        self.assertIn("URLSearchParams", js)
        self.assertIn("document.documentElement.lang", js)
        self.assertIn("url.pathname + url.search + url.hash", js)
        self.assertIn("Object.freeze(en)", i18n)
        self.assertIn("Object.freeze(pl)", i18n)

        for expected_pl in (
            "Otwarta nauka, cytowana słowo w słowo.",
            "Przeglądaj Atlas",
            "Jak pomóc",
            "Co zbadano i co wykazano",
            "Nie zaobserwowano efektu (≠\u00a0bezpieczne)",
            "no_observed_effect != safe",
            "Zgłoś błąd",
            "Pobierz dane",
        ):
            self.assertIn(expected_pl, i18n, f"Missing PL UI string: {expected_pl!r}")

        for expected_en in (
            "Open science, quoted word for word.",
            "Explore the Atlas",
            "How to help",
            "What was studied and what was found",
            "No observed effect (≠\u00a0safe)",
            "no_observed_effect != safe",
            "Report a mistake",
        ):
            self.assertIn(expected_en, i18n, f"Missing EN UI string: {expected_en!r}")

        # Verify EN and PL top-level dictionary key parity in i18n.js
        en_sec = i18n.split("  const en = {", 1)[1].split("\n  };\n\n  const pl = {", 1)[0]
        pl_sec = i18n.split("\n  };\n\n  const pl = {", 1)[1].split("\n  };\n\n  Object.freeze(en);", 1)[0]
        en_keys = set(re.findall(r"^    ([A-Za-z0-9_]+):", en_sec, flags=re.M))
        pl_keys = set(re.findall(r"^    ([A-Za-z0-9_]+):", pl_sec, flags=re.M))
        self.assertGreaterEqual(len(en_keys), 100)
        self.assertEqual(en_keys, pl_keys, f"EN/PL key mismatch: {en_keys ^ pl_keys}")

        # Verify every real v0.2 metadata.json scorecard row has a clean EN and PL mapping free of internal codes (M3/M4/M5/G4)
        sc_path = REPO_ROOT / "site" / "data" / "metadata.json"
        sc_meta = json.loads(sc_path.read_text(encoding="utf-8")).get("audit_scorecard") or {}
        for lang_name, sec_txt in (("en", en_sec), ("pl", pl_sec)):
            sc_block = sec_txt.split("scorecardLabels: {", 1)[1].split("},", 1)[0]
            mapped_pairs = dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]+)"', sc_block))
            for row in sc_meta.get("by_direction") or []:
                raw_lbl = row["label"]
                self.assertIn(raw_lbl, mapped_pairs, f"Missing {lang_name} clean scorecard mapping for {raw_lbl!r}")
                clean_val = mapped_pairs[raw_lbl]
                self.assertIsNone(
                    INTERNAL_CODE_RE.search(clean_val),
                    f"Internal working code leaked in {lang_name} scorecard value: {clean_val!r}",
                )
            for r in sc_meta.get("rejection_reasons") or []:
                self.assertIn(r["category"], sec_txt, f"Missing {lang_name} rejection category mapping for {r['category']!r}")
                self.assertIn(r["mitigation"], sec_txt, f"Missing {lang_name} rejection mitigation mapping for {r['mitigation']!r}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
