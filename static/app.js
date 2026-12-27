import { initAddCity, translateAddCity } from "./add-city.js";
import { $, el, getJson, hostOf, link } from "./dom.js";
import { formatDate, language, pick, setLanguage, t, translatePage } from "./i18n.js";
import { initPanelWidth } from "./panel.js";
import { quoteBlock } from "./quote.js";

const LETTER = { dexa: "D", blood: "B" };

const state = { city: null, category: "", unconfirmed: false, features: new Set(), selected: null, scroll: null };
let catalog, providers;

const map = L.map("map");
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);
const cluster = L.markerClusterGroup({
  maxClusterRadius: 36,
  showCoverageOnHover: false,
  iconCreateFunction: (c) => L.divIcon({ className: "", iconSize: [36, 36], html: clusterPin(c.getAllChildMarkers().map((marker) => marker.options.service)) }),
}).addTo(map);
const legend = L.control({ position: "bottomleft" });
legend.onAdd = () => L.DomUtil.create("div", "legend");
legend.addTo(map);
const chosen = L.layerGroup().addTo(map);  // the selected provider, never hidden in a cluster
initPanelWidth(() => map.invalidateSize({ pan: false }));

const address = (p) => `${p.address.street}, ${p.address.postcode} ${p.address.city}`;

// ---------- filter ----------
function fits(service) {
  const ids = new Set(service.features.map((f) => f.id));
  return (!state.category || service.category === state.category)
    && (state.unconfirmed || service.status === "confirmed")
    && [...state.features].every((id) => ids.has(id));
}
/** From A to Z in the chosen language, "Wien 2" before "Wien 10". */
const byName = (a, b) => a.name.localeCompare(b.name, language(), { numeric: true });
const visible = () => providers.filter((p) => p.region === state.city.id && p.services.some(fits)).sort(byName);
/** The service that decides colour and details: the one that fits the filter. */
const mainService = (p) => p.services.find(fits) || p.services[0];
/** Regular expressions found this provider: what they did not find can still be on the website. */
const byRegex = (p) => p.checked_by === "regular expressions";

function checkbox(feature, className = "chip") {
  return el("label", { className },
    el("span", { textContent: pick(feature.label) }),
    el("input", { type: "checkbox", checked: state.features.has(feature.id), onchange: (event) => {
      state.features[event.target.checked ? "add" : "delete"](feature.id);
      update();
    } }));
}

/** All, DEXA, blood lab, each with its number of addresses in this city. */
function drawTabs() {
  const here = providers.filter((p) => p.region === state.city.id);
  const services = here.flatMap((p) => p.services).filter((s) => state.unconfirmed || s.status === "confirmed");
  const tabs = [{ id: "", text: t("all") }, ...catalog.categories.map((c) => ({ id: c.id, text: pick(c.label) }))];
  const hadFocus = $("categories").contains(document.activeElement);
  $("categories").replaceChildren(...tabs.map(({ id, text }) => {
    const number = services.filter((s) => !id || s.category === id).length;
    const button = el("button", { type: "button", onclick: () => {
      state.category = id;
      state.features.clear();
      drawFilters();
      update();
    } }, el("span", { textContent: text }), el("small", { textContent: number }));
    button.dataset.id = id;
    button.setAttribute("aria-pressed", state.category === id);
    return button;
  }));
  if (hadFocus) $("categories").querySelector("[aria-pressed=true]").focus();
}

