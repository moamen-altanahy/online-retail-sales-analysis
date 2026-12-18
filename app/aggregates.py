"""Dashboard aggregates, served from Postgres.

Every number the page shows is a row in these tables and every figure is a SQL
query.  The published pipeline artifact (data/summary.json) is used once, to
seed the database, and is never read while answering a request.
"""
import json
import os
import time

TABLES = (
    "retail_month",
    "retail_country",
    "retail_country_month",
    "retail_country_top",
    "retail_product",
    "retail_weekday_hour",
    "retail_customer",
    "retail_cohort",
    "retail_meta",
)

DDL = (
    """CREATE TABLE IF NOT EXISTS retail_month (
        month TEXT PRIMARY KEY,
        revenue NUMERIC(14,2) NOT NULL,
        orders INTEGER NOT NULL,
        customers INTEGER NOT NULL,
        units BIGINT NOT NULL,
        returns NUMERIC(14,2) NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS retail_country (
        country TEXT PRIMARY KEY,
        customers INTEGER NOT NULL,
        units BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS retail_country_month (
        country TEXT NOT NULL,
        month TEXT NOT NULL,
        revenue NUMERIC(14,2) NOT NULL,
        orders INTEGER NOT NULL,
        returns NUMERIC(14,2) NOT NULL,
        PRIMARY KEY (country, month))""",
    """CREATE TABLE IF NOT EXISTS retail_country_top (
        country TEXT NOT NULL,
        rank INTEGER NOT NULL,
        sku TEXT NOT NULL,
        name TEXT NOT NULL,
        revenue NUMERIC(14,2) NOT NULL,
        units BIGINT NOT NULL,
        PRIMARY KEY (country, rank))""",
    """CREATE TABLE IF NOT EXISTS retail_product (
        rank INTEGER PRIMARY KEY,
        sku TEXT NOT NULL,
        name TEXT NOT NULL,
        revenue NUMERIC(14,2) NOT NULL,
        units BIGINT NOT NULL,
        orders INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS retail_weekday_hour (
        dow INTEGER NOT NULL,
        hour INTEGER NOT NULL,
        revenue NUMERIC(14,2) NOT NULL,
        PRIMARY KEY (dow, hour))""",
    """CREATE TABLE IF NOT EXISTS retail_customer (
        customer_id INTEGER PRIMARY KEY,
        recency_days INTEGER NOT NULL,
        frequency INTEGER NOT NULL,
        monetary NUMERIC(14,2) NOT NULL,
        r INTEGER NOT NULL,
        f INTEGER NOT NULL,
        m INTEGER NOT NULL,
        segment TEXT NOT NULL,
        country TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS retail_cohort (
        cohort TEXT NOT NULL,
        month_index INTEGER NOT NULL,
        customers INTEGER NOT NULL,
        PRIMARY KEY (cohort, month_index))""",
    """CREATE TABLE IF NOT EXISTS retail_meta (
        key TEXT PRIMARY KEY,
        value JSONB NOT NULL)""",
)

# The meta table holds the handful of scalars the pipeline measured over the raw
# invoice lines (row counts, cancelled invoices, the exact date span).  Every
# other figure below is computed by SQL over the seeded rows.

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "summary.json")

_ready = False


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            for stmt in DDL:
                con.execute(stmt)
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def is_seeded():
    init()

    def run():
        con = _connect()
        try:
            return con.execute("SELECT count(*)::int AS n FROM retail_customer").fetchone()["n"] > 0
        finally:
            con.close()

    return _retry(run)


COLS = {
    "retail_month": "(month, revenue, orders, customers, units, returns)",
    "retail_country": "(country, customers, units)",
    "retail_country_month": "(country, month, revenue, orders, returns)",
    "retail_country_top": "(country, rank, sku, name, revenue, units)",
    "retail_product": "(rank, sku, name, revenue, units, orders)",
    "retail_weekday_hour": "(dow, hour, revenue)",
    "retail_customer": "(customer_id, recency_days, frequency, monetary, r, f, m, segment, country)",
    "retail_cohort": "(cohort, month_index, customers)",
}

SEED_LOCK = 918273645


