// PaperTrail web interface. Plain JavaScript, no build step.
// All external text is inserted with textContent, never as HTML.
"use strict";

const $ = (id) => document.getElementById(id);
const state = { config: null, report: null, running: false };

const BASIS_LABEL = {
  reported: "reported by authors",
  synthesized: "synthesized across papers",
  inferred: "inferred by PaperTrail",
};
const EVIDENCE_TEXT = {
  "metadata-only": "Metadata only. No abstract was available, so nothing was summarized.",
  abstract: "Abstract available; full text not reviewed.",
  "full-text": "Full text reviewed.",
};
const IMPACT_LABEL = {
  exceptional: "Exceptional impact",
  high: "High impact",
  moderate: "Moderate impact",
  low: "Limited impact so far",
  "too-early": "Too early to tell",
  unknown: "No impact data",
};
const IMPACT_RANK = { exceptional: 4, high: 3, moderate: 2, low: 1, "too-early": 0, unknown: 0 };
const impactLevel = (paper) => (paper.impact ? paper.impact.level : "unknown");
const BAND_CLASS = {
  "Highly relevant": "band-high",
  "Strongly relevant": "band-strong",
  "Moderately relevant": "band-moderate",
  "Indirectly relevant": "band-indirect",
  "Low relevance": "band-low",
};

// --- small DOM helpers -------------------------------------------------------------------

function el(tag, options = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(options)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "class") node.className = value;
    else if (key === "on") for (const [name, fn] of Object.entries(value)) node.addEventListener(name, fn);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of [].concat(children)) {
    if (child !== null && child !== undefined) node.append(child);
  }
  return node;
}

function safeLink(url, text) {
  // Only http(s) links from provider metadata are made clickable.
  if (typeof url !== "string" || !/^https?:\/\//i.test(url)) return null;
  return el("a", { href: url, target: "_blank", rel: "noopener noreferrer", text });
}

async function api(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      if (typeof body.detail === "string") message = body.detail;
      else if (Array.isArray(body.detail)) message = body.detail.map((d) => d.msg).join("; ");
    } catch (_) { /* keep the generic message */ }
    throw new Error(message);
  }
  return response.status === 204 ? null : response.json();
}

// --- configuration and form --------------------------------------------------------------

async function loadConfig() {
  const config = (state.config = await api("/api/config"));
  $("version").textContent = config.version;
  setUpModelChoice(config);
  $("years-back").value = config.default_years_back;
  $("max-results").max = config.max_search_results;
  $("max-results").value = config.max_search_results;
  $("max-hint").textContent = `Up to ${config.max_search_results} per session.`;

  for (const type of config.publication_types) {
    $("type-options").append(
      el("label", { class: "check" }, [el("input", { type: "checkbox", name: "types", value: type }), type]),
    );
  }
  for (const provider of config.providers) {
    const box = el("input", { type: "checkbox", name: "sources", value: provider.name, disabled: !provider.available });
    const label = provider.available ? provider.label : `${provider.label} (unavailable: ${provider.note})`;
    $("source-options").append(el("label", { class: provider.available ? "check" : "check disabled" }, [box, label]));
  }
  updateWindowHint();
}

// --- the AI model for a session ------------------------------------------------------------
// The page only ever learns whether a key is configured, never the key. The server
// checks the choice again: a provider without a key is refused there too.

const OTHER_MODEL = "other";
const NO_LLM = "none";
const MODEL_NAME = /^[A-Za-z0-9][A-Za-z0-9._:\/-]{0,99}$/;
const SAVED_CHOICE = "papertrail.llm-choice";
const NOTE_NO_LLM =
  "Free. Papers are found, de-duplicated, verified and ranked by keyword overlap. " +
  "No summaries and no written overview.";
const NOTE_OTHER_MODEL =
  "Any model your key can use. PaperTrail has not been tested with it. " +
  "A name the provider does not know stops the session with a message.";

function llmOption(provider) {
  return (state.config.llm_options || []).find((option) => option.provider === provider) || null;
}

function savedChoice() {
  try {
    const saved = JSON.parse(localStorage.getItem(SAVED_CHOICE) || "null");
    if (saved && typeof saved.provider === "string") return saved;
  } catch (_) { /* no stored choice, or storage is unavailable */ }
  return null;
}

