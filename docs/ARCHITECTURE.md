# Architecture — Online Retail II sales analysis

**What it is.** An analysis of a UK online gift retailer's real transactions: 1,067,371 invoice lines from December
2009 to December 2011. Gross revenue on the clean data is £19,656,735.77, returns £716,715.97 (3.6%), across 39,523
sales invoices and 5,853 registered customers; 72.3% of customers buy again, and the top 10% of customers account
for 63.9% of spend. The dashboard shows where the revenue comes from and who is worth keeping.

**Live dashboard.** https://moamen-altanahy.github.io/online-retail-sales-analysis/ ·
**API.** https://online-retail-sales-analysis-nine.vercel.app/docs ·
**Code.** https://github.com/moamen-altanahy/online-retail-sales-analysis

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| Pipeline | `pipeline.py` (pandas) | cleans the workbook, computes the cube, the RFM segments and the exports in one script |
| Dataset artifact | `data/cube.json` and the CSV exports | the dashboard is static and reads one file |
| API | FastAPI (`app/main.py`) with aggregates, audit, hardening and observability modules | the same numbers as JSON and CSV, plus analyst notes |
| Data (writes) | Postgres when `DATABASE_URL` is set; SQLite in tests | notes and audit rows need a durable store |
| Frontend | static page under `docs/` (Arabic/English, phone-first) | one deploy on GitHub Pages, no build step |
| Hosting | GitHub Pages for the page, a Python runtime for `api/index.py` | the dashboard is the product |

## Definitions that decide the numbers

```
gross revenue  = sum of line amounts on non-cancellation invoices
returns        = invoices whose number starts with C, reported separately (3.6% of gross)
customers      = registered customer ids that appear in the clean data
RFM            = recency, frequency, monetary scored 1-5 each, then 7 segments
```

Cancellations are not netted into revenue silently: they are shown as a separate series, because a shop owner needs
to see both what was sold and what came back.

## Data model

The dataset is a pipeline artifact (`data/cube.json`), not a table. Writable state lives in Postgres when
`DATABASE_URL` is set:

| Table | Carries |
| --- | --- |
| `notes` | an analyst note against a segment, country or month |
| `audit_log` | who wrote a note, with the request id |

Invariants: the cube total reconciles with the clean file; cancellations never disappear into revenue; an RFM score
is computed from the same window the table shows.

## Routes

- `GET /` the app, `GET /api/health`, `GET /api/ops/status`, `GET /status`, `GET /demo`
- `GET /api/summary`, `GET /api/monthly.csv`, `GET /api/countries.csv`, `GET /api/rfm.csv`, `GET /api/audit`

## Where the numbers on the status page come from

CI runs the pipeline and API tests with coverage, runs the end-to-end script against the started app, runs the load
test (200 requests) and writes `status.json`, which `app/status_page.py` renders. The committed run records 45 tests
passed, 0 failed, and a p95 of 1079.5 ms over 200 requests — slow, and reported as measured rather than rounded down.

## Known limits

- No database restore drill recorded for the dataset artifact.
- The API's p95 of about 1.1 s on the free tier is real: the endpoints aggregate over a cube that is loaded per cold
  start.
- No staging deployment with its own database.
