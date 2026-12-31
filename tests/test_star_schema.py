"""The star schema is exported from the database, and its keys hold."""
import csv

import pytest

from app import aggregates
from scripts.export_star import export

needs_db = pytest.mark.skipif(not aggregates.enabled(), reason="DATABASE_URL is not set")


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


@pytest.fixture()
def exported(tmp_path):
    return export(tmp_path), tmp_path


@needs_db
def test_the_export_writes_one_row_per_row_in_the_database(exported):
    counts, _ = exported
    conn = aggregates._connect()
    for table, name in (("retail_month", "fact_month"), ("retail_country_month", "fact_country_month"),
                        ("retail_customer", "fact_customer"), ("retail_weekday_hour", "fact_weekday_hour")):
        n = conn.execute("SELECT COUNT(*) AS n FROM " + table).fetchone()["n"]
        assert counts[name] == n, f"{name} is {counts[name]} rows, the database has {n}"


@needs_db
def test_every_fact_key_has_its_dimension_row(exported):
    _, path = exported
    dates = {r["date_key"] for r in _read(path / "dim_date.csv")}
    countries = {r["country"] for r in _read(path / "dim_country.csv")}
    segments = {r["segment"] for r in _read(path / "dim_segment.csv")}

    months = _read(path / "fact_month.csv")
    assert months, "the month fact is empty"
    assert {r["date_key"] for r in months} <= dates

    country_months = _read(path / "fact_country_month.csv")
    assert country_months, "the country-month fact is empty"
    assert {r["country"] for r in country_months} <= countries
    assert {r["date_key"] for r in country_months} <= dates

    customers = _read(path / "fact_customer.csv")
    assert customers, "the customer fact is empty"
    assert {r["segment"] for r in customers} <= segments


@needs_db
def test_no_value_came_back_as_a_python_bytes_literal(exported):
    counts, path = exported
    for name in counts:
        for row in _read(path / f"{name}.csv"):
            for value in row.values():
                assert not value.startswith("b'") and not value.startswith('b"'), f"{name}.csv carries {value!r}"


@needs_db
def test_the_committed_files_are_that_export(exported):
    counts, path = exported
    from pathlib import Path

    committed = Path(__file__).resolve().parents[1] / "data" / "star"
    for name, n in counts.items():
        shipped = _read(committed / f"{name}.csv")
        assert list(shipped[0].keys()) == list(_read(path / f"{name}.csv")[0].keys())
        assert len(shipped) == n, f"data/star/{name}.csv is stale: {n} rows in the database"
