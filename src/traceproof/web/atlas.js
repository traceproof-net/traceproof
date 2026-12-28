/* TraceProof Static Atlas Controller — strict CSP, safe DOM APIs only, stateless client,
 * host-allowlisted external links, keyboard-accessible slide-over <dialog> drawer.
 */
(function () {
  "use strict";

  const PAGE_SIZE = 12;
  const GROUP_ROWS_WIDE = 6;
  const GROUP_ROWS_NARROW = 3;
  const H2H_ROWS = 6;
  const ALLOWED_LANGS = new Set(["en", "pl"]);
  const TIER_ORDER = ["human_clinical", "human_observational", "animal", "in_vitro", "cell_free", "in_silico", "unclear"];
  const INFO_ONLY_FLAGS = new Set(["descriptive_without_p_value"]);
  const FILTER_TABS = new Set(["matrix", "cards"]);
  const TAB_IDS = new Set(["overview", "matrix", "compare", "gaps", "cards", "methodology"]);
  const COHORT_ORDER = ["pfas_replacement", "legacy_comparator", "micro_nanoplastic"];
  const DIR_GLYPH = { adverse_effect: "▲", no_observed_effect: "○", mixed: "◆", unclear: "?", disputed: "?" };
  const DIR_CLASS = { adverse_effect: "adv", no_observed_effect: "noe", mixed: "mix", unclear: "unc", disputed: "disp" };
  const FINDER_SUGGESTED = ["DTXSID70880215", "DTXSID8031865", "DTXSID9041578", "POLY:PS"];
  const JUDGE_EXAMPLES = [
    ["adverse_effect", "593f932c325ebf49"],
    ["no_observed_effect", "dd04a2cc22f43d73"],
    ["unclear", "509d9cb133c6ed09"]
  ];
  const NARROW_MQ = window.matchMedia("(max-width: 760px)");

  const TIER_ICON_MAP = {
    human_clinical: "icons/tier-human-clinical.svg",
    human_observational: "icons/tier-human-obs.svg",
    animal: "icons/tier-animal.svg",
    in_vitro: "icons/tier-invitro.svg",
    cell_free: "icons/tier-modeling.svg",
    in_silico: "icons/tier-modeling.svg",
    unclear: "icons/tier-unclear.svg"
  };

  const PROFILE_KEYS = ["github", "x", "linkedin", "bluesky"];
  const PROFILE_ICON_MAP = {
    github: "icons/social-github.svg",
    x: "icons/social-x.svg",
    linkedin: "icons/social-linkedin.svg",
    bluesky: "icons/social-bluesky.svg"
  };

  const I18N = window.TRACEPROOF_I18N || { en: {}, pl: {} };

  let DATA = null;
  let CONFIG = {
    repo_url: "",
    contact_email: "",
    maintainer: "",
    sponsors_url: "",
    profiles: { github: "", x: "", linkedin: "", bluesky: "" }
  };

  const state = {
    lang: "en",
    cohort: "all",
    substance: "all",
    mixture: "all",
    status: "consensus_all",
    direction: "all",
    search: "",
    tiers: new Set(TIER_ORDER),
    selectedCell: null,
    page: 1,
    activeTab: "overview",
    advancedFiltersOpen: false,
    deepLinkEdgeId: null,
    deepLinkPending: false,
    deepLinkSubstanceId: null,
    loadError: null,
    h2hRep: "all",
    h2hLeg: "all",
    h2hSharedOnly: false,
    check: null,
    checkRead: 0,
    checkSame: 0,
    openGroups: new Set(),
    h2hAll: false,
    finderItems: [],
    finderIndex: -1,
    methOpen: { audit: false, funnel: false, prov: false }
  };

  function tr() {
    return I18N[state.lang] || I18N.en;
  }

  function getInitialLang() {
    try {
      const params = new URLSearchParams(window.location.search);
      const raw = (params.get("lang") || "").trim().toLowerCase();
      if (ALLOWED_LANGS.has(raw)) return raw;
    } catch (_) {}
    return "en";
  }

  function updateUrlLang(lang) {
    try {
      const url = new URL(window.location.href);
      if (lang === "en") url.searchParams.delete("lang");
      else url.searchParams.set("lang", lang);
      history.replaceState(history.state, "", url.pathname + url.search + url.hash);
    } catch (_) {}
  }

  function viewHash(tabId) {
    if (tabId === "matrix" && state.deepLinkSubstanceId) return "#substance/" + encodeURIComponent(state.deepLinkSubstanceId);
    return tabId === "overview" ? "" : "#view/" + tabId;
  }

  function fmtDate(raw) {
    const d = new Date(raw || "");
    if (Number.isNaN(d.getTime())) return tr().notRecorded;
    return new Intl.DateTimeFormat(state.lang === "pl" ? "pl-PL" : "en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(d);
  }

  function fmtNum(v) {
    return v === null || v === undefined ? "—" : v.toLocaleString(state.lang === "pl" ? "pl-PL" : "en-GB", { useGrouping: true });
  }

  /* Every history entry carries an index, so Back can restore the scroll position and close the drawer first. */
  let navEntry = { tp: 0 };
  const scrollAt = new Map();

  function markEntry(extra) {
    navEntry = Object.assign({ tp: navEntry.tp }, extra);
    try { history.replaceState(navEntry, "", window.location.href); } catch (_) {}
  }

  function pushEntry(url, extra) {
    scrollAt.set(navEntry.tp, window.scrollY);
    navEntry = Object.assign({ tp: navEntry.tp + 1 }, extra);
    try { history.pushState(navEntry, "", url); } catch (_) {}
  }

  let restoreTo = null;

  function onPopState(ev) {
    const dlg = document.getElementById("matrix-drawer");
    const left = navEntry;
    if (!ev.state || typeof ev.state.tp !== "number") {
      /* A plain #link created this entry. */
      navEntry = { tp: left.tp + 1 };
      markEntry();
      return;
    }
    navEntry = ev.state;
    if (left.spent && navEntry.tp < left.tp) { history.back(); return; }
    if (dlg && dlg.open) { closeMatrixDrawer(); return; }
    if (navEntry.drawer) markEntry({ spent: true });
    restoreTo = scrollAt.get(navEntry.tp) || 0;
  }

  function onHashChange() {
    const back = restoreTo;
    handleHash(back === null);
    restoreTo = null;
    if (back !== null) requestAnimationFrame(() => requestAnimationFrame(() => window.scrollTo(0, back)));
  }

  function clearHashPreserveQuery() {
    try {
      history.replaceState(navEntry, "", window.location.pathname + window.location.search + viewHash(state.activeTab));
    } catch (_) {}
  }

  function el(tag, attrs, children) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "class") node.className = v;
        else if (k === "text") node.textContent = v;
        else if (k === "checked") node.checked = Boolean(v);
        else if (k === "disabled") node.disabled = Boolean(v);
        else if (k === "open") node.open = Boolean(v);
        else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
        else if (k !== "style" && v !== null && v !== undefined && v !== "") node.setAttribute(k, String(v));
      }
    }
    if (children) {
      for (const c of children) {
        if (c === null || c === undefined || c === false) continue;
        node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
      }
    }
    return node;
  }

  function clear(node) {
    if (!node) return;
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function renderRichParts(container, parts) {
    if (!container || !parts) return;
    clear(container);
    for (const part of parts) {
      if (typeof part === "string") {
        container.appendChild(document.createTextNode(part));
      } else if (part.strong) {
        container.appendChild(el("strong", { text: part.strong }));
      } else if (part.code) {
        container.appendChild(el("code", { text: part.code }));
      }
    }
  }

  function safeExternalHref(rawUrl) {
    if (typeof rawUrl !== "string" || !rawUrl.trim()) return "";
    try {
      const parsed = new URL(rawUrl.trim());
      if (parsed.protocol !== "https:" || !parsed.hostname) return "";
      if (parsed.username || parsed.password || parsed.port) return "";
      if (parsed.pathname.includes("..")) return "";
      return parsed.href;
    } catch (_) {
      return "";
    }
  }

  function isPlaceholderUrl(href) {
    const low = String(href || "").toLowerCase();
    return low.includes("traceproof-open") || low.includes("example.org") || low.includes("example.com");
  }

  function validateProfileUrl(kind, rawUrl) {
    const clean = safeExternalHref(rawUrl);
    if (!clean || isPlaceholderUrl(clean)) return "";
    try {
      const parsed = new URL(clean);
      const host = parsed.hostname.toLowerCase();
      const path = parsed.pathname.replace(/\/+$/, "");
      if (parsed.search || parsed.hash) return "";
      if (kind === "repo" || kind === "github") {
        if (host !== "github.com") return "";
        if (path.toLowerCase().startsWith("/sponsors/")) return "";
        if (!/^\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(path)) return "";
        return parsed.origin + path;
      }
      if (kind === "sponsors") {
        if (host !== "github.com") return "";
        if (!/^\/sponsors\/[A-Za-z0-9_.-]+$/.test(path)) return "";
        return parsed.origin + path;
      }
      if (kind === "x") {
        if (host !== "x.com") return "";
        if (!/^\/[A-Za-z0-9_]{1,30}$/.test(path)) return "";
        return parsed.origin + path;
      }
      if (kind === "linkedin") {
        if (host !== "www.linkedin.com") return "";
        if (!/^\/company\/[A-Za-z0-9_-]{2,80}$/.test(path)) return "";
        return parsed.origin + path;
      }
      if (kind === "bluesky") {
        if (host !== "bsky.app") return "";
        if (!/^\/profile\/[A-Za-z0-9._-]{2,120}$/.test(path)) return "";
        return parsed.origin + path;
      }
    } catch (_) {}
    return "";
  }

  function sanitizeConfig(raw) {
    const out = {
      repo_url: "",
      contact_email: "",
      maintainer: "",
      sponsors_url: "",
      profiles: { github: "", x: "", linkedin: "", bluesky: "" }
    };
    if (!raw || typeof raw !== "object") return out;
    out.repo_url = validateProfileUrl("repo", raw.repo_url);
    out.sponsors_url = validateProfileUrl("sponsors", raw.sponsors_url);
    const mail = typeof raw.contact_email === "string" ? raw.contact_email.trim() : "";
    if (mail.length <= 120 && /^[A-Za-z0-9][A-Za-z0-9._-]*@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}$/.test(mail)) out.contact_email = mail;
    const who = typeof raw.maintainer === "string" ? raw.maintainer.trim() : "";
    if (who.length <= 60 && /^[\p{L}\p{N} ._'"„”()-]+$/u.test(who)) out.maintainer = who;
    const prof = (raw.profiles && typeof raw.profiles === "object") ? raw.profiles : {};
    out.profiles.github = validateProfileUrl("github", prof.github) || out.repo_url;
    out.profiles.x = validateProfileUrl("x", prof.x);
    out.profiles.linkedin = validateProfileUrl("linkedin", prof.linkedin);
    out.profiles.bluesky = validateProfileUrl("bluesky", prof.bluesky);
    return out;
  }

  function derivedRepoBase() {
    if (CONFIG.repo_url) return CONFIG.repo_url;
    if (DATA && DATA.metadata && typeof DATA.metadata.repo_issues_url === "string") {
      const m = /^([^?#]+)\/issues\/new$/i.exec(DATA.metadata.repo_issues_url.trim());
      if (m) return validateProfileUrl("repo", m[1]);
    }
    return "";
  }

  function derivedRepoSubpath(suffix) {
    const base = derivedRepoBase();
    if (!base) return "";
    return safeExternalHref(base + suffix);
  }

  function cohortLabel(c) {
    return (tr().cohorts && tr().cohorts[c]) || c;
  }

  function endpointLabel(ep) {
    return (tr().endpoints && tr().endpoints[ep]) || (DATA && DATA.endpoint_labels && DATA.endpoint_labels[ep]) || ep;
  }

  function endpointShortLabel(ep) {
    return (tr().endpointShort && tr().endpointShort[ep]) || (DATA && DATA.endpoint_short_labels && DATA.endpoint_short_labels[ep]) || ep;
  }

  function organismLabel(org) {
    return (tr().organisms && tr().organisms[org]) || org;
  }

  function flagLabel(fl) {
    return (tr().flags && tr().flags[fl]) || fl;
  }

  function tierInfo(tier) {
    const base = (DATA && DATA.tier_meta && DATA.tier_meta[tier]) || { code: "U", rank: -1, label: tier };
    const loc = tr().tiers && tr().tiers[tier];
    return {
      code: base.code,
      rank: base.rank,
      icon: TIER_ICON_MAP[tier] || TIER_ICON_MAP.unclear,
      label: loc ? loc.label : base.label,
      short: loc ? loc.short : tier.replace(/_/g, " "),
      cell: loc ? loc.cell : base.code
    };
  }

  function highestTierKey(edgeList) {
    let bestKey = "unclear";
    let bestRank = -2;
    for (const e of edgeList) {
      const info = tierInfo(e.evidence_tier);
      if (info.rank > bestRank) {
        bestRank = info.rank;
        bestKey = e.evidence_tier;
      }
    }
    return bestKey;
  }

  function dirTag(dir) {
    const cls = dir === "adverse_effect" ? "t-adv"
      : dir === "no_observed_effect" ? "t-noe"
      : dir === "mixed" ? "t-mix"
      : dir === "disputed" ? "t-disp" : "t-unc";
    return el("span", { class: "tag " + cls, text: (tr().directions && tr().directions[dir]) || dir });
  }

  /* "With a caveat" must be visible wherever a finding is shown, not only after opening it. */
  function hasCaveat(e) {
    return e.status === "CONSENSUS_AUDIT_ONLY";
  }

  function caveatTag(e) {
    if (!hasCaveat(e)) return null;
    const L = tr();
    return el("span", { class: "tag t-caveat", text: (e.flags || []).includes("multiplicity_caveat") ? L.caveatMultiplicity : L.caveatShort });
  }

  function reportHref(e) {
    const issue = safeExternalHref(e.challenge_url);
    if (issue && !isPlaceholderUrl(issue)) return issue;
    return CONFIG.contact_email ? "mailto:" + CONFIG.contact_email + "?subject=" + encodeURIComponent("TraceProof " + e.edge_id + " (" + e.pmcid + ")") : "";
  }

  function cleanScorecardLabel(raw) {
    const L = tr();
    if (L.scorecardLabels && Object.prototype.hasOwnProperty.call(L.scorecardLabels, raw)) {
      return L.scorecardLabels[raw];
    }
    return L.scorecardFallbackLabel || "Audited consensus slice";
  }

  function setSelectOptionsText(selectId, mapObj) {
    const sel = document.getElementById(selectId);
    if (!sel || !mapObj) return;
    for (const opt of sel.options) {
      if (Object.prototype.hasOwnProperty.call(mapObj, opt.value)) {
        opt.textContent = mapObj[opt.value];
      }
    }
  }

  function renderProfileLinks() {
    const L = tr();
    const headerWrap = document.getElementById("header-profiles");
    const footerWrap = document.getElementById("footer-profiles");
    if (headerWrap) {
      headerWrap.setAttribute("aria-label", L.profilesAria);
      clear(headerWrap);
      for (const key of PROFILE_KEYS) {
        const href = CONFIG.profiles[key] || (key === "github" ? derivedRepoBase() : "");
        if (!href) continue;
        const name = (L.profileLabels && L.profileLabels[key]) || key;
        headerWrap.appendChild(el("a", {
          class: "profile-icon-link",
          href: href,
          target: "_blank",
          rel: "noopener noreferrer",
          title: name,
          "aria-label": name
        }, [
          el("img", { class: "profile-icon-img", src: PROFILE_ICON_MAP[key], width: "17", height: "17", alt: "" })
        ]));
      }
    }
    if (footerWrap) {
      clear(footerWrap);
      for (const key of PROFILE_KEYS) {
        const href = CONFIG.profiles[key] || (key === "github" ? derivedRepoBase() : "");
        const name = (L.profileLabels && L.profileLabels[key]) || key;
        const icon = el("img", { class: "profile-icon-img", src: PROFILE_ICON_MAP[key], width: "16", height: "16", alt: "" });
        if (href) {
          footerWrap.appendChild(el("a", {
            class: "profile-pill",
            href: href,
            target: "_blank",
            rel: "noopener noreferrer"
          }, [icon, el("span", { text: name })]));
        } else {
          footerWrap.appendChild(el("span", {
            class: "profile-pill profile-reserved",
            title: L.profileReservedTitle(name),
            "data-profile": key
          }, [
            icon,
            el("span", { text: name }),
            el("span", { class: "profile-pill-tag", text: "(" + L.profileSoon + ")" })
          ]));
        }
      }
    }
  }

  function applyStaticTranslations() {
    const L = tr();
    document.documentElement.lang = state.lang;
    document.title = L.docTitle;

    const setText = (id, txt) => {
      const n = document.getElementById(id);
      if (n && txt !== undefined) n.textContent = txt;
    };
    const setAria = (id, txt) => {
      const n = document.getElementById(id);
      if (n && txt !== undefined) n.setAttribute("aria-label", txt);
    };

    setAria("brand-home-btn", L.brandHomeAria);
    setAria("lang-switch", L.langAria);
    for (const btn of document.querySelectorAll(".lang-btn")) {
      const active = btn.dataset.lang === state.lang;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }

    if (!DATA) {
      setText("ribbon-release", L.ribbonDefaultRelease);
      setText("ribbon-meta", L.ribbonLoading);
    }

    const invLine = document.getElementById("invariant-line");
    if (invLine) {
      clear(invLine);
      invLine.appendChild(el("strong", { text: L.invariantLead }));
      invLine.appendChild(document.createTextNode(" " + L.invariantBody));
    }

    setAria("tab-bar", L.tabBarAria);
    setText("tab-lbl-overview", L.tabs.overview);
    setText("tab-lbl-matrix", L.tabs.matrix);
    setText("tab-lbl-compare", L.tabs.compare);
    setText("tab-lbl-gaps", L.tabs.gaps);
    setText("tab-lbl-cards", L.tabs.cards);
    setText("tab-lbl-methodology", L.tabs.methodology);

    /* Overview static texts */
    setText("hero-eyebrow", L.heroEyebrow);
    const heroTitle = document.getElementById("hero-title");
    if (heroTitle) {
      clear(heroTitle);
      const at = L.heroTitle.indexOf(L.heroMark);
      heroTitle.appendChild(document.createTextNode(L.heroTitle.slice(0, at)));
      heroTitle.appendChild(el("mark", { class: "hl", text: L.heroMark }));
      heroTitle.appendChild(document.createTextNode(L.heroTitle.slice(at + L.heroMark.length)));
    }
    setText("finder-label", L.finderLabel);
    const finderInput = document.getElementById("finder-input");
    if (finderInput) finderInput.setAttribute("placeholder", L.finderPlaceholder);
    setAria("field-svg", L.fieldAria);
    setText("field-caption", L.fieldHint);
    setText("skip-link", L.skipLink);
    setText("topbar-cta", L.headerCta);
    setText("reach-sub", L.reachSub);
    setText("reach-cta", L.reachCta);
    setAria("reach-svg", L.reachAria);
    setText("vision-limit", L.visionLimit);
    setText("vision-limit-cta", L.visionLimitCta);
    setText("faq-heading", L.faqHeading);
    setText("footer-atlas-lbl", L.footerAtlas);
    setText("footer-help-lbl", L.footerHelp);
    setText("check-heading", L.checkHeading);
    setText("check-sub", L.checkSub);
    setText("hero-subtitle", L.heroSubtitle);
    setText("cta-explore", L.ctaExplore);
    setText("cta-join", L.ctaJoin);
    setAria("kpi-strip", L.kpiAria);
    setText("vision-heading", L.visionHeading);
    setText("vision-sub", L.visionSub);
    setText("live-example-heading", L.liveExampleHeading);
    setText("live-example-sub", L.liveExampleSub);
    setText("roadmap-heading", L.roadmapHeading);
    setText("roadmap-sub", L.roadmapSub);
    setText("join-heading", L.joinHeading);
    setText("join-sub", L.joinSub);

    /* Filter bar */
    setAria("controls-band", L.controlsAria);
    setText("lbl-cohort", L.lblCohort);
    setText("lbl-substance", L.lblSubstance);
    setText("lbl-mixture", L.lblMixture);
    setText("lbl-status", L.lblStatus);
    setText("lbl-direction", L.lblDirection);
    setText("lbl-search", L.lblSearch);
    const searchInput = document.getElementById("f-search");
    if (searchInput) searchInput.setAttribute("placeholder", L.searchPlaceholder);
    setText("btn-more-filters", state.advancedFiltersOpen ? L.btnLessFilters : L.btnMoreFilters);
    setText("btn-reset", L.btnReset);

    setSelectOptionsText("f-mixture", L.optMixture);
    setSelectOptionsText("f-status", L.optStatus);
    setSelectOptionsText("f-direction", L.optDirection);

    /* Matrix & Drawer */
    setText("matrix-heading", L.matrixHeading);
    renderRichParts(document.getElementById("matrix-intro"), L.matrixIntroParts);
    const mLeg = document.getElementById("matrix-legend");
    if (mLeg) {
      clear(mLeg);
      const legendItem = (kind, glyph, nodes) => el("span", { class: "legend-item" }, [
        el("i", { class: "swatch sw-" + kind, "aria-hidden": "true", text: glyph })
      ].concat(nodes));
      mLeg.appendChild(legendItem("adv", "▲", [L.legendAdv]));
      mLeg.appendChild(legendItem("mix", "◆", [L.legendMix]));
      mLeg.appendChild(legendItem("noe", "○", [L.legendNoePre + "≠ " + (state.lang === "pl" ? "bezpieczne" : "safe") + L.legendNoePost]));
      mLeg.appendChild(legendItem("unc", "?", [L.legendUnc]));
      mLeg.appendChild(legendItem("single", "", [L.legendSingle]));
      mLeg.appendChild(legendItem("flag", "!", [L.legendCaveat]));
      mLeg.appendChild(el("span", { class: "legend-item" }, [el("img", { src: TIER_ICON_MAP.human_observational, width: "17", height: "17", alt: "" }), L.legendIcon]));
    }
    setText("drawer-eyebrow", L.drawerEyebrow);
    setAria("drawer-close-btn", L.drawerCloseAria);

    /* Compare */
    setText("compare-h2h-heading", L.compareH2HHeading);
    renderRichParts(document.getElementById("compare-h2h-intro"), L.compareH2HIntroParts);
    setAria("h2h-filters", L.h2hFiltersAria);
    setText("lbl-h2h-rep", L.lblH2HRep);
    setText("lbl-h2h-leg", L.lblH2HLeg);
    setText("lbl-h2h-shared", L.lblH2HShared);
    setText("compare-profile-heading", L.compareProfileHeading);
    renderRichParts(document.getElementById("compare-profile-warn"), L.compareProfileWarnParts);

    /* Gaps */
    setText("gaps-heading", L.gapsHeading);
    renderRichParts(document.getElementById("gaps-callout"), L.gapsCalloutParts);

    /* Cards */
    setText("cards-heading", L.cardsHeading);
    renderRichParts(document.getElementById("cards-intro"), L.cardsIntroParts);

    /* Footer */
    setText("footer-license", L.footerLicense);
    setText("footer-disclaimer", L.footerDisclaimer);
    setText("footer-profiles-lbl", L.footerProfilesLbl);
    renderProfileLinks();

    if (state.loadError) {
      const box = document.getElementById("load-error");
      if (box) {
        box.classList.remove("hidden");
        box.textContent = L.loadError(state.loadError);
      }
    }
  }

  function updateControlsVisibility() {
    const band = document.getElementById("controls-band");
    if (!band) return;
    const onProfile = state.activeTab === "matrix" && Boolean(state.deepLinkSubstanceId);
    band.classList.toggle("hidden", !FILTER_TABS.has(state.activeTab) || onProfile);
  }

  function switchTab(tabId, opts) {
    const changed = tabId !== state.activeTab;
    if (changed) closeMatrixDrawer();
    state.activeTab = tabId;
    for (const b of document.querySelectorAll(".tab")) {
      const active = b.dataset.tab === tabId;
      b.classList.toggle("active", active);
      b.setAttribute("aria-selected", active ? "true" : "false");
      b.setAttribute("tabindex", active ? "0" : "-1");
      if (active && NARROW_MQ.matches) {
        const bar = b.parentElement;
        bar.scrollLeft = b.offsetLeft - (bar.clientWidth - b.offsetWidth) / 2;
      }
    }
    for (const p of document.querySelectorAll(".panel")) {
      p.classList.toggle("active", p.id === "panel-" + tabId);
    }
    document.body.classList.toggle("on-overview", tabId === "overview");
    updateControlsVisibility();
    renderSubstanceBanner();
    if (changed) {
      /* Tabs are real history entries, so Back returns to the previous view. */
      if (opts && opts.push) {
        pushEntry(window.location.pathname + window.location.search + viewHash(tabId));
      }
      window.scrollTo(0, 0);
    }
    updateTitle();
  }

  function updateTitle() {
    const L = tr();
    const cat = DATA && state.activeTab === "matrix" && state.deepLinkSubstanceId
      ? DATA.catalog.find(c => c.id === state.deepLinkSubstanceId) : null;
    document.title = cat ? cat.label + " | TraceProof"
      : (state.activeTab === "overview" ? L.docTitle : L.tabs[state.activeTab] + " | TraceProof");
  }

  /* After a jump, keyboard and screen-reader users continue from the new heading, not from the old spot. */
  function focusHeading(node) {
    const scope = node || document.querySelector(".panel.active");
    const h = scope && Array.from(scope.querySelectorAll("h1, h2")).find(x => x.offsetParent !== null);
    if (!h) return;
    h.setAttribute("tabindex", "-1");
    h.focus({ preventScroll: true });
  }

  function setLang(newLang, updateUrl) {
    if (!ALLOWED_LANGS.has(newLang)) return;
    state.lang = newLang;
    if (updateUrl) updateUrlLang(newLang);
    applyStaticTranslations();
    if (DATA) {
      renderHeader();
      renderOverview();
      populateControls();
      renderGaps();
      renderMethodology();
      renderAll();
      refreshOpenDrawer();
    }
    updateTitle();
  }

  function renderHeader() {
    const L = tr();
    const m = DATA.metadata;
    const s = m.summary;
    const relTag = document.getElementById("ribbon-release");
    if (relTag) relTag.textContent = m.release || L.ribbonDefaultRelease;
    const ribbon = document.getElementById("ribbon-meta");
    if (ribbon) ribbon.textContent = L.ribbonMeta(fmtDate(m.last_recheck_utc));

    const kpiStrip = document.getElementById("kpi-strip");
    if (kpiStrip) {
      clear(kpiStrip);
      const items = [
        [s.unique_consensus_studies, L.kpiStudies, null],
        [s.consensus_records, L.kpiRecords, el("span", { text: L.kpiRecordsSub(s.verified_count, s.audit_only_count) })],
        [s.unique_substances_with_consensus, L.kpiSubstances(DATA.catalog.length), el("a", { href: "#view/gaps", text: L.kpiSubstancesLink })],
        [s.head_to_head_papers, L.kpiH2H, null]
      ];
      for (const [val, lbl, sub] of items) {
        kpiStrip.appendChild(el("div", { class: "kpi-item" }, [
          el("div", { class: "kpi-val", text: String(val) }),
          el("div", { class: "kpi-lbl", text: lbl }),
          sub ? el("div", { class: "kpi-sub" }, [sub]) : null
        ]));
      }
    }

    const fp = document.getElementById("footer-provenance");
    if (fp) fp.textContent = L.footerProv(m.release, fmtDate(m.generated_utc));
    renderFooterLinks();
  }

  function renderFooterLinks() {
    const L = tr();
    const fill = (id, items) => {
      const ul = document.getElementById(id);
      if (!ul) return;
      clear(ul);
      for (const it of items) ul.appendChild(el("li", null, [it]));
    };
    const jump = (text, target) => el("button", { type: "button", class: "btn-text", text: text, onclick: () => goToOverview(target) });
    fill("footer-atlas", [
      el("a", { href: "#view/methodology", text: L.methHeading }),
      el("a", { href: "#view/gaps", text: L.gapsHeading }),
      el("a", { href: "data/traceproof_edges.csv", download: "traceproof_edges.csv", text: L.footerData }),
      jump(L.faqHeading, "overview-faq")
    ]);
    const issues = derivedRepoSubpath("/issues");
    fill("footer-help", [
      jump(L.footerReview, "overview-join"),
      CONFIG.sponsors_url
        ? el("a", { href: CONFIG.sponsors_url, target: "_blank", rel: "noopener noreferrer", text: L.footerSupport })
        : jump(L.footerSupport, "overview-join"),
      CONFIG.contact_email ? el("a", { href: "mailto:" + CONFIG.contact_email, text: CONFIG.contact_email }) : null,
      issues ? el("a", { href: issues, target: "_blank", rel: "noopener noreferrer", text: L.actionChallenge }) : null
    ].filter(Boolean));
  }

  function goToOverview(targetId) {
    switchTab("overview", { push: true });
    scrollToId(targetId);
    focusHeading(document.getElementById(targetId));
  }

  function pickLiveExample() {
    const h2h = (DATA && DATA.head_to_head) || [];
    for (const study of h2h) {
      for (const ep of study.shared_endpoints || []) {
        const rep = (study.edges || []).find(e => e.endpoint_category === ep && e.cohort === "pfas_replacement" && e.status === "VERIFIED_CONSENSUS");
        const leg = (study.edges || []).find(e => e.endpoint_category === ep && e.cohort === "legacy_comparator" && e.status === "VERIFIED_CONSENSUS" && (!rep || e.quote_a !== rep.quote_a));
        if (rep && leg) return { study: study, endpoint: ep, replacement: rep, comparator: leg };
      }
    }
    if (h2h.length) {
      const study = h2h[0];
      const rep = (study.edges || []).find(e => e.cohort === "pfas_replacement") || study.edges[0];
      const leg = (study.edges || []).find(e => e.cohort === "legacy_comparator") || study.edges[1] || study.edges[0];
      if (rep && leg) return { study: study, endpoint: rep.endpoint_category, replacement: rep, comparator: leg };
    }
    return null;
  }

  function scrollToId(id) {
    const node = document.getElementById(id);
    if (!node) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    node.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }

  function consensusEdges() {
    return DATA.edges.filter(e => e.status !== "DISPUTED");
  }

  /* === HERO FIELD: every consensus finding as one dot, packed by substance === */
  function layoutField(narrow) {
    /* Never drop a substance: shrink the dots until every cluster fits its region. */
    let lay = null;
    for (let scale = 1; scale > 0.4; scale *= 0.95) {
      lay = packField(narrow, scale);
      if (lay.clusters.length === lay.total) return lay;
    }
    return lay;
  }

  function packField(narrow, scale) {
    const bySub = new Map();
    for (const e of consensusEdges()) {
      if (!bySub.has(e.substance_id)) {
        bySub.set(e.substance_id, { id: e.substance_id, label: narrow ? codeLabel(e.substance_label) : shortLabel(e.substance_label), cohort: e.cohort, edges: [], studies: new Set() });
      }
      const c = bySub.get(e.substance_id);
      c.edges.push(e);
      c.studies.add(e.pmcid);
    }
    const W = narrow ? 400 : 660;
    const H = narrow ? 700 : 540;
    const step = (narrow ? 6.4 : 7.4) * scale;
    const dot = (narrow ? 3.5 : 4.1) * scale;
    const font = narrow ? 12 : 13;
    /* One region per group: [x0, y0, x1, y1]; the heading sits on its top edge. */
    const regions = narrow
      ? { pfas_replacement: [0, 24, 400, 290], legacy_comparator: [0, 326, 400, 486], micro_nanoplastic: [0, 522, 400, 700] }
      : { pfas_replacement: [0, 26, 392, 318], legacy_comparator: [404, 26, 660, 318], micro_nanoplastic: [0, 356, 660, 540] };
    const clusters = Array.from(bySub.values());
    for (const c of clusters) {
      c.r = step * Math.sqrt(c.edges.length) + dot;
      c.named = c.edges.length >= 5;
      c.half = Math.max(c.r, c.named ? c.label.length * font * 0.31 : 0) + 5;
      c.top = c.r + 5;
      c.bottom = c.r + (c.named ? font + 9 : 5);
      const rank = { adverse_effect: 0, unclear: 1, no_observed_effect: 2 };
      c.edges.sort((a, b) => (rank[a.direction] || 0) - (rank[b.direction] || 0));
    }
    clusters.sort((a, b) => b.edges.length - a.edges.length || a.label.localeCompare(b.label));
    const placed = [];
    const overlaps = (c, x, y) => placed.some(p =>
      Math.abs(p.x - x) < p.half + c.half && y - c.top < p.y + p.bottom && y + c.bottom > p.y - p.top
    );
    for (const c of clusters) {
      const box = regions[c.cohort];
      const cx = (box[0] + box[2]) / 2;
      const cy = (box[1] + box[3]) / 2;
      /* Exhaustive grid scan: the free spot closest to the region centre. */
      let best = null;
      for (let y = box[1] + c.top; y + c.bottom <= box[3]; y += 4) {
        for (let x = box[0] + c.half; x + c.half <= box[2]; x += 4) {
          const d = (x - cx) * (x - cx) * 0.7 + (y - cy) * (y - cy);
          if ((!best || d < best.d) && !overlaps(c, x, y)) best = { x: x, y: y, d: d };
        }
      }
      if (best) {
        c.x = best.x;
        c.y = best.y;
        placed.push(c);
      }
    }
    return { W: W, H: H, step: step, dot: dot, font: font, regions: regions, clusters: placed, total: clusters.length };
  }

  function codeLabel(label) {
    const m = /\(([A-Z]{2,5})\)$/.exec(label);
    return m ? m[1] : label;
  }

  function shortLabel(label) {
    const m = /\(([A-Z]{2,5})\)$/.exec(label);
    return m && label.length > 16 ? label.replace(/\s*\([A-Z]{2,5}\)$/, "").replace(/^Polyethylene terephthalate$/, "PET").replace(/^Tire \/ Tyre Wear Particles$/, "Tyre wear") : label;
  }

  function renderField() {
    const svg = document.getElementById("field-svg");
    const caption = document.getElementById("field-caption");
    const legend = document.getElementById("field-legend");
    if (!svg || !DATA) return;
    const L = tr();
    const ns = svg.namespaceURI;
    const mk = (tag, attrs, text) => {
      const n = document.createElementNS(ns, tag);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, String(v));
      if (text) n.textContent = text;
      return n;
    };
    clear(svg);
    const lay = layoutField(NARROW_MQ.matches);
    svg.setAttribute("viewBox", "0 0 " + lay.W + " " + lay.H);
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (const cohort of COHORT_ORDER) {
      const box = lay.regions[cohort];
      svg.appendChild(mk("text", { class: "fc-group", x: box[0] + 4, y: box[1] - 8, "font-size": lay.font + 4 }, L.fieldGroups[cohort]));
    }
    lay.clusters.forEach((c, ci) => {
      const link = mk("a", { href: "#substance/" + encodeURIComponent(c.id), class: "fc fc-d" + (ci % 8), tabindex: "-1" });
      link.appendChild(mk("rect", { class: "fc-hit", x: c.x - c.half, y: c.y - c.top, width: c.half * 2, height: c.top + c.bottom, rx: 12 }));
      c.edges.forEach((e, i) => {
        const r = lay.step * Math.sqrt(i + 0.5);
        const noe = e.direction === "no_observed_effect";
        link.appendChild(mk("circle", {
          class: "fd fd-" + (DIR_CLASS[e.direction] || "unc"),
          cx: (c.x + Math.cos(i * golden) * r).toFixed(1),
          cy: (c.y + Math.sin(i * golden) * r).toFixed(1),
          r: noe ? lay.dot - 0.8 : lay.dot
        }));
      });
      link.appendChild(mk("text", {
        class: "fc-label" + (c.named ? "" : " fc-label-quiet"),
        x: c.x, y: c.y + c.r + lay.font + 2, "text-anchor": "middle", "font-size": lay.font
      }, c.label));
      const count = d => c.edges.filter(e => e.direction === d).length;
      const msg = L.fieldCaption(c.label, c.studies.size, count("adverse_effect"), count("no_observed_effect"), count("unclear"));
      link.addEventListener("mouseenter", () => { caption.textContent = msg; });
      link.addEventListener("mouseleave", () => { caption.textContent = tr().fieldHint; });
      svg.appendChild(link);
    });
    clear(legend);
    for (const d of ["adverse_effect", "no_observed_effect", "unclear"]) {
      legend.appendChild(el("span", null, [el("i", { class: "ldot ldot-" + DIR_CLASS[d], "aria-hidden": "true" }), L.fieldLegend[d]]));
    }
  }

  /* === SUBSTANCE FINDER (hero combobox) === */
  function studyCount(subId) {
    return new Set(consensusEdges().filter(e => e.substance_id === subId).map(e => e.pmcid)).size;
  }

  function resetFilters() {
    state.cohort = "all"; state.substance = "all"; state.mixture = "all";
    state.status = "consensus_all"; state.direction = "all"; state.search = "";
    state.page = 1;
    state.deepLinkSubstanceId = null;
    state.tiers = new Set(TIER_ORDER.filter(t => DATA && DATA.evidence_tiers.includes(t)));
    for (const [id, v] of [["f-substance", "all"], ["f-mixture", "all"], ["f-status", "consensus_all"], ["f-direction", "all"], ["f-search", ""]]) resetSelect(id, v);
  }

  function goToSubstance(subId) {
    closeFinder();
    const target = "#substance/" + encodeURIComponent(subId);
    if (window.location.hash === target) handleHash(true);
    else window.location.hash = target;
  }

  function searchFindings(q) {
    closeFinder();
    resetFilters();
    state.search = q;
    state.page = 1;
    document.getElementById("f-search").value = q;
    renderAll();
    switchTab("cards", { push: true });
    focusHeading();
  }

  function closeFinder() {
    const list = document.getElementById("finder-list");
    const input = document.getElementById("finder-input");
    state.finderItems = [];
    state.finderIndex = -1;
    if (list) { clear(list); list.classList.add("hidden"); }
    if (input) { input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); }
  }

  function updateFinder() {
    const L = tr();
    const input = document.getElementById("finder-input");
    const list = document.getElementById("finder-list");
    const raw = input.value.trim();
    const q = raw.toLowerCase();
    if (!q || !DATA) { closeFinder(); return; }
    const score = c => {
      const lbl = c.label.toLowerCase();
      if (lbl === q || (c.cas || "") === q) return 0;
      if (lbl.startsWith(q)) return 1;
      if (lbl.includes(q)) return 2;
      return ((c.aliases_search || "") + " " + (c.cas || "") + " " + c.id).toLowerCase().includes(q) ? 3 : 9;
    };
    const hits = DATA.catalog
      .map(c => ({ c: c, s: score(c), n: studyCount(c.id) }))
      .filter(x => x.s < 9)
      .sort((a, b) => a.s - b.s || b.n - a.n)
      .slice(0, 6);
    state.finderItems = hits.map(h => ({ run: () => goToSubstance(h.c.id), name: h.c.label, meta: cohortLabel(h.c.cohort) + " · " + L.finderStudies(h.n) }));
    state.finderItems.push({ run: () => searchFindings(raw), name: L.finderFullText(raw), meta: "", all: true });
    state.finderIndex = 0;
    clear(list);
    state.finderItems.forEach((it, i) => {
      const li = el("li", { class: "finder-item" + (it.all ? " finder-all" : ""), role: "option", id: "finder-opt-" + i }, [
        el("span", { class: "finder-name", text: it.name }),
        it.meta ? el("span", { class: "finder-meta", text: it.meta }) : null
      ]);
      li.addEventListener("mousedown", ev => { ev.preventDefault(); it.run(); });
      list.appendChild(li);
    });
    list.classList.remove("hidden");
    input.setAttribute("aria-expanded", "true");
    markFinder();
  }

  function markFinder() {
    const input = document.getElementById("finder-input");
    document.querySelectorAll(".finder-item").forEach((n, i) => {
      n.setAttribute("aria-selected", i === state.finderIndex ? "true" : "false");
    });
    input.setAttribute("aria-activedescendant", "finder-opt-" + state.finderIndex);
  }

  function wireFinder() {
    const input = document.getElementById("finder-input");
    if (!input) return;
    input.addEventListener("input", updateFinder);
    input.addEventListener("focus", updateFinder);
    input.addEventListener("blur", closeFinder);
    input.addEventListener("keydown", ev => {
      const n = state.finderItems.length;
      if (ev.key === "Escape") { closeFinder(); return; }
      if (!n) return;
      if (ev.key === "ArrowDown") state.finderIndex = (state.finderIndex + 1) % n;
      else if (ev.key === "ArrowUp") state.finderIndex = (state.finderIndex - 1 + n) % n;
      else if (ev.key === "Enter") { ev.preventDefault(); state.finderItems[state.finderIndex].run(); return; }
      else return;
      ev.preventDefault();
      markFinder();
    });
  }

  function renderFinderChips() {
    const wrap = document.getElementById("finder-chips");
    if (!wrap) return;
    clear(wrap);
    wrap.appendChild(el("span", { class: "finder-try", text: tr().finderTry }));
    for (const id of FINDER_SUGGESTED) {
      const c = DATA.catalog.find(x => x.id === id);
      if (c) wrap.appendChild(el("a", { class: "chip-link", href: "#substance/" + encodeURIComponent(id), text: shortLabel(c.label) }));
    }
  }

  /* === READ ONE YOURSELF: local-only reading exercise; no answer leaves the page === */
  function nextCheck() {
    const dirs = ["adverse_effect", "no_observed_effect", "unclear"];
    const prev = state.check && state.check.edge.edge_id;
    const pick = arr => arr[Math.floor(Math.random() * arr.length)];
    const pool = d => DATA.edges.filter(e => e.status === "VERIFIED_CONSENSUS" && e.direction === d && e.edge_id !== prev && e.endpoint_category !== "tissue_accumulation_kinetics");
    const available = dirs.filter(d => pool(d).length);
    if (!available.length) { state.check = null; return; }
    state.check = { edge: pick(pool(pick(available))), answer: null };
  }

  function renderCheck(focusResult) {
    const wrap = document.getElementById("check-card");
    if (!wrap) return;
    const L = tr();
    if (!state.check) nextCheck();
    clear(wrap);
    if (!state.check) return;
    const e = state.check.edge;
    const answer = state.check.answer;
    const again = () => {
      nextCheck();
      renderCheck();
      const first = document.querySelector("#check-card .check-opt");
      if (first) first.focus({ preventScroll: true });
    };
    wrap.appendChild(el("blockquote", { class: "check-quote", lang: "en" }, [el("span", { class: answer ? "hl hl-soft" : "", text: e.quote_a })]));
    wrap.appendChild(el("p", { class: "check-src", text: [e.authors, e.pub_year, e.journal].filter(Boolean).join(", ") }));
    wrap.appendChild(el("p", { class: "check-q", id: "check-q", text: L.checkQuestion(e.substance_label, endpointLabel(e.endpoint_category)) }));
    const opts = el("div", { class: "check-opts", role: "group", "aria-labelledby": "check-q" });
    for (const d of ["adverse_effect", "no_observed_effect", "unclear"]) {
      const cls = "check-opt" + (answer === d ? " is-yours" : "") + (answer && e.direction === d ? " is-atlas" : "");
      opts.appendChild(el("button", {
        type: "button", class: cls, disabled: Boolean(answer), "aria-pressed": answer === d ? "true" : "false",
        onclick: () => {
          state.check.answer = d;
          state.checkRead += 1;
          if (d === e.direction) state.checkSame += 1;
          renderCheck(true);
        }
      }, [el("i", { class: "swatch g-" + DIR_CLASS[d], "aria-hidden": "true", text: DIR_GLYPH[d] }), L.checkOptions[d]]));
    }
    wrap.appendChild(opts);
    if (!answer) {
      wrap.appendChild(el("div", { class: "check-foot" }, [
        el("span", { text: L.checkPrivacy }),
        el("button", { type: "button", class: "btn-text", text: L.checkSkip, onclick: again })
      ]));
      return;
    }
    const same = answer === e.direction;
    const src = safeExternalHref(e.epmc_url);
    const report = reportHref(e);
    const result = el("div", { class: "check-result", tabindex: "-1", role: "status" }, [
      el("p", { class: "check-verdict", text: same ? L.checkSame : L.checkDiffers }),
      el("p", null, [L.checkAtlasSays, dirTag(e.direction)]),
      same ? null : el("p", { class: "check-help", text: L.checkDiffersHelp }),
      el("div", { class: "check-actions" }, [
        el("button", { type: "button", class: "btn-primary", text: L.checkNext, onclick: again }),
        el("a", { class: "btn-secondary", href: "#edge/" + e.edge_id, text: L.checkOpenFinding }),
        src ? el("a", { class: "btn-secondary", href: src, target: "_blank", rel: "noopener noreferrer", text: L.checkOpenSource }) : null,
        !same && report ? el("a", { class: "btn-secondary", href: report, target: "_blank", rel: "noopener noreferrer", text: L.checkReport }) : null
      ]),
      el("p", { class: "check-score", text: L.checkScore(state.checkRead, state.checkSame) })
    ]);
    wrap.appendChild(result);
    if (focusResult) result.focus({ preventScroll: true });
  }

  /* === REACH: one square per screened paper; coloured when scrolled into view === */
  function renderReach() {
    const svg = document.getElementById("reach-svg");
    if (!svg) return;
    const L = tr();
    const s = DATA.metadata.summary;
    const gave = s.unique_consensus_studies;
    const fit = s.pass_papers - gave;
    const out = s.total_papers - s.pass_papers;
    document.getElementById("reach-heading").textContent = L.reachHeading(fmtNum(s.total_papers));
    const legend = document.getElementById("reach-legend");
    clear(legend);
    [[gave, "gave"], [fit, "fit"], [out, "out"]].forEach(([n, k], i) => {
      legend.appendChild(el("li", null, [el("i", { class: "rk rk-" + k, "aria-hidden": "true" }), el("span", null, [el("strong", { text: fmtNum(n) }), L.reachLegend[i](n)[1]])]));
    });
    /* One query's hit count, not a sum over substances: summing would count shared papers twice. */
    const plastics = Math.max(...DATA.catalog.filter(c => c.cohort === "micro_nanoplastic").map(c => c.oa_cc_hits || 0));
    document.getElementById("reach-goal").textContent = L.reachGoal(fmtNum(Math.floor(plastics / 1000) * 1000));

    if (svg.childNodes.length) return;
    const cols = 42;
    const pitch = 12;
    svg.setAttribute("viewBox", "0 0 " + (cols * pitch - 3) + " " + (Math.ceil(s.total_papers / cols) * pitch - 3));
    for (let i = 0; i < s.total_papers; i++) {
      const kind = i < gave ? "gave" : (i < gave + fit ? "fit" : "out");
      const r = document.createElementNS(svg.namespaceURI, "rect");
      const row = Math.floor(i / cols);
      const attrs = { class: "rk-" + kind + " rd-" + row, x: (i % cols) * pitch, y: row * pitch, width: 9, height: 9, rx: 2 };
      for (const [k, v] of Object.entries(attrs)) r.setAttribute(k, String(v));
      r.style.transitionDelay = (row * 45 + (i % cols) * 6) + "ms";
      svg.appendChild(r);
    }
    if (typeof IntersectionObserver !== "function") { svg.classList.add("is-in"); return; }
    const io = new IntersectionObserver(entries => {
      if (entries.some(x => x.isIntersecting)) { svg.classList.add("is-in"); io.disconnect(); }
    }, { threshold: 0.25 });
    io.observe(svg);
  }

  /* === HOW IT WORKS: the same real sentence through all three steps === */
  function renderSteps() {
    const wrap = document.getElementById("vision-cards");
    if (!wrap) return;
    const L = tr();
    clear(wrap);
    const ex = pickLiveExample();
    const e = ex && ex.replacement;
    const art = [null, null, null];
    if (e) {
      art[0] = el("div", { class: "art art-page", "aria-hidden": "true" }, [
        el("span", { class: "art-journal", text: ex.study.journal + ", " + ex.study.pub_year }),
        el("span", { class: "art-title", lang: "en", text: ex.study.title }),
        el("i", { class: "ln" }), el("i", { class: "ln ln-hl" }), el("i", { class: "ln ln-hl ln-short" }), el("i", { class: "ln" }), el("i", { class: "ln ln-short" })
      ]);
      art[1] = el("div", { class: "art art-readers" }, [1, 2].map(n =>
        el("div", { class: "reader" }, [el("span", { class: "reader-name", text: L.visionReader(n) }), dirTag(e.direction)])
      ));
      art[2] = el("div", { class: "art art-match" }, [
        el("p", { class: "art-quote", lang: "en" }, [el("span", { class: "hl hl-soft", text: e.quote_a })]),
        el("p", { class: "art-ok" }, [el("i", { "aria-hidden": "true", text: "✓" }), L.visionMatch(e.quote_a.length)])
      ]);
    }
    (L.visionCards || []).forEach((item, i) => {
      wrap.appendChild(el("article", { class: "soft-card step-card" }, [
        art[i],
        el("h3", null, [el("span", { class: "step-num", text: item.step }), item.title]),
        el("p", { text: item.body })
      ]));
    });
  }

  /* === HOW A SENTENCE IS JUDGED: the three rules, each with a real finding === */
  function renderJudge() {
    const wrap = document.getElementById("judge-grid");
    if (!wrap) return;
    const L = tr();
    document.getElementById("judge-heading").textContent = L.judgeHeading;
    document.getElementById("judge-sub").textContent = L.judgeSub;
    clear(wrap);
    for (const [dir, id] of JUDGE_EXAMPLES) {
      const e = DATA.edges.find(x => x.edge_id === id && x.direction === dir && x.status === "VERIFIED_CONSENSUS")
        || DATA.edges.find(x => x.direction === dir && x.status === "VERIFIED_CONSENSUS");
      wrap.appendChild(el("div", { class: "judge-item" }, [
        dirTag(dir),
        el("p", { text: L.judgeRules[dir] }),
        e ? el("figure", { class: "judge-ex" }, [
          el("blockquote", { lang: "en" }, [el("span", { class: "hl hl-soft", text: e.quote_a })]),
          el("figcaption", null, [el("a", { href: "#edge/" + e.edge_id, text: L.judgeExample + ": " + e.substance_label })])
        ]) : null
      ]));
    }
  }

  function renderAbout() {
    const wrap = document.getElementById("about-text");
    if (!wrap) return;
    const L = tr();
    document.getElementById("about-heading").textContent = L.aboutHeading;
    clear(wrap);
    for (const t of L.aboutText) wrap.appendChild(el("p", { text: t }));
    if (CONFIG.maintainer) wrap.appendChild(el("p", { class: "about-sign", text: CONFIG.maintainer }));
    if (CONFIG.contact_email) wrap.appendChild(el("p", null, [el("a", { href: "mailto:" + CONFIG.contact_email, text: CONFIG.contact_email })]));
  }

  function renderFaq() {
    const wrap = document.getElementById("faq-list");
    if (!wrap) return;
    const m = DATA.metadata;
    const sc = m.audit_scorecard;
    const row = sc && sc.by_direction ? (sc.by_direction.find(r => r.audited === sc.total_promoted_audited) || sc.by_direction[0]) : null;
    clear(wrap);
    const items = tr().faqItems({
      withFindings: m.summary.unique_substances_with_consensus,
      tracked: DATA.catalog.length,
      auditN: row ? row.audited : "—",
      auditStrict: row ? row.strict_ok : "—",
      auditBorder: row ? row.ok_plus_borderline - row.strict_ok : "—",
      auditHard: row ? row.hard_errors : "—"
    });
    /* Answers are short: show them all on wide screens, fold them only on phones. */
    for (const [q, a] of items) {
      wrap.appendChild(NARROW_MQ.matches
        ? el("details", { class: "faq-item" }, [el("summary", { text: q }), el("p", { text: a })])
        : el("article", { class: "faq-item" }, [el("h3", { text: q }), el("p", { text: a })]));
    }
  }

  function renderOverview() {
    const L = tr();
    renderField();
    renderFinderChips();
    renderCheck();

    renderReach();
    renderSteps();
    renderJudge();
    renderAbout();
    renderFaq();

    const exWrap = document.getElementById("live-example-wrap");
    if (exWrap) {
      clear(exWrap);
      const ex = pickLiveExample();
      if (!ex) {
        exWrap.appendChild(el("div", { class: "empty-msg", text: L.liveExampleEmpty }));
      } else {
        const st = ex.study;
        const side = edge => el("div", { class: "live-quote-box" }, [
          el("p", { class: "live-role", text: cohortLabel(edge.cohort) }),
          el("div", { class: "live-sub" }, [el("span", { class: "live-name", text: edge.substance_label }), dirTag(edge.direction)]),
          el("blockquote", { class: "quote-block", lang: "en" }, [el("span", { class: "hl hl-soft", text: edge.quote_a })]),
          el("p", { class: "live-dose" }, [L.factOrganism + ": ", el("strong", { text: organismLabel(edge.organism_group).toLowerCase() })]),
          el("p", { class: "live-dose" }, [L.factDose + ": ", el("span", { text: edge.dose_a || L.notReported })])
        ]);
        const epmcHref = safeExternalHref(st.epmc_url);
        exWrap.appendChild(el("article", { class: "live-example-card" }, [
          el("p", { class: "live-meta", text: L.liveExampleBadge + ": " + endpointLabel(ex.endpoint).toLowerCase() }),
          el("h3", { class: "live-title", lang: "en", text: st.title }),
          el("p", { class: "card-citation", text: [st.authors, st.pub_year, st.journal].filter(Boolean).join(", ") }),
          el("div", { class: "live-example-grid" }, [side(ex.replacement), side(ex.comparator)]),
          el("div", { class: "live-example-footer" }, [
            el("button", {
              type: "button", class: "btn-primary", text: L.liveExampleSeeAll((DATA.head_to_head || []).length),
              onclick: () => switchTab("compare", { push: true })
            }),
            epmcHref ? el("a", { class: "btn-secondary", href: epmcHref, target: "_blank", rel: "noopener noreferrer", text: L.checkOpenSource }) : null
          ])
        ]));
      }
    }

    const rmWrap = document.getElementById("roadmap-list");
    if (rmWrap) {
      clear(rmWrap);
      for (const step of L.roadmapSteps || []) {
        rmWrap.appendChild(el("li", { class: "roadmap-step is-" + step.statusKind }, [
          el("span", { class: "status-pill status-" + step.statusKind, text: step.status }),
          el("h3", { text: step.title }),
          el("p", { text: step.body })
        ]));
      }
    }

    /* 4. Join / How you can help (3 cards) */
    const jWrap = document.getElementById("join-cards");
    if (jWrap && L.joinCards) {
      clear(jWrap);
      const rev = L.joinCards.reviewers;
      const revPackHref = derivedRepoSubpath(
        state.lang === "pl" ? "/blob/main/docs/20-pakiet-recenzenta-v0.2.pl.md" : "/blob/main/docs/20-pakiet-recenzenta-v0.2.md"
      );
      const revTalkHref = derivedRepoSubpath("/discussions");
      const revActions = [];
      const mailHref = CONFIG.contact_email ? "mailto:" + CONFIG.contact_email : "";
      if (revPackHref) {
        revActions.push(el("a", { class: "btn-primary", href: revPackHref, target: "_blank", rel: "noopener noreferrer", text: rev.ctaPrimary }));
      }
      if (mailHref) revActions.push(el("a", { class: "btn-secondary", href: mailHref, text: rev.ctaMail }));
      if (revTalkHref) {
        revActions.push(el("a", { class: "btn-secondary", href: revTalkHref, target: "_blank", rel: "noopener noreferrer", text: rev.ctaSecondary }));
      }
      if (!revActions.length) revActions.push(el("span", { class: "soon", text: rev.ctaFallback }));
      jWrap.appendChild(el("article", { class: "soft-card join-card" }, [
        el("span", { class: "soft-card-step", text: rev.step }),
        el("h3", { text: rev.title }),
        el("p", { text: rev.body }),
        el("ul", { class: "join-ways" }, rev.ways.map(w => el("li", { text: w }))),
        el("div", { class: "soft-card-actions" }, revActions)
      ]));

      const ag = L.joinCards.agents;
      const discHref = derivedRepoSubpath("/discussions");
      const agActions = discHref
        ? [el("a", { class: "btn-secondary", href: discHref, target: "_blank", rel: "noopener noreferrer", text: ag.ctaPrimary })]
        : [el("span", { class: "soon", text: ag.ctaFallback })];
      jWrap.appendChild(el("article", { class: "soft-card join-card" }, [
        el("span", { class: "soft-card-step", text: ag.step }),
        el("h3", { text: ag.title }),
        el("p", { text: ag.body }),
        el("div", { class: "soft-card-actions" }, agActions)
      ]));

      const sp = L.joinCards.sponsors;
      const spHref = CONFIG.sponsors_url;
      const spActions = spHref
        ? [el("a", { class: "btn-primary", href: spHref, target: "_blank", rel: "noopener noreferrer", text: sp.ctaPrimary })]
        : [el("span", { class: "soon", text: sp.ctaComingSoon })];
      jWrap.appendChild(el("article", { class: "soft-card join-card" }, [
        el("span", { class: "soft-card-step", text: sp.step }),
        el("h3", { text: sp.title }),
        el("p", { text: sp.body }),
        el("div", { class: "card-policy-note", text: sp.policy }),
        el("div", { class: "soft-card-actions" }, spActions)
      ]));
    }
  }

  /* The list holds substances with findings; add a linked one without findings so the control never goes blank. */
  function ensureSubstanceOption(sel, subId) {
    if (Array.from(sel.options).some(o => o.value === subId)) return;
    const cat = DATA.catalog.find(c => c.id === subId);
    if (cat) sel.appendChild(el("option", { value: subId, text: cat.label }));
  }

  function populateControls() {
    const L = tr();
    const subSel = document.getElementById("f-substance");
    const presentIds = new Set(DATA.edges.map(e => e.substance_id));
    if (subSel) {
      clear(subSel);
      subSel.appendChild(el("option", { value: "all", text: L.optSubstanceAll }));
      for (const item of DATA.catalog) {
        if (!presentIds.has(item.id)) continue;
        const lbl = item.label + (item.cas ? " [" + item.cas + "]" : "") + " — " + cohortLabel(item.cohort);
        subSel.appendChild(el("option", { value: item.id, text: lbl }));
      }
      ensureSubstanceOption(subSel, state.substance);
      subSel.value = state.substance;
    }

    const h2hRepSel = document.getElementById("f-h2h-rep");
    const h2hLegSel = document.getElementById("f-h2h-leg");
    if (h2hRepSel && h2hLegSel) {
      clear(h2hRepSel);
      clear(h2hLegSel);
      h2hRepSel.appendChild(el("option", { value: "all", text: L.optH2HRepAll }));
      h2hLegSel.appendChild(el("option", { value: "all", text: L.optH2HLegAll }));
      const repSet = new Set();
      const legSet = new Set();
      for (const h of DATA.head_to_head || []) {
        for (const r of h.replacements || []) repSet.add(r);
        for (const l of h.comparators || []) legSet.add(l);
      }
      for (const r of Array.from(repSet).sort()) h2hRepSel.appendChild(el("option", { value: r, text: r }));
      for (const l of Array.from(legSet).sort()) h2hLegSel.appendChild(el("option", { value: l, text: l }));
      h2hRepSel.value = state.h2hRep;
      h2hLegSel.value = state.h2hLeg;
    }

    renderCohortSeg();
  }

  function renderCohortSeg() {
    const wrap = document.getElementById("cohort-seg");
    if (!wrap) return;
    clear(wrap);
    for (const c of ["all"].concat(COHORT_ORDER)) {
      const on = state.cohort === c;
      wrap.appendChild(el("button", {
        type: "button", class: "seg-btn" + (on ? " is-on" : ""), "aria-pressed": on ? "true" : "false", "data-cohort": c, text: tr().optCohort[c],
        onclick: () => {
          state.cohort = c;
          state.page = 1;
          renderAll();
          const again = document.querySelector('.seg-btn[data-cohort="' + c + '"]');
          if (again) again.focus({ preventScroll: true });
        }
      }));
    }
  }

  function resetSelect(id, value) {
    const node = document.getElementById(id);
    if (node) node.value = value;
  }

  function renderActiveFiltersBar() {
    const bar = document.getElementById("active-filters-bar");
    if (!bar || !DATA) return;
    const L = tr();
    const chips = [];
    if (state.substance !== "all") {
      const cat = DATA.catalog.find(c => c.id === state.substance);
      chips.push([cat ? cat.label : state.substance, () => {
        state.substance = "all"; state.deepLinkSubstanceId = null; resetSelect("f-substance", "all"); clearHashPreserveQuery();
      }]);
    }
    if (state.direction !== "all") chips.push([L.optDirection[state.direction], () => {
      if (state.direction === "disputed") { state.status = "consensus_all"; resetSelect("f-status", "consensus_all"); }
      state.direction = "all"; resetSelect("f-direction", "all");
    }]);
    if (state.mixture !== "all") chips.push([L.optMixture[state.mixture], () => { state.mixture = "all"; resetSelect("f-mixture", "all"); }]);
    if (state.status !== "consensus_all") chips.push([L.optStatus[state.status], () => { state.status = "consensus_all"; resetSelect("f-status", "consensus_all"); }]);
    if (state.search.trim()) chips.push(["“" + state.search.trim() + "”", () => { state.search = ""; resetSelect("f-search", ""); }]);
    const availTiers = TIER_ORDER.filter(t => DATA.evidence_tiers.includes(t));
    if (state.tiers.size < availTiers.length) {
      chips.push([L.lblTier + " " + state.tiers.size + "/" + availTiers.length, () => { state.tiers = new Set(availTiers); }]);
    }
    clear(bar);
    bar.classList.toggle("hidden", !chips.length);
    document.getElementById("btn-reset").classList.toggle("hidden", !chips.length && state.cohort === "all");
    for (const [text, undo] of chips) {
      bar.appendChild(el("button", {
        type: "button", class: "filter-chip", "aria-label": L.chipRemove(text),
        onclick: () => { undo(); state.page = 1; renderAll(); }
      }, [text, el("span", { class: "chip-x", "aria-hidden": "true", text: "×" })]));
    }
  }

  function filteredEdges(ignoreTiers) {
    const q = state.search.trim().toLowerCase();
    const aliasMap = new Map(DATA.catalog.map(c => [c.id, (c.aliases_search || "").toLowerCase()]));
    return DATA.edges.filter(e => {
      if (state.cohort !== "all" && e.cohort !== state.cohort) return false;
      if (state.substance !== "all" && e.substance_id !== state.substance) return false;
      if (state.mixture === "single" && e.is_mixture) return false;
      if (state.mixture === "mixture" && !e.is_mixture) return false;
      if (state.status === "verified_only" && e.status !== "VERIFIED_CONSENSUS") return false;
      if (state.status === "consensus_all" && e.status === "DISPUTED") return false;
      if (state.direction !== "all" && e.direction !== state.direction) return false;
      if (!ignoreTiers && !state.tiers.has(e.evidence_tier)) return false;
      if (q) {
        const localizedTerms = Object.values(I18N).flatMap(dict => [
          (dict.organisms && dict.organisms[e.organism_group]) || "",
          (dict.endpoints && dict.endpoints[e.endpoint_category]) || "",
          (dict.cohorts && dict.cohorts[e.cohort]) || ""
        ]);
        const hay = [
          e.edge_id, e.pmcid, e.authors, e.title, e.substance_id, e.substance_label,
          e.cas, aliasMap.get(e.substance_id) || "", e.quote_a, e.quote_b,
          e.dose_a, e.dose_b, e.organism_group, e.endpoint_category, ...localizedTerms
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }

  function renderEvidenceLadder() {
    const wrap = document.getElementById("evidence-ladder-bar");
    if (!wrap || !DATA) return;
    const L = tr();
    clear(wrap);
    wrap.setAttribute("aria-label", L.ladderAria);
    wrap.appendChild(el("span", { class: "ladder-heading", text: L.ladderHeading }));

    const baseEdges = filteredEdges(true);
    const counts = new Map();
    for (const e of baseEdges) {
      counts.set(e.evidence_tier, (counts.get(e.evidence_tier) || 0) + 1);
    }

    /* 5 empirical/modeling levels + explicit unclear pill so zero records are hidden */
    const ladderGroups = [
      { keys: ["human_clinical"], icon: TIER_ICON_MAP.human_clinical, label: tierInfo("human_clinical").short, title: tierInfo("human_clinical").label },
      { keys: ["human_observational"], icon: TIER_ICON_MAP.human_observational, label: tierInfo("human_observational").short, title: tierInfo("human_observational").label },
      { keys: ["animal"], icon: TIER_ICON_MAP.animal, label: tierInfo("animal").short, title: tierInfo("animal").label },
      { keys: ["in_vitro"], icon: TIER_ICON_MAP.in_vitro, label: tierInfo("in_vitro").short, title: tierInfo("in_vitro").label },
      { keys: ["cell_free", "in_silico"], icon: TIER_ICON_MAP.in_silico, label: L.ladderModelingCombined, title: tierInfo("cell_free").label + " / " + tierInfo("in_silico").label },
      { keys: ["unclear"], icon: TIER_ICON_MAP.unclear, label: tierInfo("unclear").short, title: tierInfo("unclear").label }
    ];

    for (let idx = 0; idx < ladderGroups.length; idx++) {
      const grp = ladderGroups[idx];
      const presentKeys = grp.keys.filter(k => DATA.evidence_tiers.includes(k));
      if (!presentKeys.length) continue;
      const n = presentKeys.reduce((acc, k) => acc + (counts.get(k) || 0), 0);
      const isOn = presentKeys.some(k => state.tiers.has(k));
      const btn = el("button", {
        type: "button",
        class: "ladder-pill" + (isOn ? "" : " is-off"),
        "aria-pressed": isOn ? "true" : "false",
        "data-ladder-idx": String(idx),
        title: grp.title
      }, [
        el("img", { class: "tier-icon-sm", src: grp.icon, width: "16", height: "16", alt: "" }),
        el("span", { text: grp.label }),
        el("span", { class: "ladder-count", text: String(n) })
      ]);
      btn.addEventListener("click", () => {
        const enable = !isOn;
        for (const k of presentKeys) {
          if (enable) state.tiers.add(k);
          else state.tiers.delete(k);
        }
        state.page = 1;
        renderAll();
        const refocus = document.querySelector('#evidence-ladder-bar .ladder-pill[data-ladder-idx="' + idx + '"]');
        if (refocus) refocus.focus({ preventScroll: true });
      });
      wrap.appendChild(btn);
    }
  }

  /* A term with a short explanation the reader can open in place. */
  function hintTerm(text, hint) {
    const note = el("span", { class: "hint-text hidden", text: hint });
    const btn = el("button", { type: "button", class: "hint-btn", "aria-expanded": "false", "aria-label": tr().hintAria(text), text: "?" });
    btn.addEventListener("click", () => {
      const open = note.classList.toggle("hidden") === false;
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    return [text + " ", btn, note];
  }

  function renderCompactCard(e) {
    const L = tr();
    const open = () => openMatrixDrawer(null, e.endpoint_category, e.substance_label, [e.edge_id]);
    return el("article", { class: "card card-row", id: "card-" + e.edge_id }, [
      el("div", { class: "row-what" }, [
        el("h3", { class: "card-sub", text: e.substance_label }),
        el("p", { class: "card-ep", text: endpointLabel(e.endpoint_category) })
      ]),
      el("div", { class: "row-quote" }, [
        el("p", { class: "row-text", lang: "en", text: e.quote_a || e.quote_b }),
        el("p", { class: "card-citation", text: [e.authors, e.pub_year, tierInfo(e.evidence_tier).cell].filter(Boolean).join(", ") })
      ]),
      el("div", { class: "row-dir" }, [dirTag(e.direction), caveatTag(e)]),
      el("button", { type: "button", class: "row-open", "aria-label": L.cardOpen + ": " + e.substance_label + ", " + endpointLabel(e.endpoint_category), onclick: open })
    ]);
  }

  function renderEvidenceCard(e, isHighlighted, idPrefix, inStudy) {
    const L = tr();
    const tInfo = tierInfo(e.evidence_tier);
    const statusText = e.status === "VERIFIED_CONSENSUS" ? L.statusVerified
      : (e.status === "CONSENSUS_AUDIT_ONLY" ? L.statusAuditOnly : L.statusDisputed);
    const fact = (k, v, hint) => el("div", { class: "fact" }, [el("dt", null, hint ? hintTerm(k, hint) : [k]), el("dd", null, [v])]);

    const facts = [
      fact(L.factEvidence, el("span", { class: "fact-tier" }, [el("img", { class: "tier-icon-sm", src: tInfo.icon, width: "16", height: "16", alt: "" }), tInfo.label]), L.hintEvidence),
      fact(L.factOrganism, organismLabel(e.organism_group)),
      fact(L.factDose, e.dose_a || e.dose_b || L.notReported, L.hintDose)
    ];
    if (e.dose_b && e.dose_a && e.dose_b !== e.dose_a) facts.push(fact(L.factDoseB, e.dose_b));
    if (e.particle_size_class) facts.push(fact(L.factParticleSize, e.particle_size_class));
    facts.push(fact(L.factStatus, statusText, L.hintStatus));

    const notes = [];
    if (e.is_mixture) notes.push([L.tagMixture, "t-caveat"]);
    if (e.has_correction) notes.push([L.tagCorrection, "t-caveat"]);
    if (e.is_author_manuscript) notes.push([L.tagManuscript, "t-caveat"]);
    for (const fl of (e.flags || [])) notes.push([flagLabel(fl), INFO_ONLY_FLAGS.has(fl) ? "t-info" : "t-caveat"]);

    const actions = [];
    const epmcHref = safeExternalHref(e.epmc_url);
    const doiHref = safeExternalHref(e.doi_url);
    const report = reportHref(e);
    if (epmcHref) actions.push(el("a", { class: "act-main", href: epmcHref, target: "_blank", rel: "noopener noreferrer", text: L.actionEpmc(e.pmcid) }));
    if (doiHref) actions.push(el("a", { href: doiHref, target: "_blank", rel: "noopener noreferrer", title: e.doi, text: "DOI" }));
    const copyBtn = el("button", { type: "button", class: "btn-text", text: L.actionCopy });
    copyBtn.addEventListener("click", () => {
      const link = window.location.origin + window.location.pathname + "#edge/" + e.edge_id;
      const text = "\"" + (e.quote_a || e.quote_b) + "\"\n" + [e.authors, e.pub_year ? "(" + e.pub_year + ")" : "", e.title, e.journal, doiHref || epmcHref].filter(Boolean).join(". ") + "\nTraceProof: " + link;
      const done = msg => { copyBtn.textContent = msg; window.setTimeout(() => { copyBtn.textContent = tr().actionCopy; }, 2200); };
      if (!navigator.clipboard) { done(L.actionCopyFailed); return; }
      navigator.clipboard.writeText(text).then(() => done(L.actionCopied), () => done(L.actionCopyFailed));
    });
    actions.push(copyBtn);
    if (report) actions.push(el("a", { href: report, target: "_blank", rel: "noopener noreferrer", text: L.actionChallenge }));

    const xmlFlag = e.license_xml_flag ? ((L.licenseXmlFlags && L.licenseXmlFlags[e.license_xml_flag]) || e.license_xml_flag) : "";
    const license = e.license_api ? e.license_api.toUpperCase() + (xmlFlag ? " [" + xmlFlag + "]" : "") : "n/a";
    const prov = [
      "edge_id: " + e.edge_id,
      L.factSubId.replace(/:\s*$/, "") + ": " + e.substance_id + (e.cas ? " · CAS " + e.cas : ""),
      "pmcid: " + e.pmcid + (e.doi ? " · doi: " + e.doi : ""),
      L.cardLicensePrefix + license,
      "models: " + e.model_a + " + " + e.model_b,
      "section: " + e.section_origin + " (P" + e.para_index + ")",
      "quote_iou: " + e.quote_iou,
      "validator: " + e.validator_version + " | vocab: " + e.vocab_version,
      "canonical_sha256: " + (e.canonical_sha256 || "n/a"),
      "quote_verbatim_sha256: " + (e.quote_verbatim_sha256 || "n/a")
    ];

    const main = [
      inStudy ? el("div", { class: "card-tags" }, [dirTag(e.direction), caveatTag(e)]) : null,
      el("blockquote", { class: "quote-block", lang: "en" }, [el("span", { class: "hl hl-soft", text: e.quote_a || e.quote_b })]),
      L.quoteLangNote ? el("p", { class: "quote-lang", text: L.quoteLangNote }) : null
    ];
    if (e.quote_b && e.quote_a && e.quote_b !== e.quote_a) {
      main.push(el("details", { class: "quote-second" }, [
        el("summary", { text: L.quoteModelBNote(e.quote_iou) }),
        el("blockquote", { class: "quote-block quote-block-b", lang: "en", text: e.quote_b })
      ]));
    }
    if (!inStudy) {
      main.push(el("p", { class: "card-title", lang: "en", text: e.title || e.pmcid }));
      main.push(el("p", { class: "card-citation", text: [e.authors, e.pub_year, e.journal].filter(Boolean).join(", ") }));
    }
    main.push(el("dl", { class: "card-facts" }, facts));
    if (notes.length) main.push(el("div", { class: "card-notes" }, notes.map(([t, c]) => el("span", { class: "tag " + c, text: t }))));
    main.push(el("div", { class: "card-actions" }, actions));
    main.push(el("details", { class: "prov-details" }, [
      el("summary", { text: L.provSummary }),
      el("div", { class: "prov-grid" }, prov.map(t => el("div", { text: t })))
    ]));

    if (inStudy) return el("article", { class: "card card-in-study", id: (idPrefix || "card-") + e.edge_id }, [el("div", { class: "card-main" }, main)]);
    return el("article", { class: "card" + (isHighlighted ? " card-highlight" : ""), id: (idPrefix || "card-") + e.edge_id }, [
      el("div", { class: "card-side" }, [
        el("h3", { class: "card-sub" }, [el("a", { href: "#substance/" + encodeURIComponent(e.substance_id), text: e.substance_label })]),
        el("p", { class: "card-ep", text: endpointLabel(e.endpoint_category) }),
        dirTag(e.direction),
        el("a", { class: "card-id-link", href: "#edge/" + encodeURIComponent(e.edge_id), title: L.cardIdTitle, text: "#" + e.edge_id })
      ]),
      el("div", { class: "card-main" }, main)
    ]);
  }

  /* === MATRIX DRAWER (slide-over desktop / mobile sheet; preserves scroll & focus) === */
  function highlightMatrixSelection() {
    for (const btn of document.querySelectorAll(".matrix-cell-btn")) {
      const match = state.selectedCell
        && btn.getAttribute("data-sid") === state.selectedCell.sid
        && btn.getAttribute("data-ep") === state.selectedCell.ep;
      btn.classList.toggle("selected", Boolean(match));
    }
  }

  function populateDrawer(edges) {
    const L = tr();
    const titleEl = document.getElementById("drawer-title");
    const subEl = document.getElementById("drawer-subtitle");
    const bodyEl = document.getElementById("drawer-body");
    if (!state.selectedCell || !bodyEl) return false;
    const ids = state.selectedCell.ids;
    const selEdges = ids
      ? DATA.edges.filter(e => ids.includes(e.edge_id))
      : edges.filter(e => e.substance_id === state.selectedCell.sid && e.endpoint_category === state.selectedCell.ep);
    if (!selEdges.length) return false;
    const nStudies = new Set(selEdges.map(e => e.pmcid)).size;
    if (titleEl) titleEl.textContent = state.selectedCell.label + ": " + endpointLabel(state.selectedCell.ep).toLowerCase();
    if (subEl) subEl.textContent = L.drawerSubtitle(nStudies, selEdges.length);
    clear(bodyEl);
    const byStudy = new Map();
    for (const e of selEdges) {
      if (!byStudy.has(e.pmcid)) byStudy.set(e.pmcid, []);
      byStudy.get(e.pmcid).push(e);
    }
    let i = 0;
    for (const list of byStudy.values()) {
      i += 1;
      const e0 = list[0];
      bodyEl.appendChild(el("section", { class: "study" }, [
        el("div", { class: "study-head" }, [
          nStudies > 1 ? el("p", { class: "study-n", text: L.drawerStudy(i, nStudies) }) : null,
          el("h4", { lang: "en", text: e0.title || e0.pmcid }),
          el("p", { class: "card-citation", text: [e0.authors, e0.pub_year, e0.journal].filter(Boolean).join(", ") })
        ])
      ].concat(list.map(e => renderEvidenceCard(e, false, "drawer-card-", true)))));
    }
    bodyEl.scrollTop = 0;
    return true;
  }

  function openMatrixDrawer(sid, ep, label, ids) {
    const dlg = document.getElementById("matrix-drawer");
    if (!dlg) return;
    state.selectedCell = { sid: ids ? null : sid, ep: ep, label: label, ids: ids || null };
    state.drawerReturn = document.activeElement;
    highlightMatrixSelection();
    if (!populateDrawer(filteredEdges())) return;
    if (!dlg.open) {
      if (typeof dlg.showModal === "function") dlg.showModal();
      else dlg.setAttribute("open", "open");
      /* Back closes the panel instead of leaving the view. */
      if (navEntry.spent) markEntry({ drawer: true });
      else pushEntry(window.location.href, { drawer: true });
    }
  }

  function dismissDrawer() {
    closeMatrixDrawer();
    if (navEntry.drawer) markEntry({ spent: true });
  }

  function closeMatrixDrawer() {
    const dlg = document.getElementById("matrix-drawer");
    const prevCell = state.selectedCell;
    state.selectedCell = null;
    highlightMatrixSelection();
    if (dlg && dlg.open) {
      if (typeof dlg.close === "function") dlg.close();
      else dlg.removeAttribute("open");
    }
    if (prevCell && prevCell.ids) {
      if (state.drawerReturn && state.drawerReturn.isConnected) state.drawerReturn.focus({ preventScroll: true });
    } else if (prevCell) {
      for (const btn of document.querySelectorAll(".matrix-cell-btn")) {
        if (btn.getAttribute("data-sid") === prevCell.sid && btn.getAttribute("data-ep") === prevCell.ep) {
          btn.focus({ preventScroll: true });
          break;
        }
      }
    }
  }

  function refreshOpenDrawer() {
    const dlg = document.getElementById("matrix-drawer");
    if (!dlg || !dlg.open || !state.selectedCell) return;
    if (!populateDrawer(filteredEdges())) closeMatrixDrawer();
  }

  function renderMatrix(edges) {
    const L = tr();
    const wrap = document.getElementById("matrix-wrap");
    if (!wrap) return;
    clear(wrap);
    renderEvidenceLadder();

    if (!edges.length) {
      wrap.appendChild(el("div", {
        class: "empty-msg",
        text: state.tiers.size === 0 ? L.matrixEmptyNoTiers : L.matrixEmptyNoMatches
      }));
      return;
    }

    const activeEps = DATA.endpoints.filter(ep => edges.some(e => e.endpoint_category === ep));
    const subMap = new Map();
    for (const e of edges) {
      if (!subMap.has(e.substance_id)) {
        subMap.set(e.substance_id, {
          id: e.substance_id, label: e.substance_label, cas: e.cas,
          cohort: e.cohort, studies: new Set(), cells: new Map()
        });
      }
      const row = subMap.get(e.substance_id);
      row.studies.add(e.pmcid);
      if (!row.cells.has(e.endpoint_category)) row.cells.set(e.endpoint_category, []);
      row.cells.get(e.endpoint_category).push(e);
    }
    const rows = Array.from(subMap.values()).sort((a, b) =>
      COHORT_ORDER.indexOf(a.cohort) - COHORT_ORDER.indexOf(b.cohort)
      || b.studies.size - a.studies.size || a.label.localeCompare(b.label)
    );

    const thead = el("thead", null, [el("tr", null, [
      el("th", { class: "sub-col", scope: "col", text: L.matrixColSubstance }),
      ...activeEps.map(ep => el("th", { class: "ep-col", scope: "col", title: endpointLabel(ep), text: endpointShortLabel(ep) }))
    ])]);

    const table = el("table", { class: "matrix" }, [thead]);
    const groupRows = NARROW_MQ.matches ? GROUP_ROWS_NARROW : GROUP_ROWS_WIDE;
    let tbody = null;
    let lastCohort = null;
    let shown = 0;
    const filtering = state.cohort !== "all" || state.substance !== "all" || Boolean(state.search.trim());
    const closeGroup = () => {
      if (!lastCohort || filtering) return;
      const total = rows.filter(r => r.cohort === lastCohort).length;
      if (total <= groupRows) return;
      const cohort = lastCohort;
      const open = state.openGroups.has(cohort);
      tbody.appendChild(el("tr", { class: "more-row" }, [el("td", { colspan: String(activeEps.length + 1) }, [
        el("button", {
          type: "button", class: "btn-text", "data-more": cohort, "aria-expanded": open ? "true" : "false",
          text: open ? L.showFewer : L.showMoreSubstances(total - groupRows),
          onclick: () => {
            if (open) state.openGroups.delete(cohort);
            else state.openGroups.add(cohort);
            renderMatrix(filteredEdges());
            const again = document.querySelector('[data-more="' + cohort + '"]');
            if (again) again.focus({ preventScroll: !open });
          }
        })
      ])]));
    };
    for (const row of rows) {
      if (row.cohort !== lastCohort) {
        closeGroup();
        lastCohort = row.cohort;
        shown = 0;
        tbody = el("tbody", null, [el("tr", { class: "group-row" }, [
          el("th", { scope: "colgroup", colspan: String(activeEps.length + 1) }, [el("span", { text: L.fieldGroups[row.cohort] || cohortLabel(row.cohort) })])
        ])]);
        table.appendChild(tbody);
      }
      shown += 1;
      if (!filtering && shown > groupRows && !state.openGroups.has(row.cohort)) continue;
      const trNode = el("tr", { class: "sub-row" }, [
        el("th", { class: "sub-cell", scope: "row" }, [
          el("a", { class: "sub-link", href: "#substance/" + encodeURIComponent(row.id), text: row.label, title: row.id + (row.cas ? " · CAS " + row.cas : "") }),
          el("span", { class: "sub-count", text: L.finderStudies(row.studies.size) })
        ])
      ]);
      for (const ep of activeEps) {
        const list = row.cells.get(ep) || [];
        if (!list.length) {
          trNode.appendChild(el("td", { class: "cell-empty" }));
          continue;
        }
        const nStudies = new Set(list.map(x => x.pmcid)).size;
        const hTier = tierInfo(highestTierKey(list));
        const dirs = new Set(list.map(x => x.direction));
        let cls = "cell-unc", glyph = "?", dirText = L.matrixDirUnclearOrDisputed;
        if (dirs.has("adverse_effect") && dirs.has("no_observed_effect")) {
          cls = "cell-mix"; glyph = "◆"; dirText = L.directions.mixed;
        } else if (dirs.has("adverse_effect")) {
          cls = "cell-adv"; glyph = "▲"; dirText = L.directions.adverse_effect;
        } else if (dirs.has("no_observed_effect") && dirs.size === 1) {
          cls = "cell-noe"; glyph = "○"; dirText = L.directions.no_observed_effect;
        }
        const isSel = state.selectedCell && state.selectedCell.sid === row.id && state.selectedCell.ep === ep;
        const topKey = highestTierKey(list);
        const nTop = new Set(list.filter(x => x.evidence_tier === topKey).map(x => x.pmcid)).size;
        const allCaveat = list.every(hasCaveat);
        const cellTitle = L.matrixCellTitle(row.label, endpointLabel(ep), nStudies, list.length, hTier.label + " (" + nTop + "/" + nStudies + ")", dirText, nStudies === 1)
          + (allCaveat ? " " + L.legendCaveat + "." : "");
        const btn = el("button", {
          type: "button",
          class: "matrix-cell-btn " + cls + (nStudies === 1 ? " cell-single" : "") + (isSel ? " selected" : ""),
          "data-sid": row.id, "data-ep": ep, "data-dir": cls, title: cellTitle, "aria-label": cellTitle
        }, [
          el("span", { class: "cell-area", text: endpointShortLabel(ep) }),
          el("span", { class: "cell-glyph", text: glyph }),
          el("span", { class: "cell-n", text: String(nStudies) }),
          el("span", { class: "cell-top" }, [
            el("img", { class: "cell-tier-icon", src: hTier.icon, width: "15", height: "15", alt: "" }),
            nTop < nStudies ? el("span", { text: String(nTop) }) : null
          ]),
          allCaveat ? el("span", { class: "cell-flag", text: "!" }) : null
        ]);
        btn.addEventListener("click", () => openMatrixDrawer(row.id, ep, row.label));
        trNode.appendChild(el("td", { class: "cell-wrap" }, [btn]));
      }
      tbody.appendChild(trNode);
    }
    closeGroup();
    wrap.appendChild(table);
  }

  function renderH2HStudy(item) {
    const L = tr();
    const eps = DATA.endpoints.filter(ep => item.edges.some(e => e.endpoint_category === ep));
    const chosen = e => e.cohort === "legacy_comparator"
      ? (state.h2hLeg === "all" || e.substance_label === state.h2hLeg)
      : (state.h2hRep === "all" || e.substance_label === state.h2hRep);
    const visible = item.edges.filter(chosen);
    const has = (ep, legacy) => visible.some(e => e.endpoint_category === ep && (e.cohort === "legacy_comparator") === legacy);
    const shared = eps.filter(ep => has(ep, false) && has(ep, true));
    const single = eps.filter(ep => has(ep, false) !== has(ep, true));
    const chips = (ep, wantLegacy) => {
      const bySub = new Map();
      for (const e of visible) {
        if (e.endpoint_category !== ep || (e.cohort === "legacy_comparator") !== wantLegacy) continue;
        if (!bySub.has(e.substance_label)) bySub.set(e.substance_label, []);
        bySub.get(e.substance_label).push(e);
      }
      if (!bySub.size) return [el("span", { class: "h2h-none", text: L.h2hNotTested })];
      return Array.from(bySub.entries()).map(([label, list]) => {
        const dirs = new Set(list.map(e => e.direction));
        const dir = dirs.size === 1 ? list[0].direction
          : (dirs.has("adverse_effect") && dirs.has("no_observed_effect") ? "mixed" : (dirs.has("adverse_effect") ? "adverse_effect" : "unclear"));
        return el("button", {
          type: "button", class: "h2h-chip t-" + DIR_CLASS[dir], title: L.directions[dir] + (list.every(hasCaveat) ? ". " + L.legendCaveat : ""),
          "aria-label": label + ": " + L.directions[dir] + ". " + endpointLabel(ep) + (list.every(hasCaveat) ? ". " + L.legendCaveat : ""),
          onclick: () => openMatrixDrawer(null, ep, label, list.map(e => e.edge_id))
        }, [el("span", { "aria-hidden": "true", text: DIR_GLYPH[dir] }), label, list.every(hasCaveat) ? el("span", { class: "cell-flag", "aria-hidden": "true", text: "!" }) : null]);
      });
    };
    const grid = list => el("table", { class: "h2h-table" }, [
      el("thead", null, [el("tr", null, [L.h2hEndpointCol, L.h2hRepCol, L.h2hLegCol].map(t => el("th", { scope: "col", text: t })))]),
      el("tbody", null, list.map(ep => el("tr", null, [
        el("th", { scope: "row", text: endpointLabel(ep) }),
        el("td", { "data-lbl": L.h2hRepCol }, chips(ep, false)),
        el("td", { "data-lbl": L.h2hLegCol }, chips(ep, true))
      ])))
    ]);
    const epmcHref = safeExternalHref(item.epmc_url);
    const body = [];
    if (shared.length) body.push(grid(shared));
    if (single.length && !state.h2hSharedOnly) {
      body.push(shared.length
        ? el("details", { class: "h2h-more" }, [el("summary", { text: L.h2hShowSingle(single.length) }), grid(single)])
        : grid(single));
    }
    return el("article", { class: "h2h-card" }, [
      el("div", { class: "h2h-head" }, [
        el("h3", { class: "card-title", lang: "en", text: item.title }),
        el("p", { class: "card-citation" }, [
          [item.authors, item.pub_year, item.journal].filter(Boolean).join(", ") + " ",
          epmcHref ? el("a", { href: epmcHref, target: "_blank", rel: "noopener noreferrer", text: L.actionEpmc(item.pmcid) }) : null
        ]),
        el("p", { class: "h2h-on" }, [L.factOrganism + ": ", el("strong", { text: Array.from(new Set(visible.map(e => organismLabel(e.organism_group)))).join(", ").toLowerCase() })])
      ]),
      el("div", { class: "h2h-body" }, body)
    ]);
  }

  function renderCompare(edges) {
    const L = tr();
    const h2hWrap = document.getElementById("h2h-wrap");
    const profWrap = document.getElementById("profile-wrap");
    clear(h2hWrap);
    clear(profWrap);

    const h2hFiltered = (DATA.head_to_head || []).filter(item => {
      if (state.h2hRep !== "all" && !(item.replacements || []).includes(state.h2hRep)) return false;
      if (state.h2hLeg !== "all" && !(item.comparators || []).includes(state.h2hLeg)) return false;
      if (state.h2hSharedOnly && !(item.shared_endpoints || []).length) return false;
      return true;
    });
    const h2hCountEl = document.getElementById("tab-h2h-count");
    if (h2hCountEl) h2hCountEl.textContent = String(h2hFiltered.length);

    if (!h2hFiltered.length) {
      h2hWrap.appendChild(el("div", { class: "empty-msg", text: L.h2hEmpty }));
    } else {
      const visible = state.h2hAll ? h2hFiltered : h2hFiltered.slice(0, H2H_ROWS);
      for (const item of visible) h2hWrap.appendChild(renderH2HStudy(item));
      if (visible.length < h2hFiltered.length) {
        h2hWrap.appendChild(el("button", {
          type: "button", class: "btn-secondary h2h-show", text: L.h2hShowMore(h2hFiltered.length - visible.length),
          onclick: () => {
            state.h2hAll = true;
            renderCompare(consensusEdges());
            const next = h2hWrap.querySelectorAll(".h2h-card")[H2H_ROWS];
            const chip = next && next.querySelector("button");
            if (chip) chip.focus({ preventScroll: true });
          }
        }));
      }
    }

    const pfasEdges = edges.filter(e => e.cohort === "pfas_replacement" || e.cohort === "legacy_comparator");
    if (!pfasEdges.length) {
      profWrap.appendChild(el("div", { class: "empty-msg", text: L.compareProfileEmpty }));
      return;
    }
    const bySub = new Map();
    for (const e of pfasEdges) {
      if (!bySub.has(e.substance_id)) {
        bySub.set(e.substance_id, {
          id: e.substance_id, label: e.substance_label, cas: e.cas, cohort: e.cohort,
          studies: new Set(), advStudies: new Set(), noeStudies: new Set(),
          humanStudies: new Set(), animalStudies: new Set(), invitroStudies: new Set(), eps: new Set()
        });
      }
      const s = bySub.get(e.substance_id);
      s.studies.add(e.pmcid);
      if (e.direction === "adverse_effect") s.advStudies.add(e.pmcid);
      else if (e.direction === "no_observed_effect") s.noeStudies.add(e.pmcid);
      if (e.evidence_tier === "human_observational" || e.evidence_tier === "human_clinical") s.humanStudies.add(e.pmcid);
      else if (e.evidence_tier === "animal") s.animalStudies.add(e.pmcid);
      else if (e.evidence_tier === "in_vitro") s.invitroStudies.add(e.pmcid);
      s.eps.add(endpointShortLabel(e.endpoint_category));
    }
    const list = Array.from(bySub.values()).sort((a, b) =>
      (a.cohort === b.cohort ? b.studies.size - a.studies.size || a.label.localeCompare(b.label) : a.cohort.localeCompare(b.cohort))
    );
    const tbody = el("tbody", null, list.map(s => el("tr", null, [
      el("td", null, [
        el("strong", { text: s.label }),
        el("span", { class: "sub-id-line", text: s.id + (s.cas ? " · " + s.cas : "") })
      ]),
      el("td", { text: cohortLabel(s.cohort) }),
      el("td", { class: "num", text: String(s.studies.size) }),
      el("td", { class: "num", text: String(s.advStudies.size) }),
      el("td", { class: "num", text: String(s.noeStudies.size) }),
      el("td", { class: "num", text: String(s.humanStudies.size) }),
      el("td", { class: "num", text: String(s.animalStudies.size) }),
      el("td", { class: "num", text: String(s.invitroStudies.size) }),
      el("td", { text: Array.from(s.eps).join(", ") })
    ])));
    const ph = L.compareProfileHeaders;
    profWrap.appendChild(el("table", null, [
      el("thead", null, [el("tr", null, [
        el("th", { text: ph[0] }),
        el("th", { text: ph[1] }),
        el("th", { class: "num", text: ph[2] }),
        el("th", { class: "num", text: ph[3] }),
        el("th", { class: "num", text: ph[4] }),
        el("th", { class: "num", text: ph[5] }),
        el("th", { class: "num", text: ph[6] }),
        el("th", { class: "num", text: ph[7] }),
        el("th", { text: ph[8] })
      ])]),
      tbody
    ]));
  }

  function renderGaps() {
    const L = tr();
    const wrap = document.getElementById("gaps-wrap");
    if (!wrap) return;
    clear(wrap);
    const consensusEdges = DATA.edges.filter(e => e.status === "VERIFIED_CONSENSUS" || e.status === "CONSENSUS_AUDIT_ONLY");
    const stats = new Map();
    for (const e of consensusEdges) {
      if (!stats.has(e.substance_id)) {
        stats.set(e.substance_id, { studies: new Set(), human: new Set(), animal: new Set(), invitro: new Set() });
      }
      const st = stats.get(e.substance_id);
      st.studies.add(e.pmcid);
      if (e.evidence_tier === "human_observational" || e.evidence_tier === "human_clinical") st.human.add(e.pmcid);
      else if (e.evidence_tier === "animal") st.animal.add(e.pmcid);
      else if (e.evidence_tier === "in_vitro") st.invitro.add(e.pmcid);
    }

    const targets = DATA.catalog.filter(c => c.cohort === "pfas_replacement" || c.cohort === "micro_nanoplastic");
    const rows = targets.map(t => {
      const st = stats.get(t.id) || { studies: new Set(), human: new Set(), animal: new Set(), invitro: new Set() };
      const gapStatus = st.human.size > 0
        ? L.gapsHumanPresent(st.human.size)
        : (st.studies.size > 0 ? L.gapsNoHuman : L.gapsZero);
      return {
        id: t.id, label: t.label, cas: t.cas, cohort: t.cohort,
        totalEpmc: t.total_epmc_hits, oaCc: t.oa_cc_hits, screenedPass: t.screened_pass_papers || 0,
        consensusStudies: st.studies.size, human: st.human.size, animal: st.animal.size, invitro: st.invitro.size,
        gapStatus: gapStatus, hasHuman: st.human.size > 0
      };
    });

    rows.sort((a, b) =>
      (a.hasHuman === b.hasHuman ? 0 : (a.hasHuman ? 1 : -1))
      || (b.consensusStudies - a.consensusStudies)
      || ((b.totalEpmc || 0) - (a.totalEpmc || 0))
      || a.label.localeCompare(b.label)
    );

    const statWrap = document.getElementById("gap-stats");
    if (statWrap) {
      clear(statWrap);
      const withHuman = rows.filter(r => r.hasHuman).length;
      const zero = rows.filter(r => !r.consensusStudies).length;
      [rows.length - withHuman, zero, withHuman].forEach((n, i) => {
        statWrap.appendChild(el("div", { class: "gap-stat" }, [
          el("span", { class: "gap-n", text: String(n) }),
          el("span", { text: L.gapsStats[i](n, rows.length) })
        ]));
      });
    }

    const num = v => el("td", { class: "num", text: fmtNum(v) });
    const slot = n => el("td", null, [el("span", { class: "slot" + (n ? "" : " slot-empty"), text: n ? String(n) : L.gapsNone })]);
    const body = [];
    for (const cohort of ["pfas_replacement", "micro_nanoplastic"]) {
      body.push(el("tr", { class: "group-row" }, [el("th", { colspan: "7", scope: "colgroup" }, [el("span", { text: L.fieldGroups[cohort] })])]));
      for (const r of rows.filter(x => x.cohort === cohort && x.consensusStudies).sort((a, b) => b.consensusStudies - a.consensusStudies || (b.totalEpmc || 0) - (a.totalEpmc || 0))) {
        body.push(el("tr", null, [
          el("th", { scope: "row", title: r.id + (r.cas ? " · CAS " + r.cas : "") }, [el("a", { class: "sub-link", href: "#substance/" + encodeURIComponent(r.id), text: r.label })]),
          num(r.totalEpmc), num(r.oaCc), el("td", { class: "num", text: fmtNum(r.screenedPass) + (r.screenedPass > r.oaCc ? "*" : "") }), slot(r.human), slot(r.animal), slot(r.invitro)
        ]));
      }
    }
    wrap.appendChild(el("table", { class: "gaps-table" }, [
      el("thead", null, [el("tr", null, L.gapsHeaders.map(h => el("th", { class: h.num ? "num" : "", scope: "col", title: h.title || "", text: h.text })))]),
      el("tbody", null, body)
    ]));

    wrap.appendChild(el("p", { class: "table-note", text: L.gapsFootnote }));

    const zeroWrap = document.getElementById("gaps-zero");
    const zeroRows = rows.filter(r => !r.consensusStudies).sort((x, y) => (y.totalEpmc || 0) - (x.totalEpmc || 0));
    clear(zeroWrap);
    zeroWrap.appendChild(el("h3", { text: L.gapsZeroHeading(zeroRows.length) }));
    zeroWrap.appendChild(el("p", { text: L.gapsZeroNote }));
    zeroWrap.appendChild(el("ul", { class: "zero-list" }, zeroRows.map(r =>
      el("li", null, [el("a", { href: "#substance/" + encodeURIComponent(r.id) }, [r.label, el("span", { text: fmtNum(r.totalEpmc) })])])
    )));
  }

  function renderPaginationBar(container, total, totalPages) {
    const L = tr();
    clear(container);
    if (total <= PAGE_SIZE) {
      container.appendChild(el("span", { text: L.pageAll(total) }));
      return;
    }
    const start = (state.page - 1) * PAGE_SIZE + 1;
    const end = Math.min(total, state.page * PAGE_SIZE);
    container.appendChild(el("span", { text: L.pageRange(start, end, total, state.page, totalPages) }));
    container.appendChild(el("div", { class: "page-btns" }, [
      el("button", {
        type: "button", class: "btn-secondary", text: L.pagePrev, disabled: state.page <= 1,
        onclick: () => { state.page = Math.max(1, state.page - 1); renderCards(filteredEdges()); }
      }),
      el("button", {
        type: "button", class: "btn-secondary", text: L.pageNext, disabled: state.page >= totalPages,
        onclick: () => { state.page = Math.min(totalPages, state.page + 1); renderCards(filteredEdges()); }
      })
    ]));
  }

  function renderCards(edges) {
    const L = tr();
    const countEl = document.getElementById("tab-card-count");
    if (countEl) countEl.textContent = String(edges.length);
    const wrap = document.getElementById("cards-wrap");
    const topBar = document.getElementById("pagination-top");
    const botBar = document.getElementById("pagination-bottom");
    const dlBanner = document.getElementById("deeplink-banner");
    clear(wrap);

    if (state.deepLinkEdgeId) {
      const idx = edges.findIndex(e => e.edge_id === state.deepLinkEdgeId);
      if (idx >= 0) {
        if (state.deepLinkPending) {
          state.page = Math.floor(idx / PAGE_SIZE) + 1;
          state.deepLinkPending = false;
        }
        dlBanner.classList.remove("hidden");
        clear(dlBanner);
        dlBanner.appendChild(el("span", { text: L.dlActivePrefix }));
        dlBanner.appendChild(el("code", { text: state.deepLinkEdgeId }));
        dlBanner.appendChild(el("span", { text: " " }));
        dlBanner.appendChild(el("button", {
          type: "button", class: "btn-secondary", text: L.dlClear,
          onclick: () => { state.deepLinkEdgeId = null; state.deepLinkPending = false; clearHashPreserveQuery(); renderCards(edges); }
        }));
      } else {
        const existsAnywhere = DATA.edges.find(e => e.edge_id === state.deepLinkEdgeId);
        dlBanner.classList.remove("hidden");
        clear(dlBanner);
        dlBanner.appendChild(el("span", {
          text: existsAnywhere ? L.dlHidden(state.deepLinkEdgeId) : L.dlNotFound(state.deepLinkEdgeId)
        }));
      }
    } else if (dlBanner) {
      dlBanner.classList.add("hidden");
    }

    if (!edges.length) {
      clear(topBar);
      clear(botBar);
      wrap.appendChild(el("div", { class: "empty-msg", text: L.cardsEmpty }));
      return;
    }

    const totalPages = Math.max(1, Math.ceil(edges.length / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
    renderPaginationBar(topBar, edges.length, totalPages);
    renderPaginationBar(botBar, edges.length, totalPages);

    const slice = edges.slice((state.page - 1) * PAGE_SIZE, state.page * PAGE_SIZE);
    for (const e of slice) {
      wrap.appendChild(state.deepLinkEdgeId === e.edge_id ? renderEvidenceCard(e, true) : renderCompactCard(e));
    }
  }

  /* === TWO-LAYER METHODOLOGY & AUDIT === */
  function renderMethodology() {
    const L = tr();
    const wrap = document.getElementById("methodology-wrap");
    if (!wrap) return;
    clear(wrap);
    const m = DATA.metadata;
    const s = m.summary;
    const sc = m.audit_scorecard;

    /* Layer 1: Accessible 4-step workflow + plain quality summary (zero internal codes) */
    wrap.appendChild(el("div", { class: "section-intro" }, [
      el("h2", { text: L.methHeading }),
      el("p", { text: L.methSub })
    ]));

    wrap.appendChild(el("div", { class: "meth-flow-grid" }, (L.methFlowSteps || []).map(step =>
      el("article", { class: "meth-flow-step" }, [
        el("span", { class: "meth-flow-num", text: step.num }),
        el("h3", { text: step.title }),
        el("p", { text: step.body })
      ])
    )));

    let auditVal = "—";
    let auditNote = L.methScorecardMissing;
    if (sc && sc.by_direction && sc.by_direction.length) {
      const allRow = sc.by_direction.find(r => r.audited === sc.total_promoted_audited) || sc.by_direction[0];
      if (allRow) {
        auditVal = L.methQualityCards.auditOf(allRow.strict_ok, allRow.audited);
        auditNote = L.methQualityCards.auditNote(allRow.ok_plus_borderline - allRow.strict_ok, allRow.hard_errors, Math.round(allRow.strict_ci_low), Math.round(allRow.strict_ci_high));
      }
    }

    wrap.appendChild(el("div", { class: "quality-summary-grid" }, [
      el("div", { class: "quality-card" }, [
        el("div", { class: "quality-val", text: fmtNum(s.total_papers) }),
        el("div", { class: "quality-lbl", text: L.methQualityCards.screenedLbl }),
        el("div", { class: "quality-note", text: L.methQualityCards.screenedNote(s.pass_papers, s.unique_consensus_studies) })
      ]),
      el("div", { class: "quality-card" }, [
        el("div", { class: "quality-val", text: auditVal }),
        el("div", { class: "quality-lbl", text: L.methQualityCards.auditLbl }),
        el("div", { class: "quality-note", text: auditNote })
      ]),
      el("div", { class: "quality-card" }, [
        el("div", { class: "quality-val", text: String(sc ? (sc.safe_labels_observed || 0) : 0) }),
        el("div", { class: "quality-lbl", text: L.methQualityCards.safeLbl }),
        el("div", { class: "quality-note", text: L.methQualityCards.safeNote })
      ]),
      el("div", { class: "quality-card" }, [
        el("div", { class: "quality-val", text: fmtNum(s.pass_papers) }),
        el("div", { class: "quality-lbl", text: L.methQualityCards.retractLbl }),
        el("div", { class: "quality-note", text: L.methQualityCards.retractNote(fmtDate(m.last_recheck_utc)) })
      ])
    ]));

    wrap.appendChild(el("div", { class: "dl-strip" }, [
      el("div", null, [
        el("strong", { text: L.dlStripTitle }),
        el("div", { class: "quality-note", text: L.dlStripSub })
      ]),
      el("div", { class: "dl-links" }, [
        el("a", { class: "dl-link", href: "data/traceproof_edges.jsonl", download: "traceproof_edges.jsonl", text: L.dlJsonl }),
        el("a", { class: "dl-link", href: "data/traceproof_edges.csv", download: "traceproof_edges.csv", text: L.dlEdgesCsv }),
        el("a", { class: "dl-link", href: "data/traceproof_rollup.csv", download: "traceproof_rollup.csv", text: L.dlRollupCsv }),
        el("a", { class: "dl-link", href: "data/metadata.json", download: "metadata.json", text: L.dlMetadata })
      ])
    ]));

    const citeText = L.citeText(m.release, fmtDate(m.generated_utc), window.location.origin + window.location.pathname);
    const citeBtn = el("button", { type: "button", class: "btn-secondary", text: L.citeCopy });
    citeBtn.addEventListener("click", () => {
      const done = msg => { citeBtn.textContent = msg; window.setTimeout(() => { citeBtn.textContent = tr().citeCopy; }, 2200); };
      if (!navigator.clipboard) { done(L.actionCopyFailed); return; }
      navigator.clipboard.writeText(citeText).then(() => done(L.actionCopied), () => done(L.actionCopyFailed));
    });
    wrap.appendChild(el("div", { class: "cite" }, [
      el("div", null, [el("strong", { text: L.citeHeading }), el("p", { class: "cite-text", text: citeText }), el("p", { class: "quality-note", text: L.citeNote })]),
      citeBtn
    ]));

    /* Layer 2: Expandable Expert Sections (preserving open state across EN|PL toggle) */
    const makeAccordion = (key, title, children) => {
      const det = el("details", { class: "expert-accordion", open: state.methOpen[key], "data-acc": key }, [
        el("summary", { text: title }),
        el("div", { class: "expert-body" }, children)
      ]);
      det.addEventListener("toggle", () => { state.methOpen[key] = det.open; });
      return det;
    };

    /* Accordion 1: Wilson 95% CI & Rejection Taxonomy */
    const auditNodes = [
      el("div", { class: "callout callout-warn" }, [
        el("strong", { text: L.methScorecardWarnLead }),
        L.methScorecardWarnBody
      ])
    ];
    if (sc && sc.by_direction && sc.by_direction.length) {
      const sh = L.methScorecardHeaders;
      auditNodes.push(el("div", { class: "table-wrap" }, [
        el("table", null, [
          el("thead", null, [el("tr", null, [
            el("th", { text: sh[0] }),
            el("th", { class: "num", text: sh[1] }),
            el("th", { class: "num", text: sh[2] }),
            el("th", { class: "num", text: sh[3] }),
            el("th", { class: "num", text: sh[4] }),
            el("th", { class: "num", text: sh[5] }),
            el("th", { class: "num", text: sh[6] })
          ])]),
          el("tbody", null, sc.by_direction.map(row => el("tr", null, [
            el("td", { text: cleanScorecardLabel(row.label) }),
            el("td", { class: "num", text: String(row.audited) }),
            el("td", { class: "num", text: String(row.strict_ok) }),
            el("td", { class: "num", text: String(row.ok_plus_borderline) }),
            el("td", { class: "num", text: String(row.hard_errors) }),
            el("td", { class: "num", text: row.strict_pct + "% (" + row.strict_ci_low + "%–" + row.strict_ci_high + "%)" }),
            el("td", { class: "num", text: row.ok_borderline_pct + "% (" + row.ok_borderline_ci_low + "%–" + row.ok_borderline_ci_high + "%)" })
          ])))
        ])
      ]));
      if (sc.rejection_reasons && sc.rejection_reasons.length) {
        const th = L.methTaxHeaders;
        auditNodes.push(el("h4", { class: "section-spacer", text: L.methTaxHeading }));
        auditNodes.push(el("div", { class: "table-wrap" }, [
          el("table", null, [
            el("thead", null, [el("tr", null, [
              el("th", { text: th[0] }),
              el("th", { class: "num", text: th[1] }),
              el("th", { text: th[2] })
            ])]),
            el("tbody", null, sc.rejection_reasons.map(r => el("tr", null, [
              el("td", { text: (L.rejectionCategories && L.rejectionCategories[r.category]) || r.category }),
              el("td", { class: "num", text: String(r.count) }),
              el("td", { text: (L.rejectionMitigations && L.rejectionMitigations[r.mitigation]) || r.mitigation })
            ])))
          ])
        ]));
      }
    } else {
      auditNodes.push(el("p", { text: L.methScorecardMissing }));
    }
    wrap.appendChild(makeAccordion("audit", L.expertAccAuditTitle, auditNodes));

    /* Accordion 2: Screening funnel */
    const funnelCounts = [
      s.total_papers, s.pass_papers, s.paired_papers, s.verified_count,
      s.audit_only_count, s.disputed_count, s.single_model_count, s.audit_rejected_count
    ];
    const funnelRows = L.methFunnelRows.map((label, idx) => [label, funnelCounts[idx]]);
    wrap.appendChild(makeAccordion("funnel", L.expertAccFunnelTitle, [
      el("div", { class: "table-wrap" }, [
        el("table", null, [
          el("thead", null, [el("tr", null, [el("th", { text: L.methColStage }), el("th", { class: "num", text: L.methColCount })])]),
          el("tbody", null, funnelRows.map(([k, v]) => el("tr", null, [el("td", { text: k }), el("td", { class: "num", text: String(v) })])))
        ])
      ])
    ]));

    /* Accordion 3: Provenance, SHA-256, Limitations & Corrections */
    const relName = (m && m.release) ? m.release : L.ribbonDefaultRelease;
    wrap.appendChild(makeAccordion("prov", L.expertAccProvTitle, [
      el("div", { class: "meth-grid" }, [
        el("div", { class: "meth-box" }, [
          el("h4", { text: L.methProvHeading }),
          el("ul", null, [
            el("li", { text: L.methProvRelease(m.release, fmtDate(m.generated_utc)) }),
            el("li", { text: L.methProvRecheck(fmtDate(m.last_recheck_utc)) }),
            el("li", { text: L.methProvModels((m.model_pairs || []).join("; ") || "n/a") }),
            el("li", { text: L.methProvVersions(m.schema_version, m.vocab_version, m.validator_version, m.normalizer_version) }),
            el("li", { class: "mono", text: L.methProvPrompt(m.prompt_sha256 || "n/a") }),
            el("li", { text: L.methProvLicense })
          ])
        ]),
        el("div", { class: "meth-box" }, [
          el("h4", { text: L.methCorrHeading }),
          el("ul", null, (L.methCorrItems || []).map(txt => el("li", { text: txt })))
        ]),
        el("div", { class: "meth-box" }, [
          el("h4", { text: L.methLimHeading(relName) }),
          el("ul", null, (L.methLimItems || []).map(txt => el("li", { text: txt })))
        ])
      ])
    ]));
  }

  function meter(parts) {
    const bar = el("div", { class: "meter", "aria-hidden": "true" });
    for (const [n, cls] of parts) {
      if (!n) continue;
      const seg = el("span", { class: "meter-seg " + cls });
      seg.style.flexGrow = String(n);
      bar.appendChild(seg);
    }
    return bar;
  }

  function renderSubstanceBanner() {
    const L = tr();
    const sb = document.getElementById("substance-banner");
    if (!sb) return;
    clear(sb);
    updateControlsVisibility();
    const show = Boolean(state.deepLinkSubstanceId) && state.activeTab === "matrix" && Boolean(DATA);
    sb.classList.toggle("hidden", !show);
    document.getElementById("panel-matrix").classList.toggle("has-profile", show);
    if (!show) return;
    const sid = state.deepLinkSubstanceId;
    const cat = DATA.catalog.find(c => c.id === sid);
    const list = consensusEdges().filter(e => e.substance_id === sid);
    const studies = new Set(list.map(e => e.pmcid)).size;
    const back = el("button", {
      type: "button", class: "btn-text", text: "← " + L.subBannerShowAll,
      onclick: () => {
        state.deepLinkSubstanceId = null;
        state.substance = "all";
        resetSelect("f-substance", "all");
        clearHashPreserveQuery();
        renderAll();
      }
    });
    const head = el("div", { class: "profile-head" }, [
      el("p", { class: "profile-eyebrow", text: L.profileEyebrow + " · " + cohortLabel(cat ? cat.cohort : "") }),
      el("h2", { class: "profile-name", text: cat ? cat.label : sid }),
      el("p", { class: "profile-ids", text: sid + (cat && cat.cas ? " · CAS " + cat.cas : "") })
    ]);
    sb.appendChild(back);
    if (!list.length) {
      sb.appendChild(el("div", { class: "profile-grid" }, [head, el("p", { class: "profile-none", text: L.profileNone })]));
      return;
    }
    head.appendChild(el("p", { class: "profile-total", text: L.profileStudies(studies, list.length) }));
    head.appendChild(el("button", { type: "button", class: "btn-primary", text: L.profileReadAll,
      onclick: () => {
        resetFilters();
        state.deepLinkSubstanceId = sid;
        state.substance = sid;
        resetSelect("f-substance", sid);
        renderAll();
        switchTab("cards", { push: true });
        focusHeading();
      }
    }));
    const h2h = DATA.head_to_head || [];
    const asRep = cat && h2h.some(x => (x.replacements || []).includes(cat.label));
    const asLeg = cat && h2h.some(x => (x.comparators || []).includes(cat.label));
    if (asRep || asLeg) {
      head.appendChild(el("button", {
        type: "button", class: "btn-secondary", text: asRep ? L.profileCompareRep : L.profileCompareLeg,
        onclick: () => {
          state.h2hRep = asRep ? cat.label : "all";
          state.h2hLeg = asRep ? "all" : cat.label;
          resetSelect("f-h2h-rep", state.h2hRep);
          resetSelect("f-h2h-leg", state.h2hLeg);
          state.h2hAll = false;
          renderCompare(consensusEdges());
          switchTab("compare", { push: true });
          focusHeading();
        }
      }));
    }
    const row = (cls, glyph, text, n) => el("li", null, [el("i", { class: "swatch " + cls, "aria-hidden": "true", text: glyph }), el("span", { text: text }), el("b", { text: String(n) })]);
    const nDir = d => list.filter(e => e.direction === d).length;
    const dirs = ["adverse_effect", "no_observed_effect", "unclear"];
    const tierGroups = [
      ["human", ["human_clinical", "human_observational"]], ["animal", ["animal"]],
      ["cells", ["in_vitro"]], ["other", ["cell_free", "in_silico", "unclear"]]
    ].map(([k, keys]) => [k, list.filter(e => keys.includes(e.evidence_tier)).length]);
    sb.appendChild(el("div", { class: "profile-grid" }, [
      head,
      el("div", { class: "profile-block" }, [
        el("h3", { text: L.profileFindings }),
        meter(dirs.map(d => [nDir(d), "m-" + DIR_CLASS[d]])),
        el("ul", { class: "profile-list" }, dirs.map(d => row("g-" + DIR_CLASS[d], DIR_GLYPH[d], L.directions[d], nDir(d)))),
        el("p", { class: "profile-warn", text: L.notABalance })
      ]),
      el("div", { class: "profile-block" }, [
        el("h3", { text: L.profileEvidence }),
        meter(tierGroups.map(([k, n]) => [n, "m-" + k])),
        el("ul", { class: "profile-list" }, tierGroups.map(([k, n]) => row("m-" + k, "", L.profileTiers[k], n))),
        tierGroups[0][1] ? null : el("p", { class: "profile-warn", text: L.profileNoHuman })
      ])
    ]));

    const order = { adverse_effect: 0, unclear: 1, no_observed_effect: 2 };
    const areas = DATA.endpoints
      .map(ep => [ep, list.filter(e => e.endpoint_category === ep).sort((x, y) => order[x.direction] - order[y.direction])])
      .filter(x => x[1].length)
      .sort((x, y) => y[1].length - x[1].length);
    sb.appendChild(el("div", { class: "profile-areas" }, [
      el("h3", { text: L.profileAreas }),
      el("p", { class: "profile-hint", text: L.profileAreasHint }),
      el("div", { class: "area-grid" }, areas.map(([ep, items]) => el("button", {
        type: "button", class: "area-row",
        "aria-label": endpointLabel(ep) + ": " + L.profileStudies(new Set(items.map(e => e.pmcid)).size, items.length),
        onclick: () => openMatrixDrawer(null, ep, cat ? cat.label : sid, items.map(e => e.edge_id))
      }, [
        el("span", { class: "area-name", text: endpointLabel(ep) }),
        el("span", { class: "area-dots", "aria-hidden": "true" }, items.map(e => el("i", { class: "ldot ldot-" + DIR_CLASS[e.direction] }))),
        el("span", { class: "area-n", text: String(items.length) })
      ])))
    ]));
  }

  function renderAll() {
    renderSubstanceBanner();
    renderCohortSeg();
    renderActiveFiltersBar();
    const edges = filteredEdges();
    const count = document.getElementById("result-count");
    if (count) count.textContent = tr().resultCount(edges.length, new Set(edges.map(e => e.pmcid)).size);
    renderMatrix(edges);
    renderCompare(consensusEdges());
    renderCards(edges);
  }

  function handleHash(moveFocus) {
    const h = window.location.hash || "";
    const mEdge = /^#edge\/([0-9a-f]{16})$/i.exec(h);
    if (mEdge) {
      state.deepLinkEdgeId = mEdge[1].toLowerCase();
      state.deepLinkPending = true;
      if (state.deepLinkSubstanceId) {
        state.deepLinkSubstanceId = null;
        state.substance = "all";
        const subSel = document.getElementById("f-substance");
        if (subSel) subSel.value = "all";
      }
      if (DATA) {
        const target = DATA.edges.find(e => e.edge_id === state.deepLinkEdgeId);
        if (target && target.status === "DISPUTED" && state.status !== "with_disputed") {
          state.status = "with_disputed";
          const stSel = document.getElementById("f-status");
          if (stSel) stSel.value = "with_disputed";
        }
        /* A link to one finding must always show it, whatever was filtered before. */
        if (target && !filteredEdges().includes(target)) {
          resetFilters();
          if (target.status === "DISPUTED") { state.status = "with_disputed"; resetSelect("f-status", "with_disputed"); }
        }
      }
      closeMatrixDrawer();
      switchTab("cards");
      if (DATA) {
        renderAll();
        const card = document.getElementById("card-" + state.deepLinkEdgeId);
        if (card && restoreTo === null) card.scrollIntoView({ block: "center" });
        if (moveFocus && card) { card.setAttribute("tabindex", "-1"); card.focus({ preventScroll: true }); }
      }
      return;
    }
    const mView = /^#view\/([a-z]+)$/.exec(h);
    if (!h || (mView && TAB_IDS.has(mView[1]))) {
      if (state.deepLinkSubstanceId) {
        state.deepLinkSubstanceId = null;
        state.substance = "all";
        resetSelect("f-substance", "all");
      }
      state.deepLinkEdgeId = null;
      switchTab(mView ? mView[1] : "overview");
      if (DATA) renderAll();
      if (moveFocus && mView) focusHeading();
      return;
    }
    let decodedHash = "";
    try {
      decodedHash = decodeURIComponent(h);
    } catch (_) {
      return;
    }
    const mSub = /^#substance\/((?:DTXSID\d+|POLY:[A-Z0-9_-]+))$/.exec(decodedHash);
    if (mSub) {
      const subId = mSub[1];
      if (!DATA || !DATA.catalog.some(c => c.id === subId)) return;
      state.deepLinkSubstanceId = subId;
      state.deepLinkEdgeId = null;
      state.substance = subId;
      state.page = 1;
      const subSel = document.getElementById("f-substance");
      if (subSel) {
        ensureSubstanceOption(subSel, subId);
        subSel.value = subId;
      }
      closeMatrixDrawer();
      switchTab("matrix");
      renderAll();
      updateTitle();
      if (restoreTo === null) window.scrollTo(0, 0);
      if (moveFocus) focusHeading();
    }
  }

  function wireEvents() {
    for (const btn of document.querySelectorAll(".lang-btn")) {
      btn.addEventListener("click", () => setLang(btn.dataset.lang, true));
    }

    const brandHome = document.getElementById("brand-home-btn");
    if (brandHome) brandHome.addEventListener("click", () => switchTab("overview", { push: true }));

    const ctaExplore = document.getElementById("cta-explore");
    if (ctaExplore) ctaExplore.addEventListener("click", () => switchTab("matrix", { push: true }));

    const ctaJoin = document.getElementById("cta-join");
    if (ctaJoin) {
      ctaJoin.addEventListener("click", () => {
        const sec = document.getElementById("overview-join");
        if (sec) scrollToId("overview-join");
      });
    }

    const moreBtn = document.getElementById("btn-more-filters");
    const advWrap = document.getElementById("controls-advanced");
    if (moreBtn && advWrap) {
      moreBtn.addEventListener("click", () => {
        state.advancedFiltersOpen = !state.advancedFiltersOpen;
        advWrap.classList.toggle("hidden", !state.advancedFiltersOpen);
        document.getElementById("controls-band").classList.toggle("is-open", state.advancedFiltersOpen);
        moreBtn.setAttribute("aria-expanded", state.advancedFiltersOpen ? "true" : "false");
        moreBtn.textContent = state.advancedFiltersOpen ? tr().btnLessFilters : tr().btnMoreFilters;
      });
    }

    const dlg = document.getElementById("matrix-drawer");
    const closeBtn = document.getElementById("drawer-close-btn");
    if (closeBtn) closeBtn.addEventListener("click", dismissDrawer);
    if (dlg) {
      dlg.addEventListener("click", ev => {
        if (ev.target === dlg) dismissDrawer();
      });
      dlg.addEventListener("cancel", ev => {
        ev.preventDefault();
        dismissDrawer();
      });
    }

    document.getElementById("f-substance").addEventListener("change", ev => { state.substance = ev.target.value; state.deepLinkSubstanceId = ev.target.value === "all" ? null : ev.target.value; state.page = 1; renderAll(); });
    document.getElementById("f-mixture").addEventListener("change", ev => { state.mixture = ev.target.value; state.page = 1; renderAll(); });
    document.getElementById("f-status").addEventListener("change", ev => { state.status = ev.target.value; state.page = 1; renderAll(); });
    document.getElementById("f-direction").addEventListener("change", ev => {
      state.direction = ev.target.value;
      if (state.direction === "disputed" && state.status !== "with_disputed") {
        state.status = "with_disputed";
        const stSel = document.getElementById("f-status");
        if (stSel) stSel.value = "with_disputed";
      }
      state.page = 1;
      renderAll();
    });
    document.getElementById("f-search").addEventListener("input", ev => { state.search = ev.target.value; state.page = 1; renderAll(); });

    const h2hRepEl = document.getElementById("f-h2h-rep");
    if (h2hRepEl) h2hRepEl.addEventListener("change", ev => { state.h2hRep = ev.target.value; renderCompare(consensusEdges()); });
    const h2hLegEl = document.getElementById("f-h2h-leg");
    if (h2hLegEl) h2hLegEl.addEventListener("change", ev => { state.h2hLeg = ev.target.value; renderCompare(consensusEdges()); });
    const h2hSharedEl = document.getElementById("f-h2h-shared");
    if (h2hSharedEl) h2hSharedEl.addEventListener("change", ev => { state.h2hSharedOnly = ev.target.checked; renderCompare(consensusEdges()); });

    document.getElementById("btn-reset").addEventListener("click", () => {
      const hiddenEdgeTarget = state.deepLinkEdgeId && DATA
        && !filteredEdges().some(e => e.edge_id === state.deepLinkEdgeId)
        && DATA.edges.some(e => e.edge_id === state.deepLinkEdgeId);
      resetFilters();
      closeMatrixDrawer();
      if (hiddenEdgeTarget) {
        const target = DATA.edges.find(e => e.edge_id === state.deepLinkEdgeId);
        if (target && target.status === "DISPUTED") state.status = "with_disputed";
        state.deepLinkPending = true;
      } else {
        state.deepLinkEdgeId = null;
        state.deepLinkPending = false;
      }
      state.h2hRep = "all"; state.h2hLeg = "all"; state.h2hSharedOnly = false;
      resetSelect("f-status", state.status);
      if (h2hRepEl) h2hRepEl.value = "all";
      if (h2hLegEl) h2hLegEl.value = "all";
      if (h2hSharedEl) h2hSharedEl.checked = false;
      if (!hiddenEdgeTarget) clearHashPreserveQuery();
      renderAll();
    });

    const tabs = Array.from(document.querySelectorAll(".tab"));
    tabs.forEach((btn, idx) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab, { push: true }));
      btn.addEventListener("keydown", ev => {
        let nextIdx = -1;
        if (ev.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
        else if (ev.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
        else if (ev.key === "Home") nextIdx = 0;
        else if (ev.key === "End") nextIdx = tabs.length - 1;
        if (nextIdx >= 0) {
          ev.preventDefault();
          switchTab(tabs[nextIdx].dataset.tab, { push: true });
          tabs[nextIdx].focus();
        }
      });
    });
    const goHelp = () => goToOverview("overview-join");
    document.getElementById("topbar-cta").addEventListener("click", goHelp);
    document.getElementById("vision-limit-cta").addEventListener("click", goHelp);
    document.getElementById("reach-cta").addEventListener("click", goHelp);
    window.addEventListener("popstate", onPopState);
    window.addEventListener("hashchange", onHashChange);
    window.addEventListener("scroll", () => { if (restoreTo === null) scrollAt.set(navEntry.tp, window.scrollY); }, { passive: true });
    document.getElementById("skip-link").addEventListener("click", () => focusHeading());
    wireFinder();
    NARROW_MQ.addEventListener("change", () => {
      if (!DATA) return;
      renderField();
      renderFaq();
      renderMatrix(filteredEdges());
    });
  }

  function init() {
    state.lang = getInitialLang();
    wireEvents();
    applyStaticTranslations();
    updateControlsVisibility();
    document.body.classList.add("on-overview");

    const cfgPromise = fetch("site-config.json", { credentials: "same-origin" })
      .then(resp => (resp.ok ? resp.json() : null))
      .then(raw => { CONFIG = sanitizeConfig(raw); })
      .catch(() => { CONFIG = sanitizeConfig(null); });

    const dataPromise = fetch("data/atlas.json", { credentials: "same-origin" })
      .then(resp => {
        if (!resp.ok) throw new Error("HTTP " + resp.status);
        return resp.json();
      });

    Promise.all([cfgPromise, dataPromise])
      .then(([, payload]) => {
        DATA = payload;
        state.tiers = new Set(TIER_ORDER.filter(t => DATA.evidence_tiers.includes(t)));
        renderProfileLinks();
        renderHeader();
        renderOverview();
        populateControls();
        renderGaps();
        renderMethodology();
        renderAll();
        markEntry();
        handleHash(false);
      })
      .catch(err => {
        state.loadError = err.message;
        const box = document.getElementById("load-error");
        if (box) {
          box.classList.remove("hidden");
          box.textContent = tr().loadError(err.message);
        }
      });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
