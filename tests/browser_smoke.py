"""Verify the locally served browser bundle with all external requests blocked."""

from argparse import ArgumentParser
import json
from pathlib import Path
import re
from time import perf_counter
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright


def check_evaluation(page, screenshots):
    page.get_by_role("button", name=re.compile("^Évaluation")).click()
    expect(page.locator(".eval-coverage")).to_contain_text("245 / 549")
    scores = page.locator(".eval-table:not(.eval-sensitivity)")
    expect(scores).to_contain_text("0,181")
    expect(page.locator(".member-scale button")).to_have_count(10)
    page.get_by_role("button", name=re.compile("^MIROC6 r4i1p1f1")).click()
    expect(page.locator(".series-readout")).to_contain_text("r4i1p1f1")
    page.get_by_label("Simulation affichée").select_option("mean")
    page.get_by_role("button", name="MPI-ESM1-2-LR", exact=True).click()
    page.locator(".member-table summary").click()
    expect(page.locator(".member-table")).to_contain_text("r5i1p1f1")
    page.locator(".member-table summary").click()
    page.locator(".eval-chart canvas").press("Home")
    expect(page.locator(".series-readout")).to_contain_text("1961")
    page.screenshot(path=screenshots / "evaluation.png", full_page=True)
    page.get_by_label("Période évaluée").select_option("1901")
    expect(page.locator(".evaluation")).to_contain_text("Couverture insuffisante")
    expect(scores).to_have_count(0)
    expect(page.locator(".member-summary")).to_have_count(0)
    reference = page.get_by_role("combobox", name="Référence et couverture")
    reference.select_option("expanded")
    expect(scores).to_contain_text("HadCRUT5")
    expect(page.locator(".eval-coverage")).to_contain_text("395 / 549")
    page.get_by_role("button", name="Écart par maille").click()
    expect(page.locator(".evaluation-mask title")).to_have_count(395)
    page.get_by_label("Période évaluée").select_option("1961")
    page.get_by_role("combobox", name="Zone").select_option("southAmerica")
    expect(page.locator(".eval-coverage")).to_contain_text("45 / 45")
    expect(page.locator(".eval-sensitivity")).to_contain_text("0,120")
    page.screenshot(path=screenshots / "sensitivity.png", full_page=True)
    with page.expect_download() as downloaded:
        page.get_by_role("button", name=re.compile("Exporter la sélection")).click()
    payload = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
    assert payload["selected"] == "expanded"
    assert payload["ensemble"]["plotted"] == {"model": "MPI-ESM1-2-LR", "run": "mean"}
    ensemble, = payload["ensemble"]["cases"]
    assert ensemble["models"]["MIROC6"]["above"] == 4
    assert ensemble["models"]["MPI-ESM1-2-LR"]["above"] == 5
    assert round(payload["trend_difference_changes"]["expanded_minus_paired"][0], 3) == -0.076
    case, = payload["sensitivity"]["cases"]
    assert len(case["expanded"]["trends"]["HadCRUT5"]) == 45
    reference.select_option("paired")
    expect(page.locator(".evaluation-mask title")).to_have_count(25)
    page.get_by_label("Période évaluée").select_option("1901")
    expect(scores).to_have_count(0)
    reference.select_option("station")
    page.get_by_role("combobox", name="Zone").select_option("europe")
    page.get_by_label("Part minimale de terres").select_option("99")
    expect(page.locator(".eval-coverage")).to_contain_text("10 / 10")
    with page.expect_download() as downloaded:
        page.get_by_role("button", name=re.compile("Exporter la sélection")).click()
    export = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
    report, = export["reports"]
    assert report["region"] == "europe" and report["threshold"] == 99
    assert len(report["metrics"]["CRUTEM5"]["annual"]) == 94 and len(export["inputs"]) == 63
    page.get_by_role("button", name="EN", exact=True).click()
    expect(scores).to_contain_text("Trend difference")
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=screenshots / "evaluation-mobile.png", full_page=True)
    page.set_viewport_size({"width": 1430, "height": 922})
    page.get_by_role("button", name="FR", exact=True).click()
    page.get_by_role("button", name="Surface de l’océan", exact=True).click()
    coverage = page.locator(".ocean .eval-coverage")
    expect(coverage).to_contain_text("577 / 862")
    page.screenshot(path=screenshots / "ocean.png", full_page=True)
    page.get_by_role("button", name="Séries complètes").click()
    expect(coverage).to_contain_text("344 / 862")
    zone = page.get_by_label("Zone océanique")
    zone.select_option("equatorialPacific")
    expect(page.locator(".ocean")).to_contain_text("Couverture insuffisante")
    expect(page.locator(".ocean .eval-table")).to_have_count(0)
    zone.select_option("northAtlantic")
    with page.expect_download() as downloaded:
        page.get_by_role("button", name=re.compile("Exporter la sélection")).click()
    export = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
    report, = export["reports"]
    assert report["strict"] and report["region"] == "northAtlantic"
    assert len(report["metrics"]["HadSST4"]["annual"]) == 34 and len(export["inputs"]) == 39
    page.set_viewport_size({"width": 360, "height": 780})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=screenshots / "ocean-mobile.png", full_page=True)
    page.set_viewport_size({"width": 1430, "height": 922})
    page.get_by_role("button", name="Air sur les terres", exact=True).click()