def _build_rows(payload):
    months = payload["months"]
    country_rows = []
    country_top = []
    country_month = []
    for name, c in payload["countries"].items():
        country_rows.append((name, c["customers"], c["units"]))
        for i, m in enumerate(months):
            country_month.append((name, m, c["mr"][i], c["mo"][i], c["mret"][i]))
        for i, t in enumerate(c["top"], start=1):
            country_top.append((name, i, t["sku"], t["name"], t["rev"], t["units"]))

    rows = {
        "retail_month": [(m["m"], m["revenue"], m["orders"], m["customers"], m["units"], m["returns"])
                         for m in payload["monthly"]],
        "retail_country": country_rows,
        "retail_country_month": country_month,
        "retail_country_top": country_top,
        "retail_product": [(i, p["sku"], p["name"], p["rev"], p["units"], p["orders"])
                           for i, p in enumerate(payload["top_products"], start=1)],
        "retail_weekday_hour": [(dow, hour, value)
                                for dow, row in enumerate(payload["weekday_hour"])
                                for hour, value in enumerate(row)],
        "retail_customer": [(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8])
                            for r in payload["rfm"]],
        "retail_cohort": [(payload["cohort"]["cohorts"][i], j, n)
                          for i, row in enumerate(payload["cohort"]["matrix"])
                          for j, n in enumerate(row)],
    }
    meta = {
        "cleaning": payload["cleaning"],
        "cancel_invoices": payload["kpis"]["cancel_invoices"],
        "products": payload["kpis"]["products"],
        "date_from": payload["kpis"]["date_from"],
        "date_to": payload["kpis"]["date_to"],
        "guest_revenue_share": payload["kpis"]["guest_revenue_share"],
        "rfm_ref_date": payload["rfm_ref_date"],
    }
    return rows, meta


def _seed_into(con, rows, meta):
    with con.cursor() as cur:
        cur.execute("TRUNCATE " + ", ".join(TABLES))
        for table, values in rows.items():
            if not values:
                continue
            cur.executemany("INSERT INTO " + table + " " + COLS[table] + " VALUES (" +
                            ",".join(["%s"] * len(values[0])) + ")", values)
        cur.executemany("INSERT INTO retail_meta (key, value) VALUES (%s, %s::jsonb)",
                        [(k, json.dumps(v)) for k, v in meta.items()])


def seed(payload=None):
    """Load the pipeline artifact into the tables.  Safe to run again: it replaces."""
    if payload is None:
        with open(DATA, encoding="utf-8") as fh:
            payload = json.load(fh)
    init()
    rows, meta = _build_rows(payload)

    def run():
        con = _connect()
        try:
            _seed_into(con, rows, meta)
            con.commit()
        finally:
            con.close()

    _retry(run)
    return {table: len(values) for table, values in rows.items()}


def ensure_seeded():
    """A fresh database (a new staging project, a restored one) fills itself once.

    Two instances can start at the same moment on a serverless platform, so the
    check-and-fill runs under an advisory lock: one fills, the other waits.
    """
    if is_seeded():
        return False
    rows, meta = _build_rows(json.load(open(DATA, encoding="utf-8")))

    def run():
        con = _connect()
        try:
            con.execute("SELECT pg_advisory_lock(%s)", (SEED_LOCK,))
            try:
                if con.execute("SELECT count(*)::int AS n FROM retail_customer").fetchone()["n"]:
                    return False
                _seed_into(con, rows, meta)
                con.commit()
                return True
            finally:
                con.execute("SELECT pg_advisory_unlock(%s)", (SEED_LOCK,))
                con.commit()
        finally:
            con.close()

    return _retry(run)


def _rows(con, sql, args=None):
    with con.cursor() as cur:
        cur.execute(sql, args or ())
        return cur.fetchall()


def _meta(con):
    out = {}
    for row in _rows(con, "SELECT key, value FROM retail_meta"):
        out[row["key"]] = row["value"]
    return out


def load():
    """The payload the page consumes, assembled by SQL."""
    init()

    def run():
        con = _connect()
        try:
            return _build(con)
        finally:
            con.close()

    return _retry(run)


