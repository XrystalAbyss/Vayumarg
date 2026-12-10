# -*- coding: utf-8 -*-
"""P1.5D Phase 2 - characterise candidate independent NIO cyclones from IMD best tracks."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

XLSX = Path(r"C:\Users\astra\AppData\Local\Temp\imd_best_track_1982_2025.xlsx")
OUT = (Path(__file__).resolve().parent.parent / "reports" / "v3" / "p15d_storm_selection_ledger.json")

CANDIDATES = {
    "TAUKTAE": (2021, ["TAUKTAE"]),
    "GATI": (2020, ["GATI", "GATI’"]),
    "NIVAR": (2020, ["NIVAR", "NIVAR’"]),
    "MANDOUS": (2022, ["MANDOUS"]),
    "HAMOON": (2023, ["HAMOON"]),
    "MIDHILI": (2023, ["MIDHILI"]),
    "DANA": (2024, ["DANA"]),
    "FENGAL": (2024, ["FENGAL"]),
}


def load_sheet(year):
    df = pd.read_excel(XLSX, sheet_name=str(year))
    # a blank LEADING row shows up as 'Unnamed: 0'; a blank interior column is harmless
    if str(df.columns[0]).startswith("Unnamed"):
        df = pd.read_excel(XLSX, sheet_name=str(year), header=1)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def pick(df, *needles):
    for c in df.columns:
        lc = c.lower()
        if all(n in lc for n in needles):
            return c
    raise KeyError(f"no column matching {needles}")


def num(v):
    try:
        if pd.isna(v):
            return None
        f = float(v)
        return None if pd.isna(f) else f
    except (TypeError, ValueError):
        return None


result = {}
for name, (year, aliases) in CANDIDATES.items():
    df = load_sheet(year)
    c_name, c_date, c_time = pick(df, "name"), pick(df, "date"), pick(df, "time")
    c_lat, c_lon = pick(df, "lat"), pick(df, "long")
    c_wind, c_pres, c_grade = pick(df, "maximum sustained"), pick(df, "central pressure"), pick(df, "grade")
    c_basin = pick(df, "basin")
    sub = df[df[c_name].astype(str).str.strip().str.upper().isin(aliases)].copy()
    # the date is only written on the first row of each day-block; carry it down
    sub[c_date] = sub[c_date].ffill()
    recs = []
    for _, r in sub.iterrows():
        dd = pd.to_datetime(r[c_date], errors="coerce")
        if pd.isna(dd):
            continue
        d = dd.date()
        t = str(r[c_time]).strip()
        if t.endswith(".0"):
            t = t[:-2]
        if not t.isdigit():
            continue
        hh = int(t[:-2]) if len(t) > 2 else 0
        mm = int(t[-2:]) if len(t) > 2 else 0
        valid = datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(hours=hh, minutes=mm)
        recs.append(
            {
                "valid_utc": valid.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "lat": num(r[c_lat]),
                "lon": num(r[c_lon]),
                "wind_kt": num(r[c_wind]),
                "pressure_hpa": num(r[c_pres]),
                "grade": str(r[c_grade]).strip(),
                "basin": str(r[c_basin]).strip(),
            }
        )
    if not recs:
        result[name] = {"status": "NOT_FOUND", "year": year}
        print(f"{name}: NOT FOUND in {year}")
        continue
    winds = [r["wind_kt"] for r in recs if r["wind_kt"] is not None]
    peak = max(winds) if winds else None
    peak_rec = next((r for r in recs if r["wind_kt"] == peak), None)
    # intensity change over the true 24 h preceding the peak (no extrapolation)
    ri = None
    if peak_rec:
        t0 = datetime.strptime(peak_rec["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        target = t0 - timedelta(hours=24)
        prior = [r for r in recs if r["wind_kt"] is not None and r["valid_utc"] < peak_rec["valid_utc"]]
        if prior:
            p = min(prior, key=lambda r: abs(
                (datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC) - target).total_seconds()
            ))
            dt_h = (t0 - datetime.strptime(p["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)).total_seconds() / 3600
            ri = {
                "reference_utc": p["valid_utc"],
                "reference_wind_kt": p["wind_kt"],
                "hours_before_peak": round(dt_h, 1),
                "change_kt": round(peak - p["wind_kt"], 1),
            }
    basins = {r["basin"] for r in recs if r["basin"] and r["basin"].lower() != "nan"}
    result[name] = {
        "status": "FOUND",
        "year": year,
        "imd_sheet": str(year),
        "records": len(recs),
        "basin": sorted(basins),
        "first_utc": recs[0]["valid_utc"],
        "last_utc": recs[-1]["valid_utc"],
        "peak_wind_kt": peak,
        "peak_utc": peak_rec["valid_utc"] if peak_rec else None,
        "min_pressure_hpa": min((r["pressure_hpa"] for r in recs if r["pressure_hpa"]), default=None),
        "peak_24h_change_kt": ri,
        "grades": sorted({r["grade"] for r in recs if r["grade"] and r["grade"].lower() != "nan"}),
        "track": recs,
    }
    print(
        f"{name:9s} {year} basin={sorted(basins)} n={len(recs)} peak={peak} kt "
        f"minP={result[name]['min_pressure_hpa']} 24h_chg={ri} kt grades={result[name]['grades']}"
    )

OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
print("\nwrote", OUT)
