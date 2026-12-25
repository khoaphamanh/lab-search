"""Build data/providers.json: reviewed base table + website features (regex) + coordinates.

Usage: python build_data.py pages
"""

import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import rules

DATA = Path(__file__).resolve().parent.parent / "data"
LANGUAGES = ("de", "en", "vi")
# Name for the map search, digits of a postcode, currency
COUNTRIES = {"DE": ("Deutschland", 5, "EUR"), "AT": ("Österreich", 4, "EUR"), "CH": ("Schweiz", 4, "CHF")}
REVIEW = {
    "reviewer": "Claude Opus 5.6 (AI model)",
    "method": "read the website text, no phone calls",
    "details": "README.md",
}


def geocode(row, cache):
    """Address -> coordinates with OpenStreetMap Nominatim (at most 1 request per second)."""
    street = re.sub(r",.*", "", row["street"])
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


def on_website(quote, url, pages):
    """Is the quote of the reviewer really on this page? Line breaks do not matter, " … " stands for left out text."""
    texts = [rules.clean(page["title"] + "\n" + page["text"]) for page in pages if page["url"] == url]
    parts = [" ".join(part.split()) for part in quote.split(" … ")]
    return any(all(part in " ".join(text.split()) for part in parts) for text in texts)


def page_of(quote, pages):
    """Address of the first page with this quote, or None."""
    return next((page["url"] for page in pages if on_website(quote, page["url"], pages)), None)


def evidence(row):
    """The sentence that proves the offer, chosen by the reviewer. For DEXA with the words the app marks."""
    patterns = (rules.DEXA, rules.BODY_COMPOSITION) if row["category"] == "dexa" else ()
    words = [word for pattern in patterns for _, word in rules.matches(row["quote"], pattern)]
    return {"quote": row["quote"], "url": row["source_url"], "words": list(dict.fromkeys(words))}


def build(row, pages, position, translations):
    """One entry of providers.json. The reviewer decides the status, the rules find the features."""
    category = row["category"]
    answer = (rules.dexa if category == "dexa" else rules.blood)(pages)[0]
    # A chain or a big website: only the pages that describe the offer of this location
    own_pages = [page for page in pages if re.search(row["feature_pages"], page["url"])]
    found = [
        {"id": name, **proof}
        for name, proof in rules.features(own_pages, category).items()
        if name != "referral_needed"
    ]
    if category == "blood" and row["referral_needed"] == "no":  # decided by the reviewer, not by the rules
        quote = row["referral_quote"]
        found.append({"id": "no_referral", "quote": quote, "url": page_of(quote, pages), "words": [quote]})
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
                "rule_answer": answer,  # yes / check / no, decided by the regex rules
                "self_pay": row["self_pay"],  # yes / no / unclear
                "referral_needed": row["referral_needed"],  # yes / no / not_mentioned
                "referral_quote": row["referral_quote"] or None,  # the sentence that says yes or no
                "price": {
                    "text": translated(row["price_text"], translations),
                    "from": float(row["price_from"]) if row["price_from"] else None,
                    "currency": COUNTRIES[row["country"]][2],
                },
                "features": found,
                "evidence": evidence(row),
            }
        ],
        "hint": translated(row["hint"], translations),
        "source_url": row["source_url"],
        "checked_on": row["checked_on"],
    }


def problems(providers, known_features, cities, translations):
    """Data checks: missing values, wrong coordinates, duplicates, missing translations."""
    seen = {}
    for p in providers:
        a, where = p["address"], p["location"]
        if not (a["street"] and re.fullmatch(rf"\d{{{COUNTRIES[a['country']][1]}}}", a["postcode"])):
            yield f"{p['id']}: address incomplete"
        bounds = cities[p["region"]]["bounds"] if p["region"] in cities else {}
        if not where or not bounds or not all(low <= where[k] <= high for k, (low, high) in bounds.items()):
            yield f"{p['id']}: no coordinates in the region"
        for text in [p["hint"], *(s["price"]["text"] for s in p["services"])]:
            if text and not all(translations.get(text["de"], {}).get(language) for language in LANGUAGES[1:]):
                yield f"{p['id']}: translation missing: {text['de']}"
        for service in p["services"]:
            key = (re.sub(r"\W|str(aße|\.)?", "", a["street"].lower()), a["postcode"], service["category"])
            if key in seen:
                yield f"{p['id']}: same address and category as {seen[key]}, duplicate?"
            seen[key] = p["id"]
            if service["status"] == "confirmed" and service["rule_answer"] != "yes":
                yield f"{p['id']}: confirmed by the reviewer, but the rules say {service['rule_answer']}"
            if service["category"] == "dexa" and service["status"] == "confirmed":
                quote = service["evidence"]["quote"]
                if not (rules.DEXA.search(quote) and rules.BODY_COMPOSITION.search(quote)):
                    yield f"{p['id']}: the quote does not name both DEXA and fat, muscle or body composition"
            for feature in service["features"]:
                if feature["id"] not in known_features:
                    yield f"{p['id']}: unknown feature {feature['id']}"
                if not feature["words"]:
                    yield f"{p['id']}: quote without matched words: {feature['quote'][:60]}"


def main():
    crawled = Path(sys.argv[1])
    cache_file = DATA / "geocache.json"
    cache = json.loads(cache_file.read_text("utf-8")) if cache_file.exists() else {}
    catalog = json.loads((DATA / "catalog.json").read_text("utf-8"))
    with (DATA / "translations.csv").open(encoding="utf-8") as file:
        translations = {row["de"]: row for row in csv.DictReader(file)}
    providers = []
    with (DATA / "providers_base.csv").open(encoding="utf-8") as file:
        for row in csv.DictReader(file):
            pages = json.loads((crawled / row["region"] / f"{row['site']}.json").read_text("utf-8"))["pages"]
            if not on_website(row["quote"], row["source_url"], pages):
                print(f"look: {row['id']}: the quote is not on {row['source_url']}")
            if (row["referral_needed"] == "not_mentioned") == bool(row["referral_quote"]):
                print(f"look: {row['id']}: a referral answer needs a quote, and only then")
            elif row["referral_quote"] and not page_of(row["referral_quote"], pages):
                print(f"look: {row['id']}: the referral quote is not on the website")
            position = geocode(row, cache)
            if position and position["postcode"] != row["postcode"]:
                print(f"look: {row['id']}: postcode {row['postcode']}, map says {position['postcode']}")
            if position and not position["house_number"]:
                print(f"look: {row['id']}: house number not found, position is only the street")
            providers.append(build(row, pages, position, translations))
    cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1), "utf-8")
    features, cities = {f["id"] for f in catalog["features"]}, {c["id"]: c for c in catalog["cities"]}
    for problem in problems(providers, features, cities, translations):
        print("look:", problem)
    text = json.dumps({"review": REVIEW, "providers": providers}, ensure_ascii=False, indent=1)
    (DATA / "providers.json").write_text(text, "utf-8")
    print(len(providers), "providers written")


if __name__ == "__main__":
    main()
