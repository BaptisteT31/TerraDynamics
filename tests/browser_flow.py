"""Local Chrome checks of live flow rendering and historical GPCP evaluation."""
import json
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright


def verify(browser, globe):
    out = Path(".scratch/flow-check") / ("globe" if globe else "flat")
    out.mkdir(parents=True, exist_ok=True)
    page = browser.new_page(viewport={"width": 1510, "height": 1010}, reduced_motion="no-preference" if globe else "reduce")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") and
            not r.url.startswith("http://127.0.0.1:8765/") else None)
    page.goto("http://127.0.0.1:8765/")
    button = lambda name: page.get_by_role("button", name=name, exact=True)
    check = lambda name: page.get_by_role("checkbox", name=name, exact=True)
    trails = page.locator(".flow-trails")
    layer = page.locator(".globe-overlay" if globe else ".flat-canvas")

    def ready():
        expect(page.locator(".map-message")).to_have_count(0)
        expect(layer).to_be_visible()

    def motion():
        expect(trails).to_have_attribute("data-strokes", re.compile("[1-9][0-9]+"))
        before = trails.evaluate("c => c.toDataURL()")
        page.wait_for_timeout(480)
        assert before != trails.evaluate("c => c.toDataURL()")

    def shot(name):
        print(name, trails.get_attribute("data-strokes") if trails.count() else "", flush=True)
        page.screenshot(path=out / (name + ".png"), full_page=True)

    ready()
    button("Vent").click()
    button("juillet 2100").click()
    ready()
    check("Isobares").check()
    check("Flèches").uncheck()
    check("Particules").check()
    expect(layer).to_have_attribute("data-isobars", re.compile("[1-9][0-9]*"))
    motion()
    shot("wind")
    with page.expect_response(lambda r: r.url.endswith("/flow/ssp585-2100-07.json")):
        button("SSP5-8.5").click()
    ready()
    expect(layer).to_have_attribute("data-isobars", re.compile("[1-9][0-9]*"))
    check("Particules").uncheck()
    expect(trails).to_have_attribute("data-strokes", "0")
    button("Écart").click()
    ready()
    expect(layer).to_have_attribute("data-isobars", "0")
    expect(check("Isobares")).to_have_count(0)
    page.get_by_role("button", name=re.compile("^Courants")).click()
    ready()
    expect(button("SSP5-8.5")).to_have_count(0)
    expect(page.locator(".measurement")).to_contain_text("cm/s")
    if not globe:
        expect(check("Particules")).not_to_be_checked()
        check("Particules").check()
    motion()
    shot("currents")
    button("août").click()
    ready()
    expect(page.locator(".map-date")).to_contain_text("août")
    with page.expect_download() as downloaded:
        page.get_by_role("link", name=re.compile("Exporter les douze mois")).click()
    series = json.loads(downloaded.value.path().read_bytes())
    assert len(series["values"]) == 12 and series["units"] == "cm/s"
    if globe:
        button("Vue oblique").click()
        motion()
        button("Carte 2D").click()
        layer = page.locator(".flat-canvas")
        ready()
        motion()
    page.get_by_role("button", name=re.compile("^Évaluation")).click()
    button("Précipitations").click()
    expect(page.locator(".rain-eval")).to_contain_text("1728 / 1728")
    shot("rain")
    page.get_by_label("Zone", exact=True).select_option("europe")
    expect(page.locator(".rain-eval")).to_contain_text("50 / 50")
    button("Cumuls annuels").click()
    button("MPI-ESM1-2-LR").click()
    page.get_by_label("Période", exact=True).select_option("2")
    expect(page.locator(".rain-eval .series-readout")).to_contain_text("1997")
    page.set_viewport_size({"width": 360, "height": 790})
    shot("mobile")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name=re.compile("^Courants")).click()
    ready()
    button("EN").click()
    expect(page.locator("h1")).to_have_text("Near-surface currents")
    shot("mobile-current")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if not globe:
        # Synthetic empty projection catalogue, with the real bundled history and currents.
        def without_projections(route):
            response = route.fetch()
            route.fulfill(response=response, json={**response.json(), "products": []})
        page.route("**/catalog", without_projections)
        page.reload()
        page.get_by_role("button", name=re.compile("^Currents")).click()
        ready()
        expect(page.locator(".measurement")).to_contain_text("cm/s")
        expect(page.locator(".map-header .fallback")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()
    assert not errors, errors


if __name__ == "__main__":
    expect.set_options(timeout=30000)
    with sync_playwright() as runtime:
        for use_globe, flags in [(False, ["--disable-webgl"]),
                                 (True, ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])]:
            with runtime.chromium.launch(channel="chrome", headless=True, args=flags) as instance:
                print(instance.version, use_globe, flush=True)
                verify(instance, use_globe)
