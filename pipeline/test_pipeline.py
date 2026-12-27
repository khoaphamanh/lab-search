"""Test the steps that work without a decision of the reviewer: python test_pipeline.py"""

import argparse
import io
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

import run
import verify
import verify_regex
from build_data import clean, has_quote, page_of, proof
from crawl import SERVICE_LINK, Page, group, has_word, is_useless, names_city, own_links, page_key, rank
from regex_filter import MAX_EXCERPT, excerpt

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


def test_unreadable():
    """A website with almost no text is skipped, unless a review is about it."""
    candidate = {"site": "praxis.at", "names": "Praxis Wien", "addresses": ""}
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)

        def save(file, *texts):
            pages = [{"url": "https://praxis.at/", "title": "Praxis Wien", "text": text} for text in texts]
            (folder / file).write_text(json.dumps({"pages": pages, "contact": []}), "utf-8")

        for texts, readable in (([], False), (["Menu"], False), (["x" * 300, "y" * 300], True)):
            save("praxis.at.json", *texts)
            assert verify.has_text(folder, candidate) == readable, texts
        save("praxis.at.json")
        save("_third_party.json", "Bluttest selbst bezahlt")
        assert verify.has_text(folder, candidate)


def test_excerpt():
    def short(*texts):
        return excerpt([{"url": f"https://praxis.de/{n}", "title": "", "text": text} for n, text in enumerate(texts)])

    assert short("Hautarzt\nLaser\nPrivatpreise 90 €") == ("", True)  # neither service is named
    for text in ("K\u00f6rper\u00adfett messen", "DXA-Scan", "Blutabnahme", "Blood tests", "Prise de sang"):
        assert short(text)[0], text
    first = "Team\nAnfahrt\nBluttest\nab 49 €\nParken\nKontakt"
    text, complete = short(first, "Hautarzt", "Blutabnahme\nOhne Überweisung\nBluttest")
    assert complete
    # The sentences next to a keyword, no page without one, and nothing twice: the better sentence stays
    third = "=== https://praxis.de/2\nBlutabnahme\nOhne Überweisung\nBluttest"
    assert text == f"=== https://praxis.de/0\n… Anfahrt\n… ab 49 €\n\n{third}", text
    many = "\n".join(f"Laborwert {n} {'x' * 100}\nText {n}" for n in range(500))
    text, complete = short(many, "Bluttest für Selbstzahler")
    assert not complete and "Selbstzahler" in text and len(text) < 1.5 * MAX_EXCERPT  # the best sentence is not cut off


def test_steps():
    """Only a "maybe" is read completely."""
    city, candidate = {"id": "wien", "label": {"en": "Vienna"}}, {"site": "labor.at", "names": "", "addresses": ""}
    steps = []
    for blood in ("no", "maybe"):
        skimmed = {"dexa": {"status": "no", "reason": "No scan"}, "blood": {"status": blood, "reason": "Test"}}
        whole = {"read": "pages", "cost_usd": 0.5}
        with (
            patch.object(verify, "ask", return_value=(skimmed, 0.03)),
            patch.object(verify, "verify", return_value=whole),
        ):
            saved = verify.decide(candidate, city, {}, Path(), "Bluttest", True)
        steps.append((saved["read"], saved["cost_usd"]))
        if blood == "no":
            line = verify.review_line(saved)
            assert (line["dexa"], line["blood"], line["read"]) == ("no", "no", "excerpt")
    assert steps == [("excerpt", 0.03), ("pages", 0.53)], steps


def test_limit():
    """The 5-hour limit is a pause, everything else is an error."""
    limit, other = RuntimeError("You've hit your 5-hour limit · resets 10:40am"), RuntimeError("Not logged in")
    with patch.object(verify, "ask_once", side_effect=[limit, ("answer", 0.1), other]), patch("time.sleep") as sleep:
        assert verify.ask("", "", {}) == ("answer", 0.1)
        assert sleep.call_count == 1
        try:
            verify.ask("", "", {})
        except RuntimeError as error:
            assert error is other
        else:
            raise AssertionError("no error")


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


BERLIN = {
    **{
        "id": "berlin",
        "country": "DE",
        "aliases": ["berlin"],
        "label": {"de": "Berlin", "en": "Berlin", "vi": "Berlin"},
    },
    "bounds": {"lat": [52.3, 52.7], "lng": [12.9, 13.8]},
}


def test_regex_answer():
    """The regular expressions fill in the same form as the AI, and the same check accepts it."""
    text = "Labor Süd\nBluttest ohne Überweisung ab 49 €.\nTermin online buchen.\nWerte: Ferritin, TSH"
    imprint = "Impressum\nLabor Süd\nWeg 1\n10115 Berlin\nLandesamt\nPlatz 9, 80331 München"
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        for site, contact in (("labor.de", imprint), ("magazin.de", "Platz 9, 80331 München")):
            pages = [{"url": f"https://{site}/", "title": "Start", "text": text}]
            saved = {"pages": pages, "contact": [{"url": f"https://{site}/impressum", "text": contact}]}
            (folder / f"{site}.json").write_text(json.dumps(saved), "utf-8")
        looked = [
            verify_regex.look(({"site": site, "names": "", "addresses": ""}, BERLIN, [], {}, folder))
            for site in ("labor.de", "magazin.de")
        ]
    assert not looked[1]["signals"]  # no address in this city
    rules = {name: {"start": -1, "points": {"no_referral near": 3}, "limit": 0.5} for name in ("blood", "dexa")}
    answer = verify_regex.judge(looked, rules)["labor.de"]
    assert (answer["blood"]["status"], answer["dexa"]["status"]) == ("yes", "no")
    offer = answer["offers"][0]
    assert (offer["locations"][0]["street"], offer["referral_needed"]) == ("Weg 1", "no")
    assert {"iron", "thyroid", "price_public"} <= {feature["id"] for feature in offer["features"]}
    known = {"https://labor.de/": {"text": clean(f"Start {text}")}}
    assert not list(verify.mistakes(answer, known, verify_regex.feature_ids(), "DE"))
    # Two websites with the same address: only the one with the higher chance is shown
    twin = looked[0] | {"site": "labor-sued.de", "signals": {"blood": []}}
    both = verify_regex.judge([twin, looked[0]], {**rules, "blood": rules["blood"] | {"start": 1}})
    assert (both["labor.de"]["blood"]["status"], both["labor-sued.de"]["blood"]["status"]) == ("yes", "no")


