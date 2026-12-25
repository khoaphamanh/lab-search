"""Download a few relevant pages per provider website and save their text.

Usage: python crawl.py output_folder region [site ...]
Starts with the pages from the search and the homepage, follows links and sitemap entries about the services and reads
the imprint for the address. Websites that are already saved are skipped, unless they are named at the end.
Respects robots.txt and waits between requests to the same site.
"""

import csv
import html
import json
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Semaphore

import certifi
import truststore

# Certificates are always checked. The system store adds a certificate that a website forgot to send, as browsers do.
# The list of Mozilla (certifi) is newer than the store of an old system.
CONTEXTS = [truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT), ssl.create_default_context(cafile=certifi.where())]

DATA = Path(__file__).resolve().parent.parent / "data"
AGENT = "Mozilla/5.0 (compatible; lab-search-prototype/0.1)"
MAX_PAGES = 16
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
FEW_LETTERS = 400  # menus alone can have some hundred letters
# A page that only says "you are blocked"
BLOCKED = re.compile(
    r"blocked by our security|request has been blocked|access denied|verify(ing)? (that )?you are (a )?human"
    r"|checking your browser|just a moment\.\.\.|ungewöhnlichen datenverkehr|sie wurden blockiert",
    re.I,
)
# Links worth following: pages about prices, self-payers, patients, blood tests and DEXA
GOOD_LINK = re.compile(
    r"selbstzahl|preis|kosten|patient|blut|igel|vorsorge|check|labortest|leistung|direktlabor|termin|faq"
    r"|dexa|dxa|knochendichte|koerperfett|körperfett|koerperzusammen|körperzusammen|body-?comp",
    re.I,
)
# Read these first
BEST_LINK = re.compile(
    r"selbstzahl|preis|igel|direktlabor|dexa|dxa|knochendichte|k(ö|oe)rper-?(fett|zusammen|analyse|komposition)"
    r"|body-?comp|blut-?(test|untersuchung|abnahme|entnahme)",
    re.I,
)
CONTACT_LINK = re.compile(r"impressum|imprint|kontakt|contact|standort", re.I)
BAD_LINK = re.compile(
    r"\.(pdf|jpe?g|png|zip|docx?|xlsx?|ics)$|impressum|datenschutz|karriere|stellen|news|login|mailto:|tel:", re.I
)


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


def to_text(page, drop="script|style|noscript|svg|nav|footer|head"):
    """Visible text without scripts, menus and footers (menus caused wrong features)."""
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    page = re.sub(r"(?s)<!--.*?-->", " ", page)
    page = re.sub(rf"(?is)<({drop})\b.*?</\1>", " ", page)
    page = re.sub(r"(?i)<(br|/p|/li|/h\d|/div|/td|/th|/tr|/dt|/dd|/option)[^>]*>", "\n", page)
    text = html.unescape(re.sub(r"<[^>]+>", " ", page))
    text = re.sub(r"[ \t\xa0]+", " ", text)
    text = re.sub(r"\s*\n\s*", "\n", text).strip()
    return html.unescape(title[1]).strip() if title else "", text


def read(url, drop="script|style|noscript|svg|nav|footer|head"):
    """(html, final url, title, text) of one page, with Chrome if there is almost no text."""
    try:
        page, final_url = fetch(url)
    except TimeoutError:
        page, final_url = fetch(url, timeout=30)  # slow website: one more try
    title, text = to_text(page, drop)
    if page and len(text) < FEW_LETTERS:
        page = render(final_url) or page
        title, text = to_text(page, drop)
    if len(text) < 2000 and BLOCKED.search(title + " " + text):
        raise PermissionError("page says that the crawler is blocked")
    return page, final_url, title, text


def links(page, base):
    """(url, link text) of all links to the same website."""
    host = urllib.parse.urlparse(base).netloc.removeprefix("www.")
    for href, label in re.findall(r'(?is)<a\b[^>]*href="([^"#]+)[^"]*"[^>]*>(.*?)</a>', page):
        url = urllib.parse.urljoin(base, html.unescape(href.strip()))
        if url.startswith("http") and urllib.parse.urlparse(url).netloc.removeprefix("www.") == host:
            yield url, re.sub(r"<[^>]+>", " ", label)


def sitemap(root, robots_text):
    """Pages about the services from the sitemap: finds what the menu does not show."""
    queue, found = re.findall(r"(?im)^sitemap:\s*(\S+)", robots_text)[:2] or [root + "/sitemap.xml"], []
    for _ in range(5):
        if not queue:
            break
        try:
            with open_url(queue.pop(0), 8) as response:
                urls = re.findall(
                    r"<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)", response.read(3_000_000).decode("utf-8", "replace")
                )
        except Exception:
            continue
        queue += [url for url in urls if ".xml" in url and not re.search(r"image|video|author|tag", url)]
        found += [url for url in urls if ".xml" not in url and BEST_LINK.search(urllib.parse.urlparse(url).path)]
    return [html.unescape(url) for url in found if not BAD_LINK.search(url)][:MAX_PAGES]


