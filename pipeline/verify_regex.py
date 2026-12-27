"""Decide without the AI, with regular expressions: python verify_regex.py pages hamburg

The free alternative to verify.py. It writes the same files, so all other steps stay the same.

How it decides: SIGNALS has phrases that Claude Opus often chose as a proof, such as "ohne Überweisung". A website gets
points for each phrase next to a word such as "Bluttest" or "DEXA". The points are not guessed: "learn" calculates them
from the decisions of Opus in data/review.csv. A website with enough points and an address in the city is shown.
It counts words and does not understand a sentence, so it makes more mistakes than the AI. "test" shows how many.

python verify_regex.py learn   calculates the points again and saves them in data/regex_rules.json, for example after
                               Opus has decided about one more city
python verify_regex.py test    compares with Opus. Each city is judged with points from the other cities only
"""

import json
import math
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from functools import cache
from pathlib import Path

from build_data import COUNTRIES, DATA, LANGUAGES, clean, read_table
from crawl import ARTICLE_LINK, has_word
from regex_filter import BLOOD, SCAN, pieces, words
from third_party import answers
from verify import REGEX, feature_list, has_text, mistakes, sources, write_tables

from search import ROOT, command_line, host, known_city

RULES = DATA / "regex_rules.json"
PROCESSES = 6
NEAR = 2  # a phrase counts if it is at most this many sentences away from the name of the service
ROUNDS = 400  # of the calculation, more do not change the points
CAUTION = 10  # keeps the points small, because there are only a few providers to learn from
DOCTOR = (
    r"(überweis|zuweis|verordn|anordn|verschreib|rezept|laborauftrag|ärztlichen auftrag|arztbesuch|arzttermin|referral)"
)
PRICE = r"(€|\beur\b|\bchf\b|\bfr\.|euro)\s?\d|\d\s?(€|\beur\b|\bchf\b|euro|,-|\.-|\.–)"
SELF_PAY = (
    r"selbst-?\s?zahl|self[- ]?pay|selbst (zu )?(be)?zahl|\bigel\b|individuelle gesundheitsleistung|privat-?\s?leistung"
)
DEVICE = words(r"\bi?de?xa\b|dual[- ]?(x|energ|röntgen)|absorptiometr")
SIGNALS = {
    "blood": {
        "no_referral": words(
            rf"(ohne|keine?n?|weder|without|no)\b.{{0,45}}{DOCTOR}\w*",
            rf"{DOCTOR}\w*.{{0,40}}nicht (erforderlich|n(ö|o)t)",
        ),
        "own_wish": words(
            r"(auf|eigene[nrm]?|persönliche[nr]?) wunsch|wunsch(labor|wert|leist|untersuch|analys|test|profil|list)\w*",
            r"selbst (veranlass|verordn|auswähl|bestimm|beauftrag|zusammen)\w*|selbstauftrag",
            r"eigenständig|eigeninitiativ",
        ),
        "self_pay": words(
            rf"({SELF_PAY})\w*", r"privat\w* (verrechn|bezahl|zu bezahl|zahl)\w*|privat(tarif|preis|person)\w*"
        ),
        "invoice": words(
            r"kosten.{0,60}(selbst|privat)|nicht von.{0,30}(kasse|versicher)|krankenkasse.{0,30}(nicht|keine)"
        ),
        "price": words(PRICE),
        "book": words(
            r"(termin|online|direkt|test|blutabnahme|check).{0,30}(buch|vereinbar|reservier)\w*|warenkorb",
            r"(buch|book)\w*.{0,30}(termin|online|direkt|test|blut|blood)\w*|jetzt bestellen",
        ),
        "walk_in": words(r"direktlabor|walk-?in|ohne (vor)?termin|ohne voranmeldung"),
        "package": words(
            r"(blut|labor|gesundheits|vital|basis|vorsorge|health)-?\s?(check|paket|profil|panel)|biomarker"
        ),
        "values": words(r"ferritin|vitamin d|\btsh\b|hba1c|cholesterin"),
        "draw_here": words(
            r"blut(abnahme|entnahme)\w*.{0,60}(bei uns|vor ort|in unser|standort|labor)|abnahmestelle",
            r"(bei uns|vor ort|in unser\w*|standort)\b.{0,60}blut(abnahme|entnahme)|blutentnahme(zentr|stell)",
        ),
        "kit": words(r"test-?kit|heimtest|selbsttest|per post|zu hause|probenset"),
        "treatment": words(
            r"(vor|nach) (der|einer|dem|einem) (operation|op|eingriff)|thrombose|narkose|kontrastmittel"
        ),
        "article": words(r"studie|symptom|ursache|artikel|autor|lesen sie"),
    },
    "dexa": {
        "fat": words(
            r"k(ö|oe)rper-?\s?fett\w*|fett-?\s?(masse|anteil|messung|verteil|gewebe|gehalt|menge)\w*|body fat|\bfett\b"
        ),
        "muscle": words(
            r"muskel-?\s?(masse|anteil|index)?|skelettmuskel\w*|muscle|lean (mass|tissue)|magermasse|muskulatur"
        ),
        "composition": words(r"k(ö|oe)rper-?\s?(zusammensetz|komposition|analyse)\w*|body[- ]?(composition|scan)"),
        "whole_body": words(r"ganzkörper|whole[- ]body|full[- ]body"),
        "self_pay": words(rf"({SELF_PAY})\w*", r"selbst zu (bezahl|tragen)|nicht von.{0,30}kasse"),
        "price": words(PRICE),
        "offer": words(r"bieten|durchführ|bei uns|in unserer|wir messen|we (offer|measure)|buch|book"),
        "sport": words(r"sportler|training|athlet|fitness|diät|abnehm"),
        "bones": words(r"lendenwirbel|hüft|oberschenkelhals|osteoporose"),
        "other_method": words(r"\bbia\b|bioimpedanz|inbody|impedanz|3d-?scan|seca|tanita|calip"),
    },
}
ANCHOR = {"blood": BLOOD, "dexa": DEVICE}
MEASURES = ("fat", "muscle", "composition")
NAMES = {
    "is_lab": words(r"lab(or|s)?"),
    "is_test": words(r"blut|blood|check|vital|test"),
    "is_radiology": words(r"radiolog|röntgen|roentgen|diagnos|mrt"),
}
# The single services: the word must be on a page that also names the test
FEATURES = {
    "visceral_fat": words(r"vis[zc]eral\w*"),
    "segmental": words(r"segment\w*|(pro|einzelne\w*) körper(teil|region)\w*|arme.{0,20}beine"),
    "bone_density": words(r"knochendichte\w*|bone density"),
    "result_explained": words(r"(befund|ergebnis)\w*.{0,40}(besprech|besproch|erklär|erläuter)\w*|(be|aus)sprechung"),
    "blood_count": words(r"blutbild\w*|blood count"),
    "blood_sugar": words(r"hba1c|blutzucker\w*|glu[ck]ose|langzeitzucker"),
    "cholesterol": words(r"cholesterin\w*|\bldl\b|cholesterol"),
    "liver": words(r"leber\w*|\bggt\b|\bgpt\b|liver"),
    "kidney": words(r"nieren\w*|kreatinin\w*|kidney"),
    "thyroid": words(r"schilddrüse\w*|\btsh\b|thyroid"),
    "vitamins_minerals": words(r"vitamin\w*|mineralstoff\w*|mikronährstoff\w*|magnesium|\bzink\b"),
    "iron": words(r"ferritin|\beisen\w*|\biron\b"),
    "hormones": words(r"hormon\w*|testosteron\w*|östradiol|cortisol"),
    "heart_risk": words(r"(herz|kardio)\w*.{0,20}(risiko|check|profil|paket|vorsorge)\w*|lipoprotein ?\(a\)"),
    "sport_check": words(r"sport(ler)?-?\s?(check|profil|paket|panel)\w*|(check|profil|paket).{0,15}sportler"),
    "allergy": words(r"allergie\w*|allergy|\bige\b"),
    "gluten": words(r"gluten\w*|zöliakie"),
    "sti": words(r"\bhiv\b|syphilis|chlamydien|\bsti\b|\bstd\b|geschlechtskrank\w*"),
    "prostate": words(r"\bpsa\b|prostata\w*"),
    "no_appointment": words(r"(ohne|keine?n?) (vorherige )?(termin|voranmeldung)\w*|walk-?in"),
    "price_public": words(PRICE),
    "result_online": words(
        r"(befund|ergebnis|resultat)\w*.{0,60}(online|e-?mail|\bapp\b|portal|digital|download)\w*",
        r"(online|digital|elektronisch)\w*.{0,30}(befund|ergebnis|resultat)\w*",
    ),
    "medical_advice": words(r"(ärztlich|arzt|ärztin)\w*.{0,40}(beratung|besprechung|gespräch|erklär)\w*"),
}
OPEN = {
    "de": "Es gibt Hinweise auf dieses Angebot, aber die Wortregeln fanden keinen klaren Satz für Selbstzahler.",
    "en": "There are signs of this offer, but the word rules found no clear sentence for self-payers.",
    "vi": "Có dấu hiệu của dịch vụ này, nhưng quy tắc từ khóa không tìm thấy câu nào nói rõ cho người tự trả tiền.",
}
NOTHING = dict.fromkeys(LANGUAGES, "")


