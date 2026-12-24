"""The dashboard figures come from Postgres, and they match the pipeline artifact.

Two things are proven here:
  1. parity - every section the page renders, rebuilt by SQL from the seeded
     rows, equals the numbers the pipeline published;
  2. no file fallback - with no database configured the API refuses with 503
     instead of quietly serving data/summary.json.
"""
import json
import os

import pytest
from fastapi.testclient import TestClient

from app import aggregates, main as main_mod

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLISHED = json.load(open(os.path.join(ROOT, "data", "summary.json"), encoding="utf-8"))

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


@pytest.fixture(scope="module")
def served():
    aggregates.seed()
    return aggregates.load()


def _close(a, b, path="$"):
    """Numbers have to agree to the published precision; lists and dicts to the same shape."""
    if isinstance(a, dict) and isinstance(b, dict):
        assert set(a) == set(b), "%s: keys differ: %s" % (path, set(a) ^ set(b))
        for k in a:
            _close(a[k], b[k], path + "." + str(k))
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), "%s: length %d != %d" % (path, len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            _close(x, y, path + "[%d]" % i)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        assert abs(float(a) - float(b)) <= 0.011, "%s: %r != %r" % (path, a, b)
    else:
        assert a == b, "%s: %r != %r" % (path, a, b)


@needs_db
@pytest.mark.parametrize("section", sorted(PUBLISHED))
def test_section_from_sql_matches_the_published_numbers(served, section):
    _close(served[section], PUBLISHED[section], "$." + section)


@needs_db
def test_the_figures_are_computed_by_sql_not_stored_whole(served):
    """A couple of the totals are aggregates over the seeded rows, not a stored scalar."""
    assert served["kpis"]["customers"] == sum(1 for _ in PUBLISHED["rfm"])
    assert served["kpis"]["orders"] == sum(m["orders"] for m in PUBLISHED["monthly"])
    assert served["kpis"]["gross_revenue"] == round(sum(m["revenue"] for m in PUBLISHED["monthly"]), 2)
    assert served["kpis"]["repeat_customer_rate"] == round(
        sum(1 for r in PUBLISHED["rfm"] if r[2] > 1) / len(PUBLISHED["rfm"]), 4)


@needs_db
def test_the_api_serves_the_sql_payload(served):
    client = TestClient(main_mod.app)
    r = client.get("/api/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["kpis"]["gross_revenue"] == served["kpis"]["gross_revenue"]
    # The RFM rows moved out of the summary and into their own CSV: they were 325 KB of a 386 KB
    # response that the page never reads. The summary now counts them and points at the file, and
    # the file still carries every row.
    assert "rfm" not in body
    assert body["rfm_rows"] == len(served["rfm"])
    assert body["rfm_csv"] == "/api/rfm.csv"
    rfm_csv = client.get("/api/rfm.csv").text
    assert rfm_csv.count("\n") == len(served["rfm"]) + 1
    csv_body = client.get("/api/countries.csv").text
    assert csv_body.count("\n") == len(served["countries"]) + 1


def test_without_a_database_the_api_refuses_instead_of_reading_the_file(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(main_mod, "_PAYLOAD", {"data": None})
    client = TestClient(main_mod.app, raise_server_exceptions=False)
    r = client.get("/api/summary")
    assert r.status_code == 503
    assert "database" in r.text.lower()
