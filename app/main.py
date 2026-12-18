"""Live API for the Online Retail II analysis."""
import csv
import io
import json
import os

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from fastapi import HTTPException
from pydantic import BaseModel

from . import notes
from . import hardening
from . import observability as obs
from .ui import PAGE

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "summary.json")
with open(DATA, encoding="utf-8") as fh:
    S = json.load(fh)

app = FastAPI(title="Online Retail II", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app)
app.add_middleware(obs.AccessLog)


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
    return PAGE


def _db_check():
    """The one dependency this deployment has: the database behind the visitor features."""
    if not notes.enabled():
        raise RuntimeError("DATABASE_URL is not set")
    notes.init()


@app.get("/api/health")
def health():
    body, code = obs.health_answer("online-retail", _db_check, {("rows", S["cleaning"]["clean_rows"])})
    return JSONResponse(body, status_code=code)


@app.get("/api/ops/status")
def ops_status():
    return obs.status_answer("online-retail", _db_check)


@app.get("/status", response_class=HTMLResponse)
def status_page():
    payload = obs.status_answer("online-retail", _db_check)
    return obs.render_status_page("E-commerce Sales Analysis: Online Retail II", "تحليل مبيعات التجارة الإلكترونية", payload)


@app.get("/api/summary")
def summary(section: str = ""):
    return pick_section(S, section)


@app.get("/api/monthly.csv")
def monthly_csv():
    return _csv("monthly.csv", ["month", "revenue", "orders", "customers", "units", "returns"],
                [[m["m"], m["revenue"], m["orders"], m["customers"], m["units"], m["returns"]] for m in S["monthly"]])


def country_rows():
    items = sorted(S["countries"].items(), key=lambda kv: kv[1]["rev"], reverse=True)
    return [[name, c["rev"], c["orders"], c["customers"]] for name, c in items]


@app.get("/api/countries.csv")
def countries_csv():
    return _csv("countries.csv", ["country", "revenue", "orders", "customers"], country_rows())


@app.get("/api/rfm.csv")
def rfm_csv():
    return _csv("rfm.csv", ["customer_id", "recency_days", "frequency", "monetary", "r", "f", "m", "segment", "country"],
                S["rfm"])


MONTH_KEYS = [m_["m"] for m_ in S["monthly"]]
PAGE = PAGE.replace("{months}", "".join("<option>%s</option>" % m_ for m_ in MONTH_KEYS))


class NoteIn(BaseModel):
    month: str
    body: str


@app.get("/api/notes")
def get_notes(month: str = ""):
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    return {"notes": notes.list_notes(month if month in MONTH_KEYS else None)}


@app.post("/api/notes", status_code=201)
def post_note(n: NoteIn, request: Request):
    allowed, retry = _WRITE_LIMITER.allow(hardening.client_ip(request))
    if not allowed:
        raise HTTPException(429, "Too many writes from this address; try again in %d seconds" % retry)
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    body = " ".join(n.body.split())
    if n.month not in MONTH_KEYS:
        raise HTTPException(400, "unknown month")
    if len(body) < 3 or len(body) > notes.NOTE_MAX:
        raise HTTPException(400, "note must be 3 to %d characters" % notes.NOTE_MAX)
    row = notes.add_note(n.month, body)
    if row is None:
        raise HTTPException(429, "note limit reached")
    return row
