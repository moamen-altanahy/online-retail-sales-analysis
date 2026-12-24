"""Live API for the Online Retail II analysis."""
import csv
import io
import json
import os
import threading

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse, Response

from fastapi import HTTPException
from pydantic import BaseModel

from . import aggregates
from . import audit
from . import notes
from . import errors
from . import demo_page
from . import limits
from . import hardening
from . import observability as obs
from . import status_page as status_page_mod
from .ui import PAGE

app = FastAPI(title="Online Retail II", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app)
app.add_middleware(obs.AccessLog)


_PAYLOAD = {"data": None, "json": None}
# One computation, not one per waiting request. Ten concurrent cold requests used to each rebuild the
# aggregates over a million rows, which is what put the measured p95 above a second: the first burst
# was ten full rebuilds racing each other. The lock makes the other nine wait for the first.
_PAYLOAD_LOCK = threading.Lock()



def payload():
    """Every figure on the page comes back from Postgres; nothing is read from a file here."""
    if _PAYLOAD["data"] is None:
        with _PAYLOAD_LOCK:
            if _PAYLOAD["data"] is None:  # double check: the first thread may have filled it
                if not aggregates.enabled():
                    raise HTTPException(503, "database not configured")
                aggregates.ensure_seeded()
                _PAYLOAD["data"] = aggregates.load()
    return _PAYLOAD["data"]


def summary_json():
    """The summary as bytes: the whole payload except the RFM rows, with a pointer to their CSV.

    Encoding once is half the win; the other half is not sending 5,853 customer rows the page never
    reads. The CSV endpoint still serves every row, so nothing is lost, only moved to where it is
    asked for."""
    if _PAYLOAD.get("summary") is None:
        data = dict(payload())
        rows = data.pop("rfm", [])
        data["rfm_rows"] = len(rows)
        data["rfm_csv"] = "/api/rfm.csv"
        encoded = json.dumps(jsonable_encoder(data), ensure_ascii=False, allow_nan=False,
                             separators=(",", ":")).encode("utf-8")
        with _PAYLOAD_LOCK:
            if _PAYLOAD.get("summary") is None:
                _PAYLOAD["summary"] = encoded
    return _PAYLOAD["summary"]


def payload_json():
    """The whole summary as bytes, encoded once per process.

    The payload is static for the life of the instance, but every request re-encoded the same 386 KB
    to JSON, and under ten concurrent clients that encoding was most of the response time. The bytes
    are built once and handed out as they are; a section request still encodes just its section."""
    if _PAYLOAD.get("json") is None:
        data = payload()  # payload() takes that lock itself; holding it here would deadlock
        # jsonable_encoder is what FastAPI itself runs before serialising, so the bytes are the same
        # the page received before: Decimals become numbers, datetimes strings.
        encoded = json.dumps(jsonable_encoder(data), ensure_ascii=False, allow_nan=False,
                             separators=(",", ":")).encode("utf-8")
        with _PAYLOAD_LOCK:
            if _PAYLOAD.get("json") is None:
                _PAYLOAD["json"] = encoded
    return _PAYLOAD["json"]



def month_options():
    try:
        return "".join("<option>%s</option>" % m for m in payload()["months"])
    except Exception:
        return ""


def pick_section(data, section):
    """?section= returns one part of the summary instead of the whole payload."""
    if not section:
        return data
    if section not in data:
        from fastapi import HTTPException
        raise HTTPException(400, "unknown section; available: " + ", ".join(sorted(data)))
    return {section: data[section]}


