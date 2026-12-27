"""Download a few relevant pages per provider website and save their text.

Usage: python crawl.py output_folder region [site ...]
Starts with the pages from the search and the homepage, follows links and sitemap entries about the services and reads
the imprint for the address. Websites that are already saved are skipped, unless they are named at the end.
Respects robots.txt and waits between requests to the same site.
"""

import csv
import json
import re
import shutil
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from pathlib import Path
from threading import Semaphore

import certifi
import truststore

from search import command_line, host, is_third_party, known_city

# Certificates are always checked. The system store adds a certificate that a website forgot to send, as browsers do.
# The list of Mozilla (certifi) is newer than the store of an old system.
CONTEXTS = [truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT), ssl.create_default_context(cafile=certifi.where())]

DATA = Path(__file__).resolve().parent.parent / "data"
AGENT = "Mozilla/5.0 (compatible; lab-search-prototype/0.1)"
MAX_PAGES = 20
OTHER = 3.0  # rank of a page that is only perhaps useful
SIMILAR = 0.2  # each saved page moves similar pages back
WAIT_SECONDS = 0.4
GIVE_UP = 4  # errors in a row without a single page: the website does not answer
THREADS = 24  # one website per thread, so no website gets parallel requests
# Some websites show their text only after JavaScript. Chrome without a window reads them, if it is installed.
CHROME = next(
    filter(
        None,
        map(
            shutil.which, ("google-chrome", "chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
        ),
    ),
    None,
)
CHROMES = Semaphore(3)  # at the same time
FEW_LETTERS = 2000  # a page can show its menu and address at once, but its list of services only after JavaScript
# A page that only says "you are blocked"
BLOCKED = (
    "blocked by our security",
    "request has been blocked",
    "access denied",
    "you are human",
    "you are a human",
    "checking your browser",
    "just a moment...",
    "ungewöhnlichen datenverkehr",
    "sie wurden blockiert",
)
# Words in links. They only decide which pages are saved first, not what a website offers: the reviewer reads the text.
PRICE_LINK = ("preis", "price", "pricing", "kosten", "tarif", "selbstzahl", "privat", "igel", "faq")
SERVICE_LINK = (
    *("direktlabor", "dexa", "dxa", "knochendichte", "bonedensity", "osteologie", "osteoporose", "bodycomp"),
    *("koerperfett", "koerperzusammen", "koerperanalyse", "koerperkomposition"),
    *("bluttest", "blutuntersuchung", "blutabnahme", "blutentnahme", "labortest"),
)
PLACE_LINK = ("standort", "location", "filiale", "stores", "praxen")
OTHER_LINK = (
    "patient",
    "blut",
    "vorsorge",
    "check",
    "leistung",
    "termin",
    "diagnosti",
    "radiologie",
)
ARTICLE_LINK = (
    "blog",
    "magazin",
    "ratgeber",
    "lexikon",
    "glossar",
    "artikel",
    "wissen",
    "presse",
    "event",
    "fachinformation",
)
LANGUAGE = re.compile(r"^/(de|en|fr|it|es|pt|nl|tr|ru|uk|pl|cs|sk|hu|hr|sl|bg|ro|ar|vi|zh)(-[a-z]{2})?(?=/|$)")
IMPRINT_LINK = ("impressum", "imprint")
CONTACT_LINK = (*IMPRINT_LINK, "kontakt", "contact", "standort")
USELESS_LINK = ("impressum", "datenschutz", "karriere", "stellen", "news", "login", "mailto:", "tel:")
FILES = (".pdf", ".jpg", ".jpeg", ".png", ".zip", ".doc", ".docx", ".xls", ".xlsx", ".ics")
MENUS = ("nav", "footer")


def has_word(link, words):
    """Is one of these words in the link? "Körper-Fett" counts as koerperfett."""
    link = urllib.parse.unquote(link).lower().replace("ö", "oe").replace("-", "")
    return any(word in link for word in words)


def names_city(link, names):
    """Whole words: "bern" is in /standorte/bern, but not in /kostenuebernahme."""
    link = urllib.parse.unquote(link).lower()
    return any(re.search(rf"(?<![^\W_]){re.escape(name)}(?![^\W_])", link) for name in names)


def without_language(url):
    """The path without /de or /en-us."""
    return LANGUAGE.sub("", urllib.parse.urlparse(url).path.lower()).rstrip("/")


def page_key(url):
    """The same for /de/preise and /en/preise, but not for ?id=1 and ?id=2."""
    parts = urllib.parse.urlparse(url)
    return parts.netloc.removeprefix("www."), without_language(url), parts.query


def group(url):
    """Similar pages: all pages about places, or all pages of a folder. A page directly below the homepage has none."""
    path = without_language(url)
    return "places" if has_word(path, PLACE_LINK) else path.rpartition("/")[0]


def rank(link, label, city, other_cities):
    """When to read a page: a small number comes first, None means never. Only the words in the link are known."""
    path = urllib.parse.urlparse(link).path
    words = f"{path} {label}"
    here = names_city(words, city["aliases"])
    if has_word(words, PRICE_LINK):
        number = 1.3 if here else 1.8
    elif has_word(words, SERVICE_LINK):
        number = 1.5 if here else 2.0
    elif has_word(words, PLACE_LINK):  # the place in this city, the list of all places, each other place
        is_list = has_word(without_language(link).rpartition("/")[2], PLACE_LINK)
        number = 1.7 if here else 2.2 if is_list else 3.5
    elif has_word(words, OTHER_LINK):
        number = OTHER
    else:
        return None
    if not here and names_city(words, other_cities):
        number += 1
    if has_word(path, ARTICLE_LINK):
        number += 1
    language = LANGUAGE.match(path.lower())
    if language and language[1] != "de":
        number += 1
    if language and language[2] and language[2] != "-" + city["country"].lower():  # /de-ch for a city in Germany
        number += 0.5
    return number


def is_useless(url):
    return url.lower().endswith(FILES) or has_word(url, USELESS_LINK)


def ascii_url(url):
    """Links such as /für-patienten: urllib needs %C3%BC instead of ü."""
    return urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")


def open_url(url, timeout):
    request = urllib.request.Request(ascii_url(url), headers={"User-Agent": AGENT, "Accept-Language": "de"})
    try:
        return urllib.request.urlopen(request, timeout=timeout, context=CONTEXTS[0])
    except urllib.error.URLError as error:
        if not isinstance(error.reason, ssl.SSLError):
            raise
        return urllib.request.urlopen(request, timeout=timeout, context=CONTEXTS[1])


def fetch(url, timeout=15):
    with open_url(url, timeout) as response:
        if "html" not in response.headers.get("Content-Type", ""):
            return "", url
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read(3_000_000).decode(charset, "replace"), response.geturl()


def render(url):
    """The page after JavaScript, or "" without Chrome. It keeps the name of the crawler."""
    if not CHROME:
        return ""
    with CHROMES, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        options = ["--headless=new", "--disable-gpu", "--no-first-run", "--virtual-time-budget=8000", "--dump-dom"]
        command = [CHROME, *options, f"--user-data-dir={profile}", f"--user-agent={AGENT}", ascii_url(url)]
        try:
            return subprocess.run(command, capture_output=True, text=True, timeout=40, check=False).stdout
        except subprocess.TimeoutExpired:
            return ""


class Page(HTMLParser):
    """Title, visible text and links of a page. Text inside the tags in `drop` is left out."""

    NEW_LINE = frozenset(
        [
            *("br", "p", "li", "ul", "ol", "div", "section", "article", "td", "th", "tr", "dt", "dd", "option"),
            *("h1", "h2", "h3", "h4", "h5", "h6"),
        ]
    )

    def __init__(self, page, drop=MENUS):
        super().__init__(convert_charrefs=True)
        self.drop, self.inside = {*drop, "script", "style", "noscript", "svg", "template"}, []
        self.title, self.in_title = "", False
        self.links, self.in_link = [], False
        self.parts = []
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self.links.append([href.strip(), ""])
            self.in_link = True
        elif tag == "title" and not self.title and not self.inside:  # an icon can have a title too
            self.in_title = True
        elif tag in self.drop:
            self.inside.append(tag)
        elif tag in self.NEW_LINE:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_link = False
        elif tag == "title":
            self.in_title = False
        elif tag in self.inside:
            while self.inside.pop() != tag:  # also leaves tags that the page forgot to close
                pass
        elif tag in self.NEW_LINE:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.in_link:
            self.links[-1][1] += data
        if self.in_title:
            self.title += data
        elif not self.inside:
            self.parts.append(data)

    def text(self):
        """One line per paragraph, without empty lines."""
        lines = (" ".join(line.split()) for line in "".join(self.parts).split("\n"))
        return "\n".join(line for line in lines if line)


def read(url, drop=MENUS):
    """(page, final url, text), with Chrome if there is almost no text."""
    try:
        source, final_url = fetch(url)
    except TimeoutError:
        source, final_url = fetch(url, timeout=30)  # slow website: one more try
    page = Page(source, drop)
    if source and len(page.text()) < FEW_LETTERS:
        page = Page(render(final_url) or source, drop)
    text = page.text()
    if len(text) < 2000 and any(words in f"{page.title} {text}".lower() for words in BLOCKED):
        raise PermissionError("page says that the crawler is blocked")
    return page, final_url, text


def own_links(page, base):
    """(url, link text) of all links to the same website."""
    host = urllib.parse.urlparse(base).netloc.removeprefix("www.")
    for href, label in page.links:
        url = urllib.parse.urldefrag(urllib.parse.urljoin(base, href)).url
        if url.startswith("http") and urllib.parse.urlparse(url).netloc.removeprefix("www.") == host:
            yield url, label


def sitemap(root, robots):
    """All pages from the sitemap: finds what the menu does not show."""
    queue, found = (robots.site_maps() or [])[:2] or [root + "/sitemap.xml"], []
    for _ in range(5):
        if not queue:
            break
        try:
            with open_url(queue.pop(0), 8) as response:
                tree = xml.etree.ElementTree.fromstring(response.read(3_000_000))
        except Exception:
            continue
        urls = [entry.text.strip() for entry in tree.iter() if entry.tag.endswith("}loc") and entry.text]
        queue += [url for url in urls if ".xml" in url and not has_word(url, ("image", "video", "author", "tag"))]
        found += [url for url in urls if ".xml" not in url and not is_useless(url)]
    return found


def crawl(site, start_urls, city, other_cities):
    """A chain has pages for many cities, those of this city come first."""
    robots = {}

    def allowed(url):
        root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
        if root not in robots:
            parser = urllib.robotparser.RobotFileParser()
            try:
                with open_url(root + "/robots.txt", 8) as response:
                    parser.parse(response.read(200_000).decode("utf-8", "replace").splitlines())
            except Exception:
                parser.parse([])  # no robots.txt: everything is allowed
            robots[root] = parser
        return robots[root].can_fetch(AGENT, url)

    # {url: rank}: pages from the search, homepage, then links by their rank
    queue: dict[str, float] = dict.fromkeys([url for url in dict.fromkeys(start_urls) if not is_useless(url)][:4], 0.0)
    queue.setdefault("{0.scheme}://{0.netloc}/".format(urllib.parse.urlparse(start_urls[0])), 1.0)
    read_pages = set()
    similar = Counter()  # many similar pages, such as one per laboratory value, must not take all places

    def add(link, label="", limit=9.0):
        number = rank(link, label, city, other_cities)
        if number is not None and number < limit and link.rstrip("/") not in seen and not is_useless(link):
            queue[link] = min(number, queue.get(link, number))

    seen, pages, contact, errors, used_sitemap = set(), [], [], [], False
    contact_links = {}
    while queue and len(pages) < MAX_PAGES and len(seen) < 2 * MAX_PAGES:
        if not pages and len(errors) >= GIVE_UP:
            break
        url = min(queue, key=lambda link: queue[link] + SIMILAR * similar[group(link)])
        del queue[url]
        if url.rstrip("/") in seen or page_key(url) in read_pages:
            continue
        seen.add(url.rstrip("/"))
        if not allowed(url):
            errors.append(f"{url}: blocked by robots.txt")
            continue
        try:
            page, final_url, text = read(url)
        except Exception as error:
            errors.append(f"{url}: {error}")
            continue
        seen.add(final_url.rstrip("/"))
        if is_third_party(host(final_url)):
            errors.append(f"{url}: leads to {host(final_url)}")
            continue
        if len(text) > 100 and text not in [p["text"] for p in pages]:
            pages.append({"url": final_url, "title": page.title.strip(), "text": text})
            read_pages.add(page_key(final_url))
            if group(final_url):
                similar[group(final_url)] += 1
        for link, label in own_links(page, final_url):
            words = urllib.parse.urlparse(link).path + " " + label
            if has_word(words, CONTACT_LINK) and not link.lower().endswith(FILES):
                contact_links.setdefault(link, not has_word(words, IMPRINT_LINK))
            add(link, label)
        if not used_sitemap:
            used_sitemap = True
            root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final_url))
            allowed(final_url)
            for link in sitemap(root, robots[root]):
                add(link, limit=OTHER)  # the menu shows better which other pages are important
        time.sleep(WAIT_SECONDS)
    # Address and phone: no services are read from these pages
    for link in sorted(contact_links, key=lambda link: contact_links[link])[:3]:
        if allowed(link):
            try:
                _, final_url, text = read(link, drop=["nav"])
                contact.append({"url": final_url, "text": text})
            except Exception as error:
                errors.append(f"{link}: {error}")
            time.sleep(WAIT_SECONDS)
    return {"site": site, "pages": pages, "contact": contact, "errors": errors}


