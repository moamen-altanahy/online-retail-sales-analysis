# Runbook — Online Retail II analysis

## 1. Check the service

```bash
curl -s https://online-retail-sales-analysis-nine.vercel.app/api/health | jq .
curl -s https://online-retail-sales-analysis-nine.vercel.app/api/summary | jq '.revenue, .returns'
```

The dashboard is static; if the page loads, the cube is in it. The API serves the same numbers as JSON and CSV.

## 2. Rebuild the analysis

```bash
pip install -r requirements.txt
python pipeline.py            # cleans the source workbook, writes data/cube.json and the CSV exports
cd docs && python -m http.server    # http://localhost:8000
```

## 3. Environment

| Variable | Meaning |
| --- | --- |
| `DATABASE_URL` | Postgres for analyst notes and the audit log; unset means those routes refuse |
| `APP_VERSION` | reported on `/api/health` |
| `RATE_LIMIT` | request budget |

## 4. Tests, the way CI runs them

```bash
python pipeline.py
pytest -q                     # pipeline and API tests
python tests/e2e.py           # end-to-end against a running app
node scripts/load-test.mjs    # 200 requests; the p95 on this host is about a second
python status_report.py       # writes status.json
```

## 5. Deploy

The page publishes from `docs/` to GitHub Pages; the API deploys `api/index.py`. Re-run `pipeline.py` before a
deploy that changes the data.

## 6. Rollback

Revert the commit and push; Pages republishes and the API redeploys. The cube is in the repo, so the numbers roll
back with the code.

## 7. When something looks wrong

1. `GET /api/summary` — revenue and returns; if they are zero the cube is missing from the build.
2. Compare with the workbook: the same clean data produces both, so a difference means one is stale.
3. If a note is missing, check `DATABASE_URL` on the host.
4. Read the load block in `status.json`: a p95 around a second is the free host, not a regression.

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| Page shows old numbers | `pipeline.py` was not re-run before the deploy | re-run it, commit the cube |
| Revenue includes returns | the filter on cancellation invoices changed | check the pipeline's revenue definition |
| A segment moved | the RFM window changed | expected; the window is part of the definition |
| First request takes a second | cold start | expected on the free host |
