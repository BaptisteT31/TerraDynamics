"""Synthetic numerical tests and offline regression checks on the real published summary."""
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import cftime
import numpy as np

from terradynamics.climate import NativeGrid, read_month_axis
from terradynamics.evaluation import (
    check_branch, reference_anomalies, remap, remap_weights, score_region, trend_interval,
)
from terradynamics.history import grid


class SyntheticEvaluation(unittest.TestCase):
    def test_constant_seam_mixed_cells_missing_contributor_and_partial_poles(self):
        target = grid()
        source = NativeGrid(np.array([0]), np.array([45, 225]), np.array([[-90, 90]]),
                            np.array([[-45, 135], [135, 315]]))
        weights = remap_weights(target, source)
        np.testing.assert_allclose(remap(np.full((1, 2), 3.), weights), 3)
        field = remap(np.array([[0., 2.]]), weights)
        self.assertEqual(field[12, 0], 2.)
        self.assertEqual(field[12, -1], 2.)
        self.assertEqual(field[12, 35], 0.)
        self.assertAlmostEqual(target.area_mean(field), 1.)
        partial = NativeGrid(np.array([0]), np.array([47, 227]), np.array([[-89, 89]]),
                             np.array([[-43, 137], [137, 317]]))
        weights = remap_weights(target, partial)
        self.assertAlmostEqual(remap(np.array([[0., 5.]]), weights)[12, 27], 2.)
        result = remap(np.array([[0., np.nan]]), weights)
        self.assertTrue(np.isnan(result[[0, -1], :]).all())
        self.assertTrue(np.isnan(result[12, 27]))
        self.assertEqual(result[12, 35], 0)

    def test_fixed_mask_baseline_gap_zero_and_known_trend(self):
        axes = NativeGrid(np.array([0]), np.arange(-150, 180, 60), np.array([[-90, 90]]),
                          np.arange(-180, 180, 60)[:, None] + [0, 60])
        model = np.zeros((165, 12, 1, 6)) + np.arange(12)[None, :, None, None]
        model += np.arange(165)[:, None, None, None] * 0.02
        model[-1, 3, 0, 0] = np.nan
        anomaly, residual = reference_anomalies(model)
        self.assertLess(residual, 1e-12)
        self.assertTrue(np.isnan(anomaly[:, 3, 0, 0]).all())
        obs = np.zeros_like(anomaly)
        obs[52, 1, 0, 1] = np.nan

        def score(start):
            return score_region({"CRUTEM5": obs, "simulation": anomaly}, np.full((1, 6), 100),
                                axes, np.ones((165, 12)), "all", start, 95)

        report = score(1961)
        self.assertEqual(report["count"], 5)
        result = report["metrics"]["simulation"]
        self.assertAlmostEqual(result["trend_difference"], 0.2)
        np.testing.assert_allclose(result["interval"], [0.2, 0.2])
        self.assertAlmostEqual(result["bias"], -0.54)
        self.assertEqual(score(1901)["metrics"], {})
        with self.assertRaises(ValueError):
            reference_anomalies(model[:-1])

    def test_block_interval_reproducibility_and_shift_on_autocorrelated_series(self):
        residuals = np.random.default_rng(42).standard_normal(94)
        for i in range(1, len(residuals)):
            residuals[i] += 0.7 * residuals[i - 1]
        lower, upper = trend_interval(residuals)
        self.assertLess(lower, upper)
        self.assertEqual([lower, upper], trend_interval(residuals))
        np.testing.assert_allclose(trend_interval(residuals + np.arange(94) * 0.03),
                                   [lower + 0.3, upper + 0.3])

    def test_reject_parent_member_grid_and_branch_mismatch(self):
        parent = dict(source_id="synthetic", experiment_id="historical",
                      variant_label="r1i1p1f1", grid_label="gn")
        child = dict(parent, experiment_id="ssp245", parent_source_id="synthetic",
                     parent_experiment_id="historical", parent_variant_label="r1i1p1f1",
                     branch_time_in_parent=60265, branch_time_in_child=60265,
                     parent_time_units="days since 1850-01-01")
        seam = cftime.DatetimeGregorian(2015, 1, 1)
        units = child["parent_time_units"]
        check_branch(parent, child, seam, seam, units)
        for key in ["parent_source_id", "parent_experiment_id", "parent_variant_label", "variant_label",
                    "grid_label", "branch_time_in_parent", "branch_time_in_child"]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_branch(parent, {**child, key: 0}, seam, seam, units)
        with self.assertRaises(ValueError):
            check_branch(parent, child, seam, cftime.DatetimeGregorian(2015, 2, 1), units)

    def test_month_bounds_leap_year_and_incompatible_calendars(self):
        for clock, days in [("proleptic_gregorian", 366), ("noleap", 365), ("360_day", 360)]:
            units = "days since 2000-01-01"
            edge = np.array([cftime.date2num(cftime.datetime(2000 + i // 12, i % 12 + 1, 1,
                             calendar=clock), units, calendar=clock) for i in range(13)])
            bounds = np.stack([edge[:-1], edge[1:]], axis=1)
            meta = {"time/.zattrs": dict(units=units, calendar=clock),
                    "time_bnds/.zattrs": dict(calendar="gregorian" if days == 366 else clock)}
            with patch("terradynamics.climate.read_block", side_effect=[bounds.mean(axis=1), bounds]):
                self.assertEqual(sum(read_month_axis(None, meta, "synthetic", 2000, 2000)[2]), days)
            with patch("terradynamics.climate.read_block", side_effect=[bounds[:-1].mean(axis=1), bounds]):
                with self.assertRaises(ValueError):
                    read_month_axis(None, meta, "synthetic", 2000, 2000)
            meta["time_bnds/.zattrs"]["calendar"] = "julian"
            with self.assertRaises(ValueError):
                read_month_axis(None, meta, "synthetic", 2000, 2000)


class PublishedEvaluation(unittest.TestCase):
    def test_snapshot_identity_masks_and_diagnostics(self):
        path = Path(__file__).resolve().parents[1] / "apps/web/src/evaluation.json"
        payload = path.read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(sha256(payload).hexdigest(),
                         "cb4be85c3ce5b213dca28f25cd38fad280edc460ac4c776805d8e7ebaae0686d")
        snapshot = json.loads(payload)
        reports = snapshot["reports"]
        self.assertEqual(len({(r["region"], r["start"], r["threshold"]) for r in reports}), 28)
        self.assertEqual(sum(bool(r["metrics"]) for r in reports), 16)
        for r in reports:
            self.assertEqual(len(set(r["cells"])), r["count"])
            self.assertTrue(set(r["cells"]) <= set(r["eligible_cells"]))
            self.assertEqual(bool(r["metrics"]), r["count"] >= 5 and r["coverage"] >= 0.25)
            if not r["metrics"]:
                continue
            obs = np.array(r["metrics"]["CRUTEM5"]["annual"])
            self.assertEqual(len(obs), 1995 - r["start"])
            for name in snapshot["models"]:
                m = r["metrics"][name]
                delta = np.asarray(m["annual"]) - obs
                self.assertAlmostEqual(np.mean(delta), m["bias"], places=7)
                self.assertAlmostEqual(np.sqrt(np.mean(delta ** 2)), m["rmse"], places=7)
                slope = np.polyfit(np.arange(len(delta)), delta, 1)[0]
                self.assertAlmostEqual(10 * slope, m["trend_difference"], places=7)
