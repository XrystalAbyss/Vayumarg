"""Gate 4: Label First, Image Second — Match Valid USA_WIND Observations to MOSDAC L1C Granules."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[2]
OUT_DIR = REPO / "reports/evaluation_sprint/M5A"
IBTRACS_CSV = REPO / "data/raw/ibtracs_ni_v04r01.csv"
SEARCH_URL = "https://mosdac.gov.in/apios/datasets.json"

SELECTED_STORMS = [
    {"sid": "2026299N16089", "name": "ARNAB", "basin": "BB", "year": 2026, "split": "test", "mod_b": False},
    {"sid": "2020153N13072", "name": "NISARGA", "basin": "AS", "year": 2020, "split": "test", "mod_b": True},
    {"sid": "2018314N12093", "name": "GAJA", "basin": "BB", "year": 2018, "split": "test", "mod_b": True},
    {"sid": "2017147N14087", "name": "MORA", "basin": "BB", "year": 2017, "split": "test", "mod_b": True},
    {"sid": "2018136N11054", "name": "SAGAR", "basin": "AS", "year": 2018, "split": "test", "mod_b": True},
    {"sid": "2016341N08092", "name": "VARDAH", "basin": "BB", "year": 2016, "split": "val", "mod_b": True},
    {"sid": "2018281N14088", "name": "TITLI", "basin": "BB", "year": 2018, "split": "val", "mod_b": True},
]


def _parse_granule_utc(ident: str) -> datetime | None:
    m = re.search(r"3RIMG_(\d{2}[A-Z]{3}\d{4})_(\d{4})_", ident)
    if not m:
        return None
    return datetime.strptime(f"{m.group(1)}_{m.group(2)}", "%d%b%Y_%H%M").replace(tzinfo=UTC)


def main() -> None:
    ib = pd.read_csv(IBTRACS_CSV, low_memory=False).iloc[1:].copy()
    ib["ISO_DT"] = pd.to_datetime(ib["ISO_TIME"], format="%Y-%m-%d %H:%M:%S", errors="coerce", utc=True)
    for c in ("USA_WIND", "NEWDELHI_WIND", "LAT", "LON"):
        ib[c] = pd.to_numeric(ib[c].fillna("").astype(str).str.strip().replace("", pd.NA), errors="coerce")
    ib["IFLAG_CLEAN"] = ib["IFLAG"].fillna("").astype(str).str.strip()

    matched_queue: list[dict[str, Any]] = []
    storm_summaries: list[dict[str, Any]] = []

    for st in SELECTED_STORMS:
        sid = st["sid"]
        sub = ib[(ib["SID"] == sid) & ib["ISO_DT"].notna() & ib["USA_WIND"].notna() & (ib["USA_WIND"] > 0)].sort_values("ISO_DT")
        s_d = sub["ISO_DT"].min().strftime("%Y-%m-%d")
        e_d = (sub["ISO_DT"].max() + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

        # Query MOSDAC catalog (paginated)
        entries = []
        idx = 1
        while True:
            r = requests.get(
                SEARCH_URL,
                params={"datasetId": "3RIMG_L1C_SGP", "startTime": s_d, "endTime": e_d, "count": 100, "startIndex": idx},
                timeout=30,
            )
            r.raise_for_status()
            d = r.json()
            batch = d.get("entries", [])
            entries.extend(batch)
            if len(entries) >= int(d.get("totalResults", 0)) or not batch or idx > 1500:
                break
            idx += len(batch)

        granules = []
        for e in entries:
            ident = str(e.get("identifier", ""))
            gdt = _parse_granule_utc(ident)
            if gdt is not None:
                granules.append((ident, str(e.get("id", "")), gdt))

        # Match each valid USA_WIND label to closest MOSDAC granule <= 25 min
        candidates_for_storm = []
        used_gids = set()
        for _, row in sub.iterrows():
            ldt = row["ISO_DT"].to_pydatetime()
            best = None
            best_dt = 1e9
            for ident, gid, gdt in granules:
                dt_min = abs((gdt - ldt).total_seconds()) / 60.0
                if dt_min <= 25.0 and dt_min < best_dt and gid not in used_gids:
                    best_dt = dt_min
                    best = (ident, gid, gdt)
            if best is not None:
                ident, gid, gdt = best
                used_gids.add(gid)
                candidates_for_storm.append({
                    "identifier": ident,
                    "gId": gid,
                    "storm_sid": sid,
                    "storm_name": st["name"],
                    "basin": st["basin"],
                    "year": st["year"],
                    "planned_split": st["split"],
                    "prior_module_b_exposed": st["mod_b"],
                    "acquisition_utc": gdt.isoformat(),
                    "label_time_utc": ldt.isoformat(),
                    "abs_time_offset_min": round(best_dt, 2),
                    "usa_wind_kt": float(row["USA_WIND"]),
                    "newdelhi_wind_kt": None if pd.isna(row["NEWDELHI_WIND"]) else float(row["NEWDELHI_WIND"]),
                    "iflag": row["IFLAG_CLEAN"],
                    "product": "3RIMG_L1C_SGP",
                })

        # Prioritize >= 64 kt + evenly spaced lifecycle samples, up to 10 per storm
        hi = [c for c in candidates_for_storm if c["usa_wind_kt"] >= 64.0]
        lo = [c for c in candidates_for_storm if c["usa_wind_kt"] < 64.0]
        if len(hi) > 5:
            step = len(hi) / 5.0
            chosen_hi = [hi[int(i * step)] for i in range(5)]
        else:
            chosen_hi = hi
        need_lo = 10 - len(chosen_hi)
        if len(lo) > need_lo:
            step = len(lo) / float(need_lo)
            chosen_lo = [lo[int(i * step)] for i in range(need_lo)]
        else:
            chosen_lo = lo
        chosen = sorted(chosen_hi + chosen_lo, key=lambda x: x["acquisition_utc"])
        matched_queue.extend(chosen)

        storm_summaries.append({
            "storm_sid": sid,
            "storm_name": st["name"],
            "basin": st["basin"],
            "year": st["year"],
            "planned_split": st["split"],
            "total_matched_labels": len(candidates_for_storm),
            "selected_count": len(chosen),
            "selected_ge_64kt": sum(1 for c in chosen if c["usa_wind_kt"] >= 64.0),
        })

    out = {
        "generated_utc": "2026-11-29",
        "predeclared_tolerance_min": 25.0,
        "total_selected_granules": len(matched_queue),
        "total_selected_ge_64kt": sum(1 for c in matched_queue if c["usa_wind_kt"] >= 64.0),
        "storm_summaries": storm_summaries,
        "queue": matched_queue,
    }
    (OUT_DIR / "LABEL_IMAGE_MATCHING.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Label-first matching complete: {len(matched_queue)} granules ({out['total_selected_ge_64kt']} >= 64 kt) across {len(storm_summaries)} storms.")
    for s in storm_summaries:
        print(" ", s)


if __name__ == "__main__":
    main()
