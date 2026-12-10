# -*- coding: utf-8 -*-
"""P1.5E-1 Phase 5 - scientific qualification of the acquired high-intensity cohort.

Reuses the validated P1.5C/P1.5D-A pipeline (L1C reader, direct-DN LUT
calibration, spherical-Mercator geolocation, IMD best-track matching) and adds
solar geometry, source-scene identity and per-field provenance.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import h5py
import numpy as np

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402
from vayumarg.satellite.insat_l1c import (  # noqa: E402
    CHANNELS, FOUR_CHANNELS, crop_window, match_best_track, open_granule, read_counts,
)
from vayumarg.satellite.solar_geometry import classify_daylight, solar_elevation_deg  # noqa: E402

DEST = REPO / "data/raw/satellite/insat/p15e_1"
MANIFEST = V3 / "p15e_1_frozen_manifest.json"
TRACKS = V3 / "p15e_0_named_tracks.json"
CROP_EXTENT_KM = 1000.0
MIN_CROP_VALID = 0.9


def _d(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, datetime):
        return o.strftime("%Y-%m-%dT%H:%M:%SZ")
    raise TypeError(f"not serialisable: {type(o)}")


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def planck_bt(rad, lam_um):
    lam = lam_um * 1e-6
    a = 2 * 6.62607015e-34 * 2.99792458e8 ** 2 / lam ** 5 * 1e-6 * 0.1
    with np.errstate(divide="ignore", invalid="ignore"):
        return (1.4387770e-2 / lam) / np.log1p(a / rad)


def offset_bin(m):
    return ("0-30min" if m <= 30 else "30-90min" if m <= 90
            else "90-180min" if m <= 180 else "over-180min")


def main() -> int:
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    nt = json.loads(TRACKS.read_text(encoding="utf-8"))
    rows, labels, completeness, calib = [], [], [], []

    for storm, v in man["storms"].items():
        info = nt[storm]
        fixes = info["track"]
        for rec in v["selected"]:
            name = rec["identifier"]
            p = DEST / name
            if not p.is_file():
                rows.append({"identifier": name, "storm": storm, "status": "MISSING_GRANULE",
                             "reasons": ["not acquired"]})
                continue
            g = open_granule(p)
            lat, lon = g.latlon()
            m = match_best_track(fixes, storm, g.acquisition_start_utc,
                                 "IMD/RSMC New Delhi best-track (primary)",
                                 info.get("wind_averaging", "3-minute sustained"))
            spacing = float(np.mean(g.pixel_spacing_km()))
            cw = crop_window(lat, lon, m.lat, m.lon, CROP_EXTENT_KM, spacing)
            r0, r1 = cw["row_slice"]; c0, c1 = cw["col_slice"]

            ch = {}
            with h5py.File(p, "r") as h5:
                for c, cfg in CHANNELS.items():
                    counts = read_counts(h5, c)
                    sub = counts[r0:r1, c0:c1]
                    valid = sub != cfg["fill_value"]
                    vf = float(np.mean(valid))
                    clamped = 0.0
                    bt = {"min": None, "max": None, "mean": None}
                    if "lut_temp" in cfg:
                        lut = np.asarray(h5[cfg["lut_temp"]][()], dtype=np.float64)
                        cmin = int(np.where(lut == float(np.min(lut)))[0][0])
                        clamped = float(np.mean((sub >= cmin)[valid])) if valid.any() else 0.0
                        vals = lut[np.clip(sub, 0, len(lut) - 1)][valid]
                        if vals.size:
                            bt = {"min": round(float(vals.min()), 2), "max": round(float(vals.max()), 2),
                                  "mean": round(float(vals.mean()), 2)}
                    ch[c] = {"valid_fraction": round(vf, 6), "clamped_fraction": round(clamped, 6),
                             "native_res_km": cfg.get("native_res_km"), "bt_k": bt,
                             "units": "K" if "lut_temp" in cfg else "percent albedo"}
                lr = np.asarray(h5["IMG_TIR1_RADIANCE"][()], dtype=np.float64)
                lt = np.asarray(h5["IMG_TIR1_TEMP"][()], dtype=np.float64)
                with np.errstate(divide="ignore", invalid="ignore"):
                    tr = planck_bt(lr, CHANNELS["TIR1"]["wavelength_um"])
                ok = np.isfinite(tr) & np.isfinite(lt) & (lr > 0)
                cal = float(np.median(np.abs(tr[ok] - lt[ok]))) if ok.any() else None

            elev = round(solar_elevation_deg(cw["actual_center_lat"], cw["actual_center_lon"],
                                             g.acquisition_start_utc), 2)
            daylight = classify_daylight(elev)
            off = abs(m.dt_seconds) / 60.0
            four_ok = all(ch[c]["valid_fraction"] >= MIN_CROP_VALID for c in FOUR_CHANNELS)
            a0 = ch["TIR1"]["valid_fraction"] >= MIN_CROP_VALID
            a1 = a0 and ch["WV"]["valid_fraction"] >= MIN_CROP_VALID
            a2 = a1 and ch["TIR2"]["valid_fraction"] >= MIN_CROP_VALID
            a3 = a2 and ch["MIR"]["valid_fraction"] >= MIN_CROP_VALID
            reasons = []
            if not four_ok:
                reasons.append("PARTIAL_CHANNEL")
            if cal is None or cal > 1.0:
                reasons.append("INVALID_CALIBRATION")
            if cw["valid_pixel_fraction"] < 0.8:
                reasons.append("INSUFFICIENT_CROP_COVERAGE")
            status = ("VALID_FOUR_CHANNEL_LABELED" if not reasons and m.directly_observed
                      else "VALID_FOUR_CHANNEL_UNLABELED" if not reasons
                      else reasons[0] if len(reasons) == 1 else "REQUIRES_REVIEW")

            rows.append({
                "identifier": name, "gId": rec["gId"], "storm": storm,
                "canonical_id": storm, "basin": v["basin"],
                "source_sha256": sha(p), "actual_size": p.stat().st_size,
                "acquisition_utc": g.acquisition_start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "position_source": rec["position_source"],
                "intensity_source": m.source,
                "imd_wind_kt_3min": m.wind_kt, "imd_category": imd_category_name(m.wind_kt),
                "imd_valid_utc": m.valid_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "position_offset_seconds": m.position_dt_seconds,
                "position_match_method": m.position_method,
                "intensity_offset_seconds": m.intensity_dt_seconds,
                "intensity_match_method": m.intensity_method,
                "imd_record_key": m.imd_record_key,
                "calibration_median_err_k": cal,
                "crop_valid_fraction": round(min(ch[c]["valid_fraction"] for c in FOUR_CHANNELS), 4),
                "crop_center_offset_km": round(
                    ((cw["actual_center_lat"] - m.lat) ** 2 + (cw["actual_center_lon"] - m.lon) ** 2) ** 0.5 * 111.32, 2),
                "solar_elevation_deg": elev, "daylight": daylight,
                "source_scene_id": name,
                "a0_available": a0, "a1_available": a1, "a2_available": a2, "a3_available": a3,
                "status": status, "reasons": reasons,
            })
            labels.append({"identifier": name, "storm": storm, "imd_primary": {
                "valid_utc": m.valid_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "lat": m.lat, "lon": m.lon,
                "wind_kt_imd_3min": m.wind_kt, "wind_averaging": m.wind_averaging,
                "dt_seconds": m.dt_seconds, "offset_minutes": round(off, 1),
                "offset_bin": offset_bin(off),
                "position_offset_seconds": m.position_dt_seconds,
                "position_match_method": m.position_method,
                "intensity_offset_seconds": m.intensity_dt_seconds,
                "intensity_match_method": m.intensity_method,
                "imd_record_key": m.imd_record_key, "directly_observed": m.directly_observed}})
            completeness.append({"identifier": name, "storm": storm, "channels": ch,
                                 "daylight": daylight, "solar_elevation_deg": elev})
            calib.append({"identifier": name, "tir1_lut_planck_median_err_k": cal,
                          "calibration_convention": "direct DN indexing of IMG_*_TEMP LUT"})

    lab_by_id = {l["identifier"]: l["imd_primary"] for l in labels}
    summary = {
        "records": len(rows),
        "status_counts": {},
        "four_channel_valid": sum(1 for r in rows if r.get("four_channel_ok", True) and r["status"].startswith("VALID")),
        "a3_yield": sum(1 for r in rows if r.get("a3_available")),
        "daylight": {},
        "basins": {},
        "wind_categories": {},
        "offset_bins": {},
        "label_direct": sum(1 for r in rows if r.get("intensity_match_method") == "direct"),
    }
    for r in rows:
        summary["status_counts"][r["status"]] = summary["status_counts"].get(r["status"], 0) + 1
        if "daylight" in r:
            summary["daylight"][r["daylight"]] = summary["daylight"].get(r["daylight"], 0) + 1
            summary["basins"][r["basin"]] = summary["basins"].get(r["basin"], 0) + 1
            summary["wind_categories"][r["imd_category"]] = summary["wind_categories"].get(r["imd_category"], 0) + 1
            ob = lab_by_id.get(r["identifier"], {}).get("offset_bin")
            if ob:
                summary["offset_bins"][ob] = summary["offset_bins"].get(ob, 0) + 1

    for fname, payload in (
        ("p15e_1_quality_ledger.json", rows),
        ("p15e_1_labels.json", labels),
        ("p15e_1_channel_completeness.json", completeness),
        ("p15e_1_calibration.json", calib),
        ("p15e_1_summary.json", summary),
    ):
        (V3 / fname).write_text(json.dumps(payload, indent=2, default=_d), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
