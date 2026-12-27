/** The window for adding a city: Serper key, name, who checks the websites, and then the progress. */
import { $, el, getJson, link } from "./dom.js";
import { pick, t } from "./i18n.js";

const COUNTRY = { DE: { de: "Deutschland", en: "Germany", vi: "Đức" }, AT: { de: "Österreich", en: "Austria", vi: "Áo" }, CH: { de: "Schweiz", en: "Switzerland", vi: "Thụy Sĩ" } };
const SIGN_UP = "https://serper.dev/signup";
const EVERY = 2000;  // milliseconds between two questions about the progress

let setup, city, method, message, timer, finished, askDelete;
const text = (key) => t("newCity")[key];
const dialog = () => $("newCity");

/** Send JSON. A known problem comes back as { error: "name of the text" }. */
async function send(url, data) {
  const response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  return answerOf(response);
}
async function answerOf(response) {
  const answer = await response.json().catch(() => ({}));
  return response.ok ? answer : { error: answer.error || "offline" };
}
const problem = (name) => el("p", { className: "bad", role: "alert", textContent: text("errors")[name] || text("errors").offline });
const button = (label, onclick, className = "", disabled = false) => el("button", { type: "button", textContent: label, onclick, className, disabled });

/** A text field with a button, the Enter key works too. */
function field(id, label, action, submit, props = {}) {
  const input = el("input", { id, placeholder: label, ariaLabel: label, autocomplete: "off", ...props });
  const form = el("form", { className: "row", onsubmit: async (event) => {
    event.preventDefault();
    if (!input.value.trim()) return;
    form.querySelector("button").disabled = true;
    await submit(input.value.trim());
    draw();
  } }, input, el("button", { textContent: action }));
  return form;
}

async function deleteKey() {
  const answer = await fetch("/api/setup/key", { method: "DELETE" }).then(answerOf).catch(() => ({ error: "offline" }));
  message = { key: answer.error };
  askDelete = false;
  if (!answer.error) Object.assign(setup, { saved: false, key: false, credits: null });
  draw();
}
/** Delete the saved key, after one more question. */
function deletePart() {
  const ask = (yes) => () => { askDelete = yes; message = {}; draw(); $(yes ? "keepKey" : "deleteKey").focus(); };
  if (!askDelete) return Object.assign(button(text("keyDelete"), ask(true), "small"), { id: "deleteKey" });
  return el("div", { className: "row ask", role: "group", ariaLabel: text("keyAsk") }, el("span", { textContent: text("keyAsk") }),
    Object.assign(button(text("cancel"), ask(false), "small"), { id: "keepKey" }), button(text("delete"), deleteKey, "small danger"));
}

function keyPart() {
  const enough = setup.key && setup.credits >= setup.needed;
  return [
    el("h3", { textContent: text("key") }),
    setup.key
      ? el("p", { className: enough ? "good" : "bad", textContent: enough ? text("keyOk")(setup.credits) : text("few")(setup.needed) })
      : el("p", { className: "fine", textContent: text("keyWhy") }),
    setup.saved && deletePart(),
    ...(enough ? [] : [
      field("serperKey", text("keyInput"), text("save"), async (key) => {
        const answer = await send("/api/setup/key", { key }).catch(() => ({ error: "offline" }));
        message = { key: answer.error };
        if (!answer.error) Object.assign(setup, { saved: true, key: true, credits: answer.credits });
      }, { type: "password" }),
      el("p", { className: "fine" }, link(SIGN_UP, text("keyGet")), el("br"), text("keyPlace")),
    ]),
    message.key && problem(message.key),
  ];
}

function cityPart() {
  return [
    el("h3", { textContent: text("name") }),
    field("cityName", text("nameInput"), text("find"), async (name) => {
      city = null;
      const answer = await fetch(`/api/setup/city?name=${encodeURIComponent(name)}`).then(answerOf).catch(() => ({ error: "offline" }));
      message = { city: answer.known ? "cityKnown" : answer.error };
      if (!message.city) city = answer;
    }, { value: city ? pick(city.label) : $("cityName")?.value || "" }),
    message.city && problem(message.city),
    city && el("p", { className: "good", textContent: text("foundCity")(pick(city.label), pick(COUNTRY[city.country])) }),
  ];
}

