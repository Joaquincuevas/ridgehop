"""Open the web map in Chromium and use it as a visitor does. CI runs it; it needs network and playwright.

scripts/build_web_map.sh
uvx --from playwright playwright install chromium
uv run --no-project --with playwright python scripts/smoke_web_map.py
"""

from __future__ import annotations

import functools
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Page, Route, expect, sync_playwright

SITE = Path(__file__).resolve().parent.parent / "docs" / "site"
A, B = "-33.42530,-70.63310", "-33.39610,-70.53690"
PROVIDENCIA, LO_BARNECHEA = "-33.42610,-70.61060", "-33.34970,-70.51780"  # a ridge in Santiago blocks this one
TOPO_TILES = "https://*.tile.opentopomap.org/**"
PLACE_API = "https://nominatim.openstreetmap.org/**"
WASM_FILE = "**/ridgehop_itm.wasm"
FIRST_CHECK_MS = 180_000  # the first check downloads Pyodide and the model


PLACES = [  # what Nominatim answers, shortened; CI never calls the real service, which is for people
    {
        "lat": "-33.4253",
        "lon": "-70.6331",
        "type": "peak",
        "display_name": "Cerro San Cristóbal, Providencia, Santiago, Región Metropolitana de Santiago, Chile",
        "boundingbox": ["-33.4254", "-33.4252", "-70.6332", "-70.6330"],
    },
    {
        "lat": "7.7669",
        "lon": "-72.2250",
        "type": "administrative",
        "display_name": "San Cristóbal, Táchira, Venezuela",
        "boundingbox": ["7.70", "7.83", "-72.27", "-72.15"],
    },
]
MARKUP = [{**PLACES[0], "display_name": "<img src=x onerror=alert(1)>, Chile"}]


