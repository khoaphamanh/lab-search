/** Quotes from the sources, with the words that name the service. */
import { el, hostOf, link } from "./dom.js";
import { formatDate, t } from "./i18n.js";

/** The quote as text and <mark> elements. */
function highlighted(quote, words) {
  const parts = [];
  let rest = quote;
  while (rest) {
    const found = words.map((word) => ({ word, at: rest.indexOf(word) })).filter((hit) => hit.at >= 0);
    if (!found.length) return [...parts, rest];
    const { word, at } = found.sort((a, b) => a.at - b.at || b.word.length - a.word.length)[0];
    parts.push(rest.slice(0, at), el("mark", { textContent: word }));
    rest = rest.slice(at + word.length);
  }
  return parts.filter(Boolean);
}

const isLetter = (character = "") => character.toLowerCase() !== character.toUpperCase() || (character >= "0" && character <= "9");

/** Link that makes the browser mark the words on the website itself (#:~:text=before-,word,-after).
 *  Each word is searched with its neighbours first, then alone, because a title is not part of the visible page. */
function sourceUrl({ quote, url, words, source }) {
  if (source === "review") return url;  // Google Maps shows the review itself
  const encode = (text) => encodeURIComponent(text).replaceAll("-", "%2D");
  const near = (text) => ([...text].some(isLetter) ? text.split(" ").filter(Boolean) : []);
  const exact = [], alone = [];
  for (const word of words.slice(0, 4)) {
    let start = quote.indexOf(word), end = start + word.length;
    while (isLetter(quote[start - 1])) start--;  // browsers only find whole words
    while (isLetter(quote[end])) end++;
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
  const name = proof.source === "review" ? t("review") : hostOf(proof.url);
  const source = proof.date ? `${name}, ${formatDate(proof.date)}` : name;
  return el("blockquote", {}, el("span", { lang: "de" }, "„", ...highlighted(proof.quote, proof.words), "“"),
    link(sourceUrl(proof), `${t("source")}: ${source}`));
}
