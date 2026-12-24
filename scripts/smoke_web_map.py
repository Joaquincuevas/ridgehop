"""Open the web map in Chromium and use it as a visitor does. CI runs it; it needs network and playwright.

scripts/build_web_map.sh
uvx --from playwright playwright install chromium
uv run --no-project --with playwright python scripts/smoke_web_map.py
"""

from __future__ import annotations

import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

SITE = Path(__file__).resolve().parent.parent / "docs" / "site"
A, B = "-33.42530,-70.63310", "-33.39610,-70.53690"
FIRST_CHECK_MS = 180_000  # the first check downloads Pyodide and the model


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def expect_result(page: Page) -> None:
    expect(page.locator("#result")).to_be_visible(timeout=FIRST_CHECK_MS)
    expect(page.locator("#margin")).to_contain_text("dB")


def typed_link(page: Page, url: str) -> None:
    """One click on "Check link" is enough, straight after typing B."""
    page.goto(url)
    expect(page.locator("#recent")).to_be_hidden()
    page.screenshot(path="web-map-1-start.png")
    page.locator("#a-in").press_sequentially(A)
    page.locator("#b-in").press_sequentially(B)
    page.locator("#check-btn").click()
    expect_result(page)
    page.screenshot(path="web-map-2-result.png")


def comes_back(page: Page, url: str) -> None:
    """A new visit lists the link checked before, and one click opens it again."""
    page.goto("about:blank")
    page.goto(url)
    page.locator("#recent summary").click()
    expect(page.locator("#recent-list li")).to_have_count(1)
    page.screenshot(path="web-map-3-recent.png")
    page.locator("#recent-list a").click()
    expect(page.locator("#a-in")).to_have_value(A)
    expect_result(page)
    page.locator("#recent-clear").click()
    expect(page.locator("#recent")).to_be_hidden()


def example(page: Page, url: str) -> None:
    page.goto("about:blank")
    page.goto(url)
    page.locator("#example-btn").click()
    expect(page.locator("#b-in")).to_have_value(B)
    expect(page.locator("#example")).to_be_hidden()
    expect_result(page)


def main() -> None:
    handler = functools.partial(Quiet, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/playground/"
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        typed_link(page, url)
        comes_back(page, url)
        example(page, url)
        phone = browser.new_page(viewport={"width": 390, "height": 844})
        phone.goto(url)
        phone.screenshot(path="web-map-4-phone.png", full_page=True)
        browser.close()
    server.shutdown()
    if errors:
        raise SystemExit("JavaScript errors:\n" + "\n".join(errors))
    print("web map: typed link, recent links and example all work")


if __name__ == "__main__":
    main()
