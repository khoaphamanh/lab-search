"""Run the whole pipeline for one city, also for a new one: python run.py koeln [--opus | --regex]

The same as search.py, crawl.py, third_party.py, verify.py (or verify_regex.py) and build_data.py one after another.
A city that is not in data/catalog.json yet is looked up on OpenStreetMap and added. If a run was stopped, start it
again: everything that is already saved is skipped.

Needs a key from Serper and asks for it if there is none. Claude Code decides about the websites if it is installed and
logged in, otherwise the regular expressions of verify_regex.py do. "--opus" and "--regex" choose one of them.
"""

import json
import math
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

from build_data import DATA, LANGUAGES
from verify import slug

from search import KEY_FILE, KEY_NAME, MAX_CREDITS, ROOT, api_key, command_line, credits_left

CATALOG = DATA / "catalog.json"
COUNTRIES = ("de", "at", "ch")
SEARCHED, ACCEPTED = 0.13, 0.2  # degrees north and south of the centre, about 14 and 22 km
CITIES_END = '\n  ],\n  "categories"'  # where a new line is added in catalog.json
STEPS = {
    "search.py": "Find websites with Serper",
    "crawl.py": "Save the pages of the websites",
    "third_party.py": "Save booking profiles and Google reviews",
    "verify": "Decide which providers fit",
    "build_data.py": "Check the quotes and write the data of the app",
}


def cities():
    return json.loads(CATALOG.read_text("utf-8"))["cities"]


def box(lat, lng, size):
    """The same distance in all directions: a degree of longitude is shorter than one of latitude."""
    width = size / math.cos(math.radians(lat))
    return {"lat": [round(lat - size, 3), round(lat + size, 3)], "lng": [round(lng - width, 3), round(lng + width, 3)]}


def look_up(name):
    """The entry for catalog.json of a city in Germany, Austria or Switzerland, or None if there is none."""
    wanted = " ".join(name.lower().split())
    for city in cities():
        if wanted in {city["id"], *city["aliases"], *(label.lower() for label in city["label"].values())}:
            return city
    query = {"city": name, "countrycodes": ",".join(COUNTRIES), "format": "jsonv2", "limit": 1}
    query |= {"addressdetails": 1, "namedetails": 1, "featureType": "city"}
    request = urllib.request.Request(
        "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(query),
        headers={"User-Agent": "lab-search-prototype/0.1"},
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        hits = json.load(response)
    if not hits:
        return None
    hit = hits[0]
    names, lat, lng = hit["namedetails"], round(float(hit["lat"]), 3), round(float(hit["lon"]), 3)
    german = names.get("name:de") or names.get("name") or hit["name"]
    label = {language: names.get(f"name:{language}") or german for language in LANGUAGES}
    return next((city for city in cities() if city["id"] == slug(german)), None) or {
        **{"id": slug(german), "country": hit["address"]["country_code"].upper()},
        **{"aliases": list(dict.fromkeys([german.lower(), slug(german), label["en"].lower()])), "label": label},
        **{"center": [lat, lng], "zoom": 11, "bounds": box(lat, lng, ACCEPTED), "search_box": box(lat, lng, SEARCHED)},
    }


def add(city):
    """One more line in catalog.json. The rest of the file stays as it is."""
    text = CATALOG.read_text("utf-8")
    if text.count(CITIES_END) != 1:
        sys.exit("catalog.json has another format than expected: add the city by hand")
    CATALOG.write_text(text.replace(CITIES_END, f",\n    {json.dumps(city, ensure_ascii=False)}{CITIES_END}"), "utf-8")


def has_claude():
    """Is Claude Code installed and logged in?"""
    if not shutil.which("claude"):
        return False
    done = subprocess.run(["claude", "auth", "status"], capture_output=True, text=True, timeout=30, check=False)
    try:
        return bool(json.loads(done.stdout).get("loggedIn"))
    except ValueError:
        return done.returncode == 0


def commands(region, use_opus):
    """The five steps, as they can also be started one by one."""
    verify = "verify.py" if use_opus else "verify_regex.py"
    return {
        "search.py": ["search.py", region],
        "crawl.py": ["crawl.py", "pages", region],
        "third_party.py": ["third_party.py", "pages", region],
        "verify": [verify, "pages", region],
        "build_data.py": ["build_data.py", "pages"],
    }


def main():
    parser = command_line(__doc__)
    parser.add_argument("city", nargs="+", help="name of a city in Germany, Austria or Switzerland")
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--opus", action="store_true", help="Claude Opus decides, needs Claude Code")
    choice.add_argument("--regex", action="store_true", help="regular expressions decide, free but less accurate")
    arguments = parser.parse_args()
    name, claude = " ".join(arguments.city), has_claude()
    if arguments.opus and not claude:
        sys.exit("Claude Code is not installed or not logged in: start it with --regex, or run 'claude' and log in")
    use_opus = claude and not arguments.regex
    if not claude and not arguments.regex:
        print("Claude Code was not found, so the regular expressions decide. They make more mistakes, see README.md")
    city = look_up(name) or sys.exit(f"No city found in {', '.join(COUNTRIES).upper()}: {name}")
    left = credits_left(api_key())
    if left is None:
        sys.exit(f"Serper does not know the saved key. Write another one into {KEY_FILE.name}: {KEY_NAME}=...")
    if left < MAX_CREDITS and not (ROOT / "search" / city["id"]).exists():
        sys.exit(f"A new city needs about {MAX_CREDITS} Serper credits, only {left} are left")
    if city["id"] not in {known["id"] for known in cities()}:
        add(city)
        print(f"New city: {city['label']['en']} ({city['country']})")
    for number, (step, command) in enumerate(commands(city["id"], use_opus).items(), 1):
        print(f"Step {number} of {len(STEPS)}: {STEPS[step]} ({' '.join(command)})", flush=True)
        script = [sys.executable, "-u", str(ROOT / "pipeline" / command[0]), *command[1:]]
        if subprocess.run(script, cwd=ROOT, check=False).returncode:
            sys.exit(f"Step {number} failed. Start the same command again: it goes on where it stopped")
    print(f"Done: {city['label']['en']}")


if __name__ == "__main__":
    main()