# ---------- what is on a website ----------
def sentences(page):
    """The text of a page in short parts: good quotes, and the words in one part belong together."""
    for piece in pieces(f"{page.get('title', '')}\n{page['text']}"):
        yield from (part for part in re.split(r"(?<=[.!?]) ", piece) if part)


def signals(category, pages):
    """(all signals of a website, the best places on it). A place is (signals, url, sentences, position)."""
    found, places, hits = set(), [], 0
    for page in pages:
        parts = list(sentences(page))
        anchors = [n for n, part in enumerate(parts) if ANCHOR[category].search(part)]
        hits += len(anchors)
        article = has_word(page["url"].partition("//")[2].partition("/")[2], ARTICLE_LINK)
        here = {}
        for n in anchors:
            around = range(max(0, n - NEAR), min(len(parts), n + NEAR + 1))
            for near in around:
                if near not in here:
                    here[near] = {name for name, phrase in SIGNALS[category].items() if phrase.search(parts[near])}
            near_by = set().union(*(here[near] for near in around))
            found |= {f"{name} in the sentence" for name in here[n]} | {f"{name} near" for name in near_by}
            if category == "dexa" and near_by.intersection(MEASURES):
                found |= {f"{name} near fat or muscle" for name in near_by - {*MEASURES}}
                found |= {"fat or muscle near"} | (
                    {"fat or muscle in the sentence"} if here[n] & {*MEASURES} else set()
                )
            if not article:
                places.append((near_by, page["url"], parts, n))
    found |= {f"named {number} times" for number in (3, 10, 30) if hits >= number}
    return found if hits else set(), places


