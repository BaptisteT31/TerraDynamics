"""Synthetic numerical checks and offline evidence for protocol 5 and flow products."""
import calendar
import json
from pathlib import Path
import unittest

import numpy as np

from terradynamics.assets import sha256
from terradynamics.flow import average_currents, pressure_lines, rainfall
from terradynamics.history import grid

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "apps/web/public/flow"
DAYS = np.array([[calendar.monthrange(y, m)[1] for m in range(1, 13)] for y in range(1979, 2015)])


class SyntheticFlow(unittest.TestCase):
    def test_paired_components_and_area_weight(self):
        lat = np.arange(-72.875, 85, .25)
        east = np.ones((632, 1440))
        north = np.full_like(east, -2.)
        east[1, :2] = 3
        north[0, 3] = np.nan
        out = average_currents(east, north, lat)
        weights = np.cos(np.radians(lat[:2]))
        self.assertAlmostEqual(out[0, 0, 0], np.average([1, 3], weights=weights))
        self.assertTrue(np.isnan(out[0, 1]).all())
        np.testing.assert_array_equal(out[-1, -1], [1, -2])

    def test_fixed_sample_and_periods(self):
        data = np.ones((432, 36, 72))
        model = data * 2
        fields = {"GPCP": data, "model": model}
        result = rainfall(fields, grid(), DAYS, "pacific")
        self.assertEqual(len(result["cells"]), 56)
        self.assertEqual(len(result["periods"]), 3)
        score = result["periods"][0]["metrics"]["model"]
        self.assertAlmostEqual(score["seasonal"], 1.)
        self.assertAlmostEqual(score["bias"], 365.25)
        self.assertAlmostEqual(score["spatial"], 365.25)
        self.assertAlmostEqual(result["leap_effect_mm_year"], 1/36)
        model[0, :, -1] = np.nan
        self.assertEqual(len(rainfall(fields, grid(), DAYS, "pacific")["cells"]), 52)
        model[0, :, :2] = np.nan
        self.assertEqual(rainfall(fields, grid(), DAYS, "pacific")["periods"], [])

    def test_pressure_gradient_and_seam(self):
        from terradynamics.climate import NativeGrid

        x, y = np.arange(-180., 180., 10.), np.arange(-85., 90., 10.)
        src = NativeGrid(y, x, y[:, None] + [-5, 5], x[:, None] + [-5, 5])
        pressure = np.broadcast_to(100000. + 100 * y[:, None], (len(y), len(x)))
        line, = [l for l in pressure_lines(src, pressure) if l["level"] == 1004]
        points = np.array(line["points"])
        np.testing.assert_allclose(points[:, 1], 4)
        self.assertEqual(set(points[[0, -1], 0]), {-180, 180})
        with self.assertRaises(ValueError):
            pressure_lines(src, pressure * np.nan)


class FlowEvidence(unittest.TestCase):
    def test_provenance_fields_and_contours(self):
        manifest = json.loads((FOLDER / "manifest.json").read_bytes())
        self.assertEqual(manifest["inputs"], json.loads((ROOT / "experiments/flow_inputs.json").read_bytes()))
        self.assertEqual(len(manifest["outputs"]), 49)
        for name, checksum in manifest["outputs"].items():
            self.assertEqual(sha256(FOLDER / name), checksum)
        for month in range(1, 13):
            vectors = np.fromfile(FOLDER / f"current-{month:02}.bin", dtype="<i2").reshape(316, 720, 2)
            np.testing.assert_array_equal(vectors[:, :, 0] == -32768, vectors[:, :, 1] == -32768)
            self.assertGreater((vectors[:, :, 0] != -32768).sum(), 50000)
            for scenario in ("ssp245", "ssp585"):
                frame = f"2100-{month:02}"
                value = json.loads((FOLDER / f"{scenario}-{frame}.json").read_bytes())
                self.assertEqual((value["scenario"], value["month"]), (scenario, frame))
                self.assertTrue(value["lines"])
                for line in value["lines"]:
                    self.assertEqual(line["level"] % 4, 0)
                    xy = np.array(line["points"])
                    self.assertTrue(np.all(np.abs(xy) <= [180, 90]))
                    self.assertLess(np.max(np.abs(np.diff(xy[:, 0]))), 180)

    def test_gpcp_comparison(self):
        data = json.loads((FOLDER / "rain.json").read_bytes())
        self.assertEqual(data["digest"], sha256(ROOT / data["protocol"]))
        self.assertEqual(len(data["reports"]), 5)
        for src in data["sources"].values():
            self.assertEqual(src["checks"]["complete_months"], 432)
            self.assertLess(src["checks"]["maximum_error_mm_day"], 1e-5)
        for report in data["reports"]:
            self.assertEqual(len(report["cells"]), report["eligible"])
            full, first, last = report["periods"]
            for name, stats in full["metrics"].items():
                np.testing.assert_allclose(stats["annual"],
                    first["metrics"][name]["annual"] + last["metrics"][name]["annual"])
                self.assertAlmostEqual(stats["mean"], np.mean(stats["annual"]))
                self.assertAlmostEqual(stats["mean"], DAYS.sum(axis=0) @ stats["cycle"] / 36)
                if name != "GPCP":
                    ref = full["metrics"]["GPCP"]
                    self.assertAlmostEqual(stats["bias"], stats["mean"] - ref["mean"])
                    err = np.subtract(stats["cycle"], ref["cycle"])
                    self.assertAlmostEqual(stats["seasonal"], np.linalg.norm(err) / np.sqrt(12))
                    self.assertGreaterEqual(stats["spatial"], abs(stats["bias"]))
