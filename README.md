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

- **Every "confirmed" has a proof with a link.** The provider's own website comes first. The profile of the practice on Doctolib, Jameda, OneDoc or DocFinder counts too, if it names exactly this service. A Google review counts only if a customer describes exactly what we look for, all other reviews are ignored. The app always shows where the proof comes from.
- **DEXA does not always mean body composition.** Many practices only measure bone density. A DEXA provider is confirmed only if the source names DEXA together with body fat, muscle or body composition, says that you can pay for it yourself, and it is clear where the scan is done. The app shows that sentence and marks both words.
- **Unknown stays unknown.** If a website says nothing about a referral or a price, the app says exactly that.
- **An AI reads, a script checks.** The reviewer (Claude Opus 5.6, an AI, not a person) reads the texts, decides, and saves a quote, a link and the words to mark for each offer and each single service. A script then checks that every quote is word for word on the saved page. So the AI can misjudge a sentence, but it cannot invent one.
- **Read once, save the result.** The AI is not part of the app. The app only shows the saved tables, so it needs no key and always gives the same answer.
- **Search in advance, not live.** A search started by users would cost money and show unchecked results.
- **JSON file, Flask and Leaflet.** That is enough for this amount of data and needs neither a database nor a build step.

## What I would do with more time

- **Call the providers:** first the 13 confirmed DEXA addresses, then the unconfirmed ones. Questions: price, medical reason, referral. Nobody has been called so far.
- **Add the 5 blood providers from the second reading:** Medbase Checkup Center and Invenimus (Zurich region), Checkpoint München, Trinicum and Marien Apotheke (Vienna). They are in `review.csv`, but not in the app yet.
- **Find more DEXA:** there are only 3 addresses in Germany, and none in Munich and Bern. DEXA uses X-rays and needs a reason under radiation protection law, so few practices advertise it.
- **Close gaps:** read PDF price lists and booking pages. 77 websites could not be read. For the 92 places without a website of their own, only Google reviews were read.
- **Keep the data fresh:** check regularly whether each quote is still on the website.
- **More cities:** the existing scripts can do that, see [Collect the data again](#collect-the-data-again). From a few thousand entries on, I would move to a database with radius search.

## The data

Checked on 24 and 25 December 2026. **81 providers with 157 addresses**, of which 53 providers with 126 addresses are confirmed. The table shows providers / addresses. A chain counts as one provider.

| Region | DEXA confirmed | DEXA unconfirmed | Blood confirmed | Blood unconfirmed |
|---|---|---|---|---|
| Berlin with Potsdam | 2 / 2 | 3 / 3 | 15 / 40 | 5 / 5 |
| Munich | 0 | 0 | 8 / 18 | 3 / 3 |
| Hanover with Hameln | 1 / 1 | 0 | 3 / 3 | 2 / 2 |
| Vienna with Baden and Tulln | 5 / 5 | 2 / 2 | 9 / 32 | 2 / 2 |
| Salzburg with Hallein | 1 / 1 | 1 / 1 | 2 / 3 | 2 / 2 |
| Zurich and surroundings | 4 / 4 | 6 / 6 | 11 / 14 | 3 / 3 |
| Bern | 0 | 1 / 1 | 3 / 3 | 1 / 1 |
| **total** | **13 / 13** | **13 / 13** | **40 / 113** | **17 / 18** |

The provider numbers cannot be added up, because some providers are in several cities or columns.

<details>
<summary>Names of all confirmed providers (number of addresses in brackets, if more than one)</summary>

- **Berlin, DEXA:** Radiologie Eins, Praxis für Orthopädie & Unfallchirurgie am Schlachtensee
- **Berlin, blood:** avi medical (12), Aniva (6), Aware (6), Mein Direktlabor (4), Mein Labor Berlin (2), ENEA HEALTH, Hauptstadtlabor Berlin, IMD Berlin, IMD Labor Potsdam, MDI Limbach Berlin, meineLaborwerte, MVZ Zähringer, Out of Seven, VampireLab, vivatura
- **Munich, blood:** avi medical (7), Becker Care (3), Aware (2), Medicover Diagnostics (2), Aniva, Mein Direktlabor, Praxis Dr. Karl Ludwig Maier, vivatura
- **Hanover, DEXA:** Radiologie-Zentrum Hameln
- **Hanover, blood:** Aniva, Aware, MVZ Labor Limbach Lehrte
- **Vienna, DEXA:** Diagnose Zentrum Baden, Diagnosezentrum Hietzing, Diagnosezentrum med22, Radiologie Dr. Rainer & Partner (Tulln), Radiologie Währing
- **Vienna, blood:** IHR LABOR (9), labors.at (9), SYNLAB (8), Aware, Biogena, Labor Doz. DDr. Mustafa, Labor Dr. Dostal, Labor Vidotto, Zentral-Labor Favoriten
- **Salzburg, DEXA:** Radiologie Doringer
- **Salzburg, blood:** Biogena (2), Ordination Dr. Haas
- **Zurich, DEXA:** Ärztezentrum Limmatfeld, Longevity Center Zürich, Training & Diagnostics, VAULT Personal Training
- **Zurich, blood:** Labor Rothen in partner pharmacies (3), Walk-in Labor (2), A-Labs Switzerland, Aeon, Labology, Labor MEDICA, Labor sviz., LAB TO GO, MEDISYN, Unilabs, Z-Point
- **Bern, blood:** Labor Rothen in a partner pharmacy, Medics Walk-In, Unilabs

</details>

### How it was collected

1. **Search:** Serper (Google Maps and Google Search) found almost all websites. 11 came only from tips.
2. **Download:** a script saved up to 16 relevant pages per website. It respects robots.txt and does not get around blocks.
3. **Other sources:** a second script saved 184 profiles from booking portals, and Google reviews of places that were unconfirmed or had no website of their own.
4. **Read:** the reviewer read the texts and set status, price, address, single services and quotes.
5. **Build:** a script checks every quote against the saved page, adds coordinates (Nominatim), and reports missing values and duplicates.

`review.csv` has 1260 entries for 1071 different websites, because a chain is checked in each region. Not all of them were read equally closely:

| How closely | Entries |
|---|---|
| Page by page, including every provider in the app | 124 |
| Only the passages about blood, lab or body composition | 400 |
| Only name, title and region, plus a search for words such as DXA | 659 |
| Not readable, counts as "unknown", not as "no" | 77 |

### When is a provider "yes", "no" or "unconfirmed"?

- **Yes (confirmed):** every condition below is met, and a sentence from the source proves it.
- **No (not in the app):** the source rules out at least one condition, for example "bone density only".
- **Unconfirmed:** nothing is ruled out, but at least one condition is still open. A phone call could turn it into a yes.

In every case it must be a real place in the region where the test is done. Articles, directories, web shops and sellers of devices are a "no".

**DEXA body composition**

| Condition | Yes | Unconfirmed | No |
|---|---|---|---|
| Measured with DEXA/DXA | The source names DEXA or DXA | Body fat is measured, but the method is not named | Only BIA, InBody, MRI or a 3D scan |
| Measures fat or muscle, not only bones | Names body fat, muscle or body composition | Only says "whole-body measurement" | Bone density only |
| Self-payers can book it | Names self-payers, a private service or a price | Says nothing about it | Says that it is not done on personal wish, only when medically needed |
| It is a clear offer of its own | Offers the scan, alone or together with the bone scan | Only explains DEXA, or sells it only as an extra to another examination, such as an MRI | |
| The place is known | The scan is done at an address in the region | It is not clear at which address the device is | Only outside the region |

Diagnosezentrum Meidling, Limmat Radiologie and SOZ Pfäffikon offer the scan, but say nothing about self-payers, so they are unconfirmed. FitExpert names a price, but not where its device is, so it is unconfirmed too.

**Blood test for self-payers**

| Condition | Yes | Unconfirmed | No |
|---|---|---|---|
| No referral needed | Says so, or people can order or book the test themselves | People can pay themselves, but it is not clear if they must see a doctor first | A referral is required, or a doctor decides about the test |
| Sold on its own | Single values or a blood test package | Not clear | Only as part of a check-up or another examination |
| Self-payers pay for it | Names self-payers, a private service or a price | Not clear, or the lab bills the health insurance | Only for patients of the health insurance |
| You get the result yourself | Nothing else is said | It goes only to a doctor, or a doctor has to unlock it | |
| You can book it now | Nothing else is said | Fully booked, with no date for new appointments | |
| Blood is taken on site | There is an address for the blood draw | The address is not clear | Only a test kit by post |

A website that could not be read is "unknown", not "no".

**Rules for both**

- **Sources:** the own website, the profile of the practice on a booking portal, or a Google review that describes exactly this offer. If they disagree, the own website counts. Prices come only from there. Magazines and directories are at most a tip for the search.
- **Referral (a label, for DEXA it does not change the status):** "yes" or "no" needs a sentence about this very test, otherwise the entry says `not_mentioned`. A sentence about a normal doctor's visit is not enough. For 54 of the 113 confirmed blood addresses, the source says that no referral is needed. At the other 59 you can book or pay for the test yourself, but a referral is not mentioned. The list shows this as a grey label.
- **Medical reason (a label, only DEXA):** DEXA uses X-rays, so a practice can ask for a reason even without a referral. This too needs a sentence from the source. Of the 26 DEXA addresses, Training & Diagnostics needs a medical reason, VAULT needs a reason of your own (training counts), Diagnose Zentrum Baden offers the scan to everybody over 20, and 23 do not mention it. An advert for athletes alone does not count as "not needed".
- **Unconfirmed:** each of the 31 unconfirmed addresses has a reason and a question to ask. The app shows both under "Why unconfirmed?".

### How reliable is it?

- **Quotes:** all 561 lines in `features.csv` and all quotes in `providers_base.csv` are word for word on the saved pages. This proves that the sentence exists, not that it was understood correctly.
- **Services:** the pages of all providers were read once more for the single services, and each difference from the earlier list was checked again. The result is 1413 services at 157 addresses. For 11 addresses, no single service was found.
- **DEXA was checked twice.** The pages of 12 of the 13 confirmed addresses were read again, most of them live in the browser. All 12 still name the offer. The other one, Longevity Center Zürich, was confirmed last. It had first been rejected, because its website names no DEXA, only its booking page does.
- **The reviewer makes mistakes.** Two DEXA providers were first rejected as "bone density only", and a second reading of the "no" websites corrected 10 decisions. A later check of all unconfirmed addresses confirmed 8 of them (4 of Aniva, 4 partner pharmacies of Labor Rothen) and removed one that Aniva no longer lists. Another check against the rules above changed 4 of them to "no": Radiologische Privatpraxis am Jungfernsee and Spital Bülach measure body composition only when it is medically needed, Medineo and Health+Life sell blood tests only together with a check-up.
- **The status of every address was compared with the rules once more.** 5 of 154 addresses were wrong: medilab Salzburg, HLTHY (2) and FitExpert are now unconfirmed, and Röntgen Wien Nord is a "no", because only a directory names the body fat scan. 4 unconfirmed providers were missing in the app and were added: Prof. Gruber (Vienna), Dr. Höllen (Berlin), Hausarztpraxis Stiglmaierplatz (Munich) and Dr. Micha (Salzburg). The "no" websites were searched for DEXA with body fat and for blood tests for self-payers, and the hits were read. Only Prof. Gruber had been rejected by mistake.
- **The weakest part are the 659 entries that were only checked by name and title.** A blood test for self-payers that is mentioned somewhere on such a website can be missing here.
- **Two blood labs are confirmed only by one Google review each:** Hauptstadtlabor Berlin (May 2026) and MEDISYN in Zurich (February 2024). The app says so and advises to ask first. A review of medilab Salzburg names a private blood test, but not whether a referral was needed, so this lab is unconfirmed. No booking profile proved another provider.

### Limits

- No person has checked the list. Prices, opening hours and offers can change, so call before a visit.
- The search is not complete. In Berlin it missed 4 websites that were already known, and MEDISYN in Zurich was found only through its Google reviews.
- 22 unreadable websites were opened one by one in a normal browser. 15 could be read, and one of them was a provider (Aware, 10 locations). MCL-Dr Risch (Bern) and Labor Toggweiler (near Zurich) stayed blocked. Both probably offer blood tests for self-payers, but they are not in the app.
- Some pages load a part of their text with JavaScript. The crawler now opens every page with less than 2000 letters in Chrome, but only the websites of the unconfirmed providers were checked again this way.
- Posts on Instagram were not read by a program, because its robots.txt forbids it. Two videos were opened by hand. One led to Longevity Center Zürich, the other showed that Aeon offered DEXA only to certain groups in May 2026.
- Whether the three German DEXA addresses ask for a medical reason has to be clarified by phone. A practice in Munich writes that the scan may not be offered in Germany without one.
- Chains usually describe the offer for all locations together, not for each one.
- Aware takes blood in partner practices, often only a few hours per week. Aware and Aniva share two of them (Kastanienallee 83 in Berlin, Bayerstraße 21 in Munich), so these addresses appear twice, as two offers with their own prices.
- FitExpert and VAULT are training studios, not medical practices.
- The website of the Charité prevention centre names no street. The app shows the address of the clinic (Charitéplatz 1).
- The address of Medics Walk-In in Bern comes from Google Maps, the website names only the city.

## Features

**Filter by city, category, referral and single services.** The number on each category is the number of addresses. In this example, only blood labs in Zurich that test the thyroid are left. Unconfirmed providers are hidden at first. If you switch them on, their markers are striped, also a number that contains one of them.

![Filters for blood labs in Zurich, with the thyroid test selected and unconfirmed providers shown as striped markers](docs/screenshots/filters.jpg)

**See the details and the proof.** Click a marker or a list entry for phone, website, price and referral, for DEXA also whether a medical reason is needed. For DEXA, the app shows the sentence that names both DEXA and body fat or muscle. Each single service opens its own quote. The source link highlights the words on the website, if the browser supports it and the text is not in a closed part of the page. Quotes stay in the original language.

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
      "status_reason": null,
      "self_pay": "yes",
      "referral_needed": "not_mentioned",
      "referral_quote": null,
      "medical_reason_needed": "not_mentioned",
      "medical_reason_proof": null,
      "price": {"text": {"de": "90 €", "en": "90 €", "vi": "90 €"}, "from": 90.0, "currency": "EUR"},
      "features": [{"id": "bone_density", "quote": "…", "url": "…", "words": ["Knochendichtemessung"], "source": "website"}],
      "evidence": {"quote": "Ganzkörper DEXA Messung zur Bestimmung des Körperfettes …", "url": "…", "words": ["DEXA", "Körperfettes"], "source": "website"}
    }
  ],
  "hint": {"de": "…", "en": "…", "vi": "…"},
  "checked_on": "2026-12-24"
}
```

- `provider` is the same for all addresses of a chain, so providers and addresses can be counted separately.
- `services` is a list, so one address can have several categories. Today each entry has exactly one.
- `evidence` proves the offer, `features` are the single services. Each has a quote, its link and the words to mark.
- `source` is `website`, `profile` (booking portal) or `review` (Google). A review also has a `date`.
- `status_reason` says why an address is unconfirmed, in three languages. `hint` then has the question to ask.
- `self_pay` and `referral_needed` are separate, because self-payers sometimes need a referral for DEXA too.
- `medical_reason_needed` is `yes`, `personal` (a reason of your own, training counts), `no` or `not_mentioned`, and `null` for blood tests. `medical_reason_proof` has the quote.
- Cities, categories and services are in `data/catalog.json`. The app builds its filters from it.

## API

| Call | Result |
|---|---|
| `GET /api/providers` | all addresses, filters: `region`, `category`, `status`, `feature` (can be repeated). `count` is the number of addresses, `operators` the number of providers |
| `GET /api/providers/<id>` | one address |
| `GET /api/catalog` | cities, categories and services |

Example: `/api/providers?region=wien&category=blood&status=confirmed&feature=iron`

## Collect the data again

Only the search and the Google reviews need a key from [Serper](https://serper.dev), as `SERPER_API_KEY=...` in the file `.env`. The app never reads this file, and neither the repository nor the Docker image contains it.

```bash
uv run pipeline/search.py wien             # about 150 Serper credits per city, a second run is free
uv run pipeline/crawl.py pages wien        # save the pages of each website
uv run pipeline/third_party.py pages wien  # booking profiles (free) and Google reviews (1 credit per place)
uv run pipeline/build_data.py pages        # check everything and write data/providers.json, all cities
```

Before `build_data.py` comes the only step without a script: the reviewer reads the texts in `pages/` and fills in the tables. That can be an AI or a person.

| File in `data/` | Content |
|---|---|
| `candidates.csv`, `leads.csv` | websites from the search, tips from elsewhere |
| `review.csv` | decision for each website and region, how closely it was read and why |
| `providers_base.csv` | the providers in the app: address, status and its reason, referral, medical reason, price, quote and source |
| `features.csv` | the single services of each provider: quote, link and words to mark. Without `locations`, a line is valid for all addresses of the chain |
| `translations.csv` | prices, hints and reasons in English and Vietnamese, the base table is in German |
| `unreadable.csv` | websites that could not be read, with the reason |
| `third_parties.txt` | portals, magazines and shops that are not providers |
| `geocache.json` | saved coordinates |

- **New city:** add it to `data/catalog.json` with country, names and bounds, then run the steps above. All cities except Berlin were added this way.
- **Unreadable websites:** `uv run pipeline/unreadable.py pages list` lists them. Open the page in a browser, copy its text into `manual.txt` and run `uv run pipeline/unreadable.py pages import`. A post on Instagram works the same way, with city and date: `URL: https://www.instagram.com/p/... wien 2026-05-31`.
- `pages/`, `search/` and `manual.txt` are not in the repository, because they contain texts of other people. After a fresh clone, run the search and the crawler before `build_data.py`.

## Check the code

```bash
uv run pipeline/test_pipeline.py   # reading pages, quotes, sources
uv run ruff check .                # errors and style
uv run ruff format .               # formatting
uv run ty check                    # types
```
