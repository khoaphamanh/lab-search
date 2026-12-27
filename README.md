# Lab Search DACH

This project is a prototype. I built it as the coding challenge for the second interview round at a health coaching company.

It is a web app with a map. It shows where you can get a **DEXA body composition scan** or a **blood test that you pay for yourself** in seven cities: Berlin, Munich, Hanover, Vienna, Salzburg, Zurich and Bern.

## Installation

All data is in the repository, so the app needs no API key. The map pictures come from OpenStreetMap, so it needs an internet connection.

```bash
git clone https://github.com/khoaphamanh/lab-search.git
cd lab-search
```

**With [uv](https://docs.astral.sh/uv/getting-started/installation/)** (0.14.0 or newer), the browser opens by itself:

```bash
uv sync --locked
uv run app.py
```

**With Docker**, then open http://127.0.0.1:8000:

```bash
docker build -t lab-search .
docker run --rm -p 8000:8000 lab-search
```

If port 8000 is taken, use `PORT=8001 uv run app.py` or `-p 8001:8000`.

**Versions:** both ways use Python 3.13.18 (`.python-version`, `Dockerfile`) and the exact library versions in `uv.lock`, such as Flask 3.1.3. I use uv 0.14.0.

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
│   ├── queries.json        the search queries that are sent to Serper
│   ├── prompt.md           the instructions for the AI that checks the websites
│   └── *.csv, ...          the tables behind it, see "Collect the data again"
├── pipeline/               collects the data, not needed to run the app
│   ├── search.py           1. finds websites with Serper
│   ├── crawl.py            2. saves the text of these websites
│   ├── third_party.py      3. saves booking portal profiles and Google reviews
│   ├── verify.py           4. lets the AI read the texts and decide, checks its quotes
│   ├── build_data.py       5. checks all quotes again, adds coordinates, writes providers.json
│   ├── unreadable.py       lists websites that could not be read, imports text copied by hand
│   └── test_pipeline.py    tests
├── search/<city>/          the unchanged answers from Serper, one file per request
├── pages/<city>/           the saved texts, one file per website, plus profiles and reviews
├── answers/<city>/         the answers of the AI from verify.py, one file per website
├── docs/screenshots/       pictures for this README
├── pyproject.toml, uv.lock, .python-version     environment for uv
└── Dockerfile, .dockerignore                    environment for Docker
```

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

### Search engine

I use [Serper](https://serper.dev/signup) to find possible providers. It is an API that returns the results of Google Search, Google Maps and Google reviews as data.

**What is searched?** All queries are in [`data/queries.json`](data/queries.json). `search.py` fills in the city and the local word for a referral and sends 23 queries for each city: 8 to Google Maps, each at 5 points of the city, and 15 to Google Search, 2 result pages each.

**What comes back?** The unchanged answers are in [`search/`](search/), one file per request. The Google reviews are in `search/<city>/reviews/`.

**Which cities?** Berlin, Munich and Hanover (Germany), Vienna and Salzburg (Austria), Zurich and Bern (Switzerland), each with its surroundings.

**What is used from the results?** Only these three sources can prove an offer:

| Source | Saved by | Saved in |
|---|---|---|
| The provider's own website, up to 20 relevant pages, prices, services and places first | `crawl.py` | `pages/<city>/<website>.json` |
| Its profile on a booking portal: Doctolib, Jameda or OneDoc | `third_party.py` | `pages/<city>/_third_party.json` |
| Google reviews, only of places that were unconfirmed or had no website of their own | `third_party.py` | `pages/<city>/_third_party.json` |

Rules for these sources:

- **The provider's own website counts most.** If a booking portal or a review says something else, the website is right.
- **A review only counts if it describes exactly this service.** "I paid for my blood test myself, without a referral" counts, "friendly staff" does not.
- **Magazines, directories and shops are no proof**, because they do not do the test themselves.

### Data verification

The data is quite small and consists of normal text, and every website words its offer differently. Fixed rules or keywords would misunderstand many sentences, so an AI (Claude Opus 5.6, called "the reviewer" below) reads the saved texts. Keywords only sort out websites that name neither service, see [How it runs](#how-it-runs). The AI does two things.

#### 1. Decide: yes, no or unconfirmed

- **Yes:** everything needed is written in the source. The app shows it as confirmed.
- **Unconfirmed:** nothing speaks against it, but one point is open. A phone call could answer it. The app hides these providers until you switch them on, and says why they are unconfirmed.
- **No:** the source rules it out. The app does not show it.

| | DEXA body composition scan | Blood test for self-payers |
|---|---|---|
| **Yes**, if all of this is true | <ul><li>It names DEXA (or DXA) and body fat, muscle or body composition.</li><li>You can pay for it yourself.</li><li>The address of the scan is known.</li></ul> | <ul><li>You can order the test yourself, without a referral or a doctor's decision.</li><li>You can pay for it yourself.</li><li>It is sold on its own.</li><li>The address of the blood draw is known.</li></ul> |
| **Unconfirmed**, for example | <ul><li>It does not say how body fat is measured.</li><li>It says nothing about self-payers.</li><li>The scan is only sold as an extra to another examination.</li><li>It is not clear where the device is.</li></ul> | <ul><li>It is not clear whether you must see a doctor first.</li><li>Only a doctor gets the result.</li><li>It is fully booked, with no new dates.</li></ul> |
| **No**, for example | <ul><li>Only bone density is measured.</li><li>Another method is used, such as BIA, InBody or MRI.</li><li>It is only done when medically needed.</li></ul> | <ul><li>A referral is required.</li><li>The test is only part of a check-up.</li><li>It is only for patients of the health insurance.</li><li>There is only a test kit by post.</li></ul> |

#### 2. Collect the details

For each provider, the AI also looks for:

- **Referral needed?** Yes, no or not mentioned. "Yes" and "no" need a sentence about this very test.
- **Can you pay for it yourself?** Yes or unclear.
- **Medical reason needed?** Only for DEXA, because it uses X-rays.
- **Price**, if it is public.
- **Single services**, for example visceral fat, thyroid, iron, results online or no appointment needed.

#### How it runs

The price of the AI depends on the number of letters it reads, and most websites are a "no". So `verify.py` works in three steps, and each website goes only as far as it needs to. One command does all three, without a person in between:

| Step | Who | What is read | Result |
|---|---|---|---|
| 1. Keywords | script (`skim.py`) | all saved texts | No word such as "DEXA", "Körperfett" or "Bluttest" on any page: **no**. All others go to step 2. |
| 2. Skim | AI | only the sentences with a keyword and the sentences next to them, up to 12,000 letters | **No** if both services are clearly ruled out, for example "Blutabnahme nur mit Überweisung" (blood is only taken with a referral). If in doubt, the website goes to step 3. |
| 3. Read | AI | all saved texts | **Yes, unconfirmed or no**, with all details |

- **Only step 3 can say "yes" or "unconfirmed".** Keywords cannot tell whether a sentence is an offer, so they decide nothing else.
- **The instructions** for the AI are in [`data/skim.md`](data/skim.md) (step 2) and [`data/prompt.md`](data/prompt.md) (step 3). The AI has no tools and no internet, so it can only use these texts.

In step 3, the script also checks the AI:

1. The AI answers in a fixed form: the decision, the reason, addresses, price, single services, and a quote with its link for each claim.
2. The script checks the form and searches every quote word for word on the saved page. If something is wrong, the AI gets the list of mistakes and one more try. An answer that is still wrong is not used.

Every decision is saved in `answers/<city>/<website>.json`, also a "no" from step 1 or 2. The script writes the tables below from these files, so nobody edits them by hand. If a run for a whole city stops, the same command goes on with the websites that are left. If the 5-hour limit of a Claude subscription is reached, the script waits and goes on by itself.

**How well does it work?**

- **Step 1** was tested with all 1,252 entries that have enough text. It sorts out 452 of them, and none of the 104 that were "yes" or "unconfirmed".
- **Step 2** was tested with 80 entries that pass step 1. All 40 with a "yes" or "unconfirmed" stayed, and 32 of 40 with a "no" were sorted out.
- **Price:** to read all 1,252 entries completely would cost about $450 at API prices, with the three steps about $120. Both numbers are estimates.
- **Limit:** a provider can still be lost if its website describes the offer with other words or only in a picture. `verify.py` with `--full` leaves out steps 1 and 2 for a website: `uv run pipeline/verify.py pages wien --full dzmed22.at`.

The decisions in the app are older than steps 1 and 2: those websites were read completely.

The script calls [Claude Code](https://claude.com/claude-code), so it needs a login there, but no API key.

#### Where the results are saved

| File in `data/` | Content |
|---|---|
| `review.csv` | the decision for every website that was found, also "no", with the reason. For new decisions, the column `read` shows the step: `keywords`, `excerpt` or `pages` |
| `providers_base.csv` | the providers in the app: address, status, referral, price and the quote that proves it |
| `features.csv` | the single services, each with its quote |
| `providers.json` | the finished data for the app. `build_data.py` writes it from these tables and checks every quote once more |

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

Checked on 26 December 2026. **79 providers with 177 addresses**, of which 52 providers with 140 addresses are confirmed. The table shows providers / addresses. A chain counts as one provider.

| Region | DEXA confirmed | DEXA unconfirmed | Blood confirmed | Blood unconfirmed |
|---|---|---|---|---|
| Berlin with Potsdam | 1 / 1 | 4 / 4 | 17 / 46 | 4 / 4 |
| Munich | 0 | 0 | 10 / 21 | 2 / 2 |
| Hanover with Hameln | 1 / 1 | 0 | 4 / 4 | 2 / 3 |
| Vienna with Baden and Tulln | 5 / 5 | 2 / 2 | 8 / 33 | 3 / 3 |
| Salzburg with Koppl | 0 | 1 / 1 | 1 / 1 | 3 / 4 |
| Zurich and surroundings | 2 / 2 | 8 / 8 | 13 / 24 | 2 / 3 |
| Bern | 0 | 1 / 1 | 2 / 2 | 2 / 2 |
| **total** | **9 / 9** | **15 / 16** | **43 / 131** | **16 / 21** |

The provider numbers cannot be added up, because some providers are in several cities or columns.

<details>
<summary>Names of all confirmed providers (number of addresses in brackets, if more than one)</summary>

- **Berlin, DEXA:** Radiologie-Eins
- **Berlin, blood:** avi medical (12), Aniva (6), Aware (6), Aeon (5), Mein Direktlabor (4), Mein Labor Berlin (2), DHS, ENEA HEALTH, Hauptstadtlabor Berlin, IMD Berlin, IMD Labor Potsdam, MDI Limbach Berlin, Meine Laborwerte, MVZ Zähringer, Out of Seven, VampireLab, vivatura
- **Munich, blood:** avi medical (7), Becker Care (3), Aeon (2), Aware (2), Medicover Diagnostics (2), Aniva, Hausarztpraxis Stiglmaierplatz, Mein Direktlabor, Praxis Dr. Karl Ludwig Maier, vivatura
- **Hanover, DEXA:** Radiologie Zentrum Hameln
- **Hanover, blood:** Aeon, Aniva, Aware, MVZ Labor Limbach Lehrte
- **Vienna, DEXA:** Diagnose Zentrum Baden, Diagnosezentrum Hietzing, Diagnosezentrum med22, Dr. Rainer & Partner (Tulln), Radiologie Währing
- **Vienna, blood:** IHR LABOR (9), labors.at (9), SYNLAB (8), Labordiagnostik Wien 10 (3), Aware, Labor Doz. DDr. Mustafa, Labor Dr. Dostal, Labor Dr. Vidotto
- **Salzburg, blood:** Ordination Dr. Haas
- **Zurich, DEXA:** Ärztezentrum Limmatfeld, VAULT Personal Training
- **Zurich, blood:** Vitalcheck (7), Labor Rothen in partner pharmacies (4), ivilounge (2), Walk-in Labor (2), A-Labs Switzerland, Aeon, LAB TO GO, Labology, Labor sviz., MEDICA, MEDISYN, Unilabs, Z-Point
- **Bern, blood:** Labor Rothen in a partner pharmacy, Medics Walk-In

</details>

- **Referral:** for 82 of the 131 confirmed blood addresses, the source says that no referral is needed. At the other 49 you can book or pay for the test yourself, but a referral is not mentioned. The list shows this as a grey label.
- **Medical reason:** of the 25 DEXA addresses, Training & Diagnostics needs a medical reason, VAULT needs a reason of your own (training counts), Diagnose Zentrum Baden needs none, and 22 do not mention it.
- **Unconfirmed:** each of the 37 unconfirmed addresses has a reason and a question to ask. The app shows both under "Why unconfirmed?".

### How reliable is it?

- **One prompt, one run:** every provider in the app was decided by `verify.py` with the prompt in `data/prompt.md`. The answers were not corrected by hand.
- **Quotes:** every quote is word for word on the saved page. This proves that the sentence exists, not that the AI understood it correctly.
- **The AI can misjudge a sentence.** Some decisions are close, for example whether a scan that is offered "on request" with a bone density scan can also be booked alone. Another run can decide such a case differently.
- **The websites with a "no" are the weakest part.** `verify.py` has read 105 of the 1,334 entries in `review.csv`. The others were decided earlier by the same model, without this prompt, and 654 of them only by name and title. So a provider can be missing here.
- **Two blood labs are confirmed only by one Google review each:** Hauptstadtlabor Berlin (June 2025) and MEDISYN in Zurich (February 2024). The app names the source.

### Limits

- No person has checked the list. Prices, opening hours and offers can change, so call before a visit.
- The search is not complete. Carmer 11 and Immanuel Krankenhaus in Berlin and Longevity Center Zürich were known from a separate web search, but Serper does not find them. The crawler does not reach the DXA page of Klinik im Park in Zurich. These four are not in the app, because every candidate must come from the automatic search. MEDISYN in Zurich was found only through its Google reviews.
- 22 unreadable websites were opened one by one in a normal browser. 15 could be read, and one of them was a provider (Aware, 10 locations). MCL-Dr Risch (Bern) and Labor Toggweiler (near Zurich) stayed blocked. Both probably offer blood tests for self-payers, but they are not in the app.
- Some pages load a part of their text with JavaScript. The crawler now opens every page with less than 2000 letters in Chrome, but only the websites of the unconfirmed providers were checked again this way.
- Posts on Instagram were not read by a program, because its robots.txt forbids it. One video was opened by hand. It showed that Aeon offered DEXA only to certain groups in May 2026.
- Whether the two confirmed German DEXA addresses ask for a medical reason has to be clarified by phone. A practice in Munich writes that the scan may not be offered in Germany without one.
- Chains usually describe the offer for all locations together, not for each one.
- Aware takes blood in partner practices, often only a few hours per week. Aeon uses eight of the same practices in Berlin, Munich and Hanover, and Aniva two of them (Kastanienallee 83 in Berlin, Bayerstraße 21 in Munich). So these addresses appear two or three times, as separate offers with their own prices.
- Some providers sell their packages at places that are in the app under their own name too: Vitalcheck at Walk-in Labor, MEDISYN and Unilabs, Labordiagnostik Wien 10 at Labor Mustafa and Labor Vidotto, and Labology a DEXA scan at VAULT. These addresses appear twice, with different prices.
- One address (Im Zentrum 1, Regensdorf) is not known to OpenStreetMap. It is in the list, but not on the map.
- FitExpert and VAULT are training studios, not medical practices.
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

- **Call the providers:** first the 9 confirmed DEXA addresses, then the unconfirmed ones. Questions: price, medical reason, referral. Nobody has been called so far.
- **Read all websites with `verify.py`:** about 1,150 websites with an earlier decision are left, about $0.50 each at API prices. Ten of them had an earlier "yes" or "unconfirmed" and are not in the app yet, for example Medbase Checkup Center (Zurich) and Checkpoint München.
- **Find more DEXA:** only 2 addresses in Germany are confirmed, and none in Munich, Salzburg and Bern. DEXA uses X-rays and needs a reason under radiation protection law, so few practices advertise it.
- **Close gaps:** read PDF price lists and booking pages. 80 websites could not be read. For the 92 places without a website of their own, only Google reviews were read.
- **Keep the data fresh:** check regularly whether each quote is still on the website.
- **More cities:** the existing scripts can do that, see [Collect the data again](#collect-the-data-again). From a few thousand entries on, I would move to a database with radius search.

## Data model

One entry in `data/providers.json` is one location (shortened):

```json
{
  "id": "diagnosezentrum-med22",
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
      "price": {"text": {"de": "90 € für …", "en": "€90 for …", "vi": "90 € cho …"}, "from": 90.0, "currency": "EUR"},
      "features": [{"id": "…", "quote": "…", "url": "…", "words": ["…"], "source": "website"}],
      "evidence": {"quote": "Ganzkörper DEXA Messung zur Bestimmung des Körperfettes …", "url": "…", "words": ["DEXA", "Körperfettes"], "source": "website"}
    }
  ],
  "hint": {"de": "…", "en": "…", "vi": "…"},
  "checked_on": "2026-12-26"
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

