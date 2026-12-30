"""Numerical, product and local HTTP checks for the pilot."""

import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image

from terradynamics.api import create_app
from terradynamics.climate import NativeGrid, annual_mean, load_months
from terradynamics.difference import subtract
from terradynamics.product import PilotProduct
from terradynamics.wind import direction_from, projected_arrow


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

    def test_incomplete_cells_and_month_duration_weights(self):
        durations = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        values = np.full((12, 1, 2), 280, dtype=np.float32)
        values[1] = 292
        values[5, 0, 1] = np.nan
        result = annual_mean(values, durations)
        self.assertAlmostEqual(float(result[0, 0]), 280 + 12 * 29 / 366, places=4)
        self.assertTrue(np.isnan(result[0, 1]))

    def test_calendar_order_preserves_source_data_positions_across_chunks(self):
        spec = {"chunks": [2, 1, 1], "shape": [4, 1, 1], "fill_value": 1e20}
        chunks = {"tas-data-0.bin": [30, 10], "tas-data.bin": [40, 20]}
        positions = np.array([1, 3, 0, 2])

        def read_chunk(_cache, _metadata, _array, filename):
            return np.array(chunks[filename], dtype=np.float32).reshape(2, 1, 1)

        with patch("terradynamics.climate.read_block", side_effect=read_chunk):
            values = load_months(Path("."), {"tas/.zarray": spec}, "tas", positions)
        np.testing.assert_array_equal(values[:, 0, 0], [10, 20, 30, 40])


class WindVectorTests(unittest.TestCase):
    def test_origin_convention_and_calm(self):
        self.assertEqual(direction_from(1, 0), 270)
        self.assertEqual(direction_from(0, 1), 180)
        self.assertEqual(direction_from(0, -1), 0)
        self.assertEqual(direction_from(-1, 0), 90)
        self.assertIsNone(direction_from(0, 0))
        self.assertIsNone(direction_from(math.nan, 2))

    def test_arrows_follow_flow_and_correct_longitude_scale(self):
        east, vertical = projected_arrow(1, 0, 50)
        self.assertGreater(east, 0)
        self.assertEqual(vertical, 0)
        east, vertical = projected_arrow(1, 1, 60)
        self.assertGreater(east, abs(vertical))
        self.assertLess(vertical, 0)
        self.assertIsNone(projected_arrow(0.01, 0, 10))


class DifferenceTests(unittest.TestCase):
    def test_synthetic_signed_difference_and_intersection_of_masks(self):
        higher = np.array([3, -1, 0, np.nan, 2, np.inf], dtype=np.float32)
        lower = np.array([1, 2, 0, 7, np.nan, 1], dtype=np.float32)
        np.testing.assert_array_equal(subtract(higher, lower), [2, -3, 0, np.nan, np.nan, np.nan])
        with self.assertRaises(ValueError):
            subtract(higher, np.array([1]))


