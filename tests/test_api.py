"""API tests: headers, gzip, the JSON error shape and the write limiter."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app import hardening

client = TestClient(app, raise_server_exceptions=False)

# These three read the summary, which is built from Postgres. With no database the app answers 503
# by design, so they skip with that reason instead of failing and making a local run look broken.
# CI always has one, so they run there.
needs_db = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"),
    reason="needs Postgres: the summary is built from the database, and without one the app answers 503 by design",
)


def test_health_answers_and_carries_a_request_id():
    r = client.get("/api/health")
    # The answer has to agree with its own dependency check: 200 when the database answers, 503 when not.
    body = r.json()
    assert "checks" in body and "db" in body["checks"]
    assert body["ok"] == body["checks"]["db"]["ok"]
    assert r.status_code == (200 if body["ok"] else 503)
    assert r.headers["X-Request-ID"]


def test_the_status_endpoint_carries_the_ci_numbers():
    r = client.get("/api/ops/status")
    assert r.status_code == 200
    body = r.json()
    assert isinstance(body.get("ci"), dict)
    assert body["live"]["health"] in ("ok", "degraded")


def test_the_status_page_renders():
    """Nine rows, one per item of the client's standard, in his order."""
    r = client.get("/status")
    assert r.status_code == 200
    assert r.text.count("<tr>") == 9
    for title in ("Database and API", "Tests and coverage", "CI/CD and staging", "Security", "Performance",
                  "Monitoring and restore", "Documentation", "Seed data and limits", "Demo video and case study"):
        assert title in r.text, title


def test_the_caller_request_id_is_echoed():
    r = client.get("/api/health", headers={"X-Request-ID": "trace-42"})
    assert r.headers["X-Request-ID"] == "trace-42"


def test_security_headers_are_set():
    h = client.get("/api/health").headers
    assert h["X-Content-Type-Options"] == "nosniff"
    assert h["X-Frame-Options"] == "DENY"
    assert h["Referrer-Policy"] == "same-origin"


def test_an_unexpected_error_returns_json_not_html():
    app.add_api_route("/api/_boom", lambda: 1 / 0, methods=["GET"])
    try:
        r = client.get("/api/_boom")
    finally:
        app.router.routes = [rt for rt in app.router.routes if getattr(rt, "path", "") != "/api/_boom"]
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "server_error"
    assert r.json()["error"]["request_id"]


def test_the_limiter_counts_and_expires():
    lim = hardening.WindowLimiter(limit=2, window_seconds=60)
    assert lim.allow("a")[0] is True
    assert lim.allow("a")[0] is True
    ok, retry = lim.allow("a")
    assert ok is False and retry > 0
    assert lim.allow("b")[0] is True


@needs_db
def test_large_json_is_gzipped():
    r = client.get("/api/summary", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200
    assert len(r.content) > hardening.GZIP_MIN_BYTES
    assert r.headers.get("content-encoding") == "gzip"


@needs_db
def test_a_section_request_returns_only_that_section():
    full = client.get("/api/summary").json()
    name = next(k for k, v in full.items() if isinstance(v, (dict, list)))
    part = client.get("/api/summary", params={"section": name})
    assert part.status_code == 200
    assert set(part.json()) <= {name}
    assert len(part.content) < len(client.get("/api/summary").content)


@needs_db
def test_an_unknown_section_is_rejected():
    r = client.get("/api/summary", params={"section": "not_a_section"})
    assert r.status_code == 400
