"""Polite Europe PMC REST client (1 req/s, CC-BY/CC0, SRC:MED) and query builders."""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .parser import (
    CORRECTION_TYPE_RE,
    EPMC_BASE,
    MAX_XML_BYTES,
    PMCID_STRICT_RE,
    RETRACTION_CORR_RE,
    USER_AGENT,
    validate_pmcid,
)

class IncompleteRecheckError(RuntimeError):
    """Europe PMC did not return every paper, so the retraction check cannot be reported as done."""

    def __init__(self, missing: list[str], flagged: dict[str, dict[str, Any]]) -> None:
        super().__init__(f"Europe PMC returned no record for {len(missing)} paper(s): {', '.join(missing[:20])}")
        self.missing = missing
        self.flagged = flagged


class PoliteEPMCClient:
    def __init__(self, min_interval: float = 1.05, max_retries: int = 3) -> None:
        self.min_interval = min_interval
        self.max_retries = max_retries
        self._last_ts = 0.0

    def _get(self, rel_url: str, timeout: int = 60, max_bytes: int | None = None) -> bytes:
        last_exc: Exception | None = None
        for attempt in range(self.max_retries):
            wait = self.min_interval - (time.monotonic() - self._last_ts)
            if wait > 0:
                time.sleep(wait)
            req = urllib.request.Request(
                EPMC_BASE + rel_url,
                headers={"User-Agent": USER_AGENT, "Accept": "application/json, application/xml"},
            )
            self._last_ts = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    if max_bytes is not None:
                        data = resp.read(max_bytes + 1)
                        if len(data) > max_bytes:
                            raise ValueError(f"Response exceeds max_bytes limit ({max_bytes} bytes)")
                        return data
                    return resp.read()
            except urllib.error.HTTPError as exc:
                last_exc = exc
                if exc.code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
            except (urllib.error.URLError, TimeoutError) as exc:
                last_exc = exc
                if attempt + 1 < self.max_retries:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
        raise RuntimeError(f"Europe PMC request failed: {last_exc}")

    def search(
        self,
        query: str,
        page_size: int = 100,
        cursor: str = "*",
        sort: str = "P_PDATE_D desc",
        *,
        require_oa: bool = True,
        result_type: str = "core",
    ) -> dict[str, Any]:
        if require_oa and "OPEN_ACCESS:" not in query.upper():
            query = f"({query}) AND OPEN_ACCESS:y"
        params = {
            "query": query,
            "format": "json",
            "resultType": result_type,
            "pageSize": min(page_size, 1000),
            "cursorMark": cursor,
        }
        if sort:
            params["sort"] = sort
        raw = self._get("search?" + urllib.parse.urlencode(params), max_bytes=10 * 1024 * 1024)
        return json.loads(raw.decode("utf-8"))

    def fetch_xml(self, pmcid: str) -> bytes:
        validate_pmcid(pmcid)
        return self._get(f"{urllib.parse.quote(pmcid)}/fullTextXML", max_bytes=MAX_XML_BYTES)

    def recheck_retractions(self, pmcids: list[str]) -> dict[str, dict[str, Any]]:
        """Batch-check Europe PMC WITHOUT OPEN_ACCESS:y so retracted/de-OA'd papers are never missed.

        Raises IncompleteRecheckError (carrying what was flagged so far) if any requested paper is absent.
        """
        safe_pmcids = [validate_pmcid(p) for p in pmcids]
        flagged: dict[str, dict[str, Any]] = {}
        returned: set[str] = set()
        for i in range(0, len(safe_pmcids), 25):
            chunk = safe_pmcids[i : i + 25]
            q = " OR ".join(f"PMCID:{p}" for p in chunk)
            data = self.search(q, page_size=len(chunk), sort="", require_oa=False)
            for r in data.get("resultList", {}).get("result", []):
                pmcid = r.get("pmcid")
                if not pmcid or not PMCID_STRICT_RE.fullmatch(str(pmcid)):
                    continue
                returned.add(str(pmcid))
                pts = (r.get("pubTypeList") or {}).get("pubType") or []
                ccs = (r.get("commentCorrectionList") or {}).get("commentCorrection") or []
                retracted = any(RETRACTION_CORR_RE.search(str(c.get("type") or "")) for c in ccs) or any(
                    re.search(r"retract|concern", str(pt), re.I) for pt in pts
                )
                corrected = any(CORRECTION_TYPE_RE.search(str(c.get("type") or "")) for c in ccs)
                if retracted or corrected:
                    flagged[pmcid] = {"retracted": retracted, "corrected": corrected, "pubTypes": pts, "corrections": ccs}
        missing = [p for p in safe_pmcids if p not in returned]
        if missing:
            raise IncompleteRecheckError(missing, flagged)
        return flagged


