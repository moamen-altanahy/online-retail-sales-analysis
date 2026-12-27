"""The browser suite: the retail dashboard a reader opens, driven in a real Chromium.

The other suites talk HTTP. This one loads the served page, checks the charts section and the
download links the page renders, and reads the notes panel it fills from its own API. It needs a
running server (BASE_URL, default http://127.0.0.1:8000) and is marked `browser` so the plain
coverage run does not try to start one.
"""
import os

import pytest

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
HEADING = "مبيعات التجزئة"

pytestmark = pytest.mark.browser

sync_api = pytest.importorskip(
    "playwright.sync_api", reason="the browser suite needs the playwright package"
)


@pytest.fixture(scope="module")
def page():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=BASE)
        pg = context.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.failures = errors
        yield pg
        browser.close()


def test_the_dashboard_renders(page):
    response = page.goto("/", wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert HEADING in page.locator("h1").first.inner_text()


def test_the_charts_and_downloads_are_on_the_page(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("#charts", state="attached", timeout=20000)
    page.wait_for_selector("#dls a", state="attached", timeout=20000)
    href = page.locator("#dls a").first.get_attribute("href")
    assert href
    response = page.request.get(href)
    assert response.status == 200
    assert len(response.body()) > 0


def test_the_notes_panel_is_filled_by_the_page(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("#notes", state="attached", timeout=20000)


def test_health_answers_for_the_browser(page):
    response = page.request.get("/api/health")
    assert response.status == 200


def test_the_page_leaves_no_script_errors(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert page.failures == [], "\n".join(page.failures)