def google_places(city):
    """({website: its places in this city}, {postcode: town}) from the saved answers of Google Maps."""
    digits, own = COUNTRIES[city["country"]][1], city["label"]["de"]
    found, towns = defaultdict(dict), {}
    for place in answers(ROOT / "search" / city["id"], "maps", "places"):
        parts = re.match(rf"(.+), (\d{{{digits}}}) ([^,]+)", place.get("address") or "")
        street = parts and next((part for part in parts[1].split(", ") if re.search(r"\D \d", part)), None)
        low, high = zip(*city["bounds"].values(), strict=True)
        if not street or not (low[0] <= place["latitude"] <= high[0] and low[1] <= place["longitude"] <= high[1]):
            continue
        town = parts[3].partition("Bezirk ")[0].rstrip("-")  # "Berlin-Bezirk Pankow" or only "Bezirk Spandau"
        if not town or town.startswith(f"{own}-"):  # "Hamburg-Nord"
            town = own
        towns[parts[2]] = own if own in (town, towns.get(parts[2])) else town
        entry = {"name": place["title"], "street": street, "postcode": parts[2], "phone": place.get("phoneNumber", "")}
        if place.get("website"):
            found[host(place["website"])][street_key(entry)] = entry
    maps = {
        site: [place | {"city": towns[place["postcode"]]} for place in places.values()]
        for site, places in found.items()
    }
    return maps, towns


