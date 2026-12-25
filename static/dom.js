/** Small helpers for building the page. */
export const $ = (id) => document.getElementById(id);

/** Create an element. Text is always set as text, so website quotes cannot inject HTML. */
export function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((child) => child != null && child !== false && child !== ""));
  return node;
}
export const link = (url, text) => el("a", { href: url, target: "_blank", rel: "noopener", textContent: text });

export async function getJson(url) {
  const response = await fetch(url, { signal: AbortSignal.timeout(25000) });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json();
}

/** https://www.example.org/page -> example.org */
export function hostOf(url) {
  const host = new URL(url).hostname;
  return host.startsWith("www.") ? host.slice(4) : host;
}
