# Lab Search DACH

This project is a prototype. I built it as the coding challenge for the second interview round at a health coaching company.

It is a web app with a map. It shows where you can get a **DEXA body composition scan** or a **blood test that you pay for yourself** in eight cities: Berlin, Hamburg, Munich, Hanover, Vienna, Salzburg, Zurich and Bern. You can add more cities, see [Add another city](#add-another-city).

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

**Versions:** both ways use Python 3.13.18 (`.python-version`, `Dockerfile`) and the exact library versions in `uv.lock`.

## Structure

```text
lab-search/
├── app.py                  the web server: shows the page and answers the API calls
├── add_city.py             the part of the server that adds a city from the app
├── static/                 the page in the browser
│   ├── index.html          the basic page
│   ├── style.css           colours, layout, dark mode, phone view
│   ├── app.js              map, filters, list and details
│   ├── add-city.js         the window for adding a city
│   ├── quote.js            shows a quote and marks its words, also on the source website
│   ├── panel.js            changes the width of the side panel
│   ├── i18n.js             all texts in German, English and Vietnamese
│   ├── dom.js              small helper functions
│   └── vendor/             Leaflet (map) and its plugin for grouping markers
├── data/
│   ├── providers.json      the finished data, the app reads only this file and catalog.json
│   ├── catalog.json        cities, categories and services, the filters are built from it
│   ├── queries.json        the search queries that are sent to Serper
│   ├── skim.md, prompt.md  the two prompts for the AI that checks the websites
│   └── *.csv, ...          the tables behind it, see "Check the data"
├── pipeline/               collects the data, not needed to run the app
│   ├── run.py              runs steps 1 to 5 for one city, also for a new one
│   ├── search.py           1. finds websites with Serper
│   ├── crawl.py            2. saves the text of these websites
│   ├── third_party.py      3. saves booking portal profiles and Google reviews
│   ├── verify.py           4. lets the AI read the texts and decide, checks its quotes
│   ├── regex_filter.py     sorts out websites for verify.py with regular expressions
│   ├── verify_regex.py     4. without the AI: decides with regular expressions
│   ├── build_data.py       5. checks all quotes again, adds coordinates, writes providers.json
│   └── test_pipeline.py    tests
├── search/<city>/          the unchanged answers from Serper, one file per request
├── pages/<city>/           the saved texts, one file per website, plus profiles and reviews
├── answers/<city>/         the answers of the AI from verify.py, one file per website
├── docs/                   pictures for this README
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

### Data format

- It holds all the information above.
- It can be extended with new fields and new categories.
- It works for an API.

## Solution

The hardest part is the data: there is no central list of such providers. So the work has two main steps:

1. **[Collect the data](#collect-the-data):** find the websites of possible providers and save their texts.
2. **[Check the data](#check-the-data):** read these texts and decide whether a provider really offers the service.

This is the way from the name of a city to the map. The tools are in blue:

<p align="center">
  <img src="docs/pipeline.svg" alt="Pipeline: Serper finds websites for a city. The texts of websites and booking portals and the Google reviews from Serper are saved. Regular expressions filter them and Claude Opus 5.6 decides: yes, unconfirmed or no. Yes and unconfirmed get coordinates from OpenStreetMap and go into the map app, built with Flask, Leaflet and OpenStreetMap.">
</p>

### Collect the data

I use [Serper](https://serper.dev/signup) to find possible providers. It is an API that returns the results of Google Search, Google Maps and Google reviews as data.

**What is searched?** All queries are in [`data/queries.json`](data/queries.json). `search.py` fills in the city and the local word for a referral and sends 23 queries for each city: 8 to Google Maps, each at 5 points of the city, and 15 to Google Search, 2 result pages each.

**What comes back?** The unchanged answers are in [`search/`](search/), one file per request. The Google reviews are in `search/<city>/reviews/`.

**Which cities?** Berlin, Hamburg, Munich and Hanover (Germany), Vienna and Salzburg (Austria), Zurich and Bern (Switzerland), each with its surroundings.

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

### Check the data

The data is quite small and consists of normal text, and every website words its offer differently. Fixed rules or keywords would misunderstand many sentences, so an AI (Claude Opus 5.6) reads the saved texts. It does two things.

#### 1. Collect the details

The AI looks for the facts that matter to a customer:

- Do you need a referral or a medical reason?
- Can you pay for it yourself, and what does it cost?
- What is included, for example visceral fat, thyroid or iron?

If the website says nothing about a referral or a price, the app says so.

#### 2. Decide: yes, no or unconfirmed

| | DEXA body composition scan | Blood test for self-payers |
|---|---|---|
| **Yes** (shown in the app), if all of this is true | <ul><li>It names DEXA (or DXA) and body fat, muscle or body composition.</li><li>You can pay for it yourself.</li><li>The address of the scan is known.</li></ul> | <ul><li>You can order the test yourself, without a referral or a doctor's decision.</li><li>You can pay for it yourself.</li><li>It is sold on its own.</li><li>The address of the blood draw is known.</li></ul> |
| **Unconfirmed** (hidden until you switch it on): one point is open that a phone call could answer, for example | <ul><li>It does not say how body fat is measured.</li><li>It says nothing about self-payers.</li><li>The scan is only sold as an extra to another examination.</li><li>It is not clear where the device is.</li></ul> | <ul><li>It is not clear whether you must see a doctor first.</li><li>Only a doctor gets the result.</li><li>It is fully booked, with no new dates.</li></ul> |
| **No** (not in the app), for example | <ul><li>Only bone density is measured.</li><li>Another method is used, such as BIA, InBody or MRI.</li><li>It is only done when medically needed.</li></ul> | <ul><li>A referral is required.</li><li>The test is only part of a check-up.</li><li>It is only for patients of the health insurance.</li><li>There is only a test kit by post.</li></ul> |

#### How it runs

Most websites are a "no", and it would be expensive if the AI read all of them completely. So `verify.py` works in three steps and stops as soon as a website is clearly a "no":

| Step | Done by | What is read | Result |
|---|---|---|---|
| 1. Filter | regular expressions in [`regex_filter.py`](pipeline/regex_filter.py) | all saved texts | **No** if no page has a word such as "DEXA", "Körperfett" or "Bluttest". All others go to step 2. |
| 2. Skim | AI with the prompt [`skim.md`](data/skim.md) | only the sentences around these words | **No** if both services are clearly ruled out, for example "Blutabnahme nur mit Überweisung" (blood is only taken with a referral). All others go to step 3. |
| 3. Read | AI with the prompt [`prompt.md`](data/prompt.md) | all saved texts | **Yes, unconfirmed or no**, with the details and a quote for each claim. |

After step 3, the script searches every quote word for word on the saved page.

#### Where the results are saved

`verify.py` saves each answer in `answers/<city>/<website>.json` and writes four tables from these files. Nobody edits them by hand.

| File in `data/` | Written by | Content |
|---|---|---|
| `review.csv` | `verify.py` | the decision for every website that was found, also "no", with the reason |
| `providers_base.csv` | `verify.py` | the providers in the app: address, status, referral, price and the quote that proves it |
| `features.csv` | `verify.py` | the single services, each with its quote |
| `translations.csv` | `verify.py` | prices, hints and reasons in English and Vietnamese, the other tables are in German |
| `providers.json` | `build_data.py` | the finished data for the app, made from these tables. Every quote is checked once more. |

These files help with the work:

| File in `data/` | Content |
|---|---|
| `candidates.csv` | the websites that `search.py` found, with the query that found them |
| `third_parties.txt` | portals, magazines and shops that are not providers |
| `geocache.json` | coordinates that `build_data.py` has already looked up |
| `regex_rules.json` | the points for `verify_regex.py`, see [Without Claude Code](#without-claude-code) |

### Data structure

The finished data is in two JSON files. A database is not needed for this amount of data, and in Git you can see every change.

- [`data/providers.json`](data/providers.json) has one entry for each address. An address with a DEXA scan and a blood test has two entries.
- [`data/catalog.json`](data/catalog.json) has the cities, categories and services, with their names in three languages.

This is one entry of `providers.json`. It is shortened, `…` stands for left out text:

```jsonc
{
  "id": "vault-personal-training-zuerich",
  "name": "VAULT Personal Training Zürich",
  "provider": "VAULT Personal Training Zürich",  // the same for all addresses of a chain
  "region": "zuerich",                           // id of a city in catalog.json
  "address": {"street": "Brandschenkestrasse 150", "postcode": "8002", "city": "Zürich", "country": "CH"},
  "location": {"lat": 47.364738, "lng": 8.525059},
  "contact": {"phone": "+41 78 337 73 77", "website": "https://vaulttraining.ch/"},
  "services": [
    {
      "category": "dexa",                        // dexa or blood, id of a category in catalog.json
      "type": "body_composition",                // body_composition or blood_test_self_pay
      "status": "confirmed",                     // confirmed or unconfirmed, then with a status_reason
      "self_pay": "yes",                         // yes or unclear
      "referral_needed": "not_mentioned",        // yes, no or not_mentioned
      "medical_reason_needed": "personal",       // only for DEXA; personal: a reason such as training is enough
      "price": {"text": {"en": "CHF 235 per scan, …", "de": "…", "vi": "…"}, "from": 235.0, "currency": "CHF"},
      "features": [                              // the single services, each with its quote
        {"id": "bone_density", "quote": "Bone density … Measured, whole body", "url": "https://vaulttraining.ch/…"}
      ],
      "evidence": {                              // the quote that proves the offer
        "quote": "It is a dual-energy X-ray absorptiometry scan. … the software separates fat from lean tissue …",
        "url": "https://vaulttraining.ch/…",
        "words": ["dual-energy X-ray absorptiometry", "fat", "lean tissue"],  // marked in the app
        "source": "website"                      // website, profile (booking portal) or review
      }
    }
  ],
  "hint": {"en": "A short form with a personal reason is needed before the scan, …", "de": "…", "vi": "…"},
  "checked_on": "2026-12-26",
  "checked_by": "Claude Opus 5.6"                // or regular expressions
}
```

**Why is it built like this?**

- **Unknown is not "no".** If a website says nothing about a referral, the value is `not_mentioned`.
- **Every offer has its proof.** The quote and its address are saved next to the offer, so everybody can check it.
- **`services` is a list.** Today each entry has one service, but the format and the API also allow several.

**How can it be extended?**

- **New service**, for example another blood value: add one line to `catalog.json`. The filter in the app and the prompt for the AI use this list. Then the AI must read the websites again.
- **New category**, for example an ECG: add it to `catalog.json`, `queries.json` and the two prompts. The format stays the same, but `regex_filter.py`, `verify.py`, `build_data.py` and the colours in the app need small changes, because they name the two categories.
- **New field**, for example opening hours: add it to the entry. The app ignores fields that it does not know.

**API:** the app gets its data from these addresses, and other programs can use them too:

| Address | Answer |
|---|---|
| `/api/catalog` | cities, categories and services |
| `/api/providers` | all entries |
| `/api/providers?region=wien&category=dexa&status=confirmed` | only the entries that fit. `feature=thyroid` also works, more than once if needed. |
| `/api/providers/<id>` | one entry |

## Features

**Filter by city, category, referral and single services.** The number on each category is the number of addresses. In this example, only blood labs in Zurich that test the thyroid are left. Unconfirmed providers are hidden at first. If you switch them on, their markers are striped, also a number that contains one of them.

<p align="center">
  <img src="docs/screenshots/filters.jpg" width="640" alt="Filters for blood labs in Zurich, with the thyroid test selected and unconfirmed providers shown as striped markers">
</p>

**See the details and the proof.** Click a marker or a list entry for phone, website, price and referral, for DEXA also whether a medical reason is needed. For DEXA, the app shows the sentence that names both DEXA and body fat or muscle. The source link highlights the words on the website, if the browser supports it and the text is not in a closed part of the page. Quotes stay in the original language.

<p align="center">
  <img src="docs/screenshots/dexa-details.jpg" width="640" alt="Details of a DEXA provider in Vienna, with the words DEXA and Körperfett marked in the quote">
</p>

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

<p align="center">
  <img src="docs/screenshots/phone.jpg" width="560" alt="The app on a phone: list in light mode, details in dark mode">
</p>

**Choose language and colours.** The app is available in English, German and Vietnamese, in light or dark mode. A marker with two colours stands for DEXA providers and blood labs close together.

## Results

**109 providers with 213 addresses**, of which 63 providers with 157 addresses are confirmed. The table shows providers / addresses. A chain counts as one provider.

| Region | DEXA confirmed | DEXA unconfirmed | Blood confirmed | Blood unconfirmed |
|---|---|---|---|---|
| Berlin with Potsdam | 1 / 1 | 4 / 4 | 15 / 39 | 5 / 5 |
| Hamburg and surroundings | 0 | 6 / 6 | 15 / 25 | 10 / 10 |
| Munich | 0 | 0 | 10 / 20 | 2 / 2 |
| Hanover and surroundings | 1 / 1 | 0 | 3 / 3 | 2 / 3 |
| Vienna with Baden and Tulln | 5 / 5 | 2 / 2 | 9 / 34 | 3 / 3 |
| Salzburg with Koppl | 0 | 1 / 1 | 1 / 1 | 3 / 4 |
| Zurich and surroundings | 2 / 2 | 8 / 8 | 13 / 24 | 4 / 5 |
| Bern | 0 | 1 / 1 | 2 / 2 | 2 / 2 |
| **total** | **9 / 9** | **21 / 22** | **54 / 148** | **29 / 34** |

## Run the pipeline

The app already has its data. You only need the pipeline to add a city.

### Before the first run

1. **Serper key (required).** A free account on [serper.dev](https://serper.dev/signup) has enough credits for several cities. On the first run, the terminal asks for the key and creates the file `.env` with it. The app does the same in the window for adding a city. Git ignores this file.
2. **Claude Code (optional).** If it is installed and logged in, Claude Opus checks the websites. Otherwise regular expressions do it, see [Without Claude Code](#without-claude-code).

### One command for everything

```text
uv run pipeline/run.py <city> [--opus | --regex]
```

| Argument | Description |
|---|---|
| `<city>` | Name of a city in Germany, Austria or Switzerland, for example `wien`. |
| `--opus` | Checks the websites with Claude Opus. Exits with an error if Claude Code is not available. |
| `--regex` | Checks the websites with regular expressions. Free and faster, but less accurate. |

**Default:** Claude Opus if Claude Code is installed and logged in, otherwise regular expressions. An interrupted run continues where it stopped when you start the same command again.

### The single steps

The command above runs these five steps. You can also start one of them alone:

```bash
uv run pipeline/search.py wien             # 1. find websites, about 150 Serper credits, a second run is free
uv run pipeline/crawl.py pages wien        # 2. save their pages
uv run pipeline/third_party.py pages wien  # 3. save booking profiles (free) and Google reviews (1 credit per place)
uv run pipeline/verify.py pages wien       # 4. decide which providers fit, with the options --opus and --regex from above
uv run pipeline/build_data.py pages        # 5. check all quotes and write data/providers.json
```

### Add another city

Any city in Germany, Austria or Switzerland works. There are two ways.

**In the terminal:** start `run.py` with the name of the new city, in German or English:

```bash
uv run pipeline/run.py köln
```

1. The script asks for the Serper key if none is saved.
2. It finds the position of the city on OpenStreetMap and adds the city to `data/catalog.json`.
3. It runs the five steps. This takes some minutes, with Opus also more than an hour.
4. Reload the app in the browser. The new city is in the list.

**In the app:** click the **+** next to the city. The window asks for the Serper key if none is saved, then for the city, and then whether Claude Opus or regular expressions check the websites. Without Claude Code, only regular expressions can be chosen. This works only on the computer that runs the app, and not with Docker.

<p align="center">
  <img src="docs/screenshots/add-city.jpg" width="640" alt="The window for adding a city: Serper key, name of the city, and the choice between Claude Opus and regular expressions">
</p>

### Without Claude Code

If Claude Opus is not used, regular expressions decide which providers are shown (`verify_regex.py`). They look for typical phrases, such as "ohne Überweisung" (without a referral) next to "Blutabnahme" (blood draw), and give points for them. The points were learned from the decisions of Opus.

**How much does it differ from Opus?** For this test, each city was judged with points from the other seven cities only, as if it was new. The numbers count websites that are shown in the app, confirmed or unconfirmed:

| | Opus shows | Regex shows | Both | Missed by regex | Only regex |
|---|---|---|---|---|---|
| Blood test | 103 | 131 | 71 | 32 | 60 |
| DEXA | 32 | 38 | 12 | 20 | 26 |
| **total** | **135** | **169** | **83** | **52** | **86** |
| only Hamburg | 31 | 16 | 10 | 21 | 6 |

So the regular expressions find **61%** of the providers that Opus shows, and Opus does not show **51%** of their results. For DEXA they are much worse than for blood tests. They count words and do not understand a sentence, so they also show magazines that only write about these tests. Use them for a first overview, and Opus for reliable data. The app marks each result of the regular expressions.

## With more time

**Ask the providers.** All information comes from the internet. Only the providers themselves can say whether it is 100% correct. I would send each of them an email with its entry and ask for a correction, first the unconfirmed ones. For this, the data needs two new fields: the email address and the date of the answer.

**Measure how often the AI is right.** So far I only compared the regular expressions with Claude Opus, not Claude Opus with the truth. I would check about 50 websites by hand, some of each decision (yes, unconfirmed, no), and count how many decisions of the AI are correct.

**Keep the data up to date.** Prices and offers change. I would save the pages again regularly, for example once a month, and let the AI read only the websites that have changed.

**Use a database for all of Germany, Austria and Switzerland.** Now the server reads the whole `providers.json` for each request. This is fine for 213 entries, but not for many thousands. With a database such as PostgreSQL, the server would only load the entries it needs, for example those in the visible part of the map. The format of the entries can stay the same.

## Contact

**Anh Khoa Pham**

- Email: [pham.anhkhoa1215@gmail.com](mailto:pham.anhkhoa1215@gmail.com)
- LinkedIn: [linkedin.com/in/khoa-pham-anh](https://www.linkedin.com/in/khoa-pham-anh/)
