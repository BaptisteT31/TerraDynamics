"""Numerical, product and local HTTP checks for the pilot."""

import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
import numpy as np

from terradynamics.api import create_app
from terradynamics.climate import NativeGrid
from terradynamics.product import PilotProduct


class GridTests(unittest.TestCase):
    def setUp(self):
        self.grid = NativeGrid(
            np.array([-60, 30]), np.array([0, 90, 180, 270]),
            np.array([[-90, -30], [-30, 90]]),
            np.array([[-45, 45], [45, 135], [135, 225], [225, 315]]),
        )

    def test_cells_match_on_both_sides_of_antimeridian(self):
        self.assertEqual(self.grid.index(0, -180), (1, 2))
        self.assertEqual(self.grid.index(0, 180), (1, 2))
        self.assertEqual(self.grid.index(0, -0.5), (1, 0))

    def test_edges_and_poles(self):
        self.assertEqual(self.grid.index(-90, -45), (0, 0))
        self.assertEqual(self.grid.index(-30, 45), (1, 1))
        self.assertEqual(self.grid.index(90, 0), (1, 0))

    def test_weighted_result_uses_cell_areas_and_mask(self):
        field = np.array([[280.0] * 4, [300.0] * 4])
        self.assertAlmostEqual(self.grid.global_mean(field), 295.0 - 273.15)
        field[1, 0] = math.nan
        self.assertAlmostEqual(self.grid.global_mean(field), (280 * 2 + 300 * 4.5) / 6.5 - 273.15)


class ContractTests(unittest.TestCase):
    def test_reports_missing_product_and_checks_coordinates(self):
        with TemporaryDirectory() as root:
            with TestClient(create_app(Path(root), Path(root)), base_url="http://localhost") as client:
                self.assertEqual(client.get("/api/v1/health").json(), {"ready": False, "revision": None})
                self.assertEqual(client.get("/api/v1/catalog").status_code, 503)
                self.assertEqual(client.get("/api/v1/series?lat=91&lon=0").status_code, 422)
                self.assertEqual(client.get("http://nonlocal/api/v1/health").status_code, 400)


@unittest.skipUnless(Path("local-data/active.json").is_file(), "prepare the real pilot first")
class PilotTests(unittest.TestCase):
    def test_provenance_catalogue_png_and_point_are_consistent(self):
        local = Path("local-data")
        product = PilotProduct.active(local)
        with TestClient(create_app(local, Path("apps/web/dist")), base_url="http://localhost") as client:
            response = client.get("/api/v1/catalog")
            self.assertEqual(response.status_code, 200)
            result = response.json()["products"][0]
            self.assertEqual(len(result["frames"]), 12)
            self.assertEqual(result["frames"][0]["id"], "2100-01")
            self.assertEqual(result["frames"][-1]["end"], "2101-01-01T00:00:00")
            self.assertEqual(result["model"]["shape"], [128, 256])
            self.assertEqual(client.get("/api/v1/manifest").json()["revision"], result["revision"])
            series = client.get("/api/v1/series", params={"lat": 46.16, "lon": -1.22})
            self.assertEqual(series.json(), product.series(46.16, -1.22))
            self.assertEqual(len(series.json()["values"]), 12)
            self.assertNotEqual(series.json()["values"][0]["value"], series.json()["values"][6]["value"])
            seam = [client.get("/api/v1/series", params={"lat": 0, "lon": lon}).json()
                    for lon in (-180, 180)]
            self.assertEqual(seam[0]["native_cell"], seam[1]["native_cell"])
            self.assertEqual(seam[0]["values"], seam[1]["values"])
            self.assertEqual(client.get("/api/v1/frames/2100-13.png").status_code, 404)
            frame = client.get("/api/v1/frames/2100-01.png")
            self.assertEqual(frame.headers["content-type"], "image/png")
            self.assertTrue(frame.content.startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertEqual(client.get("/api/v1/series?lat=0&lon=0&scenario=invalid").status_code, 422)

    @unittest.skipUnless(Path("local-data/active-ssp585.json").is_file(), "prepare the second scenario first")
    def test_matched_scenarios_return_the_same_native_cell_and_distinct_values(self):
        local = Path("local-data")
        first = PilotProduct.active(local, "ssp245")
        second = PilotProduct.active(local, "ssp585")
        self.assertTrue(first.matches_support(second))
        with TestClient(create_app(local, Path("apps/web/dist")), base_url="http://localhost") as client:
            catalogue = client.get("/api/v1/catalog").json()
            self.assertEqual([p["scenario"]["id"] for p in catalogue["products"]], ["ssp245", "ssp585"])
            self.assertTrue(catalogue["comparison_available"])
            params = {"lat": 46.16, "lon": -1.22}
            a = client.get("/api/v1/series", params={**params, "scenario": "ssp245"}).json()
            b = client.get("/api/v1/series", params={**params, "scenario": "ssp585"}).json()
            self.assertEqual(a["native_cell"], b["native_cell"])
            self.assertNotEqual(a["values"], b["values"])
            self.assertNotEqual(client.get("/api/v1/frames/2100-07.png?scenario=ssp245").content,
                                client.get("/api/v1/frames/2100-07.png?scenario=ssp585").content)
            manifest = client.get("/api/v1/manifest?scenario=ssp585").json()
            self.assertEqual(manifest["scenario"]["id"], "ssp585")

if __name__ == "__main__":
    unittest.main()