function setUpModelChoice(config) {
  const options = config.llm_options || [];
  $("llm-keys").replaceChildren(...options.map((option) =>
    el("span", {
      class: option.key_configured ? "chip ok" : "chip",
      text: option.key_configured ? `${option.label} key found` : `${option.label}: no key`,
    })));
  const providers = options.map((option) =>
    el("option", {
      value: option.provider,
      disabled: !option.key_configured,
      text: option.key_configured
        ? option.label
        : `${option.label} (add ${option.provider.toUpperCase()}_API_KEY to .env)`,
    }));
  providers.push(el("option", { value: NO_LLM, text: "None: search only (free)" }));
  $("llm-provider").replaceChildren(...providers);

  const usable = (provider) => provider === NO_LLM || Boolean((llmOption(provider) || {}).key_configured);
  const saved = savedChoice();
  const provider = saved && usable(saved.provider) ? saved.provider : config.llm_provider;
  $("llm-provider").value = usable(provider) ? provider : NO_LLM;
  fillModels(saved && saved.provider === $("llm-provider").value ? saved.model : null);
  $("llm-provider").addEventListener("change", () => { fillModels(null); rememberChoice(); });
  $("llm-model").addEventListener("change", () => { showModelChoice(); rememberChoice(); });
  $("llm-model-custom").addEventListener("input", () => { showModelChoice(); rememberChoice(); });
}

function fillModels(preferred) {
  const option = llmOption($("llm-provider").value);
  const select = $("llm-model");
  if (!option) {
    select.replaceChildren(el("option", { value: "", text: "No AI model" }));
    select.disabled = true;
  } else {
    select.disabled = false;
    select.replaceChildren(
      ...option.suggested.map((model) =>
        el("option", { value: model.id, text: model.id === option.model ? `${model.id} (your default)` : model.id })),
      el("option", { value: OTHER_MODEL, text: "Another model…" }),
    );
    const wanted = preferred || option.model;
    if (option.suggested.some((model) => model.id === wanted)) {
      select.value = wanted;
    } else {
      select.value = OTHER_MODEL;
      $("llm-model-custom").value = wanted;
    }
  }
  showModelChoice();
}

function chosenModel() {
  if ($("llm-provider").value === NO_LLM) return null;
  return $("llm-model").value === OTHER_MODEL ? $("llm-model-custom").value.trim() : $("llm-model").value;
}

function showModelChoice() {
  const provider = $("llm-provider").value;
  const option = llmOption(provider);
  const other = Boolean(option) && $("llm-model").value === OTHER_MODEL;
  $("llm-model-custom").hidden = !other;
  const known = option ? option.suggested.find((model) => model.id === $("llm-model").value) : null;
  $("llm-hint").textContent = !option ? NOTE_NO_LLM : other ? NOTE_OTHER_MODEL : known ? known.note : "";

  const status = $("llm-status");
  const anyKey = (state.config.llm_options || []).some((o) => o.key_configured);
  status.classList.toggle("warn", !anyKey);
  if (!anyKey) status.textContent = "No AI key set: search-only mode (keyword relevance, no summaries)";
  else if (!option) status.textContent = "This session: search only, no AI model";
  else status.textContent = `This session: ${option.label} / ${chosenModel() || "…"}`;
}

function rememberChoice() {
  try {
    localStorage.setItem(SAVED_CHOICE, JSON.stringify({ provider: $("llm-provider").value, model: chosenModel() }));
  } catch (_) { /* the choice simply is not remembered */ }
}

function updateWindowHint() {
  const year = state.config ? state.config.current_year : new Date().getFullYear();
  const from = $("year-from").value, to = $("year-to").value;
  const back = parseInt($("years-back").value, 10);
  const last = to ? parseInt(to, 10) : year;
  const first = from ? parseInt(from, 10) : last - (Number.isFinite(back) ? back : 0);
  $("window-hint").textContent = `Will search publications from ${first} to ${last}.`;
}

