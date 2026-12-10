# -*- coding: utf-8 -*-
"""P1.5E-0 - extract the four named candidate storms from the IMD/RSMC workbook.

Minimal and explicit: locate the header row, select rows whose Name matches, and
parse each row's own Date + Time.  Prints the result so it can be eyeballed.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent
XLSX = Path(r"C:\Users\astra\AppData\Local\Temp\imd_best_track_1982_2025.xlsx")
OUT = REPO / "reports/v3/p15e_0_named_tracks.json"

TARGETS = {
    # four named candidates
    "MEKUNU": 2018, "MAHA": 2019, "TEJ": 2023, "MOCHA": 2023,
    # additional unused 2017-2025 storms for basin / intensity balance
    "VAYU": 2019, "LUBAN": 2018, "HIKKA": 2019, "BULBUL": 2019, "YAAS": 2021,
    "GAJA": 2018, "MORA": 2017, "NISARGA": 2020, "SHAHEEN": 2021, "SHAKHTI": 2025,
}


def clean(v) -> str:
    return str(v).strip().upper().replace("’", "").replace("'", "").strip()


def load(year: int) -> pd.DataFrame:
    raw = pd.read_excel(XLSX, sheet_name=str(year), header=None, nrows=4)
    hi = 0
    for i in range(len(raw)):
        vals = [clean(c) for c in raw.iloc[i].tolist()]
        if "NAME" in vals and any("DATE" in v for v in vals):
            hi = i
            break
    df = pd.read_excel(XLSX, sheet_name=str(year), header=hi)
    df.columns = [clean(c) for c in df.columns]
    return df


def col(df, *needles):
    for c in df.columns:
        if all(n in c for n in needles):
            return c
    raise KeyError(needles)


def as_date(v):
    """Parse a workbook date cell without going through a lossy string round-trip."""
    if isinstance(v, pd.Timestamp):
        return v.date()
    if isinstance(v, datetime):
        return v.date()
    s = str(v).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d-%b-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def num(v):
    try:
        if pd.isna(v):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def main() -> int:
    out = {}
    for name, year in TARGETS.items():
        df = load(year)
        c_name, c_date, c_time = col(df, "NAME"), col(df, "DATE"), col(df, "TIME")
        c_lat, c_lon = col(df, "LAT"), col(df, "LONG")
        c_wind = col(df, "MAXIMUM SUSTAINED")
        c_pres = col(df, "CENTRAL PRESSURE")
        c_grade, c_basin = col(df, "GRADE"), col(df, "BASIN")

        # the 2023 sheet dates a storm group only every few rows: carry the date
        # forward inside the group instead of dropping the undated fixes
        df[c_date] = df[c_date].ffill()
        sub = df[df[c_name].map(clean) == name]
        if len(sub) < 20:
            # group-level sheet: the name/date appear once per storm group, so
            # forward-fill and keep only the verified lifecycle window (+/- 2 d)
            df2 = df.copy()
            df2[c_name] = df2[c_name].ffill()
            df2[c_date] = df2[c_date].ffill()
            lo = sub[c_date].min() - pd.Timedelta(days=2)
            hi = sub[c_date].max() + pd.Timedelta(days=2)
            sub = df2[df2[c_name].map(clean) == name]
            sub = sub[(sub[c_date] >= lo) & (sub[c_date] <= hi)]
        recs = []
        for _, r in sub.iterrows():
            t = str(r[c_time]).strip()
            if t.endswith(".0"):
                t = t[:-2]
            if not t.isdigit() or pd.isna(r[c_date]):
                continue
            d = as_date(r[c_date])
            if d is None:
                continue
            hh = int(t[:-2]) if len(t) > 2 else 0
            mm = int(t[-2:]) if len(t) > 2 else 0
            valid = datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(hours=hh, minutes=mm)
            w = r[c_wind]
            recs.append({
                "valid_utc": valid.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "lat": num(r[c_lat]),
                "lon": num(r[c_lon]),
                "wind_kt": num(w),
                "pressure_hpa": num(r[c_pres]),
                "grade": clean(r[c_grade]),
            })
        recs.sort(key=lambda x: x["valid_utc"])
        ws = [r["wind_kt"] for r in recs if r["wind_kt"] is not None]
        out[name] = {
            "year": year,
            "basin": clean(sub[c_basin].dropna().iloc[0]) if not sub[c_basin].dropna().empty else None,
            "records": len(recs),
            "peak_wind_kt": max(ws) if ws else None,
            "min_pressure_hpa": min((r["pressure_hpa"] for r in recs if r["pressure_hpa"]), default=None),
            "first_utc": recs[0]["valid_utc"] if recs else None,
            "last_utc": recs[-1]["valid_utc"] if recs else None,
            "track": recs,
        }
        print(f"{name:7s} {year} {out[name]['basin']} peak={out[name]['peak_wind_kt']}kt "
              f"n={len(recs)} {out[name]['first_utc']} -> {out[name]['last_utc']}")

    OUT.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
