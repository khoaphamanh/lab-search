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
│   └── *.csv, ...          the tables behind it, see "Run the pipeline"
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
├── docs/screenshots/       pictures for this README
├── .env                    empty template for the Serper key, the real key is saved in .env.local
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

### Data verification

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

`verify.py` saves each answer in `answers/<city>/<website>.json` and writes the first three tables from these files. Nobody edits them by hand.

| File in `data/` | Content |
|---|---|
| `review.csv` | the decision for every website that was found, also "no", with the reason |
| `providers_base.csv` | the providers in the app: address, status, referral, price and the quote that proves it |
| `features.csv` | the single services, each with its quote |
| `providers.json` | the finished data for the app. `build_data.py` writes it from these tables and checks every quote once more |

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

The app already has its data. Run the pipeline only to add a city or to collect the data again.

### Before the first run

1. **Serper key (required).** A free account on [serper.dev](https://serper.dev/signup) has enough credits for several cities. You do not have to prepare a file: if no key is saved, the pipeline asks for it in the terminal, and the app asks for it in the window for adding a city. Both save it in `.env.local`, which git ignores. The file `.env` is only an empty template, do not write your key into it, because it is in git.
2. **Claude Code (optional).** If it is installed and logged in, Claude Opus checks the websites. Otherwise regular expressions do it, see [Without Claude Code](#without-claude-code).

### One command for everything

```bash
uv run pipeline/run.py wien
```

| Option | Meaning |
|---|---|
| `--opus` | Claude Opus checks the websites. This is the default if Claude Code is ready. |
| `--regex` | Regular expressions check the websites, also if Claude Code is ready. |

If a run stops, start the same command again. It skips everything that is already saved. For fresh data, delete the folders of the city in `search/` and `pages/` first.

### The single steps

`run.py` runs these five steps one after another. You can also start each one alone, for a city that is already in `data/catalog.json`. `pages` is the folder with the saved texts. Parts in `[ ]` are optional, and `--help` after a command explains it in the terminal.

**1. Find websites.** Sends the queries to Serper and saves the answers in `search/<city>/`. This costs about 150 credits per city, a second run is free.

```bash
uv run pipeline/search.py wien
```

**2. Save their pages.** Downloads the relevant pages of each website that is not saved yet.

```bash
uv run pipeline/crawl.py pages wien [website ...]
```

- `website ...`: download only these websites, also if they are already saved, for example `dzmed22.at`.

**3. Save booking profiles and reviews.** Profiles are free, Google reviews cost 1 credit per place.

```bash
uv run pipeline/third_party.py pages wien
```

**4. Decide which providers fit.** Claude Opus reads every website that has no decision yet.

```bash
uv run pipeline/verify.py pages wien [website ... | all] [--full]
```

- `website ...`: read only these websites again. The new answer replaces the old one.
- `all`: read all websites of the city again.
- `--full`: skip the filter and the skim, so Opus reads all texts. Use it for a website that was sorted out by mistake.

Without Claude Code, use `uv run pipeline/verify_regex.py pages wien`. It has no options.

**5. Write the data of the app.** Checks every quote again and writes `data/providers.json` for all cities.

```bash
uv run pipeline/build_data.py pages
```

### Add another city

Any city in Germany, Austria or Switzerland works. There are two ways.

**In the terminal:** start `run.py` with the name of the new city, in German or English:

```bash
uv run pipeline/run.py köln            # Claude Opus if it is ready, otherwise regular expressions
uv run pipeline/run.py köln --regex    # always regular expressions
```

1. The script asks for the Serper key if none is saved.
2. It finds the position of the city on OpenStreetMap and adds the city to `data/catalog.json`.
3. It runs the five steps. This takes some minutes, with Opus also more than an hour.
4. Reload the app in the browser. The new city is in the list.

A chain that is already in the data can also have a branch in the new city, `search.py` looks for that by itself. The other way round, run an older city again to find branches of chains that came with the new city.

**In the app:** click the **+** next to the city. The window asks for the Serper key if none is saved, then for the city, and then whether Claude Opus or regular expressions check the websites. Without Claude Code, only regular expressions can be chosen. This works only on the computer that runs the app, and not with Docker.

<p align="center">
  <img src="docs/screenshots/add-city.jpg" width="640" alt="The window for adding a city: Serper key, name of the city, and the choice between Claude Opus and regular expressions">
</p>

### Without Claude Code

`verify_regex.py` replaces step 4. It looks for phrases that Opus often used as a proof, such as "ohne Überweisung" (without a referral) next to "Blutabnahme" (blood draw). Each phrase gives points, and enough points mean that the provider is shown. The points are calculated from the decisions of Opus in `data/review.csv`.

**How much does it differ from Opus?** For this test, each city was judged with points from the other seven cities only, as if it was new. The numbers count websites that are shown in the app, confirmed or unconfirmed:

| | Opus shows | Regex shows | Both | Missed by regex | Only regex |
|---|---|---|---|---|---|
| Blood test | 103 | 131 | 71 | 32 | 60 |
| DEXA | 32 | 38 | 12 | 20 | 26 |
| **total** | **135** | **169** | **83** | **52** | **86** |
| only Hamburg | 31 | 16 | 10 | 21 | 6 |

So the regular expressions find **61%** of the providers that Opus shows, and Opus does not show **51%** of their results. For DEXA they are much worse than for blood tests. They count words and do not understand a sentence, so they also show magazines that only write about these tests. Use them for a first overview, and Opus for reliable data. The app marks each result of the regular expressions.

```bash
uv run pipeline/verify_regex.py test    # compare with Opus again
uv run pipeline/verify_regex.py learn   # calculate the points again, for example after Opus has checked a new city
```

### Other data files

The most important tables are explained under [Data verification](#where-the-results-are-saved). The other files:

| File in `data/` | Content |
|---|---|
| `candidates.csv` | websites from the search, with the query that found them |
| `translations.csv` | prices, hints and reasons in English and Vietnamese, the base table is in German |
| `regex_rules.json` | the points for `verify_regex.py` |
| `third_parties.txt` | portals, magazines and shops that are not providers |
| `geocache.json` | saved coordinates |

## Check the code

```bash
uv run pipeline/test_pipeline.py   # reading pages, quotes, sources, answers of the AI
uv run ruff check .                # errors and style
uv run ruff format .               # formatting
uv run ty check                    # types
```
