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
