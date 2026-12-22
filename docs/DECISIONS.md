# Technical decisions — Online Retail II analysis

## D-001 — Cancellations are a separate series, not a subtraction

**Chosen.** Invoices whose number starts with C are reported as returns (£716,715.97, 3.6% of gross) next to revenue,
never netted into it.
**Rejected.** One "net revenue" figure.
**Why.** A shop owner needs to see both what was sold and what came back; a net figure hides a returns problem until
it is a crisis.
**Cost.** Two numbers where a reader might expect one, and the page has to label them clearly.

## D-002 — One cube, computed by the pipeline

**Chosen.** `pipeline.py` reduces 1,067,371 lines to a cube plus RFM tables; the static page and the API both read it.
**Rejected.** Querying a database per view, or shipping the raw workbook.
**Why.** The questions are monthly and per-customer; the cube answers them and the page needs no server.
**Cost.** A data change means re-running the pipeline and redeploying, and the cube is the only thing the tests can
check against the source.

## D-003 — RFM with a stated window

**Chosen.** Recency, frequency and monetary value scored 1-5 each over the same window the table shows, grouped into
seven segments.
**Rejected.** A black-box customer score.
**Why.** A segment a salesperson can explain ("bought recently, often, a lot") is one they will act on.
**Cost.** The segments move when the window moves, so a note written against a segment can go stale.

## D-004 — Notes are rows with an audit trail

**Chosen.** Analyst notes go to Postgres with an `audit_log` row carrying actor and request id.
**Rejected.** A text field in the page.
**Why.** The commentary is the part a human adds to the numbers, and it needs an author and a date.
**Cost.** Notes need `DATABASE_URL`; without it the write route refuses.

## D-005 — Numbers on the status page come from the run

**Chosen.** `status.json` is written from the test, e2e and load outputs and rendered by the status page.
**Rejected.** Typed numbers.
**Why.** The page must describe the deployed code.
**Cost.** It also publishes an unflattering p95 (1079.5 ms), which is the point of not typing numbers.

## Limits of the free tier

- No restore drill recorded.
- No staging deployment with its own database.
- Cold starts dominate the measured p95 on the free host.

## D-006 - The pipeline deploys, not the host's git build

**Chosen.** The `deploy` job in CI runs `vercel deploy --prod` from the commit the tests just passed on,
after pulling in the `status.json` that the same run wrote. The project's Ignored Build Step is set to
`exit 0`, so the host no longer builds on push: there is one deployer and it has the numbers.

**Rejected.** Letting the host build on push and treating CI as a reporter only.

**Why.** The host's build starts the moment the push lands, minutes before CI can write `status.json`, so
the bundle it produces always carried the previous run's record: the deployed commit and the commit named
in `/status.json` disagreed. Worse, the `deploy` job had been silently doing nothing for weeks - the
`VERCEL_TOKEN` secret was empty, so it printed "the host deploys from the repository itself" and exited 0,
which is why every deployment on this project came from the git integration and the mismatch never went away.

**Cost.** A red CI run now means the site did not move. That is the intended reading: a stale page is
better than a page serving numbers nobody tested. Docs-only pushes are skipped by a gate so they do not
spend a deployment.
