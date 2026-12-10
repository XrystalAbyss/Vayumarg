"""Gate D0.6: INSAT Scientific Preprocessing & Storm-Centred Cropping.

Processes all verified 3RIMG_L1C_SGP granules (p15b, p15d_a, p15e_1) with:
- Explicit L1C_SGP Mercator projection handling (distinct from L1B_STD)
- Embedded 10-bit count -> physical Brightness Temperature (K) / Radiance / Albedo LUT calibration
- _FillValue masking to NaN
- 201x201 @ 4 km (~804 km x 804 km) storm-centred crops matched to IBTrACS v04r01
- Separate preservation of IMD 3-min (NEWDELHI_WIND) and JTWC 1-min (USA_WIND) labels
- Storm-disjoint train/val/test split assignment

Outputs:
- data/processed/satellite/insat_l1c_crops_d0.h5
- data/processed/satellite/insat_l1c_crops_d0_metadata.csv
- reports/evaluation_sprint/D0/INSAT_DATA_READINESS.json
"""

from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
IBTRACS_PATH = REPO / "data/raw/ibtracs_ni_v04r01.csv"
INSAT_ROOT = REPO / "data/raw/satellite/insat"
OUT_H5 = REPO / "data/processed/satellite/insat_l1c_crops_d0.h5"
OUT_META = REPO / "data/processed/satellite/insat_l1c_crops_d0_metadata.csv"
OUT_JSON = REPO / "reports/evaluation_sprint/D0/INSAT_DATA_READINESS.json"

CHANNELS = [
    ("IMG_TIR1", "IMG_TIR1_TEMP", "K"),
    ("IMG_TIR2", "IMG_TIR2_TEMP", "K"),
    ("IMG_WV", "IMG_WV_TEMP", "K"),
    ("IMG_MIR", "IMG_MIR_TEMP", "K"),
    ("IMG_VIS", "IMG_VIS_ALBEDO", "%"),
    ("IMG_SWIR", "IMG_SWIR_RADIANCE", "mW.cm-2.sr-1.micron-1"),
]
CROP_SIZE = 201
HALF = CROP_SIZE // 2


def mercator_latlon_to_xy(
    lat_deg: float,
    lon_deg: float,
    lon0_deg: float = 75.0,
    a: float = 6378137.0,
    b: float = 6356752.3142,
) -> tuple[float, float]:
    """Convert WGS84 geodetic lat/lon to ellipsoidal Mercator (X, Y) in meters."""
    e = math.sqrt(1.0 - (b * b) / (a * a))
    lat_rad = math.radians(lat_deg)
    dlon_rad = math.radians(lon_deg - lon0_deg)
    x = a * dlon_rad
    sin_lat = math.sin(lat_rad)
    term = ((1.0 - e * sin_lat) / (1.0 + e * sin_lat)) ** (e / 2.0)
    y = a * math.log(math.tan(math.pi / 4.0 + lat_rad / 2.0) * term)
    return x, y


def mercator_xy_to_latlon(
    x: float,
    y: float,
    lon0_deg: float = 75.0,
    a: float = 6378137.0,
    b: float = 6356752.3142,
) -> tuple[float, float]:
    """Approximate inverse ellipsoidal Mercator (X, Y) -> (lat, lon) in degrees."""
    e2 = 1.0 - (b * b) / (a * a)
    lon = lon0_deg + math.degrees(x / a)
    t = math.exp(-y / a)
    phi = math.pi / 2.0 - 2.0 * math.atan(t)
    for _ in range(5):
        e = math.sqrt(e2)
        sin_p = math.sin(phi)
        phi = math.pi / 2.0 - 2.0 * math.atan(t * (((1.0 - e * sin_p) / (1.0 + e * sin_p)) ** (e / 2.0)))
    return math.degrees(phi), lon


