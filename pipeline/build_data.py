"""Build data/providers.json from the tables that verify.py writes, and check every quote.

providers_base.csv has one line per address, features.csv one line per service with the sentence that names it. A quote
that is not on the saved page is reported, so the reviewer cannot invent one.

Usage: python build_data.py pages
"""

import csv
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

from search import command_line, host, is_third_party

DATA = Path(__file__).resolve().parent.parent / "data"
LANGUAGES = ("de", "en", "vi")
# Name for the map search, digits of a postcode, currency
COUNTRIES = {"DE": ("Deutschland", 5, "EUR"), "AT": ("Österreich", 4, "EUR"), "CH": ("Schweiz", 4, "CHF")}
REVIEW = {
    "reviewer": "Claude Opus 5.6 (AI model)",
    "method": "read the website text, profiles on booking portals and Google reviews, no phone calls",
    "details": "README.md",
}


def geocode(row, cache):
    """Address -> coordinates with OpenStreetMap Nominatim (at most 1 request per second)."""
    street = re.split(r"\s*[,(/]", row["street"])[0]  # without entrance, stairs and door: "Weg 147 / Stiege 1"
    key = f"{street}, {row['postcode']} {row['city']}"
    if key not in cache:
        query = urllib.parse.urlencode(
            {
                "street": street,
                "postalcode": row["postcode"],
                "city": row["city"],
                "country": COUNTRIES[row["country"]][0],
                "format": "jsonv2",
                "addressdetails": 1,
                "limit": 1,
            }
        )
        request = urllib.request.Request(
            "https://nominatim.openstreetmap.org/search?" + query, headers={"User-Agent": "lab-search-prototype/0.1"}
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            hits = json.load(response)
        address = hits[0]["address"] if hits else {}
        cache[key] = (
            {
                "lat": round(float(hits[0]["lat"]), 6),
                "lng": round(float(hits[0]["lon"]), 6),
                "postcode": address.get("postcode"),
                "house_number": address.get("house_number"),
            }
            if hits
            else None
        )
        time.sleep(1.1)
    return cache[key]


def translated(text, translations):
    """Hints and prices are German in the base table, translations.csv has the other languages."""
    return {language: translations.get(text, {}).get(language) or text for language in LANGUAGES} if text else None


def clean(text):
    """One line without invisible hyphens and spaces: they split words such as Körper-zusammensetzung.
    Some websites write "ü" as "u" plus two dots: NFC makes one letter of it."""
    for invisible in "\u00ad\u200b\u200c\u200d\ufeff":
        text = text.replace(invisible, "")
    return " ".join(unicodedata.normalize("NFC", text).split())


def read_pages(folder, site, region):
    """{url: page} of everything saved about a provider in this city: website, profiles on portals, Google reviews."""
    pages = {}
    for file in (folder / region / f"{site}.json", folder / region / "_third_party.json"):
        if file.exists():
            for page in json.loads(file.read_text("utf-8"))["pages"]:
                pages.setdefault(page["url"], {**page, "text": clean(page["title"] + " " + page["text"])})
    return pages


def has_quote(page, quote):
    """Is the quote really on this page? " … " stands for left out text."""
    return bool(page) and all(part in page["text"] for part in clean(quote).split(" … "))


def page_of(quote, pages):
    """Address of the first page with this quote, or None."""
    return next((url for url, page in pages.items() if has_quote(page, quote)), None)


def proof(quote, url, words, pages):
    """A sentence with its source. The app marks the words in it."""
    site = host(url)
    source = "review" if site == "google.com" else "profile" if is_third_party(site) else "website"
    entry = {"quote": clean(quote), "url": url, "words": words.split(" | ") if words else [], "source": source}
    return entry | {key: value for key, value in pages.get(url, {}).items() if key == "date"}  # only reviews


def features_of(row, table, pages):
    """The services that the reviewer found for this address. No location in features.csv means all of the chain."""
    found = [
        {"id": line["feature"], **proof(line["quote"], line["url"], line["words"], pages)}
        for line in table
        if (line["site"], line["category"]) == (row["site"], row["category"])
        and (not line["locations"] or row["id"] in line["locations"].split(" | "))
    ]
    if row["category"] == "blood" and row["referral_needed"] == "no":
        quote = row["referral_quote"]
        found.append({"id": "no_referral", **proof(quote, page_of(quote, pages) or "", quote, pages)})
    return found


def build(row, features, pages, position, translations, reviewer):
    """One entry of providers.json."""
    category, reason = row["category"], row["medical_reason_quote"]
    return {
        "id": row["id"],
        "name": row["name"],
        "provider": row["provider"],  # the operator: a chain has the same name at all its locations
        "region": row["region"],  # id of a city in catalog.json
        "address": {
            "street": row["street"],
            "postcode": row["postcode"],
            "city": row["city"],
            "country": row["country"],
        },
        "location": {"lat": position["lat"], "lng": position["lng"]} if position else None,
        "contact": {"phone": row["phone"] or None, "website": row["website"]},
        "services": [
            {
                "category": category,
                "type": "body_composition" if category == "dexa" else "blood_test_self_pay",
                "status": row["status"],  # confirmed / unconfirmed, decided by the reviewer
                "status_reason": translated(row["status_reason"], translations),  # why it is unconfirmed
                "self_pay": row["self_pay"],  # yes / no / unclear
                "referral_needed": row["referral_needed"],  # yes / no / not_mentioned
                "referral_quote": row["referral_quote"] or None,  # the sentence that says yes or no
                # yes / personal (training is a reason too) / no / not_mentioned, only for DEXA because of the X-rays
                "medical_reason_needed": row["medical_reason"] or None,
                "medical_reason_proof": proof(reason, page_of(reason, pages) or "", reason, pages) if reason else None,
                "price": {
                    "text": translated(row["price_text"], translations),
                    "from": float(row["price_from"]) if row["price_from"] else None,
                    "currency": COUNTRIES[row["country"]][2],
                },
                "features": features,
                "evidence": proof(row["quote"], row["source_url"], row["quote_words"], pages),
            }
        ],
        "hint": translated(row["hint"], translations),
        "source_url": row["source_url"],
        "checked_on": row["checked_on"],
        "checked_by": reviewer,  # the AI or "regular expressions"
    }


def problems(providers, known_features, cities, translations):
    """Data checks: missing values, wrong coordinates, duplicates, missing translations, quotes without marked words."""
    seen = {}
    for p in providers:
        a, where = p["address"], p["location"]
        if not (a["street"] and a["postcode"].isdigit() and len(a["postcode"]) == COUNTRIES[a["country"]][1]):
            yield f"{p['id']}: address incomplete"
        bounds = cities[p["region"]]["bounds"] if p["region"] in cities else {}
        if not where or not bounds or not all(low <= where[k] <= high for k, (low, high) in bounds.items()):
            yield f"{p['id']}: no coordinates in the region"
        service_texts = [text for s in p["services"] for text in (s["status_reason"], s["price"]["text"])]
        for text in [p["hint"], *service_texts]:
            if text and not all(translations.get(text["de"], {}).get(language) for language in LANGUAGES[1:]):
                yield f"{p['id']}: translation missing: {text['de']}"
        for service in p["services"]:
            street = "".join(letter for letter in a["street"].lower().replace("straße", "str") if letter.isalnum())
            key = (street, a["postcode"], service["category"])
            if key in seen:
                yield f"{p['id']}: same address and category as {seen[key]}, duplicate?"
            seen[key] = p["id"]
            evidence = service["evidence"]
            if (service["status"] == "unconfirmed") != bool(service["status_reason"]):
                yield f"{p['id']}: an unconfirmed provider needs a reason, and only then"
            if service["status"] == "confirmed" and service["self_pay"] != "yes":
                yield f"{p['id']}: confirmed, but the source does not say that self-payers can book it"
            if (service["category"] == "dexa") != bool(service["medical_reason_needed"]):
                yield f"{p['id']}: DEXA needs an answer about the medical reason, and only DEXA"
            if service["category"] == "dexa" and service["status"] == "confirmed" and len(evidence["words"]) < 2:
                yield f"{p['id']}: mark the device and what it measures (fat, muscle) in the quote"
            ids = [feature["id"] for feature in service["features"]]
            if len(ids) != len(set(ids)) or not known_features[service["category"]].issuperset(ids):
                yield f"{p['id']}: unknown or repeated service in {ids}"
            for entry in [evidence, *service["features"]]:
                if any(word not in entry["quote"] for word in entry["words"]):
                    yield f"{p['id']}: marked words are not in the quote: {entry['quote'][:60]}"
            for feature in service["features"]:
                if not feature["words"]:
                    yield f"{p['id']}: no marked words: {feature['quote'][:60]}"


def read_table(name):
    with (DATA / name).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def main():
    parser = command_line(__doc__)
    parser.add_argument("folder", type=Path, help="where the texts of the websites are saved: pages")
    crawled = parser.parse_args().folder
    cache_file = DATA / "geocache.json"
    cache = json.loads(cache_file.read_text("utf-8")) if cache_file.exists() else {}
    catalog = json.loads((DATA / "catalog.json").read_text("utf-8"))
    translations = {row["de"]: row for row in read_table("translations.csv")}
    base, table, providers = read_table("providers_base.csv"), read_table("features.csv"), []
    reviewers = {(row["region"], row["site"]): row["reviewer"] for row in read_table("review.csv")}
    for row in base:
        pages = read_pages(crawled, row["site"], row["region"])
        if not has_quote(pages.get(row["source_url"]), row["quote"]):
            print(f"look: {row['id']}: the quote is not on {row['source_url']}")
        for name, answer in (("referral", row["referral_needed"]), ("medical_reason", row["medical_reason"])):
            quote = row[f"{name}_quote"]
            if (answer in ("", "not_mentioned")) == bool(quote):
                print(f"look: {row['id']}: an answer about the {name} needs a quote, and only then")
            elif quote and not page_of(quote, pages):
                print(f"look: {row['id']}: the {name} quote is not on a saved page")
        features = features_of(row, table, pages)
        for feature in features:
            if not has_quote(pages.get(feature["url"]), feature["quote"]):
                print(f"look: {row['id']}: the quote for {feature['id']} is not on {feature['url']}")
        position = geocode(row, cache)
        if position and position["postcode"] != row["postcode"]:
            print(f"look: {row['id']}: postcode {row['postcode']}, map says {position['postcode']}")
        if position and not position["house_number"]:
            print(f"look: {row['id']}: house number not found, position is only the street")
        providers.append(build(row, features, pages, position, translations, reviewers[row["region"], row["site"]]))
    for line in table:
        ids = {row["id"] for row in base if (row["site"], row["category"]) == (line["site"], line["category"])}
        if not ids or not ids.issuperset(line["locations"].split(" | ") if line["locations"] else []):
            print(f"look: features.csv: no provider for {line['site']} {line['category']} {line['locations']}")
    cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1), "utf-8")
    features = {
        c["id"]: {f["id"] for f in catalog["features"] if f["category"] == c["id"]} for c in catalog["categories"]
    }
    for problem in problems(providers, features, {c["id"]: c for c in catalog["cities"]}, translations):
        print("look:", problem)
    # Cities with at least one decision: the app does not show a city whose first run is not finished
    finished = sorted({region for region, _ in reviewers})
    text = json.dumps({"review": REVIEW, "cities": finished, "providers": providers}, ensure_ascii=False, indent=1)
    (DATA / "providers.json").write_text(text, "utf-8")
    print(len(providers), "providers written")


if __name__ == "__main__":
    main()