function readForm() {
  const form = $("research-form");
  const number = (id) => ($(id).value === "" ? null : parseInt($(id).value, 10));
  const checked = (name) => [...form.querySelectorAll(`input[name="${name}"]:checked`)].map((i) => i.value);
  const cap = state.config ? state.config.max_search_results : 50;

  const topic = $("topic").value.trim();
  if (topic.length < 3) throw new Error("Please enter a research topic (at least 3 characters).");
  const yearsBack = number("years-back");
  if (yearsBack === null || yearsBack < 0 || yearsBack > 100) {
    throw new Error("Please say how many years back to look (0 to 100).");
  }
  const maxResults = number("max-results");
  if (maxResults === null || maxResults < 1 || maxResults > cap) {
    throw new Error(`Please say how many papers you want (1 to ${cap}).`);
  }
  const yearFrom = number("year-from"), yearTo = number("year-to");
  if (yearFrom !== null && yearTo !== null && yearFrom > yearTo) {
    throw new Error("“From year” must not be after “To year”.");
  }
  const llmModel = chosenModel();
  if ($("llm-provider").value !== NO_LLM && !MODEL_NAME.test(llmModel || "")) {
    throw new Error("Please enter the model name: letters, digits, dots, dashes, colons or slashes.");
  }
  return {
    topic,
    question: $("question").value.trim() || null,
    years_back: yearsBack,
    year_from: yearFrom,
    year_to: yearTo,
    max_results: maxResults,
    min_relevance: number("min-relevance"),
    publication_types: checked("types"),
    sources: checked("sources"),
    peer_review: $("peer-review").value,
    open_access_only: $("open-access").checked,
    min_impact: $("min-impact").value || null,
    min_citations: number("min-citations"),
    include_foundational: $("foundational").checked,
    use_cache: $("use-cache").checked,
    llm_provider: $("llm-provider").value,
    llm_model: llmModel,
  };
}

function setRunning(running) {
  state.running = running;
  $("start-button").disabled = running;
  $("start-button").textContent = running ? "Researching…" : "Start research";
}

function showFormError(message) {
  $("form-error").textContent = message || "";
  $("form-error").hidden = !message;
}

async function startResearch(event) {
  event.preventDefault();
  if (state.running) return;
  showFormError("");
  let request;
  try {
    request = readForm();
  } catch (error) {
    showFormError(error.message);
    return;
  }
  setRunning(true);
  $("progress-list").replaceChildren();
  $("progress-card").hidden = false;
  try {
    const { job_id } = await api("/api/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
    });
    followJob(job_id);
  } catch (error) {
    showFormError(error.message);
    setRunning(false);
  }
}

function addProgress(message) {
  $("progress-list").append(el("li", { text: message }));
}

function followJob(jobId) {
  const source = new EventSource(`/api/research/${jobId}/events`);
  source.addEventListener("progress", (event) => addProgress(JSON.parse(event.data).message));
  source.addEventListener("finished", async (event) => {
    source.close();
    setRunning(false);
    const result = JSON.parse(event.data);
    if (result.error) {
      addProgress(`Stopped: ${result.error}`);
      showFormError(result.error);
      return;
    }
    await openSession(result.session_id);
    loadSessions();
  });
  source.onerror = () => {
    if (source.readyState === EventSource.CLOSED) {
      setRunning(false);
      showFormError("Lost the connection to PaperTrail. Is the server still running?");
    }
  };
}

// --- results -----------------------------------------------------------------------------

async function openSession(sessionId, tabId) {
  try {
    state.report = await api(`/api/sessions/${encodeURIComponent(sessionId)}`);
  } catch (error) {
    showFormError(error.message);
    return;
  }
  renderReport();
  $("results").hidden = false;
  selectTab(tabId && $(tabId) ? tabId : "tab-top");
  history.replaceState(null, "", `#session=${encodeURIComponent(sessionId)}`);
  $("results-heading").focus();
}

// A link such as /#session=<id>&tab=synthesis reopens a saved session directly.
function openSessionFromLink() {
  const params = new URLSearchParams(window.location.hash.slice(1));
  const sessionId = params.get("session");
  if (sessionId) openSession(sessionId, `tab-${params.get("tab") || "top"}`);
}

