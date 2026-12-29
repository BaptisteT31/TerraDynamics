"""Protocol 2 synthetic controls and offline verification of published cell trends."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from terradynamics.assets import MODELS
from terradynamics.climate import NativeGrid
from terradynamics.evaluation import cell_trends, score_region
from terradynamics.history import INPUTS, grid

ROOT = Path(__file__).resolve().parents[1]


class SyntheticSensitivity(unittest.TestCase):
    def test_paired_gap_prevents_partial_substitution_and_expansion_is_separate(self):
        axes = NativeGrid(np.array([0]), np.arange(-165, 180, 30), np.array([[-90, 90]]),
                          np.arange(-180, 180, 30)[:, None] + [0, 30])
        days = np.ones((165, 12))
        shape = (165, 12, 1, 12)
        reference = np.zeros(shape)
        model = np.zeros(shape) + np.arange(165)[:, None, None, None] * np.arange(12) * 0.01
        args = ({"analysis": reference, "model": model}, np.full((1, 12), 100),
                axes, days, "all", 1961, 95)
        required = list(range(6))
        paired = score_region(*args, reference="analysis", required_cells=required)
        self.assertEqual(paired["cells"], required)
        self.assertAlmostEqual(paired["metrics"]["model"]["trend_difference"], 0.25)
        slopes = cell_trends(args[0], paired, axes, days)
        np.testing.assert_allclose(slopes["model"], np.arange(6) * 0.1)
        reference[-1, 11, 0, 5] = np.nan
        paired = score_region(*args, reference="analysis", required_cells=required)
        self.assertEqual(paired["count"], 5)
        self.assertEqual(paired["unavailable"], "incomplete_paired_mask")
        self.assertEqual(paired["metrics"], {})
        self.assertEqual(cell_trends(args[0], paired, axes, days), {})
        expanded = score_region(*args, reference="analysis")
        self.assertEqual(expanded["count"], 11)
        self.assertAlmostEqual(expanded["metrics"]["model"]["trend"], 6.1 / 11)


class PublishedSensitivity(unittest.TestCase):
    def test_reference_support_and_slopes(self):
        base = ROOT / "apps/web/src"
        raw = (base / "evaluation.json").read_bytes()
        content = (base / "sensitivity.json").read_bytes()
        self.assertEqual(sha256(content).hexdigest(),
                         "e32e030e6722eed015e35276d6beb79eba128158db9a5f75f8cb432401e1778e")
        data = json.loads(content)
        self.assertEqual(data["original_sha256"], sha256(raw).hexdigest())
        self.assertEqual(data["protocol_sha256"], sha256((ROOT / data["protocol"]).read_bytes()).hexdigest())
        self.assertEqual(data["input"], INPUTS["had-grid.nc"])
        self.assertEqual(sum(bool(c["paired"]["metrics"]) for c in data["cases"]), 16)
        lat = grid().lat
        for a, case in zip(json.loads(raw)["reports"], data["cases"], strict=True):
            b, c = case["paired"], case["expanded"]
            for key in ("region", "threshold", "start"):
                self.assertEqual(a[key], case[key])
                self.assertEqual(a[key], b[key])
                self.assertEqual(a[key], c[key])
            self.assertEqual(a["cells"], b["cells"])
            self.assertEqual(a["eligible_cells"], c["eligible_cells"])
            self.assertTrue(set(a["cells"]) <= set(c["cells"]))
            self.assertTrue(c["metrics"])
            if a["metrics"]:
                for model in MODELS:
                    self.assertEqual(a["metrics"][model]["annual"], b["metrics"][model]["annual"])
                    self.assertEqual(case["station_trends"][model], b["trends"][model])
            for report, trends in [(a, case["station_trends"]), (b, b["trends"]), (c, c["trends"])]:
                self.assertEqual(set(trends), set(report["metrics"]))
                weights = np.cos(np.radians(lat[np.array(report["cells"]) // 72]))
                for key, slopes in trends.items():
                    self.assertEqual(len(slopes), report["count"])
                    metric = report["metrics"][key]
                    self.assertAlmostEqual(np.average(slopes, weights=weights), metric["trend"], places=7)
                    if key in MODELS and report is not a:
                        model = np.asarray(metric["annual"])
                        ref = np.asarray(report["metrics"]["HadCRUT5"]["annual"])
                        diff = model - ref
                        self.assertAlmostEqual(np.polyfit(np.arange(len(diff)), diff, 1)[0] * 10,
                                               metric["trend_difference"], places=7)
                        self.assertAlmostEqual(diff.mean(), metric["bias"], places=7)
