"""Find candidates for a city with Serper (Google Maps and Google Search): python search.py berlin

Needs SERPER_API_KEY in the environment or in .env. Only the person who collects the data needs a key, not the users
of the app. Every answer is saved in search/<city>/, so a second run costs nothing.
A hit is only a candidate. Whether it offers the service is decided by the reviewer, who reads its website.
Adds the tips in data/leads.csv and writes data/candidates.csv, one line per website and region.
"""

import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_CREDITS = 160  # per city, stop before a typo gets expensive
# Country of the search and its usual word for a referral
COUNTRIES = {"DE": ("Germany", "Überweisung"), "AT": ("Austria", "Zuweisung"), "CH": ("Switzerland", "Überweisung")}

# {city} and {referral} are filled in for each city.
# Maps finds places. For DEXA it also looks for everybody who may have the device.
MAPS_QUERIES = [
    "Blutlabor Selbstzahler",
    "Direktlabor",
    "Medizinisches Labor",
    "Blutuntersuchung ohne {referral}",
    "DEXA Körperfettmessung",
    "Knochendichtemessung DXA",
    "Radiologie",
    "Sportmedizin",
]
# Search finds pages that name the service
WEB_QUERIES = [
    "DEXA Körperfettmessung {city}",
    "DXA Körperzusammensetzung {city}",
    "DEXA Body Composition Scan {city}",
    "DEXA Scan Körperfett Selbstzahler {city} Preis",
    "Ganzkörper DXA Muskelmasse viszerales Fett {city}",
    "Knochendichtemessung DXA Selbstzahler {city}",
    "Osteologie DXA Ganzkörpermessung {city}",
    "Sportmedizin DXA Körperanalyse {city}",
    "Orthopädie DXA Körperzusammensetzung Privatpraxis {city}",
    "Blutuntersuchung Selbstzahler ohne {referral} {city}",
    "Direktlabor {city} Blutabnahme",
    "Bluttest selbst zahlen {city} Labor Preisliste",
    "Blutabnahme ohne Arzt {city} Selbstzahler Termin",
    "großes Blutbild Selbstzahler {city} Praxis Kosten",
    "Labor Wunschleistung Selbstauftrag Blutentnahme {city}",
]
# Portals, magazines and shops: not providers, so they are no candidates. third_party.py reads what portals say.
THIRD_PARTIES = frozenset((ROOT / "data/third_parties.txt").read_text("utf-8").split())
ENDINGS = ("de", "at", "ch", "com", "org", "net", "health", "info")


def is_third_party(site):
    """True for doctolib.de and www.doctolib.de, but not for the website kv-doctolib.de."""
    *_, name, ending = ["", *site.split(".")]
    return name in THIRD_PARTIES and ending in ENDINGS


def api_key():
    env = ROOT / ".env"
    lines = env.read_text("utf-8").splitlines() if env.exists() else []
    saved = [line.partition("=")[2].strip() for line in lines if line.startswith("SERPER_API_KEY=")]
    key = os.environ.get("SERPER_API_KEY") or (saved and saved[0])
    return key or sys.exit("SERPER_API_KEY is missing: put it into .env")


