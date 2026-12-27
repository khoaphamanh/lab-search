"""Find candidates for a city with Serper (Google Maps and Google Search): python search.py berlin

Needs a key from Serper and asks for it if there is none. It is saved in .env, which git ignores. Only the person
who collects the data needs a key, not the users of the app. The queries are in data/queries.json. Every answer is saved
in search/<city>/, so a second run costs nothing.
A hit is only a candidate. Whether it offers the service is decided by the reviewer, who reads its website.
A website found for another city can have a branch here: its pages in pages/ are searched for an address in this city.
So run it again after the crawler has read the other cities.
Writes data/candidates.csv, one line per website and region.
"""

import argparse
import csv
import getpass
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY_NAME = "SERPER_API_KEY"
KEY_FILE = ROOT / ".env"  # save_key() creates it, git ignores it
SIGN_UP = "https://serper.dev/signup"
MAX_CREDITS = 160  # per city, stop before a typo gets expensive
# What is sent to Serper. {city} and {referral} are filled in for each city, a referral has another name in Austria.
# "maps" finds places, for DEXA also everybody who may have the device. "search" finds pages that name the service.
QUERIES = json.loads((ROOT / "data/queries.json").read_text("utf-8"))
# Portals, magazines and shops: not providers, so they are no candidates. third_party.py reads what portals say.
THIRD_PARTIES = frozenset((ROOT / "data/third_parties.txt").read_text("utf-8").split())
ENDINGS = ("de", "at", "ch", "com", "org", "net", "health", "info")


def is_third_party(site):
    """True for doctolib.de and www.doctolib.de, but not for the website kv-doctolib.de."""
    *_, name, ending = ["", *site.split(".")]
    return name in THIRD_PARTIES and ending in ENDINGS


def saved_key():
    """The key from the environment or from .env, or None."""
    lines = KEY_FILE.read_text("utf-8").splitlines() if KEY_FILE.exists() else []
    saved = [line.partition("=")[2].strip(" \"'") for line in lines if line.startswith(f"{KEY_NAME}=")]
    return os.environ.get(KEY_NAME) or next((key for key in saved if key), None)


def other_lines():
    """What .env has besides the key."""
    lines = KEY_FILE.read_text("utf-8").splitlines() if KEY_FILE.exists() else []
    return [line for line in lines if not line.startswith(f"{KEY_NAME}=")]


def save_key(key):
    lines = other_lines()
    KEY_FILE.touch()
    KEY_FILE.chmod(0o600)  # only for this user
    KEY_FILE.write_text("\n".join([*lines, f"{KEY_NAME}={key}"]) + "\n", "utf-8")


def delete_key():
    """Remove the key from .env, and the file too if nothing else is in it."""
    if lines := other_lines():
        KEY_FILE.write_text("\n".join(lines) + "\n", "utf-8")
    else:
        KEY_FILE.unlink(missing_ok=True)


def api_key():
    """The saved key. If there is none, the person at the terminal is asked for it."""
    if key := saved_key():
        return key
    print(f"This step needs a Serper key, and none is saved. No key yet? Create a free account: {SIGN_UP}", flush=True)
    if not sys.stdin.isatty():
        sys.exit(f"Write the key into the file {KEY_FILE.name}: {KEY_NAME}=...")
    key = getpass.getpass("Serper key (it stays invisible while you paste it): ").strip()
    try:
        known = credits_left(key) is not None
    except OSError:
        sys.exit("Serper does not answer, so the key was not saved. Please try again later")
    if not known:
        sys.exit("Serper does not know this key, so it was not saved")
    save_key(key)
    print(f"Key saved in {KEY_FILE.name}")
    return key


def credits_left(key):
    """How many credits this key still has, or None if Serper does not know it. This question is free."""
    if not (key.isascii() and key.isalnum()):
        return None
    headers = {"X-API-KEY": key, "User-Agent": "lab-search/0.1"}
    try:
        with urllib.request.urlopen(
            urllib.request.Request("https://google.serper.dev/account", headers=headers), timeout=15
        ) as response:
            return json.load(response)["balance"]
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            return None
        raise


def known_city(name):
    """For the command line: the entry of a city in catalog.json."""
    for city in json.loads((ROOT / "data/catalog.json").read_text("utf-8"))["cities"]:
        if name.lower() in (city["id"], *city["aliases"]):
            return city
    raise argparse.ArgumentTypeError(f"{name} is not in data/catalog.json, add it with: uv run pipeline/run.py {name}")


def command_line(about):
    """The start of every command line here. "about" is the text at the top of the script, --help shows it."""
    return argparse.ArgumentParser(description=about, formatter_class=argparse.RawDescriptionHelpFormatter)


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
            data=json.dumps({"hl": QUERIES["language"], **body}).encode(),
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


def branches(city, known):
    """{website: pages} of websites found for other cities that name an address here, such as "10115 Berlin"."""
    digits = 5 if city["country"] == "DE" else 4
    names = "|".join(re.escape(name) for name in {city["label"]["de"], *city["aliases"]})
    address = re.compile(rf"\b\d{{{digits}}}\s+(?:{names})\b", re.IGNORECASE)
    found = {}
    for file in sorted((ROOT / "pages").glob("*/*.json")):
        site = file.stem
        if file.parent.name == city["id"] or site in known or site.startswith("_") or is_third_party(site):
            continue
        saved = json.loads(file.read_text("utf-8"))
        for page in saved["pages"] + saved["contact"]:
            # An imprint also names insurers and associations, a portal names other practices
            other = is_third_party(host(page["url"])) or re.search("impressum|imprint", page["url"].lower())
            if not other and address.search(page["text"]):
                found.setdefault(site, []).append(page["url"])
    # The page about this city is the best start
    return {
        site: sorted(dict.fromkeys(urls), key=lambda url: not any(name in url.lower() for name in city["aliases"]))[:4]
        for site, urls in found.items()
    }


def main():
    parser = command_line(__doc__)
    parser.add_argument("city", type=known_city, help="a city in data/catalog.json, for example wien")
    city = parser.parse_args().city
    folder = ROOT / "search" / city["id"]
    folder.mkdir(parents=True, exist_ok=True)
    sites, no_website = {}, {}
    country = QUERIES["countries"][city["country"]]
    words = {"city": city["label"]["de"], "referral": country["referral"]}
    gl = city["country"].lower()

    for query in (text.format(**words) for text in QUERIES["maps"]):
        for lat, lng in points(city):
            for place in ask("maps", {"gl": gl, "q": query, "ll": f"@{lat},{lng},12z"}, folder).get("places", []):
                inside = all(
                    low <= place[key] <= high
                    for key, (low, high) in zip(("latitude", "longitude"), city["bounds"].values(), strict=True)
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

    for query in (text.format(**words) for text in QUERIES["search"]):
        for page in (1, 2):
            body = {"gl": gl, "q": query, "location": f"{city['label']['en']}, {country['name']}"}
            for hit in ask("search", {**body, "page": page}, folder).get("organic", []):
                site = host(hit["link"])
                if is_third_party(site):
                    continue
                entry = sites.setdefault(site, {"places": {}, "urls": [], "queries": []})
                entry["urls"].insert(0, hit["link"])  # the page that names the service is the best start
                entry["queries"].append("web: " + query)

    for site, urls in branches(city, sites).items():
        sites[site] = {"places": {}, "urls": urls, "queries": ["branch: address on a page saved for another city"]}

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
