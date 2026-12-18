"""End-to-end checks against a running deployment of the app.

    python tests/e2e.py http://127.0.0.1:8000

Prints one line per check and a RESULT line the pipeline parses. Exit code 1 on any failure.
"""
import sys

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
passed = 0
failed = 0


def check(name, fn):
    global passed, failed
    try:
        fn()
        passed += 1
        print("PASS " + name)
    except Exception as exc:  # noqa: BLE001
        failed += 1
        print("FAIL {} :: {}".format(name, exc))


def get(path, **kw):
    return httpx.get(BASE + path, timeout=20, **kw)


def test_health():
    r = get("/api/health")
    assert r.status_code in (200, 503), r.status_code
    body = r.json()
    assert "checks" in body and "db" in body["checks"], body
    assert body["ok"] == body["checks"]["db"]["ok"], "health and its own check disagree"


def test_status():
    r = get("/api/ops/status")
    assert r.status_code == 200, r.status_code
    body = r.json()
    assert "ci" in body and "live" in body, body


def test_status_page():
    r = get("/status")
    assert r.status_code == 200, r.status_code
    assert "Status" in r.text and "Coverage" in r.text


def test_summary():
    r = get("/api/summary")
    assert r.status_code == 200, r.status_code
    assert isinstance(r.json(), dict) and r.json(), "empty summary"


def test_unknown_section_is_refused():
    r = get("/api/summary?section=not_a_section")
    assert r.status_code == 400, r.status_code


def test_unknown_route_is_404():
    r = get("/api/definitely-not-a-route")
    assert r.status_code == 404, r.status_code


def test_request_id_is_echoed():
    r = get("/api/summary", headers={"x-request-id": "e2e-request-id"})
    assert r.headers.get("x-request-id") == "e2e-request-id", r.headers.get("x-request-id")


def test_security_headers():
    r = get("/api/summary")
    assert r.headers.get("x-content-type-options") == "nosniff", r.headers
    assert r.headers.get("x-frame-options") == "DENY", r.headers


for name, fn in [
    ("health checks the database", test_health),
    ("status endpoint carries the CI numbers", test_status),
    ("status page renders", test_status_page),
    ("/api/summary answers", test_summary),
    ("an unknown section is refused", test_unknown_section_is_refused),
    ("an unknown route is 404", test_unknown_route_is_404),
    ("the request id is echoed", test_request_id_is_echoed),
    ("the security headers are set", test_security_headers),
]:
    check(name, fn)

print("RESULT: {} passed, {} failed".format(passed, failed))
sys.exit(1 if failed else 0)
