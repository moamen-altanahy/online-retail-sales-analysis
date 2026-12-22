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

## Security, and exactly what is true on the serving build

**Permissions.** The write route (`POST /api/notes`) and the audit route are the guarded ones. The audit
route needs `X-Admin-Key`, compared in constant time; with no key configured it stays shut rather than
open. The read routes are public on purpose: this is a published analysis, not a private one.

**Rate limiting.** 20 writes per hour per client, counted in process. The refusal is a 429; the 429 on that build carries no Retry-After header yet; the fix is committed and deploys with the next window.

**Validation.** A write with a missing or out-of-range field is refused before it touches the database,
with the field named in the answer, and a test pins that refusal.

**Audit log.** Every accepted write inserts a row in `audit_log` with the actor, the action, the entity,
the IP and the request id, in the same transaction as the change. The table is append-only by trigger:
an UPDATE or DELETE raises. The full log is readable only with the admin key.

**The public summary.** A redacted view was added so that a stranger can see that writes are recorded
without holding the key. On 0832411 (the build serving production after the rollback on 22 December), the public summary route is in the repository but not on that build, where it answers 404.

**What is proven, and by what.** The end-to-end suite calls the guarded route without a key and asserts
the 401, writes once and asserts the audit row exists. That is the claim this repository stands behind;
anything a page says beyond it is a claim without a test.

## Public writes, and what guards them

The note form is public on purpose: the standard asks for a visitor to be able to try the app, and a
write is part of that. What keeps it from filling up with junk is stated on the form itself:

**Rate limit.** 20 writes per hour per client, counted in process, answering 429 with Retry-After and
the rate-limit headers.

**Spam guard.** A note containing a link is refused with 400, and a note whose text is identical to
one already stored is refused with 409. The rule is on the form, so nobody is refused by surprise.

**Moderation.** `POST /api/notes/{id}/hide` hides a note without destroying it: the row stays, the
audit trail stays, and it stops being listed. Admin key only.

**Delete.** `DELETE /api/notes/{id}` removes it outright. Admin key only, and the delete itself
writes an audit row, so the record of what was removed survives the removal.

**Audit.** Every accepted write and every moderation action writes a row in the append-only log with
the request id.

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
