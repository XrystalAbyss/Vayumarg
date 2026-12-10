# -*- coding: utf-8 -*-
"""P1.5C - scientific qualification of the 60-granule INSAT-3DR L1C archive.

Writes machine-readable ledgers under reports/v3/:
  p15c_granule_quality_ledger.json   per-granule QA status
  p15c_calibration_results.json      count->BT calibration evidence
  p15c_crop_provenance.json          storm-centre crop geometry
  p15c_besttrack_labels.json         IMD primary + IBTrACS secondary matches
  p15c_channel_completeness.json     per-channel masks / missing rates
  p15c_dataset_summary.json          acceptance summary

QA is assessed on the *storm-centred crop*, not the full array: the L1C SGP
product is a SECTOR image, so a large part of the array is legitimately fill.
"""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.insat_l1c import (  # noqa: E402
    CHANNELS,
    FOUR_CHANNELS,
    brightness_temperature_k,
    crop_window,
    match_best_track,
    open_granule,
    read_counts,
)

DEST = REPO / "data/raw/satellite/insat/p15b"
MANIFEST = REPO / "data/manifests/p15b_download_manifest.json"
IMD = REPO / "reports/v3/p15c_imd_best_track.json"
IBTRACS_CSV = (Path(__file__).resolve().parent.parent / "data" / "raw" / "ibtracs_ni_v04r01.csv")
OUT = REPO / "reports/v3"

CROP_EXTENT_KM = 1000.0
STRIDE = 4
MIN_CROP_VALID_FRACTION = 0.9


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, datetime):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise TypeError(f"not serialisable: {type(o)}")


def planck_bt(rad_mw, lam_um):
    lam = lam_um * 1e-6
    a = 2 * 6.62607015e-34 * 2.99792458e8 ** 2 / lam ** 5 * 1e-6 * 0.1
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1.4387770e-2 / lam) / np.log1p(a / rad_mw)