def _csv(name, header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response("\ufeff" + buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": "attachment; filename=" + name})


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE.replace("{months}", month_options())


def _db_check():
    """The one dependency this deployment has: the database behind the page and the notes."""
    if not notes.enabled():
        raise RuntimeError("DATABASE_URL is not set")
    notes.init()
    aggregates.ensure_seeded()


@app.get("/api/health")
def health():
    body, code = obs.health_answer("online-retail", _db_check, {("rows", _clean_rows())})
    return JSONResponse(body, status_code=code)


@app.get("/api/ops/status")
def ops_status():
    return obs.status_answer("online-retail", _db_check, errors_count=errors.count_24h)


CORS_ORIGIN = "https://moamen-altanahy.github.io"


@app.get("/status.json")
def status_json():
    """The same numbers the status page shows, as JSON.

    The portfolio reads this at request time, so the numbers cannot drift from the run that
    produced them. It is public and carries no secret; the browser only needs the origin allowed.
    """
    # No database call here on purpose: this file is read on every portfolio page view, and its
    # numbers are the CI record committed in status.json, not a live query. A reader who wants the
    # live check can ask /api/health, which is where it belongs.
    record = obs.ci_status()
    # The record itself at the top level, so a reader that opens this URL finds coverage, load and
    # staging where the file puts them instead of behind an extra key. "ci" stays as the same
    # object for anything already reading it that way.
    body = dict(record)
    body["app"] = "online-retail"
    body["ci"] = record
    body["live"] = {"note": "served from the committed CI record; /api/health runs the live check"}
    return JSONResponse(body, headers={"Access-Control-Allow-Origin": CORS_ORIGIN, "Vary": "Origin"})



def _scalar(sql: str):
    """One number out of the database, for the status page's evidence rows."""
    with __import__("psycopg").connect(os.environ["DATABASE_URL"]) as conn:
        row = conn.execute(sql).fetchone()
    return int(row[0]) if row else None


class ErrorReport(BaseModel):
    message: str | None = None
    stack: str | None = None
    url: str | None = None
    requestId: str | None = None


@app.get("/api/errors/summary")
def errors_summary():
    """How many errors arrived in the last day, read from the database."""
    try:
        return {"count": errors.count_24h()}
    except Exception:  # noqa: BLE001 - the answer says the count is unavailable
        return {"count": None}


@app.post("/api/errors")
def report_error(body: ErrorReport, request: Request):
    """A browser error report. Stored in this project's own database, not a third party."""
    if not body.message:
        raise HTTPException(400, "message is required")
    try:
        errors.record(body.message, body.stack, body.url, request.headers.get("user-agent"), body.requestId)
    except Exception:  # noqa: BLE001 - a failed report must not fail the page that sent it
        return JSONResponse({"stored": False}, status_code=202)
    return JSONResponse({"stored": True}, status_code=202)

@app.get("/api/limits")
def api_limits():
    """The limits the app enforces: from the database when it is seeded, from configuration otherwise."""
    return limits.all()


STATUS_CFG = {
    "name_en": "E-commerce Sales Analysis: Online Retail II",
    "name_ar": "تحليل مبيعات التجارة الإلكترونية",
    "repo": "https://github.com/moamen-altanahy/online-retail-sales-analysis",
    "live": "https://online-retail-sales-analysis-nine.vercel.app",
    "staging": os.environ.get("STAGING_URL", ""),
    "data_path": "/api/summary",
    "cache_text": "cache: the aggregate payload is loaded once per process and reused by every request",
    "audit_text": "admin key on the notes write route, write rate limit",
    "index_query": lambda: _scalar("select count(*) from pg_indexes where schemaname = 'public'"),
    "errors_query": lambda: errors.count_24h(),
    "db_check": _db_check,
    "seed_query": lambda: __import__("psycopg").connect(os.environ["DATABASE_URL"]).execute(
        "select (select count(*) from retail_notes)::int + (select count(*) from retail_customer)::int").fetchone()[0],
}


@app.get("/status", response_class=HTMLResponse)
def status_page():
    return HTMLResponse(status_page_mod.render(STATUS_CFG))


@app.get("/demo", response_class=HTMLResponse)
def demo_page_route():
    return HTMLResponse(demo_page.render(STATUS_CFG))

@app.get("/demo/video")
def demo_video():
    """The walkthrough recording that lives in this repo, served by the app itself.

    The deployment's static output is not served, so the app has to answer the route; the file is
    put in the build by includeFiles in vercel.json.
    """
    from pathlib import Path

    from fastapi.responses import FileResponse

    recording = Path(__file__).resolve().parents[1] / "docs" / "walkthrough-video.mp4"
    if not recording.exists():
        raise HTTPException(status_code=404, detail="the recording is not in this build")
    return FileResponse(str(recording), media_type="video/mp4",
                        headers={"Cache-Control": "public, max-age=300"})



def _clean_rows():
    if not aggregates.enabled():
        return None
    try:
        return aggregates.load()["cleaning"]["clean_rows"]
    except Exception:
        return None


@app.get("/api/summary")
def summary(section: str = ""):
    if not section:
        # the page's data, built once per process instead of once per request. The RFM rows are the
        # one thing the page never reads from here - it reads rfm_segments and downloads the rows
        # from /api/rfm.csv - and they were 325 KB of a 386 KB response.
        return Response(content=summary_json(), media_type="application/json")
    return pick_section(payload(), section)


@app.get("/api/monthly.csv")
def monthly_csv():
    data = payload()
    return _csv("monthly.csv", ["month", "revenue", "orders", "customers", "units", "returns"],
                [[m["m"], m["revenue"], m["orders"], m["customers"], m["units"], m["returns"]] for m in data["monthly"]])


def country_rows():
    items = sorted(payload()["countries"].items(), key=lambda kv: kv[1]["rev"], reverse=True)
    return [[name, c["rev"], c["orders"], c["customers"]] for name, c in items]


@app.get("/api/countries.csv")
def countries_csv():
    return _csv("countries.csv", ["country", "revenue", "orders", "customers"], country_rows())


@app.get("/api/rfm.csv")
def rfm_csv():
    return _csv("rfm.csv", ["customer_id", "recency_days", "frequency", "monetary", "r", "f", "m", "segment", "country"],
                payload()["rfm"])


def month_keys():
    return [m_["m"] for m_ in payload()["monthly"]]


class NoteIn(BaseModel):
    month: str
    body: str


@app.post("/api/notes/{note_id}/hide")
def hide_note(note_id: int, request: Request):
    """Moderation. Admin key only; the row and its audit trail stay."""
    if not audit.is_admin(request):
        raise HTTPException(401, "moderation is admin only (X-Admin-Key)")
    row = notes.set_hidden(note_id, True)
    if row is None:
        raise HTTPException(404, "no note with that id")
    audit.record(request, "hide", "note", note_id)
    return row


@app.delete("/api/notes/{note_id}")
def delete_note(note_id: int, request: Request):
    """Remove a note outright. Admin key only; the audit log keeps the record of the delete."""
    if not audit.is_admin(request):
        raise HTTPException(401, "deleting a note is admin only (X-Admin-Key)")
    row = notes.delete(note_id)
    if row is None:
        raise HTTPException(404, "no note with that id")
    audit.record(request, "delete", "note", note_id)
    return row


@app.get("/api/audit")
def get_audit(request: Request):
    if not audit.is_admin(request):
        raise HTTPException(401, "audit log is admin only (X-Admin-Key)")
    return {"entries": audit.entries()}


@app.get("/api/audit/summary")
def get_audit_summary():
    """Public and redacted: every write is recorded, and here is the last one.

    The full log stays behind the admin key; this is the part a stranger can check without it.
    """
    return audit.summary()


@app.get("/api/notes")
def get_notes(month: str = ""):
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    return {"notes": notes.list_notes(month if month in month_keys() else None)}


@app.post("/api/notes", status_code=201)
def post_note(n: NoteIn, request: Request):
    allowed, retry = _WRITE_LIMITER.allow(hardening.client_ip(request))
    if not allowed:
        raise HTTPException(429, "Too many writes from this address; try again in %d seconds" % retry,
                            headers={"Retry-After": str(retry),
                                     "X-RateLimit-Limit": str(_WRITE_LIMITER.limit),
                                     "X-RateLimit-Remaining": "0"})
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    body = " ".join(n.body.split())
    if n.month not in month_keys():
        raise HTTPException(400, "unknown month")
    if len(body) < 3 or len(body) > notes.NOTE_MAX:
        raise HTTPException(400, "note must be 3 to %d characters" % notes.NOTE_MAX)
    # Spam guard: a public form with no guard fills up with links and copies. The rule is stated on
    # the form itself, so a person is never surprised by it.
    lowered = body.lower()
    if "http://" in lowered or "https://" in lowered or "www." in lowered:
        raise HTTPException(400, "links are not accepted in a note")
    if body in notes.recent_bodies():
        raise HTTPException(409, "that exact note is already the most recent one; identical text is refused")
    row = notes.add_note(n.month, body)
    if row is not None:
        audit.record(request, "create", "note", row.get("id"), {"month": n.month})
    if row is None:
        raise HTTPException(429, "note limit reached")
    return row