def test_regex_learns():
    rows = [(["good"], 1), (["bad"], 0), (["good", "bad"], 0), ([], 0)] * 20
    model = verify_regex.train(rows)
    assert model["points"]["good"] > 0 > model["points"]["bad"]
    assert verify_regex.chance(model, ["good"]) >= model["limit"] > verify_regex.chance(model, ["bad"])


def test_ai_is_better():
    """Opus reads what the regular expressions decided, but never the other way round."""
    saved = {"site": "labor.de", "region": "berlin", "checked_on": "2026-12-27", "answer": answer_of_the_ai()}
    by_regex = verify.review_line(saved | {"read": "regex"})
    by_ai = verify.review_line(saved)
    assert (by_regex["reviewer"], by_ai["reviewer"]) == (verify.REGEX, verify.MODEL_NAME)
    with patch.object(verify_regex, "read_table", return_value=[by_regex, by_ai | {"site": "praxis.de"}]):
        assert list(verify_regex.opus_decisions()) == [("berlin", "praxis.de")]


def test_key():
    with (
        tempfile.TemporaryDirectory() as name,
        patch.object(search, "ROOT", Path(name)),
        patch.object(search, "KEY_FILE", Path(name) / ".env"),
        patch.dict(os.environ),
        patch("sys.stdin.isatty", return_value=True),
        patch("getpass.getpass", return_value=" abc1 "),
        patch.object(search, "credits_left", return_value=None) as credits_left,
    ):
        os.environ.pop(search.KEY_NAME, None)
        assert search.saved_key() is None
        try:
            search.api_key()
        except SystemExit:
            assert not search.KEY_FILE.exists()  # a wrong key is not saved
        else:
            raise AssertionError
        credits_left.return_value = 2500
        assert search.api_key() == search.saved_key() == "abc1"
        search.save_key("abc2")
        assert search.KEY_FILE.read_text("utf-8") == f"{search.KEY_NAME}=abc2\n"  # replaced, not added
        assert search.KEY_FILE.stat().st_mode & 0o077 == 0
        search.KEY_FILE.write_text(f"OTHER=1\n{search.KEY_NAME}=abc2\n", "utf-8")
        search.delete_key()
        assert search.saved_key() is None and search.KEY_FILE.read_text("utf-8") == "OTHER=1\n"  # the rest stays
        search.KEY_FILE.write_text(f"{search.KEY_NAME}=abc2\n", "utf-8")
        search.delete_key()
        search.delete_key()  # nothing to delete is no error
        assert not search.KEY_FILE.exists()


def test_known_city():
    assert search.known_city("wien")["id"] == search.known_city("Vienna")["id"] == "wien"
    try:
        search.known_city("atlantis")
    except argparse.ArgumentTypeError as error:
        assert "run.py atlantis" in str(error)
    else:
        raise AssertionError


def test_choice():
    """--opus and --regex choose who decides, otherwise it depends on Claude Code."""

    def by_opus(claude, *options):
        parser = argparse.ArgumentParser()
        verify.add_choice(parser)
        with patch.object(verify, "has_claude", return_value=claude):
            return verify.use_opus(parser.parse_args(options))

    assert by_opus(True) and by_opus(True, "--opus")
    assert not by_opus(False) and not by_opus(True, "--regex") and not by_opus(False, "--regex")
    try:
        by_opus(False, "--opus")
    except SystemExit as error:
        assert "--regex" in str(error)
    else:
        raise AssertionError


def test_new_city():
    hit = {
        **{"lat": "50.938", "lon": "6.96", "name": "Cologne", "address": {"country_code": "de"}},
        "namedetails": {"name": "Köln", "name:en": "Cologne"},
    }
    with patch("urllib.request.urlopen") as answer:
        answer.return_value.__enter__.return_value = io.StringIO(json.dumps([hit]))
        city = run.look_up("Köln")
        assert run.look_up(" MUNICH ")["id"] == "muenchen"  # known cities need no request
        assert answer.call_count == 1
    assert (city["id"], city["country"], city["aliases"]) == ("koeln", "DE", ["köln", "koeln", "cologne"])
    with tempfile.TemporaryDirectory() as name:
        file = Path(name) / "catalog.json"
        file.write_text(run.CATALOG.read_text("utf-8"), "utf-8")
        with patch.object(run, "CATALOG", file):
            before = run.cities()
            run.add(city)
            assert run.cities() == [*before, city]


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok", name)
