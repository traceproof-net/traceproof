"""Deterministic JATS XML parser (jats-canon-v1), text sanitizer, and D1/D2 gates."""

from __future__ import annotations

import hashlib
import re
import unicodedata
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .vocab import Vocab

SCHEMA_VERSION = "0.2.0"
VALIDATOR_VERSION = "2.0.0"
NORMALIZER_VERSION = "jats-canon-v1"
MAX_XML_BYTES = 25 * 1024 * 1024  # 25 MB hard limit
PMCID_STRICT_RE = re.compile(r"^PMC\d+$")
EPMC_BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
USER_AGENT = "TraceProof/0.1 (open-science toxicology evidence graph; polite 1 req/s)"

ALLOWED_API_LICENSES = frozenset({"cc by", "cc0"})
ALLOWED_EXTRACT_SCOPES = frozenset({"toxicity_or_health", "toxicokinetics_bioaccumulation"})
FORBIDDEN_LICENSE_TOKENS = (
    "by-nc",
    "by-nd",
    "by-sa",
    "sharealike",
    "share-alike",
    "share alike",
    "noncommercial",
    "non-commercial",
    "non commercial",
    "noderivatives",
    "no-derivatives",
    "no derivatives",
    "all rights reserved",
)
POSITIVE_LICENSE_PATTERNS = (
    re.compile(r"creativecommons\.org/licenses/by/(?:[0-9.]+/?)?(?![-\w]*(?:nc|nd|sa))", re.I),
    re.compile(r"creativecommons\.org/publicdomain/zero/", re.I),
    re.compile(r"\bcc[\s-]*by(?:\s+[0-9.]+)?\b(?![-\s]*(?:nc|nd|sa))", re.I),
    re.compile(r"\bcreative\s+commons\s+attribution(?:\s+[0-9.]+)?\b(?!.*(?:non[-\s]?commercial|no[-\s]?derivatives|share[-\s]?alike))", re.I),
    re.compile(r"\bcc0\b", re.I),
)
EHP_PUBLIC_DOMAIN_RE = re.compile(r"all\s+content\s+is\s+public\s+domain\s+unless\s+otherwise\s+noted", re.I)
THIRD_PARTY_CAVEAT_RE = re.compile(r"third[\s-]+party\s+material|unless\s+(?:otherwise|indicated)\s+noted", re.I)

REJECT_PUBTYPES_RE = re.compile(
    r"\b(retracted\s+publication|retraction\s+of\s+publication|partial\s+retraction|"
    r"retraction\s+notice|expression\s+of\s+concern|published\s+erratum|corrigendum|"
    r"review-article|review)\b",
    re.I,
)
REJECT_TITLE_REVIEW_RE = re.compile(
    r"\b(?:systematic\s+review|scoping\s+review|umbrella\s+review|"
    r"meta-?analysis|narrative\s+review|literature\s+review)\b",
    re.I,
)
CORRECTION_TYPE_RE = re.compile(r"\b(erratum\s+in|corrigendum|correction-forward)\b", re.I)
RETRACTION_CORR_RE = re.compile(r"\b(retraction\s+in|retracted|partial\s+retraction|expression\s+of\s+concern)\b", re.I)

FLOAT_SKIP_TAGS = frozenset({"table-wrap", "fig", "disp-formula", "supplementary-material", "fn", "caption"})
MATHML_SKIP_TAGS = frozenset({"annotation", "annotation-xml"})
SKIP_SEC_TYPES = frozenset({
    "supplementary-material",
    "ack",
    "fn-group",
    "ref-list",
    "coi-statement",
    "glossary",
    "associated-data",
    "contrib-info",
    "data-availability",
    "funding-statement",
    "intro",
    "introduction",
    "discussion",
    "conclusions",
    "conclusion",
})

METHODS_SEC_TYPES = frozenset({"methods", "materials", "materials-methods", "materials|methods", "methods|materials"})
METHODS_TITLE_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?(?:materials?\s+and\s+methods?|methods?|methodology|"
    r"experimental(?:\s+(?:section|design|procedures?|methods?|materials?))?)\s*:?\s*$",
    re.I,
)
RD_TITLE_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?(?:results?\s*(?:and|&|/)\s*discussions?)\s*:?\s*$",
    re.I,
)
RESULTS_TITLE_RE = re.compile(
    r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?(?:results?|findings?|experimental\s+results?)\s*:?\s*$",
    re.I,
)
RD_SKIP_SUBSEC_RE = re.compile(
    r"\b(limitations?|implications?|environmental\s+implications?|comparison\s+with|"
    r"perspectives?|future\s+(?:work|research|directions?)|uncertaint(?:y|ies)|"
    r"sensitivity\s+analysis|conclusions?)\b",
    re.I,
)


