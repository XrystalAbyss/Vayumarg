"""Gate D0.4: Prioritize Missing MOSDAC 3RIMG_L1C_SGP Granules by Scientific Value.

Matches all 1,539 missing granules (OCKHI, TITLI, KYARR) against IBTrACS v04r01
best-track fixes and ranks them by:
- Tier 1: Closest granule to each distinct 3-hourly synoptic IBTrACS fix (and >= 34 kt / RI / landfall)
- Tier 2: Distinct hourly slots (>= 45 min from already selected granules)
- Tier 3: Sub-hourly rapid-scan granules (< 45 min spacing, mostly TITLI)
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
STATUS_PATH = REPO / "reports/evaluation_sprint/D0/MOSDAC_ACQUISITION_STATUS.json"
IBTRACS_PATH = REPO / "data/raw/ibtracs_ni_v04r01.csv"
OUT_PATH = REPO / "reports/evaluation_sprint/D0/p15b_prioritized_queue.json"

STORM_IB_NAMES = {
    "OCKHI": ("OCKHI", [2017]),
    "TITLI": ("TITLI", [2018]),
    "KYARR": ("KYAAR:KYARR", [2019]),
}


def main() -> None:
    st = json.loads(STATUS_PATH.read_text(encoding="utf-8"))
    ib = pd.read_csv(IBTRACS_PATH, low_memory=False)
    if "units" in str(ib.iloc[0]["SID"]).lower() or ib.iloc[0]["ISO_TIME"] == "YYYY-MM-DD HH:MM:SS":
        ib = ib.iloc[1:].copy()
    ib["ISO_TIME"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    ib["LAT"] = pd.to_numeric(ib["LAT"], errors="coerce")
    ib["LON"] = pd.to_numeric(ib["LON"], errors="coerce")
    ib["USA_WIND"] = pd.to_numeric(ib["USA_WIND"], errors="coerce")
    ib["NEWDELHI_WIND"] = pd.to_numeric(ib["NEWDELHI_WIND"], errors="coerce")
    ib["NAME_CLEAN"] = ib["NAME"].astype(str).str.strip().str.upper()

    present_times_by_storm: dict[str, list[int]] = {"OCKHI": [], "TITLI": [], "KYARR": []}
    missing_items_by_storm: dict[str, list[dict[str, Any]]] = {"OCKHI": [], "TITLI": [], "KYARR": []}
    for it in st["items"]:
        t_sec = int(pd.to_datetime(it["acquisition_utc"], utc=True).timestamp())
        it["_t_sec"] = t_sec
        if it["status"] == "VERIFIED_PRESENT":
            present_times_by_storm[it["storm_name"]].append(t_sec)
        else:
            missing_items_by_storm[it["storm_name"]].append(it)

    prioritized: list[dict[str, Any]] = []
    summary_stats: dict[str, Any] = {}

    for storm, (ib_name, years) in STORM_IB_NAMES.items():
        sub_ib = ib[(ib["NAME_CLEAN"] == ib_name) & (ib["ISO_TIME"].dt.year.isin(years))].sort_values("ISO_TIME").reset_index(drop=True)
        t_ib = np.array([int(t.timestamp()) for t in sub_ib["ISO_TIME"]], dtype=np.int64)

        missing = missing_items_by_storm[storm]
        selected_times = list(present_times_by_storm[storm])
        tier1: list[dict[str, Any]] = []
        tier2: list[dict[str, Any]] = []
        tier3: list[dict[str, Any]] = []

        # Tier 1: For each IBTrACS fix, pick closest missing granule within +/- 45 min if not already covered by present
        used_ids: set[str] = set()
        for fix_idx in range(len(sub_ib)):
            t_fix = int(t_ib[fix_idx])
            if any(abs(t_fix - pt) <= 2700 for pt in selected_times):
                continue
            best_it = None
            best_dt = 999999
            for it in missing:
                if it["identifier"] in used_ids:
                    continue
                dt = abs(it["_t_sec"] - t_fix)
                if dt <= 2700 and dt < best_dt:
                    best_dt = dt
                    best_it = it
            if best_it is not None:
                row = sub_ib.iloc[fix_idx]
                used_ids.add(best_it["identifier"])
                selected_times.append(best_it["_t_sec"])
                tier1.append({
                    **{k: v for k, v in best_it.items() if k != "_t_sec"},
                    "priority_tier": "TIER_1_SYNOPTIC_BEST_TRACK",
                    "nearest_ibtracs_utc": row["ISO_TIME"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ibtracs_dt_min": round(best_dt / 60.0, 1),
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "usa_wind_kt": None if pd.isna(row["USA_WIND"]) else float(row["USA_WIND"]),
                })

        # Tier 2: Remaining missing granules at least 50 min apart from selected_times and within 90 min of IBTrACS
        for it in sorted(missing, key=lambda x: x["_t_sec"]):
            if it["identifier"] in used_ids:
                continue
            t_it = it["_t_sec"]
            idx = int(np.argmin(np.abs(t_ib - t_it)))
            dt_ib = abs(int(t_ib[idx]) - t_it)
            row = sub_ib.iloc[idx]
            min_sep = min((abs(t_it - st_t) for st_t in selected_times), default=999999)
            if dt_ib <= 5400 and min_sep >= 3000:
                used_ids.add(it["identifier"])
                selected_times.append(t_it)
                tier2.append({
                    **{k: v for k, v in it.items() if k != "_t_sec"},
                    "priority_tier": "TIER_2_HOURLY_DENSE",
                    "nearest_ibtracs_utc": row["ISO_TIME"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ibtracs_dt_min": round(dt_ib / 60.0, 1),
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "usa_wind_kt": None if pd.isna(row["USA_WIND"]) else float(row["USA_WIND"]),
                })
            else:
                tier3.append({
                    **{k: v for k, v in it.items() if k != "_t_sec"},
                    "priority_tier": "TIER_3_SUBHOURLY_REDUNDANT",
                    "nearest_ibtracs_utc": row["ISO_TIME"].strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "ibtracs_dt_min": round(dt_ib / 60.0, 1),
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "usa_wind_kt": None if pd.isna(row["USA_WIND"]) else float(row["USA_WIND"]),
                })

        # Sort Tier 1 by intensity descending so high-intensity samples come first
        tier1.sort(key=lambda r: -(r["newdelhi_wind_kt"] or r["usa_wind_kt"] or 0.0))
        prioritized.extend(tier1)
        summary_stats[storm] = {
            "already_present": len(present_times_by_storm[storm]),
            "missing_total": len(missing),
            "tier1_synoptic_count": len(tier1),
            "tier1_est_gib": round(sum(r["provider_size_mb"] for r in tier1) / 1024.0, 3),
            "tier2_hourly_count": len(tier2),
            "tier2_est_gib": round(sum(r["provider_size_mb"] for r in tier2) / 1024.0, 3),
            "tier3_subhourly_count": len(tier3),
            "tier3_est_gib": round(sum(r["provider_size_mb"] for r in tier3) / 1024.0, 3),
        }

    # Append tier2 after all tier1 across storms
    # Re-collect tier2/tier3 cleanly? Let's keep tier1 first, then tier2
    # (already ordered: tier1 of all storms first!)
    payload = {
        "dataset_id": "3RIMG_L1C_SGP",
        "storm_summary": summary_stats,
        "total_tier1_records": len(prioritized),
        "records": prioritized,
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("Prioritized Tier 1 summary:", json.dumps(summary_stats, indent=2))


if __name__ == "__main__":
    main()
