# Lab Search DACH (prototype)

A map of practices and labs that offer a **DEXA body composition scan** or a **blood test for self-payers**. Regions: Berlin, Munich and Hanover, Vienna and Salzburg, Zurich and Bern.

![The app with the filters and the list on the left and the map of Berlin on the right](docs/screenshots/overview.jpg)

Blue markers (D) are DEXA providers, red markers (B) are blood labs. A number stands for several addresses close together. More pictures: [Features](#features).

## Start

You need [uv](https://docs.astral.sh/uv/). It sets up Python and the `.venv` environment on the first start.

```bash
uv run app.py
```

The browser opens http://127.0.0.1:8000 by itself. If the port is taken: `PORT=8001 uv run app.py`.

Without uv, with Python 3.11 or newer: `pip install flask`, then `python app.py`.

Or with Docker, then open http://127.0.0.1:8000 yourself:

```bash
docker build -t lab-search .
docker run --rm -p 8000:8000 lab-search
```

All data is in `data/`, no API key is needed. The map tiles come from OpenStreetMap, so the app needs internet access.

## Decisions

- **Only the provider's own website counts.** "Confirmed" means that the offer is written there, saved with quote and link. Other websites are at most a tip for the search.
- **DEXA does not always mean body composition.** Many practices only measure bone density. A DEXA provider is confirmed only if its website names DEXA together with body fat, muscle or body composition. The app shows that sentence, and the build script reports a quote in which one of the two is missing.
- **Unknown stays unknown.** If a website says nothing about a referral or a price, the app says exactly that.
- **Regex sorts, a reviewer decides.** Regex rules are free, repeatable and good at finding single services on a page. They say "yes" too early when the question is whether the service is really on offer, so a reviewer decided that for every provider. The reviewer was an AI (Claude Opus 5.6), not a person.
- **Search in advance, not live.** A search started by users would cost money and show unchecked results.
- **JSON file, Flask and Leaflet.** That is enough for this amount of data and needs neither a database nor a build step.

## What I would do with more time

- **Call the providers:** first the 13 confirmed DEXA addresses, then the unconfirmed ones. Questions: price, medical reason, referral. Nobody has been called so far.
- **Find more DEXA:** there are only 3 addresses in Germany, and none in Munich and Bern. DEXA uses X-rays and needs a reason under radiation protection law, so few practices advertise it.
- **Close gaps:** read PDF price lists and booking pages. 77 websites could not be read, and 92 places have no website of their own.
- **Keep the data fresh:** check regularly whether each quote is still on the website.
- **More cities:** the existing scripts can do that, see [Collect the data again](#collect-the-data-again). From a few thousand entries on, I would move to a database with radius search.

## The data

Checked on 24 December 2026. **80 providers with 157 addresses**, of which 51 providers with 118 addresses are confirmed. The table shows providers / addresses. A chain counts as one provider.

| Region | DEXA confirmed | DEXA unconfirmed | Blood confirmed | Blood unconfirmed |
|---|---|---|---|---|
| Berlin with Potsdam | 2 / 2 | 4 / 4 | 14 / 35 | 7 / 10 |
| Munich | 0 | 0 | 8 / 18 | 3 / 3 |
| Hanover with Hameln | 1 / 1 | 0 | 3 / 3 | 2 / 2 |
| Vienna with Baden and Tulln | 5 / 5 | 2 / 2 | 9 / 32 | 3 / 3 |
| Salzburg with Hallein | 1 / 1 | 1 / 1 | 2 / 3 | 1 / 1 |
| Zurich and surroundings | 4 / 4 | 6 / 6 | 10 / 11 | 3 / 5 |
| Bern | 0 | 1 / 1 | 3 / 3 | 1 / 1 |
| **total** | **13 / 13** | **14 / 14** | **38 / 105** | **18 / 25** |

The provider numbers cannot be added up, because some providers are in several cities or columns.

<details>
<summary>Names of all confirmed providers (number of addresses in brackets, if more than one)</summary>

- **Berlin, DEXA:** Radiologie Eins, Praxis für Orthopädie & Unfallchirurgie am Schlachtensee
- **Berlin, blood:** avi medical (12), Aware (6), Mein Direktlabor (4), Aniva (2), Mein Labor Berlin (2), ENEA HEALTH, IMD Berlin, IMD Labor Potsdam, MDI Limbach Berlin, meineLaborwerte, MVZ Zähringer, Out of Seven, VampireLab, vivatura
- **Munich, blood:** avi medical (7), Becker Care (3), Aware (2), Medicover Diagnostics (2), Aniva, Mein Direktlabor, Praxis Dr. Karl Ludwig Maier, vivatura
- **Hanover, DEXA:** Radiologie-Zentrum Hameln
- **Hanover, blood:** Aniva, Aware, MVZ Labor Limbach Lehrte
- **Vienna, DEXA:** Diagnose Zentrum Baden, Diagnosezentrum Hietzing, Diagnosezentrum med22, Radiologie Dr. Rainer & Partner (Tulln), Radiologie Währing
- **Vienna, blood:** IHR LABOR (9), labors.at (9), SYNLAB (8), Aware, Biogena, Labor Doz. DDr. Mustafa, Labor Dr. Dostal, Labor Vidotto, Zentral-Labor Favoriten
- **Salzburg, DEXA:** Radiologie Doringer
- **Salzburg, blood:** Biogena (2), Ordination Dr. Haas
- **Zurich, DEXA:** Ärztezentrum Limmatfeld, FitExpert, Training & Diagnostics, VAULT Personal Training
- **Zurich, blood:** Walk-in Labor (2), A-Labs Switzerland, Aeon, HLTHY, Labology, Labor MEDICA, Labor sviz., LAB TO GO, Unilabs, Z-Point
- **Bern, blood:** HLTHY, Medics Walk-In, Unilabs

</details>

### How it was collected

1. **Search:** Serper (Google Maps and Google Search) found almost all of the 1259 websites. 10 came only from tips.
2. **Download:** a script saved up to 16 relevant pages per website. It respects robots.txt and does not get around blocks.
3. **Sort:** regex rules answered yes, check or no for each website, with the sentence that led to the answer. They also find the single services, such as thyroid or iron.
4. **Review:** the reviewer read the texts and set status, price, address and quote.
5. **Build:** a script checks that every quote of the reviewer is really on the saved website, adds services and coordinates (Nominatim), and reports missing values and duplicates.

The websites were not all read equally closely. 111 were read page by page, including every provider in the app. In 404, the reviewer read the passages that the rules pointed to. 667 were only searched for keywords, without a hit. 77 were not readable and count as "unknown", not as "no".

### When is a provider confirmed?

- **DEXA:** the website offers body composition with DEXA/DXA. Bone density alone, BIA, InBody, MRI or a 3D scan are not enough.
- **Blood:** self-payers can order or book the test themselves, and the blood is taken on site.
- **Only another website says so:** unconfirmed at most. If the two disagree, the provider's website counts. Services and prices come only from there.
- **Referral:** "yes" or "no" needs a sentence about this very test, otherwise the entry says `not_mentioned`. A sentence about a normal doctor's visit is not enough. Of the 105 confirmed blood addresses, 45 say that no referral is needed. At the other 60 you can book or pay for the test yourself, but the website does not mention a referral.

### How reliable is it?

All 1182 readable websites, answer of the rules against decision of the reviewer. "Elsewhere" means that the website names no address in the region.

| Rules say | DEXA: yes | DEXA: unsure | DEXA: no | Blood: yes | Blood: unsure | Blood: no |
|---|---|---|---|---|---|---|
| yes | 13 | 7 | 21 | 49 | 7 | 18 |
| check | 0 | 6 | 23 | 1 | 3 | 42 |
| elsewhere | 0 | 0 | 91 | 2 | 0 | 58 |
| no | 0 | 1 | 1020 | 1 | 8 | 993 |

- **The rules look better here than they are,** because they were improved on the same websites. On four new cities, the first version said a wrong "yes" 49 times for DEXA and 30 times for blood. After the changes it was 5 and 8. The next city will be the honest test.
- **The reviewer makes mistakes too.** Two DEXA providers were first rejected as "bone density only". Both were found because the rules and the reviewer disagreed.
- **Services:** the reviewer read all 508 different quotes behind the services. Of 1420 entries, 29 were wrong and were removed, and 121 were missing and were added. Each correction became a test sentence in `pipeline/test_rules.py`.
- **DEXA was checked twice.** The pages of all 13 confirmed addresses were read again, 11 of them live in the browser and 2 as text saved on the same day. All 13 still name the offer.

### Limits

- No person has checked the list. Prices, opening hours and offers can change, so call before a visit.
- The search is not complete. In Berlin it missed 4 websites that were already known.
- 22 unreadable websites were opened one by one in a normal browser. 15 could be read, and one of them was a provider (Aware, 10 locations). MCL-Dr Risch (Bern) and Labor Toggweiler (near Zurich) stayed blocked. Both probably offer blood tests for self-payers, but they are not in the app.
- Whether the three German DEXA addresses ask for a medical reason has to be clarified by phone. A practice in Munich writes that the scan may not be offered in Germany without one.
- Chains usually describe the offer for all locations together, not for each one.
- Aware takes blood in partner practices, often only a few hours per week. Aware and Aniva share two of them (Kastanienallee 83 in Berlin, Bayerstraße 21 in Munich), so these addresses appear twice, as two offers with their own prices.
- FitExpert and VAULT are training studios. The website of FitExpert does not say where its scanner stands.
- The address of Medics Walk-In in Bern comes from Google Maps, the website names only the city.

## Features

**Filter by city, category, referral and single services.** The number on each category is the number of addresses. In this example, only blood labs in Zurich that test the thyroid are left. Unconfirmed providers are hidden at first. If you switch them on, their markers are striped.

![Filters for blood labs in Zurich, with the thyroid test selected and one striped marker on the map](docs/screenshots/filters.jpg)

**See the details and the proof.** Click a marker or a list entry for phone, website, price and referral. For DEXA, the app shows the sentence that names both DEXA and body fat or muscle. The source link highlights the words on the website, if the browser supports it. Quotes stay in the language of the website.

![Details of a DEXA provider in Vienna, with the words DEXA and Körperfett marked in the quote](docs/screenshots/dexa-details.jpg)

**Use it on the phone, in light or dark mode.** The app is available in English, German and Vietnamese. A marker with two colours stands for DEXA providers and blood labs close together.

<img src="docs/screenshots/phone.jpg" width="560" alt="The app on a phone: list in light mode, details in dark mode">

## Data model

One entry in `data/providers.json` is one location (shortened):

```json
{
  "id": "med22",
  "name": "Diagnosezentrum med22",
  "provider": "Diagnosezentrum med22",
  "region": "wien",
  "address": {"street": "Stadlauer Straße 62", "postcode": "1220", "city": "Wien", "country": "AT"},
  "location": {"lat": 48.230889, "lng": 16.45792},
  "contact": {"phone": "+43 1 202 24 34", "website": "https://www.dzmed22.at/"},
  "services": [
    {
      "category": "dexa",
      "type": "body_composition",
      "status": "confirmed",
      "rule_answer": "yes",
      "self_pay": "yes",
      "referral_needed": "not_mentioned",
      "referral_quote": null,
      "price": {"text": {"de": "90 €", "en": "90 €", "vi": "90 €"}, "from": 90.0, "currency": "EUR"},
      "features": [{"id": "bone_density", "quote": "…", "url": "…", "words": ["Knochendichte"]}],
      "evidence": {"quote": "Ganzkörper DEXA Messung zur Bestimmung des Körperfettes …", "url": "…", "words": ["DEXA", "Körperfett"]}
    }
  ],
  "hint": {"de": "…", "en": "…", "vi": "…"},
  "checked_on": "2026-12-24"
}
```

- `provider` is the same for all addresses of a chain, so providers and addresses can be counted separately.
- `services` is a list, so one address can have several categories. Today each entry has exactly one.
- `status` is set by the reviewer, `rule_answer` by the regex rules. This shows where they disagree.
- `self_pay` and `referral_needed` are separate, because self-payers sometimes need a referral for DEXA too.
- Cities, categories and services are in `data/catalog.json`. The app builds its filters from it.

## API

| Call | Result |
|---|---|
| `GET /api/providers` | all addresses, filters: `region`, `category`, `status`, `feature` (can be repeated). `count` is the number of addresses, `operators` the number of providers |
| `GET /api/providers/<id>` | one address |
| `GET /api/catalog` | cities, categories and services |

Example: `/api/providers?region=wien&category=blood&status=confirmed&feature=iron`

## Collect the data again

Only the search needs a key from [Serper](https://serper.dev), as `SERPER_API_KEY=...` in the file `.env`. The app never reads this file, and neither the repository nor the Docker image contains it.

```bash
uv run pipeline/search.py wien             # about 150 Serper credits per city, a second run is free
uv run pipeline/crawl.py pages wien        # save the pages of each website
uv run pipeline/triage.py pages/wien       # what the rules say; add a website name to see the passages to read
uv run pipeline/build_data.py pages        # check everything and write data/providers.json, all cities
uv run pipeline/compare.py pages           # how often do the rules agree with the reviewer?
```

Between `triage.py` and `build_data.py` comes the only manual step: read the texts and fill in the two review tables.

| File in `data/` | Content |
|---|---|
| `candidates.csv`, `leads.csv` | websites from the search, tips from elsewhere |
| `review.csv` | decision for each of the 1259 websites, how closely it was read and why |
| `providers_base.csv` | the providers in the app: address, status, price, quote and source |
| `translations.csv` | prices and hints in English and Vietnamese, the base table is in German |
| `unreadable.csv` | websites that could not be read, with the reason |
| `geocache.json` | saved coordinates |

- **New city:** add it to `data/catalog.json` with country, names, bounds and postcodes, then run the steps above. All cities except Berlin were added this way.
- **Unreadable websites:** `uv run pipeline/unreadable.py pages list` lists them. Open the page in a browser, copy its text into `manual.txt` and run `uv run pipeline/unreadable.py pages import`.
- `pages/`, `search/` and `manual.txt` are not in the repository, because they contain texts of other people. After a fresh clone, run the search and the crawler before `build_data.py`.

## Check the code

```bash
uv run pipeline/test_rules.py   # test the rules with real sentences
uv run ruff check .             # errors and style
uv run ruff format .            # formatting
uv run ty check                 # types
```
