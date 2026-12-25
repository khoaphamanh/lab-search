/** The line between the panel and the map: drag it (or use the arrow keys) to change the width of the panel. */
import { $ } from "./dom.js";

const MIN = 300, MAP_MIN = 320, STANDARD = 390;

export function initPanelWidth(onChange) {
  const handle = $("resize");
  let width = Number(localStorage.getItem("panelWidth")) || STANDARD;

  const limit = () => Math.max(MIN, innerWidth - MAP_MIN);
  function show(value = width) {
    const shown = Math.round(Math.min(Math.max(value, MIN), limit()));
    document.body.style.setProperty("--panel", `${shown}px`);
    for (const [name, number] of [["now", shown], ["min", MIN], ["max", limit()]]) handle.setAttribute(`aria-value${name}`, number);
    onChange();
    return shown;
  }
  function save(value) {
    width = show(value);
    localStorage.setItem("panelWidth", width);
  }

  handle.onpointerdown = (event) => {
    event.preventDefault();
    handle.setPointerCapture(event.pointerId);
    handle.classList.add("active");
    const shift = $("panel").getBoundingClientRect().right - event.clientX;
    handle.onpointermove = (move) => show(move.clientX + shift);
    handle.onpointerup = handle.onpointercancel = () => {
      handle.onpointermove = handle.onpointerup = handle.onpointercancel = null;
      handle.classList.remove("active");
      save($("panel").getBoundingClientRect().width);
    };
  };
  handle.ondblclick = () => save(STANDARD);
  handle.onkeydown = (event) => {
    const change = { ArrowLeft: -20, ArrowRight: 20 }[event.key];
    if (!change) return;
    event.preventDefault();
    save(width + change);
  };
  addEventListener("resize", () => show());
  show();
}
