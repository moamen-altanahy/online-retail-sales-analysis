"""Live API for the Online Retail II analysis."""
import csv
import io
import os

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from fastapi import HTTPException
from pydantic import BaseModel

from . import aggregates
from . import audit
from . import notes
from . import hardening
from . import observability as obs
from . import status_page as status_page_mod
from .ui import PAGE

app = FastAPI(title="Online Retail II", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app)
app.add_middleware(obs.AccessLog)


_PAYLOAD = {"data": None}


def payload():
    """Every figure on the page comes back from Postgres; nothing is read from a file here."""
    if _PAYLOAD["data"] is None:
        if not aggregates.enabled():
            raise HTTPException(503, "database not configured")
        aggregates.ensure_seeded()
        _PAYLOAD["data"] = aggregates.load()
    return _PAYLOAD["data"]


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
    return obs.status_answer("online-retail", _db_check)


STATUS_CFG = {
    "name_en": "E-commerce Sales Analysis: Online Retail II",
    "name_ar": "تحليل مبيعات التجارة الإلكترونية",
    "repo": "https://github.com/moamen-altanahy/online-retail-sales-analysis",
    "live": "https://online-retail-sales-analysis-nine.vercel.app",
    "staging": os.environ.get("STAGING_URL", ""),
    "db_check": _db_check,
    "seed_query": lambda: __import__("psycopg").connect(os.environ["DATABASE_URL"]).execute(
        "select (select count(*) from retail_notes)::int + (select count(*) from retail_customer)::int").fetchone()[0],
}


@app.get("/status", response_class=HTMLResponse)
def status_page():
    return HTMLResponse(status_page_mod.render(STATUS_CFG))


@app.get("/demo", response_class=HTMLResponse)
def demo_page():
    page = status_page_mod.DEMO_HTML
    page = page.replace("{name_en}", STATUS_CFG["name_en"]).replace("{name_ar}", STATUS_CFG["name_ar"]).replace("{repo}", STATUS_CFG["repo"])
    page = page.replace("{validation}", '"/api/notes", { method: "POST", body: JSON.stringify({ month: "not-a-month", body: "" })')
    return HTMLResponse(page)


def _clean_rows():
    if not aggregates.enabled():
        return None
    try:
        return aggregates.load()["cleaning"]["clean_rows"]
    except Exception:
        return None


@app.get("/api/summary")
def summary(section: str = ""):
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


@app.get("/api/audit")
def get_audit(request: Request):
    if not audit.is_admin(request):
        raise HTTPException(401, "audit log is admin only (X-Admin-Key)")
    return {"entries": audit.entries()}


@app.get("/api/notes")
def get_notes(month: str = ""):
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    return {"notes": notes.list_notes(month if month in month_keys() else None)}


@app.post("/api/notes", status_code=201)
def post_note(n: NoteIn, request: Request):
    allowed, retry = _WRITE_LIMITER.allow(hardening.client_ip(request))
    if not allowed:
        raise HTTPException(429, "Too many writes from this address; try again in %d seconds" % retry)
    if not notes.enabled():
        raise HTTPException(503, "database not configured")
    body = " ".join(n.body.split())
    if n.month not in month_keys():
        raise HTTPException(400, "unknown month")
    if len(body) < 3 or len(body) > notes.NOTE_MAX:
        raise HTTPException(400, "note must be 3 to %d characters" % notes.NOTE_MAX)
    row = notes.add_note(n.month, body)
    if row is not None:
        audit.record(request, "create", "note", row.get("id"), {"month": n.month})
    if row is None:
        raise HTTPException(429, "note limit reached")
    return row