function renderReport() {
  const report = state.report;
  const request = report.request, log = report.search_log;
  $("results-heading").textContent = `Results: ${request.topic}`;
  $("results-meta").textContent =
    `${report.papers.length} papers · published ${request.year_from}–${request.year_to} · ` +
    `searched ${log.searched_at.slice(0, 10)} · ${log.llm_model ? `${log.llm_provider} / ${log.llm_model}` : "no LLM"}`;
  for (const format of ["markdown", "bibtex", "csv", "json"]) {
    $(`export-${format}`).href = `/api/sessions/${encodeURIComponent(report.id)}/export?format=${format}`;
  }
  renderTopList();
  renderBestBets();
  renderByYear();
  renderSynthesis();
  renderRecord();
}

function sortedPapers(mode) {
  const papers = [...state.report.papers];
  const score = (p) => (p.relevance ? p.relevance.total : 0);
  if (mode === "newest") papers.sort((a, b) => (b.year || 0) - (a.year || 0) || score(b) - score(a));
  else if (mode === "citations") papers.sort((a, b) => (b.citation_count ?? -1) - (a.citation_count ?? -1));
  else if (mode === "impact") papers.sort((a, b) => IMPACT_RANK[impactLevel(b)] - IMPACT_RANK[impactLevel(a)] || score(b) - score(a));
  else papers.sort((a, b) => score(b) - score(a));
  return papers;
}

function renderTopList() {
  const list = $("top-list");
  list.replaceChildren();
  const papers = sortedPapers($("sort").value);
  if (!papers.length) {
    const runs = state.report.search_log.providers;
    const unreachable = !runs.some((r) => r.records_retrieved > 0) && runs.some((r) => r.errors.length);
    list.append(el("p", { class: "card", text: unreachable
      ? "No papers were found, because the academic sources could not be reached. Check your internet connection and try again. The Search record tab shows what each source reported."
      : "No papers met the filters and relevance threshold. Try a wider year range or a lower minimum relevance." }));
    return;
  }
  for (const paper of papers) list.append(paperCard(paper, "top"));
}

// Same rule as ResearchReport.best_bets() on the server: a strong match (75+, assessed by
// the LLM) with high or exceptional impact, not retracted, no conflict with the registry.
function renderBestBets() {
  const box = $("best-bets");
  const score = (p) => (p.relevance ? p.relevance.total : 0);
  const picks = state.report.papers
    .filter((p) => score(p) >= 75 && p.relevance.method !== "lexical-heuristic" && IMPACT_RANK[impactLevel(p)] >= 3
      && !p.is_retracted && p.verification.status !== "conflict")
    .sort((a, b) => IMPACT_RANK[impactLevel(b)] - IMPACT_RANK[impactLevel(a)] || score(b) - score(a))
    .slice(0, 5);
  box.replaceChildren();
  box.hidden = picks.length === 0;
  if (!picks.length) return;
  box.append(
    el("h3", { text: "Where to start" }),
    el("p", { class: "hint", text: "Strong matches for your question that are also well regarded (relevance 75 or more, high or exceptional impact)." }),
    el("ul", { class: "point-list" }, picks.map((p) => el("li", {}, [
      `${p.title} (${p.year ?? "year unknown"}${p.outside_window ? ", older work outside your year range" : ""}). ${p.impact.basis}`, citeButtons([p.ref]),
    ]))),
  );
}

function renderByYear() {
  const panel = $("panel-year");
  panel.replaceChildren();
  const groups = new Map();
  for (const paper of state.report.papers) {
    const key = paper.year ?? "Year unknown";
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(paper);
  }
  const years = [...groups.keys()].sort((a, b) => (typeof b === "number" ? b : -1) - (typeof a === "number" ? a : -1));
  for (const year of years) {
    const papers = groups.get(year).sort((a, b) => (b.relevance?.total || 0) - (a.relevance?.total || 0));
    panel.append(el("h3", { text: `${year} (${papers.length})` }));
    for (const paper of papers) panel.append(paperCard(paper, "year"));
  }
}

function llmUsage(log) {
  const calls = `${log.llm_calls} LLM call${log.llm_calls === 1 ? "" : "s"}`;
  const input = log.llm_input_tokens || 0, output = log.llm_output_tokens || 0;
  if (!input && !output) return calls;
  return `${calls} (${input.toLocaleString("en-US")} input and ${output.toLocaleString("en-US")} output tokens, as reported by the provider)`;
}

