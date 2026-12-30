"""Refresh the English README gallery from a locally prepared atlas."""
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs" / "screenshots"
OUT.mkdir(exist_ok=True, parents=True)
expect.set_options(timeout=45000)

with sync_playwright() as runtime:
    with runtime.chromium.launch(channel="chrome", headless=True,
                                 args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]) as browser:
        page = browser.new_page(viewport={"width": 1500, "height": 1020}, locale="en-US",
                                reduced_motion="no-preference")
        page.goto("http://127.0.0.1:8765/")

        def button(name):
            return page.get_by_role("button", name=name, exact=True)

        def tab(name):
            page.get_by_role("button", name=re.compile("^" + name)).first.click()

        def capture(name, particles=False):
            expect(page.locator("html")).to_have_attribute("lang", "en")
            expect(page.locator(".map-message")).to_have_count(0)
            if particles:
                expect(page.locator(".flow-trails")).to_have_attribute("data-strokes", re.compile("[1-9]\\d{2,}"))
            page.mouse.move(2, 2)
            page.wait_for_timeout(2250 if particles else 500)
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=OUT / (name + ".png"), full_page=True)
            print(name, page.locator("h1").inner_text(), flush=True)

        button("EN").click()
        expect(page.locator(".globe-overlay")).to_be_visible()
        button("Wind").click()
        button("July 2100").click()
        for name, value in [("Particles", True), ("Arrows", False), ("Isobars", True)]:
            page.get_by_role("checkbox", name=name, exact=True).set_checked(value)
        expect(page.locator(".globe-overlay")).to_have_attribute("data-isobars", re.compile("[1-9]\\d*"))
        capture("wind", True)
        tab("Currents")
        expect(page.locator(".measurement")).to_contain_text("cm/s")
        capture("currents", True)
        tab("History")
        expect(page.locator(".history-panel")).to_be_visible()
        capture("history")
        tab("Evaluation")
        expect(page.locator(".member-scale button")).to_have_count(10)
        capture("ensemble")
        button("Precipitation").click()
        expect(page.locator(".rain-eval")).to_contain_text("1728 / 1728")
        capture("precipitation")