def street_key(place):
    street = place["street"].lower().replace("straße", "str").replace("strasse", "str")
    return "".join(letter for letter in street if letter.isalnum()), place["postcode"]


def written_address(city, towns, name, pages):
    """The address in this city or its surroundings that these pages name most often, or nothing."""
    digits, own = COUNTRIES[city["country"]][1], {city["label"]["de"].lower(), *city["aliases"]}
    address = re.compile(
        r"(?:^|[\n,;|:•·] *)([A-ZÄÖÜ][\w.\-]*(?: [\w.\-]+){0,3} \d{1,4} ?[a-zA-Z]?(?: ?[-–/] ?\d{1,4} ?[a-zA-Z]?)?)"
        rf"\s*[,|•·–-]?\s*(?:[A-Z]{{1,2}}[- ])?(\d{{{digits}}})\s+([A-ZÄÖÜ]\w+)"
    )
    found = Counter()
    for page in pages:
        for street, postcode, town in dict.fromkeys(address.findall(page["text"])):
            if town.lower() in own or postcode in towns:
                found[" ".join(street.split()), postcode] += 1
    if not found:
        return []
    (street, postcode), _ = found.most_common(1)[0]
    town = towns.get(postcode, city["label"]["de"])
    return [{"name": name, "street": street, "postcode": postcode, "city": town, "phone": ""}]


def look(job):
    """Everything the rules need to know about one website."""
    candidate, city, maps, towns, folder = job
    pages, contact = sources(folder, candidate)
    result = {"site": candidate["site"], "region": city["id"], "signals": {}, "answer": {}}
    name = candidate["names"].split(" | ")[0] or candidate["site"]
    if not any(SCAN.search(page["text"]) or BLOOD.search(page["text"]) for page in pages):
        return result
    imprint = [] if maps else written_address(city, towns, name, contact)
    locations = maps or imprint or written_address(city, towns, name, pages)
    if not locations:  # an article, or a provider in another city
        return result
    general = {key for key, phrase in NAMES.items() if phrase.search(f"{candidate['names']} {candidate['site']}")}
    general |= {"on Google Maps"} if maps else {"address in the imprint"} if imprint else set()
    if sum(has_word(page["url"].partition("//")[2], ARTICLE_LINK) for page in pages) >= max(2, len(pages) * 0.3):
        general.add("many articles")
    for category in SIGNALS:
        found, places = signals(category, pages)
        if found and places:
            result["signals"][category] = sorted(found | general)
            result["answer"][category] = offer(category, places, pages, locations)
    return result


# ---------- the answer, in the form of verify.py ----------
def marked(text, *phrases):
    """The words in a quote that the app marks."""
    return list(dict.fromkeys(hit[0].strip() for phrase in phrases if (hit := phrase.search(text)) and hit[0].strip()))


