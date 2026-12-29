"""Synthetic ensemble controls and offline numerical checks of all published runs."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

import numpy as np

from terradynamics.assets import MODELS
from terradynamics.climate import NativeGrid
from terradynamics.ensemble import annual_sample, summarize

ROOT = Path(__file__).resolve().parents[1]


class SyntheticMembers(unittest.TestCase):
    def test_known_slopes_order_statistics_and_sign_counts(self):
        series = {f"r{i}i1p1f1": (i - 3) * np.arange(11, dtype=float) for i in range(1, 6)}
        result = summarize(series, 0)
        np.testing.assert_allclose(result["quantiles"], [-20, -10, 0, 10, 20])
        self.assertEqual((result["above"], result["equal"], result["below"]), (2, 1, 2))
        self.assertAlmostEqual(result["mean"], 0)
        self.assertAlmostEqual(result["std"], np.sqrt(250))
        series["r3i1p1f1"][4] = np.nan
        with self.assertRaises(ValueError):
            summarize(series, 0)
        del series["r3i1p1f1"]
        with self.assertRaises(ValueError):
            summarize(series, 0)

    def test_missing_support_cannot_change_sample(self):
        grid = NativeGrid(np.array([-60, 30]), np.array([0]), np.array([[-90, -30], [-30, 90]]),
                          np.array([[-180, 180]]))
        values = np.zeros((165, 12, 2, 1))
        values[:, :, 1] = 4
        days = np.ones((165, 12))
        sample = {"start": 1961, "end": 1994, "cells": [0, 1]}
        np.testing.assert_allclose(annual_sample(values, grid, days, sample), np.full(34, 3.))
        values[0] = np.nan
        values[-1, 3, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            annual_sample(values, grid, days, sample)
        sample["cells"] = [1]
        np.testing.assert_allclose(annual_sample(values, grid, days, sample), 4)


class PublishedMembers(unittest.TestCase):
    def test_sources_and_all_member_statistics(self):
        web = ROOT / "apps/web/src"
        payload = (web / "members.json").read_bytes()
        self.assertEqual(sha256(payload).hexdigest(),
                         "f0775bd60cf227e99f36f58e6d3cd45207b1e975534f1fa032703c9d0a66d990")
        data = json.loads(payload)
        for file, digest in data["parents"].items():
            self.assertEqual(sha256((web / file).read_bytes()).hexdigest(), digest)
        self.assertEqual(data["protocol_sha256"], sha256((ROOT / data["protocol"]).read_bytes()).hexdigest())
        self.assertEqual(data["additional_inputs"], json.loads((ROOT / "experiments/member_inputs.json").read_bytes()))
        station = json.loads((web / "evaluation.json").read_bytes())["reports"]
        secondary = json.loads((web / "sensitivity.json").read_bytes())["cases"]
        expected = {}
        for a, b in zip(station, secondary, strict=True):
            for mode, report in [("station", a), ("paired", b["paired"]), ("expanded", b["expanded"])]:
                if report["metrics"]:
                    expected[mode, a["region"], a["threshold"], a["start"]] = report
        self.assertEqual(len(data["cases"]), 60)
        for case in data["cases"]:
            sample = expected.pop((case["mode"], case["region"], case["threshold"], case["start"]))
            self.assertEqual(case["count"], sample["count"])
            self.assertEqual(case["observed"], sample["metrics"][case["reference"]]["trend"])
            self.assertEqual(set(case["models"]), set(MODELS))
            for model, result in case["models"].items():
                runs = result["members"]
                self.assertEqual(list(runs), [f"r{i}i1p1f1" for i in range(1, 6)])
                self.assertEqual(runs["r1i1p1f1"]["annual"], sample["metrics"][model]["annual"])
                slopes = []
                for item in runs.values():
                    annual = item["annual"]
                    slope = 10 * np.polyfit(np.arange(case["start"], 1995), annual, 1)[0]
                    self.assertAlmostEqual(slope, item["trend"], places=7)
                    self.assertAlmostEqual(slope - case["observed"], item["difference"], places=7)
                    slopes.append(slope)
                self.assertAlmostEqual(result["mean"], np.mean(slopes), places=7)
                self.assertAlmostEqual(result["std"], np.std(slopes, ddof=1), places=7)
                np.testing.assert_allclose(result["quantiles"], sorted(slopes), atol=1e-7, rtol=0)
                self.assertEqual(result["above"], sum(s > case["observed"] for s in slopes))
        self.assertFalse(expected)