function chip(text, extra = "") {
  return el("span", { class: `chip ${extra}`.trim(), text });
}

function paperCard(paper, scope) {
  const rel = paper.relevance;
  const card = el("article", { class: "card paper", id: `${scope}-paper-${paper.ref}` });

  const scoreBox = el("div", { class: `score ${rel ? BAND_CLASS[rel.band] || "" : ""}` }, [
    el("strong", { text: rel ? String(rel.total) : "–" }),
    el("span", { text: rel ? rel.band : "not scored" }),
  ]);
  scoreBox.setAttribute("aria-label", rel ? `Relevance ${rel.total} out of 100, ${rel.band}` : "Not scored");

  const titleLink = safeLink(paper.url || (paper.doi ? doiUrl(paper.doi) : null), paper.title);
  const title = el("h3", {}, [`[${paper.ref}] `, titleLink || paper.title]);
  const authors = paper.authors.map((a) => a.name);
  const authorText = authors.length > 6 ? `${authors.slice(0, 6).join(", ")}, et al.` : authors.join(", ") || "Unknown author";
  const meta = el("p", { class: "meta", text: `${authorText} · ${paper.year ?? "year unknown"} · ${paper.venue || "venue unavailable"}` });

  const chips = el("div", { class: "chips" }, [
    chip(paper.publication_type),
    paper.peer_review_status === "preprint" ? chip("not peer reviewed") : null,
    paper.is_open_access ? chip("open access") : null,
    chip(`verification: ${paper.verification.status}`, paper.verification.status === "conflict" ? "danger" : ""),
    chip(`evidence: ${paper.evidence_level}`),
    chip(IMPACT_LABEL[impactLevel(paper)] || impactLevel(paper), `impact-${impactLevel(paper)}`),
    paper.citation_count !== null && paper.citation_count !== undefined
      ? chip(`${paper.citation_count} citations (${paper.citation_source})`) : null,
    paper.outside_window ? chip("older work, outside your year range", "warn") : null,
  ]);

  card.append(el("div", { class: "paper-head" }, [scoreBox, el("div", {}, [title, meta])]), chips);
  if (paper.is_retracted) card.append(el("p", { class: "flag retracted", text: "Retracted: at least one source marks this work as retracted." }));
  if (rel) card.append(el("p", { class: "why" }, [el("strong", { text: "Why it matches: " }), rel.explanation]));

  const details = el("details", {}, [el("summary", { text: "Summary, score breakdown and sources" })]);
  const dl = el("dl");
  const row = (term, content) => { if (content) dl.append(el("dt", { text: term }), el("dd", {}, content)); };

  if (paper.analysis) {
    row("Summary", paper.analysis.summary);
    if (paper.analysis.key_findings.length) {
      row("Key findings (as stated in the abstract)", el("ul", {}, paper.analysis.key_findings.map((f) => el("li", { text: f }))));
    }
    row("Methodology", paper.analysis.methodology || "Not stated in the abstract.");
    row("Limitations", paper.analysis.limitations || "Not stated in the abstract.");
    for (const warning of paper.analysis.grounding_warnings) dl.append(el("p", { class: "flag", text: warning }));
  }
  row("Evidence", EVIDENCE_TEXT[paper.evidence_level] || paper.evidence_level);
  if (rel) {
    const bars = el("div", { class: "breakdown" });
    const bar = (label, value, max) => bars.append(
      el("span", { text: label }),
      el("meter", { min: 0, max, value, "aria-label": `${label}: ${value} of ${max}` }),
      el("span", { text: `${value}/${max}` }),
    );
    bar("Topic alignment", rel.topic_alignment, 40);
    bar("Research question", rel.question_alignment, 30);
    bar("Method and domain", rel.method_domain, 20);
    bar("Requested scope", rel.scope_alignment, 10);
    row("Score breakdown", bars);
    row("Scoring basis", `${rel.evidence_basis}. Method: ${rel.method}. Confidence: ${rel.confidence}.`);
    if (rel.matched_concepts.length) row("Relevant concepts", rel.matched_concepts.join(", "));
  }
  if (paper.impact) {
    const i = paper.impact, numbers = [];
    if (i.citation_percentile !== null) numbers.push(`citation percentile ${Math.round(i.citation_percentile)}`);
    if (i.fwci !== null) numbers.push(`field-weighted citation impact ${i.fwci.toFixed(2)} (1.0 is average)`);
    if (i.venue_citedness !== null && i.venue_type !== "repository") numbers.push(`venue citation rate ${i.venue_citedness.toFixed(1)}`);
    if (i.venue_core_listed) numbers.push("venue on the CWTS core list");
    row("Impact", `${IMPACT_LABEL[i.level] || i.level}. ${i.basis}${numbers.length ? ` Data from ${i.source}: ${numbers.join("; ")}.` : ""}`);
  }
  const checks = [...paper.verification.checks, ...paper.verification.issues];
  row("Verification", `${paper.verification.status}${checks.length ? `: ${checks.join("; ")}` : ""}`);
  row("Found via", paper.sources.join(", "));
  if (paper.versions.length > 1) {
    row("Versions found", el("ul", {}, paper.versions.map((v) =>
      el("li", { text: `${v.publication_type}, ${v.year ?? "year unknown"}, via ${v.provider}${v.venue ? ` (${v.venue})` : ""}` }))));
  }
  details.append(dl);
  for (const flag of paper.flags) details.append(el("p", { class: "flag", text: flag }));

  const links = el("div", { class: "links" }, [
    paper.doi ? safeLink(doiUrl(paper.doi), `DOI: ${paper.doi}`) : null,
    safeLink(paper.url, "Publication page"),
    safeLink(paper.open_access_url, "Open-access copy"),
    el("button", { type: "button", class: "link", text: "Copy citation", on: { click: (e) => copyCitation(paper, e.target) } }),
  ]);
  details.append(links);
  card.append(details);
  return card;
}