def offer(category, places, pages, locations):
    """The details of one service, with the sentence that has the most signals as the proof."""
    proofs = ("no_referral", "own_wish", "self_pay", "book", "price", "draw_here") if category == "blood" else MEASURES
    chosen = SIGNALS[category]
    extra = {"self_pay", "price"} if category == "dexa" else set()
    near_by, url, parts, n = max(places, key=lambda place: len(place[0] & {*proofs, *extra}))
    quote = parts[n]
    if category == "dexa" and not any(chosen[name].search(quote) for name in MEASURES):  # named in the next sentence
        others = [
            m
            for m in range(max(0, n - NEAR), min(len(parts), n + NEAR + 1))
            if any(chosen[x].search(parts[m]) for x in MEASURES)
        ]
        if others:
            quote = " … ".join(parts[m] for m in sorted((n, others[0])))
    free = next(
        (
            part
            for _, _, texts, at in places
            for part in texts[max(0, at - NEAR) : at + NEAR + 1]
            if category == "blood" and chosen["no_referral"].search(part)
        ),
        "",
    )
    everywhere = set().union(*(place[0] for place in places)) if category == "blood" else near_by
    pays = bool(everywhere & {"self_pay", "price", "invoice"})
    names = MEASURES if category == "dexa" else proofs[:3]
    marks = marked(quote, ANCHOR[category], *(chosen[name] for name in names))
    clear = pays and (bool(everywhere & {"no_referral", "own_wish"}) if category == "blood" else len(marks) > 1)
    return {
        **{"category": category, "quote": quote, "url": url, "words": marks, "self_pay": "yes" if pays else "unclear"},
        **{"referral_needed": "no" if free else "not_mentioned", "referral_quote": free},
        **{"medical_reason": "not_mentioned" if category == "dexa" else "", "medical_reason_quote": ""},
        **{"price_text": NOTHING, "price_from": None, "status_reason": NOTHING if clear else OPEN, "hint": NOTHING},
        **{"locations": locations, "features": services(category, pages)},
    }


@cache
def feature_ids():
    return feature_list(json.loads((DATA / "catalog.json").read_text("utf-8")))


def services(category, pages):
    """The single services, each with the first sentence that names it."""
    found = {}
    for page in pages:
        if "date" in page or has_word(page["url"].partition("//")[2].partition("/")[2], ARTICLE_LINK):
            continue  # a review or an article
        parts = list(sentences(page))
        if not any(ANCHOR[category].search(part) for part in parts):
            continue
        for name in feature_ids()[category].keys() - found.keys():
            if part := next((part for part in parts if FEATURES[name].search(part)), None):
                found[name] = {"id": name, "quote": part, "url": page["url"], "words": marked(part, FEATURES[name])}
    return [found[name] for name in feature_ids()[category] if name in found]


# ---------- the points ----------
def chance(model, found):
    """How likely Opus would show this website, from 0 to 1."""
    points = model["start"] + sum(model["points"].get(name, 0) for name in found)
    return 1 / (1 + math.exp(-max(-30, min(30, points))))


def calculate(rows):
    """Logistic regression: the points that fit best to the decisions of Opus. rows: [(signals, shown by Opus?)]"""
    names = sorted({name for found, _ in rows for name in found})
    points, start, size, start_size = dict.fromkeys(names, 0.0), -2.0, dict.fromkeys(names, 1e-6), 1e-6
    for _ in range(ROUNDS):
        change, start_change, model = dict.fromkeys(names, 0.0), 0.0, {"start": start, "points": points}
        for found, shown in rows:
            error = chance(model, found) - shown
            start_change += error / len(rows)
            for name in found:
                change[name] += error / len(rows)
        for name in names:
            step = change[name] + CAUTION * points[name] / len(rows)
            size[name] += step**2
            points[name] -= 0.3 * step / math.sqrt(size[name])
        start_size += start_change**2
        start -= 0.3 * start_change / math.sqrt(start_size)
    return {"start": round(start, 2), "points": {name: round(value, 2) for name, value in points.items()}}


