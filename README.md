# Scrape-to-dashboard

A small pipeline that reads business listings from several websites that each lay their pages out differently, cleans and de-duplicates them, and writes three things: a CSV, an Excel dashboard and a run log.

```
 site A (table)  ─┐
 site B (cards)  ─┼─► parse ─► clean ─► de-duplicate ─► cleaned.csv
 site C (lists)  ─┘                                   ├► dashboard.xlsx
                                                      └► run_log.jsonl
```

## What it does

- **Three parsers**, one per page layout (table rows, article cards, definition lists), built on the standard library only.
- **Cleaning**: collapses spacing and case, drops company suffixes such as "Ltd", turns "&" into "and", reads numbers out of text such as "4.3/5" or "27 people", and turns out-of-range values into blanks rather than guessing.
- **De-duplication**: firms are matched on a normalised name. The highest-priority site wins each field; blanks are filled from the others. The CSV records which sites listed each firm.
- **Isolation**: if one site fails, the others still run and the run log says `partial`.
- **Scheduling**: `--every SECONDS` repeats runs start-to-start. For unattended use, the included `scheduled-scrape` workflow runs daily, or use cron.
- **Dashboard workbook**: Summary sheet with live formulas (`COUNTA`, `AVERAGE`, `COUNTIF`, `AVERAGEIF`) and a bar chart, the Data sheet with filters, and the Run log sheet.

## Run it

```
pip install -r requirements.txt
PYTHONPATH=src python -m scrapedash --pages fixtures --out build
PYTHONPATH=src python -m unittest discover -s tests -v
```

`fixtures/` holds saved copies of three page layouts so the pipeline and its tests run offline and give the same result every time.

## Using it on live sites

`pipeline.http_fetcher` takes a mapping of site name to page URLs that you supply, waits between requests and sends a plain user-agent. Before pointing it at any site, check that site's terms and its robots file, keep the delay generous, and scrape only what you are allowed to. Parsers are per layout: adding a site means one parser function and one entry in `SITES`.

## Layout

```
src/scrapedash/   parsers, clean, pipeline, schedule, dashboard
tests/            unittest suite
fixtures/         saved page layouts for offline runs
.github/workflows ci and scheduled-scrape
```

## Licence

MIT.
