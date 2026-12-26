"""Test the steps that work without a decision of the reviewer: python test_pipeline.py"""

import json
import tempfile
from pathlib import Path

import unreadable
import verify
from build_data import clean, has_quote, page_of, proof
from crawl import SERVICE_LINK, Page, group, has_word, is_useless, names_city, own_links, page_key, rank

import search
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


def test_reading_order():
    wien = {"aliases": ["wien"], "country": "AT"}
    links = [
        "/preise",
        "/leistungen/dexa",
        "/standorte",
        "/patienten",
        "/standorte/hamburg",
        "/en/standorte/bern",
    ]
    ranks = [rank("https://praxis.de" + link, "", wien, ["bern"]) for link in links]
    assert None not in ranks and ranks == sorted(ranks), ranks
    assert rank("https://praxis.de/team", "", wien, []) is None
    assert rank("https://praxis.de/standorte/wien", "", wien, []) < rank("https://praxis.de/standorte", "", wien, [])
    at, de = (rank(f"https://praxis.de/{country}/preise", "", wien, []) for country in ("de-at", "de-de"))
    assert at < de  # the page for the country of the city
    assert names_city("/standorte/z%C3%BCrich-city", ["zürich"])
    assert not names_city("/kostenuebernahme", ["bern"])
    assert page_key("https://praxis.de/de-at/preise/") == page_key("https://www.praxis.de/en/preise")
    assert page_key("https://praxis.de/index.php?id=1") != page_key("https://praxis.de/index.php?id=2")
    assert group("https://praxis.de/preise") == ""
    assert group("https://praxis.de/labor/werte/eisen") == "/labor/werte"
    assert group("https://praxis.de/standorte/wien") == "places"


def test_branches():
    berlin = {"id": "berlin", "country": "DE", "aliases": ["berlin"], "label": {"de": "Berlin"}}
    texts = {"labor.de": "Praxis, 10115 Berlin", "other.de": "Berlin, 80331 München", "known.de": "10115 Berlin"}
    imprint = {"url": "https://insured.de/impressum", "text": "Versicherung, 10115 Berlin"}
    root = search.ROOT
    with tempfile.TemporaryDirectory() as folder:
        search.ROOT = Path(folder)
        (search.ROOT / "pages/muenchen").mkdir(parents=True)
        for site, text in texts.items():
            pages = [{"url": f"https://{site}/{path}", "text": text} for path in ("preise", "berlin")]
            file = search.ROOT / f"pages/muenchen/{site}.json"
            file.write_text(json.dumps({"pages": pages, "contact": []}), "utf-8")
        file = search.ROOT / "pages/muenchen/insured.de.json"
        file.write_text(json.dumps({"pages": [imprint], "contact": []}), "utf-8")
        found = search.branches(berlin, {"known.de"})
    search.ROOT = root
    assert found == {"labor.de": ["https://labor.de/berlin", "https://labor.de/preise"]}, found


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


def answer_of_the_ai():
    """A correct answer about a blood lab with one address."""
    empty = {"de": "", "en": "", "vi": ""}
    offer = {
        **{
            "category": "blood",
            "quote": "Bluttest ohne Überweisung",
            "url": "https://labor.de/",
            "words": ["Bluttest"],
        },
        **{"self_pay": "yes", "referral_needed": "no", "referral_quote": "ohne Überweisung"},
        **{"medical_reason": "", "medical_reason_quote": "", "price_from": 49, "status_reason": empty, "hint": empty},
        "price_text": {"de": "Ab 49 €", "en": "From €49", "vi": "Từ 49 €"},
        "locations": [{"name": "Labor Süd", "street": "Weg 1", "postcode": "10115", "city": "Berlin", "phone": ""}],
        "features": [{"id": "iron", "quote": "Ferritin", "url": "https://labor.de/", "words": ["Ferritin"]}],
    }
    no, yes = {"status": "no", "reason": "No scan"}, {"status": "yes", "reason": "Test for self-payers"}
    return {"provider": "Labor", "dexa": no, "blood": yes, "offers": [offer]}


def test_mistakes_of_the_ai():
    pages = {"https://labor.de/": {"text": clean("Bluttest ohne Überweisung. Werte: Ferritin")}}
    features = {"dexa": {"segmental": ""}, "blood": {"iron": ""}}

    def found(change):
        answer = answer_of_the_ai()
        change(answer, answer["offers"][0])
        return len(list(verify.mistakes(answer, pages, features, "DE")))

    assert found(lambda answer, offer: None) == 0
    assert found(lambda answer, offer: offer["features"][0].update(quote="Ferritin und Eisen")) == 1  # invented
    assert found(lambda answer, offer: offer.update(url="https://labor.de/preise")) == 1  # a page that is not saved
    assert found(lambda answer, offer: offer.update(self_pay="unclear")) == 1
    assert found(lambda answer, offer: offer.update(referral_quote="")) == 1
    assert found(lambda answer, offer: offer["locations"][0].update(postcode="1011")) == 1
    assert found(lambda answer, offer: answer["blood"].update(status="unconfirmed")) == 1  # the reason is missing
    assert found(lambda answer, offer: answer.update(offers=[])) == 1


def test_provider_lines():
    city, used = {"id": "berlin", "country": "DE"}, set()
    saved = {"site": "labor.de", "region": "berlin", "checked_on": "2026-12-26", "answer": answer_of_the_ai()}
    line = verify.review_line(saved)
    assert (line["dexa"], line["blood"], line["reason"]) == ("no", "yes", "No scan; Test for self-payers")
    lines = verify.provider_lines(saved, city, "https://www.labor.de/", used)
    provider = lines["providers_base"][0]
    assert (provider["id"], provider["status"], provider["price_from"]) == ("labor-sued", "confirmed", "49"), provider
    assert [(row["feature"], row["locations"]) for row in lines["features"]] == [("iron", "labor-sued")]
    assert lines["translations"] == [{"de": "Ab 49 €", "en": "From €49", "vi": "Từ 49 €"}]
    # The same name in another city gets another id
    again = verify.provider_lines(saved, city, "https://www.labor.de/", used)
    assert again["features"][0]["locations"] == again["providers_base"][0]["id"] == "labor-sued-10115"


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