function choice(id, title, about, disabled = false) {
  return el("label", { className: "choice" },
    el("input", { type: "radio", name: "method", value: id, checked: method === id, disabled, onchange: () => { method = id; } }),
    el("b", { textContent: title }), el("small", { textContent: about }));
}

function methodPart() {
  const { opus, regex, both } = setup.compared;
  const found = Math.round((100 * both) / opus);
  const wrong = Math.round((100 * (regex - both)) / regex);
  return [
    el("h3", { textContent: text("method") }),
    !setup.claude && el("p", { className: "fine", textContent: text("noClaude") }),
    choice("opus", text("opus"), text("opusAbout"), !setup.claude),
    choice("regex", text("regex"), text("regexAbout")(found, wrong)),
  ];
}

function progressPart() {
  const { state, step, log } = setup.job;
  const name = pick(setup.job.city.label);
  return [
    el("h2", { id: "newCityTitle", textContent: state === "done" ? text("doneCity")(name) : text("working")(name) }),
    state === "running" && el("p", { className: "note", textContent: text("keepOpen") }),
    el("ol", { className: "steps" }, ...text("steps").map((label, n) =>
      el("li", { textContent: label, className: state === "done" || n + 1 < step ? "finished" : n + 1 === step ? "now" : "" }))),
    state === "failed" && el("p", { className: "bad", role: "alert", textContent: text("failed") }),
    state !== "done" && log.length > 0 && el("p", { className: "log" }, ...(state === "failed" ? log : log.slice(-1)).flatMap((line) => [line, el("br")])),
    el("div", { className: "buttons" }, button(text("close"), () => dialog().close()),
      state === "failed" && button(text("again"), () => { setup.job.state = "none"; draw(); }, "main"),
      state === "done" && button(text("showCity")(name), () => { dialog().close(); finished(setup.job.city.id); }, "main")),
  ];
}

function draw() {
  if (!setup) return;
  const focused = document.activeElement?.id;
  const typed = $("serperKey")?.value;
  const ready = setup.key && setup.credits >= setup.needed && city;
  const parts = setup.job.state !== "none" ? progressPart() : [
    el("h2", { id: "newCityTitle", textContent: text("add") }),
    el("p", { className: "note", textContent: text("intro") }),
    ...keyPart(), ...cityPart(), ...methodPart(),
    message.start && problem(message.start),
    el("div", { className: "buttons" }, button(text("close"), () => dialog().close()), button(text("start"), start, "main", !ready)),
  ];
  dialog().replaceChildren(...parts.filter(Boolean));
  if (typed && $("serperKey")) $("serperKey").value = typed;
  if (focused) $(focused)?.focus();
}

async function start() {
  const answer = await send("/api/setup/city", { name: city.label.de, method }).catch(() => ({ error: "offline" }));
  message = { start: answer.error };
  if (!answer.error) { setup.job = answer; watch(); }
  draw();
}

/** Ask for the progress until the run ends, also while the window is closed. */
function watch() {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    const before = JSON.stringify(setup.job);
    setup.job = await getJson("/api/setup/job").catch(() => setup.job);
    if (JSON.stringify(setup.job) !== before) draw();
    if (setup.job.state === "running") watch();
  }, EVERY);
}

async function open() {
  const shown = setup;  // an older state is better than an empty window
  if (!shown) dialog().replaceChildren(el("p", { textContent: "…" }));
  dialog().showModal();
  try {
    setup = await getJson("/api/setup");
  } catch (error) {
    console.error(error);
    dialog().replaceChildren(problem("offline"), el("div", { className: "buttons" }, button(text("close"), () => dialog().close())));
    return;
  }
  if (setup.job.state === "done" && shown?.job.state !== "running") setup.job.state = "none";  // already seen
  message = {};
  city = null;
  askDelete = false;
  method = setup.claude ? "opus" : "regex";
  draw();
  if (setup.job.state === "running") watch();
}

/** onFinished gets the id of the new city. */
export function initAddCity(onFinished) {
  finished = onFinished;
  $("addCity").hidden = false;
  $("addCity").onclick = open;
}
/** After a change of the language. */
export function translateAddCity() {
  $("addCity").title = text("add");
  $("addCity").setAttribute("aria-label", text("add"));
}
