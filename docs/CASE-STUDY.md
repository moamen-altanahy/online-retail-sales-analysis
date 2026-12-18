# Case study: E-commerce Sales Analysis: Online Retail II

**Live.** https://online-retail-sales-analysis-nine.vercel.app · **Status.** https://online-retail-sales-analysis-nine.vercel.app/status

## The problem

The analysis answers a question a manager asks every month, and the answer usually arrives as a
screenshot of a spreadsheet: no filters, no reproducible steps, and nobody can tell which numbers
were computed before or after the cleaning step.

## What was built

A pipeline that cleans the public dataset once and writes the aggregates, and a service that serves
them: the page is a thin client over the API, every number on it can be traced to a step in
`pipeline.py`, and the visitor-facing features (notes, targets, scenarios) are rows in PostgreSQL.

## The hard parts, and what was done about them

1. **Leakage in the churn model.** The first version scored far too well; a feature that would only
   be known after the customer left was removed, and a test now pins the honest score against the
   baseline.
2. **A page that looked right and was stale.** The aggregates were baked into the page; they are now
   served by the API from the pipeline output, so the page cannot disagree with the data.
3. **A health check that could not fail.** It now checks the database and reports the failing
   dependency, which is what makes the status page worth reading.

## Results, measured

Every number is written by this project's own pipeline and shown on its status page: test count,
coverage, the p95 of the load test, the restore drill's table comparison, and the live database
check timing. None of them is typed into this document.

## What is deliberately not there

No managed backups, an in-process rate limiter, and cold starts on the serverless host. Each is in
`docs/DECISIONS.md` under "Limits of the free tier".
