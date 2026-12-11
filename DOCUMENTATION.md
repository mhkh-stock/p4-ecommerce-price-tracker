# P4 — E-commerce Price Tracker: Full Documentation

I am Muhammad Hashir. This document explains my price tracker project in full detail. It covers the
problem, the data, the code, the database, the checks, and the honest limits.

The short README in this repo gives the quick summary. This file gives the complete detail behind
it.

## 1. Overview

I built a price tracker for online shops.

It visits a shop catalogue. It reads every product and its price. It stores each price in a database
with the date it was seen. It then builds an Excel sheet that compares all the products.

The main value is history. A normal price list only shows today. My tracker keeps every run. So the
next run can answer a better question: what changed since last time?

For this sample, I pointed the tracker at books.toscrape.com. That site is built for scraping
practice. It is a public demo catalogue of books.

I scraped the full catalogue twice:

- First snapshot: 31 October 2026.
- Second snapshot: 7 November 2026.

Each snapshot holds 1,000 books. The books sit in 50 categories. Both snapshots are stored in one
SQLite database.

From the latest snapshot, I built an Excel comparison sheet. I also built a change report that
compares the two snapshots.

This is a SAMPLE delivery. The data comes from a practice site. It is not a real client's competitor
data. No real shop's prices are claimed anywhere in this project.

For a real client order, the same method points at the competitor pages the client asks me to
monitor. That only happens with permission, and only on public pages. Sites that forbid scraping, or
pages behind a login, are never part of this service.

## 2. Business problem

A shop owner wants to know what competitors charge.

Checking by hand does not work well. A person checks a handful of products, once, and writes the
prices in a notebook or a sheet. Next week, nobody remembers the old prices. So the shop cannot tell
if a competitor raised a price, dropped a price, or ran out of stock.

The business question behind this project is simple:

> What are my competitors charging, and what changed since last time?

There are really three questions inside that one:

1. What is the full price list right now?
2. Which products are cheapest and most expensive?
3. What moved since the last check?

A single spreadsheet answers the first two questions for one day. It cannot answer the third
question. For that, the prices must be stored with dates, and the runs must be compared.

That is why I designed this project around dated snapshots. Every run adds a new dated set of
prices. Old runs are never overwritten. The change report is then a simple comparison between two
dates.

Stock status matters too. When a competitor's product goes out of stock, a price move often follows.
So I store availability with every snapshot, not just the price.

## 3. What it delivers

This project delivers five things.

First, the Excel comparison sheet: `outputs/price-comparison_SAMPLE.xlsx`.

It has two sheets:

- `Comparison` — all 1,000 books from the latest snapshot.
  Columns: Category, Title, Price (£), Rating (1–5),
  Availability, Product URL. Rows are sorted by category, then
  by price from low to high. Filters are on, and the header row
  is frozen.
- `Summary` — seven headline numbers as live Excel formulas.
  Books tracked, categories, cheapest price, most expensive
  price, average price, 5-star books, and in-stock books.
  If a user edits a price, the summary moves with it.

Second, the price-history database: `data/processed/price_history.db`.

It is a SQLite file with two tables, `books` and `price_snapshots`. This file is local-only. It is
not uploaded to this repo. The schema and the scripts reproduce it, and the Excel sheet carries the
snapshot numbers.

Third, the change report: `outputs/price-changes.md`.

It compares the two latest snapshots. It lists price moves, new products, removed products,
availability changes, and category average moves. For the two sample snapshots, every count is zero,
because the practice catalogue's prices are static. I explain that honestly in the Results section.

Fourth, the plain-English price report: `outputs/price-report.md`.

It gives the headline numbers and what they mean, in short sentences a shop owner can read in one
minute.

Fifth, the reproducible code in `src/`:

- `src/scrape_prices.py` — the scraper.
- `src/build_excel.py` — builds the Excel sheet from the database.
- `src/diff_snapshots.py` — builds the change report.
- `src/checks.py` — 11 data-quality checks as code.

There is also `PACKAGE-NOTE.md`. It describes how I package this work as a service: three tiers,
what each tier includes, and what the buyer sends me. It is part of the repo, but it is not part of
the pipeline.

