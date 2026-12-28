"""Clean public-repo packager, Zenodo v0.2 archival bundler, and CI AppSec/privacy verifier.

Zero external dependencies (Python 3.10+ stdlib only).
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

from .benchmark import load_gold_set
from .render import FONT_SHA256, SITE_UI_FILES, check_site_ui_sync
from .validator import SAFE_FORBIDDEN_RE

DEFAULT_PLACEHOLDER_REPO_URL = "https://github.com/traceproof-net/traceproof"
DEFAULT_PLACEHOLDER_SITE_URL = "https://traceproof.net"
DEFAULT_RELEASE_VERSION = "0.2.0-preview"
DEFAULT_RELEASE_DATE = "2026-12-26"
ZENODO_DIR_NAME = "zenodo_v0.2"
ZENODO_ZIP_NAME = "traceproof-data-v0.2.zip"

# Strict allowlist for a clean public TraceProof repository (excludes docs/00..15, working docs/16..19, data/, backups/, pilot/)
PUBLIC_REPO_DIRS: tuple[str, ...] = (
    "src",
    "tests",
    "tests_e2e",
    "benchmarks",
    "site",
    ".github",
)

PUBLIC_REPO_FILES: tuple[str, ...] = (
    "vocab/vocab_v1.json",
    "LICENSE",
    "CITATION.cff",
    "CONTRIBUTING.md",
    "CONTRIBUTING.pl.md",
    "CORRECTIONS.md",
    "CORRECTIONS.pl.md",
    "SECURITY.md",
    "SECURITY.pl.md",
    "pyproject.toml",
    "README.md",
    "README.pl.md",
    ".gitattributes",
    "docs/BRIEF-EN.md",
    "docs/BRIEF-PL.md",
    "docs/RELEASE-NOTES-v0.2.md",
    "docs/RELEASE-NOTES-v0.2.pl.md",
    "docs/20-pakiet-recenzenta-v0.2.md",
    "docs/20-pakiet-recenzenta-v0.2.pl.md",
    "docs/reviewer_pack_25_v0.2.csv",
)

SITE_DATA_FILES: tuple[str, ...] = (
    "data/atlas.json",
    "data/metadata.json",
    "data/traceproof_edges.jsonl",
    "data/traceproof_edges.csv",
    "data/traceproof_rollup.csv",
)

EXPECTED_SITE_FILES: frozenset[str] = frozenset(SITE_UI_FILES + SITE_DATA_FILES)

EXACT_CSP_HEADER = (
    "Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; font-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'; object-src 'none'"
)

REQUIRED_SECURITY_HEADER_PREFIXES: tuple[str, ...] = (
    "X-Content-Type-Options: nosniff",
    "X-Frame-Options: DENY",
    "Referrer-Policy: no-referrer",
    "Permissions-Policy:",
    "Cross-Origin-Opener-Policy: same-origin",
    "Strict-Transport-Security:",
)

FORBIDDEN_DOM_SINKS: tuple[str, ...] = (
    "innerHTML",
    "outerHTML",
    "insertAdjacentHTML",
    "document.write",
    "eval(",
    "Function(",
    "setHTMLUnsafe",
    "createContextualFragment",
    "DOMParser",
    "srcdoc",
    "import(",
    "document.cookie",
    "localStorage",
    "sessionStorage",
)

SVG_NS = "http://www.w3.org/2000/svg"
ALLOWED_SVG_TAGS: frozenset[str] = frozenset({
    "svg", "g", "path", "circle", "rect", "line", "polyline", "polygon", "title",
})
ALLOWED_SVG_ATTRS: frozenset[str] = frozenset({
    "viewBox", "width", "height", "fill", "stroke", "stroke-width",
    "stroke-linecap", "stroke-linejoin", "d", "cx", "cy", "r",
    "x", "y", "rx", "ry", "x1", "y1", "x2", "y2", "points",
    "transform", "opacity", "aria-hidden", "role", "focusable",
})

ALLOWED_SITE_CONFIG_KEYS: frozenset[str] = frozenset({"repo_url", "contact_email", "maintainer", "sponsors_url", "profiles"})
ALLOWED_PROFILE_KEYS: frozenset[str] = frozenset({"github", "x", "linkedin", "bluesky"})

SAFE_URL_ALLOWED_CHARS_RE = re.compile(r"^[A-Za-z0-9._~:/-]+$")

# Privacy, secret, hardware, and personal-path scanners (applied across exported public files)
PRIVACY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("windows_user_path", re.compile(r"[A-Za-z]:(?:\\{1,2}|/)Users(?:\\{1,2}|/)[A-Za-z0-9._-]+", re.I)),
    ("windows_drive_project_path", re.compile(r"(?:^|[\s'\"`(=])(?:[A-Za-z]:(?:\\{1,2}|/)_Projekty|H:(?:\\{1,2}|/))", re.I)),
    ("unix_home_path", re.compile(r"(?:^|[\s'\"`(=])/(?:Users|home)/[A-Za-z0-9._-]+/")),
    ("private_lan_ip", re.compile(r"\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")),
    ("api_secret_token", re.compile(r"\b(?:sk-(?:proj-|ant-)?[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})\b")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("personal_email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("personal_gpu_model", re.compile(r"\b(?:GeForce\s+(?:RTX|GTX)|(?:RTX|GTX)\s*\d{4})\b", re.I)),
)

TEXT_SCAN_SUFFIXES = frozenset({
    ".py", ".json", ".jsonl", ".csv", ".html", ".css", ".js", ".svg",
    ".md", ".yml", ".yaml", ".toml", ".cff", ".txt", ".gitattributes", "",
})

URL_REPLACE_RELPATHS: tuple[str, ...] = (
    "src/traceproof/render.py",
    "src/traceproof/release.py",
    "site/data/atlas.json",
    "site/data/metadata.json",
    "site/data/traceproof_edges.jsonl",
    "site/data/traceproof_edges.csv",
    "CITATION.cff",
)

PUBLIC_REPO_GITIGNORE = """__pycache__/
*.pyc
.venv/
.env
*.local.json
/data/
/backups/
logs/
tmp/
.DS_Store
Thumbs.db
"""

FUNDING_YML_TEMPLATE = """# GitHub Sponsors configuration template for TraceProof.
# Uncomment and set your verified maintainer/organization handle before enabling Sponsors:
#
# github: [your-github-handle]
#
# Independence policy: 100% open access forever; 0% funding from chemical or plastics
# manufacturers and industry lobbying groups.
"""

DETERMINISTIC_ZIP_DT = (2026, 12, 26, 0, 0, 0)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_https_url(url: str, name: str, *, forbid_placeholder: bool = False) -> str:
    cleaned = url.strip().rstrip("/")
    if not cleaned or not SAFE_URL_ALLOWED_CHARS_RE.fullmatch(cleaned):
        raise ValueError(f"{name} contains disallowed characters (only [A-Za-z0-9._~:/-] allowed): {url!r}")
    parsed = urllib.parse.urlsplit(cleaned)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"{name} must be a clean https://<host>/... URL, got {url!r}")
    if parsed.username or parsed.password or "@" in parsed.netloc:
        raise ValueError(f"{name} must not contain userinfo/credentials: {url!r}")
    if parsed.port is not None:
        raise ValueError(f"{name} must not specify a custom port: {url!r}")
    if ".." in parsed.path:
        raise ValueError(f"{name} must not contain path traversal segments: {url!r}")
    if parsed.query or parsed.fragment:
        raise ValueError(f"{name} must not contain query parameters or fragments: {url!r}")
    if forbid_placeholder:
        low = cleaned.lower()
        if (
            "example.org" in low
            or "example.com" in low
            or "traceproof-open" in low
        ):
            raise ValueError(f"--final release forbids placeholder {name}: {cleaned!r}")
    return cleaned


def _validate_profile_url(kind: str, url: str, *, forbid_placeholder: bool = False, allow_empty: bool = True) -> str:
    """Strictly validate configurable project profile & sponsor URLs against host and path allowlists."""
    raw = str(url or "").strip()
    if not raw:
        if allow_empty:
            return ""
        raise ValueError(f"{kind}_url must not be empty")
    cleaned = _validate_https_url(raw, f"{kind}_url", forbid_placeholder=forbid_placeholder)
    parsed = urllib.parse.urlsplit(cleaned)
    host = (parsed.hostname or "").lower()
    path = parsed.path.rstrip("/")

    if kind in ("repo", "github"):
        if host != "github.com" or path.lower().startswith("/sponsors/") or not re.fullmatch(r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", path):
            raise ValueError(f"{kind}_url must match https://github.com/<owner>/<repo>, got {cleaned!r}")
    elif kind == "sponsors":
        if host != "github.com" or not re.fullmatch(r"/sponsors/[A-Za-z0-9_.-]+", path):
            raise ValueError(f"sponsors_url must match https://github.com/sponsors/<handle>, got {cleaned!r}")
    elif kind == "x":
        if host != "x.com" or not re.fullmatch(r"/[A-Za-z0-9_]{1,30}", path):
            raise ValueError(f"x_url must match https://x.com/<handle>, got {cleaned!r}")
    elif kind == "linkedin":
        # Privacy guard (AGENTS.md #6): strictly organization /company/ URLs, never personal /in/ profiles
        if host != "www.linkedin.com" or not re.fullmatch(r"/company/[A-Za-z0-9_-]{2,80}", path):
            raise ValueError(f"linkedin_url must match https://www.linkedin.com/company/<slug>, got {cleaned!r}")
    elif kind == "bluesky":
        if host != "bsky.app" or not re.fullmatch(r"/profile/[A-Za-z0-9._-]{2,120}", path):
            raise ValueError(f"bluesky_url must match https://bsky.app/profile/<handle>, got {cleaned!r}")
    else:
        raise ValueError(f"Unknown profile kind: {kind!r}")
    return cleaned


# Role mailbox on the project's own domain, never a private inbox (AGENTS.md #6).
FREE_MAIL_DOMAINS: frozenset[str] = frozenset({
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com",
    "proton.me", "protonmail.com", "wp.pl", "o2.pl", "onet.pl", "interia.pl", "op.pl", "gazeta.pl",
})


def _validate_contact_email(value: str, *, forbid_placeholder: bool = False) -> str:
    """Validate the optional public project mailbox (role address on the project's own domain)."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    if len(raw) > 120 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}", raw):
        raise ValueError(f"contact_email must be a plain address like contact@<project-domain>, got {value!r}")
    domain = raw.rsplit("@", 1)[1].lower()
    if domain in FREE_MAIL_DOMAINS:
        raise ValueError("contact_email must be a role address on the project's own domain, not a private mailbox")
    if forbid_placeholder and domain in ("example.org", "example.com"):
        raise ValueError(f"--final release forbids placeholder contact_email: {raw!r}")
    return raw


def _validate_maintainer(value: str) -> str:
    """Validate the optional public signature (first name and nickname) shown in "Who is behind this"."""
    raw = str(value or "").strip()
    if raw and (len(raw) > 60 or not re.fullmatch(r"[^\W_][\w ._'\"„”()-]*", raw)):
        raise ValueError(f"maintainer must be a short plain name, got {value!r}")
    return raw


def _strip_js_line_comments(js_text: str) -> str:
    """Remove JS single-line comments (// ...) outside string literals so protocol-relative URLs remain detectable."""
    out_lines: list[str] = []
    for line in js_text.splitlines():
        if line.lstrip().startswith("//"):
            continue
        out_lines.append(line)
    return "\n".join(out_lines)


def _scan_svg_file(svg_path: Path, rel: str) -> list[str]:
    """Strict allowlist scanner for static SVG icons (blocks DOCTYPE/ENTITY, scripts, foreignObject, href, style, on*)."""
    errs: list[str] = []
    raw = svg_path.read_text(encoding="utf-8")
    low = raw.lower()
    if "<!doctype" in low or "<!entity" in low or "<?xml-stylesheet" in low:
        return [f"Forbidden XML construct (DOCTYPE/ENTITY/stylesheet) in site/{rel}"]
    if "javascript:" in low or "unsafe-inline" in low or "<script" in low:
        return [f"Forbidden script/javascript construct in site/{rel}"]
    scrubbed = raw.replace(f'xmlns="{SVG_NS}"', "")
    if re.search(r"(?:https?:)?//[A-Za-z0-9]", scrubbed, re.I):
        errs.append(f"Unexpected external URL in site/{rel}")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        return [f"Malformed SVG XML in site/{rel}: {exc}"]

    for elem in root.iter():
        tag = elem.tag
        if tag.startswith(f"{{{SVG_NS}}}"):
            local = tag[len(SVG_NS) + 2:]
        else:
            errs.append(f"SVG element outside {SVG_NS} namespace in site/{rel}: {tag}")
            continue
        if local not in ALLOWED_SVG_TAGS:
            errs.append(f"Disallowed SVG element <{local}> in site/{rel}")
        for attr_name, attr_val in elem.attrib.items():
            if attr_name.lower().startswith("on") or "href" in attr_name.lower() or attr_name.lower() == "style":
                errs.append(f"Disallowed SVG attribute {attr_name!r} in site/{rel}")
                continue
            if attr_name not in ALLOWED_SVG_ATTRS:
                errs.append(f"Non-allowlisted SVG attribute {attr_name!r} in site/{rel}")
            if "url(" in attr_val.lower() or "javascript:" in attr_val.lower():
                errs.append(f"Disallowed SVG attribute value in {attr_name!r} of site/{rel}")
    return errs


def _scan_site_config_json(cfg_path: Path) -> list[str]:
    """Validate site/site-config.json schema and host-allowlisted external URLs."""
    errs: list[str] = []
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Invalid JSON in site/site-config.json: {exc}"]
    if not isinstance(cfg, dict):
        return ["site/site-config.json must be a JSON object"]
    extra_keys = set(cfg.keys()) - ALLOWED_SITE_CONFIG_KEYS
    missing_keys = ALLOWED_SITE_CONFIG_KEYS - set(cfg.keys())
    if extra_keys:
        errs.append(f"Unexpected keys in site/site-config.json: {sorted(extra_keys)}")
    if missing_keys:
        errs.append(f"Missing keys in site/site-config.json: {sorted(missing_keys)}")
        return errs

    try:
        _validate_profile_url("repo", str(cfg.get("repo_url") or ""), allow_empty=True)
    except ValueError as exc:
        errs.append(f"site/site-config.json invalid repo_url: {exc}")
    try:
        _validate_profile_url("sponsors", str(cfg.get("sponsors_url") or ""), allow_empty=True)
    except ValueError as exc:
        errs.append(f"site/site-config.json invalid sponsors_url: {exc}")

    try:
        _validate_contact_email(str(cfg.get("contact_email") or ""))
    except ValueError as exc:
        errs.append(f"site/site-config.json invalid contact_email: {exc}")
    try:
        _validate_maintainer(str(cfg.get("maintainer") or ""))
    except ValueError as exc:
        errs.append(f"site/site-config.json invalid maintainer: {exc}")

    profiles = cfg.get("profiles")
    if not isinstance(profiles, dict):
        errs.append("site/site-config.json 'profiles' must be an object")
        return errs
    extra_p = set(profiles.keys()) - ALLOWED_PROFILE_KEYS
    missing_p = ALLOWED_PROFILE_KEYS - set(profiles.keys())
    if extra_p:
        errs.append(f"Unexpected profile keys in site/site-config.json: {sorted(extra_p)}")
    if missing_p:
        errs.append(f"Missing profile keys in site/site-config.json: {sorted(missing_p)}")
    for k in sorted(ALLOWED_PROFILE_KEYS & set(profiles.keys())):
        try:
            _validate_profile_url(k, str(profiles.get(k) or ""), allow_empty=True)
        except ValueError as exc:
            errs.append(f"site/site-config.json invalid profiles.{k}: {exc}")
    return errs


def scan_site_appsec_and_data(site_dir: Path) -> list[str]:
    """Run hard AppSec, exact-CSP, SVG allowlist, config host-allowlist, anti-safe, and JSON/JSONL/CSV checks on site/."""
    errors: list[str] = []
    if not site_dir.is_dir():
        return [f"Missing site directory: {site_dir}"]

    actual_files = {
        p.relative_to(site_dir).as_posix()
        for p in site_dir.rglob("*")
        if p.is_file()
    }
    missing_files = sorted(EXPECTED_SITE_FILES - actual_files)
    extra_files = sorted(actual_files - EXPECTED_SITE_FILES)
    for rel in missing_files:
        errors.append(f"Missing required site file: {rel}")
    for rel in extra_files:
        errors.append(f"Unexpected extra file in site/ (not in AppSec allowlist): {rel}")
    if missing_files:
        return errors

    index_html = (site_dir / "index.html").read_text(encoding="utf-8")
    not_found_html = (site_dir / "404.html").read_text(encoding="utf-8")
    atlas_css = (site_dir / "atlas.css").read_text(encoding="utf-8")
    i18n_js = (site_dir / "i18n.js").read_text(encoding="utf-8")
    atlas_js = (site_dir / "atlas.js").read_text(encoding="utf-8")
    headers_txt = (site_dir / "_headers").read_text(encoding="utf-8")

    # 1. Zero unsafe-inline anywhere in static frontend assets
    for name, txt in (
        ("index.html", index_html),
        ("404.html", not_found_html),
        ("atlas.css", atlas_css),
        ("i18n.js", i18n_js),
        ("atlas.js", atlas_js),
        ("_headers", headers_txt),
    ):
        if "unsafe-inline" in txt.lower():
            errors.append(f"Forbidden 'unsafe-inline' found in site/{name}")

    # 2. Zero inline <style>, inline style=, inline event handlers, javascript: URI; exact ordered <script> list
    for hname, htxt in (("index.html", index_html), ("404.html", not_found_html)):
        if re.search(r"<style\b", htxt, re.I):
            errors.append(f"Forbidden inline <style> tag in site/{hname}")
        if re.search(r"\bstyle\s*=", htxt, re.I):
            errors.append(f"Forbidden inline style attribute in site/{hname}")
        if re.search(r"\bon[a-z]+\s*=", htxt, re.I):
            errors.append(f"Forbidden inline event handler attribute in site/{hname}")
        if re.search(r"javascript:", htxt, re.I):
            errors.append(f"Forbidden javascript: URI in site/{hname}")
    script_tags = re.findall(r"<script\b[^>]*>", index_html, re.I)
    expected_scripts = ['<script src="i18n.js" defer>', '<script src="atlas.js" defer>']
    if script_tags != expected_scripts:
        errors.append(f"Unexpected <script> tags in site/index.html: expected {expected_scripts!r}, got {script_tags!r}")
    nf_scripts = re.findall(r"<script\b[^>]*>", not_found_html, re.I)
    if nf_scripts:
        errors.append(f"Unexpected <script> tags in site/404.html: expected none, got {nf_scripts!r}")

    # 3. Zero dangerous DOM sinks / dynamic code execution / client storage across HTML and all JS files
    for fname, ftxt in (("index.html", index_html), ("404.html", not_found_html), ("i18n.js", i18n_js), ("atlas.js", atlas_js)):
        for sink in FORBIDDEN_DOM_SINKS:
            if sink in ftxt:
                errors.append(f"Forbidden DOM/execution/storage sink {sink!r} in site/{fname}")

    # 4. Zero external asset URLs (including protocol-relative //host) in HTML/CSS/JS
    for hname, htxt in (("index.html", index_html), ("404.html", not_found_html)):
        if re.search(r"(?:https?:)?//[A-Za-z0-9]", htxt, re.I):
            errors.append(f"External URL found in site/{hname}")
    if re.search(r"(?:https?:)?//[A-Za-z0-9]", atlas_css, re.I):
        errors.append("External URL found in site/atlas.css")
    for js_name, js_txt in (("i18n.js", i18n_js), ("atlas.js", atlas_js)):
        js_no_comments = _strip_js_line_comments(js_txt)
        if re.search(r"(?:https?:)?//[A-Za-z0-9]", js_no_comments, re.I):
            errors.append(f"External host URL found in site/{js_name}")

    # 4b. Strict SVG icon allowlist & site-config.json host validation
    for rel in sorted(EXPECTED_SITE_FILES):
        if rel.endswith(".svg"):
            errors.extend(_scan_svg_file(site_dir / rel, rel))
    errors.extend(_scan_site_config_json(site_dir / "site-config.json"))

    # 5. Exact-line CSP and strict security headers in _headers
    header_lines = [ln.strip() for ln in headers_txt.splitlines() if ln.strip()]
    if "/*" not in header_lines:
        errors.append("Missing '/*' scope line in site/_headers")
    csp_lines = [ln for ln in header_lines if ln.lower().startswith("content-security-policy:")]
    if csp_lines != [EXACT_CSP_HEADER]:
        errors.append(f"site/_headers CSP must match exact locked policy; got {csp_lines!r}")
    for hdr in REQUIRED_SECURITY_HEADER_PREFIXES:
        if not any(ln.startswith(hdr) for ln in header_lines):
            errors.append(f"Missing required header in site/_headers: {hdr}")

    # 6. Validate JSON, JSONL, and CSV files (incl. anti-safe & CC-BY/CC0 license allowlist)
    try:
        atlas_obj = json.loads((site_dir / "data/atlas.json").read_text(encoding="utf-8"))
        if not isinstance(atlas_obj.get("edges"), list) or not isinstance(atlas_obj.get("metadata"), dict):
            errors.append("Invalid structure in site/data/atlas.json")
        else:
            for e in atlas_obj["edges"]:
                if SAFE_FORBIDDEN_RE.search(str(e.get("direction") or "")):
                    errors.append(f"atlas.json violates anti-safe invariant: {e.get('edge_id')}")
                    break
    except Exception as exc:
        errors.append(f"Invalid JSON in site/data/atlas.json: {exc}")

    try:
        meta_obj = json.loads((site_dir / "data/metadata.json").read_text(encoding="utf-8"))
        if meta_obj.get("project") != "TraceProof":
            errors.append("Unexpected project metadata in site/data/metadata.json")
    except Exception as exc:
        errors.append(f"Invalid JSON in site/data/metadata.json: {exc}")

    jsonl_path = site_dir / "data/traceproof_edges.jsonl"
    try:
        lines = [ln for ln in jsonl_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            errors.append("site/data/traceproof_edges.jsonl is empty")
        for i, ln in enumerate(lines, 1):
            rec = json.loads(ln)
            for req_k in ("edge_id", "pmcid", "authors", "license_api", "quote_verbatim_sha256", "direction"):
                if not str(rec.get(req_k) or "").strip():
                    errors.append(f"JSONL line {i} missing {req_k}")
                    break
            if str(rec.get("license_api") or "").strip().lower() not in ("cc by", "cc0"):
                errors.append(f"JSONL line {i} disallowed license_api: {rec.get('license_api')!r}")
                break
            if SAFE_FORBIDDEN_RE.search(str(rec.get("direction") or "")):
                errors.append(f"JSONL line {i} violates anti-safe invariant: {rec.get('direction')!r}")
                break
    except Exception as exc:
        errors.append(f"Invalid JSONL in site/data/traceproof_edges.jsonl: {exc}")

    for csv_rel in ("data/traceproof_edges.csv", "data/traceproof_rollup.csv"):
        csv_p = site_dir / csv_rel
        try:
            with csv_p.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                if not reader.fieldnames or not rows:
                    errors.append(f"site/{csv_rel} missing header or rows")
                for row_idx, row in enumerate(rows, 1):
                    for dir_col in ("direction", "aggregated_direction", "verified_only_direction"):
                        if dir_col in row and SAFE_FORBIDDEN_RE.search(str(row.get(dir_col) or "")):
                            errors.append(f"Anti-safe violation in site/{csv_rel} row {row_idx} col {dir_col}")
                    if "license_api" in row and str(row.get("license_api") or "").strip().lower() not in ("cc by", "cc0"):
                        errors.append(f"Disallowed license_api in site/{csv_rel} row {row_idx}")
                    for col, val in row.items():
                        if not val:
                            continue
                        stripped = val.lstrip(" \t\r\n")
                        if stripped and stripped[0] in ("=", "+", "-", "@"):
                            errors.append(f"Unescaped CSV formula char in site/{csv_rel} row {row_idx} col {col}")
                            break
        except Exception as exc:
            errors.append(f"Invalid CSV in site/{csv_rel}: {exc}")

    return errors


def _without_declared_contact_email(config_text: str) -> str:
    """Drop the one declared, valid project mailbox so that any other address in site-config.json is still reported."""
    try:
        email = _validate_contact_email(str(json.loads(config_text).get("contact_email") or ""))
    except (ValueError, AttributeError):
        return config_text
    return config_text.replace(f'"{email}"', '""') if email else config_text


def scan_privacy_and_hygiene(root_dir: Path, *, files: list[Path] | None = None) -> list[str]:
    """Scan public repository files for personal paths, private IPs, secrets, emails, or GPU models (redacted in logs)."""
    findings: list[str] = []
    if files is None:
        targets: list[Path] = []
        for p in sorted(root_dir.rglob("*")):
            if not p.is_file():
                continue
            parts = set(p.relative_to(root_dir).parts)
            if ".git" in parts or "__pycache__" in parts or ".venv" in parts:
                continue
            targets.append(p)
    else:
        targets = files

    for p in targets:
        rel = p.relative_to(root_dir).as_posix()
        # Skip scanning regex literals inside the scanner module itself and negative privacy tests
        if rel in ("src/traceproof/release.py", "tests/test_release.py"):
            continue
        if p.suffix.lower() not in TEXT_SCAN_SUFFIXES:
            # Fail closed: a file the scanner cannot read must not be published (fonts are pinned by SHA-256 instead).
            if not any(rel.endswith(f"/{font}") for font in FONT_SHA256):
                findings.append(f"Privacy/hygiene violation (unscannable_file_type) in {rel}: {p.suffix!r}")
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if rel in ("site/site-config.json", "src/traceproof/web/site-config.json"):
            text = _without_declared_contact_email(text)
        for label, pat in PRIVACY_PATTERNS:
            m = pat.search(text)
            if m:
                snippet = f"<redacted:len={len(m.group(0))}>" if label in ("api_secret_token", "private_key_block", "personal_email") else repr(m.group(0)[:40])
                findings.append(f"Privacy/hygiene violation ({label}) in {rel}: {snippet}")
    return findings


def check_repo_hygiene(repo_root: Path) -> dict[str, Any]:
    """Run full CI hygiene check: site AppSec + UI sync + JSON/JSONL/CSV + vocab/gold JSON + public privacy scan."""
    errors: list[str] = []
    errors.extend(scan_site_appsec_and_data(repo_root / "site"))
    errors.extend(check_site_ui_sync(repo_root / "site", web_dir=repo_root / "src" / "traceproof" / "web"))

    vocab_p = repo_root / "vocab" / "vocab_v1.json"
    if not vocab_p.is_file():
        errors.append("Missing vocab/vocab_v1.json")
    else:
        try:
            vdata = json.loads(vocab_p.read_text(encoding="utf-8"))
            if not isinstance(vdata.get("substances"), list) or not vdata.get("enums"):
                errors.append("Invalid vocab/vocab_v1.json structure")
        except Exception as exc:
            errors.append(f"Invalid JSON in vocab/vocab_v1.json: {exc}")

    for gold_rel in ("benchmarks/gold_set_v01.json", "benchmarks/gold_set_v02.json"):
        gold_p = repo_root / gold_rel
        if not gold_p.is_file():
            errors.append(f"Missing {gold_rel}")
        else:
            try:
                gdoc = load_gold_set(gold_p)
                if len(gdoc["records"]) < 60:
                    errors.append(f"{gold_rel} too small: {len(gdoc['records'])}")
            except Exception as exc:
                errors.append(f"Invalid Gold Set JSON ({gold_rel}): {exc}")

    public_files: list[Path] = []
    for rel_dir in PUBLIC_REPO_DIRS:
        d = repo_root / rel_dir
        if d.is_dir():
            for p in sorted(d.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                    public_files.append(p)
    for rel_file in PUBLIC_REPO_FILES:
        f = repo_root / rel_file
        if f.is_file():
            public_files.append(f)

    errors.extend(scan_privacy_and_hygiene(repo_root, files=public_files))
    return {
        "checked_public_files": len(public_files),
        "passed": len(errors) == 0,
        "errors": errors,
    }


def _git_tracked_files(repo_root: Path) -> frozenset[str] | None:
    """Return POSIX paths tracked by git, or None when repo_root is not a git checkout (e.g. an exported copy)."""
    if not (repo_root / ".git").exists():
        return None
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        proc = subprocess.run(["git", "-C", str(repo_root), "ls-files", "-z"], capture_output=True, env=env)
    except OSError as exc:
        raise RuntimeError(f"Cannot list git-tracked files for the public export: {exc}") from exc
    if proc.returncode != 0:
        raise RuntimeError(
            "Cannot list git-tracked files for the public export: " + proc.stderr.decode("utf-8", "replace").strip()
        )
    return frozenset(name for name in proc.stdout.decode("utf-8").split("\0") if name)


def _copy_clean_tree(repo_root: Path, rel_dir: str, dst_root: Path, tracked: frozenset[str] | None) -> tuple[int, list[str]]:
    """Copy one public directory; with a tracked set, leave untracked local files out and report them."""
    src_dir = repo_root / rel_dir
    skipped: list[str] = []
    count = 0
    for p in sorted(src_dir.rglob("*")):
        rel = p.relative_to(src_dir)
        if "__pycache__" in rel.parts or p.suffix == ".pyc":
            continue
        if p.is_file():
            repo_rel = p.relative_to(repo_root).as_posix()
            if tracked is not None and repo_rel not in tracked:
                skipped.append(repo_rel)
                continue
            target = dst_root / repo_rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
            count += 1
    return count, skipped


def _replace_placeholder_urls(public_dir: Path, repo_url: str, site_url: str) -> int:
    changed = 0
    for rel in URL_REPLACE_RELPATHS:
        p = public_dir / rel
        if not p.is_file():
            continue
        orig = p.read_text(encoding="utf-8")
        updated = orig
        if repo_url != DEFAULT_PLACEHOLDER_REPO_URL:
            updated = updated.replace(DEFAULT_PLACEHOLDER_REPO_URL, repo_url)
        if site_url != DEFAULT_PLACEHOLDER_SITE_URL:
            updated = updated.replace(DEFAULT_PLACEHOLDER_SITE_URL, site_url)
        if updated != orig:
            p.write_text(updated, encoding="utf-8", newline="\n")
            changed += 1
    return changed


def _write_site_config_and_funding(
    public_dir: Path,
    *,
    repo_url: str,
    x_url: str,
    linkedin_url: str,
    bluesky_url: str,
    sponsors_url: str,
    contact_email: str = "",
    maintainer: str = "",
) -> int:
    """Write validated site-config.json synchronously to both src/traceproof/web/ and site/, plus .github/FUNDING.yml."""
    cfg_obj = {
        "repo_url": repo_url,
        "contact_email": contact_email,
        "maintainer": maintainer,
        "sponsors_url": sponsors_url,
        "profiles": {
            "github": repo_url,
            "x": x_url,
            "linkedin": linkedin_url,
            "bluesky": bluesky_url,
        },
    }
    cfg_txt = json.dumps(cfg_obj, ensure_ascii=False, indent=2) + "\n"
    updated = 0
    for rel in ("src/traceproof/web/site-config.json", "site/site-config.json"):
        p = public_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        prev = p.read_text(encoding="utf-8") if p.is_file() else ""
        if prev != cfg_txt:
            p.write_text(cfg_txt, encoding="utf-8", newline="\n")
            updated += 1

    funding_p = public_dir / ".github" / "FUNDING.yml"
    funding_p.parent.mkdir(parents=True, exist_ok=True)
    if sponsors_url:
        handle = urllib.parse.urlsplit(sponsors_url).path.rstrip("/").split("/")[-1]
        funding_txt = (
            "# GitHub Sponsors configuration for TraceProof.\n"
            "# Independence policy: 100% open access forever; 0% funding from chemical or plastics\n"
            "# manufacturers and industry lobbying groups.\n"
            f"github: [{handle}]\n"
        )
    else:
        funding_txt = FUNDING_YML_TEMPLATE
    prev_f = funding_p.read_text(encoding="utf-8") if funding_p.is_file() else ""
    if prev_f != funding_txt:
        funding_p.write_text(funding_txt, encoding="utf-8", newline="\n")
        updated += 1
    return updated


def build_public_repo(
    repo_root: Path,
    out_dir: Path,
    *,
    repo_url: str = DEFAULT_PLACEHOLDER_REPO_URL,
    site_url: str = DEFAULT_PLACEHOLDER_SITE_URL,
    x_url: str = "",
    linkedin_url: str = "",
    bluesky_url: str = "",
    sponsors_url: str = "",
    contact_email: str = "",
    maintainer: str = "",
    run_checks: bool = True,
    final: bool = False,
) -> dict[str, Any]:
    """Export a 100% clean public repository tree via temporary staging (atomic swap, zero .pyc, protects .git)."""
    repo_url = _validate_profile_url("repo", repo_url, forbid_placeholder=final, allow_empty=False)
    site_url = _validate_https_url(site_url, "site_url", forbid_placeholder=final)
    x_url = _validate_profile_url("x", x_url, forbid_placeholder=final, allow_empty=True)
    linkedin_url = _validate_profile_url("linkedin", linkedin_url, forbid_placeholder=final, allow_empty=True)
    bluesky_url = _validate_profile_url("bluesky", bluesky_url, forbid_placeholder=final, allow_empty=True)
    sponsors_url = _validate_profile_url("sponsors", sponsors_url, forbid_placeholder=final, allow_empty=True)
    contact_email = _validate_contact_email(contact_email, forbid_placeholder=final)
    maintainer = _validate_maintainer(maintainer)

    if (out_dir / ".git").exists():
        raise RuntimeError(f"Refusing to overwrite directory containing a .git repository: {out_dir}")

    out_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = out_dir.parent / f".staging_{out_dir.name}"
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    try:
        copied = 0
        skipped_untracked: list[str] = []
        tracked = _git_tracked_files(repo_root)
        for rel_dir in PUBLIC_REPO_DIRS:
            src_d = repo_root / rel_dir
            if not src_d.is_dir():
                raise FileNotFoundError(f"Missing required public directory: {src_d}")
            n_copied, n_skipped = _copy_clean_tree(repo_root, rel_dir, staging_dir, tracked)
            copied += n_copied
            skipped_untracked.extend(n_skipped)

        for rel_file in PUBLIC_REPO_FILES:
            src_f = repo_root / rel_file
            if not src_f.is_file():
                raise FileNotFoundError(f"Missing required public file: {src_f}")
            dst_f = staging_dir / rel_file
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_f, dst_f)
            copied += 1

        (staging_dir / ".gitignore").write_text(PUBLIC_REPO_GITIGNORE, encoding="utf-8", newline="\n")
        copied += 1

        urls_updated = _replace_placeholder_urls(staging_dir, repo_url, site_url)
        urls_updated += _write_site_config_and_funding(
            staging_dir,
            repo_url=repo_url,
            x_url=x_url,
            linkedin_url=linkedin_url,
            bluesky_url=bluesky_url,
            sponsors_url=sponsors_url,
            contact_email=contact_email,
            maintainer=maintainer,
        )

        hygiene_errors = (
            scan_privacy_and_hygiene(staging_dir)
            + scan_site_appsec_and_data(staging_dir / "site")
            + check_site_ui_sync(staging_dir / "site", web_dir=staging_dir / "src" / "traceproof" / "web")
        )
        if hygiene_errors:
            raise RuntimeError("Public repo hygiene verification failed:\n" + "\n".join(hygiene_errors))

        sub_checks: dict[str, Any] = {"ran": False}
        if run_checks:
            env = dict(os.environ)
            env["PYTHONPATH"] = str((staging_dir / "src").resolve())
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            sub_kwargs: dict[str, Any] = {
                "cwd": str(staging_dir.resolve()),
                "env": env,
                "capture_output": True,
                "text": True,
            }
            if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW"):
                sub_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

            proc_u = subprocess.run(
                [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
                **sub_kwargs,
            )
            if proc_u.returncode != 0:
                raise RuntimeError(f"Exported public_repo unit tests FAILED:\n{proc_u.stdout}\n{proc_u.stderr}")

            proc_b1 = subprocess.run(
                [sys.executable, "-B", "-m", "traceproof", "benchmark", "--gold-set", "benchmarks/gold_set_v01.json"],
                **sub_kwargs,
            )
            if proc_b1.returncode != 0:
                raise RuntimeError(f"Exported public_repo Gold Set v0.1 benchmark FAILED:\n{proc_b1.stdout}\n{proc_b1.stderr}")

            proc_b2 = subprocess.run(
                [sys.executable, "-B", "-m", "traceproof", "benchmark", "--gold-set", "benchmarks/gold_set_v02.json"],
                **sub_kwargs,
            )
            if proc_b2.returncode != 0:
                raise RuntimeError(f"Exported public_repo Gold Set v0.2 benchmark FAILED:\n{proc_b2.stdout}\n{proc_b2.stderr}")

            for pc in list(staging_dir.rglob("__pycache__")):
                if pc.is_dir():
                    shutil.rmtree(pc)
            leftover_pyc = list(staging_dir.rglob("*.pyc"))
            if leftover_pyc:
                raise RuntimeError(f"Bytecode files leaked into exported public_repo: {leftover_pyc}")

            sub_checks = {
                "ran": True,
                "unittest_returncode": proc_u.returncode,
                "benchmark_returncode": 0,
                "benchmark_v01_returncode": proc_b1.returncode,
                "benchmark_v02_returncode": proc_b2.returncode,
                "pyc_files_remaining": 0,
            }

        if out_dir.exists():
            shutil.rmtree(out_dir)
        staging_dir.rename(out_dir)
    except Exception:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    return {
        "public_repo_dir": str(out_dir),
        "files_exported": copied,
        "skipped_untracked": skipped_untracked,
        "files_url_updated": urls_updated,
        "privacy_and_appsec_errors": 0,
        "sub_checks": sub_checks,
    }


def _csv_schema_fields(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, [])
    int_cols = {"pub_year", "para_index"}
    num_cols = {"quote_iou"}
    bool_cols = {"has_correction", "is_author_manuscript", "is_mixture", "in_verified_only"}
    fields: list[dict[str, str]] = []
    for col in header:
        if col in int_cols:
            ftype = "integer"
        elif col in num_cols:
            ftype = "number"
        elif col in bool_cols:
            ftype = "boolean"
        else:
            ftype = "string"
        fields.append({"name": col, "type": ftype})
    return fields


def _build_dataset_license_notice(version: str) -> str:
    return f"""Creative Commons Attribution 4.0 International (CC-BY 4.0)

TraceProof Open Evidence Dataset for PFAS Replacements & Microplastics ({version})

The structured data exports (`traceproof_edges.jsonl`, `traceproof_edges.csv`,
`traceproof_rollup.csv`, `atlas.json`, `metadata.json`), closed vocabulary
(`vocab_v1.json`), and frozen Gold Set benchmarks (`gold_set_v01.json`,
`gold_set_v02.json`) in this Zenodo archival snapshot are licensed under the
Creative Commons Attribution 4.0 International License (CC-BY 4.0):
https://creativecommons.org/licenses/by/4.0/

Verbatim quotes embedded in these data exports originate exclusively from
primary open-access scientific articles licensed under CC-BY or CC0 in
Europe PMC. Every exported row retains full source attribution (authors,
publication year, title, journal, DOI, Europe PMC PMCID, and original article
license). Users redistributing or citing exported quotes must preserve upstream
attribution to the original study authors.

Note: TraceProof software source code is published separately in the project
GitHub repository under the MIT License (with bundled web fonts under SIL OFL 1.1).
"""


def _build_dataset_citation_cff(version: str, repo_url: str, site_url: str) -> str:
    return f"""cff-version: 1.2.0
message: "If you use this TraceProof dataset snapshot, please cite both this Zenodo dataset and the underlying CC-BY/CC0 Europe PMC primary studies."
title: "TraceProof Open Evidence Dataset for PFAS Replacements & Microplastics"
type: dataset
version: "{version}"
date-released: "{DEFAULT_RELEASE_DATE}"
license: CC-BY-4.0
repository-code: "{repo_url}"
url: "{site_url}"
abstract: >-
  Frozen open-access evidence snapshot from TraceProof ({version}), containing
  character-verified verbatim primary toxicology quotes from CC-BY and CC0
  Europe PMC studies under blind dual-model consensus (note: structured fields
  such as dose_a and direction/tier classifications are AI-extracted and subject
  to human review), plus the frozen Gold Set v0.1 and expanded Gold Set v0.2
  benchmarks and closed vocabulary vocab_v1.json.
keywords:
  - PFAS
  - regrettable substitutions
  - microplastics
  - nanoplastics
  - toxicology
  - open science
  - evidence synthesis
  - Europe PMC
authors:
  - name: "TraceProof Contributors"
"""


def build_zenodo_package(
    repo_root: Path,
    out_dir: Path,
    *,
    version: str = DEFAULT_RELEASE_VERSION,
    repo_url: str = DEFAULT_PLACEHOLDER_REPO_URL,
    site_url: str = DEFAULT_PLACEHOLDER_SITE_URL,
    final: bool = False,
) -> dict[str, Any]:
    """Generate frozen Zenodo v0.2 archival bundle (.zenodo.json, datapackage.json, dataset CITATION.cff, ZIP, SHA256SUMS.txt)."""
    repo_url = _validate_profile_url("repo", repo_url, forbid_placeholder=final, allow_empty=False)
    site_url = _validate_https_url(site_url, "site_url", forbid_placeholder=final)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files_dir = out_dir / "files"
    files_dir.mkdir(parents=True, exist_ok=True)

    staged_specs: list[tuple[Path, str, str, str, str]] = [
        (repo_root / "site/data/traceproof_edges.jsonl", "traceproof_edges.jsonl", "traceproof-edges-jsonl", "jsonl", "application/x-ndjson"),
        (repo_root / "site/data/traceproof_edges.csv", "traceproof_edges.csv", "traceproof-edges-csv", "csv", "text/csv"),
        (repo_root / "site/data/traceproof_rollup.csv", "traceproof_rollup.csv", "traceproof-rollup-csv", "csv", "text/csv"),
        (repo_root / "site/data/atlas.json", "atlas.json", "traceproof-atlas-json", "json", "application/json"),
        (repo_root / "site/data/metadata.json", "metadata.json", "traceproof-metadata-json", "json", "application/json"),
        (repo_root / "benchmarks/gold_set_v01.json", "gold_set_v01.json", "traceproof-gold-set-v01", "json", "application/json"),
        (repo_root / "benchmarks/gold_set_v02.json", "gold_set_v02.json", "traceproof-gold-set-v02", "json", "application/json"),
        (repo_root / "vocab/vocab_v1.json", "vocab_v1.json", "traceproof-vocab-v1", "json", "application/json"),
    ]
    doc_specs: list[tuple[Path, str]] = [
        (repo_root / "CORRECTIONS.md", "CORRECTIONS.md"),
    ]

    resources: list[dict[str, Any]] = []
    for src_p, dst_name, res_name, fmt, mediatype in staged_specs:
        if not src_p.is_file():
            raise FileNotFoundError(f"Missing required Zenodo data source: {src_p}")
        dst_p = files_dir / dst_name
        shutil.copy2(src_p, dst_p)
        if dst_name in ("atlas.json", "metadata.json", "traceproof_edges.jsonl", "traceproof_edges.csv"):
            txt = dst_p.read_text(encoding="utf-8")
            updated = txt
            if repo_url != DEFAULT_PLACEHOLDER_REPO_URL:
                updated = updated.replace(DEFAULT_PLACEHOLDER_REPO_URL, repo_url)
            if site_url != DEFAULT_PLACEHOLDER_SITE_URL:
                updated = updated.replace(DEFAULT_PLACEHOLDER_SITE_URL, site_url)
            if updated != txt:
                dst_p.write_text(updated, encoding="utf-8", newline="\n")

        res: dict[str, Any] = {
            "name": res_name,
            "path": f"files/{dst_name}",
            "profile": "tabular-data-resource" if fmt == "csv" else "data-resource",
            "format": fmt,
            "mediatype": mediatype,
            "encoding": "utf-8",
            "bytes": dst_p.stat().st_size,
            "hash": f"sha256:{sha256_file(dst_p)}",
        }
        if fmt == "csv":
            schema_obj: dict[str, Any] = {"fields": _csv_schema_fields(dst_p)}
            if dst_name == "traceproof_edges.csv":
                schema_obj["primaryKey"] = "edge_id"
            res["schema"] = schema_obj
        resources.append(res)

    for src_p, dst_name in doc_specs:
        if not src_p.is_file():
            raise FileNotFoundError(f"Missing required Zenodo doc file: {src_p}")
        shutil.copy2(src_p, files_dir / dst_name)

    (files_dir / "LICENSE").write_text(
        _build_dataset_license_notice(version),
        encoding="utf-8",
        newline="\n",
    )
    (files_dir / "CITATION.cff").write_text(
        _build_dataset_citation_cff(version, repo_url, site_url),
        encoding="utf-8",
        newline="\n",
    )

    meta_json = json.loads((files_dir / "metadata.json").read_text(encoding="utf-8"))
    summary = meta_json.get("summary")
    if not isinstance(summary, dict):
        raise ValueError("site/data/metadata.json is missing required 'summary' object")

    def _req_int(key: str) -> int:
        if key not in summary or summary[key] is None:
            raise ValueError(f"site/data/metadata.json summary missing required key: {key}")
        return int(summary[key])

    verified_n = _req_int("verified_count")
    audit_only_n = _req_int("audit_only_count")
    consensus_n = _req_int("consensus_records")
    disputed_n = _req_int("disputed_count")
    unique_studies_n = _req_int("unique_consensus_studies")
    unique_substances_n = _req_int("unique_substances_with_consensus")
    h2h_n = _req_int("head_to_head_papers")
    total_exported_rows = consensus_n + disputed_n

    zenodo_meta = {
        "title": f"TraceProof Open Evidence Dataset for PFAS Replacements & Microplastics ({version})",
        "upload_type": "dataset",
        "publication_date": DEFAULT_RELEASE_DATE,
        "version": version,
        "access_right": "open",
        "license": "cc-by-4.0",
        "language": "eng",
        "creators": [
            {"name": "TraceProof Contributors"},
        ],
        "description": (
            f"Frozen open-access evidence snapshot from TraceProof ({version}). "
            f"The primary edge tables (traceproof_edges.csv and traceproof_edges.jsonl) contain {total_exported_rows} total rows: "
            f"{consensus_n} confirmed blind dual-model consensus records ({verified_n} VERIFIED_CONSENSUS + "
            f"{audit_only_n} CONSENSUS_AUDIT_ONLY) across {unique_studies_n} unique Europe PMC "
            f"CC-BY/CC0 studies and {unique_substances_n} substances (including "
            f"{h2h_n} direct head-to-head Replacement vs. Legacy PFAS studies), "
            f"plus {disputed_n} explicitly flagged DISPUTED records (model direction disagreement — filter on status != 'DISPUTED' "
            "for consensus-only analyses). Also includes the frozen Gold Set v0.1 and expanded Gold Set v0.2 benchmarks and "
            "closed vocabulary vocab_v1.json. "
            "Zero AI-written narrative prose: every row preserves a deterministically character-verified verbatim primary "
            "Results quote, stable edge_id, and full per-record CC-BY/CC0 source attribution, while structured fields "
            "(dose_a, direction, evidence_tier, organism_group, endpoint_category) are AI-extracted from the cited paragraph "
            "and may contain inaccuracies pending external toxicological review. Invariant: no_observed_effect != safe."
        ),
        "keywords": [
            "PFAS",
            "PFAS replacements",
            "regrettable substitutions",
            "microplastics",
            "nanoplastics",
            "toxicology",
            "open science",
            "Europe PMC",
            "evidence synthesis",
        ],
        "related_identifiers": [
            {
                "identifier": repo_url,
                "relation": "isDerivedFrom",
                "resource_type": "software",
            },
            {
                "identifier": site_url,
                "relation": "isSupplementTo",
                "resource_type": "other",
            },
        ],
        "notes": (
            "Dataset exports, vocabulary, and Gold Set benchmark are licensed under CC-BY-4.0 with full attribution "
            "to underlying CC-BY/CC0 Europe PMC primary studies. Source code is licensed separately under MIT."
        ),
    }
    zenodo_path = out_dir / ".zenodo.json"
    zenodo_path.write_text(json.dumps(zenodo_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    datapackage = {
        "profile": "data-package",
        "name": "traceproof-evidence-v0-2",
        "title": f"TraceProof Open Evidence Atlas Dataset ({version})",
        "version": version,
        "homepage": site_url,
        "licenses": [
            {
                "name": "CC-BY-4.0",
                "title": "Creative Commons Attribution 4.0 International",
                "path": "https://creativecommons.org/licenses/by/4.0/",
            }
        ],
        "sources": [
            {
                "title": "Europe PMC Open Access Subset (CC-BY / CC0, MED)",
                "path": "https://europepmc.org/",
            }
        ],
        "contributors": [
            {"title": "TraceProof Contributors", "role": "author"},
        ],
        "keywords": zenodo_meta["keywords"],
        "resources": resources,
    }
    dp_path = out_dir / "datapackage.json"
    dp_path.write_text(json.dumps(datapackage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    zip_path = out_dir / ZENODO_ZIP_NAME
    zip_entries: list[tuple[Path, str]] = [
        (zenodo_path, ".zenodo.json"),
        (dp_path, "datapackage.json"),
    ]
    for p in sorted(files_dir.iterdir()):
        if p.is_file():
            zip_entries.append((p, f"files/{p.name}"))

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src_p, arcname in zip_entries:
            zinfo = zipfile.ZipInfo(filename=arcname, date_time=DETERMINISTIC_ZIP_DT)
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zinfo.external_attr = 0o644 << 16
            zf.writestr(zinfo, src_p.read_bytes())

    checksum_targets: list[tuple[Path, str]] = [
        (zenodo_path, ".zenodo.json"),
        (dp_path, "datapackage.json"),
        (zip_path, ZENODO_ZIP_NAME),
    ]
    for p in sorted(files_dir.iterdir()):
        if p.is_file():
            checksum_targets.append((p, f"files/{p.name}"))

    sums_lines = [f"{sha256_file(p)}  {rel}" for p, rel in checksum_targets]
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")

    return {
        "zenodo_dir": str(out_dir),
        "zip_path": str(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "zip_sha256": sha256_file(zip_path),
        "resources_count": len(resources),
        "checksum_entries": len(sums_lines),
    }


def package_release(
    repo_root: Path,
    out_dir: Path,
    *,
    version: str = DEFAULT_RELEASE_VERSION,
    repo_url: str = DEFAULT_PLACEHOLDER_REPO_URL,
    site_url: str = DEFAULT_PLACEHOLDER_SITE_URL,
    x_url: str = "",
    linkedin_url: str = "",
    bluesky_url: str = "",
    sponsors_url: str = "",
    contact_email: str = "",
    maintainer: str = "",
    run_checks: bool = True,
    final: bool = False,
) -> dict[str, Any]:
    """Build both clean public_repo/ and zenodo_v0.2/ archival package under out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pub_res = build_public_repo(
        repo_root,
        out_dir / "public_repo",
        repo_url=repo_url,
        site_url=site_url,
        x_url=x_url,
        linkedin_url=linkedin_url,
        bluesky_url=bluesky_url,
        sponsors_url=sponsors_url,
        contact_email=contact_email,
        maintainer=maintainer,
        run_checks=run_checks,
        final=final,
    )
    zen_res = build_zenodo_package(
        repo_root,
        out_dir / ZENODO_DIR_NAME,
        version=version,
        repo_url=repo_url,
        site_url=site_url,
        final=final,
    )
    return {
        "version": version,
        "repo_url": repo_url,
        "site_url": site_url,
        "final": final,
        "public_repo": pub_res,
        "zenodo": zen_res,
    }
