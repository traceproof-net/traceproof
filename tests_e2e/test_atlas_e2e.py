#!/usr/bin/env python3
"""End-to-end browser test suite (Playwright) for TraceProof Static Atlas under exact `site/_headers`.

Covers:
1. Exact CSP & security header enforcement: 0 console errors, 0 page errors, 0 CSP violations, 0 HTTP >= 400.
2. Default Start / Overview tab (headline, 2 CTAs, 4 live KPIs, 3 vision cards, 1 live H2H example,
   4-step roadmap, 3 join cards, 4 profile slots, filter bar hidden).
3. Navigation across all tabs (Overview, Atlas Matrix, Head-to-Head, Corpus Gaps, Evidence Cards, Methodology).
4. Atlas Matrix UX: compact filter bar, visual evidence ladder with icons, opening/closing slide-over
   <dialog> drawer (click, Escape, backdrop click, keyboard Enter, scroll position preserved, focus return).
5. Colorblind-safe anti-"safe" invariant: NOE computed color is neutral slate (NEVER green) and invariant
   banner stays visible across tabs.
6. Two-layer Methodology & Audit: 4-step visual overview + expandable expert accordions, ZERO internal
   working codes (M3, M4, M5, G4) anywhere in rendered public DOM (collapsed or expanded).
7. Bilingual EN | PL switching (?lang=pl / ?lang=en, documentElement.lang, accordion state preserved).
8. Deep-links #substance/DTXSID70880215 and #edge/<real edge_id> + invalid hash rejection.
9. Negative XSS tests (malicious query/hash + search input payload -> 0 script execution, 0 CSP errors).
10. Graceful degradation when `site-config.json` returns 500 or malformed JSON (Atlas still loads cleanly).
11. Desktop (1440x900) and Mobile (390x844) layout verification + optional screenshot capture (EN & PL).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from playwright.sync_api import Page, sync_playwright

THIS_DIR = Path(__file__).resolve().parent
REPO_ROOT = THIS_DIR.parent
sys.path.insert(0, str(THIS_DIR))
from server import AtlasTestServer  # noqa: E402

INTERNAL_CODE_RE = re.compile(r"(?<!\w)(?:M3|M4|M5|G4|Stage\s+0|Stage\s+1a|Stage\s+2a\+|Gate\s+#2A)(?!\w)")


def _parse_rgb(css_color: str) -> tuple[int, int, int]:
    m = re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", css_color)
    if not m:
        raise AssertionError(f"Could not parse computed RGB color: {css_color!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def _assert_not_green(css_color: str, label: str) -> None:
    r, g, b = _parse_rgb(css_color)
    # Neutral slate has b >= g >= r; green would have g significantly dominating both r and b.
    assert not (g > r + 15 and g > b + 15), f"{label} must NEVER be green, got {css_color!r}"


def _attach_error_collectors(page: Page, *, allow_config_failure: bool = False) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {
        "console": [],
        "pageerror": [],
        "csp": [],
        "http": [],
    }
    page.add_init_script(
        """
        window.__cspViolations = [];
        document.addEventListener("securitypolicyviolation", ev => {
          window.__cspViolations.push(ev.violatedDirective + " :: " + (ev.blockedURI || "inline"));
        });
        """
    )

    def on_console(msg: Any) -> None:
        if msg.type == "error":
            loc_url = (msg.location or {}).get("url", "")
            if allow_config_failure and ("site-config.json" in msg.text or loc_url.endswith("site-config.json")):
                return
            errors["console"].append(msg.text)

    def on_response(resp: Any) -> None:
        if resp.status >= 400:
            if allow_config_failure and resp.url.endswith("site-config.json"):
                return
            errors["http"].append(f"{resp.status} {resp.url}")

    page.on("console", on_console)
    page.on("pageerror", lambda exc: errors["pageerror"].append(str(exc)))
    page.on("response", on_response)
    return errors


def _assert_zero_errors(page: Page, errors: dict[str, list[str]], step: str) -> None:
    csp_list = page.evaluate("() => window.__cspViolations || []")
    errors["csp"].extend(csp_list)
    for kind, items in errors.items():
        assert not items, f"[{step}] Unexpected {kind} errors: {items}"


def run_suite(site_dir: Path, screenshots_dir: Path | None = None) -> dict[str, Any]:
    atlas_json = json.loads((site_dir / "data" / "atlas.json").read_text(encoding="utf-8"))
    summary = atlas_json["metadata"]["summary"]
    sample_edge = next(e for e in atlas_json["edges"] if e["status"] == "VERIFIED_CONSENSUS")
    sample_edge_id = sample_edge["edge_id"]
    sample_sub_id = "DTXSID70880215"
    if not any(c["id"] == sample_sub_id for c in atlas_json["catalog"]):
        sample_sub_id = atlas_json["edges"][0]["substance_id"]

    if screenshots_dir is not None:
        screenshots_dir.mkdir(parents=True, exist_ok=True)

    checks_passed: list[str] = []

    with AtlasTestServer(site_dir) as srv:
        base = srv.base_url
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)

            # === 1. DESKTOP SUITE (1440x900, EN + PL, drawer, tabs, methodology, deep-links) ===
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            page = ctx.new_page()
            errs = _attach_error_collectors(page)

            resp = page.goto(base + "/", wait_until="networkidle")
            assert resp is not None and resp.status == 200
            csp_hdr = resp.headers.get("content-security-policy", "")
            assert "default-src 'none'" in csp_hdr and "unsafe-inline" not in csp_hdr
            assert resp.headers.get("x-frame-options") == "DENY"
            assert resp.headers.get("x-content-type-options") == "nosniff"
            checks_passed.append("headers_and_csp_enforced")

            # Verify Overview is default active tab and filter bar is hidden
            assert page.locator("#panel-overview.panel.active").is_visible()
            assert page.locator("#controls-band").is_hidden()
            assert "Open science, quoted word for word." in page.locator("#hero-title").inner_text()
            assert page.locator("#cta-explore").is_visible()
            assert page.locator("#cta-join").is_visible()
            assert page.locator("#kpi-strip .kpi-item").count() == 4
            assert str(summary["unique_consensus_studies"]) in page.locator("#kpi-strip").inner_text()
            assert str(summary["consensus_records"]) in page.locator("#kpi-strip").inner_text()
            assert page.locator("#vision-cards .soft-card").count() == 3
            assert page.locator("#live-example-wrap .live-example-card").is_visible()
            assert page.locator("#roadmap-list .roadmap-step").count() == 4
            assert page.locator("#join-cards .soft-card").count() == 3
            assert page.locator("#footer-profiles .profile-pill").count() == 4
            assert page.locator("#invariant-band").is_visible()
            assert "“No observed effect” does not mean “safe”" in page.locator("#invariant-band").inner_text()
            checks_passed.append("overview_default_tab_en")

            # The hero map must show every substance and every consensus finding (never drop what does not fit)
            assert page.locator("#field-svg .fc").count() == summary["unique_substances_with_consensus"]
            assert page.locator("#field-svg .fd").count() == summary["consensus_records"]
            assert page.locator("#reach-svg rect").count() == summary["total_papers"]
            assert page.locator("#judge-grid .judge-item").count() == 3
            assert page.locator("#judge-grid .judge-ex").count() == 3
            checks_passed.append("overview_visuals_complete")

            # Read-one-yourself: answering reveals the Atlas entry and is not sent anywhere
            requests_before: list[str] = []
            page.on("request", lambda r: requests_before.append(r.url))
            page.locator("#check-card .check-opt").first.click()
            assert page.locator("#check-card .check-result").is_visible()
            assert page.locator("#check-card .check-opt.is-atlas").count() == 1
            assert not requests_before, f"Answer triggered network requests: {requests_before}"
            checks_passed.append("check_exercise_local_only")

            if screenshots_dir is not None:
                page.screenshot(path=str(screenshots_dir / "desktop_en_overview.png"), full_page=True)

            # CTA Explore -> Atlas Matrix
            page.locator("#cta-explore").click()
            assert page.locator("#panel-matrix.panel.active").is_visible()
            assert page.locator("#controls-band").is_visible()
            assert page.locator("#evidence-ladder-bar .ladder-pill").count() >= 5
            assert page.locator("#matrix-wrap table.matrix").is_visible()
            assert page.locator("#matrix-wrap .matrix-cell-btn").count() > 0
            checks_passed.append("atlas_matrix_and_ladder")

            # Verify NOE color is never green (on legend swatch and any NOE cell if present)
            sw_noe_bg = page.locator(".sw-noe").evaluate("el => getComputedStyle(el).backgroundColor")
            sw_noe_bd = page.locator(".sw-noe").evaluate("el => getComputedStyle(el).borderTopColor")
            _assert_not_green(sw_noe_bg, "legend .sw-noe background")
            _assert_not_green(sw_noe_bd, "legend .sw-noe border")
            noe_cells = page.locator(".matrix-cell-btn.cell-noe")
            if noe_cells.count() > 0:
                c_bg = noe_cells.first.evaluate("el => getComputedStyle(el).backgroundColor")
                c_fg = noe_cells.first.evaluate("el => getComputedStyle(el).color")
                _assert_not_green(c_bg, "matrix NOE cell background")
                _assert_not_green(c_fg, "matrix NOE cell foreground")
            checks_passed.append("noe_never_green_computed")

            # Matrix drawer: scroll down, click cell -> drawer opens, scroll preserved, close via Esc & backdrop & keyboard
            page.evaluate("window.scrollTo(0, 260)")
            scroll_before = page.evaluate("() => window.scrollY")
            first_cell = page.locator("#matrix-wrap .matrix-cell-btn").first
            first_cell.click()
            drawer = page.locator("#matrix-drawer")
            assert drawer.evaluate("el => el.open") is True
            assert page.locator("#drawer-body .card").count() >= 1
            assert page.locator("#drawer-body .card-actions a").count() >= 1
            # The number in the cell counts studies; the drawer must be grouped into the same number of studies
            cell_n = int(first_cell.locator(".cell-n").inner_text())
            assert page.locator("#drawer-body .study").count() == cell_n
            scroll_during = page.evaluate("() => window.scrollY")
            assert abs(scroll_during - scroll_before) <= 2, f"Scroll jumped on drawer open: {scroll_before} -> {scroll_during}"

            if screenshots_dir is not None:
                page.screenshot(path=str(screenshots_dir / "desktop_en_matrix_drawer.png"), full_page=False)

            # Close via Escape and verify focus returns to clicked cell without scroll jump
            page.keyboard.press("Escape")
            assert drawer.evaluate("el => el.open") is False
            scroll_after = page.evaluate("() => window.scrollY")
            assert abs(scroll_after - scroll_before) <= 2, f"Scroll jumped on drawer close: {scroll_before} -> {scroll_after}"
            active_sid = page.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-sid')")
            expected_sid = first_cell.get_attribute("data-sid")
            assert active_sid == expected_sid, f"Focus did not return to cell {expected_sid}, got {active_sid}"

            # Open via keyboard Enter & close via backdrop click
            page.keyboard.press("Enter")
            assert drawer.evaluate("el => el.open") is True
            page.mouse.click(20, 450)
            assert drawer.evaluate("el => el.open") is False
            checks_passed.append("matrix_drawer_keyboard_esc_backdrop_scroll")

            # Keyboard focus retention on Evidence Ladder pill toggle
            ladder_btn = page.locator("#evidence-ladder-bar .ladder-pill").nth(2)
            ladder_btn.focus()
            page.keyboard.press("Enter")
            focused_idx = page.evaluate("() => document.activeElement && document.activeElement.getAttribute('data-ladder-idx')")
            assert focused_idx is not None, "Evidence ladder button lost focus after keyboard toggle"
            page.keyboard.press("Enter")

            # Secondary filters live behind "More filters"
            page.locator("#btn-more-filters").click()
            # Selecting 'disputed' direction must automatically enable with_disputed status so disputed records appear
            page.locator("#f-direction").select_option("disputed")
            assert page.locator("#f-status").input_value() == "with_disputed"
            assert page.locator("#matrix-wrap .matrix-cell-btn").count() > 0
            page.locator("#btn-reset").click()
            assert page.locator("#f-status").input_value() == "consensus_all"
            checks_passed.append("ladder_focus_and_disputed_direction_auto_status")

            # Switch across remaining tabs: Compare, Gaps, Cards, Methodology
            page.locator('.tab[data-tab="compare"]').click()
            assert page.locator("#panel-compare.panel.active").is_visible()
            assert page.locator("#h2h-wrap .h2h-card").count() >= 1
            page.locator('.tab[data-tab="gaps"]').click()
            assert page.locator("#panel-gaps.panel.active").is_visible()
            assert page.locator("#controls-band").is_hidden()
            assert page.locator("#gaps-wrap tbody tr").count() >= 10
            page.locator('.tab[data-tab="cards"]').click()
            assert page.locator("#panel-cards.panel.active").is_visible()
            assert page.locator("#controls-band").is_visible()
            assert page.locator("#cards-wrap .card").count() >= 1
            checks_passed.append("all_data_tabs_render")

            # Two-layer Methodology & Audit: verify zero internal codes (collapsed + expanded)
            page.locator('.tab[data-tab="methodology"]').click()
            assert page.locator("#panel-methodology.panel.active").is_visible()
            assert page.locator("#controls-band").is_hidden()
            assert page.locator(".meth-flow-step").count() == 4
            assert page.locator(".quality-card").count() == 4
            checked = page.evaluate("fetch('data/metadata.json').then(r => r.json()).then(m => m.summary.pass_papers)")
            assert page.locator(".quality-card .quality-val").nth(3).inner_text() == f"{checked:,}"
            assert page.locator(".expert-accordion").count() == 3
            collapsed_text = page.locator("#panel-methodology").inner_text()
            assert not INTERNAL_CODE_RE.search(collapsed_text), f"Internal code leaked in Methodology layer 1: {INTERNAL_CODE_RE.findall(collapsed_text)}"

            # Expand all 3 expert accordions
            for idx in range(3):
                page.locator(".expert-accordion > summary").nth(idx).click()
            expanded_text = page.locator("#panel-methodology").inner_text()
            assert "95%" in expanded_text
            assert not INTERNAL_CODE_RE.search(expanded_text), f"Internal code leaked in Methodology layer 2: {INTERNAL_CODE_RE.findall(expanded_text)}"
            assert page.locator(".dl-links a").count() == 4
            checks_passed.append("methodology_two_layer_no_internal_codes")

            if screenshots_dir is not None:
                page.evaluate("window.scrollTo(0, 0)")
                page.screenshot(path=str(screenshots_dir / "desktop_en_methodology.png"), full_page=True)

            # Switch to Polish (PL): verify ?lang=pl, documentElement.lang, preserved open accordions, zero internal codes
            page.locator('.lang-btn[data-lang="pl"]').click()
            assert page.evaluate("() => document.documentElement.lang") == "pl"
            assert "lang=pl" in page.url
            assert page.locator('.expert-accordion[data-acc="audit"]').evaluate("el => el.open") is True
            pl_meth_text = page.locator("#panel-methodology").inner_text()
            assert "Metoda i jakość" in pl_meth_text
            assert not INTERNAL_CODE_RE.search(pl_meth_text), f"Internal code leaked in PL Methodology: {INTERNAL_CODE_RE.findall(pl_meth_text)}"

            # Switch back to Overview in PL & capture desktop PL screenshot
            page.locator('.tab[data-tab="overview"]').click()
            assert "Otwarta nauka, cytowana słowo w słowo." in page.locator("#hero-title").inner_text()
            assert "Przeglądaj Atlas" in page.locator("#cta-explore").inner_text()
            if screenshots_dir is not None:
                page.screenshot(path=str(screenshots_dir / "desktop_pl_overview.png"), full_page=True)
                page.locator('.tab[data-tab="matrix"]').click()
                page.locator("#matrix-wrap .matrix-cell-btn").first.click()
                page.screenshot(path=str(screenshots_dir / "desktop_pl_matrix_drawer.png"), full_page=False)
                page.keyboard.press("Escape")

            # Switch back to EN
            page.locator('.lang-btn[data-lang="en"]').click()
            assert page.evaluate("() => document.documentElement.lang") == "en"
            assert "lang=pl" not in page.url
            checks_passed.append("bilingual_en_pl_switch")

            # Deep-link #substance/<id>
            page.goto(f"{base}/#substance/{sample_sub_id}", wait_until="networkidle")
            assert page.locator("#panel-matrix.panel.active").is_visible()
            assert page.locator("#substance-banner").is_visible()
            assert sample_sub_id in page.locator("#substance-banner").inner_text()
            checks_passed.append("deeplink_substance")

            # Deep-link #edge/<id>
            page.goto(f"{base}/#edge/{sample_edge_id}", wait_until="networkidle")
            assert page.locator("#panel-cards.panel.active").is_visible()
            assert page.locator(f"#card-{sample_edge_id}.card-highlight").is_visible()
            checks_passed.append("deeplink_edge")

            # Leftover filters must not shrink a new search, a linked finding, or "Read all findings"
            page.goto(base + "/#substance/" + sample_sub_id, wait_until="networkidle")
            page.locator('.tab[data-tab="overview"]').click()
            page.locator("#finder-input").fill("liver")
            page.locator("#finder-input").press("Enter")
            filtered_first = page.locator("#result-count").inner_text()
            page.goto(base + "/?fresh=1", wait_until="networkidle")
            page.locator("#finder-input").fill("liver")
            page.locator("#finder-input").press("Enter")
            assert page.locator("#result-count").inner_text() == filtered_first
            page.evaluate("id => { location.hash = '#edge/' + id; }", next(e["edge_id"] for e in atlas_json["edges"] if e["cohort"] == "micro_nanoplastic" and e["status"] == "VERIFIED_CONSENSUS" and e["endpoint_category"] == "neurotoxicity"))
            page.locator("#cards-wrap .card-highlight").wait_for(timeout=3000)
            checks_passed.append("no_leftover_filters")

            # Back closes the drawer first, then restores the scroll position of the previous view
            page.goto(base + "/?fresh=2", wait_until="networkidle")
            page.locator("#judge-grid a").first.scroll_into_view_if_needed()
            page.wait_for_timeout(150)
            y_before = page.evaluate("() => scrollY")
            page.locator("#judge-grid a").first.click()
            page.locator("#panel-cards.panel.active").wait_for(timeout=3000)
            page.go_back()
            page.wait_for_function("y => Math.abs(scrollY - y) < 5", arg=y_before, timeout=3000)
            page.locator('.tab[data-tab="matrix"]').click()
            page.locator(".matrix-cell-btn").first.click()
            page.go_back()
            page.wait_for_function("() => !document.getElementById('matrix-drawer').open", timeout=3000)
            assert page.locator("#panel-matrix.panel.active").is_visible()
            page.locator(".matrix-cell-btn").first.click()
            page.keyboard.press("Escape")
            page.go_back()
            page.wait_for_function("() => document.getElementById('panel-overview').classList.contains('active')", timeout=3000)
            checks_passed.append("back_closes_drawer_and_restores_scroll")

            # A finding that may be non-significant after correction says so in the list and in comparisons
            fdr_edge = next(e for e in atlas_json["edges"] if "FDR-adjusted p-value: 0.33" in e["quote_a"])
            page.locator('.tab[data-tab="cards"]').click()
            page.locator("#f-search").fill(fdr_edge["edge_id"])
            assert page.locator("#cards-wrap .t-caveat").count() == 1
            checks_passed.append("caveat_visible_in_list")

            # Back returns to the previous view
            page.goto(base + "/", wait_until="networkidle")
            page.locator('.tab[data-tab="gaps"]').click()
            page.locator('.tab[data-tab="cards"]').click()
            page.go_back()
            assert page.locator("#panel-gaps.panel.active").is_visible()
            page.go_back()
            assert page.locator("#panel-overview.panel.active").is_visible()
            checks_passed.append("browser_back_between_views")

            _assert_zero_errors(page, errs, "desktop_main")
            ctx.close()

            # === 2. NEGATIVE XSS TEST ===
            ctx_xss = browser.new_context(viewport={"width": 1280, "height": 800})
            page_xss = ctx_xss.new_page()
            errs_xss = _attach_error_collectors(page_xss)
            xss_url = (
                base
                + '/?lang=%3Cimg%20src=x%20onerror=window.__xss=1%3E'
                + '#substance/%3Cscript%3Ewindow.__xss=1%3C/script%3E'
            )
            page_xss.goto(xss_url, wait_until="networkidle")
            assert page_xss.evaluate("() => window.__xss") is None
            assert page_xss.evaluate("() => document.documentElement.lang") == "en"
            # Also inject XSS payload into search box
            page_xss.locator('.tab[data-tab="cards"]').click()
            page_xss.locator("#f-search").fill('<img src=x onerror="window.__xss=2"><svg onload="window.__xss=3">')
            assert page_xss.evaluate("() => window.__xss") is None
            assert page_xss.locator("img[onerror], svg[onload]").count() == 0
            _assert_zero_errors(page_xss, errs_xss, "negative_xss")
            checks_passed.append("negative_xss_zero_execution")
            ctx_xss.close()

            # === 3. GRACEFUL DEGRADATION WHEN site-config.json FAILS (500 AND 200 malformed JSON) ===
            def _make_broken_config_handler(sc: int) -> Any:
                def _handle(route: Any) -> None:
                    route.fulfill(status=sc, body="{broken")
                return _handle

            for mode, status_code in (("http_500", 500), ("malformed_200", 200)):
                ctx_cfg = browser.new_context(viewport={"width": 1280, "height": 800})
                page_cfg = ctx_cfg.new_page()
                errs_cfg = _attach_error_collectors(page_cfg, allow_config_failure=(status_code >= 400))
                page_cfg.route("**/site-config.json", _make_broken_config_handler(status_code))
                page_cfg.goto(base + "/", wait_until="networkidle")
                assert page_cfg.locator("#panel-overview.panel.active").is_visible()
                assert page_cfg.locator("#kpi-strip .kpi-item").count() == 4
                assert page_cfg.locator("#load-error").is_hidden()
                _assert_zero_errors(page_cfg, errs_cfg, f"broken_site_config_{mode}")
                ctx_cfg.close()
            checks_passed.append("broken_site_config_500_and_200_graceful_fallback")

            # === 3b. WITH A REPOSITORY CONFIGURED, REVIEWERS GET A REAL WAY TO CONTACT US ===
            ctx_repo = browser.new_context(viewport={"width": 1280, "height": 800})
            page_repo = ctx_repo.new_page()
            repo_cfg = '{"repo_url": "https://github.com/acme/atlas", "contact_email": "contact@' + 'atlas.test", "maintainer": "Tester", "sponsors_url": "", "profiles": {}}'
            page_repo.route("**/site-config.json", lambda route: route.fulfill(status=200, body=repo_cfg))
            page_repo.goto(base + "/", wait_until="networkidle")
            hrefs = page_repo.locator("#join-cards .join-card").first.locator("a").evaluate_all("els => els.map(e => e.href)")
            assert any("/docs/20-pakiet-recenzenta" in h for h in hrefs), hrefs
            assert any(h.endswith("/discussions") for h in hrefs), hrefs
            assert any(h == "mailto:contact@" + "atlas.test" for h in hrefs), hrefs
            assert "Tester" in page_repo.locator("#about-text").inner_text()
            ctx_repo.close()
            checks_passed.append("reviewer_contact_links_with_repo")

            # === 4. MOBILE SUITE (390x844, EN & PL, bottom sheet drawer, zero horizontal overflow on overview) ===
            for lang_code in ("en", "pl"):
                ctx_mob = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
                page_mob = ctx_mob.new_page()
                errs_mob = _attach_error_collectors(page_mob)
                url_mob = base + ("/?lang=pl" if lang_code == "pl" else "/")
                page_mob.goto(url_mob, wait_until="networkidle")
                overflow = page_mob.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                assert overflow <= 2, f"Mobile ({lang_code}) Overview horizontal overflow: {overflow}px"
                if screenshots_dir is not None:
                    page_mob.screenshot(path=str(screenshots_dir / f"mobile_{lang_code}_overview.png"), full_page=True)

                page_mob.locator("#cta-explore").click()
                assert page_mob.locator("#panel-matrix.panel.active").is_visible()
                page_mob.locator("#matrix-wrap .matrix-cell-btn").first.click()
                assert page_mob.locator("#matrix-drawer").evaluate("el => el.open") is True
                if screenshots_dir is not None:
                    page_mob.screenshot(path=str(screenshots_dir / f"mobile_{lang_code}_matrix_drawer.png"), full_page=False)
                page_mob.locator("#drawer-close-btn").click()
                assert page_mob.locator("#matrix-drawer").evaluate("el => el.open") is False
                _assert_zero_errors(page_mob, errs_mob, f"mobile_{lang_code}")
                ctx_mob.close()
            checks_passed.append("mobile_en_pl_and_bottom_sheet")

            browser.close()

            # === 5. NO SIDEWAYS SCROLLING WITH CLASSIC (SPACE-TAKING) SCROLLBARS ===
            browser_sb = pw.chromium.launch(headless=True, ignore_default_args=["--hide-scrollbars"])
            page_sb = browser_sb.new_page(viewport={"width": 1920, "height": 945})
            page_sb.goto(base + "/", wait_until="networkidle")
            for width in (1920, 1366, 900, 390):
                page_sb.set_viewport_size({"width": width, "height": 945})
                for tab in ("overview", "matrix", "compare", "gaps", "cards", "methodology"):
                    page_sb.evaluate("t => document.querySelector(`.tab[data-tab='${t}']`).click()", tab)
                    over = page_sb.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    assert over <= 0, f"Sideways scroll of {over}px on {tab} at {width}px"
            browser_sb.close()
            checks_passed.append("no_sideways_scroll_with_classic_scrollbars")

    return {
        "site_dir": str(site_dir),
        "checks_passed": checks_passed,
        "count": len(checks_passed),
        "passed": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Playwright E2E test suite for TraceProof static Atlas")
    parser.add_argument("--site-dir", default=str(REPO_ROOT / "site"), help="Path to static site directory to test")
    parser.add_argument("--screenshots-dir", default="", help="Optional output directory for desktop & mobile screenshots")
    args = parser.parse_args()
    ss_dir = Path(args.screenshots_dir) if args.screenshots_dir else None
    result = run_suite(Path(args.site_dir), screenshots_dir=ss_dir)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