## 4. Data

The data source is books.toscrape.com. It is a public site built for scraping practice. I scraped
only its public catalogue pages. No login was used. No form was submitted.

The scrape was polite:

- One request at a time.
- A 0.25 second delay between requests.
- A clearly labelled User-Agent:
  `HashirPortfolioDemo/1.0 (price-tracker sample; practice-site only)`.
- A failed request is retried once, after a 1 second pause.

What I collect for each book:

- Title.
- Category.
- Price in pounds (GBP).
- Star rating, from 1 to 5.
- Availability text, for example "In stock".
- The product page URL.

The catalogue holds 1,000 books in 50 categories. I scraped category by category, following each
category's pages until there was no next page.

Snapshot facts:

| Item | Value |
|---|---|
| Snapshot dates | 2026-10-31 and 2026-11-07 |
| Books per snapshot | 1,000 |
| Total snapshot rows | 2,000 |
| Categories | 50 |
| Price range | £10.00 to £59.99 |
| Average price | £35.07 |
| In stock | 1,000 of 1,000 |

All of this is SAMPLE data. The titles, prices, and ratings belong to the demo catalogue. They
describe the practice site, not a real market.

The data dictionary is in `data/README.md`. It defines every column of both database tables and both
Excel sheets.

There is no raw CSV in this project. The scrape writes straight into the database. The database is
the raw store, and nothing is hidden between the scrape and the sheet.

## 5. Architecture / pipeline

The pipeline has four steps. Each step is one script.

Step 1 — Scrape. `src/scrape_prices.py` reads the category index page. It finds the 50 category
links in the sidebar. Then it visits each category page by page and reads every product card. It
deduplicates by product URL. Finally, it writes the books and a dated snapshot into the SQLite
database.

The scraper uses only the Python standard library. It uses `urllib` to fetch pages and `html.parser`
to read them. It needs no pip installs. That makes it easy to run anywhere Python runs.

Step 2 — Store. The database keeps one row per book and one row per book per snapshot date. The
schema is in `sql/schema.sql`. A run on a new date adds a new snapshot. A re-run on the same date
refreshes that day's snapshot only. History is never lost.

Step 3 — Build the sheet. `src/build_excel.py` reads the latest snapshot from the database and
writes the Excel workbook. It uses the openpyxl library, pinned in `requirements.txt` as
`openpyxl==3.1.2`.

Step 4 — Compare and check. `src/diff_snapshots.py` compares the two latest snapshots and writes
`outputs/price-changes.md`. `src/checks.py` runs 11 checks over the database and the Excel file, and
exits with an error code if any check fails.

The flow looks like this:

```text
books.toscrape.com (public catalogue)
        |
        v
src/scrape_prices.py  (polite scrape, 0.25s delay)
        |
        v
data/processed/price_history.db  (SQLite, local-only)
        |
        +--> src/build_excel.py    --> outputs/price-comparison_SAMPLE.xlsx
        +--> src/diff_snapshots.py --> outputs/price-changes.md
        +--> src/checks.py         --> 11 checks, pass or fail
```

Every script finds the project root from its own file path. So the scripts work from the project
folder without hard-coded paths on my machine.

## 6. Database design

The database is SQLite. The schema is short and deliberate. It lives in `sql/schema.sql`.

Table 1: `books` — one row per product ever seen.

| Column | Type | Meaning |
|---|---|---|
| `book_url` | TEXT, primary key | Product page URL. It is the identity of the product. |
| `title` | TEXT, not null | Product title as listed. |
| `category` | TEXT, not null | One of the site's 50 categories. |
| `first_seen` | TEXT, not null | First snapshot date this product appeared on. |

Table 2: `price_snapshots` — one row per product per run date.

| Column | Type | Meaning |
|---|---|---|
| `snapshot_date` | TEXT, part of primary key | Run date, in `YYYY-MM-DD` form. |
| `book_url` | TEXT, part of primary key | Product URL. It references `books`. |
| `price_gbp` | REAL, not null, must be above 0 | Listed price in pounds. |
| `rating` | INTEGER, 1 to 5 | Star rating as listed. |
| `availability` | TEXT | Availability text as listed. |

