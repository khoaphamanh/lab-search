"""Let the AI read the saved texts and decide: python verify.py pages berlin [site ... | all]

Without a site: every website of the city that has no decision in data/review.csv yet. With sites or "all": these are
read again, and the new decision replaces the old one.

Each answer is saved in answers/<city>/<site>.json. The tables of the providers, their services and the translations
are written from these files, so nobody has to edit them. "python verify.py tables" writes them without the AI.

The instructions for the AI are in data/prompt.md. Every quote in its answer is searched on the saved page. If one is
missing, the AI gets one more try with a list of the mistakes. An answer that is still wrong is not used.
Needs Claude Code (the command "claude") with a login. The users of the app need neither.
"""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from build_data import COUNTRIES, DATA, LANGUAGES, clean, has_quote, page_of, read_table
from unreadable import reason

from search import ROOT

MODEL, MODEL_NAME = "claude-opus-5-6", "Claude Opus 5.6"
EFFORT = "medium"
THREADS = 4
TIMEOUT = 900
PRICE = 0.5  # dollars per website at API prices, the average of the first 105
MAX_LETTERS = 400_000  # per website. More than any provider has so far, only portals and magazines are longer
STATUS = {"yes": "confirmed", "unconfirmed": "unconfirmed"}  # words in providers_base.csv
REVIEW_WORD = {"yes": "yes", "unconfirmed": "unsure", "no": "no"}  # words in review.csv