def main():
    parser = command_line(__doc__)
    parser.add_argument("folder", type=Path, help="where the texts of the websites are saved: pages")
    parser.add_argument("city", type=known_city, help="a city in data/catalog.json, for example wien")
    parser.add_argument("site", nargs="*", help="download only these websites, also if they are already saved")
    arguments = parser.parse_args()
    city, again = arguments.city, arguments.site
    region = city["id"]
    out = arguments.folder / region
    out.mkdir(parents=True, exist_ok=True)
    cities = json.loads((DATA / "catalog.json").read_text("utf-8"))["cities"]
    other_cities = [name for other in cities if other["id"] != region for name in other["aliases"]]
    with (DATA / "candidates.csv").open(encoding="utf-8") as file:
        sites = {row["site"]: row["urls"].split(" | ") for row in csv.DictReader(file) if row["region"] == region}
    todo = [site for site in sites if (site in again if again else not (out / f"{site}.json").exists())]
    with ThreadPoolExecutor(THREADS) as pool:
        for job in as_completed([pool.submit(crawl, site, sites[site], city, other_cities) for site in todo]):
            result = job.result()
            text = json.dumps(result, ensure_ascii=False, indent=1)
            (out / f"{result['site']}.json").write_text(text, "utf-8")
            print(result["site"], len(result["pages"]), "pages", *result["errors"][:1], flush=True)


if __name__ == "__main__":
    main()
