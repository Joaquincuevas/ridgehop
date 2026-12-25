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
PROVIDENCIA, LO_BARNECHEA = "-33.42610,-70.61060", "-33.34970,-70.51780"  # a ridge in Santiago blocks this one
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


def in_view(page: Page, *selectors: str) -> None:
    """Each element is inside the screen and nothing covers its centre."""
    for sel in selectors:
        ok = page.locator(sel).evaluate(
            """(el) => {
              const b = el.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
              const top = document.elementFromPoint(x, y);
              return b.left >= 0 && b.right <= innerWidth && top !== null && el.contains(top);
            }"""
        )
        if not ok:
            raise SystemExit(f"{sel} is off the screen or covered")


def find_a_spot(page: Page, url: str, shot: str) -> None:
    """A ridge blocks A to B: the page offers a third radio, lists spots, and Back returns from checking a hop."""
    page.goto("about:blank")
    page.goto(f"{url}#a={PROVIDENCIA}&b={LO_BARNECHEA}&preset=meshtastic/ANZ/LONG_FAST&ha=2&hb=2")
    expect_result(page)
    expect(page.locator("#verdict")).to_have_text("unreachable")
    page.screenshot(path=f"web-map-{shot}-offer.png")
    page.locator("#spot-offer-btn").click()
    spots = page.locator("#spots-list li")
    expect(spots.first).to_be_visible(timeout=FIRST_CHECK_MS)
    expect(spots.first.locator(".badge")).to_have_text("reachable")
    expect(spots.first).to_contain_text("4 of 4 directions")
    expect(page.locator(".rh-marker.spot")).to_have_count(spots.count())
    page.wait_for_timeout(1500)  # smooth scrolling and map tiles
    in_view(page, "#spots .wm-title", "#spots-list li:first-child", "#map .rh-marker.a", "#map .rh-marker.spot.is-on")
    tops = {page.locator(b).bounding_box()["y"] for b in ("#check-btn", "#spot-btn", "#copy-btn")}  # type: ignore[index]
    if len(tops) != 1:
        raise SystemExit(f"the buttons do not fit on one line: {tops}")
    page.screenshot(path=f"web-map-{shot}-spots.png")
    spots.nth(1).locator("button").click()
    expect(page.locator(".rh-marker.spot.is-on")).to_have_text("2")
    listed = spots.first.locator("a").first.inner_text()
    spots.first.locator("a").first.click()
    expect_result(page)
    expect(page.locator("#spots")).to_be_hidden()
    margin = page.locator("#margin").inner_text()
    if margin not in listed:
        raise SystemExit(f"the list says {listed!r} and checking that hop says {margin!r}")
    page.go_back()
    expect(spots.first).to_be_visible(timeout=FIRST_CHECK_MS)
    page.locator("#hs-in").fill("5")
    page.locator("#hs-in").press("Enter")
    expect(page.locator("#spots-summary")).to_contain_text("at 5 m", timeout=FIRST_CHECK_MS)
    if not page.url.endswith("&spot=5"):
        raise SystemExit(f"the link does not keep the search: {page.url}")
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    if overflow > 0:
        raise SystemExit(f"the page is {overflow}px wider than the screen")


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
        find_a_spot(page, url, "5-desktop")
        phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        phone.on("pageerror", lambda e: errors.append(str(e)))
        phone.goto(url)
        phone.screenshot(path="web-map-4-phone.png", full_page=True)
        find_a_spot(phone, url, "6-phone")
        browser.close()
    server.shutdown()
    if errors:
        raise SystemExit("JavaScript errors:\n" + "\n".join(errors))
    print("web map: typed link, recent links, example and Find a spot all work")


if __name__ == "__main__":
    main()