def build_epmc_query(cohort: str) -> str:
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
    if cohort == "pfas":
        subs = (
            '("GenX" OR "HFPO-DA" OR "ADONA" OR "F-53B" OR "6:2 Cl-PFESA" OR "8:2 Cl-PFESA" '
            'OR "PFBS" OR "PFPeS" OR "PFHpS" OR "PFHxA" OR "PFBA" OR "PFPeA" OR "PFHpA" OR "PFPrA" '
            'OR "PFPrS" OR "PFO4DA" OR "PFO5DoA" OR "PFO5DoDA" OR "Nafion byproduct 1" OR "Nafion BP1" '
            'OR "PFESA-BP1" OR "PFEESA" '
            'OR "6:2 FTOH" OR "6:2 FTS" OR "4:2 FTS" OR "8:2 FTS" OR "6:2 FTAB" OR "6:2 diPAP" OR "8:2 diPAP" '
            'OR "C6O4" OR "PFECHS" OR "Nafion byproduct 2" OR "PFESA-BP2" OR "PFMOAA" OR "PFMOPrA" OR "PFMOBA" '
            'OR "HFPO-TA" OR "HFPO-TeA" OR "FBSA" OR "FHxSA")'
        )
        ctx = '("PFAS" OR "per- and polyfluoroalkyl" OR "perfluoro*" OR "polyfluoro*" OR "fluorotelomer" OR "ether sulfonate" OR "diPAP")'
        return f"{subs} AND {ctx} AND {tox} AND {clean}"
    if cohort == "pfas_tfa":
        tfa_title_abs = (
            '(TITLE:"trifluoroacetic acid" OR TITLE:"trifluoroacetate" '
            'OR ABSTRACT:"trifluoroacetic acid" OR ABSTRACT:"trifluoroacetate")'
        )
        tfa_ctx = (
            '("PFAS" OR "ultrashort-chain" OR "ultra-short-chain" OR "HFO" '
            'OR "refrigerant" OR "drinking water" OR "rainwater" OR "perfluoro*" OR "polyfluoro*")'
        )
        # Scope chromatography exclusion to TITLE/ABSTRACT + explicit reagent phrases so tox studies using IC/LC-MS for TFA measurement are NOT dropped
        tfa_not = (
            'NOT ("trans fatty" OR "trans-fatty" OR "peptide" OR "Fmoc" OR "mobile phase" '
            'OR "eluent" OR "0.1% TFA" OR "halothane" OR "isoflurane" '
            'OR TITLE:"chromatograph*" OR ABSTRACT:"chromatograph*")'
        )
        return f"{tfa_title_abs} AND {tfa_ctx} AND {tox} AND {clean} {tfa_not}"
    if cohort == "mp_np":
        return f'("microplastic" OR "microplastics" OR "nanoplastic" OR "nanoplastics") AND {tox} AND {clean}'
    raise ValueError(f"Unknown cohort: {cohort!r}")


def build_substance_denominator_query(sub_def: dict[str, Any], *, oa_cc_only: bool = False) -> str:
    """Build a clean Europe PMC query for total primary-literature hitCount (all licenses vs CC-BY/CC0)."""
    sid = sub_def["id"]
    tox = (
        '("toxicity" OR "toxic" OR "hepatotoxicity" OR "endocrine" OR "thyroid" OR "reproductive" '
        'OR "developmental" OR "immunotoxicity" OR "neurotoxicity" OR "oxidative stress" '
        'OR "inflammation" OR "genotoxicity" OR "microbiome" OR "bioaccumulation" OR "in vivo" OR "in vitro")'
    )
    pub_type_filter = (
        ' NOT (PUB_TYPE:"retracted publication" OR PUB_TYPE:"retraction of publication" '
        'OR PUB_TYPE:"published erratum" OR PUB_TYPE:"review" OR PUB_TYPE:"review-article")'
    )
    oa_clause = ' AND OPEN_ACCESS:y AND IN_EPMC:y AND (LICENSE:"cc by" OR LICENSE:"cc0")' if oa_cc_only else ""
    if sid == "DTXSID9041578":
        base = (
            '(TITLE:"trifluoroacetic acid" OR TITLE:"trifluoroacetate" '
            'OR ABSTRACT:"trifluoroacetic acid" OR ABSTRACT:"trifluoroacetate") '
            'AND ("PFAS" OR "ultrashort-chain" OR "ultra-short-chain" OR "HFO" OR "refrigerant" '
            'OR "drinking water" OR "rainwater" OR "perfluoro*" OR "polyfluoro*") '
            f"AND {tox} AND SRC:MED{oa_clause}{pub_type_filter} "
            'NOT ("trans fatty" OR "trans-fatty" OR "peptide" OR "Fmoc" OR "mobile phase" '
            'OR "eluent" OR "0.1% TFA" OR "halothane" OR "isoflurane" '
            'OR TITLE:"chromatograph*" OR ABSTRACT:"chromatograph*")'
        )
        return base

    if sub_def.get("epmc_query_terms"):
        terms = list(sub_def["epmc_query_terms"])
    else:
        cs_core = [
            t for t in sub_def.get("aliases_cs", [])
            if len(t) >= 3 and not re.search(r"(?:treated|exposed|group|groups)$", t, re.I)
        ]
        terms = list(dict.fromkeys(cs_core[:4] + list(sub_def.get("mixture_aliases_cs", [])) + list(sub_def.get("aliases_ci", []))[:3]))[:7]
    if not terms:
        terms = [sub_def["label"]]
    sub_clause = "(" + " OR ".join(f'"{t}"' for t in terms) + ")"
    if sub_def["domain"] == "pfas":
        ctx = ' AND ("PFAS" OR "per- and polyfluoroalkyl" OR "perfluoro*" OR "polyfluoro*" OR "fluorotelomer" OR "ether sulfonate" OR "diPAP")' if sub_def.get("require_context") else ""
    else:
        ctx = ' AND ("microplastic" OR "microplastics" OR "nanoplastic" OR "nanoplastics")'
    return f"{sub_clause}{ctx} AND {tox} AND SRC:MED{oa_clause}{pub_type_filter}"


# ---------------------------------------------------------------------------
