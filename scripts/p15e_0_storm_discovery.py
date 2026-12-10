# -*- coding: utf-8 -*-
"""P1.5E-0 Phase 1 - official IMD/RSMC storm discovery (high-intensity candidates).

Source of record: RSMC New Delhi "Best Tracks Data (1982-2025)" workbook.
Secondary peak estimates are never substituted for an original IMD value.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
XLSX = Path(r"C:\Users\astra\AppData\Local\Temp\imd_best_track_1982_2025.xlsx")

NAMED = {"MEKUNU": 2018, "MAHA": 2019, "TEJ": 2023, "MOCHA": 2023}
ALIASES = {"MEKUNU": ["MEKUNU"], "MAHA": ["MAHA"], "TEJ": ["TEJ"], "MOCHA": ["MOCHA"]}
EXCLUDE = {"OCKHI", "TITLI", "KYARR", "KYAAR", "TAUKTAE", "GATI", "NIVAR", "MANDOUS",
           "HAMOON", "MIDHILI", "DANA", "FENGAL", "FANI", "AMPHAN", "BIPARJOY", "REMAL"}


def load_sheet(xlsx: Path, year: int) -> pd.DataFrame:
    """Locate the header row by content - some year sheets carry it, some do not."""
    raw = pd.read_excel(xlsx, sheet_name=str(year), header=None, nrows=4)
    header_idx = 0
    for i in range(len(raw)):
        vals = [str(c).strip().lower() for c in raw.iloc[i].tolist()]
        if any(v == "name" for v in vals) and any("date" in v for v in vals):
            header_idx = i
            break
    df = pd.read_excel(xlsx, sheet_name=str(year), header=header_idx)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def pick(df: pd.DataFrame, *needles: str) -> str:
    for c in df.columns:
        lc = c.lower()
        if all(n in lc for n in needles):
            return c
    raise KeyError(f"no column matching {needles} in {list(df.columns)}")


def num(v):
    try:
        if pd.isna(v):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def extract(xlsx: Path, year: int):
    df = load_sheet(xlsx, year)
    c_name, c_date, c_time = pick(df, "name"), pick(df, "date"), pick(df, "time")
    c_lat, c_lon = pick(df, "lat"), pick(df, "long")
    c_wind = pick(df, "maximum sustained")
    c_pres = pick(df, "central pressure")
    c_grade = pick(df, "grade")
    c_basin = pick(df, "basin")
    c_serial = pick(df, "serial")
    # Older sheets repeat Name/Date on every row; 2021+ write them once per storm
    # group, so carry them forward and advance the date on a midnight rollover.
    out = []
    cur_name = None
    cur_date = None
    prev_minutes = None
    for _, r in df.iterrows():
        row_name = str(r[c_name]).strip().upper().replace("’", "").replace("'", "").strip()
        # a fully blank row separates storm groups; a dated row with no name that
        # follows one belongs to the *next* group and must not inherit this name
        if (row_name in ("", "NAN") and pd.isna(r[c_date]) and pd.isna(r[c_time])):
            cur_name = None
            cur_date = None
            prev_minutes = None
            continue
        if row_name and row_name != "NAN":
            cur_name = row_name
            prev_minutes = None
        if not cur_name:
            continue
        if not pd.isna(r[c_date]):
            try:
                cur_date = pd.to_datetime(str(r[c_date]).strip(), dayfirst=True).date()
            except (TypeError, ValueError):
                continue
            prev_minutes = None
        if cur_date is None:
            continue
        t = str(r[c_time]).strip()
        if t.endswith(".0"):
            t = t[:-2]
        if not t.isdigit():
            continue
        hh = int(t[:-2]) if len(t) > 2 else 0
        mm = int(t[-2:]) if len(t) > 2 else 0
        minutes = hh * 60 + mm
        if prev_minutes is not None and minutes < prev_minutes:
            cur_date = cur_date + timedelta(days=1)
        prev_minutes = minutes
        valid = datetime(cur_date.year, cur_date.month, cur_date.day, tzinfo=UTC) + timedelta(minutes=minutes)
        out.append({
            "name": cur_name,
            "year": year,
            "basin": str(r[c_basin]).strip().upper(),
            "valid_utc": valid.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lat": num(r[c_lat]),
            "lon": num(r[c_lon]),
            "wind_kt": num(r[c_wind]),
            "pressure_hpa": num(r[c_pres]),
            "grade": str(r[c_grade]).strip(),
        })
    return out


def named_track(xlsx: Path, year: int, aliases: list[str]) -> list[dict]:
    """Extract one named storm by filtering the raw Name column directly.

    Robust to both workbook layouts (per-row names and group-level names), and
    immune to the carry-over artefacts that a whole-sheet parse can introduce.
    """
    df = load_sheet(xlsx, year)
    c_name = pick(df, "name")
    c_date = pick(df, "date")
    c_time = pick(df, "time")
    c_lat, c_lon = pick(df, "lat"), pick(df, "long")
    c_wind = pick(df, "maximum sustained")
    c_pres = pick(df, "central pressure")
    c_grade = pick(df, "grade")
    c_basin = pick(df, "basin")

    def clean(v):
        return str(v).strip().upper().replace("’", "").replace("'", "").strip()

    mask = df[c_name].map(clean).isin([a.upper() for a in aliases])
    sub = df[mask]
    recs = []
    for _, r in sub.iterrows():
        t = str(r[c_time]).strip()
        if t.endswith(".0"):
            t = t[:-2]
        if not t.isdigit():
            continue
        if pd.isna(r[c_date]):
            continue
        try:
            d = pd.to_datetime(str(r[c_date]).strip(), dayfirst=True).date()
        except (TypeError, ValueError):
            continue
        hh = int(t[:-2]) if len(t) > 2 else 0
        mm = int(t[-2:]) if len(t) > 2 else 0
        valid = datetime(d.year, d.month, d.day, tzinfo=UTC) + timedelta(hours=hh, minutes=mm)
        recs.append({
            "name": clean(r[c_name]), "year": year,
            "basin": str(r[c_basin]).strip().upper(),
            "valid_utc": valid.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "lat": num(r[c_lat]), "lon": num(r[c_lon]),
            "wind_kt": num(r[c_wind]), "pressure_hpa": num(r[c_pres]),
            "grade": str(r[c_grade]).strip(),
        })
    return recs


def cluster_window(recs: list[dict], max_span_days: int = 20) -> list[dict]:
    """Keep the contiguous lifecycle cluster around the median time.

    The whole-sheet carry parser can drift a storm's name into a neighbouring
    group on sheets that have no blank separator rows.  A cyclone's own track is
    the dense cluster around the median; anything further than ~20 days away is
    carry-over and is dropped.
    """
    if not recs:
        return recs
    parsed = sorted(
        (datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ"), r) for r in recs
    )
    # anchor on the densest calendar day: a cyclone's own track is the densest
    # cluster, carry-over rows are scattered
    counts = Counter(t.date() for t, _ in parsed)
    anchor = max(counts, key=lambda d: (counts[d], d))
    return [r for t, r in parsed if abs((t.date() - anchor).days) <= max_span_days]


def main() -> int:
    if not XLSX.is_file():
        print("ERROR: best-track workbook missing")
        return 1

    storms = defaultdict(lambda: {"records": [], "basin": None, "year": None})
    for year in range(2017, 2026):
        try:
            for r in extract(XLSX, year):
                s = storms[r["name"]]
                s["records"].append(r)
                s["basin"] = r["basin"]
                s["year"] = year
        except Exception as exc:  # noqa: BLE001
            print(f"  sheet {year}: {exc}")

    summary = []
    for name, s in storms.items():
        ws = [r["wind_kt"] for r in s["records"] if r["wind_kt"] is not None]
        times = sorted(r["valid_utc"] for r in s["records"])
        summary.append({
            "name": name,
            "year": s["year"],
            "basin": s["basin"],
            "records": len(s["records"]),
            "peak_wind_kt": max(ws) if ws else None,
            "min_pressure_hpa": min((r["pressure_hpa"] for r in s["records"] if r["pressure_hpa"]), default=None),
            "first_utc": times[0] if times else None,
            "last_utc": times[-1] if times else None,
            "excluded": name in EXCLUDE,
        })
    summary.sort(key=lambda x: (-(x["peak_wind_kt"] or 0), x["year"]))

    named = {}
    for key, year in NAMED.items():
        direct = named_track(XLSX, year, ALIASES[key])
        hits = direct if len(direct) >= 20 else cluster_window(
            [r for r in extract(XLSX, year) if r["name"] == key])
        times = sorted(r["valid_utc"] for r in hits)
        named[key] = {
            "year": year,
            "basin": hits[0]["basin"] if hits else None,
            "records": len(hits),
            "peak_wind_kt": max((r["wind_kt"] for r in hits if r["wind_kt"] is not None), default=None),
            "min_pressure_hpa": min((r["pressure_hpa"] for r in hits if r["pressure_hpa"]), default=None),
            "first_utc": times[0] if times else None,
            "last_utc": times[-1] if times else None,
            "extraction": "name_filter" if len(direct) >= 20 else "carry_cluster",
            "name_filter_records": len(direct),
            "name_filter_peak_kt": max((r["wind_kt"] for r in direct if r["wind_kt"] is not None), default=None),
        }

    payload = {
        "source": "IMD/RSMC New Delhi - Best Tracks Data (1982-2025), sheets 2017-2025",
        "wind_averaging": "3-minute sustained (IMD/RSMC standard)",
        "named_candidates": named,
        "storm_summary_2017_2025": summary,
    }
    (V3 / "p15e_0_storm_discovery.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("=== named candidates ===")
    for k, v in named.items():
        print(f"  {k:7s} {v['year']} {v['basin']} peak={v['peak_wind_kt']} kt records={v['records']} "
              f"{v['first_utc']} -> {v['last_utc']}")
    print(f"\n=== top storms 2017-2025 by peak (of {len(summary)}) ===")
    for s in summary[:26]:
        flag = " [already used]" if s["excluded"] else ""
        print(f"  {s['name']:10s} {s['year']} {s['basin']:4s} {s['peak_wind_kt']:5.0f} kt "
              f"n={s['records']:3d}{flag}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
