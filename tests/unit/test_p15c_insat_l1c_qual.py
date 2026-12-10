# -*- coding: utf-8 -*-
"""Stage 8 - tests for INSAT-3DR L1C scientific qualification.

Uses small synthetic fixtures so the large authentic HDF5 granules are not
loaded unnecessarily.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import h5py
import numpy as np
import pytest

REPO = Path(__file__).resolve().parent.parent.parent
import sys  # noqa: E402

sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.insat_l1c import (  # noqa: E402
    CHANNELS,
    brightness_temperature_k,
    channel_mask,
    crop_window,
    match_best_track,
    open_granule,
)

# --------------------------------------------------------------------------
# fixtures
# --------------------------------------------------------------------------


def _planck_rad(bt_k: np.ndarray, lam_um: float) -> np.ndarray:
    lam = lam_um * 1e-6
    a = 2 * 6.62607015e-34 * 2.99792458e8 ** 2 / lam ** 5 * 1e-6 * 0.1
    return a / np.expm1(1.4387770e-2 / (lam * np.asarray(bt_k, dtype=float)))


def make_granule(path: Path, counts: np.ndarray | None = None, lut_temp=None, lut_rad=None) -> Path:
    """Create a minimal L1C-SGP-shaped HDF5 granule."""
    h, w = 41, 45  # odd counts so (0, 75) is an exact grid point
    if counts is None:
        counts = np.full((1, h, w), 500, dtype=np.uint16)
    if lut_temp is None:
        lut_temp = np.linspace(340.0, 180.0, 1024).astype(np.float32)
    if lut_rad is None:
        lut_rad = _planck_rad(lut_temp.astype(float), 10.785).astype(np.float32)
    x = np.linspace(-6.0e6, 6.0e6, w)
    y = np.linspace(-6.0e6, 6.0e6, h)
    with h5py.File(path, "w") as f:
        f.attrs["Satellite_Name"] = b"INSAT-3DR"
        f.attrs["Sensor_Id"] = b"IMG"
        f.attrs["Processing_Level"] = b"L1C"
        f.attrs["Product_Type"] = b"SECTOR"
        f.attrs["Acquisition_Start_Time"] = b"29-NOV-2017T20:15:24"
        f.attrs["Acquisition_End_Time"] = b"29-NOV-2017T20:42:18"
        f.attrs["Acquisition_Time_in_GMT"] = b"2015"
        f.create_dataset("X", data=x)
        f.create_dataset("Y", data=y)
        f.create_dataset("time", data=[9421695.0])
        pi = f.create_dataset("Projection_Information", data=[0])
        pi.attrs["longitude_of_projection_origin"] = [75.0]
        pi.attrs["semi_major_axis"] = [6378137.0]
        pi.attrs["grid_mapping_name"] = b"mercator"
        d = f.create_dataset("IMG_TIR1", data=counts, dtype=np.uint16)
        d.attrs["_FillValue"] = [1023]
        f.create_dataset("IMG_TIR1_TEMP", data=lut_temp)
        f.create_dataset("IMG_TIR1_RADIANCE", data=lut_rad)
    return path


# --------------------------------------------------------------------------
# calibration
# --------------------------------------------------------------------------


def test_calibration_is_direct_lut_indexing(tmp_path):
    lut = np.linspace(300.0, 200.0, 1024).astype(np.float32)
    counts = np.array([[[0, 256, 512, 1023]]], dtype=np.uint16)
    p = make_granule(tmp_path / "g.h5", counts=counts, lut_temp=lut)
    with h5py.File(p, "r") as f:
        bt = brightness_temperature_k(f, "TIR1")
    assert bt.shape == (1, 4)
    assert bt[0, 0] == pytest.approx(300.0, abs=0.1)
    assert bt[0, 3] == pytest.approx(200.0, abs=0.1)
    assert bt[0, 0] > bt[0, 3]  # higher DN -> colder in this product


def test_lut_radiance_and_temp_are_planck_consistent(tmp_path):
    bt = np.linspace(340.0, 180.0, 1024)
    rad = _planck_rad(bt, 10.785)
    p = make_granule(tmp_path / "g.h5", lut_temp=bt.astype(np.float32), lut_rad=rad.astype(np.float32))
    with h5py.File(p, "r") as f:
        lut_t = f["IMG_TIR1_TEMP"][()].astype(float)
        lut_r = f["IMG_TIR1_RADIANCE"][()].astype(float)
    lam = 10.785e-6
    a = 2 * 6.62607015e-34 * 2.99792458e8 ** 2 / lam ** 5 * 1e-6 * 0.1
    back = (1.4387770e-2 / lam) / np.log1p(a / lut_r)
    valid = np.isfinite(back)
    assert np.median(np.abs(back[valid] - lut_t[valid])) < 0.5


def test_fill_value_masks(tmp_path):
    counts = np.full((1, 8, 8), 500, dtype=np.uint16)
    counts[0, 0, 0] = 1023
    p = make_granule(tmp_path / "g.h5", counts=counts)
    with h5py.File(p, "r") as f:
        m = channel_mask(f, "TIR1")
    assert m["fill_ratio"] == pytest.approx(1 / 64)
    assert m["valid_mask"].sum() == 63


# --------------------------------------------------------------------------
# geolocation
# --------------------------------------------------------------------------


def test_mercator_latlon_matches_documented_corners(tmp_path):
    p = make_granule(tmp_path / "g.h5")
    g = open_granule(p)
    lat, lon = g.latlon()
    assert lon[0, 0] == pytest.approx(75.0 + np.rad2deg(-6.0e6 / 6378137.0))
    assert lat[0, 0] == pytest.approx(np.rad2deg(2 * np.arctan(np.exp(-6.0e6 / 6378137.0)) - np.pi / 2))
    assert lat.shape == g.shape and lon.shape == g.shape


def test_crop_window_geometry_and_center(tmp_path):
    p = make_granule(tmp_path / "g.h5")
    g = open_granule(p)
    lat, lon = g.latlon()
    cw = crop_window(lat, lon, 0.0, 75.0, extent_km=120.0, pixel_spacing_km=4.0)
    half = int(round(60.0 / 4.0))
    assert cw["shape"] == (2 * half + 1, 2 * half + 1)
    assert cw["actual_center_lat"] == pytest.approx(0.0, abs=1.0)
    assert cw["actual_center_lon"] == pytest.approx(75.0, abs=1.0)
    assert cw["valid_pixel_fraction"] == pytest.approx(1.0)


def test_open_granule_rejects_non_l1c_file(tmp_path):
    p = tmp_path / "bad.h5"
    with h5py.File(p, "w") as f:
        f.create_dataset("foo", data=[1, 2, 3])
    with pytest.raises(ValueError, match="missing required L1C datasets"):
        open_granule(p)


# --------------------------------------------------------------------------
# best-track labelling
# --------------------------------------------------------------------------


def _series():
    base = datetime(2017, 11, 29, tzinfo=UTC)
    return [
        {
            "valid_utc": (base + timedelta(hours=3 * i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lat": 6.0 + i * 0.1,
            "lon": 80.0 - i * 0.1,
            "wind_kt_imd_3min": 25.0 + 5 * i,
            "pressure_hpa": 1000.0 - i,
            "grade": "D",
        }
        for i in range(10)
    ]


def test_direct_match_within_cadence_keeps_wind():
    m = match_best_track(_series(), "OCKHI", datetime(2017, 11, 29, 9, tzinfo=UTC), "IMD", "3-minute")
    assert m.method == "direct"
    assert m.directly_observed is True
    assert m.wind_kt == 40.0
    assert m.dt_seconds == 0.0


def test_interpolation_estimates_position_but_never_wind():
    # a 30-minute tolerance is tighter than the 3-hourly cadence, forcing the
    # interpolation branch rather than a direct synoptic match
    m = match_best_track(
        _series(),
        "OCKHI",
        datetime(2017, 11, 29, 10, tzinfo=UTC),
        "IMD",
        "3-minute",
        max_direct_dt_seconds=1800.0,
    )
    assert m.method == "linear_interpolation"
    assert m.directly_observed is False
    assert m.wind_kt is None  # wind is never interpolated
    assert 6.3 < m.lat < 6.4  # one third of the way from the 09:00 to 12:00 position


def test_wind_averaging_is_preserved_not_converted():
    m = match_best_track(_series(), "OCKHI", datetime(2017, 11, 29, 9, tzinfo=UTC), "IMD", "3-minute sustained")
    assert m.wind_averaging == "3-minute sustained"
    assert m.wind_kt == 40.0


def test_no_universal_wind_conversion_between_agencies():
    a = match_best_track(_series(), "X", datetime(2017, 11, 29, 9, tzinfo=UTC), "IMD", "3-minute")
    u = match_best_track(_series(), "X", datetime(2017, 11, 29, 9, tzinfo=UTC), "JTWC", "1-minute")
    assert a.wind_kt == u.wind_kt  # values preserved; only the label differs
    assert a.wind_averaging != u.wind_averaging


# --------------------------------------------------------------------------
# archive integrity / provenance
# --------------------------------------------------------------------------


def test_source_file_is_immutable_under_read(tmp_path):
    p = make_granule(tmp_path / "g.h5")
    before = hashlib.sha256(p.read_bytes()).hexdigest()
    open_granule(p)
    with h5py.File(p, "r") as f:
        _ = brightness_temperature_k(f, "TIR1")
    after = hashlib.sha256(p.read_bytes()).hexdigest()
    assert before == after


def test_manifest_storm_integrity_and_no_leakage_partitions():
    recs = json.loads(
        (REPO / "data/manifests/p15b_download_manifest.json").read_text(encoding="utf-8")
    )["first_validation_batch"]["records"]
    assert len(recs) == 60
    assert {r["storm_name"] for r in recs} == {"OCKHI", "TITLI", "KYARR"}
    by_storm: dict[str, list[str]] = {}
    for r in recs:
        by_storm.setdefault(r["storm_name"], []).append(r["identifier"])
    for ids in by_storm.values():
        assert len(ids) == len(set(ids))
    assert sum(len(v) for v in by_storm.values()) == 60


def test_channel_metadata_declares_native_vs_product_resolution():
    assert CHANNELS["WV"]["native_res_km"] == 8.0
    assert CHANNELS["WV"]["product_res_km"] == 4.0
    assert CHANNELS["VIS"]["native_res_km"] == 1.0
    assert CHANNELS["VIS"]["product_res_km"] == 4.0