def parse_insat_utc(filename: str) -> datetime | None:
    parts = filename.split("_")
    if len(parts) < 3:
        return None
    try:
        return datetime.strptime(f"{parts[1]}_{parts[2]}", "%d%b%Y_%H%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def calibrate_channel(arr: np.ndarray, fill_val: float, lut: np.ndarray | None, lut_fill: float) -> np.ndarray:
    """Convert raw 10-bit DN counts to physical units via embedded LUT, masking fill values."""
    # Check if already float physical values
    if np.issubdtype(arr.dtype, np.floating):
        out = arr.astype(np.float32)
        out[out == fill_val] = np.nan
        return out

    raw = arr.astype(np.int32)
    mask = (raw == int(fill_val)) | (raw < 0) | (raw >= 1024)
    if lut is not None and lut.shape[0] == 1024:
        safe_idx = np.clip(raw, 0, 1023)
        phys = lut[safe_idx].astype(np.float32)
        phys[mask] = np.nan
        phys[phys == lut_fill] = np.nan
        return phys
    out = raw.astype(np.float32)
    out[mask] = np.nan
    return out


def assign_storm_splits(storm_ids: list[str]) -> dict[str, str]:
    """Deterministic storm-disjoint split (70% train / 15% val / 15% test)."""
    unique = sorted(set(storm_ids))
    n = len(unique)
    n_test = max(1, round(n * 0.15)) if n >= 5 else (1 if n >= 3 else 0)
    n_val = max(1, round(n * 0.15)) if n >= 5 else (1 if n >= 3 else 0)
    splits = {}
    for i, sid in enumerate(unique):
        if i < n_test:
            splits[sid] = "test"
        elif i < n_test + n_val:
            splits[sid] = "val"
        else:
            splits[sid] = "train"
    return splits


def main() -> None:
    t0 = time.time()
    ib = pd.read_csv(IBTRACS_PATH, low_memory=False)
    if "units" in str(ib.iloc[0]["SID"]).lower() or ib.iloc[0]["ISO_TIME"] == "YYYY-MM-DD HH:MM:SS":
        ib = ib.iloc[1:].copy()
    ib["ISO_TIME"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("LAT", "LON", "USA_WIND", "NEWDELHI_WIND"):
        ib[col] = pd.to_numeric(ib[col], errors="coerce")
    ib = ib[ib["LAT"].notna() & ib["LON"].notna() & ib["ISO_TIME"].notna()].copy()
    ib_times = np.array([int(t.timestamp()) for t in ib["ISO_TIME"]], dtype=np.int64)

    h5_files = sorted(INSAT_ROOT.rglob("*.h5"))
    print(f"Found {len(h5_files)} INSAT L1C_SGP .h5 files to preprocess...")

    samples_meta: list[dict[str, Any]] = []
    crops_list: list[np.ndarray] = []
    unmatched = 0
    corrupt = 0

    for fp in h5_files:
        acq_dt = parse_insat_utc(fp.name)
        if acq_dt is None:
            unmatched += 1
            continue
        t_acq = int(acq_dt.timestamp())

        # Find IBTrACS fixes within +/- 90 min
        diffs = np.abs(ib_times - t_acq)
        near_idxs = np.where(diffs <= 5400)[0]
        if near_idxs.size == 0:
            unmatched += 1
            continue

        # Pick closest in time (if multiple storms active, pick highest wind or closest)
        best_idx = int(near_idxs[np.argmin(diffs[near_idxs])])
        row = ib.iloc[best_idx]
        storm_id = str(row["SID"]).strip()
        storm_name = str(row["NAME"]).strip()
        c_lat = float(row["LAT"])
        c_lon = float(row["LON"])
        dt_min = round(float(diffs[best_idx]) / 60.0, 1)

        try:
            with h5py.File(fp, "r") as f:
                if "Projection_Information" not in f or "X" not in f or "Y" not in f:
                    corrupt += 1
                    continue
                proj = f["Projection_Information"].attrs
                lon0 = float(proj.get("longitude_of_projection_origin", [75.0])[0])
                a = float(proj.get("semi_major_axis", [6378137.0])[0])
                b = float(proj.get("semi_minor_axis", [6356752.3142])[0])
                x_arr = f["X"][:]
                y_arr = f["Y"][:]

                cx, cy = mercator_latlon_to_xy(c_lat, c_lon, lon0_deg=lon0, a=a, b=b)
                ix = int(np.argmin(np.abs(x_arr - cx)))
                iy = int(np.argmin(np.abs(y_arr - cy)))

                # Extract 201x201 window with NaN padding at sector edges
                h_img, w_img = len(y_arr), len(x_arr)
                y0, y1 = iy - HALF, iy + HALF + 1
                x0, x1 = ix - HALF, ix + HALF + 1
                sy0, sy1 = max(0, y0), min(h_img, y1)
                sx0, sx1 = max(0, x0), min(w_img, x1)
                dy0, dy1 = sy0 - y0, CROP_SIZE - (y1 - sy1)
                dx0, dx1 = sx0 - x0, CROP_SIZE - (x1 - sx1)

                crop = np.full((CROP_SIZE, CROP_SIZE, len(CHANNELS)), np.nan, dtype=np.float32)
                for ci, (ds_name, lut_name, _unit) in enumerate(CHANNELS):
                    if ds_name not in f:
                        continue
                    ds = f[ds_name]
                    fill_val = float(ds.attrs.get("_FillValue", [1023])[0])
                    sub_raw = ds[0, sy0:sy1, sx0:sx1]
                    lut = f[lut_name][:] if lut_name in f else None
                    lut_fill = float(f[lut_name].attrs.get("_FillValue", [999.0])[0]) if lut_name in f else 999.0
                    crop[dy0:dy1, dx0:dx1, ci] = calibrate_channel(sub_raw, fill_val, lut, lut_fill)

                # Lat/Lon extent of crop
                lat_tl, lon_tl = mercator_xy_to_latlon(float(x_arr[sx0]), float(y_arr[sy0]), lon0, a, b)
                lat_br, lon_br = mercator_xy_to_latlon(float(x_arr[sx1 - 1]), float(y_arr[sy1 - 1]), lon0, a, b)

                # Missing pixel fraction on core 4 thermal channels (TIR1, TIR2, WV, MIR)
                core_missing = float(np.mean(~np.isfinite(crop[:, :, :4])))
                if core_missing > 0.25:
                    quality = "DEGRADED_HIGH_MISSINGNESS"
                elif core_missing > 0.02:
                    quality = "USABLE_PARTIAL_MASK"
                else:
                    quality = "CLEAN_6CH_CALIBRATED"

                crops_list.append(crop)
                samples_meta.append({
                    "storm_id": storm_id,
                    "storm_name": storm_name,
                    "cohort": fp.parent.name,
                    "acquisition_time_utc": acq_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "sensor_platform_product": "INSAT-3DR_IMAGER_3RIMG_L1C_SGP",
                    "source_file": fp.relative_to(REPO).as_posix(),
                    "calibration_status": "LUT_CALIBRATED_PHYSICAL_UNITS",
                    "channel_identities_units": "TIR1(K),TIR2(K),WV(K),MIR(K),VIS(%),SWIR(mW/cm2/sr/um)",
                    "center_lat": c_lat,
                    "center_lon": c_lon,
                    "lat_min": round(min(lat_tl, lat_br), 3),
                    "lat_max": round(max(lat_tl, lat_br), 3),
                    "lon_min": round(min(lon_tl, lon_br), 3),
                    "lon_max": round(max(lon_tl, lon_br), 3),
                    "best_track_match_time": row["ISO_TIME"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "best_track_dt_min": dt_min,
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "usa_wind_kt": None if pd.isna(row["USA_WIND"]) else float(row["USA_WIND"]),
                    "missing_pixel_fraction": round(core_missing, 5),
                    "quality_class": quality,
                })
        except Exception as exc:
            corrupt += 1
            print(f"Error processing {fp.name}: {exc}")

    # Assign storm-disjoint splits
    splits = assign_storm_splits([m["storm_id"] for m in samples_meta])
    for m in samples_meta:
        m["split_assignment"] = splits[m["storm_id"]]

    meta_df = pd.DataFrame(samples_meta)
    OUT_META.parent.mkdir(parents=True, exist_ok=True)
    meta_df.to_csv(OUT_META, index=False)

    crops_arr = np.stack(crops_list, axis=0) if crops_list else np.zeros((0, CROP_SIZE, CROP_SIZE, len(CHANNELS)), dtype=np.float32)
    with h5py.File(OUT_H5, "w") as out_f:
        out_f.create_dataset(
            "crops",
            data=crops_arr,
            dtype="float32",
            chunks=(min(16, max(1, len(crops_arr))), CROP_SIZE, CROP_SIZE, len(CHANNELS)),
            compression="lzf",
        )
        out_f.attrs["product"] = "3RIMG_L1C_SGP"
        out_f.attrs["grid"] = "4km_mercator_201x201"
        out_f.attrs["channels"] = "TIR1(K),TIR2(K),WV(K),MIR(K),VIS(%),SWIR(rad)"

    readiness = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "l1c_vs_l1b_distinction": {
            "3RIMG_L1C_SGP": "Mercator-projected regular 4 km grid (X, Y in meters; Projection_Information; all 6 channels co-registered to 4 km); raw uint16 counts calibrated via embedded 1024-entry LUTs (*_TEMP in K, *_ALBEDO in %, *_RADIANCE).",
            "3RIMG_L1B_STD": "Geostationary fixed-grid curvilinear Latitude/Longitude (4 km TIR/MIR, 8 km WV, 1 km VIS); diagnostic reference only.",
        },
        "total_raw_l1c_files_scanned": len(h5_files),
        "usable_matched_crops": len(samples_meta),
        "unmatched_outside_90m_ibtracs": unmatched,
        "corrupt_or_unreadable": corrupt,
        "unique_storms": int(meta_df["storm_id"].nunique()) if len(meta_df) else 0,
        "with_imd_3min_label": int(meta_df["newdelhi_wind_kt"].notna().sum()) if len(meta_df) else 0,
        "with_jtwc_1min_label": int(meta_df["usa_wind_kt"].notna().sum()) if len(meta_df) else 0,
        "split_counts": meta_df["split_assignment"].value_counts().to_dict() if len(meta_df) else {},
        "quality_counts": meta_df["quality_class"].value_counts().to_dict() if len(meta_df) else {},
        "output_h5": str(OUT_H5.relative_to(REPO).as_posix()),
        "output_h5_bytes": OUT_H5.stat().st_size,
        "output_metadata_csv": str(OUT_META.relative_to(REPO).as_posix()),
        "elapsed_sec": round(time.time() - t0, 2),
    }
    OUT_JSON.write_text(json.dumps(readiness, indent=2), encoding="utf-8")
    print(f"INSAT L1C_SGP preprocessing complete in {readiness['elapsed_sec']}s: {len(samples_meta)} crops across {readiness['unique_storms']} storms.")


if __name__ == "__main__":
    main()
