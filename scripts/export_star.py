"""Export the dashboard's star schema from Postgres, as CSV a BI tool can load.

The dashboard's own tables are already in the database (app/aggregates.py loads the published cube
into them); this writes them out as a star: a fact per business event, and a dimension per thing you
filter by. Nothing here is typed by hand.

    DATABASE_URL=... python scripts/export_star.py [out_dir]
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "star"

# Dimensions first, then the facts that point at them. Each dimension is written from what the
# facts reference, so the model never carries a key with no row behind it.
FILES: list[tuple[str, str]] = [
    ("dim_date", """
        SELECT month AS date_key,
               SUBSTRING(month, 1, 4)::int AS year,
               SUBSTRING(month, 6, 2)::int AS month_num
        FROM retail_month ORDER BY 1
    """),
    ("dim_country", """
        SELECT c.country, c.customers, c.units
        FROM retail_country c
        WHERE EXISTS (SELECT 1 FROM retail_country_month m WHERE m.country = c.country)
        ORDER BY c.country
    """),
    ("dim_product", "SELECT sku, name, rank FROM retail_product ORDER BY rank"),
    ("dim_segment", "SELECT DISTINCT segment FROM retail_customer ORDER BY segment"),
    ("fact_month", """
        SELECT month AS date_key, revenue, orders, customers, units, returns,
               ROUND(revenue / NULLIF(orders, 0), 2) AS revenue_per_order
        FROM retail_month ORDER BY month
    """),
    ("fact_country_month", """
        SELECT country, month AS date_key, revenue, orders, returns
        FROM retail_country_month ORDER BY month, country
    """),
    ("fact_customer", """
        SELECT customer_id, segment, recency_days, frequency, monetary, r, f, m
        FROM retail_customer ORDER BY customer_id
    """),
    ("fact_weekday_hour", """
        SELECT dow, hour, revenue FROM retail_weekday_hour ORDER BY dow, hour
    """),
]


def _cell(value):
    """A driver can hand back bytes on a database whose encoding it cannot read; CSV needs text."""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def _connect():
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def export(out: Path, conn=None) -> dict:
    """Write every file above and return the row count written for each."""
    conn = conn or _connect()
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, sql in FILES:
        rows = conn.execute(sql).fetchall()
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if rows:
                writer.writerow(list(rows[0].keys()))
                for row in rows:
                    writer.writerow([_cell(row[k]) for k in rows[0].keys()])
        counts[name] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://")):
        print("DATABASE_URL is required: this exports the real database, not a sample", file=sys.stderr)
        return 2
    counts = export(Path(argv[0]) if argv else DEFAULT_OUT)
    for name, n in counts.items():
        print(f"{name}: {n} rows")
    if not counts.get("fact_month"):
        print("no month facts: the export is only headers", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