The design separates slow facts from dated facts. A book's title and category rarely change, so they
live once in `books`. Price, rating, and availability can change on any run, so they live in
`price_snapshots` with a date.

The combined primary key, (`snapshot_date`, `book_url`), makes duplicates impossible. One product
can have only one price on one date.

When the scraper runs, it inserts each book with an upsert. If the URL already exists, the title and
category are refreshed, but `first_seen` keeps its original date. The snapshot row uses insert-or-
replace, so re-running on the same day refreshes that day instead of failing.

The database file itself is not in this repo. Database files are kept local. The `.gitignore` file
states this clearly. Anyone can rebuild the database by running the scraper, and the Excel sheet in
the repo already carries the sample snapshot's numbers.

## 7. Transformation & analysis logic

This project has no heavy modelling. The logic is careful extraction, clean storage, and honest
comparison. Here is exactly what the code does.

Finding categories. The category parser reads the sidebar links on the index page. A link counts as
a category when its address contains `/books/` and ends with `index.html`. The link text is the
category name. The plain "Books" link is skipped, because it is the parent of all categories, not a
category itself.

Reading a product card. Each book sits in a product card on the page. From each card, the parser
takes:

- The title and product URL from the title link.
- The price from the price element. The pound sign is removed
  and the rest is converted to a number.
- The rating from the star-rating class. The site writes ratings
  as words, so the code maps One to 1, Two to 2, Three to 3,
  Four to 4, and Five to 5.
- The availability text from the stock element.

A card is only kept if it has a price. That rule stops a broken or half-loaded card from entering
the database with no price.

Following pages. After each category page, the scraper checks for a "next" marker in the page. If it
exists, the scraper builds the next page address and continues. If not, the category is done. This
is how all 1,000 books are reached, not just the first page of each category.

Deduplication. Before writing, the scraper removes duplicate URLs. A book should appear in exactly
one category, but the code does not trust that. The first copy wins.

Building the sheet. The Excel builder queries the latest snapshot only. It filters on the maximum
snapshot date. This filter matters. Without it, two snapshots would list every book twice, once per
date. That bug was caught in my November 2026 review week and fixed. The rows are sorted by
category, then by price. The Summary sheet uses live formulas over the Comparison sheet: COUNTA for
books tracked, a SUMPRODUCT and COUNTIF pair for the category count, MIN, MAX, AVERAGE, and COUNTIF
for the 5-star and in-stock counts.

Comparing snapshots. The diff script is read-only. It never writes to the database. It takes the two
most recent snapshot dates and runs five comparisons:

1. Price moves — same book in both snapshots, different price.
   Sorted by the size of the change, biggest first. Split into
   moves up and moves down.
2. New products — in the new snapshot, not in the old one.
3. Removed products — in the old snapshot, not in the new one.
4. Availability changes — same book, different stock text.
5. Category average moves — categories whose average price
   changed between the two dates.

Each list in the report is capped at 100 rows, with a note if there are more. If only one snapshot
date exists, the script prints a clear message and writes nothing. There is nothing honest to
compare yet.

## 8. Outputs

Output 1: `outputs/price-comparison_SAMPLE.xlsx`. This is the main deliverable, and it is committed
in this repo.

- `Comparison` sheet: 1,001 rows including the header. That is
  1,000 books plus the header row. Six columns: Category, Title,
  Price (£), Rating (1–5), Availability, Product URL.
- `Summary` sheet: the snapshot date, 2026-11-07, and seven
  metrics as live formulas over the Comparison sheet.

