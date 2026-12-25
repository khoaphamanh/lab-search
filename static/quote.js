/** Quotes from the websites, with the words the regex rules matched. */
import { el, link } from "./dom.js";
import { t } from "./i18n.js";

/** The quote as text and <mark> elements. */
function highlighted(quote, words) {
  if (!words.length) return [quote];
  const escaped = [...words].sort((a, b) => b.length - a.length).map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  return quote.split(new RegExp(`(${escaped.join("|")})`)).map((part) => (words.includes(part) ? el("mark", { textContent: part }) : part));
}

/** Link that makes the browser mark the words on the website itself (#:~:text=before-,word,-after).
 *  Each word is searched with its neighbours first, then alone, because a title is not part of the visible page. */
function sourceUrl({ quote, url, words }) {
  const encode = (text) => encodeURIComponent(text).replace(/-/g, "%2D");
  const exact = [], alone = [];
  for (const word of words.slice(0, 4)) {
    let start = quote.indexOf(word), end = start + word.length;
    while (/[\p{L}\p{N}]/u.test(quote[start - 1] || "")) start--;  // browsers only find whole words
    while (/[\p{L}\p{N}]/u.test(quote[end] || "")) end++;
    const near = (text) => (/[\p{L}\p{N}]/u.test(text) ? text.split(/\s+/).filter((part) => part && part !== "…") : []);
    const before = near(quote.slice(0, start).split("…").pop()).slice(-3).join(" ");
    const after = near(quote.slice(end).split("…")[0]).slice(0, 3).join(" ");
    const whole = encode(quote.slice(start, end));
    if (before || after) exact.push(`text=${before && `${encode(before)}-,`}${whole}${after && `,-${encode(after)}`}`);
    alone.push(`text=${whole}`);
  }
  const directives = [...new Set([...exact, ...alone])];
  return directives.length ? `${url}${url.includes("#") ? "" : "#"}:~:${directives.join("&")}` : url;
}

export function quoteBlock(proof) {
  const host = new URL(proof.url).hostname.replace(/^www\./, "");
  return el("blockquote", {}, el("span", { lang: "de" }, "„", ...highlighted(proof.quote, proof.words), "“"),
    link(sourceUrl(proof), `${t("source")}: ${host}`));
}
