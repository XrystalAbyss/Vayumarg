"""INSAT-3DR L1C SGP granule reader, radiometric calibration and geolocation.

Scope
-----
The P1.5B archive (``3RIMG_*_L1C_SGP_V01R00.h5``) is a *sector* product.  Unlike
the older L1B_STD granules handled by :mod:`vayumarg.satellite.crop_engine` it
does **not** carry ``Latitude`` / ``Longitude`` datasets; geolocation is a
spherical Mercator projection described by ``Projection_Information`` with
projection coordinates ``X`` (columns) and ``Y`` (rows).

Calibration convention (evidence-based)
---------------------------------------
``IMG_*`` datasets hold 10-bit **digital counts** (``uint16``, ``_FillValue``
1023 for the infrared channels and 0 for VIS/SWIR).  The physical quantities
are 1024-entry lookup tables (LUTs) stored alongside each channel:

* ``IMG_<CH>_RADIANCE`` -> radiance in ``mW.cm-2.sr-1.micron-1``
* ``IMG_<CH>_TEMP``     -> brightness temperature in ``K``
* ``IMG_VIS_ALBEDO``    -> albedo in ``%``

The correct mapping is **direct indexing by the stored DN**:
``value = LUT[np.clip(count, 0, 1023)]``.  This is established by three
independent checks on the authentic archive:

1. ``Planck(LUT_RAD[i]) == LUT_TEMP[i]`` at the same index (median agreement
   0.04 K for TIR-1/TIR-2), so the two LUTs share one index convention.
2. Direct indexing yields physically plausible brightness temperatures
   (TIR-1 mean ~269 K, cold convective tops near 180 K); inverted indexing
   yields 287-340 K, which is impossible for Earth's atmosphere.
3. A night-time granule (01:45 IST) has a direct-indexed VIS albedo of ~4.7 %
   (dark) versus 99.8 % inverted.

The ``online_radiance_*`` attributes are *not* in the same convention: they
agree with the LUTs only when their count variable is taken as ``1023 - DN``
(the convention flagged by the channel's ``invert = true`` attribute).  They
are therefore retained as provenance only and are not used for calibration.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import h5py
import numpy as np

from vayumarg.core.logging import get_logger

logger = get_logger("vayumarg.satellite.insat_l1c")

EARTH_RADIUS_M = 6378137.0  # WGS84 semi-major axis, matches Projection_Information

#: Channel specifications for the L1C SGP sector product.
CHANNELS: dict[str, dict] = {
    "TIR1": {
        "dataset": "IMG_TIR1",
        "lut_temp": "IMG_TIR1_TEMP",
        "lut_rad": "IMG_TIR1_RADIANCE",
        "wavelength_um": 10.785,
        "fill_value": 1023,
        "product_res_km": 4.0,
    },
    "TIR2": {
        "dataset": "IMG_TIR2",
        "lut_temp": "IMG_TIR2_TEMP",
        "lut_rad": "IMG_TIR2_RADIANCE",
        "wavelength_um": 11.966,
        "fill_value": 1023,
        "product_res_km": 4.0,
    },
    "WV": {
        "dataset": "IMG_WV",
        "lut_temp": "IMG_WV_TEMP",
        "lut_rad": "IMG_WV_RADIANCE",
        "wavelength_um": 6.866,
        "fill_value": 1023,
        "product_res_km": 4.0,  # resampled; sensor-native WV is 8 km
        "native_res_km": 8.0,
    },
    "MIR": {
        "dataset": "IMG_MIR",
        "lut_temp": "IMG_MIR_TEMP",
        "lut_rad": "IMG_MIR_RADIANCE",
        "wavelength_um": 3.907,
        "fill_value": 1023,
        "product_res_km": 4.0,
    },
    "VIS": {
        "dataset": "IMG_VIS",
        "lut_albedo": "IMG_VIS_ALBEDO",
        "lut_rad": "IMG_VIS_RADIANCE",
        "wavelength_um": 0.65,
        "fill_value": 0,
        "product_res_km": 4.0,
        "native_res_km": 1.0,
    },
    "SWIR": {
        "dataset": "IMG_SWIR",
        "lut_rad": "IMG_SWIR_RADIANCE",
        "wavelength_um": 1.625,
        "fill_value": 0,
        "product_res_km": 4.0,
        "native_res_km": 1.0,
    },
}

FOUR_CHANNELS = ("TIR1", "TIR2", "WV", "MIR")


def _parse_gmt(value: bytes | str) -> datetime:
    """Parse the INSAT ``DD-MON-YYYYThh:mm:ss`` attribute into an aware UTC datetime."""
    text = value.decode() if isinstance(value, bytes) else str(value)
    return datetime.strptime(text, "%d-%b-%YT%H:%M:%S").replace(tzinfo=UTC)


@dataclass
class L1CGranule:
    """A parsed L1C SGP sector granule."""

    path: Path
    satellite: str
    sensor: str
    processing_level: str
    product_type: str
    acquisition_start_utc: datetime
    acquisition_end_utc: datetime
    time_minutes_since_2000: float
    x_m: np.ndarray  # (width,) projection x in metres
    y_m: np.ndarray  # (height,) projection y in metres
    longitude_of_projection_origin: float
    radius_m: float
    shape: tuple[int, int]  # (height, width)
    attrs: dict = field(default_factory=dict)

    @property
    def nominal_central_point(self) -> tuple[float, float]:
        """(latitude, longitude) of the nominal sub-satellite point."""
        v = self.attrs.get("Nominal_Central_Point_Coordinates(degrees)_Latitude_Longitude", [0.0, 74.0])
        arr = np.asarray(v, dtype=float).ravel()
        return float(arr[0]), float(arr[1])

    def latlon(self) -> tuple[np.ndarray, np.ndarray]:
        """Return (latitude, longitude) grids of shape (height, width) in degrees."""
        lon = np.deg2rad(self.longitude_of_projection_origin) + self.x_m / self.radius_m
        lat = 2.0 * np.arctan(np.exp(self.y_m / self.radius_m)) - math.pi / 2.0
        lon2d = np.broadcast_to(lon[None, :], self.shape)
        lat2d = np.broadcast_to(lat[:, None], self.shape)
        return np.rad2deg(lat2d), np.rad2deg(lon2d)

    def pixel_spacing_km(self) -> tuple[float, float]:
        """Mean pixel spacing in km along (y, x)."""
        dy = float(np.abs(np.diff(self.y_m)).mean()) / 1000.0
        dx = float(np.abs(np.diff(self.x_m)).mean()) / 1000.0
        return dy, dx


def open_granule(path: Path) -> L1CGranule:
    """Open an L1C SGP granule and read its projection metadata."""
    path = Path(path)
    with h5py.File(path, "r") as h5:
        req_datasets = ("X", "Y", "Projection_Information", "time")
        req_attrs = ("Acquisition_Start_Time", "Acquisition_End_Time")
        missing = [k for k in req_datasets if k not in h5] + [
            k for k in req_attrs if k not in h5.attrs
        ]
        if missing:
            raise ValueError(f"{path.name}: missing required L1C datasets/attributes {missing}")
        pi = h5["Projection_Information"]
        lon0 = float(np.asarray(pi.attrs["longitude_of_projection_origin"]).ravel()[0])
        radius = float(np.asarray(pi.attrs.get("semi_major_axis", [EARTH_RADIUS_M])).ravel()[0])
        return L1CGranule(
            path=path,
            satellite=_s(h5.attrs.get("Satellite_Name")),
            sensor=_s(h5.attrs.get("Sensor_Id")),
            processing_level=_s(h5.attrs.get("Processing_Level")),
            product_type=_s(h5.attrs.get("Product_Type")),
            acquisition_start_utc=_parse_gmt(h5.attrs["Acquisition_Start_Time"]),
            acquisition_end_utc=_parse_gmt(h5.attrs["Acquisition_End_Time"]),
            time_minutes_since_2000=float(np.asarray(h5["time"][()]).ravel()[0]),
            x_m=np.asarray(h5["X"][()], dtype=np.float64),
            y_m=np.asarray(h5["Y"][()], dtype=np.float64),
            longitude_of_projection_origin=lon0,
            radius_m=radius,
            shape=(h5["Y"].shape[0], h5["X"].shape[0]),
            attrs={k: v for k, v in h5.attrs.items()},
        )


# --------------------------------------------------------------------------
# Label timing quality
# --------------------------------------------------------------------------
LABEL_OFFSET_BINS: tuple[tuple[float, float, str], ...] = (
    (0.0, 30.0, "0-30min"),
    (30.0, 90.0, "30-90min"),
    (90.0, 180.0, "90-180min"),
    (180.0, float("inf"), ">180min"),
)

LABEL_EXACT = "EXACT_TIME"
LABEL_NEARBY = "NEARBY_OBSERVED"
LABEL_INTERPOLATED = "INTERPOLATED_POSITION"
LABEL_MISSING = "MISSING_OR_UNCERTAIN"


def label_timing_bin(dt_seconds: float) -> str:
    """Return the quality bin for a label time offset (minutes)."""
    minutes = abs(dt_seconds) / 60.0
    for lo, hi, name in LABEL_OFFSET_BINS:
        if lo < minutes <= hi:
            return name
    return LABEL_OFFSET_BINS[0][2]


def classify_label(dt_seconds: float, method: str, wind_kt: float | None) -> str:
    """Classify how a label was obtained.

    ``EXACT_TIME`` requires a zero offset.  A nearest synoptic fix is *nearby
    observed*, never exact, and is further qualified by its offset bin.  An
    interpolated position is reported as such even though it carries no wind.
    """
    if method == "linear_interpolation":
        return LABEL_INTERPOLATED
    if wind_kt is None:
        return LABEL_MISSING
    if method == "direct":
        if abs(dt_seconds) == 0.0:
            return LABEL_EXACT
        return f"{LABEL_NEARBY}_{label_timing_bin(dt_seconds)}"
    return LABEL_MISSING


def _s(value) -> str:
    if isinstance(value, bytes):
        return value.decode()
    return str(value)


def read_counts(h5: h5py.File, channel: str) -> np.ndarray:
    """Return the 2-D (height, width) digital-count array for a channel."""
    ds = CHANNELS[channel]["dataset"]
    return np.asarray(h5[ds][0], dtype=np.int32)


def brightness_temperature_k(h5: h5py.File, channel: str) -> np.ndarray:
    """Calibrate digital counts to brightness temperature (K) via the channel LUT.

    Direct DN indexing — see the module docstring for the evidence.
    """
    cfg = CHANNELS[channel]
    counts = read_counts(h5, channel)
    lut = np.asarray(h5[cfg["lut_temp"]][()], dtype=np.float64)
    return lut[np.clip(counts, 0, len(lut) - 1)]


def radiance(h5: h5py.File, channel: str) -> np.ndarray:
    """Calibrate digital counts to radiance (mW.cm-2.sr-1.micron-1)."""
    cfg = CHANNELS[channel]
    counts = read_counts(h5, channel)
    lut = np.asarray(h5[cfg["lut_rad"]][()], dtype=np.float64)
    return lut[np.clip(counts, 0, len(lut) - 1)]


def channel_mask(h5: h5py.File, channel: str) -> dict[str, np.ndarray]:
    """Return fill / valid / clamped masks for a channel.

    Visible and SWIR channels carry no brightness-temperature LUT, so their
    clamped fraction is reported as zero rather than inferred.
    """
    cfg = CHANNELS[channel]
    counts = read_counts(h5, channel)
    fill = cfg["fill_value"]
    valid = counts != fill
    out = {
        "counts": counts,
        "valid_mask": valid,
        "fill_ratio": float(np.mean(~valid)),
    }
    lut_name = cfg.get("lut_temp")
    if lut_name and lut_name in h5:
        lut = np.asarray(h5[lut_name][()], dtype=np.float64)
        clamped_min = int(np.where(lut == float(np.min(lut)))[0][0])
        clamped = counts >= clamped_min
        out["clamped_mask"] = clamped
        out["clamped_ratio"] = float(np.mean(clamped[valid])) if np.any(valid) else 0.0
        out["clamped_count_min"] = clamped_min
    else:
        out["clamped_mask"] = np.zeros_like(valid)
        out["clamped_ratio"] = 0.0
        out["clamped_count_min"] = None
    return out


def crop_window(
    lat: np.ndarray,
    lon: np.ndarray,
    center_lat: float,
    center_lon: float,
    extent_km: float,
    pixel_spacing_km: float,
) -> dict:
    """Compute an aligned crop window centred on the nearest pixel to a storm centre.

    Returns the integer row/column slice plus the physical extent actually covered.
    """
    h, w = lat.shape
    dist = (lat - center_lat) ** 2 + (lon - center_lon) ** 2
    r_c, c_c = np.unravel_index(int(np.nanargmin(dist)), dist.shape)
    half = int(round((extent_km / 2.0) / pixel_spacing_km))
    r0, r1 = max(0, r_c - half), min(h, r_c + half + 1)
    c0, c1 = max(0, c_c - half), min(w, c_c + half + 1)
    covered = lat[r0:r1, c0:c1]
    covered_lon = lon[r0:r1, c0:c1]
    valid = np.isfinite(covered) & np.isfinite(covered_lon)
    return {
        "row_slice": (r0, r1),
        "col_slice": (c0, c1),
        "center_pixel": (int(r_c), int(c_c)),
        "actual_center_lat": float(lat[r_c, c_c]),
        "actual_center_lon": float(lon[r_c, c_c]),
        "extent_km_requested": float(extent_km),
        "extent_km_actual": float((r1 - r0) * pixel_spacing_km),
        "lat_min": float(np.nanmin(covered)),
        "lat_max": float(np.nanmax(covered)),
        "lon_min": float(np.nanmin(covered_lon)),
        "lon_max": float(np.nanmax(covered_lon)),
        "valid_pixel_fraction": float(np.mean(valid)),
        "shape": (r1 - r0, c1 - c0),
    }


# --------------------------------------------------------------------------
# Best-track labelling
# --------------------------------------------------------------------------
@dataclass
class BestTrackMatch:
    """Result of matching one satellite acquisition to a best-track record."""

    storm: str
    source: str
    valid_utc: datetime
    lat: float
    lon: float
    wind_kt: float | None
    wind_averaging: str
    pressure_hpa: float | None
    grade: str | None
    dt_seconds: float
    method: str  # "direct" or "linear_interpolation"
    directly_observed: bool
    # Position and intensity are matched independently and reported separately:
    # a time-matched position interpolation must never be read as a wind value.
    position_dt_seconds: float | None = None
    position_method: str = "direct"
    intensity_dt_seconds: float | None = None
    intensity_method: str = "direct"
    imd_record_key: str | None = None


def match_best_track(
    records: list[dict],
    storm: str,
    acquisition_utc: datetime,
    source: str,
    wind_averaging: str,
    max_direct_dt_seconds: float = 3 * 3600.0,
) -> BestTrackMatch:
    """Match an acquisition time to a best-track series.

    Uses the nearest synoptic record when it is within ``max_direct_dt_seconds``
    (the IMD/RSMC series is 3-hourly); otherwise linearly interpolates position
    between the bracketing records and flags the value as estimated.  Wind is
    only ever taken from a *directly observed* record, never interpolated.
    """
    pts = sorted(
        (
            datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC),
            float(r["lat"]),
            float(r["lon"]),
            r.get("wind_kt_imd_3min", r.get("wind_kt")),
            r.get("pressure_hpa"),
            str(r.get("grade", "") or ""),
        )
        for r in records
        if r.get("lat") is not None and r.get("lon") is not None
    )
    if not pts:
        raise ValueError(f"no usable best-track positions for {storm}")

    times = [p[0] for p in pts]
    nearest = min(range(len(pts)), key=lambda i: abs((times[i] - acquisition_utc).total_seconds()))
    dt = abs((times[nearest] - acquisition_utc).total_seconds())

    if dt <= max_direct_dt_seconds:
        t, lat, lon, wind, pres, grade = pts[nearest]
        key = f"{storm}@{t.strftime('%Y-%m-%dT%H:%M:%SZ')}"
        return BestTrackMatch(
            storm=storm,
            source=source,
            valid_utc=t,
            lat=lat,
            lon=lon,
            wind_kt=wind,
            wind_averaging=wind_averaging,
            pressure_hpa=pres,
            grade=grade,
            dt_seconds=dt,
            method="direct",
            directly_observed=True,
            position_dt_seconds=dt,
            position_method="direct",
            intensity_dt_seconds=dt,
            intensity_method="direct",
            imd_record_key=key,
        )

    # bracket and interpolate position only
    before = [i for i, t in enumerate(times) if t <= acquisition_utc]
    after = [i for i, t in enumerate(times) if t >= acquisition_utc]
    if not before or not after:
        t, lat, lon, wind, pres, grade = pts[nearest]
        return BestTrackMatch(
            storm=storm, source=source, valid_utc=t, lat=lat, lon=lon, wind_kt=None,
            wind_averaging=wind_averaging, pressure_hpa=None, grade=None,
            dt_seconds=dt, method="nearest_unextrapolatable", directly_observed=False,
            position_dt_seconds=dt, position_method="nearest_unextrapolatable",
            intensity_dt_seconds=dt, intensity_method="nearest_observed_not_used",
            imd_record_key=f"{storm}@{t.strftime('%Y-%m-%dT%H:%M:%SZ')}",
        )
    i0, i1 = before[-1], after[0]
    t0, t1 = times[i0], times[i1]
    frac = (acquisition_utc - t0).total_seconds() / (t1 - t0).total_seconds()
    lat = pts[i0][1] + frac * (pts[i1][1] - pts[i0][1])
    lon = pts[i0][2] + frac * (pts[i1][2] - pts[i0][2])
    return BestTrackMatch(
        storm=storm,
        source=source,
        valid_utc=acquisition_utc,
        lat=lat,
        lon=lon,
        wind_kt=None,  # wind is never interpolated
        wind_averaging=wind_averaging,
        pressure_hpa=None,
        grade=None,
        dt_seconds=dt,
        method="linear_interpolation",
        directly_observed=False,
        position_dt_seconds=0.0,
        position_method="linear_interpolation_between_fixes",
        intensity_dt_seconds=dt,
        intensity_method="nearest_observed_not_used",
        imd_record_key=f"{storm}@{t0.strftime('%Y-%m-%dT%H:%M:%SZ')}|{t1.strftime('%Y-%m-%dT%H:%M:%SZ')}",
    )