function drawFilters() {
  $("city").replaceChildren(...catalog.cities.map((city) =>
    el("option", { value: city.id, textContent: pick(city.label), selected: city === state.city })));
  const category = catalog.categories.find((c) => c.id === state.category);
  // What am I looking for with this choice?
  const about = el("p", { className: "note", textContent: category ? pick(category.description) : t("aboutAll") });
  if (!category) {
    $("features").replaceChildren(about);
    return;
  }
  const inGroup = (id) => catalog.features.filter((f) => f.category === state.category && f.group === id);
  const groups = catalog.groups.filter((group) => group.category === state.category).map((group) =>
    el("fieldset", {}, el("legend", { textContent: pick(group.label) }), ...inGroup(group.id).map((f) => checkbox(f))));
  // A feature without a group is important: always visible, above the groups
  $("features").replaceChildren(about, ...inGroup(null).map((f) => checkbox(f, "switch")),
    el("details", { open: state.features.size > 0 }, el("summary", {}, t("moreFilters"), el("b", { id: "chosen" })), ...groups));
}

// ---------- map and list ----------
function pin(p) {
  const service = mainService(p);
  return el("div", { className: `pin ${service.category} ${service.status}` }, el("span", { textContent: LETTER[service.category] }));
}

/** Number of providers: one colour for one category, two halves for both. A half is striped if it has an unconfirmed provider. */
function clusterPin(services) {
  const categories = catalog.categories.map((c) => c.id).filter((id) => services.some((service) => service.category === id));
  const halves = categories.map((id) => {
    const striped = services.some((service) => service.category === id && service.status === "unconfirmed");
    return el("i", { className: `${id} ${striped ? "unconfirmed" : ""}` });
  });
  const number = el("span", { className: `${categories[0]} ${categories.length > 1 ? "mixed" : ""}`, textContent: services.length });
  return el("div", { className: "cluster" }, ...halves, number);
}

/** The stripes of unconfirmed providers, in the colour of the chosen category, or in both colours for "all". */
const stripes = () => catalog.categories.filter((c) => !state.category || c.id === state.category).map((c) => el("i", { className: `${c.id} unconfirmed` }));

function drawLegend() {
  const entry = (className, letter, text) => el("span", {}, el("i", { className }, el("b", { textContent: letter })), text);
  $("stripes").replaceChildren(...stripes());
  legend.getContainer().replaceChildren(
    ...catalog.categories.map((c) => entry(`pin ${c.id}`, LETTER[c.id], pick(c.label))),
    ...(state.unconfirmed ? [el("span", {}, el("span", { className: "swatch" }, ...stripes()), t("unconfirmed"))] : []));
}

/** One provider in the list: name, address, price and what the website says about a referral. */
function card(p) {
  const service = mainService(p);
  const tags = [
    service.status === "unconfirmed" && ["open", t("unconfirmed")],
    service.referral_needed === "no" && ["ok", t("noReferral")],
    service.referral_needed === "yes" && ["open", t("withReferral")],
    service.referral_needed === "not_mentioned" && !byRegex(p) && ["unknown", t("referralNotMentioned")],
  ].filter(Boolean).map(([kind, text]) => el("em", { className: `tag ${kind}`, textContent: text }));
  const open = () => {
    select(p.id);
    if (p.location) map.setView(p.location, Math.max(map.getZoom(), 13)); // a few addresses are not on the map
  };
  const button = el("button", { type: "button", onclick: open }, pin(p),
    el("span", {},
      el("strong", { textContent: p.name }),
      el("small", { textContent: address(p) }),
      service.price.text && el("small", { className: "price", textContent: pick(service.price.text) }),
      tags.length > 0 && el("span", { className: "tags" }, ...tags)));
  button.dataset.id = p.id;
  return el("li", {}, button);
}

function emptyText() {
  const category = catalog.categories.find((c) => c.id === state.category);
  const inCity = providers.some((p) => p.region === state.city.id && p.services.some((s) => s.category === state.category));
  return category && !inCity ? t("nothingInCity")(pick(state.city.label), pick(category.label)) : t("empty");
}

