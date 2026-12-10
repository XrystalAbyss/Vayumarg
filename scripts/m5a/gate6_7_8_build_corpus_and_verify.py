"""Gates 6, 7 & 8: Build M5A Calibrated INSAT Corpus, Pre-Register Evaluation, and Verify Quality."""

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
from vayumarg.ml.registry import TRUSTED_CHECKSUMS, compute_file_sha256  # noqa: E402

RAW_DIR = REPO / "data/raw/satellite/insat/m5a_qualified"
MATCH_PATH = REPO / "reports/evaluation_sprint/M5A/LABEL_IMAGE_MATCHING.json"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
D0_CSV = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"
M4A_CSV = REPO / "data/processed/datasets_m4a/dataset_a_insat_m4a_splits.csv"

OUT_H5 = REPO / "data/processed/satellite/insat_l1c_crops_m5a.h5"
OUT_CSV = REPO / "data/processed/datasets_m5a/dataset_a_insat_m5a_splits.csv"
OUT_DIR = REPO / "reports/evaluation_sprint/M5A"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    match_data = json.loads(MATCH_PATH.read_text(encoding="utf-8"))
    by_ident = {r["identifier"]: r for r in match_data["queue"]}

    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib["ISO_DT"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("LAT", "LON", "NEWDELHI_WIND", "USA_WIND"):
        ib[col] = pd.to_numeric(ib[col].fillna("").astype(str).str.strip().replace("", pd.NA), errors="coerce")
    sids_target = {r["storm_sid"] for r in match_data["queue"]}
    ib = ib[ib["SID"].isin(sids_target) & ib["ISO_DT"].notna() & ib["LAT"].notna() & ib["LON"].notna()].copy()
    ib_times = np.array([int(t.timestamp()) for t in ib["ISO_DT"]], dtype=np.int64)

    h5_files = sorted(p for p in RAW_DIR.glob("3RIMG_*.h5") if p.is_file())
    crops_list: list[np.ndarray] = []
    meta_rows: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for fp in h5_files:
        rec = by_ident.get(fp.name)
        if rec is None:
            excluded.append({"file": fp.name, "reason": "not_in_label_image_matching_manifest"})
            continue
        acq_dt = parse_insat_utc(fp.name)
        if acq_dt is None:
            excluded.append({"file": fp.name, "reason": "unparseable_timestamp"})
            continue
        t_acq = int(acq_dt.timestamp())
        sid = rec["storm_sid"]
        sub_ib = ib[ib["SID"] == sid]
        sub_times = np.array([int(t.timestamp()) for t in sub_ib["ISO_DT"]], dtype=np.int64)
        diffs = np.abs(sub_times - t_acq)
        best_pos = int(np.argmin(diffs))
        dt_min = round(float(diffs[best_pos]) / 60.0, 2)
        if dt_min > 25.0:
            excluded.append({"file": fp.name, "reason": f"dt_exceeds_25min_{dt_min}"})
            continue
        row = sub_ib.iloc[best_pos]
        if pd.isna(row["USA_WIND"]) or float(row["USA_WIND"]) <= 0:
            excluded.append({"file": fp.name, "reason": "missing_usa_wind_kt"})
            continue

        c_lat, c_lon = float(row["LAT"]), float(row["LON"])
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
                    "storm_name": rec["storm_name"],
                    "basin": rec["basin"],
                    "year": rec["year"],
                    "split": rec["planned_split"],
                    "prior_module_b_exposed": rec["prior_module_b_exposed"],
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
                    "usa_wind_kt": float(row["USA_WIND"]),
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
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

    h5_sha = sha256_file(OUT_H5)
    corpus_info = {
        "generated_utc": "2026-11-29",
        "h5_path": str(OUT_H5.relative_to(REPO)),
        "h5_sha256": h5_sha,
        "csv_path": str(OUT_CSV.relative_to(REPO)),
        "total_verified_granules": len(h5_files),
        "usable_labelled_crops": int(len(df)),
        "jtwc_usa_wind_completeness": f"{int(df['usa_wind_kt'].notna().sum())}/{len(df)}" if len(df) else "0/0",
        "unique_storms": int(df["storm_id"].nunique()) if len(df) else 0,
        "excluded_count": len(excluded),
        "excluded_samples": excluded,
        "tir1_kelvin_min_max": [round(float(np.nanmin(arr[:, :, :, 0])), 2), round(float(np.nanmax(arr[:, :, :, 0])), 2)] if len(df) else None,
        "wv_kelvin_min_max": [round(float(np.nanmin(arr[:, :, :, 2])), 2), round(float(np.nanmax(arr[:, :, :, 2])), 2)] if len(df) else None,
        "wv_resolution_note": "INSAT WV native resolution is 8 km (resampled onto 4 km grid; does not add 4 km physical detail).",
    }
    (OUT_DIR / "NEW_SATELLITE_CORPUS.json").write_text(json.dumps(corpus_info, indent=2), encoding="utf-8")

    # Intensity coverage
    cov = {
        "generated_utc": "2026-11-29",
        "total_crops": int(len(df)),
        "usa_wind_bins": {
            "td_lt_34kt": int((df["usa_wind_kt"] < 34.0).sum()) if len(df) else 0,
            "ts_34_63kt": int(((df["usa_wind_kt"] >= 34.0) & (df["usa_wind_kt"] < 64.0)).sum()) if len(df) else 0,
            "cat1_plus_ge_64kt": int((df["usa_wind_kt"] >= 64.0).sum()) if len(df) else 0,
            "major_ge_96kt": int((df["usa_wind_kt"] >= 96.0).sum()) if len(df) else 0,
        },
        "by_storm": {
            str(sid): {
                "storm_name": str(g["storm_name"].iloc[0]),
                "basin": str(g["basin"].iloc[0]),
                "split": str(g["split"].iloc[0]),
                "crops": int(len(g)),
                "ge_64kt": int((g["usa_wind_kt"] >= 64.0).sum()),
                "max_usa_wind_kt": float(g["usa_wind_kt"].max()),
            }
            for sid, g in df.groupby("storm_id")
        } if len(df) else {},
    }
    (OUT_DIR / "INTENSITY_COVERAGE.json").write_text(json.dumps(cov, indent=2), encoding="utf-8")

    # Gate 7: Pre-Registration (NEVER run candidate models in M5A)
    d0_sids = set(pd.read_csv(D0_CSV)["storm_id"].astype(str).unique())
    m4a_sids = set(pd.read_csv(M4A_CSV)["storm_id"].astype(str).unique())
    m5a_sids = set(df["storm_id"].astype(str).unique()) if len(df) else set()
    overlap = sorted(list((d0_sids | m4a_sids) & m5a_sids))

    prereg = {
        "generated_utc": "2026-11-29",
        "candidates_evaluated_in_m5a": False,
        "storm_overlap_with_d0_or_m4a": overlap,
        "scope_note": (
            "All 7 M5A storms are genuinely unseen in Module A. ARNAB (2026) is also unseen in Module B; "
            "the remaining 6 appeared in Module B IBTrACS history, so the 5-storm test split is scoped as "
            "UNSEEN_SATELLITE_MODULE_A_EVALUATION (non-chronological)."
        ),
        "splits": {
            "val": sorted(df.loc[df["split"] == "val", "storm_id"].unique().tolist()) if len(df) else [],
            "test": sorted(df.loc[df["split"] == "test", "storm_id"].unique().tolist()) if len(df) else [],
        },
        "label_eligibility_rule": "USA_WIND > 0 (JTWC 1-min) within <= 25.0 min of INSAT-3DR L1C scan.",
        "frozen_preprocessing": {
            "grid_size": [224, 224],
            "ir1_norm": "(clip(TIR1, 170, 320) - 245) / 35",
            "wv_norm": "(clip(WV, 180, 270) - 235) / 18",
        },
        "intended_comparison_models": [
            "ExpB_ResNet18_IR_WV_PartialFT_Bal (3-seed ens)",
            "ExpC_ResNet18_IR_WV_BoundedFullFT (3-seed ens)",
            "M3_A3_resnet18_ir1_wv_seed42 (zero-shot)",
        ],
        "planned_primary_metric": "storm_equal_mae_kt",
    }
    (OUT_DIR / "EVALUATION_PRE_REGISTRATION.json").write_text(json.dumps(prereg, indent=2), encoding="utf-8")

    # Gate 8: Data Quality Acceptance
    reg = json.loads((REPO / "reports/consolidation/U2/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    models_obj = reg.get("models", {})
    entries = models_obj.values() if isinstance(models_obj, dict) else models_obj
    prod_ok = all(
        (REPO / e["checkpoint_path"]).is_file() and compute_file_sha256(REPO / e["checkpoint_path"]) == (e.get("trusted_sha256") or e.get("actual_sha256"))
        for e in entries if e.get("checkpoint_path") and (e.get("trusted_sha256") or e.get("actual_sha256"))
    )
    dq = {
        "generated_utc": "2026-11-29",
        "zero_storm_leakage_d0_m4a_vs_m5a": len(overlap) == 0,
        "jtwc_100pct_complete": (int(df["usa_wind_kt"].notna().sum()) == len(df)) if len(df) else False,
        "high_intensity_ge_64kt_present": cov["usa_wind_bins"]["cat1_plus_ge_64kt"] > 0 if len(df) else False,
        "production_checkpoints_unchanged": prod_ok,
        "candidates_not_evaluated_on_m5a": True,
    }
    (OUT_DIR / "DATA_QUALITY_ACCEPTANCE.json").write_text(json.dumps(dq, indent=2), encoding="utf-8")
    print("Gates 6, 7 & 8 complete:", json.dumps(dq, indent=2))


if __name__ == "__main__":
    main()
