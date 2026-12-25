# Lab Search DACH

This project is a prototype. I built it as the coding challenge for the second interview round at a health coaching company.

It is a web app with a map. It shows where you can get a **DEXA body composition scan** or a **blood test that you pay for yourself** in seven cities: Berlin, Munich, Hanover, Vienna, Salzburg, Zurich and Bern.

## Installation

There are two ways: with uv or with Docker. All data is already in the repository, so you need no API key. The map pictures come from OpenStreetMap, so you need an internet connection.

First download the project:

```bash
git clone https://github.com/khoaphamanh/lab-search.git
cd lab-search
```

### Way 1: uv

[uv](https://docs.astral.sh/uv/) is a tool that installs Python, creates the virtual environment and downloads the libraries. You do not need to install Python first.

**Step 1: install uv** (only once per computer)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh     # macOS and Linux
brew install uv                                     # or macOS with Homebrew
```

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"     # Windows
```

Open a new terminal and check it: `uv --version` must print a version number.

**Step 2: create the environment and download the libraries**

Run this in the folder `lab-search`:

```bash
uv sync
```

uv reads three files and creates the folder `.venv` from them:

| File | What uv takes from it |
|---|---|
| `.python-version` | the Python version, 3.13. If it is missing on your computer, uv downloads it |
| `pyproject.toml` | the libraries the project needs: Flask for the app, a few more for collecting data and checking the code |
| `uv.lock` | the exact version of each library, so that everybody gets the same environment |

`.venv` is the virtual environment. The libraries are only in there and do not change the rest of your computer. You do not have to activate it, because `uv run` uses it by itself.

**Step 3: run the app**

```bash
uv run app.py
```

The browser opens http://127.0.0.1:8000 by itself. Stop the app with `Ctrl+C`. If port 8000 is taken, use another one: `PORT=8001 uv run app.py` (macOS and Linux).

If you forget step 2, `uv run` does it for you.

### Way 2: Docker

Docker runs the app in a container with its own Python, so you need neither Python nor uv on your computer.

1. Install [Docker](https://docs.docker.com/get-started/get-docker/) and start it.
2. Build the image. Docker follows the `Dockerfile`: it takes Python 3.13, installs the versions from `uv.lock` and copies the app and the data.

   ```bash
   docker build -t lab-search .
   ```

3. Run the app, then open http://127.0.0.1:8000 yourself:

   ```bash
   docker run --rm -p 8000:8000 lab-search
   ```

Stop it with `Ctrl+C`. If port 8000 is taken, use `-p 8001:8000` and open http://127.0.0.1:8001.

## Structure

```text
lab-search/
├── app.py                  the web server: shows the page and answers the API calls
├── static/                 the page in the browser
│   ├── index.html          the basic page
│   ├── style.css           colours, layout, dark mode, phone view
│   ├── app.js              map, filters, list and details
│   ├── quote.js            shows a quote and marks its words, also on the source website
│   ├── panel.js            changes the width of the side panel
│   ├── i18n.js             all texts in German, English and Vietnamese
│   ├── dom.js              small helper functions
│   └── vendor/             Leaflet (map) and its plugin for grouping markers
├── data/
│   ├── providers.json      the finished data, the app reads only this file and catalog.json
│   ├── catalog.json        cities, categories and services, the filters are built from it
│   └── *.csv, ...          the tables behind it, see "Collect the data again"
├── pipeline/               collects the data, not needed to run the app
│   ├── search.py           1. finds websites with Serper
│   ├── crawl.py            2. saves the text of these websites
│   ├── third_party.py      3. saves booking portal profiles and Google reviews
│   ├── build_data.py       4. checks the quotes, adds coordinates, writes providers.json
│   ├── unreadable.py       lists websites that could not be read, imports text copied by hand
│   └── test_pipeline.py    tests
├── docs/screenshots/       pictures for this README
├── pyproject.toml, uv.lock, .python-version     environment for uv
└── Dockerfile, .dockerignore                    environment for Docker
```

Three more places exist only on the computer that collects the data: `search/` (answers from Serper), `pages/` (saved texts of websites, profiles and reviews) and `.env` (the Serper key). They are not in the repository, because they contain texts of other people or a secret.

## Tasks

### Find providers

The goal is to find practices and labs in Germany, Austria and Switzerland (DACH) that offer at least one of these two services:

- **DEXA body composition scan:** a whole-body X-ray scan that measures body fat, muscle mass and bone density. Many practices with a DEXA device only measure bone density. They do not count.
- **Blood test for self-payers:** a lab where you can have your blood taken and tested without a referral from a doctor, and pay for it yourself.

### Information about each provider

- Name of the practice or lab
- Category: DEXA or blood lab
- Services: body composition, bone density, blood test for self-payers
- Address: street, postcode, city
- Coordinates: latitude and longitude
- Contact: phone and website
- Can you pay for it yourself?
- Prices, if they are public

### Map

- The map is centred on the chosen region.
- Each address has a marker, with a different colour for each category.
- A click on a marker opens the details.
- Filter: all, only DEXA, only blood labs.
- It works on a computer and on a phone.

## Solution

The hardest part is the data: there is no central list of such providers. So the work has two main steps:

1. **Collect the data:** find the websites of possible providers and save their texts. See [Search engine](#search-engine).
2. **Check the data:** read these texts and decide whether a provider really offers the service. See [Data verification](#data-verification).

## Search engine

I use [Serper](https://serper.dev/signup) (the link leads to the free sign-up). Serper is not a search engine of its own. It is an API that returns the results of Google Search, Google Maps and Google reviews as data that a program can read.

- **Price:** 2,500 free searches without a credit card, then $50 for 50,000 credits, which is $1 per 1,000 (December 2026). A web search costs 1 credit, a Maps search 3.
- **Speed:** 1 to 2 seconds per search, according to Serper.
- **This project:** about 150 credits per city and 1,136 in total, so the free credits were enough.

**What is searched?** `search.py` sends 23 fixed search queries for each city: 8 to Google Maps, each at 5 points of the city, and 15 to Google Search, 2 result pages each. Some examples:

- Maps: `Blutlabor Selbstzahler`, `Direktlabor`, `DEXA Körperfettmessung`, `Radiologie`
- Search: `DEXA Scan Körperfett Selbstzahler Berlin Preis`, `Blutuntersuchung Selbstzahler ohne Überweisung Berlin`

**Which cities?** Berlin, Munich and Hanover (Germany), Vienna and Salzburg (Austria), Zurich and Bern (Switzerland), with some places around them.

**What is used from the results?** Only these three sources can prove an offer:

| Source | Saved by | Saved in |
|---|---|---|
| The provider's own website, up to 16 relevant pages | `crawl.py` | `pages/<city>/<website>.json` |
| Its profile on a booking portal: Doctolib, Jameda or OneDoc | `third_party.py` | `pages/<city>/_third_party.json` |
| Google reviews, only of places that were unconfirmed or had no website of their own | `third_party.py` | the same file |

The own website comes first: if the sources disagree, it decides. A review counts only if a customer describes exactly this service. Magazines, directories and shops prove nothing. The crawler respects robots.txt and does not get around blocks.

Almost all websites were found this way. Only 11 came from tips (`data/leads.csv`).

**Is it automatic?** Searching and saving are. You start each script by hand, once per city, and it does the rest. Deciding is a separate step, see below. The commands are in [Collect the data again](#collect-the-data-again).

## Data verification

The data is quite small and consists of normal text, and every website words its offer differently. Fixed rules or keywords would misunderstand many sentences, so an AI (Claude Opus 5.6, called "the reviewer" below) reads the saved texts. It does two things.

### 1. Decide: yes, no or unconfirmed

- **Yes:** everything needed is written in the source. The app shows it as confirmed.
- **Unconfirmed:** nothing speaks against it, but one point is open. A phone call could answer it. The app hides these providers until you switch them on, and says why they are unconfirmed.
- **No:** the source rules it out. The app does not show it.

| | DEXA body composition scan | Blood test for self-payers |
|---|---|---|
| **Yes**, if all of this is true | <ul><li>It names DEXA (or DXA) and body fat, muscle or body composition.</li><li>You can pay for it yourself.</li><li>The address of the scan is known.</li></ul> | <ul><li>You can order the test yourself, without a referral or a doctor's decision.</li><li>You can pay for it yourself.</li><li>It is sold on its own.</li><li>The address of the blood draw is known.</li></ul> |
| **Unconfirmed**, for example | <ul><li>It does not say how body fat is measured.</li><li>It says nothing about self-payers.</li><li>The scan is only sold as an extra to another examination.</li><li>It is not clear where the device is.</li></ul> | <ul><li>It is not clear whether you must see a doctor first.</li><li>Only a doctor gets the result.</li><li>It is fully booked, with no new dates.</li></ul> |
| **No**, for example | <ul><li>Only bone density is measured.</li><li>Another method is used, such as BIA, InBody or MRI.</li><li>It is only done when medically needed.</li></ul> | <ul><li>A referral is required.</li><li>The test is only part of a check-up.</li><li>It is only for patients of the health insurance.</li><li>There is only a test kit by post.</li></ul> |

It must always be a real place in the region where the test is done. Articles, directories and web shops are a "no".

A website that could not be read is **unknown**, not "no". The app does not show it either, but "no" would claim that the provider does not offer the service, and nobody knows that. These 77 entries stay on a list, so they can be checked later.

### 2. Collect the details

For each provider, the AI also looks for:

- **Referral needed?** Yes, no or not mentioned. "Yes" and "no" need a sentence about this very test.
- **Can you pay for it yourself?** Yes or unclear.
- **Medical reason needed?** Only for DEXA, because it uses X-rays.
- **Price**, if it is public.
- **Single services**, for example visceral fat, thyroid, iron, results online or no appointment needed.

### Where the results are saved

| File in `data/` | Content |
|---|---|
| `review.csv` | the decision for every website that was found, also "no" and "unknown", with the reason |
| `providers_base.csv` | the providers in the app: address, status, referral, price and the quote that proves it |
| `features.csv` | the single services, each with its quote |
| `providers.json` | the finished data for the app, written by `build_data.py` from `providers_base.csv`, `features.csv` and the translations |

The AI must save a quote and a link for each offer and each single service. `build_data.py` then checks that every quote is word for word on the saved page, and reports missing values and duplicates. So the AI can misjudge a sentence, but it cannot invent one unnoticed.

Not all websites were read equally closely:

| How closely | Entries in `review.csv` |
|---|---|
| Page by page, including every provider in the app | 124 |
| Only the passages about blood, lab or body composition | 400 |
| Only name, title and region, plus a search for words such as DXA | 659 |
| Not readable, "unknown" | 77 |

These are 1260 entries for 1071 different websites, because a chain is checked in each region.

## Features

**Filter by city, category, referral and single services.** The number on each category is the number of addresses. In this example, only blood labs in Zurich that test the thyroid are left. Unconfirmed providers are hidden at first. If you switch them on, their markers are striped, also a number that contains one of them.

![Filters for blood labs in Zurich, with the thyroid test selected and unconfirmed providers shown as striped markers](docs/screenshots/filters.jpg)

**See the details and the proof.** Click a marker or a list entry for phone, website, price and referral, for DEXA also whether a medical reason is needed. For DEXA, the app shows the sentence that names both DEXA and body fat or muscle. Each single service opens its own quote. The source link highlights the words on the website, if the browser supports it and the text is not in a closed part of the page. Quotes stay in the original language.

![Details of a DEXA provider in Vienna, with the words DEXA and Körperfett marked in the quote](docs/screenshots/dexa-details.jpg)

**Use it on the phone.** The app is a website, so there is nothing to install on the phone. The app runs on your computer and the phone opens it over the Wi-Fi:

1. Connect the phone and the computer to the same Wi-Fi.
2. Start the app on the computer so that other devices can reach it:

   ```bash
   HOST=0.0.0.0 uv run app.py
   ```

   In Windows PowerShell: `$env:HOST="0.0.0.0"; uv run app.py`

3. The terminal prints two addresses. Type the second one, for example `http://192.168.0.11:8000`, into the browser of the phone. If the computer asks whether to allow connections, allow them.

With Docker, the normal `docker run` command is enough. Use the IP address from the Wi-Fi settings of your computer, because the terminal shows the address inside the container. Everybody in the same Wi-Fi can open the app while it runs like this, so use it only in a network you trust.

On the phone, the map is at the top and the filters and the list are below it. Tap a marker or a list entry to see the details, tap "Call" to call the provider, and "Back to the list" to return. To see this view without a phone, make the browser window on the computer narrow.

**Choose language and colours.** The app is available in English, German and Vietnamese, in light or dark mode. A marker with two colours stands for DEXA providers and blood labs close together.

<img src="docs/screenshots/phone.jpg" width="560" alt="The app on a phone: list in light mode, details in dark mode">

## Results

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

- **Referral:** for 54 of the 113 confirmed blood addresses, the source says that no referral is needed. At the other 59 you can book or pay for the test yourself, but a referral is not mentioned. The list shows this as a grey label.
- **Medical reason:** of the 26 DEXA addresses, Training & Diagnostics needs a medical reason, VAULT needs a reason of your own (training counts), Diagnose Zentrum Baden offers the scan to everybody over 20, and 23 do not mention it.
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

## Decisions

- **Every "confirmed" has a proof with a link.** The app always shows where the proof comes from, so everybody can check it.
- **DEXA does not always mean body composition.** This is the most important question about a DEXA provider. The app shows the sentence that names both and marks the words.
- **Unknown stays unknown.** If a website says nothing about a referral or a price, the app says exactly that.
- **An AI reads, a script checks.** The AI understands free text, the script makes sure that no quote is invented.
- **Read once, save the result.** The AI is not part of the app. The app only shows the saved data, so it needs no key and always gives the same answer.
- **Search in advance, not live.** A search started by users would cost money and show unchecked results.
- **JSON file, Flask and Leaflet.** That is enough for this amount of data and needs neither a database nor a build step.

## What I would do with more time

- **Call the providers:** first the 13 confirmed DEXA addresses, then the unconfirmed ones. Questions: price, medical reason, referral. Nobody has been called so far.
- **Add the 5 blood providers from the second reading:** Medbase Checkup Center and Invenimus (Zurich region), Checkpoint München, Trinicum and Marien Apotheke (Vienna). They are in `review.csv`, but not in the app yet.
- **Find more DEXA:** there are only 3 addresses in Germany, and none in Munich and Bern. DEXA uses X-rays and needs a reason under radiation protection law, so few practices advertise it.
- **Close gaps:** read PDF price lists and booking pages. 77 websites could not be read. For the 92 places without a website of their own, only Google reviews were read.
- **Keep the data fresh:** check regularly whether each quote is still on the website.
- **More cities:** the existing scripts can do that, see [Collect the data again](#collect-the-data-again). From a few thousand entries on, I would move to a database with radius search.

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

The most important tables are explained under [Data verification](#where-the-results-are-saved). In `features.csv`, a line without `locations` is valid for all addresses of the chain. The other files:

| File in `data/` | Content |
|---|---|
| `candidates.csv`, `leads.csv` | websites from the search, tips from elsewhere |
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
