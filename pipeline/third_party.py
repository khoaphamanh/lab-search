"""Read what others say about places whose own website proves nothing: profiles on booking portals and Google reviews.

Usage: python third_party.py pages wien
Needs the saved answers of search.py. The profiles are free, the reviews cost one Serper credit per place. Writes
pages/<region>/_third_party.json with one entry per profile and per review, in the same format as a website.
The reviewer uses a profile if it names the exact service, and a review if the customer describes exactly that.
"""

import csv
import json
import time
import urllib.parse
import urllib.robotparser
from pathlib import Path

from crawl import AGENT, Page, fetch, open_url

from search import ROOT, ask, command_line, host, is_third_party, known_city, search_box

PORTALS = ("doctolib.de", "jameda.de", "onedoc.ch", "docfinder.at")
WAIT_SECONDS = 1.2  # all profiles are on the same few websites


class Data(Page):
    """Doctolib keeps the text of a profile not in the visible page, but as JSON for search engines."""

    def __init__(self, page):
        self.json, self.in_json = [], False
        super().__init__(page)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        self.in_json = tag == "script" and dict(attrs).get("type") == "application/ld+json"

    def handle_data(self, data):
        super().handle_data(data)
        if self.in_json:
            self.json.append(data)


def texts(value):
    """All texts in a JSON value."""
    if isinstance(value, str):
        yield " ".join(value.split())
    elif isinstance(value, dict | list):
        for item in value.values() if isinstance(value, dict) else value:
            yield from texts(item)


def read_profile(url):
    page = Data(fetch(url)[0])
    found = [page.text()]
    for data in page.json:
        try:
            found += [text for text in texts(json.loads(data)) if " " in text]
        except ValueError:
            continue
    return {"url": url, "title": page.title.strip(), "text": "\n".join(dict.fromkeys(found)).strip()}


def answers(folder, kind, key):
    for file in sorted(folder.glob(f"{kind}_*.json")):
        yield from json.loads(file.read_text("utf-8")).get(key, [])


def profiles(folder, saved):
    """Profiles from the search and from Google Maps. Search pages of the portals are forbidden in robots.txt."""
    urls = [hit["link"] for hit in answers(folder, "search", "organic")]
    for place in answers(folder, "maps", "places"):
        urls += [place.get("website") or "", *(place.get("bookingLinks") or [])]
    clean = [url.partition("?")[0].partition("/booking")[0] for url in urls if host(url) in PORTALS]
    robots = {}
    for url in dict.fromkeys(clean):
        if url in saved:
            continue
        root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
        if root not in robots:
            robots[root] = urllib.robotparser.RobotFileParser()
            with open_url(root + "/robots.txt", 8) as response:
                robots[root].parse(response.read().decode("utf-8", "replace").splitlines())
        if robots[root].can_fetch(AGENT, url):
            try:
                yield read_profile(url)
            except Exception as error:
                print(f"{url}: {error}")
            time.sleep(WAIT_SECONDS)


def reviews(folder, city, open_sites):
    """Google reviews of places without an own website, and of providers that are not confirmed yet."""
    box = search_box(city)
    places = {}
    for place in answers(folder, "maps", "places"):
        site = host(place.get("website"))
        inside = all(
            low <= place[key] <= high for key, (low, high) in zip(("latitude", "longitude"), box.values(), strict=True)
        )
        if inside and place.get("ratingCount") and (not site or is_third_party(site) or site in open_sites):
            places[place["cid"]] = place["title"]
    saved = folder / "reviews"
    saved.mkdir(exist_ok=True)
    for cid, name in places.items():
        for review in ask("reviews", {"cid": cid}, saved).get("reviews", []):
            if review.get("snippet"):  # some customers give only stars. Names stay in search/.
                yield {
                    "url": review["link"],
                    "title": name,
                    "text": " ".join(review["snippet"].split()),
                    "date": review["isoDate"][:10],
                }


def main():
    parser = command_line(__doc__)
    parser.add_argument("folder", type=Path, help="where the texts of the websites are saved: pages")
    parser.add_argument("city", type=known_city, help="a city in data/catalog.json, for example wien")
    arguments = parser.parse_args()
    city, region = arguments.city, arguments.city["id"]
    out = arguments.folder / region / "_third_party.json"
    with (ROOT / "data/providers_base.csv").open(encoding="utf-8") as file:
        open_sites = {row["site"] for row in csv.DictReader(file) if row["status"] == "unconfirmed"}
    folder = ROOT / "search" / region
    pages = {page["url"]: page for page in json.loads(out.read_text("utf-8"))["pages"]} if out.exists() else {}
    for page in [*profiles(folder, set(pages)), *reviews(folder, city, open_sites)]:
        pages[page["url"]] = page
    text = json.dumps({"site": "_third_party", "pages": list(pages.values())}, ensure_ascii=False, indent=1)
    out.write_text(text, "utf-8")
    print(len(pages), "profiles and reviews of", region)


if __name__ == "__main__":
    main()