function drawMarkers(shown) {
  cluster.clearLayers();
  chosen.clearLayers();
  $("map").classList.toggle("has-selection", Boolean(state.selected));
  const others = [];
  for (const p of shown.filter((item) => item.location)) {
    const selected = p.id === state.selected;
    const icon = L.divIcon({ className: selected ? "selected" : "", iconSize: [28, 28], html: pin(p) });
    const marker = L.marker([p.location.lat, p.location.lng], {
      icon, title: p.name, alt: p.name, zIndexOffset: selected ? 1000 : 0, service: mainService(p),
    });
    marker.on("click", () => select(p.id));
    if (selected) chosen.addLayer(marker);
    else others.push(marker);
  }
  cluster.addLayers(others);
}

function update() {
  const shown = visible();
  if (state.selected && !shown.some((p) => p.id === state.selected)) closeDetail();
  drawTabs();
  drawLegend();
  drawMarkers(shown);
  $("count").textContent = t("count")(new Set(shown.map((p) => p.provider)).size, shown.length);
  $("reset").hidden = !(state.category || state.features.size);
  if ($("chosen")) $("chosen").textContent = state.features.size || "";
  $("list").replaceChildren(...(shown.length ? shown.map(card) : [el("li", { className: "empty", textContent: emptyText() })]));
}

function showCity() {
  const points = visible().filter((p) => p.location).map((p) => [p.location.lat, p.location.lng]);
  if (points.length) map.fitBounds(L.latLngBounds(points).pad(0.1));
  else map.setView(state.city.center, state.city.zoom);
}

// ---------- details ----------
function select(id) {
  if (!state.selected) state.scroll = [$("panel").scrollTop, window.scrollY];  // where the list was, for the way back
  state.selected = id;
  update();
  drawDetail();
  showDetail(true);
  $("panel").scrollTop = 0;
  if (innerWidth <= 760) window.scrollTo(0, 0);
}
function showDetail(open) {
  document.body.classList.toggle("detail-open", open);
  $("detail").hidden = !open;
  $("filters").hidden = $("results").hidden = open;
}
function closeDetail() {
  state.selected = null;
  showDetail(false);
}
/** Back to the list, at the place where the user left it. */
function backToList() {
  const id = state.selected;
  closeDetail();
  update();
  $("list").querySelector(`[data-id="${id}"]`)?.focus({ preventScroll: true });
  $("panel").scrollTop = state.scroll[0];
  window.scrollTo(0, state.scroll[1]);
}
const drawDetail = () => $("detail").replaceChildren(...detail(providers.find((p) => p.id === state.selected)));

const row = (label, value, proof) => el("div", {}, el("dt", { textContent: label }), el("dd", {}, value, proof));

