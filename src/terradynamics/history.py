"""Offline observation-based analysis, separate from the CMIP6 scenario catalogue."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import numpy as np

from .assets import sha256
from .climate import NativeGrid
from .product import render_frame

DATA = Path(__file__).with_name("hadcrut-annual.npz")
REVISION = "c703ef34bd4ea3d4e479e93f83c4835617b69f1d287fa81da03e659b76a9e965"
YEARS = range(1850, 2026)
INPUTS = {
    "had-grid.nc": {
        "url": "https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/analysis/HadCRUT.5.2.0.0.analysis.anomalies.ensemble_mean.nc",
        "sha256": "4abf66bddc99e30320afeed5a002d8a07468f0c4f38be100c691d1a2e62243e9",
        "bytes": 32879045,
    },
    "had-global.csv": {
        "url": "https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.2.0.0/analysis/diagnostics/HadCRUT.5.2.0.0.analysis.summary_series.global.annual.csv",
        "sha256": "3a244a88d0d545826f0381d4d84ac3edb985aad45d92fd232450706361af93a3",
        "bytes": 7046,
    },
}
PALETTE = [(-4, "#254999"), (-2, "#5e9fdb"), (0, "#f2eee5"),
           (2, "#e98250"), (4, "#a62037")]


def grid():
    lat = np.arange(-87.5, 90, 5)
    lon = np.arange(-177.5, 180, 5)
    return NativeGrid(lat, lon, lat[:, None] + [-2.5, 2.5], lon[:, None] + [-2.5, 2.5])


@dataclass(frozen=True)
class History:
    grid: NativeGrid
    fields: np.ndarray
    manifest: dict

    @classmethod
    def load(cls):
        if sha256(DATA) != REVISION:
            raise ValueError("Historical analysis checksum mismatch")
        with np.load(DATA, allow_pickle=False) as archive:
            fields = archive["annual"]
            summary = archive["global_series"]
        native = grid()
        frames = []
        for year, values, (mean, low, high) in zip(YEARS, fields, summary, strict=True):
            frames.append({
                "id": str(year), "period": "annual", "start": f"{year}-01-01",
                "end": f"{year + 1}-01-01", "global_mean_c": mean,
                "lower_c": low, "upper_c": high,
                "area_fraction": native.area_mean(np.isfinite(values).astype(float)),
            })
        return cls(native, fields, {
            "id": "HadCRUT.5.2.0.0", "status": "observation_based_analysis",
            "revision": REVISION, "inputs": INPUTS, "calendar": "standard",
            "reference": "1961-1990", "units": "°C", "grid": "5° x 5° EPSG:4326",
            "method": "Duration-weighted mean of 12 complete monthly ensemble-mean anomalies. "
                      "Land air and sea surface blend with statistical infilling. Missing cells transparent.",
            "global_method": "Official global annual estimates and 95% limits from the Met Office CSV",
            "citation": "Morice et al. (2021), https://doi.org/10.1029/2019JD032361",
            "licence": "OGL-3.0", "terms": "https://www.metoffice.gov.uk/hadobs/hadcrut5/terms_and_conditions.html",
            "acknowledgement": "HadCRUT.5.2.0.0 data were obtained from http://www.metoffice.gov.uk/hadobs/hadcrut5 "
                               "on 28 December 2026 and are © British Crown Copyright, Met Office 2026, "
                               "provided under an Open Government License, "
                               "http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
            "palette": PALETTE, "frames": frames,
        })

    def series(self, lat, lon):
        row, col = self.grid.index(lat, lon)
        return {
            "query": {"lat": lat, "lon": lon}, "units": "°C", "reference": "1961-1990",
            "native_cell": {"lat": float(self.grid.lat[row]), "lon": float(self.grid.lon[col])},
            "values": [{"id": str(year), "value": float(value) if np.isfinite(value) else None}
                       for year, value in zip(YEARS, self.fields[:, row, col], strict=True)],
        }

    def png(self, year):
        image = render_frame(self.grid, self.fields[year - YEARS.start], PALETTE, 0)
        with BytesIO() as output:
            image.save(output, format="PNG")
            return output.getvalue()
