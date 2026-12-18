# Architecture

**What it is.** E-commerce Sales Analysis: Online Retail II (تحليل مبيعات التجارة الإلكترونية). A FastAPI service answers the analysis and serves
the page; PostgreSQL stores what visitors add and is the database the standard asks for.

**Live.** https://online-retail-sales-analysis-nine.vercel.app · **Health.** `https://online-retail-sales-analysis-nine.vercel.app/api/health` · **Status.** `https://online-retail-sales-analysis-nine.vercel.app/status`

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| API | FastAPI on the Python runtime, one entry point `api/index.py` | typed routes, OpenAPI for free |
| Database | PostgreSQL via psycopg (`DATABASE_URL`) | real rows for the visitor features, real constraints |
| Frontend | one HTML page rendered by the app | no build step to break |
| Hosting | Vercel | free tier, deploys from this repository |
| CI | GitHub Actions with a `postgres:16` service | the suite runs against a real database |

## Request path

1. The browser calls the API.
2. `RequestContext` gives the request an id, `SecurityHeaders` sets the headers, `AccessLog` writes
   one JSON line per request with the same id and the duration.
3. Writes pass the per-address limiter before touching the database.
4. `/api/health` runs a database check on every call; `/status` renders the numbers CI wrote.

## Data model

The app owns one table, `retail_notes`, created by `app/notes.py` with
`CREATE TABLE IF NOT EXISTS`. The analysis itself is computed by the pipeline and stored as JSON in
`data/`, served through the API rather than read by the page.

## Where the numbers on the status page come from

| Number | Source |
| --- | --- |
| test count | `pytest --junitxml`, parsed by `scripts/status-report.py` |
| coverage | `coverage json` |
| last CI run | `GITHUB_RUN_ID`, `GITHUB_SHA` and the run URL in `status.json` |
| response time | the load test p95 plus the live database check timing |
| health | a real connection and query on every call |

## Known limits

- The rate limiter is in-process: per instance, not global.
- No managed backups on the free tier: the restore drill in CI is the backup story.
