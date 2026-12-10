# -*- coding: utf-8 -*-
"""P1.5E-0 Phase 3 - intensity-balanced candidate granule selection.

Catalog only; nothing is downloaded.  For each shortlisted storm the catalog is
walked day by day, granule times are read from the provider filename, each
granule is matched to the nearest original IMD best-track fix, and a
lifecycle-spread / intensity-balanced subset is chosen with an explicit reason
per pick.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402
from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402
from vayumarg.satellite.solar_geometry import classify_daylight, solar_elevation_deg  # noqa: E402

V3 = REPO / "reports/v3"
PRODUCT = "3RIMG_L1C_SGP"
NAME_RE = re.compile(r"3RIMG_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_L1C_SGP_V01R00\.h5")
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}

TARGET_PER_STORM = 16
MAX_OFFSET_MIN = 180


def parse_ident(ident: str):
    m = NAME_RE.match(ident)
    if not m:
        return None
    dd, mon, yyyy, hhmm = m.groups()
    try:
        return datetime(int(yyyy), MONTHS[mon], int(dd), tzinfo=UTC) + timedelta(
            hours=int(hhmm[:2]), minutes=int(hhmm[2:]))
    except (KeyError, ValueError):
        return None


def offset_bin(minutes: float) -> str:
    if minutes <= 30:
        return "0-30min"
    if minutes <= 90:
        return "30-90min"
    if minutes <= 180:
        return "90-180min"
    return "over-180min"


def main() -> int:
    nt = json.loads((V3 / "p15e_0_named_tracks.json").read_text(encoding="utf-8"))
    probe = json.loads((V3 / "p15e_0_catalog_probe.json").read_text(encoding="utf-8"))
    client = MOSDACSearchClient()

    shortlist = [n for n in ("MEKUNU", "MAHA", "TEJ", "MOCHA", "VAYU", "HIKKA", "BULBUL")]
    out = {"product": PRODUCT, "target_per_storm": TARGET_PER_STORM, "storms": {}}

    for name in shortlist:
        info = nt.get(name)
        if not info or not info.get("first_utc"):
            out["storms"][name] = {"rejected": "no verified best track"}
            continue
        fixes = [datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
                 for r in info["track"]]
        winds = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["wind_kt"]
                 for r in info["track"]}
        lat_of = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["lat"]
                  for r in info["track"]}
        lon_of = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["lon"]
                  for r in info["track"]}
        first = datetime.strptime(info["first_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        last = datetime.strptime(info["last_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)

        # walk the catalog day by day so the count cap cannot hide a whole day
        found = {}
        day = first.date()
        while day <= last.date():
            try:
                res = client.search(PRODUCT, day.isoformat(), day.isoformat(), count=100)
            except Exception as exc:  # noqa: BLE001
                print(f"  {name} {day}: {exc}")
                day += timedelta(days=1)
                continue
            # the catalog publishes size per query, not per granule: record the
            # day mean as an explicit ESTIMATE, never as a measured size
            day_mean = (res.total_size_mb / res.total_results) if res.total_results else None
            for g in res.entries:
                t = parse_ident(g.identifier)
                if t is None:
                    continue
                found[g.identifier] = {"gId": g.record_id, "identifier": g.identifier,
                                       "utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                       "size_mb_estimate": round(day_mean, 2) if day_mean else None}
            day += timedelta(days=1)

        cands = []
        for ident, g in found.items():
            t = datetime.strptime(g["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
            nearest = min(fixes, key=lambda f: abs((f - t).total_seconds()))
            dt_min = abs((nearest - t).total_seconds()) / 60.0
            if dt_min > MAX_OFFSET_MIN:
                continue
            w = winds.get(nearest)
            fix_lat = lat_of.get(nearest)
            fix_lon = lon_of.get(nearest)
            # NOAA solar geometry at the storm-centre position; a missing position
            # yields "unknown" and is NEVER counted as night
            elev = None
            if fix_lat is not None and fix_lon is not None:
                elev = round(solar_elevation_deg(fix_lat, fix_lon, t), 2)
            daylight = classify_daylight(elev)
            span_s = max(1.0, (last - first).total_seconds())
            frac = (t - first).total_seconds() / span_s
            phase = ("early" if frac < 0.25 else "intensifying" if frac < 0.55
                     else "peak" if frac < 0.8 else "weakening")
            cands.append({**g, "nearest_fix_utc": nearest.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "offset_minutes": round(dt_min, 1), "offset_bin": offset_bin(dt_min),
                          "imd_wind_kt": w, "imd_category": imd_category_name(w),
                          "imd_lat": fix_lat, "imd_lon": fix_lon,
                          "position_source": "IMD/RSMC best-track fix " + nearest.strftime("%Y-%m-%dT%H:%MZ"),
                          "solar_elevation_deg": elev, "daylight": daylight,
                          "lifecycle_phase": phase})
        cands.sort(key=lambda c: c["utc"])

        # lifecycle spread: bucket the storm's own timeline into slots and take the
        # best-offset granule per slot, then top up by intensity coverage
        n_slots = min(TARGET_PER_STORM, len(cands))
        slots = {}
        for c in cands:
            frac = (datetime.strptime(c["utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
                    - first).total_seconds() / max(1.0, (last - first).total_seconds())
            key = min(n_slots - 1, int(frac * n_slots))
            if key not in slots or c["offset_minutes"] < slots[key]["offset_minutes"]:
                slots[key] = c
        picked = list(slots.values())

        # top up to target, actively balancing daylight classes: pick the
        # currently rarest class first, then highest intensity, then closest offset
        while len(picked) < TARGET_PER_STORM:
            counts = {cls: sum(1 for x in picked if x["daylight"] == cls)
                      for cls in ("day", "twilight", "night")}
            rarest = min(counts, key=lambda cls: counts[cls])
            rest = [c for c in cands if c["identifier"] not in {p["identifier"] for p in picked}]
            if not rest:
                break
            pool = [c for c in rest if c["daylight"] == rarest] or rest
            pool.sort(key=lambda c: (-(c["imd_wind_kt"] or 0), c["offset_minutes"]))
            picked.append(pool[0])
        picked.sort(key=lambda c: c["utc"])

        for p in picked:
            w = p["imd_wind_kt"]
            reasons = []
            if w is not None and w >= 90:
                reasons.append("extremely-severe intensity sample")
            elif w is not None and w >= 64:
                reasons.append("very-severe intensity sample")
            elif w is not None and w >= 48:
                reasons.append("severe intensity sample")
            if p["offset_minutes"] <= 30:
                reasons.append("closest available time association")
            p["selection_reason"] = "; ".join(reasons) or "lifecycle spread"

        out["storms"][name] = {
            "canonical_identity": name,
            "product": PRODUCT,
            "satellite": "INSAT-3DR",
            "basin": info["basin"], "year": info["year"], "peak_wind_kt": info["peak_wind_kt"],
            "best_track_records": len(info["track"]),
            "daylight_counts": dict(Counter(p["daylight"] for p in picked)),
            "lifecycle_phases": dict(Counter(p["lifecycle_phase"] for p in picked)),
            "catalog_granules_in_window": len(found),
            "granules_within_180min_of_a_fix": len(cands),
            "selected": picked,
        }
        ws = [p["imd_wind_kt"] for p in picked if p["imd_wind_kt"] is not None]
        print(f"{name:7s} {info['basin']} peak {info['peak_wind_kt']:.0f}kt | catalog {len(found)} | "
              f"pairable {len(cands)} | selected {len(picked)} | wind range "
              f"{min(ws) if ws else '-'}..{max(ws) if ws else '-'} kt")

    total = sum(len(v.get("selected", [])) for v in out["storms"].values())
    out["total_selected"] = total
    (V3 / "p15e_0_candidate_granules.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"\ntotal selected: {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
