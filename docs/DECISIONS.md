# Technical decisions

## D-001 - Status numbers are a generated file
`scripts/status-report.py` writes `status.json` from the real pytest, coverage and load output, and
CI commits it back with `[skip ci]`. A hand-typed number would drift from the truth.

## D-002 - Health checks the database
`/api/health` connects and runs a query on every call and answers 503 when it fails. A health check
that cannot fail is decoration.

## D-003 - The analysis is data, the database is the app's own state
The dataset is a published, versioned file processed by `pipeline.py`; what changes at runtime
(visitor notes, pinned targets, saved scenarios) lives in PostgreSQL and is served through the API.

## D-004 - Backups are proven by a restore
`scripts/backup-restore-drill.py` dumps the database, restores into a scratch database, compares row
counts and drops it. It runs in CI on every push to main.

## D-005 - Staging is a second deployment
The `staging` branch deploys the same code to its own URL with its own database, so production data
stays clean for the demo.

## D-006 - The dashboard reads the database, not a data file
Every figure on the page is a SQL query over tables in Postgres. The pipeline artifact
(data/summary.json) is loaded once by `scripts/seed-aggregates.py` (or by the first request on an empty
database) and is never read while answering a request; `tests/test_aggregates.py` proves
both the parity with the published numbers and that the API answers 503 rather than
falling back to the file when there is no database.

## Limits of the free tier
- In-process rate limiter: per instance, not global.
- No managed database backups: the restore drill is the evidence.
- Serverless cold starts are included in the p95, reported as measured.

## Deploy budget

The host allows one hundred deployments a day across the whole programme, and a deploy hook and
a git push spend the same allowance. That is why this repository deploys once per project per
day, from a push to `main` (production) or `staging` (staging), and only when the work is
batched. No deploy is spent to look at a setting or a route: a change is checked locally or it
shows up on the next real deploy.
