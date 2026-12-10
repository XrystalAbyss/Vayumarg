"""Gate 6: Build Usable 201x201 Calibrated INSAT Crops for Newly Acquired M4A Storms.

Preserves:
- L1C Mercator projection & LUT physical calibration
- Separate NEWDELHI_WIND (3-min) and USA_WIND (1-min) labels
- Pre-registered storm-disjoint splits from PRE_REGISTERED_SPLITS.json
- Scan start/end, MIR day/night quality, IFLAG/TRACK_TYPE, valid pixel fraction
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scripts.d0.insat_preprocess_crops import (  # noqa: E402
    CHANNELS,
    CROP_SIZE,
    HALF,
    calibrate_channel,
    mercator_latlon_to_xy,
    mercator_xy_to_latlon,
    parse_insat_utc,
)

RAW_DIR = REPO / "data/raw/satellite/insat/m4a_new_storms"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
PREREG_PATH = REPO / "reports/evaluation_sprint/M4A/PRE_REGISTERED_SPLITS.json"
OUT_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m4a_v2.h5"
OUT_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"
OUT_JSON = REPO / "reports/evaluation_sprint/M4A/NEW_CORPUS_READINESS.json"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    sid_to_split = {sid: sp for sp, sids in prereg["splits"].items() for sid in sids}

    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib["ISO_DT"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("LAT", "LON", "NEWDELHI_WIND", "USA_WIND"):
        ib[col] = pd.to_numeric(ib[col], errors="coerce")
    ib = ib[ib["SID"].isin(sid_to_split) & ib["ISO_DT"].notna() & ib["LAT"].notna() & ib["LON"].notna()].copy()
    ib_times = np.array([int(t.timestamp()) for t in ib["ISO_DT"]], dtype=np.int64)

    h5_files = sorted(p for p in RAW_DIR.glob("3RIMG_*.h5") if p.is_file())
    crops_list: list[np.ndarray] = []
    meta_rows: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for fp in h5_files:
        acq_dt = parse_insat_utc(fp.name)
        if acq_dt is None:
            excluded.append({"file": fp.name, "reason": "unparseable_timestamp"})
            continue
        t_acq = int(acq_dt.timestamp())
        diffs = np.abs(ib_times - t_acq)
        near = np.where(diffs <= 1500)[0]  # <= 25 min
        if near.size == 0:
            excluded.append({"file": fp.name, "reason": "no_ibtracs_fix_within_25min"})
            continue

        best_idx = int(near[np.argmin(diffs[near])])
        row = ib.iloc[best_idx]
        sid = str(row["SID"]).strip()
        sp = sid_to_split[sid]
        c_lat, c_lon = float(row["LAT"]), float(row["LON"])
        dt_min = round(float(diffs[best_idx]) / 60.0, 2)

        try:
            with h5py.File(fp, "r") as f:
                if "Projection_Information" not in f or "X" not in f or "Y" not in f:
                    excluded.append({"file": fp.name, "reason": "missing_projection_or_axes"})
                    continue
                proj = f["Projection_Information"].attrs
                lon0 = float(proj.get("longitude_of_projection_origin", [75.0])[0])
                a = float(proj.get("semi_major_axis", [6378137.0])[0])
                b = float(proj.get("semi_minor_axis", [6356752.3142])[0])
                x_arr, y_arr = f["X"][:], f["Y"][:]

                cx, cy = mercator_latlon_to_xy(c_lat, c_lon, lon0_deg=lon0, a=a, b=b)
                ix = int(np.argmin(np.abs(x_arr - cx)))
                iy = int(np.argmin(np.abs(y_arr - cy)))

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

                core_missing = float(np.mean(~np.isfinite(crop[:, :, :4])))
                if core_missing > 0.25:
                    excluded.append({"file": fp.name, "reason": f"high_missingness_{core_missing:.3f}"})
                    continue

                vis_mean = float(np.nanmean(crop[:, :, 4])) if np.isfinite(crop[:, :, 4]).any() else 0.0
                mir_regime = "DAYTIME_SOLAR_CONTAMINATED" if vis_mean > 5.0 else "NIGHTTIME_THERMAL_CLEAN"
                lat_tl, lon_tl = mercator_xy_to_latlon(float(x_arr[sx0]), float(y_arr[sy0]), lon0, a, b)
                lat_br, lon_br = mercator_xy_to_latlon(float(x_arr[sx1 - 1]), float(y_arr[sy1 - 1]), lon0, a, b)

                scan_start = f.attrs.get("Acquisition_Start_Time", b"").decode(errors="ignore") if isinstance(f.attrs.get("Acquisition_Start_Time"), bytes) else str(f.attrs.get("Acquisition_Start_Time", ""))
                scan_end = f.attrs.get("Acquisition_End_Time", b"").decode(errors="ignore") if isinstance(f.attrs.get("Acquisition_End_Time"), bytes) else str(f.attrs.get("Acquisition_End_Time", ""))

                h5_idx = len(crops_list)
                crops_list.append(crop)
                meta_rows.append({
                    "h5_index": h5_idx,
                    "storm_id": sid,
                    "storm_name": str(row["NAME"]).strip(),
                    "split": sp,
                    "acquisition_time_utc": acq_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "scan_start_time_utc": scan_start,
                    "scan_end_time_utc": scan_end,
                    "source_file": fp.relative_to(REPO).as_posix(),
                    "center_lat": c_lat,
                    "center_lon": c_lon,
                    "lat_min": round(min(lat_tl, lat_br), 3),
                    "lat_max": round(max(lat_tl, lat_br), 3),
                    "lon_min": round(min(lon_tl, lon_br), 3),
                    "lon_max": round(max(lon_tl, lon_br), 3),
                    "best_track_match_time": row["ISO_DT"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "best_track_dt_min": dt_min,
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "usa_wind_kt": None if pd.isna(row["USA_WIND"]) else float(row["USA_WIND"]),
                    "track_type": str(row.get("TRACK_TYPE", "main")).strip(),
                    "iflag": str(row.get("IFLAG", "")).strip(),
                    "missing_pixel_fraction": round(core_missing, 5),
                    "mir_quality_regime": mir_regime,
                    "tir1_resolution_km": 4.0,
                    "wv_native_resolution_km": 8.0,
                })
        except Exception as exc:
            excluded.append({"file": fp.name, "reason": f"exception:{exc}"})

    OUT_H5.parent.mkdir(parents=True, exist_ok=True)
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    arr = np.stack(crops_list, axis=0) if crops_list else np.zeros((0, CROP_SIZE, CROP_SIZE, len(CHANNELS)), dtype=np.float32)
    with h5py.File(OUT_H5, "w") as hf:
        hf.create_dataset("crops", data=arr, compression="gzip", compression_opts=4)

    df = pd.DataFrame(meta_rows)
    df.to_csv(OUT_CSV, index=False)

    # Count causal T=3 sequences (dt <= 18h)
    causal_seqs = 0
    if len(df) > 0:
        df["dt"] = pd.to_datetime(df["acquisition_time_utc"], utc=True)
        for _, g in df.groupby("storm_id"):
            g = g.sort_values("dt")
            ts = g["dt"].tolist()
            for i in range(2, len(ts)):
                if 0 < (ts[i] - ts[i - 2]).total_seconds() / 3600.0 <= 18.0:
                    causal_seqs += 1

    readiness = {
        "generated_utc": "2026-11-29",
        "new_unique_storms": int(df["storm_id"].nunique()) if len(df) else 0,
        "new_verified_granules": len(h5_files),
        "new_labelled_crops": int(len(df)),
        "new_causal_t3_sequences": causal_seqs,
        "protected_holdout_storms": sorted(df.loc[df["split"] == "test", "storm_id"].unique().tolist()) if len(df) else [],
        "splits": {sp: int((df["split"] == sp).sum()) for sp in ("train", "val", "test")} if len(df) else {},
        "intensity_coverage_usa_kt": {
            "td_lt_34": int((df["usa_wind_kt"] < 34).sum()) if len(df) else 0,
            "ts_34_63": int(((df["usa_wind_kt"] >= 34) & (df["usa_wind_kt"] < 64)).sum()) if len(df) else 0,
            "cat1_plus_ge_64": int((df["usa_wind_kt"] >= 64).sum()) if len(df) else 0,
        },
        "excluded_count": len(excluded),
        "excluded_samples": excluded,
        "h5_path": str(OUT_H5.relative_to(REPO)),
        "h5_sha256": sha256_file(OUT_H5),
        "csv_path": str(OUT_CSV.relative_to(REPO)),
    }
    OUT_JSON.write_text(json.dumps(readiness, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in readiness.items() if k != "excluded_samples"}, indent=2))


if __name__ == "__main__":
    main()