DOSE_OR_STAT_RE = re.compile(
    r"[=<>%]|\b(?:mg|ug|\u03bcg|ng|pg|kg|g/L|g/mL|mg/L|mg/kg|ng/mL|ng/L|mM|\u03bcM|uM|nM|ppm|ppb|days?|weeks?|hours?|months?|doses?|n\s*=|p\s*[=<>])\b",
    re.I,
)

BIBR_SENTINEL = "\ue000BIBR\ue001"
UNICODE_MAP = str.maketrans({
    "\u00b5": "\u03bc",  # micro sign -> Greek mu
    "\u00a0": " ",
    "\u2009": " ",
    "\u202f": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\u200a": " ",
    "\u200b": "",
    "\u200c": "",
    "\u200d": "",
    "\ufeff": "",
    "\u00ad": "",
    "\u2013": "-",
    "\u2014": "-",
    "\u2212": "-",
    "\u2010": "-",
    "\u2011": "-",
    "\u2018": "'",
    "\u2019": "'",
    "\u2032": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
})
MULTI_CHAR_REPLACEMENTS = (
    ("\u2265", ">="),
    ("\u2264", "<="),
    ("\u00d7", "x"),
    ("\u00b1", "+/-"),
    ("\u00b0", "deg"),
)

ABBREV_PROTECT_RE = re.compile(
    r"\b(?:et\s+al|Fig|Figs|Eq|Eqs|Tab|Ref|Refs|vs|Dr|Mr|Mrs|Ms|Prof|St|No|Vol|"
    r"approx|ca|sp|spp|var|subsp|e\.g|i\.e|[A-Z])\.$"
)


