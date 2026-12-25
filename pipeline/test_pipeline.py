"""Test the steps that work without a decision of the reviewer: python test_pipeline.py"""

import json
import tempfile
from pathlib import Path

import unreadable
from build_data import clean, has_quote, page_of, proof
from crawl import SERVICE_LINK, Page, has_word, is_useless, own_links

from search import is_third_party

HTML = """<title>Praxis</title><nav>Menü</nav><h1>DEXA&nbsp;Scan</h1>
<p>Fett <b>und</b> Muskeln</p><script>alert("x")</script><a href="/preise#top">Preise</a>
<a href="https://www.instagram.com/praxis">Instagram</a>"""


def test_page():
    page = Page(HTML)
    assert page.title == "Praxis"
    assert page.text() == "DEXA Scan\nFett und Muskeln\nPreise\nInstagram", page.text()
    assert list(own_links(page, "https://www.praxis.de/")) == [("https://www.praxis.de/preise", "Preise")]


def test_links():
    assert has_word("/leistungen/K%C3%B6rper-Fett-Messung", SERVICE_LINK)
    assert not has_word("/team", SERVICE_LINK)
    assert is_useless("https://praxis.de/preise.pdf")
    assert is_useless("https://praxis.de/datenschutz")


def test_third_parties():
    assert is_third_party("doctolib.de")
    assert is_third_party("www.doctolib.de")
    assert not is_third_party("kv-doctolib.de")


def test_quotes():
    page = {"text": clean("Wir messen mit DEXA. Der Preis: 90 €. Körper\u00adfett und Muskeln.")}
    assert has_quote(page, "Wir messen mit DEXA. … Körperfett und Muskeln.")
    assert not has_quote(page, "Wir messen mit DXA.")  # one letter is missing
    assert not has_quote(None, "Wir messen mit DEXA.")
    assert page_of("Preis: 90 €", {"a": {"text": ""}, "b": page}) == "b"


def test_sources():
    review = "https://www.google.com/maps/reviews/1"
    pages = {review: {"text": "", "date": "2026-05-05"}}
    assert proof("x", review, "", pages)["source"] == "review"
    assert proof("x", review, "", pages)["date"] == "2026-05-05"
    assert proof("x", "https://www.jameda.de/praxis", "", {})["source"] == "profile"
    assert proof("x", "https://www.praxis.de/", "a | b", {}) == {
        **{"quote": "x", "url": "https://www.praxis.de/"},
        **{"words": ["a", "b"], "source": "website"},
    }


def test_copied_by_hand():
    """Texts go to the website in every city, posts on Instagram to the other sources of one city."""
    with tempfile.TemporaryDirectory() as folder:
        pages, unreadable.MANUAL = Path(folder) / "pages", Path(folder) / "manual.txt"
        for region in ("wien", "bern"):
            (pages / region).mkdir(parents=True)
            (pages / region / "praxis.at.json").write_text('{"pages": []}', "utf-8")
        post = "https://instagram.com/p/1"
        unreadable.MANUAL.write_text(
            f"# Name\nURL: https://praxis.at/a\nBluttest\nURL: https://praxis.at/b\nURL: {post} wien 2026-05-31\nDEXA\n"
        )
        unreadable.import_texts(pages)
        unreadable.import_texts(pages)  # a second run replaces the text
        for region in ("wien", "bern"):
            saved = json.loads((pages / region / "praxis.at.json").read_text("utf-8"))["pages"]
            assert [(page["url"], page["text"]) for page in saved] == [("https://praxis.at/a", "Bluttest")]
        saved = json.loads((pages / "wien/_third_party.json").read_text("utf-8"))["pages"]
        assert [(page["url"], page["text"], page["date"]) for page in saved] == [(post, "DEXA", "2026-05-31")]
        assert not (pages / "bern/_third_party.json").exists()


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