class ContractTests(unittest.TestCase):
    def test_reports_missing_product_and_checks_coordinates(self):
        with TemporaryDirectory() as root:
            with TestClient(create_app(Path(root), Path(root)), base_url="http://localhost") as client:
                self.assertTrue(client.get("/api/v1/health").json()["ready"])
                self.assertEqual(client.get("/api/v1/catalog").json()["products"], [])
                self.assertEqual(client.get("/api/v1/series?lat=0&lon=0").status_code, 503)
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
            monthly = [frame for frame in result["frames"] if frame.get("period", "monthly") == "monthly"]
            self.assertEqual(len(monthly), 12)
            self.assertEqual(monthly[0]["id"], "2100-01")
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
            miroc = [p for p in catalogue["products"] if p["model"]["id"] == "MIROC6"
                     and p["variable"]["id"] == "tas"]
            self.assertEqual([p["scenario"]["id"] for p in miroc], ["ssp245", "ssp585"])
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
            for period, frame_id in (("monthly", "2100-07"), ("annual", "2090")):
                delta = client.get("/api/v1/difference/series", params={**params, "period": period}).json()
                self.assertEqual(delta["units"], "K")
                self.assertEqual(delta["native_cell"], a["native_cell"])
                self.assertEqual([item["revision"] for item in delta["provenance"]["parents"]],
                                 [second.manifest["revision"], first.manifest["revision"]])
                row, col = first.grid.index(params["lat"], params["lon"])
                for actual in delta["values"]:
                    lo = next(i for i, frame in enumerate(first.manifest["frames"]) if frame["id"] == actual["id"])
                    hi = next(i for i, frame in enumerate(second.manifest["frames"]) if frame["id"] == actual["id"])
                    expected = float(second.kelvin[hi, row, col]) - float(first.kelvin[lo, row, col])
                    self.assertEqual(actual["value"], round(expected, 2))
                response = client.get(f"/api/v1/difference/frames/{frame_id}.png", params={"period": period})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["X-Content-SHA256"], sha256(response.content).hexdigest())
                with Image.open(BytesIO(response.content)) as image:
                    self.assertEqual(image.mode, "RGBA")
                    self.assertEqual(json.loads(image.info["TerraDynamics"])["frame"]["id"], frame_id)
            self.assertEqual(client.get("/api/v1/difference/frames/2090.png?period=monthly").status_code, 404)
            unavailable = client.get("/api/v1/difference/series?lat=0&lon=0&variable=wind&period=annual")
            self.assertEqual(unavailable.json()["detail"], "MATCHED_SCENARIO_PAIR_UNAVAILABLE")

    @unittest.skipUnless(Path("local-data/active-mpi-esm1-2-lr-ssp245.json").is_file(),
                         "prepare both models first")
    def test_annual_api_and_second_model_keep_native_support_separate(self):
        local = Path("local-data")
        miroc = PilotProduct.active(local)
        mpi = PilotProduct.active(local, "ssp245", "MPI-ESM1-2-LR")
        self.assertFalse(miroc.matches_support(mpi, "annual"))
        with TestClient(create_app(local, Path("apps/web/dist")), base_url="http://localhost") as client:
            catalogue = client.get("/api/v1/catalog").json()
            self.assertEqual(set(catalogue["comparisons_by_model"]["MPI-ESM1-2-LR"]),
                             {"annual", "monthly"})
            annual = client.get("/api/v1/series", params={
                "lat": 46.16, "lon": -1.22, "model": "MPI-ESM1-2-LR", "period": "annual",
            }).json()
            self.assertEqual(annual, mpi.series(46.16, -1.22, "annual"))
            first_year = 2015 if mpi.manifest["schema_version"] == 3 else 2070
            self.assertEqual([f["id"] for f in annual["values"]], [str(n) for n in range(first_year, 2101)])
            self.assertNotEqual(annual["native_cell"], miroc.series(46.16, -1.22)["native_cell"])
            mpi_frame = client.get("/api/v1/frames/2070.png?model=MPI-ESM1-2-LR")
            miroc_frame = client.get("/api/v1/frames/2070.png")
            self.assertEqual(mpi_frame.status_code, 200)
            self.assertEqual(miroc_frame.status_code, 200)
            self.assertNotEqual(mpi_frame.content, miroc_frame.content)
            with Image.open(BytesIO(mpi_frame.content)) as image:
                self.assertEqual(image.getpixel((500, 0))[3], 0)
                self.assertEqual(image.getpixel((500, 256))[3], 255)
            pole = client.get("/api/v1/series", params={
                "lat": 90, "lon": 0, "model": "MPI-ESM1-2-LR", "period": "annual",
            }).json()
            self.assertIsNone(pole["native_cell"])
            self.assertTrue(all(value["value"] is None for value in pole["values"]))
            export = client.get("/api/v1/series?lat=90&lon=0&model=MPI-ESM1-2-LR&period=annual&format=csv")
            rows = list(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
            self.assertEqual(len(rows), 2101 - first_year)
            self.assertEqual(rows[0]["end_exclusive"], f"{first_year + 1}-01-01T00:00:00")
            self.assertEqual(rows[0]["value"], "")
            self.assertEqual(rows[0]["cell_lat"], "")
            self.assertEqual(client.get(f"/api/v1/frames/{first_year - 1}.png?model=MPI-ESM1-2-LR").status_code, 404)


    @unittest.skipUnless(all(Path(f"local-data/active-miroc6-{s}-wind.json").is_file()
                             for s in ("ssp245", "ssp585")),
                         "prepare both wind scenarios first")
    def test_available_native_monthly_wind_magnitude_and_arrows(self):
        local = Path("local-data")
        first = PilotProduct.active(local, "ssp245", "MIROC6", "wind")
        second = PilotProduct.active(local, "ssp585", "MIROC6", "wind")
        self.assertTrue(first.matches_support(second))
        row, col = first.grid.index(46.16, -1.22)
        eastward, northward = (float(field[0, row, col]) for field in first.components)
        with TestClient(create_app(local, Path("apps/web/dist")), base_url="http://localhost") as client:
            catalogue = client.get("/api/v1/catalog").json()
            self.assertEqual(catalogue["comparisons_by_variable"]["wind"], {"MIROC6": ["monthly"]})
            point = client.get("/api/v1/series", params={
                "lat": 46.16, "lon": -1.22, "variable": "wind",
            }).json()
            self.assertEqual(point["units"], "m/s")
            self.assertEqual(len(point["values"]), 12)
            self.assertEqual(point["values"][0]["value"], round(math.hypot(eastward, northward), 2))
            self.assertEqual(point["values"][0]["eastward_mps"], round(eastward, 2))
            self.assertEqual(point["values"][0]["northward_mps"], round(northward, 2))
            for scenario, source in [("ssp245", first), ("ssp585", second)]:
                response = client.get("/api/v1/wind/2100-07.bin", params={"scenario": scenario})
                self.assertEqual(response.headers["X-Product-Revision"], source.manifest["revision"])
                self.assertEqual(response.headers["X-Content-SHA256"], sha256(response.content).hexdigest())
                data = np.frombuffer(response.content, dtype="<f8")
                rows, cols = source.grid.lat.size, source.grid.lon.size
                np.testing.assert_array_equal(data[:3], [1, rows, cols])
                np.testing.assert_array_equal(data[4:4+rows], source.grid.lat_bounds[:, 1])
                np.testing.assert_array_equal(data[5+rows:5+rows+cols], source.grid.lon_bounds[:, 1])
                np.testing.assert_array_equal(data[5+rows+cols:].reshape(2, rows, cols),
                                              [component[6] for component in source.components])
            self.assertEqual(client.get("/api/v1/wind/2099-12.bin").status_code, 404)
            delta = client.get("/api/v1/difference/series?lat=46.16&lon=-1.22&variable=wind").json()
            higher = math.hypot(*(float(field[0, row, col]) for field in second.components))
            self.assertEqual(delta["units"], "m/s")
            self.assertEqual(delta["values"][0]["value"], round(higher - math.hypot(eastward, northward), 2))
            self.assertEqual(delta["provenance"]["statistic"], "difference of magnitudes of monthly mean wind vectors")
            export = client.get("/api/v1/series?lat=46.16&lon=-1.22&variable=wind&format=csv")
            self.assertEqual(export.status_code, 200)
            self.assertIn("attachment", export.headers["content-disposition"])
            rows = list(csv.DictReader(StringIO(export.content.decode("utf-8-sig"))))
            self.assertEqual(len(rows), 12)
            self.assertEqual(rows[0]["unit"], "m/s")
            self.assertEqual(rows[0]["product_revision"], first.manifest["revision"])
            for key in ("value", "eastward_mps", "northward_mps", "from_deg"):
                self.assertEqual(float(rows[0][key]), point["values"][0][key])
            magnitude = client.get("/api/v1/frames/2100-01.png?variable=wind")
            arrows = client.get("/api/v1/frames/2100-01.png?variable=wind&arrows=true")
            self.assertEqual(magnitude.status_code, 200)
            self.assertEqual(arrows.status_code, 200)
            self.assertNotEqual(magnitude.content, arrows.content)
            manifest = client.get("/api/v1/manifest?variable=wind").json()
            self.assertEqual(manifest["variable"]["height_m"], 10)
            self.assertEqual(set(manifest["sources"]["cmip6"]["components"]), {"uas", "vas"})
            invalid = client.get("/api/v1/series?lat=0&lon=0&variable=wind&period=annual")
            self.assertEqual(invalid.status_code, 404)


if __name__ == "__main__":
    unittest.main()
