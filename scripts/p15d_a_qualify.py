# -*- coding: utf-8 -*-
"""P1.5D-A Phase 5 - scientific qualification of the 112-granule INSAT-3DR L1C cohort.

Reuses the validated P1.5C pipeline (L1C SGP reader, direct-DN LUT calibration,
spherical-Mercator geolocation, IMD/RSMC best-track matching).  QA is assessed on
the storm-centred crop, not the full sector array.

Writes under reports/v3/:
  p15d_a_granule_quality_ledger.json
  p15d_a_calibration_results.json
  p15d_a_crop_provenance.json
  p15d_a_besttrack_labels.json
  p15d_a_channel_completeness.json
  p15d_a_dataset_summary.json
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import h5py
import numpy as np

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.insat_l1c import (  # noqa: E402
    CHANNELS,
    FOUR_CHANNELS,
    crop_window,
    match_best_track,
    open_granule,
    read_counts,
)

DEST = REPO / "data/raw/satellite/insat/p15d_a"
CANDIDATES = REPO / "reports/v3/p15d_candidate_granule_manifest.json"
SELECTION = REPO / "reports/v3/p15d_storm_selection_ledger.json"
LEDGER = REPO / "reports/v3/p15d_a_acquisition_ledger.json"
OUT = REPO / "reports/v3"

CROP_EXTENT_KM = 1000.0
MIN_CROP_VALID_FRACTION = 0.9


def _json_default(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, datetime):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise TypeError(f"not serialisable: {type(o)}")


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def planck_bt(rad_mw, lam_um):
    lam = lam_um * 1e-6
    a = 2 * 6.62607015e-34 * 2.99792458e8 ** 2 / lam ** 5 * 1e-6 * 0.1
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1.4387770e-2 / lam) / np.log1p(a / rad_mw)


def solar_elevation_deg(lat: float, lon: float, when: datetime) -> float:
    """NOAA solar-position approximation; adequate for day/night and MIR contamination."""
    n = when.timetuple().tm_yday
    dec = math.radians(23.45) * math.sin(math.radians(360.0 / 365.0 * (284 + n)))
    lst = when.hour + when.minute / 60.0 + lon / 15.0
    h = math.radians(15.0 * (lst - 12.0))
    lat_r = math.radians(lat)
    cos_z = math.sin(lat_r) * math.sin(dec) + math.cos(lat_r) * math.cos(dec) * math.cos(h)
    return math.degrees(math.asin(max(-1.0, min(1.0, cos_z))))


def offset_bin(minutes: float) -> str:
    if minutes <= 30:
        return "0-30min"
    if minutes <= 90:
        return "30-90min"
    if minutes <= 180:
        return "90-180min"
    return "over-180min"


def main() -> int:
    candidates = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    acq = json.loads(LEDGER.read_text(encoding="utf-8"))
    acq_by_ident = {r["identifier"]: r for r in acq.get("files", [])}

    records = []
    for storm, v in candidates["storms"].items():
        for r in v["selected"]:
            records.append({"storm": storm, **r})
    print(f"records: {len(records)}")

    quality, calib, crops, labels, completeness = [], [], [], [], []

    for i, rec in enumerate(records, start=1):
        name = rec["identifier"]
        path = DEST / name
        storm = rec["storm"]
        if not path.is_file():
            quality.append({"identifier": name, "gId": rec["gId"], "storm": storm,
                            "status": "MISSING_GRANULE", "reasons": ["not acquired"]})
            print(f"[{i:03d}/{len(records)}] {name} -> MISSING")
            continue

        g = open_granule(path)
        lat, lon = g.latlon()
        imd_rec = selection[storm]
        bt_match = match_best_track(
            imd_rec["track"], storm, g.acquisition_start_utc,
            "IMD/RSMC New Delhi best-track (primary)",
            imd_rec.get("wind_averaging", "3-minute sustained"),
        )
        spacing = float(np.mean(g.pixel_spacing_km()))
        cw = crop_window(lat, lon, bt_match.lat, bt_match.lon, CROP_EXTENT_KM, spacing)
        r0, r1 = cw["row_slice"]
        c0, c1 = cw["col_slice"]

        ch_rows = {}
        with h5py.File(path, "r") as h5:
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
                    "units": "K (brightness temperature)" if "lut_temp" in cfg else "percent albedo",
                }

            lut_rad = np.asarray(h5["IMG_TIR1_RADIANCE"][()], dtype=np.float64)
            lut_tmp = np.asarray(h5["IMG_TIR1_TEMP"][()], dtype=np.float64)
            with np.errstate(divide="ignore", invalid="ignore"):
                t_from_rad = planck_bt(lut_rad, CHANNELS["TIR1"]["wavelength_um"])
            ok = np.isfinite(t_from_rad) & np.isfinite(lut_tmp) & (lut_rad > 0)
            calib_err = float(np.median(np.abs(t_from_rad[ok] - lut_tmp[ok]))) if ok.any() else None

        elev = solar_elevation_deg(cw["actual_center_lat"], cw["actual_center_lon"], g.acquisition_start_utc)
        daytime = elev > 0.0
        mir = ch_rows["MIR"]
        mir_contamination = {
            "solar_elevation_deg": round(elev, 2),
            "daytime": bool(daytime),
            "indicator": "daytime MIR is contaminated by reflected solar radiation"
            if daytime else "night-time MIR is thermal-only",
            "night_thermal_reference_bt_k": mir["bt_k"]["mean"] if not daytime else None,
        }

        a0 = ch_rows["TIR1"]["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION
        a1 = a0 and ch_rows["WV"]["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION
        a2 = a1 and ch_rows["TIR2"]["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION
        a3 = a2 and ch_rows["MIR"]["crop_valid_fraction"] >= MIN_CROP_VALID_FRACTION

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

        offset_min = abs(bt_match.dt_seconds) / 60.0
        if not reasons:
            status = (
                "VALID_FOUR_CHANNEL_LABELED"
                if bt_match.directly_observed and bt_match.wind_kt is not None
                else "VALID_FOUR_CHANNEL_UNLABELED"
            )
        else:
            status = reasons[0] if len(reasons) == 1 else "REQUIRES_REVIEW"

        src_sha = acq_by_ident.get(name, {}).get("sha256") or sha256_of(path)
        quality.append({
            "identifier": name,
            "gId": rec["gId"],
            "storm": storm,
            "acquisition_utc": g.acquisition_start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": status,
            "reasons": reasons,
            "source_sha256": src_sha,
            "actual_size_bytes": path.stat().st_size,
            "four_channel_ok": four_ok,
            "crop_valid_fraction": round(min(ch_rows[c]["crop_valid_fraction"] for c in FOUR_CHANNELS), 4),
            "label_status": "direct" if bt_match.directly_observed else bt_match.method,
            "label_offset_minutes": round(offset_min, 1),
            "label_offset_bin": offset_bin(offset_min),
            "a0_available": a0, "a1_available": a1, "a2_available": a2, "a3_available": a3,
            "daytime": bool(daytime),
        })
        calib.append({
            "identifier": name, "gId": rec["gId"],
            "tir1_lut_planck_median_err_k": calib_err,
            "calibration_convention": "direct DN indexing of IMG_*_TEMP LUT",
            "online_radiance_attrs_convention": "inverted (1023 - DN); provenance only",
        })
        crops.append({"identifier": name, "gId": rec["gId"], "storm": storm, **cw})
        labels.append({
            "identifier": name, "gId": rec["gId"], "storm": storm,
            "satellite_acquisition_utc": g.acquisition_start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "imd_primary": {
                "valid_utc": bt_match.valid_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "lat": bt_match.lat, "lon": bt_match.lon,
                "wind_kt_imd_3min": bt_match.wind_kt,
                "wind_averaging": bt_match.wind_averaging,
                "pressure_hpa": bt_match.pressure_hpa, "grade": bt_match.grade,
                "dt_seconds": bt_match.dt_seconds,
                "offset_minutes": round(offset_min, 1),
                "offset_bin": offset_bin(offset_min),
                "position_offset_seconds": bt_match.position_dt_seconds,
                "position_match_method": bt_match.position_method,
                "intensity_offset_seconds": bt_match.intensity_dt_seconds,
                "intensity_match_method": bt_match.intensity_method,
                "imd_record_key": bt_match.imd_record_key,
                "position_method": bt_match.position_method,
                "intensity_method": bt_match.intensity_method,
                "directly_observed": bt_match.directly_observed,
                "source": bt_match.source,
            },
            "jtwc_usa_secondary": {"status": "not_used_as_label", "note": "1-min USA wind kept separate from IMD 3-min"},
        })
        completeness.append({
            "identifier": name, "gId": rec["gId"], "storm": storm,
            "solar_elevation_deg": round(elev, 2), "daytime": bool(daytime),
            "mir_solar_contamination": mir_contamination,
            "channels": ch_rows,
        })
        print(f"[{i:03d}/{len(records)}] {name} -> {status} | crop "
              f"{min(ch_rows[c]['crop_valid_fraction'] for c in FOUR_CHANNELS):.3f} "
              f"| A3={a3} | label {bt_match.method} {bt_match.wind_kt}kt "
              f"| dt {offset_min:.0f}min | {'day' if daytime else 'night'}")

    summary = {
        "granules": len(records),
        "status_counts": {},
        "four_channel_valid": sum(1 for q in quality if q.get("four_channel_ok")),
        "valid_crops": sum(1 for q in quality if q.get("crop_valid_fraction", 0) >= MIN_CROP_VALID_FRACTION),
        "a3_yield": sum(1 for q in quality if q.get("a3_available")),
        "direct_labels": sum(1 for q in quality if q.get("label_status") == "direct"),
        "independent_cyclones": len({r["storm"] for r in records}),
        "daytime": sum(1 for q in quality if q.get("daytime")),
        "nighttime": sum(1 for q in quality if not q.get("daytime")),
        "label_offset_bins": {},
    }
    for q in quality:
        summary["status_counts"][q["status"]] = summary["status_counts"].get(q["status"], 0) + 1
        b = q.get("label_offset_bin")
        if b:
            summary["label_offset_bins"][b] = summary["label_offset_bins"].get(b, 0) + 1

    payloads = {
        "p15d_a_granule_quality_ledger.json": quality,
        "p15d_a_calibration_results.json": calib,
        "p15d_a_crop_provenance.json": crops,
        "p15d_a_besttrack_labels.json": labels,
        "p15d_a_channel_completeness.json": completeness,
        "p15d_a_dataset_summary.json": summary,
    }
    for fname, payload in payloads.items():
        (OUT / fname).write_text(json.dumps(payload, indent=2, default=_json_default), encoding="utf-8")
    print("\n=== SUMMARY ===")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
