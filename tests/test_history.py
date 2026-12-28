"""Verify the bundled analysis, including installations without projection assets."""

from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image

from terradynamics.api import create_app
from terradynamics.history import History, YEARS


class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = History.load()

    def test_published_global_series_and_bounds(self):
        frames = self.history.manifest["frames"]
        self.assertEqual([frame["id"] for frame in frames], list(map(str, YEARS)))
        self.assertEqual(frames[0]["global_mean_c"], -0.42677823)
        self.assertEqual(frames[-1]["global_mean_c"], 1.0732167)
        for frame in frames:
            self.assertLessEqual(frame["lower_c"], frame["global_mean_c"])
            self.assertLessEqual(frame["global_mean_c"], frame["upper_c"])
            self.assertTrue(0 < frame["area_fraction"] <= 1)
        self.assertAlmostEqual(frames[0]["area_fraction"], 0.3084822169)
        self.assertAlmostEqual(frames[-1]["area_fraction"], 0.9774410409)

    def test_missing_and_valid_cells_use_the_same_mask_on_the_map_and_in_the_series(self):
        grid = self.history.grid
        with Image.open(BytesIO(self.history.png(1850))) as image:
            for valid in (False, True):
                row, col = np.argwhere(np.isfinite(self.history.fields[0]) == valid)[0]
                lat, lon = grid.lat[row], grid.lon[col]
                series = self.history.series(lat, lon)
                self.assertEqual(series["values"][0]["value"] is not None, valid)
                pixel = int((lon + 180) * image.width / 360), int((90 - lat) * image.height / 180)
                self.assertEqual(image.getpixel(pixel)[3], 255 if valid else 0)
        self.assertEqual(self.history.series(0, -180)["values"], self.history.series(0, 180)["values"])

    def test_api_time_limits_and_export(self):
        with TemporaryDirectory() as root:
            with TestClient(create_app(Path(root), Path(root)), base_url="http://localhost") as client:
                for year in (1849, 2026):
                    self.assertEqual(client.get(f"/api/v1/history/frames/{year}.png").status_code, 404)
                self.assertEqual(client.get("/api/v1/history/series?lat=91&lon=0").status_code, 422)
                export = client.get("/api/v1/history/series?lat=46.16&lon=-1.22&export=true").json()
                self.assertEqual(export["native_cell"], {"lat": 47.5, "lon": -2.5})
                self.assertEqual(export["manifest"], client.get("/api/v1/history/manifest").json())
                self.assertEqual(export["values"], self.history.series(46.16, -1.22)["values"])

    def test_damaged_snapshot_fails_closed(self):
        with patch("terradynamics.history.sha256", return_value="invalid"):
            with self.assertRaisesRegex(ValueError, "checksum"):
                History.load()
