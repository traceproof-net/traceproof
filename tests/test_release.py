#!/usr/bin/env python3
"""Unit tests for TraceProof release packager, Zenodo v0.2 bundle, CI supply-chain, and AppSec/privacy checks."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from traceproof import release as rel  # noqa: E402


def _extract_yaml_job_block(ci_yml: str, job_name: str) -> str:
    m = re.search(rf"(?ms)^  {re.escape(job_name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)", ci_yml)
    if not m:
        raise AssertionError(f"Job {job_name!r} not found in ci.yml")
    return m.group(1)


def _extract_yaml_run_scripts(job_block: str) -> list[str]:
    scripts: list[str] = []
    lines = job_block.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^(\s*)(?:-\s*)?run:\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        base_indent = len(m.group(1))
        rest = m.group(2).strip()
        if rest in ("|", ">", "|-", ">-"):
            block_lines: list[str] = []
            i += 1
            while i < len(lines):
                ln = lines[i]
                if ln.strip() and (len(ln) - len(ln.lstrip(" "))) <= base_indent:
                    break
                block_lines.append(ln)
                i += 1
            scripts.append("\n".join(block_lines))
        else:
            scripts.append(rest)
            i += 1
    return scripts


class TestReleaseAndHygiene(unittest.TestCase):
    def test_check_repo_hygiene_passes_on_current_repo(self) -> None:
        res = rel.check_repo_hygiene(REPO_ROOT)
        self.assertTrue(res["passed"], f"Hygiene check failed: {res['errors']}")
        self.assertGreaterEqual(res["checked_public_files"], 40)

    def test_privacy_url_svg_config_and_appsec_scanners_catch_injected_violations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 1. Privacy violations (incl. SVG metadata leak & secret redaction)
            fake_secret = "sk-proj-AbCdEfGhIjKlMnOpQrStUvWxYz123456"
            bad_doc = root / "README.md"
            bad_doc.write_text(
                f'Path "C:\\\\Users\\\\alice\\\\file", IP 10.20.30.40, mail bob@example.net, key {fake_secret}\n',
                encoding="utf-8",
            )
            bad_svg_meta = root / "leak.svg"
            bad_svg_meta.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg"><!-- /home/alice/secret/logo.svg --></svg>\n',
                encoding="utf-8",
            )
            findings = rel.scan_privacy_and_hygiene(root)
            joined = "\n".join(findings)
            self.assertIn("windows_user_path", joined)
            self.assertIn("private_lan_ip", joined)
            self.assertIn("personal_email", joined)
            self.assertIn("api_secret_token", joined)
            self.assertIn("unix_home_path", joined)
            self.assertNotIn(fake_secret, joined)

            # 2. Strict URL & profile host validation
            for bad_url in (
                'https://example.org/"bad',
                "https://user:secret@github.com/org/repo",
                "https://github.com:8443/org/repo",
                "https://github.com/../org/repo",
                "https://github.com/org/repo?foo=bar",
                "https://github.com/org/repo#frag",
                "https://github.com/org/$(whoami)",
            ):
                with self.assertRaises(ValueError):
                    rel._validate_https_url(bad_url, "repo_url")

            for kind, bad_prof in (
                ("repo", "https://evil.example/org/repo"),
                ("repo", "https://github.com/sponsors/someone"),
                ("github", "https://github.com/sponsors/someone"),
                ("sponsors", "https://github.com/traceproof-open/traceproof"),
                ("x", "https://evil.example/traceproof"),
                ("linkedin", "https://www.linkedin.com/in/personal-name"),
                ("bluesky", "https://bsky.app/evil/handle"),
            ):
                with self.assertRaises(ValueError, msg=f"Failed to reject {kind}={bad_prof}"):
                    rel._validate_profile_url(kind, bad_prof, forbid_placeholder=True)

            with self.assertRaises(ValueError):
                rel._validate_profile_url("sponsors", "https://github.com/sponsors/traceproof-open", forbid_placeholder=True)

            # Project mailbox: role address on own domain only; no private inboxes, headers, or markup
            for bad_mail in ("a@" + "gmail.com", "a@" + "wp.pl", "no-at-sign", "a@" + "b.org?bcc=x@" + "y.org", "a@" + "b.org\nBcc: c", "<a>@" + "b.org"):
                with self.assertRaises(ValueError):
                    rel._validate_contact_email(bad_mail)
            with self.assertRaises(ValueError):
                rel._validate_contact_email("contact@" + "example.org", forbid_placeholder=True)
            self.assertEqual(rel._validate_contact_email(""), "")
            for bad_name in ("<b>x</b>", "a" * 61, "x\ny", "http://x"):
                with self.assertRaises(ValueError):
                    rel._validate_maintainer(bad_name)
            with self.assertRaises(ValueError):
                rel._validate_https_url("https://traceproof.example.org", "site_url", forbid_placeholder=True)

            # 3. AppSec violations in site/: innerHTML, DOMParser in i18n.js, CSS protocol-relative URL,
            #    CSP append bypass, malicious SVG (<script>/onload/DOCTYPE), invalid site-config host, extra file
            site_copy = root / "site"
            shutil.copytree(REPO_ROOT / "site", site_copy)
            js_p = site_copy / "atlas.js"
            js_p.write_text(js_p.read_text(encoding="utf-8") + "\n// el.innerHTML = 'x';\n", encoding="utf-8")
            i18n_p = site_copy / "i18n.js"
            i18n_p.write_text(i18n_p.read_text(encoding="utf-8") + "\n// new DOMParser();\n", encoding="utf-8")
            css_p = site_copy / "atlas.css"
            css_p.write_text(css_p.read_text(encoding="utf-8") + "\nbody { background: url(//evil.example/x.png); }\n", encoding="utf-8")
            hdr_p = site_copy / "_headers"
            hdr_p.write_text(
                hdr_p.read_text(encoding="utf-8").replace("object-src 'none'", "object-src 'none'; script-src-elem *"),
                encoding="utf-8",
            )
            (site_copy / "icons" / "logo.svg").write_text(
                '<!DOCTYPE svg><svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"><script>alert(1)</script></svg>',
                encoding="utf-8",
            )
            (site_copy / "site-config.json").write_text(
                json.dumps({
                    "repo_url": "https://evil.example/repo",
                    "sponsors_url": "",
                    "profiles": {
                        "github": "https://github.com/org/repo",
                        "x": "",
                        "linkedin": "https://www.linkedin.com/in/personal-name",
                        "bluesky": "",
                    },
                }),
                encoding="utf-8",
            )
            (site_copy / "404.html").write_text(
                (site_copy / "404.html").read_text(encoding="utf-8").replace("</body>", '<script src="evil.js"></script></body>'),
                encoding="utf-8",
            )
            (site_copy / "extra.svg").write_text("<svg/>", encoding="utf-8")
            appsec_errs = "\n".join(rel.scan_site_appsec_and_data(site_copy))
            self.assertIn("innerHTML", appsec_errs)
            self.assertIn("DOMParser", appsec_errs)
            self.assertIn("site/atlas.css", appsec_errs)
            self.assertIn("exact locked policy", appsec_errs)
            self.assertIn("icons/logo.svg", appsec_errs)
            self.assertIn("site-config.json", appsec_errs)
            self.assertIn("site/404.html", appsec_errs)
            self.assertIn("extra.svg", appsec_errs)

    def test_export_copies_only_git_tracked_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "repo"
            (root / "src").mkdir(parents=True)
            (root / "src" / "kept.py").write_text("x = 1\n", encoding="utf-8")
            (root / "src" / "local.log").write_text("private\n", encoding="utf-8")
            self.assertIsNone(rel._git_tracked_files(root))
            for cmd in (["init", "-q"], ["add", "src/kept.py"]):
                subprocess.run(["git", "-C", str(root), *cmd], check=True, capture_output=True)
            tracked = rel._git_tracked_files(root)
            self.assertEqual(tracked, frozenset({"src/kept.py"}))
            out = Path(td) / "out"
            self.assertEqual(rel._copy_clean_tree(root, "src", out, tracked), (1, ["src/local.log"]))
            self.assertEqual([p.name for p in out.rglob("*") if p.is_file()], ["kept.py"])

            # A broken checkout must stop the export instead of copying everything
            shutil.copytree(root / "src", Path(td) / "broken" / "src")
            (Path(td) / "broken" / ".git").write_text("not a git dir\n", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                rel._git_tracked_files(Path(td) / "broken")

    def test_privacy_scanner_rejects_file_types_it_cannot_read(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ("notes.log", "run.ps1", "conf.ini", "old.py.bak", "unknown.woff2"):
                (root / name).write_bytes(b"data")
            (root / "site" / "fonts").mkdir(parents=True)
            (root / "site" / "fonts" / "inter-latin.woff2").write_bytes(b"data")
            findings = rel.scan_privacy_and_hygiene(root)
            self.assertEqual(len(findings), 5, findings)
            self.assertTrue(all("unscannable_file_type" in f for f in findings))

    def test_package_release_public_repo_zenodo_profiles_ci_and_relative_links(self) -> None:
        custom_repo = "https://github.com/traceproof-project/traceproof"
        custom_site = "https://traceproof-atlas.org"
        custom_x = "https://x.com/traceproof_org"
        custom_li = "https://www.linkedin.com/company/traceproof-project"
        custom_bsky = "https://bsky.app/profile/traceproof.bsky.social"
        custom_sponsors = "https://github.com/sponsors/traceproof-project"
        custom_name = "Łucja „tester”"
        custom_email = "contact@" + "traceproof-atlas.org"

        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "release_v0.2"
            res = rel.package_release(
                REPO_ROOT,
                out_dir,
                repo_url=custom_repo,
                site_url=custom_site,
                x_url=custom_x,
                linkedin_url=custom_li,
                bluesky_url=custom_bsky,
                sponsors_url=custom_sponsors,
                contact_email=custom_email,
                maintainer=custom_name,
                run_checks=False,
                final=True,
            )

            pub = out_dir / "public_repo"
            zen = out_dir / "zenodo_v0.2"

            # 1. Clean allowlist hygiene: required open-source files present, working reports excluded
            for req in (
                pub / "src" / "traceproof" / "benchmark.py",
                pub / "src" / "traceproof" / "web" / "index.html",
                pub / "src" / "traceproof" / "web" / "i18n.js",
                pub / "src" / "traceproof" / "web" / "atlas.js",
                pub / "src" / "traceproof" / "web" / "README.md",
                pub / "tests_e2e" / "test_atlas_e2e.py",
                pub / "tests_e2e" / "server.py",
                pub / "tests_e2e" / "requirements-e2e.txt",
                pub / "benchmarks" / "gold_set_v01.json",
                pub / "benchmarks" / "gold_set_v02.json",
                pub / "vocab" / "vocab_v1.json",
                pub / ".github" / "workflows" / "ci.yml",
                pub / ".github" / "pull_request_template.md",
                pub / ".github" / "FUNDING.yml",
                pub / "CONTRIBUTING.md",
                pub / "CONTRIBUTING.pl.md",
                pub / ".gitattributes",
                pub / ".gitignore",
                pub / "docs" / "RELEASE-NOTES-v0.2.md",
                pub / "docs" / "RELEASE-NOTES-v0.2.pl.md",
                pub / "docs" / "20-pakiet-recenzenta-v0.2.md",
                pub / "docs" / "20-pakiet-recenzenta-v0.2.pl.md",
                pub / "docs" / "BRIEF-EN.md",
                pub / "docs" / "BRIEF-PL.md",
                pub / "README.md",
                pub / "README.pl.md",
                pub / "CORRECTIONS.md",
                pub / "CORRECTIONS.pl.md",
                pub / "SECURITY.md",
                pub / "SECURITY.pl.md",
            ):
                self.assertTrue(req.is_file(), f"Missing required exported file: {req}")

            for forbidden in (
                pub / "data",
                pub / "backups",
                pub / "pilot",
                pub / "vocab" / "vocab_v0.json",
                pub / "docs" / "00-wizja-i-kryteria.md",
                pub / "docs" / "10-katalog-i-ranking-pomyslnosci.md",
                pub / "docs" / "16-wyniki-etap-1a-traceproof.md",
                pub / "docs" / "19-wyniki-etap-2a-v02-hardening.md",
                pub / "AGENTS.md",
                pub / "site" / "README.md",
            ):
                self.assertFalse(forbidden.exists(), f"Forbidden path leaked into public_repo: {forbidden}")

            # 2. CI supply-chain checks (supports both `uses:` and `- uses:`, multiline `run: |`, job isolation)
            ci_yml = (pub / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
            uses_refs = [m.strip() for m in re.findall(r"^\s*(?:-\s*)?uses:\s*(\S+)", ci_yml, flags=re.M)]
            self.assertGreaterEqual(len(uses_refs), 4)
            for ref in uses_refs:
                self.assertRegex(ref, r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$", f"Unpinned CI action: {ref}")
            self.assertIn("contents: read", ci_yml)
            self.assertIn("persist-credentials: false", ci_yml)

            verify_block = _extract_yaml_job_block(ci_yml, "verify")
            verify_runs = _extract_yaml_run_scripts(verify_block)
            self.assertGreaterEqual(len(verify_runs), 4)
            for script in verify_runs:
                self.assertNotIn("pip install", script.lower(), "Core verify job must remain 100% stdlib-only")
            e2e_block = _extract_yaml_job_block(ci_yml, "e2e-ui")
            e2e_runs = "\n".join(_extract_yaml_run_scripts(e2e_block))
            self.assertIn("--require-hashes", e2e_runs)
            self.assertIn("tests_e2e/requirements-e2e.txt", e2e_runs)
            self.assertIn("tests_e2e/test_atlas_e2e.py", e2e_runs)

            # Verify every local repo path referenced in ci.yml exists in public_repo
            for ci_rel in ("tests", "benchmarks/gold_set_v02.json", "tests_e2e/requirements-e2e.txt", "tests_e2e/test_atlas_e2e.py", "site"):
                self.assertTrue((pub / ci_rel).exists(), f"CI-referenced path missing in public_repo: {ci_rel}")

            # 3. Verify site-config.json (both copies synchronized), FUNDING.yml, URL replacements, zero .pyc
            web_cfg = json.loads((pub / "src/traceproof/web/site-config.json").read_text(encoding="utf-8"))
            site_cfg = json.loads((pub / "site/site-config.json").read_text(encoding="utf-8"))
            self.assertEqual(web_cfg, site_cfg)
            self.assertEqual(site_cfg["repo_url"], custom_repo)
            self.assertEqual(site_cfg["sponsors_url"], custom_sponsors)
            self.assertEqual(site_cfg["contact_email"], custom_email)
            self.assertEqual(site_cfg["maintainer"], custom_name)
            # The exported repo must pass its own CI hygiene scan with the mailbox declared...
            self.assertEqual(rel.scan_privacy_and_hygiene(pub), [])
            # ...while an undeclared address in the same file is still reported
            cfg_p = pub / "site/site-config.json"
            original = cfg_p.read_text(encoding="utf-8")
            cfg_p.write_text(original.replace('"x": "', '"x": "someone@' + 'private.example '), encoding="utf-8")
            self.assertTrue(any("personal_email" in f for f in rel.scan_privacy_and_hygiene(pub)))
            cfg_p.write_text(original, encoding="utf-8", newline="\n")
            self.assertEqual(site_cfg["profiles"]["github"], custom_repo)
            self.assertEqual(site_cfg["profiles"]["x"], custom_x)
            self.assertEqual(site_cfg["profiles"]["linkedin"], custom_li)
            self.assertEqual(site_cfg["profiles"]["bluesky"], custom_bsky)
            self.assertIn("github: [traceproof-project]", (pub / ".github/FUNDING.yml").read_text(encoding="utf-8"))

            meta_pub = json.loads((pub / "site/data/metadata.json").read_text(encoding="utf-8"))
            self.assertTrue(meta_pub["repo_issues_url"].startswith(custom_repo))
            cff_pub = (pub / "CITATION.cff").read_text(encoding="utf-8")
            self.assertIn(custom_repo, cff_pub)
            self.assertIn(custom_site, cff_pub)
            self.assertEqual(list(pub.rglob("*.pyc")), [])

            # 3b. Every relative Markdown link in exported public_repo/*.md resolves to an existing path
            link_re = re.compile(r"\[[^\]]+\]\(([^)#\s]+)")
            for md_file in sorted(pub.rglob("*.md")):
                md_text = md_file.read_text(encoding="utf-8")
                for target in link_re.findall(md_text):
                    if target.startswith(("http://", "https://", "mailto:")):
                        continue
                    resolved = (md_file.parent / target).resolve()
                    self.assertTrue(
                        resolved.exists(),
                        f"Broken relative link in exported {md_file.relative_to(pub)}: {target!r}",
                    )

            # 3c. Without --sponsors-url, FUNDING.yml stays safely commented (zero accidental sponsor redirect)
            out_dir_no_sp = Path(td) / "release_no_sponsors"
            rel.build_public_repo(
                REPO_ROOT,
                out_dir_no_sp / "public_repo",
                repo_url=custom_repo,
                site_url=custom_site,
                run_checks=False,
                final=True,
            )
            funding_default = (out_dir_no_sp / "public_repo" / ".github" / "FUNDING.yml").read_text(encoding="utf-8")
            self.assertFalse(any(ln.strip().startswith("github:") for ln in funding_default.splitlines()))

            # 3d. Protects existing .git directory from accidental overwrite
            (pub / ".git").mkdir()
            with self.assertRaises(RuntimeError):
                rel.build_public_repo(REPO_ROOT, pub, repo_url=custom_repo, site_url=custom_site, run_checks=False, final=True)

            # 4. Zenodo archival bundle integrity
            zmeta = json.loads((zen / ".zenodo.json").read_text(encoding="utf-8"))
            self.assertEqual(zmeta["upload_type"], "dataset")
            self.assertEqual(zmeta["license"], "cc-by-4.0")
            self.assertIn("446 total rows", zmeta["description"])
            self.assertIn("375 confirmed", zmeta["description"])
            dp = json.loads((zen / "datapackage.json").read_text(encoding="utf-8"))
            self.assertEqual(dp["profile"], "data-package")
            self.assertGreaterEqual(len(dp["resources"]), 8)
            for resource in dp["resources"]:
                rpath = zen / resource["path"]
                self.assertTrue(rpath.is_file())
                self.assertEqual(resource["bytes"], rpath.stat().st_size)
                self.assertEqual(resource["hash"], f"sha256:{rel.sha256_file(rpath)}")

            zip_path = zen / rel.ZENODO_ZIP_NAME
            with zipfile.ZipFile(zip_path, "r") as zf:
                names = set(zf.namelist())
                self.assertIn(".zenodo.json", names)
                self.assertIn("datapackage.json", names)
                self.assertIn("files/CITATION.cff", names)
                self.assertIn("files/LICENSE", names)
                self.assertIn("files/gold_set_v02.json", names)
                zen_license = zf.read("files/LICENSE").decode("utf-8")
                self.assertIn("CC-BY 4.0", zen_license)
                self.assertNotIn("fonts/OFL-", zen_license)
            self.assertTrue((pub / "docs" / "reviewer_pack_25_v0.2.csv").is_file())
            self.assertEqual(res["public_repo"]["privacy_and_appsec_errors"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