def load_ibtracs() -> dict:
    if not IBTRACS_CSV.is_file():
        return {}
    df = pd.read_csv(IBTRACS_CSV, skiprows=[1], low_memory=False)
    df.columns = [str(c).strip() for c in df.columns]
    out: dict[str, list] = {}
    for storm, canonical in (
        ("OCKHI", "OCKHI"),
        ("TITLI", "TITLI"),
        ("KYAAR:KYARR", "KYARR"),
        ("KYAAR", "KYARR"),
        ("KYARR", "KYARR"),
    ):
        sub = df[df["NAME"].astype(str).str.strip().str.upper() == storm]

        def num(v):
            try:
                if pd.isna(v):
                    return None
                f = float(v)
                return None if np.isnan(f) else f
            except (TypeError, ValueError):
                return None

        recs = []
        for _, r in sub.iterrows():
            try:
                t = datetime.strptime(str(r["ISO_TIME"]), "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
            except ValueError:
                continue
            recs.append(
                {
                    "valid_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "lat": num(r["LAT"]),
                    "lon": num(r["LON"]),
                    "wind_kt_newdelhi_3min": num(r.get("NEWDELHI_WIND")),
                    "wind_kt_usa_1min": num(r.get("USA_WIND")),
                    "wind_kt_wmo": num(r.get("WMO_WIND")),
                    "wmo_agency": None if pd.isna(r.get("WMO_AGENCY")) else str(r["WMO_AGENCY"]),
                }
            )
        if recs:
            out.setdefault(canonical, recs)
    return out


def ibtracs_nearest(records: list[dict], acquisition_utc: datetime) -> dict:
    if not records:
        return {"status": "NO_IBTRACS_RECORD"}
    best, best_dt = None, None
    for r in records:
        try:
            t = datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        except (KeyError, ValueError):
            continue
        dt = abs((t - acquisition_utc).total_seconds())
        if best_dt is None or dt < best_dt:
            best_dt, best = dt, r
    if best is None:
        return {"status": "NO_IBTRACS_RECORD"}
    return {
        "valid_utc": best["valid_utc"],
        "lat": best.get("lat"),
        "lon": best.get("lon"),
        "dt_seconds": best_dt,
        "wind_kt_newdelhi_3min": best.get("wind_kt_newdelhi_3min"),
        "wind_kt_usa_1min": best.get("wind_kt_usa_1min"),
        "wind_kt_wmo": best.get("wind_kt_wmo"),
        "wmo_agency": best.get("wmo_agency"),
        "source": "NOAA IBTrACS NI v04r01 (secondary evidence)",
    }


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = manifest["first_validation_batch"]["records"]
    imd = json.loads(IMD.read_text(encoding="utf-8"))
    ibtracs = load_ibtracs()
    print("IBTrACS storms available:", sorted(ibtracs))

    quality, calib, crops, labels, completeness = [], [], [], [], []

    for i, rec in enumerate(records, start=1):
        name = rec["identifier"]
        g = open_granule(DEST / name)
        lat, lon = g.latlon()
        bt_match = match_best_track(
            imd[rec["storm_name"]]["records"],
            rec["storm_name"],
            g.acquisition_start_utc,
            imd[rec["storm_name"]]["source"],
            imd[rec["storm_name"]]["wind_averaging"],
        )
        spacing = float(np.mean(g.pixel_spacing_km()))
        cw = crop_window(lat, lon, bt_match.lat, bt_match.lon, CROP_EXTENT_KM, spacing)
        r0, r1 = cw["row_slice"]
        c0, c1 = cw["col_slice"]

        ch_rows = {}
        with h5py.File(DEST / name, "r") as h5:
            for ch, cfg in CHANNELS.items():
                counts = read_counts(h5, ch)
                full_fill = float(np.mean(counts == cfg["fill_value"]))
                sub = counts[r0:r1, c0:c1]
                valid = sub != cfg["fill_value"]
                valid_frac = float(np.mean(valid))
                clamped_frac = 0.0
                bt_stats = {"min": None, "max": None, "mean": None, "p01": None, "p99": None}
                if "lut_temp" in cfg:
                    lut = np.asarray(h5[cfg["lut_temp"]][()], dtype=np.float64)
                    clamped_min = int(np.where(lut == float(np.min(lut)))[0][0])
                    clamped_frac = float(np.mean((sub >= clamped_min)[valid])) if valid.any() else 0.0
                    bt = lut[np.clip(sub, 0, len(lut) - 1)]
                    v = bt[valid]
                    if v.size:
                        bt_stats = {
                            "min": round(float(v.min()), 2),
                            "max": round(float(v.max()), 2),
                            "mean": round(float(v.mean()), 2),
                            "p01": round(float(np.percentile(v, 1)), 2),
                            "p99": round(float(np.percentile(v, 99)), 2),
                        }
                ch_rows[ch] = {
                    "dataset": cfg["dataset"],
                    "wavelength_um": cfg["wavelength_um"],
                    "fill_value": cfg["fill_value"],
                    "product_res_km": cfg["product_res_km"],
                    "native_res_km": cfg.get("native_res_km"),
                    "full_array_fill_ratio": round(full_fill, 6),
                    "crop_valid_fraction": round(valid_frac, 6),
                    "crop_clamped_fraction": round(clamped_frac, 6),
                    "bt_k": bt_stats,
                }

            lut_rad = np.asarray(h5["IMG_TIR1_RADIANCE"][()], dtype=np.float64)
            lut_tmp = np.asarray(h5["IMG_TIR1_TEMP"][()], dtype=np.float64)
            with np.errstate(divide="ignore", invalid="ignore"):
                t_from_rad = planck_bt(lut_rad, CHANNELS["TIR1"]["wavelength_um"])
            ok = np.isfinite(t_from_rad) & np.isfinite(lut_tmp) & (lut_rad > 0)
            calib_err = float(np.median(np.abs(t_from_rad[ok] - lut_tmp[ok]))) if ok.any() else None

        four_ok = all(ch_rows[c]["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION for c in FOUR_CHANNELS)
        reasons = []
        if not four_ok:
            reasons.append("PARTIAL_CHANNEL")
        if calib_err is None or calib_err > 1.0:
            reasons.append("INVALID_CALIBRATION")
        if cw["valid_pixel_fraction"] < 0.8:
            reasons.append("INSUFFICIENT_CROP_COVERAGE")
        if not (np.isfinite(cw["actual_center_lat"]) and np.isfinite(cw["actual_center_lon"])):
            reasons.append("INVALID_GEOLOCATION")

        if not reasons:
            status = (
                "VALID_FOUR_CHANNEL_LABELED"
                if bt_match.directly_observed and bt_match.wind_kt is not None
                else "VALID_FOUR_CHANNEL_UNLABELED"
            )
        else:
            status = reasons[0] if len(reasons) == 1 else "REQUIRES_REVIEW"

        quality.append(
            {
                "identifier": name,
                "gId": rec["gId"],
                "storm": rec["storm_name"],
                "acquisition_utc": g.acquisition_start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "status": status,
                "reasons": reasons,
                "four_channel_ok": four_ok,
                "crop_valid_fraction": round(
                    min(ch_rows[c]["crop_valid_fraction"] for c in FOUR_CHANNELS), 4
                ),
                "label_status": "direct" if bt_match.directly_observed else bt_match.method,
            }
        )
        calib.append(
            {
                "identifier": name,
                "gId": rec["gId"],
                "tir1_lut_planck_median_err_k": calib_err,
                "calibration_convention": "direct DN indexing of IMG_*_TEMP LUT",
                "online_radiance_attrs_convention": "inverted (1023 - DN); provenance only",
            }
        )
        crops.append({"identifier": name, "gId": rec["gId"], **cw})
        labels.append(
            {
                "identifier": name,
                "gId": rec["gId"],
                "storm": rec["storm_name"],
                "satellite_acquisition_utc": g.acquisition_start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "imd": {
                    "valid_utc": bt_match.valid_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "lat": bt_match.lat,
                    "lon": bt_match.lon,
                    "wind_kt": bt_match.wind_kt,
                    "wind_averaging": bt_match.wind_averaging,
                    "pressure_hpa": bt_match.pressure_hpa,
                    "grade": bt_match.grade,
                    "dt_seconds": bt_match.dt_seconds,
                    "method": bt_match.method,
                    "directly_observed": bt_match.directly_observed,
                    "source": bt_match.source,
                },
                "ibtracs_secondary": ibtracs_nearest(
                    ibtracs.get(rec["storm_name"], []), g.acquisition_start_utc
                ),
            }
        )
        completeness.append({"identifier": name, "gId": rec["gId"], "channels": ch_rows})
        print(
            f"[{i:02d}/60] {name} -> {status} | crop_valid "
            f"{min(ch_rows[c]['crop_valid_fraction'] for c in FOUR_CHANNELS):.3f} "
            f"| sector_valid {1 - ch_rows['TIR1']['full_array_fill_ratio']:.3f} "
            f"| label {bt_match.method} {bt_match.wind_kt}kt"
        )

    summary = {
        "granules": len(records),
        "status_counts": {},
        "four_channel_valid": sum(1 for q in quality if q["four_channel_ok"]),
        "valid_crops": sum(1 for q in quality if q["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION),
        "direct_labels": sum(1 for q in quality if q["label_status"] == "direct"),
        "interpolated_labels": sum(1 for q in quality if q["label_status"] == "linear_interpolation"),
        "independent_cyclones": len({r["storm_name"] for r in records}),
        "unique_acquisition_times": len({r["acquisition_utc"] for r in records}),
    }
    for q in quality:
        summary["status_counts"][q["status"]] = summary["status_counts"].get(q["status"], 0) + 1

    payloads = {
        "p15c_granule_quality_ledger.json": quality,
        "p15c_calibration_results.json": calib,
        "p15c_crop_provenance.json": crops,
        "p15c_besttrack_labels.json": labels,
        "p15c_channel_completeness.json": completeness,
        "p15c_dataset_summary.json": summary,
    }
    for fname, payload in payloads.items():
        (OUT / fname).write_text(
            json.dumps(payload, indent=2, default=_json_default), encoding="utf-8"
        )
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
