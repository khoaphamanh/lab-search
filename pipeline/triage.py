"""First answer of the rules for every crawled website, as a reading list for the review.

Usage: python triage.py pages/<region> [site ...]
Without sites: one line per website. With sites: also every sentence that a reviewer has to read.
The rules only sort. The decision is written by the reviewer to data/review.csv.
"""

import json
import sys
from pathlib import Path

import rules

ROOT = Path(__file__).resolve().parent.parent
CONTEXT = 1  # sentences before and after


def passages(pages, patterns, limit):
    """Sentences that match a pattern, with their neighbours, per page and without repeats."""
    items, shown, seen = rules.sentences(pages), [], set()
    for n, (sentence, url) in enumerate(items):
        if len(shown) >= limit or sentence in seen or not any(p.search(sentence) for p in patterns):
            continue
        around = [(s, u) for s, u in items[max(0, n - CONTEXT) : n + CONTEXT + 1] if u == url and s not in seen]
        seen.update(s for s, _ in around)
        shown.append((url, " / ".join(s[:400] for s, _ in around)))
    return shown


def main():
    folder, wanted = Path(sys.argv[1]), sys.argv[2:]
    cities = json.loads((ROOT / "data/catalog.json").read_text("utf-8"))["cities"]
    postcodes = next(city["postcodes"] for city in cities if city["id"] == folder.name)
    for file in sorted(folder.glob("*.json")):
        site = json.loads(file.read_text("utf-8"))
        if wanted and site["site"] not in wanted:
            continue
        pages = site["pages"]
        text = " ".join(page["text"] for page in pages)
        dexa, blood = rules.dexa(pages)[0], rules.blood(pages)[0]
        note = "" if len(text) > 1500 else "LITTLE TEXT"
        mentions = "mentions DXA" if rules.DEXA.search(rules.clean(text)) else ""
        # No address in the region: probably a magazine or a provider in another city, a short look is enough
        where = "" if rules.in_region(pages + site["contact"], postcodes) else "ELSEWHERE"
        print(f"{site['site']} | dexa {dexa} | blood {blood} | {len(pages)} pages | {where} {mentions} {note}")
        if wanted:
            for url, passage in passages(pages, [rules.DEXA, rules.DEXA_BLOCK], 8):
                print("   D", url, "\n     ", passage)
            for url, passage in passages(pages, [rules.SELF_ORDER, rules.BLOOD_BLOCK, rules.BLOOD_DRAW], 8):
                print("   B", url, "\n     ", passage)


if __name__ == "__main__":
    main()