const DOI_PLAIN = { "%2F": "/", "%3A": ":", "%3B": ";", "%24": "$", "%26": "&", "%2B": "+", "%3D": "=", "%40": "@" };

function doiUrl(doi) {
  // Every character that could end the link, or cut the DOI short ("#", "?"), is
  // encoded. Written to give the same result as doi_url() in core/text.py.
  const encoded = encodeURIComponent(doi)
    .replace(/%(?:2F|3A|3B|24|26|2B|3D|40)/gi, (code) => DOI_PLAIN[code.toUpperCase()])
    .replace(/[()']/g, (ch) => `%${ch.charCodeAt(0).toString(16).toUpperCase()}`);
  return `https://doi.org/${encoded}`;
}

function referenceText(paper) {
  const authors = paper.authors.map((a) => a.name);
  const names = authors.length > 6 ? `${authors.slice(0, 6).join(", ")}, et al.` : authors.join(", ") || "Unknown author";
  const link = paper.doi ? doiUrl(paper.doi) : paper.url || "";
  return `${names} (${paper.year ?? "n.d."}). ${paper.title.replace(/\.$/, "")}. ${paper.venue ? `${paper.venue}. ` : ""}${link}`.trim();
}

async function copyCitation(paper, button) {
  try {
    await navigator.clipboard.writeText(referenceText(paper));
    button.textContent = "Copied";
  } catch (_) {
    button.textContent = "Copy failed";
  }
  setTimeout(() => (button.textContent = "Copy citation"), 1500);
}

function citeButtons(refs) {
  const span = el("span");
  for (const ref of refs) {
    span.append(" ", el("button", {
      type: "button", class: "cite", text: `[${ref}]`, "aria-label": `Go to paper ${ref}`,
      on: { click: () => jumpToPaper(ref) },
    }));
  }
  return span;
}

function jumpToPaper(ref) {
  selectTab("tab-top");
  const card = $(`top-paper-${ref}`);
  if (!card) return;
  card.querySelector("details").open = true;
  card.scrollIntoView({ block: "start" });
  card.querySelector("h3").setAttribute("tabindex", "-1");
  card.querySelector("h3").focus({ preventScroll: true });
}

const CITED = /\[(\d+(?:,\s*\d+)*)\]/g;

function cited(text, tag = "span", options = {}) {
  // The text, with each "[3, 9]" marker in it turned into buttons that jump to the paper.
  const node = el(tag, options);
  let last = 0;
  for (const match of text.matchAll(CITED)) {
    node.append(text.slice(last, match.index));
    node.append(citeButtons(match[1].split(",").map((n) => parseInt(n, 10))));
    last = match.index + match[0].length;
  }
  node.append(text.slice(last));
  return node;
}

function uncited(refs, text) {
  // The references to name after a statement: those its own text does not already show.
  const shown = new Set();
  for (const match of text.matchAll(CITED)) {
    for (const n of match[1].split(",")) shown.add(parseInt(n, 10));
  }
  return refs.filter((ref) => !shown.has(ref));
}

function proseWithCitations(text) {
  return cited(text, "p", { class: "prose" });
}

function pointList(points, showBasis = true) {
  return el("ul", { class: "point-list" }, points.map((point) =>
    el("li", {}, [
      cited(point.text), citeButtons(uncited(point.paper_refs, point.text)), " ",
      showBasis ? el("span", { class: "basis", text: BASIS_LABEL[point.basis] || point.basis }) : null,
    ])));
}

function renderSynthesis() {
  const panel = $("panel-synthesis");
  panel.replaceChildren();
  const s = state.report.synthesis;
  const card = el("div", { class: "card" });
  panel.append(card);

  if (!s.available) {
    card.append(el("p", { class: "notice", text: s.notes.join(" ") || "No written synthesis is available for this session." }));
  } else {
    card.append(el("p", { class: "hint", text: "Each statement is labelled as reported by authors, synthesized across papers, or inferred by PaperTrail. Bracketed numbers jump to the paper." }));
  }
  const section = (title, content) => { if (content) card.append(el("h3", { text: title }), content); };

  if (s.executive_summary) section("Executive summary", proseWithCitations(s.executive_summary));
  if (s.foundational.length) {
    section("Foundational and background work", el("ul", { class: "point-list" }, s.foundational.map((i) => el("li", {}, [cited(i.reason), citeButtons([i.paper_ref])]))));
  }
  if (s.evolution.length) {
    section("Year-by-year evolution", el("ul", { class: "point-list" }, s.evolution.map((y) =>
      el("li", {}, [el("strong", { text: `${y.year}: ` }), cited(y.summary), citeButtons(uncited(y.paper_refs, y.summary))]))));
  }
  if (s.themes.length) {
    section("Major research themes", el("ul", { class: "point-list" }, s.themes.map((t) =>
      el("li", {}, [el("strong", { text: `${t.name}: ` }), cited(t.description), citeButtons(uncited(t.paper_refs, t.description))]))));
  }
  const lists = [
    ["Common methodologies", s.methodologies],
    ["Emerging approaches", s.emerging_approaches],
    ["Areas of agreement", s.agreements],
    ["Areas of disagreement", s.disagreements],
    ["Limitations of existing research", s.limitations],
  ];
  for (const [title, points] of lists) if (points.length) section(title, pointList(points));
  if (s.research_gaps.length) {
    card.append(
      el("h3", { text: "Potential research gaps" }),
      el("p", { class: "notice", text: "These are hypotheses inferred from the papers retrieved in this search window. A topic missing here may still be well studied elsewhere; check before claiming novelty." }),
      pointList(s.research_gaps),
    );
  }
  if (s.future_directions.length) section("Suggested future research directions", pointList(s.future_directions));
  if (s.reading_order.length) {
    section("Recommended reading order", el("ol", { class: "point-list" }, s.reading_order.map((i) => el("li", {}, [cited(i.reason), citeButtons([i.paper_ref])]))));
  }
  if (s.available && s.notes.length) section("Synthesis notes", el("ul", {}, s.notes.map((n) => el("li", { text: n }))));
}

function renderRecord() {
  const panel = $("panel-record");
  panel.replaceChildren();
  const report = state.report, log = report.search_log, analysis = report.analysis;
  const card = el("div", { class: "card" });
  panel.append(card);

  card.append(el("h3", { text: "Topic and scope" }), el("p", { text: analysis.scope || analysis.refined_topic }));
  if (analysis.key_concepts.length) card.append(el("p", {}, [el("strong", { text: "Key concepts: " }), analysis.key_concepts.join(", ")]));
  if (analysis.synonyms.length) card.append(el("p", {}, [el("strong", { text: "Synonyms and related terms: " }), analysis.synonyms.join(", ")]));
  if (analysis.related_areas.length) card.append(el("p", {}, [el("strong", { text: "Related areas: " }), analysis.related_areas.join(", ")]));

  card.append(el("h3", { text: "Queries" }), el("ul", {}, log.queries.map((q) => el("li", { text: q }))));
  card.append(el("h3", { text: "Sources searched" }), el("ul", {}, log.providers.map((run) => {
    let text = run.skipped_reason
      ? `${run.provider}: skipped (${run.skipped_reason})`
      : `${run.provider}: ${run.queries_run} queries, ${run.records_retrieved} records`;
    if (run.errors.length) text += `; problems: ${run.errors.join("; ")}`;
    return el("li", { text });
  })));
  card.append(el("h3", { text: "Pipeline" }), el("p", {
    text: `${log.candidates_retrieved} records retrieved, ${log.candidates_after_dedup} unique works after de-duplication, ` +
      `${log.candidates_scored} scored for relevance, ${report.papers.length} selected. ${llmUsage(log)}. ` +
      `Searched ${log.searched_at}.`,
  }));
  card.append(el("h3", { text: "Limitations of this search" }), el("ul", {}, log.limitations.map((l) => el("li", { text: l }))));
  card.append(el("p", { class: "hint", text: `Session ${report.id} · PaperTrail ${report.papertrail_version}` }));
}

// --- tabs --------------------------------------------------------------------------------

function selectTab(tabId) {
  for (const tab of document.querySelectorAll('[role="tab"]')) {
    const selected = tab.id === tabId;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    $(tab.getAttribute("aria-controls")).hidden = !selected;
  }
}

function onTabKey(event) {
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const index = tabs.indexOf(event.target);
  const move = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
  if (!move) return;
  const next = tabs[(index + move + tabs.length) % tabs.length];
  selectTab(next.id);
  next.focus();
}

// --- saved sessions ----------------------------------------------------------------------

async function loadSessions() {
  const list = $("session-list");
  let sessions = [];
  try {
    sessions = await api("/api/sessions");
  } catch (_) { /* leave the list empty */ }
  list.replaceChildren();
  if (!sessions.length) {
    list.append(el("li", { class: "hint", text: "No saved sessions yet." }));
    return;
  }
  for (const session of sessions) {
    list.append(el("li", {}, [
      el("span", { text: `${session.created_at.slice(0, 10)} · ${session.topic} · ${session.paper_count} papers (${session.year_from}–${session.year_to})` }),
      el("span", { class: "session-actions" }, [
        el("button", { type: "button", class: "link", text: "Open", on: { click: () => openSession(session.id) } }),
        el("button", { type: "button", class: "link", text: "Delete", "aria-label": `Delete session ${session.topic}`, on: { click: () => deleteSession(session) } }),
      ]),
    ]));
  }
}

async function deleteSession(session) {
  if (!window.confirm(`Delete the saved session “${session.topic}”?`)) return;
  try {
    await api(`/api/sessions/${encodeURIComponent(session.id)}`, { method: "DELETE" });
  } catch (error) {
    showFormError(error.message);
  }
  if (state.report && state.report.id === session.id) {
    $("results").hidden = true;
    history.replaceState(null, "", window.location.pathname);
  }
  loadSessions();
}

// --- start -------------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
  $("research-form").addEventListener("submit", startResearch);
  for (const id of ["years-back", "year-from", "year-to"]) $(id).addEventListener("input", updateWindowHint);
  $("min-relevance").addEventListener("input", (e) => ($("min-relevance-out").textContent = e.target.value));
  $("sort").addEventListener("change", renderTopList);
  for (const tab of document.querySelectorAll('[role="tab"]')) {
    tab.addEventListener("click", () => selectTab(tab.id));
    tab.addEventListener("keydown", onTabKey);
  }
  loadConfig().catch((error) => {
    $("llm-status").textContent = "Could not load configuration";
    showFormError(error.message);
  });
  loadSessions();
  openSessionFromLink();
});
