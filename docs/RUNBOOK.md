# Runbook

## Check the service

```bash
curl -s https://online-retail-sales-analysis-nine.vercel.app/api/health | jq .
curl -s https://online-retail-sales-analysis-nine.vercel.app/api/ops/status | jq .live
curl -s https://online-retail-sales-analysis-nine.vercel.app/status | head -20
```

## Run it locally

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest httpx coverage
export DATABASE_URL=postgres://user:pass@host:5432/db
uvicorn api.index:app --reload --port 8000
```

## Run the tests the way CI does

```bash
coverage run -m pytest -q --junitxml=junit.xml && coverage json -o coverage.json
python tests/e2e.py http://127.0.0.1:8000
node scripts/load-test.mjs
DRILL_TABLES=retail_notes python scripts/backup-restore-drill.py
python scripts/status-report.py --coverage coverage.json --junit junit.xml --load load-results.json --out status.json
```

## When something is wrong

| Symptom | First check | Then |
| --- | --- | --- |
| `/api/health` 503 | `checks.db.error` | is `DATABASE_URL` set? is the database awake? |
| status page shows old numbers | the last run on `main` | did the `[skip ci]` status commit land? |
| slow responses | the load test p95 | cold start, or a query without an index |

## Access and secrets

`DATABASE_URL` lives in the host environment and in the CI service container only.
