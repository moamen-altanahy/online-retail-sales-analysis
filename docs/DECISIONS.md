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

## Two findings that do not apply here, and why

- **A host allowlist for the staging hostname.** Django and Flask validate the `Host` header; this
  service does not. It is FastAPI, which accepts any host and is protected by the platform's routing
  and the security headers this project sets, so there is no `ALLOWED_HOSTS` to extend. If a host
  check is ever added, the staging hostname has to be in it.
- **Setting the seed account's password on every run.** This project has no user accounts and no
  passwords, so there is no seed account that could silently become unusable.
