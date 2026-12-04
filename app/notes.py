"""Saved analyst notes in Postgres (visitors add a note against a month; everyone sees it)."""
import os

NOTE_MAX = 300
ROW_CAP = 500

_ready = False


def _connect():
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, connect_timeout=15)


def enabled():
    return os.environ.get("DATABASE_URL", "").startswith(("postgres://", "postgresql://"))


def init():
    global _ready
    if _ready:
        return
    con = _connect()
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS retail_notes (
            id BIGSERIAL PRIMARY KEY,
            month TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
        con.commit()
    finally:
        con.close()
    _ready = True


def list_notes(month=None):
    init()
    con = _connect()
    try:
        if month:
            cur = con.execute("SELECT id, month, body, created_at FROM retail_notes WHERE month = %s ORDER BY id DESC LIMIT 100", (month,))
        else:
            cur = con.execute("SELECT id, month, body, created_at FROM retail_notes ORDER BY id DESC LIMIT 100")
        rows = cur.fetchall()
        for r in rows:
            r["created_at"] = r["created_at"].isoformat()
        return rows
    finally:
        con.close()


def add_note(month, body):
    init()
    con = _connect()
    try:
        n = con.execute("SELECT count(*) AS n FROM retail_notes").fetchone()["n"]
        if n >= ROW_CAP:
            return None
        row = con.execute("INSERT INTO retail_notes (month, body) VALUES (%s, %s) RETURNING id, month, body, created_at", (month, body)).fetchone()
        con.commit()
        row["created_at"] = row["created_at"].isoformat()
        return row
    finally:
        con.close()
