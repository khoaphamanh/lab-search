"""Websites the crawler could not read, and a way to add their text by hand.

Usage: python unreadable.py pages list     writes data/unreadable.csv: every such website with the reason
       python unreadable.py pages import   reads manual.txt into pages/<region>/<site>.json

"list" also writes manual.txt, if there is none yet: one line "URL: https://..." for each probable provider.
A person opens the page in the browser and pastes its text below that line. More pages: add more "URL:" lines.
"""

import csv
import json
import re
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANUAL = ROOT / "manual.txt"
HEADER = "# Open each page in the browser, copy its text (Ctrl+A, Ctrl+C) and paste it below its URL line.\n"
FEW_LETTERS = 600  # less text than this on the whole website: probably built with JavaScript
# (pattern in the error, who is the reason, explanation). The first hit counts.
REASONS = [
    (r"robots\.txt", "crawler not allowed", "robots.txt forbids it, we respect that"),
    (r"page says that", "crawler blocked", "the website refuses programs, a browser works"),
    (r"HTTP Error (401|403|405|406|429|451)", "crawler blocked", "the website refuses programs, a browser works"),
    (r"CERTIFICATE|certificate", "website broken", "the security certificate is wrong or expired"),
    (r"nodename nor servname|Name or service", "website broken", "the domain does not exist"),
    (r"HTTP Error (404|410)", "website broken", "the page does not exist any more"),
    (r"HTTP Error 5\d\d|refused|reset|EOF|SSL", "website broken", "the server answers with an error"),
    (r"timed out", "no answer", "the server did not answer in time"),
]


def reason(site):
    """(who, why), or None if the website has enough text."""
    letters = sum(len(page["text"]) for page in site["pages"])
    if letters >= FEW_LETTERS or any(page.get("source") for page in site["pages"]):  # source: copied by hand
        return None
    errors = " ".join(site["errors"])
    if not site["pages"]:
        for pattern, who, why in REASONS:
            if re.search(pattern, errors):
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


def website(url):
    return re.sub(r"^www\.", "", urllib.parse.urlparse(url).netloc.lower())


def import_texts(pages):
    text = re.sub(r"(?m)^# .*\n?", "", MANUAL.read_text("utf-8"))
    parts = re.split(r"(?m)^URL:\s*(\S+)[^\n]*\n", text)
    for url, copied in zip(parts[1::2], parts[2::2], strict=True):
        if not copied.strip():
            continue
        # A chain stands in several cities, e.g. pages/muenchen and pages/hannover
        targets = sorted(pages.glob(f"*/{website(url)}.json"))
        if not targets:
            print(f"look: no website in pages/ belongs to {url}")
        for target in targets:
            site = json.loads(target.read_text("utf-8"))
            site["pages"] = [page for page in site["pages"] if page["url"] != url]
            site["pages"].append({"url": url, "title": "", "text": copied.strip(), "source": "copied by hand"})
            target.write_text(json.dumps(site, ensure_ascii=False, indent=1), "utf-8")
            print(target.parent.name, target.stem, len(copied.strip()), "letters added")


def main():
    pages, action = Path(sys.argv[1]), sys.argv[2]
    {"list": write_list, "import": import_texts}[action](pages)


if __name__ == "__main__":
    main()