def train(rows):
    """The points, and the limit from which on a website is shown: the one with the fewest mistakes in unseen parts."""
    parts, unseen = [rows[n::5] for n in range(5)], []
    for n, part in enumerate(parts):
        model = calculate([row for m, other in enumerate(parts) if m != n for row in other])
        unseen += [(chance(model, found), shown) for found, shown in part]

    def quality(limit):
        shown = [right for value, right in unseen if value >= limit]
        return 2 * sum(shown) / max(1, len(shown) + sum(right for _, right in unseen))

    return calculate(rows) | {"limit": max((n / 100 for n in range(10, 75, 5)), key=quality)}


def job_train(rows):
    return {category: train(rows[category]) for category in rows}


# ---------- decide ----------
def judge(looked, rules):
    """{website: answer} for one city. An address counts once: the website with the higher chance keeps it."""
    result = {item["site"]: {"provider": item["site"], "offers": []} for item in looked}
    for category in SIGNALS:
        nothing = {"status": "no", "reason": f"The word rules found no clear signs of this service ({category})"}
        for answer in result.values():
            answer[category] = nothing
        ranked = [
            (chance(rules[category], item["signals"][category]), item) for item in looked if category in item["signals"]
        ]
        used = set()
        for value, item in sorted(ranked, key=lambda entry: (-entry[0], entry[1]["site"])):
            if value < rules[category]["limit"]:
                break
            found = item["answer"][category]
            free = [place for place in found["locations"] if street_key(place) not in used]
            if not free:
                continue
            used |= {street_key(place) for place in free}
            answer = result[item["site"]]
            answer["provider"] = free[0]["name"]
            answer["offers"].append(found | {"locations": free})
            status = "unconfirmed" if found["status_reason"]["de"] else "yes"
            answer[category] = {"status": status, "reason": f"Word rules: {value:.0%} sure ({category})"}
    return result


def jobs(crawled, city, sites):
    (maps, towns), folder = google_places(city), crawled / city["id"]
    return [
        (candidate, city, maps.get(candidate["site"], []), towns, folder)
        for candidate in read_table("candidates.csv")
        if candidate["region"] == city["id"]
        and (sites is None or candidate["site"] in sites)
        and (folder / f"{candidate['site']}.json").exists()
        and has_text(folder, candidate)
    ]


def opus_decisions():
    """{(city, website): {service: decision}} of all websites that Opus has judged."""
    return {
        (row["region"], row["site"]): {category: row[category] for category in SIGNALS}
        for row in read_table("review.csv")
        if row["reviewer"] != REGEX and row["dexa"] != "unknown"
    }


def rows_of(looked, decisions, without=()):
    """What the calculation learns from: the websites that have an address in the city and name the service."""
    return {
        category: [
            (item["signals"][category], int(decisions[item["region"], item["site"]][category] != "no"))
            for item in looked
            if category in item["signals"] and item["region"] not in without and item["site"] not in without
        ]
        for category in SIGNALS
    }


def compare(cities, pool):
    """Judge each city with points from the other cities, as if it was new. Chains of this city are left out too."""
    decisions = opus_decisions()
    judged = {city: {site for region, site in decisions if region == city} for city in cities}
    work = [
        job for region, city in cities.items() if judged[region] for job in jobs(ROOT / "pages", city, judged[region])
    ]
    looked = list(pool.map(look, work, chunksize=8))
    regions = [region for region in cities if judged[region]]
    rules = pool.map(job_train, [rows_of(looked, decisions, {region, *judged[region]}) for region in regions])
    results = {}
    for region, learned in zip(regions, rules, strict=True):
        answers_here = judge([item for item in looked if item["region"] == region], learned)
        for category in SIGNALS:
            counts = Counter()
            for site in judged[region]:
                opus = decisions[region, site][category]
                regex = answers_here[site][category]["status"] if site in answers_here else "no"
                counts["websites"] += 1
                counts["opus"] += opus != "no"
                counts["regex"] += regex != "no"
                counts["both"] += opus != "no" and regex != "no"
                counts["same_status"] += opus != "no" and {"yes": "yes", "unsure": "unconfirmed"}[opus] == regex
            results[region, category] = counts
    return looked, decisions, results