class FakeNominatim:
    """Stands in for OpenStreetMap's search on every page of this run, and records what the page asked it."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.down = False

    def __call__(self, route: Route) -> None:
        query = parse_qs(urlsplit(route.request.url).query)
        self.asked.append(query["q"][0])
        if set(query) != {"q", "format", "limit"}:
            raise SystemExit(f"the search sends more than the name: {route.request.url}")
        if self.down:
            route.abort()
            return
        found = {"Cerro San Cristóbal": PLACES, "Markup": MARKUP}.get(query["q"][0], [])
        route.fulfill(json=found, headers={"Access-Control-Allow-Origin": "*"})


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def expect_result(page: Page) -> None:
    expect(page.locator("#result")).to_be_visible(timeout=FIRST_CHECK_MS)
    expect(page.locator("#margin")).to_contain_text("dB")


def expect_model(page: Page, expected: str) -> None:
    actual = page.evaluate("document.documentElement.dataset.itmModel")
    if actual != expected:
        raise SystemExit(f"expected ITM model {expected!r}, got {actual!r}")


def typed_link(page: Page, url: str) -> str:
    """One click on "Check link" is enough, straight after typing B."""
    page.goto(url)
    expect(page.locator("#recent")).to_be_hidden()
    page.screenshot(path="web-map-1-start.png")
    page.locator("#a-in").press_sequentially(A)
    page.locator("#b-in").press_sequentially(B)
    page.locator("#check-btn").click()
    expect_result(page)
    expect_model(page, "rust-wasm")
    page.screenshot(path="web-map-2-result.png")
    return page.locator("#margin").inner_text()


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


def coloured(page: Page, x: float, y: float) -> str:
    """What the coverage image shows at a fraction of its width and height: "reachable", "marginal" or "nothing"."""
    r, g, _, a = page.locator("#map .leaflet-image-layer").evaluate(
        """async (img, [x, y]) => {
          await img.decode();
          const c = document.createElement("canvas");
          [c.width, c.height] = [img.naturalWidth, img.naturalHeight];
          const ctx = c.getContext("2d");
          ctx.drawImage(img, 0, 0);
          return [...ctx.getImageData(Math.floor(x * c.width), Math.floor(y * c.height), 1, 1).data];
        }""",
        [x, y],
    )
    return "nothing" if a == 0 else "reachable" if g > r else "marginal"


def how_far_a_reaches(page: Page, url: str, shot: str, *, expected_model: str = "rust-wasm") -> str:
    """A alone is enough: the map is coloured while it works, B can be put on it, and the link opens it again."""
    page.goto("about:blank")
    page.goto(url)
    page.locator("#cover-btn").click()
    expect(page.locator("#status")).to_have_text("Place A first: click the map or type its coordinates.")
    page.locator("#a-in").fill(A)
    page.locator("#cover-btn").click()
    if expected_model == "python":
        expect(page.locator("#status")).to_contain_text("%", timeout=FIRST_CHECK_MS)
        expect(page.locator("#map .leaflet-image-layer")).to_have_count(1)
        for button in ("#check-btn", "#spot-btn", "#cover-btn"):
            expect(page.locator(button)).to_be_disabled()
        page.wait_for_timeout(700)
        page.screenshot(path=f"web-map-{shot}-coverage-working.png")
    expect(page.locator("#cover")).to_be_visible(timeout=FIRST_CHECK_MS)
    expect_model(page, expected_model)
    expect(page.locator("#status")).to_be_empty()
    summary = page.locator("#cover-summary").inner_text()
    if not re.match(r"Within 10 km, A at 2 m reaches another radio .* in \d\d% of the circle", summary):
        raise SystemExit(f"unexpected summary: {summary}")
    page.wait_for_timeout(1500)  # smooth scrolling and map tiles
    in_view(page, "#cover .wm-title", "#cover-in", "#map .rh-marker.a")
    # San Cristóbal sees the city to the west; its own ridge hides the south-east. The corners are outside the circle.
    seen = [coloured(page, *at) for at in ((0.2, 0.55), (0.7, 0.85), (0.02, 0.02))]
    if seen != ["reachable", "nothing", "nothing"]:
        raise SystemExit(f"west, south-east and outside show {seen}")
    page.screenshot(path=f"web-map-{shot}-coverage.png")

    # A click on the colours puts B there, keeps them, and "Check link" agrees with them.
    box = page.locator("#map .leaflet-image-layer").bounding_box()
    page.mouse.click(box["x"] + 0.3 * box["width"], box["y"] + 0.55 * box["height"])  # type: ignore[index]
    expect(page.locator("#b-in")).not_to_have_value("")
    expect(page.locator("#cover")).to_be_visible()
    expect(page.locator("#map .leaflet-image-layer")).to_have_count(1)
    shared = page.url
    page.locator("#check-btn").click()
    expect_result(page)
    expect(page.locator("#verdict")).to_have_text("reachable")
    expect(page.locator("#cover")).to_be_hidden()
    expect(page.locator("#map .leaflet-image-layer")).to_have_count(0)
    if "cover=" in page.url:
        raise SystemExit(f"the link still opens the coverage: {page.url}")

    page.locator("#cover-btn").click()  # the same circle again is not computed twice
    expect(page.locator("#cover")).to_be_visible(timeout=2000)
    page.locator("#cover-in").select_option("5")
    expect(page.locator("#cover-summary")).to_contain_text("Within 5 km", timeout=FIRST_CHECK_MS)

    page.goto("about:blank")
    page.goto(shared)
    expect(page.locator("#cover-btn")).to_be_disabled(timeout=FIRST_CHECK_MS)
    page.locator("#ha-in").fill("10")  # a change while it works stops it
    page.locator("#ha-in").press("Tab")
    expect(page.locator("#status")).to_be_empty()
    expect(page.locator("#map .leaflet-image-layer")).to_have_count(0)
    expect(page.locator("#cover-btn")).to_be_enabled()
    page.wait_for_timeout(500)
    expect(page.locator("#cover")).to_be_hidden()
    overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    if overflow > 0:
        raise SystemExit(f"the page is {overflow}px wider than the screen")
    return summary


def python_fallback(page: Page, url: str, wasm_margin: str, wasm_summary: str) -> None:
    """When ridgehop_itm.wasm is blocked, the page silently falls back to Python ITM with identical results."""
    page.route(WASM_FILE, lambda route: route.abort())
    page.goto(f"{url}#a={A}&b={B}&preset=meshtastic/US/LONG_FAST&ha=2&hb=2")
    expect_result(page)
    expect_model(page, "python")
    py_margin = page.locator("#margin").inner_text()
    if py_margin != wasm_margin:
        raise SystemExit(f"Python fallback margin {py_margin!r} != Rust WASM {wasm_margin!r}")
    py_summary = how_far_a_reaches(page, url, "9-fallback", expected_model="python")
    if py_summary != wasm_summary:
        raise SystemExit(f"Python fallback coverage summary {py_summary!r} != Rust WASM {wasm_summary!r}")


def stalled_wasm_fallback(page: Page, url: str, wasm_margin: str) -> None:
    """When ridgehop_itm.wasm stalls, the timeout aborts it and the page falls back to Python ITM."""
    page.route(WASM_FILE, lambda _route: None)
    page.goto(f"{url}#a={A}&b={B}&preset=meshtastic/US/LONG_FAST&ha=2&hb=2")
    expect_result(page)
    expect_model(page, "python")
    py_margin = page.locator("#margin").inner_text()
    if py_margin != wasm_margin:
        raise SystemExit(f"stalled-WASM fallback margin {py_margin!r} != Rust WASM {wasm_margin!r}")


def go_to_a_place(page: Page, url: str, osm: FakeNominatim, shot: str) -> None:
    """Search a hill, pick another result, then no result, no service, and coordinates, which are never sent."""
    osm.asked.clear()
    page.goto("about:blank")
    page.goto(url)
    box, status, found = page.locator("#place-in"), page.locator("#place-status"), page.locator("#place-list button")
    box.press_sequentially("Cerro San Cristóbal")
    if osm.asked:
        raise SystemExit("the page searched while typing")
    box.press("Enter")
    expect(status).to_contain_text("Map moved to Cerro San Cristóbal.")
    expect(found).to_have_count(2)
    expect(found.first).to_have_attribute("aria-pressed", "true")
    page.wait_for_timeout(1500)  # map tiles
    in_view(page, "#place-in", "#place-btn", "#place-list li:first-child", "#a-in")
    pin_in_view(page)
    page.screenshot(path=f"web-map-{shot}-place.png")
    found.nth(1).click()
    expect(status).to_contain_text("Map moved to San Cristóbal.")
    expect(found.nth(1)).to_have_attribute("aria-pressed", "true")

    box.fill("cerro san cristóbal")
    page.locator("#place-btn").click()
    expect(status).to_contain_text("Map moved to Cerro San Cristóbal.")
    if osm.asked != ["Cerro San Cristóbal"]:
        raise SystemExit(f"the same search was sent twice: {osm.asked}")

    box.fill("Xyzzy")
    box.press("Enter")
    expect(status).to_contain_text("found no place called “Xyzzy”")
    expect(found).to_have_count(0)
    page.screenshot(path=f"web-map-{shot}-place-none.png")

    osm.down = True
    box.fill("Markup")
    box.press("Enter")
    expect(status).to_contain_text("did not answer")
    expect(page.locator("#place-btn")).to_be_enabled()
    page.screenshot(path=f"web-map-{shot}-place-down.png")
    osm.down = False
    box.press("Enter")  # a failure is not remembered
    expect(found).to_contain_text("<img src=x onerror=alert(1)>")  # names are shown as text, never as HTML

    sent = len(osm.asked)
    box.fill("-33.39610, -70.53690")
    box.press("Enter")
    expect(status).to_contain_text("Map moved to -33.39610,-70.53690.")
    pin_in_view(page)
    box.fill("33.39610° S, 70.53690° W")
    box.press("Enter")
    expect(status).to_contain_text("was not sent")
    page.screenshot(path=f"web-map-{shot}-place-coordinates.png")
    if len(osm.asked) != sent:
        raise SystemExit(f"coordinates were sent: {osm.asked[sent:]}")

    # The place found is where a click puts A, and the search leaves the rest of the page alone.
    box.fill("Cerro San Cristóbal")
    box.press("Enter")
    expect(found).to_have_count(2)
    page.wait_for_timeout(800)
    pin = page.locator(".rh-place").bounding_box()
    page.mouse.click(pin["x"] + pin["width"] / 2, pin["y"] + pin["height"] / 2)  # type: ignore[index]
    expect(page.locator("#a-in")).to_have_value(re.compile(r"^-33\.42\d+,-70\.63\d+$"))
    expect(page.locator(".rh-place")).to_have_count(0)
    expect(found).to_have_count(0)


def relief_toggle(page: Page, url: str, shot: str) -> None:
    """The Relief toggle starts off, turns the hillshade layer and its attribution on and off, and works by keyboard."""
    page.goto("about:blank")
    page.goto(f"{url}#a=-33.4261,-70.6106&b=-33.3497,-70.5178&preset=meshtastic/ANZ/LONG_FAST&ha=2&hb=2")
    expect_result(page)
    btn = page.locator("#relief-btn")
    tiles = page.locator("#map .leaflet-hillshade-pane canvas.leaflet-tile")
    attr = page.locator("#map .leaflet-control-attribution")
    expect(btn).to_be_visible()
    expect(btn).to_have_attribute("aria-pressed", "false")
    expect(tiles).to_have_count(0)
    expect(attr).not_to_contain_text("Terrain Tiles")
    in_view(page, "#relief-btn", "#map .rh-marker.a", "#map .rh-marker.b")
    before_a = page.locator("#a-in").input_value()
    btn.click()
    expect(btn).to_have_attribute("aria-pressed", "true")
    expect(tiles.first).to_be_visible(timeout=15_000)
    expect(attr).to_contain_text("Terrain Tiles")
    expect(page.locator("#a-in")).to_have_value(before_a)  # clicking the toggle does not move A
    page.wait_for_timeout(1500)  # shaded tiles and basemap
    page.screenshot(path=f"web-map-{shot}.png")
    btn.focus()
    btn.press("Enter")
    expect(btn).to_have_attribute("aria-pressed", "false")
    expect(tiles).to_have_count(0)
    expect(attr).not_to_contain_text("Terrain Tiles")


def switch_basemap(page: Page, url: str, shot: str) -> None:
    """The map starts with OpenStreetMap; OpenTopoMap is asked for tiles only once it is chosen."""
    asked: list[str] = []

    def tile(route: Route) -> None:  # CI does not load tiles from OpenTopoMap's small server
        asked.append(route.request.url)
        route.fulfill(
            body='<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"/>',
            content_type="image/svg+xml",
        )

    page.route(TOPO_TILES, tile)
    page.goto("about:blank")
    page.goto(f"{url}#a={A}")
    osm, topo = page.get_by_role("radio", name="OpenStreetMap"), page.get_by_role("radio", name="OpenTopoMap")
    attr = page.locator("#map .leaflet-control-attribution")
    toggle = page.locator("#map .leaflet-control-layers-toggle")
    expect(topo).to_be_hidden()  # the list is closed, so it does not cover the map
    expect(attr).not_to_contain_text("OpenTopoMap")
    if asked:
        raise SystemExit(f"OpenTopoMap was asked before it was chosen: {asked}")
    in_view(page, "#map .leaflet-control-layers-toggle", "#relief-btn", "#map .rh-marker.a")
    before = page.locator("#a-in").input_value()
    toggle.press("Enter")
    expect(osm).to_be_checked()
    topo.hover()
    page.wait_for_timeout(100)  # Leaflet ignores a click in the moment the list opens
    topo.click()
    expect(topo).to_be_hidden()  # a choice closes the list
    expect(page.locator("#map .wm-topo .leaflet-tile-loaded").first).to_be_visible()
    expect(page.locator("#map .wm-osm")).to_have_count(0)
    for credit in ("OpenStreetMap", "SRTM", "OpenTopoMap", "CC-BY-SA"):
        expect(attr).to_contain_text(credit)
    expect(page.locator("#a-in")).to_have_value(before)  # clicking the switcher does not move A
    page.wait_for_timeout(500)
    page.screenshot(path=f"web-map-{shot}.png")
    toggle.press("Enter")
    expect(topo).to_be_checked()
    osm.hover()
    page.wait_for_timeout(100)
    osm.click()
    expect(page.locator("#map .wm-topo")).to_have_count(0)
    expect(attr).not_to_contain_text("OpenTopoMap")
    page.unroute(TOPO_TILES)


def nothing_before_loading(page: Page, url: str) -> None:
    """Until the script runs, Enter must not send the typed text as part of the page's address."""
    page.goto(url)
    for box in ("#place-in", "#a-in"):
        page.locator(box).fill(A)
        page.locator(box).press("Enter")
        page.wait_for_timeout(300)
        if page.url != url:
            raise SystemExit(f"{box} was sent before the page loaded: {page.url}")


