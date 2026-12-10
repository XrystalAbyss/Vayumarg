# -*- coding: utf-8 -*-
"""P1.5E-0 Gate 0 - reconcile the partition denominators.

The P1.5C QA ledger predates the P1.5D-A label-timing work and carries no
``daytime`` or ``label_offset_bin`` fields.  Partition summaries built from it
therefore counted only the 42 newly acquired held-out granules and silently
dropped Ockhi, Titli and Kyarr (60 P1.5B rows).

This script derives the missing fields (solar elevation -> day/night, best-track
dt -> offset bin) without altering any historical ledger, and emits a fully
reconciled table with an explicit denominator for every cell.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402

PROV = V3 / "p15d_a_provenance_freeze.json"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def offset_bin(minutes: float) -> str:
    if minutes <= 30:
        return "0-30min"
    if minutes <= 90:
        return "30-90min"
    if minutes <= 180:
        return "90-180min"
    return "over-180min"


def solar_elevation_deg(lat: float, lon: float, when: datetime) -> float:
    n = when.timetuple().tm_yday
    dec = math.radians(23.45) * math.sin(math.radians(360.0 / 365.0 * (284 + n)))
    lst = when.hour + when.minute / 60.0 + lon / 15.0
    h = math.radians(15.0 * (lst - 12.0))
    lat_r = math.radians(lat)
    cos_z = math.sin(lat_r) * math.sin(dec) + math.cos(lat_r) * math.cos(dec) * math.cos(h)
    return math.degrees(math.asin(max(-1.0, min(1.0, cos_z))))


def parse_utc(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def main() -> int:
    prov = load(PROV)
    role = {s["storm"]: s["historical_role"] for s in prov["storms"]}
    basin_fb = {"OCKHI": "AS", "TITLI": "BOB", "KYARR": "AS"}
    # the P1.5D selection ledger carries the authoritative basin for the 8 new storms
    _sel = load(V3 / "p15d_storm_selection_ledger.json")
    sel_basin = {k: (v.get("basin") or ["UNKNOWN"])[0] for k, v in _sel.items()}

    # ---- gather both eras, deriving the fields the P1.5C ledger lacks
    rows = []
    for src, qa_name, lab_name, crop_name in (
        ("P1.5B", "p15c_granule_quality_ledger.json", "p15c_besttrack_labels.json", "p15c_crop_provenance.json"),
        ("P1.5D-A", "p15d_a_granule_quality_ledger.json", "p15d_a_besttrack_labels.json", "p15d_a_crop_provenance.json"),
    ):
        qa = load(V3 / qa_name)
        labs = {r["identifier"]: r for r in load(V3 / lab_name)}
        crops = {r["identifier"]: r for r in load(V3 / crop_name)}
        for q in qa:
            ident = q["identifier"]
            l = labs.get(ident, {})
            imd = l.get("imd", l.get("imd_primary", {}))
            crop = crops.get(ident, {})
            when = parse_utc(q["acquisition_utc"])

            dt = imd.get("dt_seconds")
            off_min = (abs(dt) / 60.0) if dt is not None else q.get("label_offset_minutes")
            off_bin = offset_bin(off_min) if off_min is not None else q.get("label_offset_bin")

            lat = crop.get("actual_center_lat")
            lon = crop.get("actual_center_lon")
            if q.get("daytime") is None and lat is not None and lon is not None:
                elev = solar_elevation_deg(lat, lon, when)
                daytime = elev > 0.0
            else:
                daytime = q.get("daytime")

            storm = q["storm"]
            rows.append({
                "identifier": ident,
                "storm": storm,
                "source": src,
                "role": role.get(storm, "unassigned"),
                "qualified": bool(q.get("four_channel_ok")),
                "status": q.get("status"),
                "wind_kt": imd.get("wind_kt", imd.get("wind_kt_imd_3min")),
                "wind_category": imd_category_name(imd.get("wind_kt", imd.get("wind_kt_imd_3min"))),
                "label_offset_minutes": off_min,
                "label_offset_bin": off_bin,
                "daytime": daytime,
                "basin": sel_basin.get(storm) or basin_fb.get(storm, "unknown"),
            })

    def table(sub, label):
        n = len(sub)
        q = [r for r in sub if r["qualified"]]
        return {
            "denominator": label,
            "raw_observations": n,
            "qualified_observations": len(q),
            "raw_label_offset_bins": dict(Counter(r["label_offset_bin"] for r in sub if r["label_offset_bin"])),
            "qualified_label_offset_bins": dict(Counter(r["label_offset_bin"] for r in q if r["label_offset_bin"])),
            "raw_day_night": {"day": sum(1 for r in sub if r["daytime"] is True),
                              "night": sum(1 for r in sub if r["daytime"] is False),
                              "unknown": sum(1 for r in sub if r["daytime"] is None)},
            "qualified_day_night": {"day": sum(1 for r in q if r["daytime"] is True),
                                    "night": sum(1 for r in q if r["daytime"] is False),
                                    "unknown": sum(1 for r in q if r["daytime"] is None)},
            "raw_basins": dict(Counter(r["basin"] for r in sub)),
            "qualified_basins": dict(Counter(r["basin"] for r in q)),
            "raw_wind_categories": dict(Counter(r["wind_category"] for r in sub)),
            "qualified_wind_categories": dict(Counter(r["wind_category"] for r in q)),
        }

    parts = {}
    for grp, label in (("candidate_train", "training"), ("candidate_val", "validation"),
                       ("candidate_test", "held-out"), ("development_only", "development")):
        sub = [r for r in rows if r["role"] == grp]
        parts[label] = table(sub, f"{label} ({len(sub)} raw)")
        parts[label]["storms"] = sorted({r["storm"] for r in sub})

    all_tbl = table(rows, f"combined ({len(rows)} raw)")

    payload = {
        "denominator_note": (
            "Every cell states its denominator. P1.5B rows had no daytime/offset fields in the "
            "P1.5C ledger; they are derived here (solar elevation at the crop centre; best-track "
            "dt_seconds) without modifying any historical ledger. Previously the held-out "
            "label-offset and day/night tables summed to 42, counting only Tauktae/Gati/Dana and "
            "silently excluding Ockhi, Titli and Kyarr."
        ),
        "combined": all_tbl,
        "partitions": parts,
        "rows": rows,
    }
    (V3 / "p15e_0_partition_reconciliation.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("combined:", all_tbl["raw_observations"], "raw /", all_tbl["qualified_observations"], "qualified")
    print("  raw day/night:", all_tbl["raw_day_night"])
    print("  qual day/night:", all_tbl["qualified_day_night"])
    for label, t in parts.items():
        print(f"{label}: raw {t['raw_observations']} qual {t['qualified_observations']} | "
              f"raw bins {sum(t['raw_label_offset_bins'].values())} qual bins {sum(t['qualified_label_offset_bins'].values())} | "
              f"raw d/n {t['raw_day_night']['day']}/{t['raw_day_night']['night']} "
              f"qual d/n {t['qualified_day_night']['day']}/{t['qualified_day_night']['night']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