def summary(results, category=None, region=None):
    chosen = [c for (where, what), c in results.items() if category in (None, what) and region in (None, where)]
    return {key: sum(c[key] for c in chosen) for key in ("websites", "opus", "regex", "both", "same_status")}


def show(results, cities):
    print(f"{'':12}{'Opus shows':>12}{'regex shows':>12}{'both':>6}{'missed':>8}{'extra':>7}{'same status':>13}")
    lines = [(f"{region} {category}", summary(results, category, region)) for region, category in results]
    lines += [(f"all {category}", summary(results, category)) for category in SIGNALS] + [("all", summary(results))]
    for name, s in lines:
        numbers = (s["opus"], s["regex"], s["both"], s["opus"] - s["both"], s["regex"] - s["both"], s["same_status"])
        print(
            f"{name:16}"
            + "".join(f"{number:>{width}}" for number, width in zip(numbers, (8, 12, 6, 8, 7, 13), strict=True))
        )


def main():
    catalog = json.loads((DATA / "catalog.json").read_text("utf-8"))
    cities = {city["id"]: city for city in catalog["cities"]}
    parser = command_line(__doc__)
    parser.add_argument("folder", help='where the texts of the websites are saved: pages. Or "learn" or "test"')
    parser.add_argument(
        "city", nargs="?", type=known_city, help="id of the city in data/catalog.json, for example wien"
    )
    arguments = parser.parse_args()
    if not arguments.city and arguments.folder not in ("learn", "test"):
        parser.error("the city is missing")
    with ProcessPoolExecutor(PROCESSES) as pool:
        if arguments.folder in ("learn", "test"):
            looked, decisions, results = compare(cities, pool)
            show(results, cities)
            if arguments.folder == "learn":
                rules = job_train(rows_of(looked, decisions))
                about = {"learned_from": sorted({region for region, _ in results}), "compared": summary(results)}
                RULES.write_text(json.dumps(about | rules, ensure_ascii=False, indent=1) + "\n", "utf-8")
                print("saved in", RULES.relative_to(ROOT))
            return
        crawled, city = Path(arguments.folder), arguments.city
        # A decision of the AI is better: it stays
        by_ai = {site for region, site in opus_decisions() if region == city["id"]}
        todo = [job for job in jobs(crawled, city, None) if job[0]["site"] not in by_ai]
        looked = list(pool.map(look, todo, chunksize=8))
    out = ROOT / "answers" / city["id"]
    out.mkdir(parents=True, exist_ok=True)
    status = Counter()
    pages_of = {job[0]["site"]: job for job in todo}
    for site, answer in judge(looked, json.loads(RULES.read_text("utf-8"))).items():
        wrong = []
        if answer["offers"]:
            candidate, *_, folder = pages_of[site]
            known = {
                p["url"]: {**p, "text": clean(p["title"] + " " + p["text"])} for p in sources(folder, candidate)[0]
            }
            wrong = list(mistakes(answer, known, feature_ids(), city["country"]))
            print(f"{site}: DEXA {answer['dexa']['status']}, blood {answer['blood']['status']}", *wrong, flush=True)
        status.update(answer[category]["status"] for category in SIGNALS)
        saved = {"site": site, "region": city["id"], "read": "regex", "checked_on": date.today().isoformat()}
        text = json.dumps(saved | {"mistakes": wrong, "answer": answer}, ensure_ascii=False, indent=1)
        (out / f"{site}.json").write_text(text, "utf-8")
    print(f"{len(looked)} websites judged with word rules: {status['yes']} yes, {status['unconfirmed']} unconfirmed")
    write_tables(crawled, cities)


if __name__ == "__main__":
    main()