function detail(p) {
  const service = mainService(p);
  const category = catalog.categories.find((c) => c.id === service.category);
  const labels = new Map(catalog.features.map((f) => [f.id, pick(f.label)]));
  const confirmed = service.status === "confirmed";
  const phone = p.contact.phone;
  const referral = { yes: t("needed"), no: t("notNeeded") }[service.referral_needed] || (byRegex(p) ? t("notRead") : t("notMentioned")[service.category]);
  const { source } = service.evidence;
  const reason = { yes: t("needed"), personal: t("reasonPersonal"), no: t("notNeeded") }[service.medical_reason_needed] || t(byRegex(p) ? "notRead" : "reasonNotMentioned");
  const reasonProof = service.medical_reason_proof && el("details", {}, el("summary", { textContent: t("showProof") }), quoteBlock(service.medical_reason_proof));
  // The most important question about DEXA: does it also measure fat and muscle, or only the bones?
  // For a blood test the sentence is only shown if it is not from the website of the provider.
  const proof = service.category === "dexa" || source !== "website" ? [
    el("h3", { textContent: confirmed ? t("proofTitle")[service.category] : t(source === "review" ? "whatReviewSays" : "whatItSays") }),
    el("p", { className: "fine", textContent: t(!confirmed ? "proofUnconfirmed" : { website: "proofConfirmed", profile: "proofProfile", review: "proofReview" }[source]) }),
    quoteBlock(service.evidence),
  ] : [];

  return [
    el("div", { className: "back-bar" },
      el("button", { type: "button", className: "back", onclick: backToList }, el("span", { className: "arrow", ariaHidden: "true" }), t("back"))),
    el("div", { className: "tags" },
      el("em", { className: `tag ${service.category}`, textContent: pick(category.service_label) }),
      el("em", { className: `tag ${confirmed ? "ok" : "open"}`, textContent: confirmed ? t("confirmed")[source] : t("unconfirmed") })),
    el("h2", { textContent: p.name }),
    el("p", { className: "address", textContent: address(p) }),
    el("div", { className: "actions" },
      phone && el("a", { href: `tel:${[...phone].filter((character) => "+0123456789".includes(character)).join("")}` }, el("b", { textContent: t("call") }), el("small", { textContent: phone })),
      el("a", { href: p.contact.website, target: "_blank", rel: "noopener" },
        el("b", { textContent: t("openWebsite") }), el("small", { textContent: hostOf(p.contact.website) }))),
    (p.hint || !confirmed || byRegex(p)) && el("div", { className: "hint" },
      el("b", { textContent: t(confirmed ? "goodToKnow" : "whyUnconfirmed") }),
      ...[service.status_reason, p.hint].filter(Boolean).map((text) => el("p", { textContent: pick(text) })),
      byRegex(p) && el("p", { textContent: t("byRegex") })),
    el("dl", {},
      row(t("price"), pick(service.price.text) || t(byRegex(p) ? "notRead" : "noPrice")),
      row(t("selfPay"), t(service.self_pay)),
      row(t("referral"), referral),
      ...(service.medical_reason_needed ? [row(t("medicalReason"), reason, reasonProof)] : [])),
    ...proof,
    el("h3", { textContent: t("found") }),
    service.features.length
      ? el("ul", { className: "found" }, ...service.features.map((f) =>
        el("li", {}, el("details", {}, el("summary", { textContent: labels.get(f.id) }), quoteBlock(f)))))
      : el("p", { className: "fine", textContent: t("nothingFound") }),
    el("p", { className: "fine", textContent: t("missing") }),
    el("p", { className: "fine" }, `${t("updatedOn")} ${formatDate(p.checked_on)}. `, link(service.evidence.url, t("checkedPage"))),
  ].filter(Boolean);
}

// ---------- language and theme ----------
function drawThemeButton() {
  const label = t(document.documentElement.dataset.theme === "dark" ? "toLight" : "toDark");
  $("theme").title = label;
  $("theme").setAttribute("aria-label", label);
}
function drawAll() {
  translatePage();
  translateAddCity();
  drawThemeButton();
  drawFilters();
  update();
  if (state.selected) drawDetail();
}

$("language").onchange = (event) => { setLanguage(event.target.value); drawAll(); };
$("theme").onclick = () => {
  const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("theme", theme);
  drawThemeButton();
};
$("city").onchange = (event) => {
  state.city = catalog.cities.find((city) => city.id === event.target.value);
  update();
  showCity();
};
$("unconfirmed").onchange = (event) => { state.unconfirmed = event.target.checked; update(); };
$("reset").onclick = () => { state.category = ""; state.features.clear(); drawFilters(); update(); };

/** A new city is ready: load the data again and show it. */
async function showNewCity(id) {
  await load();
  closeDetail();
  state.city = catalog.cities.find((city) => city.id === id) || state.city;
  drawAll();
  showCity();
}

// ---------- start ----------
async function load() {
  [catalog, { providers }] = await Promise.all([getJson("/api/catalog"), getJson("/api/providers")]);
}
async function start() {
  $("language").value = language();
  translatePage();
  drawThemeButton();
  try {
    await load();
  } catch (error) {
    $("count").textContent = t("loadError");
    console.error(error);
    return;
  }
  state.city = catalog.cities[0];
  if (catalog.can_add_cities) initAddCity(showNewCity);
  showCity();
  drawAll();
}
start();