Only the search and the Google reviews need a key from [Serper](https://serper.dev), as `SERPER_API_KEY=...` in the file `.env`. Create this file yourself in the folder `lab-search`. The app never reads this file, and neither the repository nor the Docker image contains it.

```bash
uv run pipeline/search.py wien             # about 150 Serper credits per city, a second run is free
uv run pipeline/crawl.py pages wien        # save the pages of each website
uv run pipeline/third_party.py pages wien  # booking profiles (free) and Google reviews (1 credit per place)
uv run pipeline/verify.py pages wien       # let the AI read and decide, only websites without a decision
uv run pipeline/build_data.py pages        # check everything and write data/providers.json, all cities
```

To find branches of chains, run `search.py` and `crawl.py` a second time after all cities are saved.

`verify.py` needs Claude Code with a login. To read a website again, name it: `uv run pipeline/verify.py pages wien dzmed22.at`. The new answer replaces the old one. With `all` instead of a name, it reads every website of the city.

The most important tables are explained under [Data verification](#where-the-results-are-saved). The other files:

| File in `data/` | Content |
|---|---|
| `candidates.csv` | websites from the search, with the query that found them |
| `translations.csv` | prices, hints and reasons in English and Vietnamese, the base table is in German |
| `unreadable.csv` | websites that could not be read, with the reason |
| `third_parties.txt` | portals, magazines and shops that are not providers |
| `geocache.json` | saved coordinates |

- **New city:** add it to `data/catalog.json` with country, names and bounds, then run the steps above. All cities except Berlin were added this way.
- **Unreadable websites:** `uv run pipeline/unreadable.py pages list` lists them. Open the page in a browser, copy its text into `manual.txt` and run `uv run pipeline/unreadable.py pages import`. A post on Instagram works the same way, with city and date: `URL: https://www.instagram.com/p/... wien 2026-05-31`.
- **Already saved:** `search/` and `pages/` are in the repository, so `build_data.py` works right after a clone. The scripts skip what is already saved. For fresh data, delete the folder of the city first.

## Check the code

```bash
uv run pipeline/test_pipeline.py   # reading pages, quotes, sources, answers of the AI
uv run ruff check .                # errors and style
uv run ruff format .               # formatting
uv run ty check                    # types
```