The first data row, after sorting by category then price, is in the Academic category: "Logan Kade
(Fallen Crest High #5.5)" at £13.12, rated 2 stars, in stock.

Output 2: `outputs/price-report.md`. The plain-English report. It gives the headline numbers: 1,000
books, 50 categories, £10.00 to £59.99, average £35.07, the rating spread, and 1,000 of 1,000 in
stock.

Output 3: `outputs/price-changes.md`. The change report for 2026-10-31 to 2026-11-07. Every count is
zero: 0 price moves, 0 new products, 0 removed products, 0 availability changes, 0 category average
moves. Each section says "None."

Output 4: the local database, `data/processed/price_history.db`. It holds 1,000 book rows and 2,000
snapshot rows. It is not in this repo, as explained in the Database design section.

The word SAMPLE stays on the Excel file name and in the reports. That label is deliberate. The
tracker template is the product. The demo shop's data is only the proof that it works.

## 9. Data-quality checks

`src/checks.py` holds 11 checks as code. I run it before any delivery. It prints PASS or FAIL for
each check, with the actual value and the expected value. It exits with a non-zero code if any check
fails.

Checks 1 to 10 cover the database:

1. Books equal 1,000.
2. Snapshot rows equal 2,000. That is 1,000 books times
   2 snapshot dates.
3. Exactly two snapshot dates exist.
4. Every snapshot date holds exactly 1,000 rows.
5. Categories equal 50.
6. No null or zero prices.
7. No missing ratings, and every rating is between 1 and 5.
8. Every snapshot row has a matching book row. No orphans.
9. Every book URL is a catalogue URL. It must contain
   `/catalogue/`.
10. No duplicate book URLs.

Check 11 covers the Excel deliverable:

11. The Comparison sheet holds exactly 1,000 data rows, and the
    date on the Summary sheet equals the latest snapshot date in
    the database.

Check 11 exists because of a real bug. The sheet was once rebuilt without the latest-date filter, so
every book appeared twice. The database checks alone could not see that. The Excel check can, and
now it guards every rebuild.

On the sample data, all 11 checks pass. The exact run output is listed in the Results section.

One honest note about the checks: they are written for this sample. They expect exactly 1,000 books
and exactly two snapshot dates. A fresh clone that scrapes only once will fail checks 2, 3, and 4,
because only one snapshot date exists. That failure is correct behaviour for this sample, not a code
bug. For a real client, I adjust the expected counts to that client's catalogue.

## 10. How to run / reproduce

From a fresh clone of this repo, five steps:

1. Install the one dependency: `pip install -r requirements.txt`.
   That installs openpyxl 3.1.2, used by the Excel builder and
   the checks. The scraper itself needs only Python 3.
2. Scrape a snapshot: `python3 src/scrape_prices.py`. This
   creates `data/processed/price_history.db` and fills it with
   today's dated snapshot. It needs an internet connection and
   takes a few minutes, because requests are spaced 0.25 seconds
   apart on purpose.
3. Build the sheet: `python3 src/build_excel.py`. This writes
   `outputs/price-comparison_SAMPLE.xlsx` from the latest
   snapshot.
4. On a later day, scrape again with step 2, then run
   `python3 src/diff_snapshots.py`. With two snapshot dates, it
   writes `outputs/price-changes.md`. With only one date, it
   prints a message and writes nothing.
5. Check the data: `python3 src/checks.py`. Note the honest
   limit from the checks section: the expected counts match the
   shipped sample, so a single fresh scrape will not pass checks
   2, 3, and 4 until a second dated snapshot exists, and the
   catalogue still holds 1,000 books in 50 categories.

If you only want the deliverable, open `outputs/price-comparison_SAMPLE.xlsx`. It is already in the
repo. No install and no scrape are needed for that.

## 11. Results

Here are the verified results from the two sample snapshots. I recomputed each number from the
database and the Excel file.

Catalogue coverage:

- 1,000 books tracked.
- 50 categories.
- Two snapshot dates: 2026-10-31 and 2026-11-07.
- 1,000 rows on each date. 2,000 snapshot rows in total.
- Every book was first seen on 2026-10-31.

Prices, identical on both dates:

- Cheapest: £10.00 — "An Abundance of Katherines".
- Most expensive: £59.99 — "The Perfect Play (Play by Play #1)".
- Average: £35.07.

Ratings, latest snapshot:

- 1 star: 226 books.
- 2 stars: 196 books.
- 3 stars: 203 books.
- 4 stars: 179 books.
- 5 stars: 196 books.

The ratings are spread fairly evenly. They are not pushed upward. In this demo catalogue, rating
alone does not predict price. That is why the sheet keeps price and rating side by side.

Availability: 1,000 of 1,000 books in stock, on both dates. That is normal for a demo catalogue. On
a real competitor site, an item going out of stock is useful signal, which is why the tracker stores
it per snapshot.

Change report, 2026-10-31 to 2026-11-07:

- Price moves: 0. Zero up, zero down.
- New products: 0.
- Removed products: 0.
- Availability changes: 0.
- Category average moves: 0.

That zero result is the honest result. The practice catalogue's prices are static, so nothing moved.
The value proven here is that the full diff pipeline runs end to end and reports "no change"
correctly, instead of inventing movement.

Checks run: `python3 src/checks.py` passes all 11 checks. Books 1,000, snapshots 2,000, two dates,
1,000 rows per date, 50 categories, no null or zero prices, no missing ratings, no orphan snapshot
rows, all URLs are catalogue URLs, no duplicate URLs, and the Excel sheet holds 1,000 rows dated
2026-11-07, matching the latest snapshot.

I also reopened the Excel file independently. The Comparison sheet spans A1:F1001. The Summary sheet
holds the seven live formulas over rows 2 to 1001. The sheet's minimum, maximum, and average match
the database.

## 12. Limitations & honest notes

This is a SAMPLE on a practice site. The prices, ratings, and stock levels describe a demo
catalogue. They say nothing about any real market or any real competitor.

The change report shows zero movement because the demo prices never change. The diff logic is
verified, but it has not yet been shown on a catalogue where prices really move. On a real client
site, the same code would list the moves.

The scraper is written for this site's layout. It knows this site's category links, product cards,
and page markers. A real client site needs its parsing adjusted to that site's pages. The database
schema, the Excel builder, the diff, and the checks carry over unchanged.

The database file is not in this repo. A fresh clone has the schema, the scripts, the reports, and
the Excel sheet. To get the database, run the scraper. That also means the checks need the database
to exist before they can run.

The checks expect this sample's exact counts: 1,000 books, 50 categories, two snapshot dates. They
are delivery checks for this sample, not general rules for every catalogue.

Availability is stored as the site's text, for example "In stock". The tracker does not store a
stock quantity, because the catalogue pages do not show one.

Prices are stored in pounds, as listed. There is no currency conversion. A client who needs another
currency gets that added as a clear conversion step, with the rate and date recorded.

One small code note: the scraper's header comment mentions a setting name, `CATEGORY_INDEX`, that
does not exist in the code. The real settings are `BASE` and `INDEX` at the top of
`src/scrape_prices.py`. The comment is stale. The code itself is correct, and I have left the code
untouched in this documentation pass.

Scraping limits stay firm. Public pages only. Permission first for a real client. No logins, no
bypassing blocks, no sites that forbid scraping.

## 13. File structure

Files in this repo:

```text
p4-ecommerce-price-tracker/
├── .gitignore                  # keeps caches and the local DB out of the repo
├── LICENSE                     # proprietary licence
├── PACKAGE-NOTE.md             # service tiers and delivery promise
├── README.md                   # short project summary
├── DOCUMENTATION.md            # this full documentation
├── requirements.txt            # openpyxl==3.1.2 (Excel builder and checks)
├── data/
│   └── README.md               # data dictionary
├── outputs/
│   ├── price-changes.md        # change report, 2026-10-31 to 2026-11-07
│   ├── price-comparison_SAMPLE.xlsx  # the deliverable sheet
│   └── price-report.md         # plain-English price report
├── sql/
│   └── schema.sql              # books + price_snapshots schema
└── src/
    ├── build_excel.py          # builds the Excel sheet from the DB
    ├── checks.py               # 11 data-quality checks
    ├── diff_snapshots.py       # compares two snapshots, writes the report
    └── scrape_prices.py        # polite catalogue scraper (stdlib only)
```

Local-only files, generated by running the code, not in the repo:

```text
data/processed/price_history.db   # SQLite price history (1,000 books, 2,000 snapshot rows)
```

The Excel sheet is the one generated file that is committed. It is the deliverable, not a build
artefact, and the `.gitignore` file says so in plain words.
