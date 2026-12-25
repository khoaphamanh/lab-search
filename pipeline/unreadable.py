"""Websites the crawler could not read, and a way to add their text by hand.

Usage: python unreadable.py pages list     writes data/unreadable.csv: every such website with the reason
       python unreadable.py pages import   reads manual.txt into pages/<region>/<site>.json

"list" also writes manual.txt, if there is none yet: one line "URL: https://..." for each probable provider.
A person opens the page in the browser and pastes its text below that line. More pages: add more "URL:" lines.
A post on another website, such as Instagram, also needs the city and the date: "URL: https://... wien 2026-05-31".
"""

import csv
import json
import sys
from pathlib import Path

from search import ROOT, host, is_third_party

MANUAL = ROOT / "manual.txt"
HEADER = "# Open each page in the browser, copy its text (Ctrl+A, Ctrl+C) and paste it below its URL line.\n"
FEW_LETTERS = 600  # less text than this on the whole website: probably built with JavaScript
# (texts in the error, who is the reason, explanation). The first hit counts.
REASONS = [
    (["robots.txt"], "crawler not allowed", "robots.txt forbids it, we respect that"),
    (["page says that"], "crawler blocked", "the website refuses programs, a browser works"),
    (
        [f"HTTP Error {code}" for code in (401, 403, 405, 406, 429, 451)],
        "crawler blocked",
        "the website refuses programs, a browser works",
    ),
    (["CERTIFICATE", "certificate"], "website broken", "the security certificate is wrong or expired"),
    (["nodename nor servname", "Name or service"], "website broken", "the domain does not exist"),
    (["HTTP Error 404", "HTTP Error 410"], "website broken", "the page does not exist any more"),
    (["HTTP Error 5", "refused", "reset", "EOF", "SSL"], "website broken", "the server answers with an error"),
    (["timed out"], "no answer", "the server did not answer in time"),
]


def reason(site):
    """(who, why), or None if the website has enough text."""
    letters = sum(len(page["text"]) for page in site["pages"])
    if letters >= FEW_LETTERS or any(page.get("source") for page in site["pages"]):  # source: copied by hand
        return None
    errors = " ".join(site["errors"])
    if not site["pages"]:
        for texts, who, why in REASONS:
            if any(text in errors for text in texts):
                return who, why
    return "crawler too simple", "almost no text without JavaScript, or only a PDF or an image"


def write_list(pages):
    with (ROOT / "data/candidates.csv").open(encoding="utf-8") as file:
        candidates = {(row["region"], row["site"]): row for row in csv.DictReader(file)}
    rows = []
    for (region, name), candidate in sorted(candidates.items()):
        site = json.loads((pages / region / f"{name}.json").read_text("utf-8"))
        found = reason(site)
        if found:
            # Google Maps shows it as a place in the city: probably a provider. Otherwise only a hit of the web search.
            place = "yes" if "maps: " in candidate["found_by"] else "no"
            url = candidate["urls"].split(" | ")[0]
            rows.append([region, name, place, *found, candidate["names"].split(" | ")[0], url])
    with (ROOT / "data/unreadable.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["region", "site", "place_in_city", "reason", "explanation", "name", "url"])
        writer.writerows(rows)
    print(len(rows), "websites written to data/unreadable.csv")
    if not MANUAL.exists():  # never overwrite text that somebody has pasted
        order = ["crawler blocked", "crawler not allowed", "crawler too simple", "no answer"]
        useful = sorted(
            (row for row in rows if row[2] == "yes" and row[3] in order), key=lambda row: order.index(row[3])
        )
        blocks = {row[6]: f"# {row[5]} ({row[0]}, {row[3]})\nURL: {row[6]}\n\n\n" for row in useful}
        MANUAL.write_text(HEADER + "\n" + "".join(blocks.values()), "utf-8")
        print(len(blocks), "probable providers written to manual.txt")


def saved_files(pages, url, place):
    """Where the text belongs. A chain stands in several cities, e.g. pages/muenchen and pages/hannover."""
    if is_third_party(host(url)):
        return [pages / place[0] / "_third_party.json"] if len(place) == 2 and (pages / place[0]).is_dir() else []
    return sorted(pages.glob(f"*/{host(url)}.json"))


def import_texts(pages):
    copies, lines = [], []
    for line in MANUAL.read_text("utf-8").splitlines():
        if line.startswith("URL:"):
            lines = []
            copies.append((*line.removeprefix("URL:").split(maxsplit=1), lines))
        elif not line.startswith("# "):
            lines.append(line)
    for url, *place, lines in copies:
        copied = "\n".join(lines).strip()
        if not copied:
            continue
        place = place[0].split() if place else []
        page = {"url": url, "title": "", "text": copied, "source": "copied by hand"}
        targets = saved_files(pages, url, place)
        if not targets:
            print(f"look: no website in pages/ belongs to {url}, or its city and date are missing")
        for target in targets:
            new = {"site": target.stem, "pages": []}
            site = json.loads(target.read_text("utf-8")) if target.exists() else new
            date = {"date": place[1]} if target.stem == "_third_party" else {}
            site["pages"] = [old for old in site["pages"] if old["url"] != url] + [page | date]
            target.write_text(json.dumps(site, ensure_ascii=False, indent=1), "utf-8")
            print(target.parent.name, target.stem, len(copied), "letters added")


def main():
    pages, action = Path(sys.argv[1]), sys.argv[2]
    {"list": write_list, "import": import_texts}[action](pages)


if __name__ == "__main__":
    main()
