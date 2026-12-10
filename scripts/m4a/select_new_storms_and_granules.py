"""Gate 4 & Gate 5: Select genuinely new storms, match synoptic MOSDAC granules, and pre-register splits."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/M4A"
OUT_DIR.mkdir(parents=True, exist_ok=True)
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
EXISTING_INSAT_CSV = REPO / "data/processed/datasets_d0/dataset_a_insat_splits.csv"
SEARCH_URL = "https://mosdac.gov.in/apios/datasets.json"

# 8 genuinely new independent storms (none in the 17-storm INSAT corpus, none in BIPARJOY/REMAL QA)
TARGET_NEW_STORMS = [
    {"sid": "2021143N15090", "name": "YAAS", "split": "train"},
    {"sid": "2021267N18094", "name": "GULAB_SHAHEEN", "split": "train"},
    {"sid": "2022126N07095", "name": "ASANI", "split": "train"},
    {"sid": "2024238N25077", "name": "ASNA", "split": "train"},
    {"sid": "2025331N06083", "name": "DITWAH", "split": "val"},
    {"sid": "2023334N08088", "name": "MICHAUNG", "split": "test"},
    {"sid": "2025275N22068", "name": "SHAKHTI", "split": "test"},
    {"sid": "2025298N11089", "name": "MONTHA", "split": "test"},
]


def _parse_granule_utc(ident: str) -> datetime | None:
    m = re.search(r"3RIMG_(\d{2}[A-Z]{3}\d{4})_(\d{4})_", ident)
    if not m:
        return None
    return datetime.strptime(f"{m.group(1)}_{m.group(2)}", "%d%b%Y_%H%M").replace(tzinfo=UTC)


def main() -> None:
    existing_df = pd.read_csv(EXISTING_INSAT_CSV)
    existing_17 = []
    for sid, g in existing_df.groupby("storm_id"):
        existing_17.append({
            "sid": str(sid),
            "name": str(g["storm_name"].iloc[0]),
            "year": int(g["year"].iloc[0]),
            "frames": int(len(g)),
            "split": str(g["split"].iloc[0]),
            "peak_usa_kt": float(g["usa_wind_kt"].max()) if g["usa_wind_kt"].notna().any() else None,
            "peak_imd_kt": float(g["newdelhi_wind_kt"].max()) if g["newdelhi_wind_kt"].notna().any() else None,
        })

    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib["ISO_DT"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for col in ("NEWDELHI_WIND", "USA_WIND", "LAT", "LON"):
        ib[col] = pd.to_numeric(ib[col], errors="coerce")

    selected_storms = []
    queue_records = []

    for st in TARGET_NEW_STORMS:
        sid = st["sid"]
        sub = ib[(ib["SID"] == sid) & ib["ISO_DT"].notna()].sort_values("ISO_DT")
        start_d = sub["ISO_DT"].min().strftime("%Y-%m-%d")
        end_d = (sub["ISO_DT"].max() + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

        # Fetch MOSDAC catalog entries (paginated, up to 200 per page)
        entries = []
        start_idx = 1
        while True:
            r = requests.get(
                SEARCH_URL,
                params={"datasetId": "3RIMG_L1C_SGP", "startTime": start_d, "endTime": end_d, "count": 100, "startIndex": start_idx},
                timeout=30,
            )
            r.raise_for_status()
            data = r.json()
            batch = data.get("entries", [])
            entries.extend(batch)
            tot = int(data.get("totalResults", 0))
            if len(entries) >= tot or not batch or start_idx > 2000:
                break
            start_idx += len(batch)

        # Match granules within <= 25 min of a labelled IBTrACS fix, deduplicated per 3-hourly synoptic slot
        fix_times = sub["ISO_DT"].tolist()
        matched_by_fix: dict[str, dict[str, Any]] = {}
        for e in entries:
            ident = str(e.get("identifier", ""))
            gdt = _parse_granule_utc(ident)
            if gdt is None:
                continue
            best_idx, best_dt_min = None, 1e9
            for idx_f, ft in enumerate(fix_times):
                diff_min = abs((gdt - ft.to_pydatetime()).total_seconds()) / 60.0
                if diff_min < best_dt_min:
                    best_dt_min = diff_min
                    best_idx = idx_f
            if best_idx is not None and best_dt_min <= 25.0:
                row_f = sub.iloc[best_idx]
                has_usa = pd.notna(row_f["USA_WIND"]) and float(row_f["USA_WIND"]) > 0
                has_imd = pd.notna(row_f["NEWDELHI_WIND"]) and float(row_f["NEWDELHI_WIND"]) > 0
                if not (has_usa or has_imd):
                    continue
                fix_key = str(row_f["ISO_TIME"])
                prev = matched_by_fix.get(fix_key)
                if prev is None or best_dt_min < prev["ibtracs_dt_min"]:
                    matched_by_fix[fix_key] = {
                        "identifier": ident,
                        "gId": str(e.get("id", "")),
                        "storm_sid": sid,
                        "storm_name": st["name"],
                        "split": st["split"],
                        "acquisition_utc": gdt.isoformat(),
                        "nearest_ibtracs_utc": fix_key,
                        "ibtracs_dt_min": round(best_dt_min, 2),
                        "newdelhi_wind_kt": float(row_f["NEWDELHI_WIND"]) if has_imd else None,
                        "usa_wind_kt": float(row_f["USA_WIND"]) if has_usa else None,
                    }

        # Select up to 16 evenly spaced synoptic fixes across lifecycle for diversity
        all_matched = sorted(matched_by_fix.values(), key=lambda x: x["acquisition_utc"])
        if len(all_matched) > 16:
            step = len(all_matched) / 16.0
            chosen = [all_matched[int(i * step)] for i in range(16)]
        else:
            chosen = all_matched

        queue_records.extend(chosen)
        selected_storms.append({
            "sid": sid,
            "name": st["name"],
            "subbasin": str(sub["SUBBASIN"].iloc[0]),
            "split": st["split"],
            "date_range": f"{start_d}..{end_d}",
            "mosdac_catalog_total": len(entries),
            "synoptic_matched_total": len(all_matched),
            "selected_for_acquisition": len(chosen),
            "peak_imd_kt": float(sub["NEWDELHI_WIND"].max()),
            "peak_usa_kt": float(sub["USA_WIND"].max()),
        })

    sel_out = {
        "generated_utc": "2026-11-29",
        "existing_17_storms": existing_17,
        "initial_8_prompt_candidates_already_in_17": ["TAUKTAE", "GATI", "NIVAR", "MANDOUS", "HAMOON", "MIDHILI", "DANA", "FENGAL"],
        "selected_new_storms": selected_storms,
        "total_selected_granules": len(queue_records),
        "queue": queue_records,
    }
    (OUT_DIR / "NEW_STORM_SELECTION.json").write_text(json.dumps(sel_out, indent=2), encoding="utf-8")

    prereg = {
        "generated_utc": "2026-11-29",
        "pre_registered_before_training": True,
        "label_conventions_separated": ["NEWDELHI_WIND (IMD 3-min)", "USA_WIND (JTWC 1-min)"],
        "protected_holdout_storms": [s["sid"] for s in selected_storms if s["split"] == "test"],
        "protected_holdout_note": "Untouched chronological/independent storms (2023 MICHAUNG, 2025 SHAKHTI, 2025 MONTHA) never used in D0/M1/M2/M3 or QA/demo.",
        "splits": {
            sp: [s["sid"] for s in selected_storms if s["split"] == sp]
            for sp in ("train", "val", "test")
        },
        "quality_thresholds": {
            "max_ibtracs_dt_min": 25.0,
            "max_missing_pixel_fraction": 0.25,
            "required_channels": ["IMG_TIR1", "IMG_TIR2", "IMG_WV", "IMG_MIR", "IMG_VIS", "IMG_SWIR"],
        },
    }
    (OUT_DIR / "PRE_REGISTERED_SPLITS.json").write_text(json.dumps(prereg, indent=2), encoding="utf-8")
    print(f"Selected {len(selected_storms)} new storms, {len(queue_records)} synoptic-matched granules.")
    for s in selected_storms:
        print(f"  {s['sid']} {s['name']:14s} [{s['split']:5s}] avail={s['synoptic_matched_total']:3d} selected={s['selected_for_acquisition']:2d} max_usa={s['peak_usa_kt']}")


if __name__ == "__main__":
    main()