def _build(con):
    meta = _meta(con)
    months = [r["month"] for r in _rows(con, "SELECT month FROM retail_month ORDER BY month")]

    monthly = [{"m": r["month"], "revenue": float(r["revenue"]), "orders": r["orders"],
                "customers": r["customers"], "units": r["units"], "returns": float(r["returns"])}
               for r in _rows(con, "SELECT * FROM retail_month ORDER BY month")]

    totals = _rows(con, """SELECT sum(revenue) AS gross, sum(returns) AS returns, sum(orders) AS orders,
                                  sum(units) AS units FROM retail_month""")[0]
    gross = float(totals["gross"])
    returns = float(totals["returns"])
    customers = _rows(con, "SELECT count(*)::int AS n FROM retail_customer")[0]["n"]
    country_count = _rows(con, "SELECT count(*)::int AS n FROM retail_country")[0]["n"]
    repeat = _rows(con, """SELECT (count(*) FILTER (WHERE frequency > 1))::numeric / count(*) AS share
                             FROM retail_customer""")[0]["share"]
    top10 = _rows(con, """WITH ranked AS (
                             SELECT monetary,
                                    ntile(10) OVER (ORDER BY monetary DESC) AS decile,
                                    sum(monetary) OVER () AS total
                               FROM retail_customer)
                          SELECT sum(monetary) FILTER (WHERE decile = 1) / max(total) AS share FROM ranked""")[0]["share"]

    kpis = {
        "gross_revenue": round(gross, 2),
        "returns_value": round(returns, 2),
        "net_revenue": round(gross - returns, 2),
        "orders": totals["orders"],
        "cancel_invoices": meta["cancel_invoices"],
        "customers": customers,
        "units": totals["units"],
        "aov": round(gross / totals["orders"], 2) if totals["orders"] else 0.0,
        "products": meta["products"],
        "countries": country_count,
        "date_from": meta["date_from"],
        "date_to": meta["date_to"],
        "guest_revenue_share": meta["guest_revenue_share"],
        "repeat_customer_rate": round(float(repeat), 4),
        "top10pct_revenue_share": round(float(top10), 4),
    }

    countries = {}
    for row in _rows(con, """SELECT country, sum(revenue) AS rev, sum(orders) AS orders, sum(returns) AS returns
                               FROM retail_country_month GROUP BY country"""):
        countries[row["country"]] = {"rev": round(float(row["rev"]), 2), "orders": row["orders"],
                                     "returns": round(float(row["returns"]), 2)}
    for row in _rows(con, "SELECT country, customers, units FROM retail_country"):
        entry = countries.setdefault(row["country"], {})
        entry["customers"] = row["customers"]
        entry["units"] = row["units"]
    for row in _rows(con, "SELECT country, month, revenue, orders, returns FROM retail_country_month ORDER BY country, month"):
        entry = countries[row["country"]]
        entry.setdefault("mr", []).append(float(row["revenue"]))
        entry.setdefault("mo", []).append(row["orders"])
        entry.setdefault("mret", []).append(float(row["returns"]))
    tops = {}
    for row in _rows(con, "SELECT country, sku, name, revenue, units FROM retail_country_top ORDER BY country, rank"):
        tops.setdefault(row["country"], []).append({"sku": row["sku"], "name": row["name"],
                                                    "rev": float(row["revenue"]), "units": row["units"]})
    for name, entry in countries.items():
        entry["top"] = tops.get(name, [])
        for key in ("mr", "mo", "mret"):
            entry.setdefault(key, [])

    top_products = [{"sku": r["sku"], "name": r["name"], "rev": float(r["revenue"]),
                     "units": r["units"], "orders": r["orders"]}
                    for r in _rows(con, "SELECT * FROM retail_product ORDER BY rank")]

    grid = [[0.0] * 24 for _ in range(7)]
    for row in _rows(con, "SELECT dow, hour, revenue FROM retail_weekday_hour"):
        grid[row["dow"]][row["hour"]] = float(row["revenue"])

    segments = {}
    for row in _rows(con, """SELECT segment, count(*)::int AS customers, sum(monetary) AS revenue,
                                    round(avg(recency_days), 1) AS avg_recency,
                                    round(avg(frequency), 2) AS avg_freq
                               FROM retail_customer GROUP BY segment"""):
        segments[row["segment"]] = {"customers": row["customers"], "revenue": round(float(row["revenue"]), 2),
                                    "avg_recency": float(row["avg_recency"]), "avg_freq": float(row["avg_freq"])}

    rfm = [[r["customer_id"], r["recency_days"], r["frequency"], float(r["monetary"]),
            r["r"], r["f"], r["m"], r["segment"], r["country"]]
           for r in _rows(con, "SELECT * FROM retail_customer ORDER BY customer_id")]

    cohorts = [r["cohort"] for r in _rows(con, "SELECT DISTINCT cohort FROM retail_cohort ORDER BY cohort")]
    matrix = []
    for name in cohorts:
        row = _rows(con, "SELECT customers FROM retail_cohort WHERE cohort = %s ORDER BY month_index", (name,))
        matrix.append([r["customers"] for r in row])

    return {
        "cleaning": meta["cleaning"],
        "kpis": kpis,
        "months": months,
        "monthly": monthly,
        "countries": countries,
        "top_products": top_products,
        "weekday_hour": grid,
        "rfm_ref_date": meta["rfm_ref_date"],
        "rfm_segments": segments,
        "rfm": rfm,
        "cohort": {"cohorts": cohorts, "matrix": matrix},
    }