def ask(kind, body, folder):
    """One Serper request, or the saved answer of an earlier run."""
    words = " ".join(str(value) for key, value in body.items() if key != "gl").lower()
    name = "_".join("".join(letter if letter.isalnum() or letter == "_" else " " for letter in words).split())
    file = folder / f"{kind}_{name}.json"
    if not file.exists():
        spent = sum(json.loads(f.read_text("utf-8")).get("credits", 0) for f in folder.glob("*.json"))
        if spent + 3 > MAX_CREDITS:
            sys.exit(f"{spent} credits used, limit is {MAX_CREDITS}")
        request = urllib.request.Request(
            f"https://google.serper.dev/{kind}",
            data=json.dumps({"hl": "de", **body}).encode(),
            headers={"X-API-KEY": api_key(), "Content-Type": "application/json", "User-Agent": "lab-search/0.1"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            file.write_text(json.dumps(json.load(response), ensure_ascii=False, indent=1), "utf-8")
    return json.loads(file.read_text("utf-8"))


def search_box(city):
    """The searched area. It can be smaller than the bounds: places around it are accepted, but not searched for."""
    return city.get("search_box", city["bounds"])


def points(city):
    """Maps shows at most 20 places per request: ask in the centre and in the middle of each quarter."""
    lat, lng = city["center"]
    yield lat, lng
    box = search_box(city)
    for edge_lat in box["lat"]:
        for edge_lng in box["lng"]:
            yield round((lat + edge_lat) / 2, 4), round((lng + edge_lng) / 2, 4)


def host(url):
    return urllib.parse.urlparse(url or "").netloc.lower().removeprefix("www.")


def main():
    cities = json.loads((ROOT / "data/catalog.json").read_text("utf-8"))["cities"]
    city = next(c for c in cities if c["id"] == sys.argv[1])
    folder = ROOT / "search" / city["id"]
    folder.mkdir(parents=True, exist_ok=True)
    sites, no_website = {}, {}
    country, referral = COUNTRIES[city["country"]]
    words = {"city": city["label"]["de"], "referral": referral}
    gl = city["country"].lower()

    for query in (text.format(**words) for text in MAPS_QUERIES):
        for lat, lng in points(city):
            for place in ask("maps", {"gl": gl, "q": query, "ll": f"@{lat},{lng},12z"}, folder).get("places", []):
                inside = all(
                    low <= place[key] <= high
                    for key, (low, high) in zip(("latitude", "longitude"), search_box(city).values(), strict=True)
                )
                if not inside:
                    continue
                site = host(place.get("website"))
                if not site or is_third_party(site):
                    no_website[place["title"], place.get("address", "")] = query
                    continue
                entry = sites.setdefault(site, {"places": {}, "urls": [], "queries": []})
                entry["places"][place.get("address", "")] = place["title"]
                entry["urls"].append(place["website"])
                entry["queries"].append("maps: " + query)

    for query in (text.format(**words) for text in WEB_QUERIES):
        for page in (1, 2):
            body = {"gl": gl, "q": query, "location": f"{city['label']['en']}, {country}"}
            for hit in ask("search", {**body, "page": page}, folder).get("organic", []):
                site = host(hit["link"])
                if is_third_party(site):
                    continue
                entry = sites.setdefault(site, {"places": {}, "urls": [], "queries": []})
                entry["urls"].insert(0, hit["link"])  # the page that names the service is the best start
                entry["queries"].append("web: " + query)

    # Tips from third parties or a manual search: only a start address for the crawler
    with (ROOT / "data/leads.csv").open(encoding="utf-8") as file:
        for lead in csv.DictReader(file):
            if lead["region"] == city["id"]:
                entry = sites.setdefault(lead["site"], {"places": {}, "urls": [], "queries": []})
                entry["urls"].insert(0, lead["url"])
                entry["queries"].append("lead: " + lead["why"])

    # Replace the lines of this city, keep the other cities
    file = ROOT / "data/candidates.csv"
    with file.open(encoding="utf-8") as old:
        rows = [row for row in csv.reader(old) if row[1] not in ("region", city["id"])]
    for site, entry in sites.items():
        columns = (entry["places"].values(), entry["places"], entry["urls"], entry["queries"])
        rows.append([site, city["id"], *(" | ".join(dict.fromkeys(column)) for column in columns)])
    with file.open("w", encoding="utf-8", newline="") as new:
        writer = csv.writer(new, lineterminator="\n")
        writer.writerow(["site", "region", "names", "addresses", "urls", "found_by"])
        writer.writerows(sorted(rows, key=lambda row: (row[1], row[0])))
    credits = sum(json.loads(f.read_text("utf-8")).get("credits", 0) for f in folder.glob("*.json"))
    print(f"{len(sites)} websites, {len(no_website)} places without an own website, {credits} credits used")
    for (name, address), query in no_website.items():
        print("  no website:", name, "|", address, "|", query)


if __name__ == "__main__":
    main()
