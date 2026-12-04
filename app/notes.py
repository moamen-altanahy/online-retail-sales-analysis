"""Saved analyst notes in Postgres (visitors add a note against a month; everyone sees it)."""
import os
import time

NOTE_MAX = 300
ROW_CAP = 500
TABLE = "retail_notes"

_ready = False


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=10)


def _retry(fn, attempts=3):
    """The database sleeps when idle; retry the first cold connection instead of failing the request."""
    import psycopg
    last = None
    for i in range(attempts):
        try:
            return fn()
        except psycopg.OperationalError as exc:
            last = exc
            time.sleep(0.7 * (i + 1))
    raise last


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def init():
    global _ready
    if _ready:
        return

    def run():
        con = _connect()
        try:
            con.execute("CREATE TABLE IF NOT EXISTS " + TABLE + """ (
                id BIGSERIAL PRIMARY KEY,
                month TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
            con.commit()
        finally:
            con.close()

    _retry(run)
    _ready = True


def list_notes(month=None):
    init()

    def run():
        con = _connect()
        try:
            if month:
                cur = con.execute("SELECT id, month, body, created_at FROM " + TABLE +
                                  " WHERE month = %s ORDER BY id DESC LIMIT 100", (month,))
            else:
                cur = con.execute("SELECT id, month, body, created_at FROM " + TABLE +
                                  " ORDER BY id DESC LIMIT 100")
            rows = cur.fetchall()
            for r in rows:
                r["created_at"] = r["created_at"].isoformat()
            return rows
        finally:
            con.close()

    return _retry(run)


def add_note(month, body):
    init()

    def run():
        con = _connect()
        try:
            n = con.execute("SELECT count(*) AS n FROM " + TABLE).fetchone()["n"]
            if n >= ROW_CAP:
                return None
            row = con.execute("INSERT INTO " + TABLE + " (month, body) VALUES (%s, %s) RETURNING id, month, body, created_at",
                              (month, body)).fetchone()
            con.commit()
            row["created_at"] = row["created_at"].isoformat()
            return row
        finally:
            con.close()

    return _retry(run)
