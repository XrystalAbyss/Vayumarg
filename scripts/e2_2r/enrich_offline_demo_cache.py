"""Safe, reproducible offline demo cache provenance enrichment from canonical IBTrACS v04r01.

Maps cached track observations in data/demo_cache/storms/*_track.json to authentic
IBTrACS records by (SID, normalized UTC timestamp). Preserves source-specific numeric
wind values and never attaches IMD NEWDELHI_WIND provenance to USA_WIND values.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
IBTRACS_CSV = REPO_ROOT / "data" / "raw" / "ibtracs_ni_v04r01.csv"
DEMO_STORMS_DIR = REPO_ROOT / "data" / "demo_cache" / "storms"

NAME_TO_SID = {
    "AMPHAN": "2020136N10088",
    "BIPARJOY": "2023156N10067",
    "DANA": "2024295N15092",
    "FANI": "2019116N02090",
    "FENGAL": "2024329N04089",
    "MOCHA": "2023129N08091",
    "REMAL": "2024145N14087",
    "TAUKTAE": "2021133N10071",
    "YAAS": "2021143N15090",
}


def _norm_utc(ts: str | None) -> str | None:
    if not ts:
        return None
    s = str(ts).strip().replace(" ", "T")
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    elif "+" not in s and "T" in s:
        s += "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).isoformat()


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_ibtracs_index(csv_path: Path) -> dict[tuple[str, str], dict[str, Any]]:
    index: dict[tuple[str, str], dict[str, Any]] = {}
    with csv_path.open(encoding="utf-8") as f:
        reader = csv.reader(f)
        _ = next(reader, None)
        _ = next(reader, None)
        for row in reader:
            if len(row) < 24:
                continue
            sid = row[0].strip().upper()
            iso_norm = _norm_utc(row[6].strip())
            if not sid or not iso_norm:
                continue
            subbasin = row[4].strip() if len(row) > 4 and row[4].strip() else "NI"
            track_type = row[13].strip() if len(row) > 13 and row[13].strip() else "main"
            iflag = row[16].strip() if len(row) > 16 else ""
            interp_status = "INTERPOLATED" if iflag.startswith("I") else "OBSERVED"

            nd_raw = row[78].strip() if len(row) > 78 else ""
            nd_w = float(nd_raw) if nd_raw and nd_raw != " " else None
            wmo_raw = row[10].strip() if len(row) > 10 else ""
            wmo_w = float(wmo_raw) if wmo_raw and wmo_raw != " " else None
            wmo_ag = row[12].strip().upper() if len(row) > 12 and row[12].strip() else ""
            usa_raw = row[23].strip() if len(row) > 23 else ""
            usa_w = float(usa_raw) if usa_raw and usa_raw != " " else None

            index[(sid, iso_norm)] = {
                "subbasin": subbasin,
                "track_type": track_type,
                "interpolation_status": interp_status,
                "nd_w": nd_w if (nd_w is not None and nd_w > 0) else None,
                "wmo_w": wmo_w if (wmo_w is not None and wmo_w > 0) else None,
                "wmo_ag": wmo_ag,
                "usa_w": usa_w if (usa_w is not None and usa_w > 0) else None,
            }
    return index


def _resolve_sid(track_file: Path) -> str | None:
    stem = track_file.stem.replace("_track", "").upper()
    prof_path = track_file.with_name(f"{stem}_profile.json")
    if prof_path.is_file():
        prof = json.loads(prof_path.read_text(encoding="utf-8"))
        sid = str(prof.get("canonical_sid") or prof.get("storm_id") or "").upper()
        if sid:
            return sid
    if len(stem) >= 12 and stem[:4].isdigit():
        return stem
    if stem in NAME_TO_SID:
        return NAME_TO_SID[stem]
    return None


def enrich_cache() -> dict[str, Any]:
    if not IBTRACS_CSV.is_file():
        raise FileNotFoundError(f"Canonical IBTrACS CSV not found: {IBTRACS_CSV}")
    source_sha = _sha256(IBTRACS_CSV)
    ib_index = _load_ibtracs_index(IBTRACS_CSV)

    summary: dict[str, Any] = {
        "source_dataset": "IBTrACS_v04r01",
        "source_csv": str(IBTRACS_CSV.relative_to(REPO_ROOT)),
        "source_sha256": source_sha,
        "files": {},
    }

    for track_file in sorted(DEMO_STORMS_DIR.glob("*_track.json")):
        sid = _resolve_sid(track_file)
        records = json.loads(track_file.read_text(encoding="utf-8"))
        if not isinstance(records, list):
            continue

        counts = {"NEWDELHI_WIND": 0, "WMO_WIND": 0, "USA_WIND": 0, "NONE": 0, "UNVERIFIED": 0}
        enriched = []
        for rec in records:
            r = dict(rec)
            ts_norm = _norm_utc(r.get("observation_time_utc") or r.get("iso_time"))
            match = ib_index.get((sid, ts_norm)) if (sid and ts_norm) else None

            if match is None:
                r["source_dataset"] = "UNVERIFIED"
                r["source_column"] = "UNVERIFIED"
                r["source_agency"] = "UNVERIFIED"
                r["wind_averaging_period"] = "unknown"
                r["provenance_status"] = "UNVERIFIED"
                counts["UNVERIFIED"] += 1
                enriched.append(r)
                continue

            existing_w = r.get("wind_speed_knots")
            nd_w = match["nd_w"]
            wmo_w = match["wmo_w"]
            wmo_ag = match["wmo_ag"]
            usa_w = match["usa_w"]

            # Never attach IMD provenance to an existing numeric value that doesn't match NEWDELHI_WIND
            if nd_w is not None and (existing_w is None or abs(float(existing_w) - nd_w) < 1e-6):
                r["wind_speed_knots"] = nd_w
                r["imd_wind_speed_knots"] = nd_w
                r["source_column"] = "NEWDELHI_WIND"
                r["source_agency"] = "IMD"
                r["wind_averaging_period"] = "3-min"
                counts["NEWDELHI_WIND"] += 1
            elif wmo_w is not None and (existing_w is None or abs(float(existing_w) - wmo_w) < 1e-6):
                r["wind_speed_knots"] = wmo_w
                r["source_column"] = "WMO_WIND"
                r["source_agency"] = "IMD" if wmo_ag == "NEWDELHI" else (wmo_ag or "WMO")
                r["wind_averaging_period"] = "3-min" if wmo_ag == "NEWDELHI" else "10-min"
                counts["WMO_WIND"] += 1
            elif usa_w is not None and (existing_w is None or abs(float(existing_w) - usa_w) < 1e-6):
                r["wind_speed_knots"] = usa_w
                r["jtwc_wind_speed_knots"] = usa_w
                r["source_column"] = "USA_WIND"
                r["source_agency"] = "JTWC"
                r["wind_averaging_period"] = "1-min"
                counts["USA_WIND"] += 1
            elif existing_w is None and nd_w is None and wmo_w is None and usa_w is None:
                r["source_column"] = "NONE"
                r["source_agency"] = "UNKNOWN"
                r["wind_averaging_period"] = "unknown"
                counts["NONE"] += 1
            else:
                r["source_column"] = "UNVERIFIED"
                r["source_agency"] = "UNVERIFIED"
                r["wind_averaging_period"] = "unknown"
                r["provenance_status"] = "UNVERIFIED"
                counts["UNVERIFIED"] += 1
                enriched.append(r)
                continue

            r["source_dataset"] = "IBTrACS_v04r01"
            r["track_type"] = match["track_type"]
            r["interpolation_status"] = match["interpolation_status"]
            r["subbasin"] = match["subbasin"]
            r["source_sha256"] = source_sha
            r["provenance_status"] = "VERIFIED"
            enriched.append(r)

        track_file.write_text(json.dumps(enriched, indent=2), encoding="utf-8")
        summary["files"][track_file.name] = {
            "sid": sid,
            "total_records": len(enriched),
            "counts": counts,
        }

    return summary


if __name__ == "__main__":
    res = enrich_cache()
    print(json.dumps(res, indent=2))