def record(**fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def choice(*values):
    return {"type": "string", "enum": list(values)}


def array(items):
    return {"type": "array", "items": items}


TEXT = {"type": "string"}
TRANSLATED = record(**dict.fromkeys(LANGUAGES, TEXT))
DECISION = record(status=choice("yes", "unconfirmed", "no"), reason=TEXT)


def schema(feature_ids):
    """The form that the AI fills in."""
    offer = record(
        category=choice("dexa", "blood"),
        quote=TEXT,
        url=TEXT,
        words=array(TEXT),
        self_pay=choice("yes", "unclear"),
        referral_needed=choice("yes", "no", "not_mentioned"),
        referral_quote=TEXT,
        medical_reason=choice("yes", "personal", "no", "not_mentioned", ""),
        medical_reason_quote=TEXT,
        price_text=TRANSLATED,
        price_from={"type": ["number", "null"]},
        status_reason=TRANSLATED,
        hint=TRANSLATED,
        locations=array(record(name=TEXT, street=TEXT, postcode=TEXT, city=TEXT, phone=TEXT)),
        features=array(record(id=choice(*feature_ids), quote=TEXT, url=TEXT, words=array(TEXT))),
    )
    return record(provider=TEXT, dexa=DECISION, blood=DECISION, offers=array(offer))


def feature_list(catalog):
    """The services of catalog.json. "no_referral" is no question of its own: it comes from referral_needed."""
    return {
        category["id"]: {
            feature["id"]: feature["label"]["en"]
            for feature in catalog["features"]
            if feature["category"] == category["id"] and feature["id"] != "no_referral"
        }
        for category in catalog["categories"]
    }


def instructions(city, features):
    lines = [f"- {category}: `{name}` ({label})" for category, ids in features.items() for name, label in ids.items()]
    prompt = (DATA / "prompt.md").read_text("utf-8")
    return prompt.replace("{city}", city["label"]["en"]).replace("{features}", "\n".join(lines))


def letters(name):
    return "".join(letter for letter in name.lower() if letter.isalnum())


def sources(folder, candidate):
    """(pages that can be quoted, pages with addresses) of a website, its booking profiles and its Google reviews."""
    site = json.loads((folder / f"{candidate['site']}.json").read_text("utf-8"))
    pages = list(site["pages"])
    others = folder / "_third_party.json"
    # The name on Google Maps, or the website without its ending: medisyn.ch belongs to "MEDISYN Stadelhofen"
    names = [letters(name) for name in [*candidate["names"].split(" | "), candidate["site"].rpartition(".")[0]] if name]
    if others.exists():
        for page in json.loads(others.read_text("utf-8"))["pages"]:
            if any(name in letters(page["title"]) for name in names):
                pages.append(page)
    return pages, site["contact"]


def has_text(folder, candidate):
    """A website that could not be read is left out, unless a profile or a review says something about the provider."""
    pages, _ = sources(folder, candidate)
    own = json.loads((folder / f"{candidate['site']}.json").read_text("utf-8"))
    return len(pages) > len(own["pages"]) or not reason(own)


def material(candidate, pages, contact):
    """The text for the AI, and the pages that did not fit. The crawler saves the most useful pages first."""
    parts = [f"Website: {candidate['site']}"]
    if candidate["names"]:
        parts.append(f"Places on Google Maps: {candidate['names']}\nTheir addresses: {candidate['addresses']}")
    length, left_out = 0, []
    notes = [(page, "\nAddress only, do not quote this page.") for page in contact] + [(page, "") for page in pages]
    for page, note in notes:
        if length + len(page["text"]) > MAX_LETTERS:
            left_out.append(page["url"])
            continue
        length += len(page["text"])
        day = f"\nDate: {page['date']}" if "date" in page else ""
        parts.append(f"=== {page['url']}{note}{day}\nTitle: {page.get('title', '')}\n{page['text']}")
    return "\n\n".join(parts), left_out


def ask(system, text, form):
    """One question to the AI: no tools, no settings of this computer, so everybody gets the same conditions."""
    command = ["claude", "-p", "--model", MODEL, "--effort", EFFORT, "--tools", "", "--safe-mode"]
    command += ["--no-session-persistence", "--output-format", "json", "--json-schema", json.dumps(form)]
    with tempfile.TemporaryDirectory() as empty:
        file = Path(empty) / "prompt.md"
        file.write_text(system, "utf-8")
        command += ["--system-prompt-file", str(file)]
        done = subprocess.run(command, input=text, capture_output=True, text=True, timeout=TIMEOUT, cwd=empty)
    try:
        result = json.loads(done.stdout)
    except ValueError:
        raise RuntimeError((done.stderr or done.stdout).strip()[:200] or "no answer") from None
    if result.get("is_error") or not result.get("structured_output"):
        raise RuntimeError(str(result.get("result") or result.get("subtype"))[:200])
    return result["structured_output"], result.get("total_cost_usd", 0)


def mistakes(answer, pages, features, country):
    """What a script can check. Whether a sentence was understood correctly is not one of these things."""
    offers = {offer["category"]: offer for offer in answer["offers"]}
    expected = {category for category in features if answer[category]["status"] != "no"}
    if len(offers) != len(answer["offers"]) or set(offers) != expected:
        yield f"offers must have exactly one entry for each of: {sorted(expected) or 'nothing'}"
    for category, offer in offers.items():
        status = answer[category]["status"]
        quotes = [("offer", offer), *((feature["id"], feature) for feature in offer["features"])]
        for name, entry in quotes:
            if not entry["quote"] or not has_quote(pages.get(entry["url"]), entry["quote"]):
                yield f"{category}, {name}: this quote is not on {entry['url']}: {entry['quote']}"
            for word in entry["words"]:
                if word not in clean(entry["quote"]):
                    yield f"{category}, {name}: '{word}' is not in the quote: {entry['quote']}"
            if name != "offer" and not entry["words"]:
                yield f"{category}, {name}: words are missing"
        for name, answered in (("referral", offer["referral_needed"]), ("medical_reason", offer["medical_reason"])):
            quote = offer[f"{name}_quote"]
            if (answered in ("", "not_mentioned")) == bool(quote):
                yield f"{category}: the answer about {name} needs a quote, and only 'not_mentioned' has none"
            elif quote and not page_of(quote, pages):
                yield f"{category}: the {name} quote is not on a page: {quote}"
        if (category == "dexa") != bool(offer["medical_reason"]):
            yield f"{category}: medical_reason is for dexa, and only for dexa"
        if status == "yes" and offer["self_pay"] != "yes":
            yield f"{category}: 'yes' is only possible if self_pay is 'yes'"
        if status == "yes" and category == "dexa" and len(offer["words"]) < 2:
            yield "dexa: words must have the device and what it measures"
        if (status == "unconfirmed") != bool(offer["status_reason"]["de"]):
            yield f"{category}: status_reason is for 'unconfirmed', and only for that"
        ids = [feature["id"] for feature in offer["features"]]
        if len(ids) != len(set(ids)) or not set(ids) <= set(features[category]):
            yield f"{category}: features that are repeated or belong to the other service: {ids}"
        if not offer["locations"]:
            yield f"{category}: no address"
        for place in offer["locations"]:
            digits = COUNTRIES[country][1]
            if not (place["name"] and place["street"] and place["city"]) or not (
                place["postcode"].isdigit() and len(place["postcode"]) == digits
            ):
                yield f"{category}: address incomplete, the postcode has {digits} digits: {place}"


def verify(candidate, city, features, folder):
    """Ask, check the answer, ask once more if something is wrong."""
    pages, contact = sources(folder, candidate)
    text, left_out = material(candidate, pages, contact)
    known = {page["url"]: {**page, "text": clean(page["title"] + " " + page["text"])} for page in pages}
    system = instructions(city, features)
    form = schema([name for ids in features.values() for name in ids])
    answer, cost = ask(system, text, form)
    wrong = list(mistakes(answer, known, features, city["country"]))
    tries = 1
    if wrong:
        notes = "\n".join(f"- {line}" for line in wrong)
        again = f"{text}\n\n=== Your first answer\n{json.dumps(answer, ensure_ascii=False)}\n\n"
        again += f"=== Mistakes that the script found in it\n{notes}\n\nCorrect them and give the whole answer again."
        answer, more = ask(system, again, form)
        wrong, cost, tries = list(mistakes(answer, known, features, city["country"])), cost + more, 2
    return {
        **{"site": candidate["site"], "region": city["id"], "model": MODEL, "effort": EFFORT},
        "prompt": hashlib.sha256(system.encode()).hexdigest()[:12],  # shows which answers belong to an older prompt
        **{"checked_on": date.today().isoformat(), "tries": tries, "cost_usd": round(cost, 4)},
        **{"pages_left_out": left_out, "mistakes": wrong, "answer": answer},
    }


def slug(name):
    name = name.lower().translate({ord("ä"): "ae", ord("ö"): "oe", ord("ü"): "ue", ord("ß"): "ss"})
    ascii_only = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "-".join("".join(letter if letter.isalnum() else " " for letter in ascii_only).split())


def provider_lines(saved, city, website, used):
    """The answer as lines for the tables. `used` has the ids of all addresses so far."""
    answer, site = saved["answer"], saved["site"]
    lines = {"providers_base": [], "features": [], "translations": []}
    for offer in answer["offers"]:
        category = offer["category"]
        ids = []
        for place in offer["locations"]:
            name = slug(place["name"])
            options = [name, f"{name}-{place['postcode']}", *(f"{name}-{place['postcode']}-{n}" for n in range(2, 50))]
            ids.append(next(option for option in options if option not in used))
            used.add(ids[-1])
            lines["providers_base"].append(
                {
                    **{"id": ids[-1], "site": site, "region": city["id"], "provider": answer["provider"]},
                    **{"name": place["name"], "category": category, "status": STATUS[answer[category]["status"]]},
                    **{"status_reason": offer["status_reason"]["de"], "self_pay": offer["self_pay"]},
                    **{key: offer[key] for key in ("referral_needed", "referral_quote")},
                    **{key: offer[key] for key in ("medical_reason", "medical_reason_quote")},
                    **{key: place[key] for key in ("street", "postcode", "city")},
                    **{"country": city["country"], "phone": place["phone"], "website": website},
                    "price_text": offer["price_text"]["de"],
                    "price_from": "" if offer["price_from"] is None else f"{offer['price_from']:g}",
                    **{"hint": offer["hint"]["de"], "source_url": offer["url"], "quote": offer["quote"]},
                    **{"checked_on": saved["checked_on"], "quote_words": " | ".join(offer["words"])},
                }
            )
        where = {"site": site, "category": category, "locations": " | ".join(ids)}
        for entry in offer["features"]:
            words = " | ".join(entry["words"])
            lines["features"].append(
                where | {"feature": entry["id"], "quote": entry["quote"], "url": entry["url"], "words": words}
            )
        lines["translations"] += [offer[key] for key in ("status_reason", "price_text", "hint") if offer[key]["de"]]
    return lines


def review_line(saved):
    answer = saved["answer"]
    why = "; ".join(dict.fromkeys(answer[category]["reason"] for category in ("dexa", "blood")))
    return {
        **{"site": saved["site"], "region": saved["region"]},
        **{category: REVIEW_WORD[answer[category]["status"]] for category in ("dexa", "blood")},
        **{"read": "pages", "reason": why, "reviewer": MODEL_NAME, "checked_on": saved["checked_on"]},
    }


def write_table(name, rows):
    with (DATA / f"{name}.csv").open(encoding="utf-8") as file:
        columns = next(csv.reader(file))
    with (DATA / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_tables(crawled, cities):
    """All tables from the saved answers. An answer with mistakes is left out."""
    review = {(row["region"], row["site"]): row for row in read_table("review.csv")}
    tables, used = {"providers_base": [], "features": [], "translations": []}, set()
    names = {}  # {site: provider}: the AI can write the name of a chain differently for each city, the first one counts
    for region, city in cities.items():
        for file in sorted((ROOT / "answers" / region).glob("*.json")):
            saved = json.loads(file.read_text("utf-8"))
            if saved["mistakes"]:
                continue
            review[region, saved["site"]] = review_line(saved)
            saved["answer"]["provider"] = names.setdefault(saved["site"], saved["answer"]["provider"])
            pages = json.loads((crawled / region / file.name).read_text("utf-8"))["pages"]
            # The address that the crawler reached: some websites do not work without "www."
            website = "{0.scheme}://{0.netloc}/".format(urlparse(pages[0]["url"])) if pages else f"https://{file.stem}/"
            for name, lines in provider_lines(saved, city, website, used).items():
                tables[name] += lines
    # The first translation of a text counts, the same text can be in several answers
    tables["translations"] = list({row["de"]: row for row in reversed(tables["translations"])}.values())[::-1]
    for name, rows in tables.items():
        write_table(name, rows)
    write_table("review", review.values())
    print(len(tables["providers_base"]), "addresses written to the tables, now run build_data.py")


def main():
    catalog = json.loads((DATA / "catalog.json").read_text("utf-8"))
    cities = {city["id"]: city for city in catalog["cities"]}
    if sys.argv[1] == "tables":
        write_tables(ROOT / "pages", cities)
        return
    crawled, region, wanted = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    folder, city, features = crawled / region, cities[region], feature_list(catalog)
    decided = {row["site"] for row in read_table("review.csv") if row["region"] == region}
    todo = []
    for candidate in read_table("candidates.csv"):
        site = candidate["site"]
        chosen = wanted == ["all"] or site in wanted if wanted else site not in decided
        if candidate["region"] == region and chosen and has_text(folder, candidate):
            todo.append(candidate)
    out = ROOT / "answers" / region
    out.mkdir(parents=True, exist_ok=True)
    print(
        f"{len(todo)} websites to read, about ${len(todo) * PRICE:.0f} at API prices, or part of a Claude subscription"
    )
    with ThreadPoolExecutor(THREADS) as pool:
        jobs = {pool.submit(verify, candidate, city, features, folder): candidate["site"] for candidate in todo}
        for job in as_completed(jobs):
            site = jobs[job]
            try:
                saved = job.result()
            except Exception as error:
                print(f"look: {site}: not decided, run it again: {error}", flush=True)
                continue
            (out / f"{site}.json").write_text(json.dumps(saved, ensure_ascii=False, indent=1), "utf-8")
            line = review_line(saved)
            print(f"{site}: DEXA {line['dexa']}, blood {line['blood']}", flush=True)
            if saved["pages_left_out"]:
                print(f"look: {site}: {len(saved['pages_left_out'])} pages did not fit", flush=True)
            if saved["mistakes"]:
                print(f"look: {site}: not used because of: {' / '.join(saved['mistakes'])}", flush=True)
    write_tables(crawled, cities)


if __name__ == "__main__":
    main()