def _local(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def validate_pmcid(pmcid: str) -> str:
    """Enforce strict ^PMC\\d+$ format before any filesystem or URL path operation."""
    if not isinstance(pmcid, str) or not PMCID_STRICT_RE.fullmatch(pmcid):
        raise ValueError(f"Invalid PMCID (must match ^PMC\\d+$): {pmcid!r}")
    return pmcid


def strip_control_and_bidi(text: str) -> str:
    """Remove Unicode Cc/Cf control and bidi-override characters (incl. U+202E, U+2066-U+2069), keeping \\t\\r\\n."""
    return "".join(
        ch
        for ch in text
        if ch in ("\t", "\r", "\n") or unicodedata.category(ch) not in ("Cc", "Cf")
    )


def normalize_text(text: str) -> str:
    """Deterministic jats-canon-v1 Unicode, control/bidi, and whitespace normalizer."""
    out = strip_control_and_bidi(text.translate(UNICODE_MAP))
    for src, dst in MULTI_CHAR_REPLACEMENTS:
        out = out.replace(src, dst)
    out = re.sub(r"(\d)(?=\u03bc[A-Za-z])", r"\1 ", out)
    out = re.sub(r"[ \t\r\n]+", " ", out).strip()
    out = re.sub(r"\s+([,.;:?!])", r"\1", out)
    out = re.sub(r"\(\s*\)", "", out)
    out = re.sub(r"\[\s*\]", "", out)
    out = re.sub(r"[ \t]{2,}", " ", out).strip()
    return out


def read_xml_bounded(xml_path: Path, max_bytes: int = MAX_XML_BYTES) -> bytes:
    """Safely read an XML file from disk after checking its size against max_bytes."""
    size = xml_path.stat().st_size
    if size > max_bytes:
        raise ValueError(f"XML file {xml_path.name} exceeds {max_bytes} byte limit ({size} bytes)")
    return xml_path.read_bytes()



def _find_boundary_matches(needle: str, haystack: str) -> list[int]:
    """Find occurrences of needle in haystack enforcing word boundaries at alphanumeric edges."""
    prefix = r"(?<![A-Za-z0-9_])" if (needle and (needle[0].isalnum() or needle[0] == "_")) else ""
    suffix = r"(?![A-Za-z0-9_])" if (needle and (needle[-1].isalnum() or needle[-1] == "_")) else ""
    pat = re.compile(prefix + re.escape(needle) + suffix)
    return [m.start() for m in pat.finditer(haystack)]


# ---------------------------------------------------------------------------
# Vocabulary loader and deterministic alias matcher

@dataclass
class CanonicalParagraph:
    para_index: int
    section_origin: str
    sec_path: str
    text: str
    canonical_sha256: str
    has_bibr_xref: bool
    bibr_sentence_spans: list[tuple[int, int]] = field(default_factory=list)


@dataclass
class ParsedPaper:
    pmcid: str
    doi: str | None
    pmid: str | None
    pub_year: int | None
    journal: str | None
    title: str
    abstract_text: str
    xml_sha256: str
    article_type: str | None
    license_api: str
    license_xml_flag: str
    license_ok: bool
    license_reason: str
    retraction_ok: bool
    retraction_reason: str
    has_correction: bool
    is_author_manuscript: bool
    paragraphs: list[CanonicalParagraph]
    detected_substances: list[str]
    detected_comparators: list[str]
    sieve_status: str  # PASS | REJECT_MALFORMED_XML | REJECT_LICENSE | REJECT_RETRACTION_OR_TYPE | SKIP_NO_RESULTS | SKIP_NO_TARGET_SUBSTANCE
    all_xml_substances: list[str] = field(default_factory=list)
    all_xml_comparators: list[str] = field(default_factory=list)
    whole_doc_text: str = ""


def _serialize_mathml(elem: ET.Element) -> str:
    """Extract readable linear text from <mml:math>, skipping <annotation> and preserving <mtext> spaces."""
    tag = _local(elem.tag)
    if tag in MATHML_SKIP_TAGS:
        return ""
    if tag in ("mn", "mi"):
        return (elem.text or "").strip()
    if tag == "mtext":
        return elem.text or ""
    if tag == "mo":
        op = (elem.text or "").strip()
        if op in ("=", "<", ">", "\u2264", "\u2265", "\u00b1", "+", "-", "\u2212", "\u00d7"):
            return f" {op} "
        return op
    if tag == "msup" and len(elem) >= 2:
        return f"{_serialize_mathml(elem[0])}^{_serialize_mathml(elem[1])}"
    if tag == "msub" and len(elem) >= 2:
        return f"{_serialize_mathml(elem[0])}_{_serialize_mathml(elem[1])}"
    if tag == "msubsup" and len(elem) >= 3:
        return f"{_serialize_mathml(elem[0])}_{_serialize_mathml(elem[1])}^{_serialize_mathml(elem[2])}"
    if tag == "mfrac" and len(elem) >= 2:
        return f"{_serialize_mathml(elem[0])}/{_serialize_mathml(elem[1])}"
    parts: list[str] = []
    if elem.text and elem.text.strip():
        parts.append(elem.text.strip())
    for ch in elem:
        sub = _serialize_mathml(ch)
        if sub:
            parts.append(sub)
        if ch.tail and ch.tail.strip():
            parts.append(ch.tail.strip())
    return "".join(parts)


def _is_pure_bibr_sup(elem: ET.Element) -> bool:
    """True if a <sup> element only wraps bibliographic <xref ref-type='bibr'> and range separators."""
    seps = " ,;-\u2013\u2014\u2212[]()"
    has_bibr = False
    if elem.text and elem.text.strip(seps):
        return False
    for ch in elem:
        if _local(ch.tag) == "xref" and ch.attrib.get("ref-type", "").lower() == "bibr":
            has_bibr = True
        else:
            return False
        if ch.tail and ch.tail.strip(seps):
            return False
    return has_bibr


def _serialize_sub(inner: str, prev_text: str) -> str:
    """Keep chemical/plural subscripts natural (H2O2, PP-MPS), insert '_' only for promoter-like P_FBA."""
    if not inner:
        return ""
    if re.fullmatch(r"[A-Z]{2,}", inner) and re.search(r"(?<![A-Za-z0-9])P$", prev_text):
        return f"_{inner}"
    return inner


def _serialize_inline(elem: ET.Element) -> str:
    """Recursively serialize a <p> node into linear text with BIBR sentinels and safe sup/sub/math."""
    parts: list[str] = []
    if elem.text:
        parts.append(elem.text)
    for ch in elem:
        tag = _local(ch.tag)
        if tag in FLOAT_SKIP_TAGS:
            pass  # Drop float contents, preserve ch.tail below
        elif tag == "alternatives":
            # Prefer <mml:math> over <tex-math> to avoid concatenating LaTeX + MathML
            math_child = next((c for c in ch if _local(c.tag) == "math"), None)
            if math_child is not None:
                parts.append(_serialize_mathml(math_child))
            else:
                tex_child = next((c for c in ch if _local(c.tag) == "tex-math"), None)
                if tex_child is not None:
                    parts.append("".join(tex_child.itertext()))
        elif tag == "math":
            parts.append(_serialize_mathml(ch))
        elif tag == "tex-math":
            pass  # Skip bare tex-math fallback if sibling math exists (handled via alternatives)
        elif tag == "xref" and ch.attrib.get("ref-type", "").lower() == "bibr":
            parts.append(BIBR_SENTINEL)
        elif tag == "sup":
            if _is_pure_bibr_sup(ch):
                parts.append(BIBR_SENTINEL)
            else:
                inner = _serialize_inline(ch).strip()
                if inner in ("+", "-", "\u2212"):
                    parts.append("+" if inner == "+" else "-")
                elif inner:
                    parts.append(f"^{inner}")
        elif tag == "sub":
            inner = _serialize_inline(ch).strip()
            prev_so_far = "".join(parts)
            parts.append(_serialize_sub(inner, prev_so_far))
        else:
            parts.append(_serialize_inline(ch))
        if ch.tail:
            parts.append(ch.tail)
    return "".join(parts)


def _clean_bibr_wrappers(raw: str) -> str:
    """Clean citation brackets/author-year parens around BIBR_SENTINEL without deleting doses or stats."""
    if BIBR_SENTINEL not in raw:
        return raw
    # 1. Bracketed numeric citations like [BIBR, BIBR-BIBR]
    out = re.sub(
        r"\[\s*(?:" + re.escape(BIBR_SENTINEL) + r"|[\s,;\-\u2013\u2014\u2212])+\]",
        f" {BIBR_SENTINEL} ",
        raw,
    )

    # 2. Parenthetical citations: delete whole paren ONLY if it has no doses/units/stats
    def _strip_paren(m: re.Match[str]) -> str:
        inner = m.group(1)
        if BIBR_SENTINEL not in inner:
            return m.group(0)
        if DOSE_OR_STAT_RE.search(inner):
            # Preserve dose/stat content; strip only trailing author-year + BIBR chunks
            cleaned = re.sub(r"[,;]?\s*[A-Z][A-Za-z\-]+(?:\s+et\s+al\.?)?,?\s*" + re.escape(BIBR_SENTINEL), "", inner)
            cleaned = re.sub(r"[\s,;]*" + re.escape(BIBR_SENTINEL) + r"[\s,;]*", " ", cleaned).strip(" ,;")
            return f"({cleaned}) {BIBR_SENTINEL}" if cleaned else f" {BIBR_SENTINEL} "
        return f" {BIBR_SENTINEL} "

    out = re.sub(r"\(([^()]{1,280})\)", _strip_paren, out)
    # 3. Collapse adjacent sentinels separated by commas/dashes/semicolons
    out = re.sub(
        re.escape(BIBR_SENTINEL) + r"(?:[\s,;\-\u2013\u2014\u2212]+" + re.escape(BIBR_SENTINEL) + r")+",
        BIBR_SENTINEL,
        out,
    )
    return out


def _split_sentences_with_spans(text: str) -> list[tuple[int, int]]:
    """Split text into sentence (start, end) spans, absorbing trailing BIBR_SENTINEL into the ended sentence."""
    if not text:
        return []
    spans: list[tuple[int, int]] = []
    start = 0
    n = len(text)
    i = 0
    sent_len = len(BIBR_SENTINEL)
    while i < n:
        ch = text[i]
        if ch in ".!?":
            nxt = i + 1
            while nxt < n and text[nxt] in "\"')]}":
                nxt += 1
            # Check decimal number or abbreviation BEFORE checking trailing sentinel
            prev_chunk = text[max(start, i - 18) : i + 1]
            is_decimal = i > 0 and text[i - 1].isdigit() and nxt < n and text[nxt].isdigit()
            is_abbrev = bool(ABBREV_PROTECT_RE.search(prev_chunk))

            # Absorb trailing BIBR_SENTINEL(s) immediately or after whitespace following sentence punctuation
            probe = nxt
            while True:
                ws = probe
                while ws < n and text[ws].isspace():
                    ws += 1
                if text.startswith(BIBR_SENTINEL, ws):
                    probe = ws + sent_len
                else:
                    break

            after_end = probe
            at_boundary = after_end == n or text[after_end].isspace() or probe > nxt
            if at_boundary and not is_decimal:
                after = text[after_end:].lstrip()
                next_is_lower = bool(after) and after[0].islower()
                if not (is_abbrev and (next_is_lower or (after and after[0].isdigit()))):
                    spans.append((start, after_end))
                    while after_end < n and text[after_end].isspace():
                        after_end += 1
                    start = after_end
                    i = after_end
                    continue
        i += 1
    if start < n:
        spans.append((start, n))
    return spans


def canonicalize_paragraph(p_elem: ET.Element) -> tuple[str, bool, list[tuple[int, int]]]:
    """Convert one JATS <p> into (canonical_text, has_bibr_xref, bibr_sentence_spans)."""
    raw_marked = _clean_bibr_wrappers(_serialize_inline(p_elem))
    has_bibr = BIBR_SENTINEL in raw_marked

    tmp = strip_control_and_bidi(raw_marked.translate(UNICODE_MAP))
    for src, dst in MULTI_CHAR_REPLACEMENTS:
        tmp = tmp.replace(src, dst)
    tmp = re.sub(r"[ \t\r\n]+", " ", tmp).strip()

    raw_sents = _split_sentences_with_spans(tmp)
    clean_parts: list[str] = []
    bibr_spans: list[tuple[int, int]] = []
    cursor = 0
    for s_start, s_end in raw_sents:
        seg = tmp[s_start:s_end]
        seg_has_bibr = BIBR_SENTINEL in seg
        seg_clean = normalize_text(seg.replace(BIBR_SENTINEL, " "))
        if not seg_clean:
            continue
        if clean_parts:
            cursor += 1
        seg_c_start = cursor
        clean_parts.append(seg_clean)
        cursor += len(seg_clean)
        if seg_has_bibr:
            bibr_spans.append((seg_c_start, cursor))

    final_text = " ".join(clean_parts).strip()
    return final_text, has_bibr, bibr_spans


def check_license_d1(root: ET.Element, api_license: str) -> tuple[bool, str, str]:
    """Two-layer positive allowlist + negative blocklist strictly scoped to <front><article-meta><permissions>."""
    api_norm = (api_license or "").strip().lower()
    if api_norm not in ALLOWED_API_LICENSES:
        return False, "rejected_api", f"API license {api_license!r} not in CC-BY/CC0"

    # Restrict positive license search strictly to <front><article-meta><permissions>
    front = next((e for e in root if _local(e.tag) == "front"), None)
    perm_nodes: list[ET.Element] = []
    if front is not None:
        for el in front.iter():
            if _local(el.tag) == "permissions":
                perm_nodes.append(el)

    urls: list[str] = []
    texts: list[str] = []
    for perm in perm_nodes:
        for el in perm.iter():
            tag = _local(el.tag)
            if tag == "license_ref":
                val = "".join(el.itertext()).strip()
                if val:
                    urls.append(val)
                ct = el.attrib.get("content-type", "")
                if ct:
                    texts.append(ct)
            elif tag == "license":
                for k, v in el.attrib.items():
                    if k.endswith("href") and v:
                        urls.append(v)
                texts.append(" ".join("".join(el.itertext()).split()))
                # Also collect hrefs from nested <ext-link> and <uri> inside <license>
                for desc in el.iter():
                    dtag = _local(desc.tag)
                    if dtag in ("ext-link", "uri"):
                        for k, v in desc.attrib.items():
                            if k.endswith("href") and v:
                                urls.append(v)
                        dtxt = "".join(desc.itertext()).strip()
                        if dtxt.startswith(("http://", "https://")):
                            urls.append(dtxt)

    combined_urls = " ".join(urls)
    combined_text = " ".join(texts)
    combined_all = f"{combined_urls} {combined_text}".lower()

    # Secondary negative blocklist across both URLs (incl. <ext-link>) and prose text
    for bad in FORBIDDEN_LICENSE_TOKENS:
        if bad in combined_all:
            return False, "rejected_xml_blocklist", f"XML license contains forbidden token {bad!r}"

    is_ehp_pd = bool(EHP_PUBLIC_DOMAIN_RE.search(combined_text))
    has_positive = any(p.search(combined_urls) or p.search(combined_text) for p in POSITIVE_LICENSE_PATTERNS)

    if is_ehp_pd and api_norm == "cc0":
        return True, "public_domain_unless_noted", "EHP public domain (CC0) verified"

    if has_positive:
        flag = "cc_by_third_party_caveat" if THIRD_PARTY_CAVEAT_RE.search(combined_text) else f"verified_{api_norm.replace(' ', '_')}"
        return True, flag, "API + XML <front> positive license match"

    return False, "unverified_xml_license", "XML <front><permissions> lacks positive CC-BY/CC0 confirmation"


def check_retraction_and_type_d2(
    root: ET.Element,
    source: str,
    pub_types: list[str],
    comment_corrections: list[dict[str, Any]],
    auth_man: str = "N",
    title: str = "",
) -> tuple[bool, bool, bool, str]:
    """D2 gate: MED-only, research-article, no retractions/reviews/errata-articles, flag corrections & manuscripts."""
    if (source or "").upper() != "MED":
        return False, False, False, f"Non-MED source {source!r} (preprints excluded)"

    article_type = (root.attrib.get("article-type") or "").strip().lower()
    if article_type != "research-article":
        return False, False, False, f"article-type={article_type!r} != 'research-article'"

    if title and REJECT_TITLE_REVIEW_RE.search(title):
        return False, False, False, f"Title indicates secondary review/meta-analysis: {title[:80]!r}"

    for pt in pub_types:
        if REJECT_PUBTYPES_RE.search(pt or ""):
            return False, False, False, f"Rejected pubType {pt!r}"

    has_correction = False
    for cc in comment_corrections:
        ctype = str(cc.get("type") or "")
        if RETRACTION_CORR_RE.search(ctype):
            return False, has_correction, False, f"Retraction/EoC in commentCorrectionList: {ctype!r}"
        if CORRECTION_TYPE_RE.search(ctype):
            has_correction = True

    is_manuscript = (auth_man or "N").upper() == "Y"
    for rel in root.iter():
        tag = _local(rel.tag)
        if tag == "related-article":
            rtype = (rel.attrib.get("related-article-type") or "").lower()
            if "retract" in rtype or "concern" in rtype:
                return False, has_correction, is_manuscript, f"XML related-article-type={rtype!r}"
            if "correction" in rtype or "erratum" in rtype:
                has_correction = True
            if rtype == "final-edited-article":
                is_manuscript = True
        elif tag == "article-id":
            if (rel.attrib.get("pub-id-type") or "").lower() in ("nihms", "manuscript"):
                is_manuscript = True

    return True, has_correction, is_manuscript, "OK"


def _classify_top_section(sec: ET.Element) -> tuple[str | None, str]:
    """Classify a top-level <body><sec> into ('methods'|'results'|'results_and_discussion'|None, title)."""
    sec_type = (sec.attrib.get("sec-type") or "").strip().lower()
    title_el = next((c for c in sec if _local(c.tag) == "title"), None)
    title = normalize_text("".join(title_el.itertext())) if title_el is not None else ""

    if sec_type in SKIP_SEC_TYPES:
        return None, title

    if title:
        if RD_TITLE_RE.match(title):
            return "results_and_discussion", title
        if METHODS_TITLE_RE.match(title):
            return "methods", title
        if RESULTS_TITLE_RE.match(title):
            return "results", title
        if re.match(
            r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?(?:introduction|background|discussions?|conclusions?|"
            r"acknowledg?ments?|references?|limitations?|declarations?|nomenclature|"
            r"supplementary|supporting|author\s+contributions?|funding|ethics|conflicts?)\b",
            title,
            re.I,
        ):
            return None, title

    if sec_type in METHODS_SEC_TYPES:
        return "methods", title or "Methods"
    if "result" in sec_type and "discussion" in sec_type:
        return "results_and_discussion", title or "Results and Discussion"
    if sec_type == "results":
        return "results", title or "Results"
    return None, title


def _collect_section_paragraphs(
    node: ET.Element,
    section_origin: str,
    sec_path: str,
    out: list[CanonicalParagraph],
) -> None:
    """DFS over direct <p>, <list>/<list-item>, <boxed-text>, and nested <sec> (skipping floats/R&D junk)."""
    for child in node:
        tag = _local(child.tag)
        if tag == "p":
            canon, has_bibr, bibr_spans = canonicalize_paragraph(child)
            if canon:
                out.append(
                    CanonicalParagraph(
                        para_index=len(out),
                        section_origin=section_origin,
                        sec_path=sec_path,
                        text=canon,
                        canonical_sha256=sha256_text(canon),
                        has_bibr_xref=has_bibr,
                        bibr_sentence_spans=bibr_spans,
                    )
                )
        elif tag in ("list", "list-item", "boxed-text"):
            _collect_section_paragraphs(child, section_origin, sec_path, out)
        elif tag == "sec":
            sub_title_el = next((c for c in child if _local(c.tag) == "title"), None)
            sub_title = normalize_text("".join(sub_title_el.itertext())) if sub_title_el is not None else ""
            if section_origin == "results_and_discussion" and sub_title and RD_SKIP_SUBSEC_RE.search(sub_title):
                continue
            sub_path = f"{sec_path}/{sub_title}" if sub_title else sec_path
            _collect_section_paragraphs(child, section_origin, sub_path, out)


def parse_jats_xml(xml_bytes: bytes, meta: dict[str, Any], vocab: Vocab) -> ParsedPaper:
    """Parse raw JATS XML safely (handling size limit, <!ENTITY & ET.ParseError), enforce D1/D2/D3 and 0-GPU sieve."""
    xml_sha = sha256_bytes(xml_bytes)
    pmcid = strip_control_and_bidi(str(meta.get("pmcid") or "")).strip()
    doi_raw = meta.get("doi")
    doi = strip_control_and_bidi(str(doi_raw)).strip() if doi_raw else None
    pmid_raw = meta.get("pmid")
    pmid = strip_control_and_bidi(str(pmid_raw)).strip() if pmid_raw else None
    pub_year_raw = meta.get("pubYear") or meta.get("pub_year")
    pub_year = int(pub_year_raw) if pub_year_raw and str(pub_year_raw).isdigit() else None
    journal_raw = meta.get("journal") or (meta.get("journalInfo") or {}).get("journal", {}).get("medlineAbbreviation")
    journal = strip_control_and_bidi(str(journal_raw)).strip() if journal_raw else None
    api_license = strip_control_and_bidi(str(meta.get("license") or meta.get("api_license") or "")).strip()
    fallback_title = normalize_text(str(meta.get("title") or ""))

    if len(xml_bytes) > MAX_XML_BYTES:
        return ParsedPaper(
            pmcid=pmcid, doi=doi, pmid=pmid, pub_year=pub_year, journal=journal,
            title=fallback_title, abstract_text="", xml_sha256=xml_sha,
            article_type=None, license_api=api_license.lower(), license_xml_flag="xml_too_large",
            license_ok=False, license_reason=f"XML exceeds {MAX_XML_BYTES} byte limit ({len(xml_bytes)} bytes)",
            retraction_ok=False, retraction_reason="XML exceeds size limit", has_correction=False,
            is_author_manuscript=False, paragraphs=[], detected_substances=[], detected_comparators=[],
            sieve_status="REJECT_XML_TOO_LARGE",
        )

    if b"<!ENTITY" in xml_bytes.upper():
        return ParsedPaper(
            pmcid=pmcid, doi=doi, pmid=pmid, pub_year=pub_year, journal=journal,
            title=fallback_title, abstract_text="", xml_sha256=xml_sha,
            article_type=None, license_api=api_license.lower(), license_xml_flag="malformed_xml",
            license_ok=False, license_reason="XML contains forbidden <!ENTITY declaration",
            retraction_ok=False, retraction_reason="XML entity expansion blocked", has_correction=False,
            is_author_manuscript=False, paragraphs=[], detected_substances=[], detected_comparators=[],
            sieve_status="REJECT_MALFORMED_XML",
        )

    try:
        root = ET.fromstring(xml_bytes.decode("utf-8", errors="replace"))
    except ET.ParseError as exc:
        return ParsedPaper(
            pmcid=pmcid, doi=doi, pmid=pmid, pub_year=pub_year, journal=journal,
            title=fallback_title, abstract_text="", xml_sha256=xml_sha,
            article_type=None, license_api=api_license.lower(), license_xml_flag="malformed_xml",
            license_ok=False, license_reason=f"XML ParseError: {exc}", retraction_ok=False,
            retraction_reason="Malformed XML", has_correction=False, is_author_manuscript=False,
            paragraphs=[], detected_substances=[], detected_comparators=[], sieve_status="REJECT_MALFORMED_XML",
        )

    title_el = next((e for e in root.iter() if _local(e.tag) == "article-title"), None)
    title = normalize_text("".join(title_el.itertext())) if title_el is not None else fallback_title

    abs_parts = []
    for ab in root.iter():
        if _local(ab.tag) == "abstract":
            t = normalize_text("".join(ab.itertext()))
            if t:
                abs_parts.append(t)
    abstract_text = " ".join(abs_parts)

    lic_ok, lic_flag, lic_reason = check_license_d1(root, api_license)

    pub_types = meta.get("pubTypes") or (meta.get("pubTypeList") or {}).get("pubType") or []
    corr_list = meta.get("commentCorrections") or (meta.get("commentCorrectionList") or {}).get("commentCorrection") or []
    source = str(meta.get("source") or "MED")
    auth_man = str(meta.get("authMan") or "N")
    ret_ok, has_corr, is_ms, ret_reason = check_retraction_and_type_d2(
        root, source, pub_types, corr_list, auth_man, title=title
    )

    paragraphs: list[CanonicalParagraph] = []
    mr_raw_chunks: list[str] = [title, abstract_text]
    body = next((e for e in root.iter() if _local(e.tag) == "body"), None)
    if body is not None:
        for child in body:
            if _local(child.tag) == "sec":
                origin, sec_title = _classify_top_section(child)
                if origin is not None:
                    _collect_section_paragraphs(child, origin, sec_title or origin, paragraphs)
                    mr_raw_chunks.append(normalize_text(" ".join(child.itertext())))

    has_results = any(p.section_origin in ("results", "results_and_discussion") for p in paragraphs)
    full_doc_text = f"{title}\n{abstract_text}\n" + "\n".join(f"{p.sec_path}\n{p.text}" for p in paragraphs)
    detected_active, detected_comp = vocab.detect_substances(full_doc_text, full_doc_text)
    raw_mr_xml_text = "\n".join(mr_raw_chunks)
    all_xml_active, all_xml_comp = vocab.detect_substances(raw_mr_xml_text, raw_mr_xml_text)

    if not lic_ok:
        sieve = "REJECT_LICENSE"
    elif not ret_ok:
        sieve = "REJECT_RETRACTION_OR_TYPE"
    elif not has_results:
        sieve = "SKIP_NO_RESULTS"
    elif not detected_active:
        sieve = "SKIP_NO_TARGET_SUBSTANCE"
    else:
        sieve = "PASS"

    return ParsedPaper(
        pmcid=pmcid,
        doi=doi,
        pmid=pmid,
        pub_year=pub_year,
        journal=journal,
        title=title,
        abstract_text=abstract_text,
        xml_sha256=xml_sha,
        article_type=root.attrib.get("article-type"),
        license_api=api_license.lower(),
        license_xml_flag=lic_flag,
        license_ok=lic_ok,
        license_reason=lic_reason,
        retraction_ok=ret_ok,
        retraction_reason=ret_reason,
        has_correction=has_corr,
        is_author_manuscript=is_ms,
        paragraphs=paragraphs,
        detected_substances=detected_active,
        detected_comparators=detected_comp,
        sieve_status=sieve,
        all_xml_substances=all_xml_active,
        all_xml_comparators=all_xml_comp,
        whole_doc_text=full_doc_text,
    )


# ---------------------------------------------------------------------------