def smoke(browser, base_url, screenshots, use_globe):
    context = browser.new_context(viewport={"width": 1430, "height": 922}, accept_downloads=True)
    tested = urlparse(base_url)
    outbound = []
    errors = []

    def offline(route):
        url = urlparse(route.request.url)
        if url.scheme in ("blob", "data") or (url.hostname, url.port) == (tested.hostname, tested.port):
            route.continue_()
        else:
            outbound.append(route.request.url)
            route.abort()

    context.route("**/*", offline)
    page = context.new_page()
    expect.set_options(timeout=25_000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    start = perf_counter()
    with page.expect_response(lambda response: response.url.endswith("/geography/coastline-50m.geojson"),
                              timeout=25_000) as coast:
        page.goto(base_url, wait_until="domcontentloaded")
    coastline = coast.value.json()
    assert len(coastline["features"]) == 1429
    expect(page.get_by_role("heading", name="Température de l’air")).to_be_visible(timeout=25_000)
    if use_globe:
        expect(page.locator('[data-renderer="cesium"] canvas')).to_be_visible(timeout=25_000)
        expect(page.locator('[data-renderer="cesium"]')).to_have_attribute("data-coastline", "ready", timeout=25_000)
        expect(page.get_by_role("button", name="Globe 3D")).to_have_attribute("aria-pressed", "true")
    else:
        expect(page.get_by_role("button", name="Carte 2D")).to_have_attribute("aria-pressed", "true",
                                                                               timeout=25_000)
        expect(page.get_by_text("Le globe 3D est indisponible sur cet appareil", exact=False)).to_be_visible()
    expect(page.locator(".measurement strong")).not_to_have_text("—")
    expect(page.locator(".map-message")).to_have_count(0, timeout=25_000)
    ready = round(1000 * (perf_counter() - start), 1)
    if use_globe:
        selector = '[data-renderer="cesium"] canvas'
        bounds = page.locator(selector).bounding_box()
        assert bounds is not None
        page.mouse.click(bounds["x"] + bounds["width"] * 0.53, bounds["y"] + bounds["height"] * 0.54)
        expect(page.get_by_role("heading", name="La Rochelle–La Pallice")).to_have_count(0)
        expect(page.locator(".measurement strong")).not_to_have_text("—")
        page.get_by_text("Saisir les coordonnées", exact=True).click()
        page.get_by_role("spinbutton", name="Latitude").fill("46.16")
        page.get_by_role("spinbutton", name="Longitude").fill("-1.22")
        page.get_by_role("button", name="Afficher").click()
        expect(page.get_by_role("heading", name="La Rochelle–La Pallice")).to_be_visible()
        page.get_by_text("Saisir les coordonnées", exact=True).click()
        page.screenshot(path=screenshots / "explorer-globe.png", animations="disabled")
        page.get_by_role("combobox", name="Cadrage").select_option("europe")
        page.get_by_role("button", name="Vue oblique").click()
        expect(page.locator('[data-renderer="cesium"][data-projection="oblique"] canvas')).to_be_visible()
        expect(page.locator(".map-message")).to_have_count(0)
        expect(page.get_by_role("heading", name="La Rochelle–La Pallice")).to_be_visible()
        page.screenshot(path=screenshots / "explorer-oblique.png", animations="disabled")
        page.get_by_role("button", name="Carte 2D").click()
    expect(page.locator(".flat-canvas")).to_be_visible()
    expect(page.locator(".map-message")).to_have_count(0)
    region = page.get_by_role("combobox", name="Cadrage")
    region.select_option("pacific")
    expect(region).to_have_value("pacific")
    flat = page.locator(".flat-canvas")
    expect(flat).to_have_attribute("data-pannable", "true")
    page.screenshot(path=screenshots / "explorer-pacific.png", animations="disabled")
    bounds = flat.bounding_box()
    assert bounds is not None
    before_drag = flat.evaluate("(canvas) => canvas.toDataURL()")
    picked = page.locator(".point-panel h2").text_content()
    assert picked is not None
    page.mouse.move(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2)
    page.mouse.down()
    page.mouse.move(bounds["x"] + bounds["width"] / 2 + 90, bounds["y"] + bounds["height"] / 2, steps=4)
    expect(flat).to_have_attribute("data-dragging", "true")
    page.mouse.up()
    expect(flat).to_have_attribute("data-dragging", "false")
    expect(page.locator(".point-panel h2")).to_have_text(picked)
    assert flat.evaluate("(canvas) => canvas.toDataURL()") != before_drag
    region.select_option("world")
    annual = page.get_by_role("button", name="Annuel", exact=True)
    if annual.count():
        expect(annual).to_have_attribute("aria-pressed", "true")
        year = page.get_by_role("combobox", name="Année", exact=True)
        expect(year.locator("option").first).to_have_text("2015")
        year.select_option(label="2015")
        expect(page.locator(".map-date strong")).to_have_text("2015")
        expect(page.locator(".map-message")).to_have_count(0)
        page.get_by_role("button", name=re.compile("^Historique")).click()
        expect(page.locator(".history-panel")).to_contain_text("2025")
        expect(page.locator(".history-panel")).to_contain_text("1,07")
        year.select_option(label="1850")
        expect(page.locator(".map-date strong")).to_have_text("1850")
        expect(page.locator(".map-message")).to_have_count(0)
        expect(page.locator(".history-panel")).to_contain_text("0,43")
        with page.expect_download() as downloaded_history:
            page.get_by_role("link", name="Séries et sources (JSON)").click()
        history = json.loads(downloaded_history.value.path().read_text(encoding="utf-8"))
        assert len(history["values"]) == 176 and history["manifest"]["reference"] == "1961-1990"
        page.screenshot(path=screenshots / "history-1850.png", animations="disabled")
        page.locator(".history-panel canvas").press("End")
        expect(page.locator(".map-date strong")).to_have_text("2025")
        expect(page.locator(".map-message")).to_have_count(0)
        page.screenshot(path=screenshots / "history-2025.png", animations="disabled")
        check_evaluation(page, screenshots)
        page.get_by_role("button", name=re.compile("^Projections")).click()
        expect(page.locator(".map-date strong")).to_have_text("2015")
        with page.expect_response(lambda reply: "/frames/2075.png?" in reply.url):
            page.get_by_role("button", name="2075", exact=True).click()
        model = page.get_by_role("combobox", name="Modèle")
        if model.count():
            with page.expect_response(lambda reply: "/frames/2075.png?" in reply.url
                                      and "model=MPI-ESM1-2-LR" in reply.url):
                model.select_option("MPI-ESM1-2-LR")
            expect(page.get_by_text("96 × 192", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="2075", exact=True)).to_have_attribute("aria-current", "date")
            expect(page.locator(".measurement strong")).not_to_have_text("—")
            model.select_option("MIROC6")
        page.get_by_role("button", name="Mensuel", exact=True).click()
        expect(page.get_by_role("button", name="janvier 2100", exact=True)).to_have_attribute("aria-current", "date")
        expect(page.locator(".measurement strong")).not_to_have_text("—")
    previous = page.locator(".measurement strong").inner_text()
    start = perf_counter()
    page.get_by_role("button", name="juillet 2100").click()
    expect(page.get_by_role("button", name="juillet 2100")).to_have_attribute("aria-current", "date")
    expect(page.locator(".map-message")).to_have_count(0)
    expect(page.locator(".measurement strong")).not_to_have_text(previous)
    switch = round(1000 * (perf_counter() - start), 1)
    csv_link = page.get_by_role("link", name=re.compile(r"Exporter la série.*SSP2-4\.5"))
    with page.expect_download() as downloaded:
        csv_link.click()
    csv_text = downloaded.value.path().read_text(encoding="utf-8-sig")
    assert "product_revision" in csv_text and "2100-07" in csv_text
    chart = page.locator(".series-chart")
    expect(chart).to_be_visible()
    expect(chart).to_have_attribute("aria-valuenow", "7")
    selected_date = page.locator(".map-date strong").text_content()
    assert selected_date is not None
    selected_readout = page.locator(".series-readout").inner_text()
    chart.hover(position={"x": 68, "y": 45})
    expect(page.locator(".series-readout")).not_to_have_text(selected_readout)
    expect(page.locator(".map-date strong")).to_have_text(selected_date)
    chart.press("ArrowRight")
    expect(chart).to_have_attribute("aria-valuenow", "8")
    expect(page.locator(".map-date strong")).not_to_have_text(selected_date)
    chart.press("ArrowLeft")
    expect(page.locator(".map-date strong")).to_have_text(selected_date)
    alternate = page.get_by_role("button", name="SSP5-8.5", exact=True)
    if alternate.count():
        with page.expect_response(lambda reply: "/difference/frames/2100-07.png" in reply.url):
            page.get_by_role("button", name="Écart", exact=True).click()
        expect(page.locator(".map-message")).to_have_count(0)
        expect(page.locator(".legend")).to_contain_text("SSP5‑8.5 − SSP2‑4.5 (K)")
        expect(page.locator(".measurement strong")).not_to_have_text("—")
        with page.expect_download() as downloaded_delta:
            page.get_by_role("link", name=re.compile(r"Exporter la série d’écarts")).click()
        delta = json.loads(downloaded_delta.value.path().read_text(encoding="utf-8"))
        assert delta["units"] == "K" and len(delta["values"]) == 12
        assert delta["provenance"]["operation"] == "ssp585 minus ssp245"
        page.screenshot(path=screenshots / "difference-flat.png", animations="disabled")
        if use_globe:
            page.get_by_role("button", name="Globe 3D").click()
            expect(page.locator('[data-renderer="cesium"] canvas')).to_be_visible(timeout=25_000)
            expect(page.locator(".map-message")).to_have_count(0)
            page.screenshot(path=screenshots / "difference-globe.png", animations="disabled")
            page.get_by_role("button", name="Carte 2D").click()
            expect(page.locator(".map-message")).to_have_count(0)
        page.get_by_role("button", name="Valeurs", exact=True).click()
        expect(page.locator(".map-message")).to_have_count(0)
        expect(page.locator(".comparison-value strong")).not_to_have_text("— °C")
        current_value = page.locator(".measurement strong").inner_text()
        with page.expect_response(lambda reply: "/frames/2100-07.png?scenario=ssp585" in reply.url):
            alternate.click()
        expect(alternate).to_have_attribute("aria-pressed", "true")
        expect(page.get_by_role("button", name="juillet 2100")).to_have_attribute("aria-current", "date")
        expect(page.locator(".measurement strong")).not_to_have_text(current_value)
        expect(page.locator(".map-message")).to_have_count(0)
        expect(chart).to_have_attribute("aria-label", re.compile(r"SSP5-8\.5.*SSP2-4\.5"))
    page.get_by_text("Données et méthode", exact=True).click()
    with page.expect_download() as downloaded:
        page.get_by_role("link", name="Télécharger le manifeste").click()
    manifest = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
    assert manifest["sources"]["cmip6"]["licence"] == "CC-BY-SA-4.0"
    assert len(manifest["frames"]) == (98 if annual.count() else 12)
    if alternate.count():
        assert manifest["scenario"]["id"] == "ssp585"
    page.get_by_text("Données et méthode", exact=True).click()
    page.screenshot(path=screenshots / "explorer-flat.png", animations="disabled")
    rain = page.get_by_role("button", name="Précipitations", exact=True)
    if rain.count():
        rain.click()
        expect(page.locator(".measurement")).to_contain_text("mm")
        expect(page.locator(".legend")).to_contain_text("mm")
        expect(page.locator(".map-message")).to_have_count(0)
        expect(page.get_by_role("button", name="juillet 2100")).to_have_attribute("aria-current", "date")
        page.screenshot(path=screenshots / "precipitation.png", animations="disabled", full_page=True)
        page.get_by_role("button", name="Annuel", exact=True).click()
        expect(page.locator(".page-heading")).to_contain_text("Cumul annuel")
        expect(page.locator(".map-date")).to_contain_text("Cumul annuel")
        expect(page.locator(".legend")).to_contain_text("≥4000")
        expect(page.locator(".map-message")).to_have_count(0)
        if alternate.count():
            page.get_by_role("button", name="Écart", exact=True).click()
            expect(page.locator(".legend")).to_contain_text("≥+1000")
            expect(page.locator(".map-message")).to_have_count(0)
            page.get_by_role("button", name="Valeurs", exact=True).click()
        page.get_by_role("button", name="Mensuel", exact=True).click()
        page.get_by_role("button", name="juillet 2100").click()
        page.get_by_role("button", name="Température", exact=True).click()
    wind = page.get_by_role("button", name="Vent", exact=True)
    if wind.count():
        with page.expect_response(lambda reply: "/wind/2100-07.bin?" in reply.url) as wind_data:
            wind.click()
        assert wind_data.value.ok
        expect(page.get_by_role("heading", name="Vent de surface")).to_be_visible()
        expect(page.locator(".measurement")).to_contain_text("m/s")
        expect(page.locator(".wind-components")).to_contain_text("Provenance du vent")
        expect(page.get_by_role("button", name="juillet 2100")).to_have_attribute("aria-current", "date")
        arrow_toggle = page.get_by_role("checkbox", name="Flèches", exact=True)
        expect(arrow_toggle).to_be_checked()
        expect(page.locator(".map-message")).to_have_count(0)
        expect(flat).to_have_attribute("data-arrows", re.compile("[1-9][0-9]+"))
        density = page.get_by_label("Densité des flèches")
        initial = int(flat.get_attribute("data-arrows"))
        density.select_option("26")
        expect(flat).not_to_have_attribute("data-arrows", str(initial))
        assert int(flat.get_attribute("data-arrows")) > initial
        density.select_option("37")
        expect(flat).to_have_attribute("data-arrows", str(initial))
        page.screenshot(path=screenshots / "wind-flat.png", animations="disabled")
        page.get_by_role("button", name="Centrer", exact=True).click()
        expect(flat).to_have_attribute("data-pannable", "true")
        if use_globe:
            page.get_by_role("button", name="Globe 3D").click()
            expect(page.locator('[data-renderer="cesium"] canvas')).to_be_visible(timeout=25_000)
            expect(page.locator(".map-message")).to_have_count(0)
            overlay = page.locator(".globe-overlay")
            expect(overlay).to_have_attribute("data-arrows", re.compile("[1-9][0-9]+"))
            page.screenshot(path=screenshots / "wind-globe.png", animations="disabled")
            page.get_by_role("checkbox", name="Grille", exact=True).check()
            page.get_by_role("button", name="Agrandir la carte").click()
            expect(page.locator(".map-card")).to_have_attribute("data-expanded", "true")
            page.keyboard.press("Escape")
            expect(page.locator(".map-card")).to_have_attribute("data-expanded", "false")
            page.get_by_role("checkbox", name="Grille", exact=True).uncheck()
            page.get_by_role("button", name="Centrer", exact=True).click()
            expect(overlay).to_have_attribute("data-arrows", re.compile("[1-9][0-9]{2,}"))
            page.get_by_role("button", name="Carte 2D").click()
            expect(page.locator(".map-message")).to_have_count(0)
        arrow_toggle.uncheck()
        expect(flat).to_have_attribute("data-arrows", "0")
        expect(page.locator(".map-message")).to_have_count(0)
        page.get_by_text("Données et méthode", exact=True).click()
        with page.expect_download() as downloaded:
            page.get_by_role("link", name="Télécharger le manifeste").click()
        wind_manifest = json.loads(downloaded.value.path().read_text(encoding="utf-8"))
        assert wind_manifest["variable"]["id"] == "wind"
        assert set(wind_manifest["sources"]["cmip6"]["components"]) == {"uas", "vas"}
        page.get_by_text("Données et méthode", exact=True).click()
        page.get_by_role("button", name="Température", exact=True).click()
        expect(page.get_by_role("heading", name="Température de l’air")).to_be_visible()
        expect(page.locator(".map-message")).to_have_count(0)
    page.get_by_role("button", name="EN", exact=True).click()
    expect(page.get_by_role("heading", name="Air temperature")).to_be_visible()
    expect(page.get_by_role("button", name="Oblique view")).to_be_visible()
    expect(page.get_by_role("combobox", name="Region")).to_have_value("world")
    page.set_viewport_size({"width": 402, "height": 860})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path=screenshots / "explorer-mobile.png", animations="disabled")
    context.close()
    assert not outbound, outbound
    assert not errors, errors
    return {"ready_ms": ready, "one_2d_frame_switch_ms": switch, "external_requests": len(outbound)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765/")
    parser.add_argument("--out", type=Path, default=Path(".scratch/phase1-browser"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = {}
    with sync_playwright() as runtime:
        settings = [(True, ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"]),
                    (False, ["--disable-webgl"])]
        for use_globe, flags in settings:
            with runtime.chromium.launch(channel="chrome", headless=True, args=flags) as browser:
                name = "swiftshader_3d" if use_globe else "webgl_disabled"
                out = args.out / name
                out.mkdir(exist_ok=True)
                result[name] = {"chrome": browser.version, **smoke(browser, args.url, out, use_globe)}
    (args.out / "results.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
