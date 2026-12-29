"""Synthetic numerical tests and offline regression checks for the published marine comparison."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image

from terradynamics.api import create_app
from terradynamics.ocean import evaluate, overlap_weights, remap_ocean
from terradynamics.precipitation import accumulate

ROOT = Path(__file__).resolve().parents[1]


def synthetic_grid():
    edges = np.arange(-180, 181, 5)
    return SimpleNamespace(lon=edges[:-1] + 2.5, lat=np.array([2.5]),
                           lat_bounds=np.array([[0, 5]]),
                           lon_bounds=np.column_stack([edges[:-1], edges[1:]]))


class SyntheticPrecipitation(unittest.TestCase):
    def test_calendar_duration_and_missing_months(self):
        days = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31] * 2 + [30] * 12
        days[13] = 29
        rates = np.ones((36, 1, 2)) / 86400
        rates[0, 0, 1] = np.nan
        rates[1:, 0, 1] = 0
        annual, monthly = accumulate(rates, days)
        np.testing.assert_allclose(annual[:, 0, 0], [365, 366, 360])
        np.testing.assert_allclose(monthly[:, 0, 0], days)
        np.testing.assert_allclose(annual[:, 0, 1], [np.nan, 0, 0])

    def test_refuse_incomplete_or_invalid_inputs(self):
        for flux, days in [(0, [30] * 11), (0, [30] * 11 + [0]), (-1, [30] * 12),
                           (np.inf, [30] * 12), (1, [np.nan] * 12)]:
            with self.assertRaises(ValueError):
                accumulate(np.full((len(days), 1, 1), flux), days)


@unittest.skipUnless(len(list((ROOT / "local-data").glob("active-*-pr.json"))) == 4,
                     "prepare both precipitation scenarios and models")
class PrecipitationProducts(unittest.TestCase):
    def test_series_deltas_exports_and_palettes(self):
        app = create_app(ROOT / "local-data", ROOT / "apps/web/dist")
        with TestClient(app, base_url="http://localhost") as client:
            for model in ["MIROC6", "MPI-ESM1-2-LR"]:
                for period, length in [("annual", 86), ("monthly", 12)]:
                    params = dict(model=model, variable="pr", lat=30, lon=10, period=period)
                    parents = []
                    for scenario in ["ssp245", "ssp585"]:
                        response = client.get("/api/v1/series", params=dict(params, scenario=scenario, format="csv"))
                        rows = list(csv.DictReader(StringIO(response.content.decode("utf-8-sig"))))
                        self.assertEqual(len(rows), length)
                        self.assertEqual(rows[0]["unit"], "mm")
                        parents.append(float(rows[0]["value"]))
                    delta = client.get("/api/v1/difference/series", params=params).json()
                    self.assertEqual(delta["units"], "mm")
                    self.assertAlmostEqual(delta["values"][0]["value"], parents[1] - parents[0], delta=.016)
            for frame, period, limit in [("2100", "annual", 1000), ("2100-07", "monthly", 200)]:
                response = client.get(f"/api/v1/difference/frames/{frame}.png?variable=pr&period={period}")
                with Image.open(BytesIO(response.content)) as image:
                    meta = json.loads(image.info["TerraDynamics"])
                self.assertEqual(meta["render"]["palette"][-1][0], limit)


class SyntheticOcean(unittest.TestCase):
    def test_seam_partition_missing_and_rejected_geometry(self):
        area = np.radians(2) * np.diff(np.sin(np.radians([1, 3]))) * 6371000.0**2
        args = (synthetic_grid(), np.array([180]), np.array([2]),
                np.array([[179, -179, -179, 179]]), np.array([[1, 1, 3, 3]]))
        mapping, rejected, blocked = overlap_weights(*args, area)
        self.assertEqual((rejected, blocked), ([], []))
        np.testing.assert_allclose(mapping[3][[0, 71]], np.repeat(area / 2, 2))
        np.testing.assert_allclose(mapping[3].sum(), area[0])
        remapped = remap_ocean(np.array([[7.], [np.nan]]), mapping)
        np.testing.assert_allclose(remapped[0, [0, 71]], 7)
        self.assertTrue(np.isnan(remapped[1]).all())
        _, rejected, blocked = overlap_weights(*args, 2 * area)
        self.assertEqual(rejected, [0])
        self.assertEqual(blocked, [0, 71])

    def test_pairing_and_coverage_gates(self):
        grid = synthetic_grid()
        eligible = np.arange(72) < 10
        days = np.full((34, 12), 30)
        obs = np.zeros((54, 12, 72))
        model = obs + np.arange(54)[:, None, None] / 10
        fields = {"HadSST4": obs, "synthetic": model}

        def report(strict=False):
            return evaluate(fields, eligible, grid, days, "belt", strict)

        obs[0, 0, :2] = np.nan
        model[0, 0, :2] = 900
        matched = report()
        self.assertAlmostEqual(matched["metrics"]["synthetic"]["difference"], 1.)
        self.assertAlmostEqual(matched["min_monthly"], .8)
        self.assertEqual(report(True)["cells"], list(range(2, 10)))
        obs[0, 0, :4] = np.nan
        self.assertEqual(report()["metrics"], {})
        obs[:5, 0, :6] = np.nan
        self.assertEqual(report()["metrics"], {})


class OceanSnapshot(unittest.TestCase):
    def test_sources_support_trends_and_withheld_results(self):
        data = json.loads((ROOT / "apps/web/src/ocean.json").read_bytes())
        self.assertEqual(data["inputs"], json.loads((ROOT / "experiments/ocean_inputs.json").read_bytes()))
        self.assertEqual(data["digest"], sha256((ROOT / data["protocol"]).read_bytes()).hexdigest())
        blocked = set().union(*(m["blocked_targets"] for m in data["models"].values()))
        self.assertEqual(len(blocked), 41)
        self.assertEqual(len(data["reports"]), 12)
        for report in data["reports"]:
            self.assertTrue(set(report["cells"]) <= set(report["eligible"]))
            self.assertFalse(blocked.intersection(report["eligible"]))
            metrics = report["metrics"]
            if report["region"] == "equatorialPacific":
                self.assertEqual(metrics, {})
                self.assertLess(report["min_monthly"], .70)
                continue
            self.assertEqual(set(metrics), {"HadSST4", "MIROC6", "MPI-ESM1-2-LR"})
            self.assertGreaterEqual(report["coverage"], .20)
            self.assertGreaterEqual(report["min_monthly"], .70)
            for name, stats in metrics.items():
                self.assertLess(stats["closure"], 1e-6)
                slope = np.polyfit(np.arange(34), stats["annual"], 1)[0] * 10
                self.assertAlmostEqual(stats["trend"], slope)
                if name != "HadSST4":
                    delta = np.subtract(stats["annual"], metrics["HadSST4"]["annual"])
                    self.assertAlmostEqual(stats["bias"], delta.mean())
                    self.assertAlmostEqual(stats["rmse"], np.sqrt(np.mean(delta**2)))
                    self.assertAlmostEqual(stats["difference"], slope - metrics["HadSST4"]["trend"])