def pin_in_view(page: Page) -> None:
    """The place's pin is on the part of the map the panel does not cover."""
    page.wait_for_timeout(600)  # the map may still be moving
    pin, panel, area = (page.locator(s).bounding_box() for s in (".rh-place", ".wm-panel", "#map"))
    if pin is None or panel is None or area is None:
        raise SystemExit("the place has no pin")
    x, y = pin["x"] + pin["width"] / 2, pin["y"] + pin["height"] / 2
    on_map = area["x"] < x < area["x"] + area["width"] and area["y"] < y < area["y"] + area["height"]
    covered = panel["x"] < x < panel["x"] + panel["width"] and panel["y"] < y < panel["y"] + panel["height"]
    if not on_map or covered:
        raise SystemExit(f"the pin is off the map or behind the panel: {x:.0f}, {y:.0f}")


def main() -> None:
    handler = functools.partial(Quiet, directory=str(SITE))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/playground/"
    osm = FakeNominatim()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        nothing_before_loading(browser.new_page(java_script_enabled=False), url)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.route(PLACE_API, osm)
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        go_to_a_place(page, url, osm, "7-desktop")
        osm.asked.clear()
        wasm_margin = typed_link(page, url)
        comes_back(page, url)
        example(page, url)
        find_a_spot(page, url, "5-desktop")
        wasm_summary = how_far_a_reaches(page, url, "9-desktop")
        relief_toggle(page, url, "11-relief-desktop")
        switch_basemap(page, url, "13-topo-desktop")
        fallback = browser.new_page(viewport={"width": 1280, "height": 900})
        fallback.route(PLACE_API, osm)
        fallback.on("pageerror", lambda e: errors.append(str(e)))
        python_fallback(fallback, url, wasm_margin, wasm_summary)
        fallback.close()
        stalled = browser.new_page(viewport={"width": 1280, "height": 900})
        stalled.route(PLACE_API, osm)
        stalled.on("pageerror", lambda e: errors.append(str(e)))
        stalled_wasm_fallback(stalled, url, wasm_margin)
        stalled.close()
        phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True)
        phone.on("pageerror", lambda e: errors.append(str(e)))
        phone.route(PLACE_API, osm)
        phone.goto(url)
        phone.screenshot(path="web-map-4-phone.png", full_page=True)
        find_a_spot(phone, url, "6-phone")
        how_far_a_reaches(phone, url, "10-phone")
        relief_toggle(phone, url, "12-relief-phone")
        switch_basemap(phone, url, "14-topo-phone")
        if osm.asked:
            raise SystemExit(f"checking a link searched for a place: {osm.asked}")
        go_to_a_place(phone, url, osm, "8-phone")
        browser.close()
    server.shutdown()
    if errors:
        raise SystemExit("JavaScript errors:\n" + "\n".join(errors))
    print("web map: place search, typed link, recent links, example, Find a spot and coverage all work")


if __name__ == "__main__":
    main()