def crawl(site, start_urls, aliases):
    """`aliases` are the names of the city: a chain has pages for many cities, those of this city come first."""
    robots, robots_text = {}, {}

    def allowed(url):
        root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
        if root not in robots:
            parser, robots_text[root] = urllib.robotparser.RobotFileParser(), ""
            try:
                with open_url(root + "/robots.txt", 8) as response:
                    robots_text[root] = response.read(200_000).decode("utf-8", "replace")
            except Exception as error:
                robots_text[root] = f"# not available: {error}"
            parser.parse(robots_text[root].splitlines())
            robots[root] = parser
        return robots[root].can_fetch(AGENT, url)

    # (order, url): pages from the search, homepage, best links, other links
    queue: list[tuple[float, str]] = [(0.0, url) for url in dict.fromkeys(start_urls) if not BAD_LINK.search(url)][:4]
    queue.append((1, "{0.scheme}://{0.netloc}/".format(urllib.parse.urlparse(start_urls[0]))))
    seen, pages, contact, errors, used_sitemap = set(), [], [], [], False
    contact_links = {}
    while queue and len(pages) < MAX_PAGES and len(seen) < 2 * MAX_PAGES:
        if not pages and len(errors) >= GIVE_UP:
            break
        queue.sort(key=lambda item: item[0])
        _, url = queue.pop(0)
        if url.rstrip("/") in seen:
            continue
        seen.add(url.rstrip("/"))
        if not allowed(url):
            errors.append(f"{url}: blocked by robots.txt")
            continue
        try:
            page, final_url, title, text = read(url)
        except Exception as error:
            errors.append(f"{url}: {error}")
            continue
        seen.add(final_url.rstrip("/"))
        if len(text) > 100 and text not in [p["text"] for p in pages]:
            pages.append({"url": final_url, "title": title, "text": text})
        for link, label in links(page, final_url):
            words = urllib.parse.urlparse(link).path + " " + label
            if CONTACT_LINK.search(words) and not re.search(r"\.(pdf|jpe?g|png)$", link, re.I):
                contact_links.setdefault(link, not re.search("impressum|imprint", words, re.I))
            if link.rstrip("/") not in seen and not BAD_LINK.search(link):
                here = any(name in words.lower() for name in aliases)
                if BEST_LINK.search(words):
                    queue.append((1.5 if here else 2, link))
                elif here and CONTACT_LINK.search(words):
                    queue.append((2, link))
                elif GOOD_LINK.search(words):
                    queue.append((3, link))
        if not used_sitemap:
            used_sitemap = True
            root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(final_url))
            allowed(final_url)
            queue += [(2, link) for link in sitemap(root, robots_text[root]) if link.rstrip("/") not in seen]
        time.sleep(WAIT_SECONDS)
    # Address and phone: the rules do not read these pages
    for link in sorted(contact_links, key=lambda link: contact_links[link])[:3]:
        if allowed(link):
            try:
                _, final_url, _, text = read(link, "script|style|noscript|svg|nav|head")
                contact.append({"url": final_url, "text": text})
            except Exception as error:
                errors.append(f"{link}: {error}")
            time.sleep(WAIT_SECONDS)
    return {"site": site, "pages": pages, "contact": contact, "errors": errors}


def main():
    region, again = sys.argv[2], sys.argv[3:]
    out = Path(sys.argv[1]) / region
    out.mkdir(parents=True, exist_ok=True)
    cities = json.loads((DATA / "catalog.json").read_text("utf-8"))["cities"]
    aliases = next(city["aliases"] for city in cities if city["id"] == region)
    with (DATA / "candidates.csv").open(encoding="utf-8") as file:
        sites = {row["site"]: row["urls"].split(" | ") for row in csv.DictReader(file) if row["region"] == region}
    todo = [site for site in sites if (site in again if again else not (out / f"{site}.json").exists())]
    with ThreadPoolExecutor(THREADS) as pool:
        for job in as_completed([pool.submit(crawl, site, sites[site], aliases) for site in todo]):
            result = job.result()
            text = json.dumps(result, ensure_ascii=False, indent=1)
            (out / f"{result['site']}.json").write_text(text, "utf-8")
            print(result["site"], len(result["pages"]), "pages", *result["errors"][:1], flush=True)


if __name__ == "__main__":
    main()
