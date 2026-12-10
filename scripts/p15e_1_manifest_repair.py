# -*- coding: utf-8 -*-
"""P1.5E-1 Phase 0 - repair the preregistered manifest.

Four narrowly justified replacements, all inside the approved seven-storm scope:

  1-2. the two BULBUL granules that are literally the same source scene as MAHA
       (the two cyclones coexisted in Nov 2019) - replaced so no source scene
       crosses folds;
  3-4. the TEJ and VAYU granules whose nearest IMD fix carries no position, so
       solar geometry cannot be computed - replaced with time-matched
       alternatives that have a position.

Nothing else in the manifest is touched.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))
from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402
from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402
from vayumarg.satellite.solar_geometry import classify_daylight, solar_elevation_deg  # noqa: E402

PRODUCT = "3RIMG_L1C_SGP"
OLD = V3 / "p15e_0_candidate_granules.json"
NEW = V3 / "p15e_1_frozen_manifest.json"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def offset_bin(m):
    return ("0-30min" if m <= 30 else "30-90min" if m <= 90
            else "90-180min" if m <= 180 else "over-180min")


def main() -> int:
    old = load(OLD)
    nt = load(V3 / "p15e_0_named_tracks.json")
    client = MOSDACSearchClient()

    selected = {k: {p["identifier"] for p in v["selected"]} for k, v in old["storms"].items()}
    all_selected = set().union(*selected.values())

    # --- the four records to replace, with the reason
    replace = {
        "BULBUL": ["3RIMG_05NOV2019_2358_L1C_SGP_V01R00.h5",
                   "3RIMG_06NOV2019_2358_L1C_SGP_V01R00.h5"],
        "TEJ": ["3RIMG_24OCT2023_1458_L1C_SGP_V01R00.h5"],
        "VAYU": ["3RIMG_17JUN2019_1758_L1C_SGP_V01R00.h5"],
    }
    reasons = {
        "BULBUL": "source scene shared with MAHA (coexisting cyclones, Nov 2019)",
        "TEJ": "nearest IMD fix has no position, so solar geometry is unknown",
        "VAYU": "nearest IMD fix has no position, so solar geometry is unknown",
    }

    pool = {}          # storm -> list of candidate dicts
    for storm in replace:
        info = nt[storm]
        first = datetime.strptime(info["first_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        last = datetime.strptime(info["last_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        fixes = [datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
                 for r in info["track"]]
        winds = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["wind_kt"]
                 for r in info["track"]}
        lats = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["lat"]
                for r in info["track"]}
        lons = {datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC): r["lon"]
                for r in info["track"]}
        found = {}
        day = first.date()
        while day <= last.date():
            try:
                res = client.search(PRODUCT, day.isoformat(), day.isoformat(), count=100)
            except Exception as exc:  # noqa: BLE001
                print(f"  {storm} {day}: {exc}")
                day += timedelta(days=1)
                continue
            mean = (res.total_size_mb / res.total_results) if res.total_results else None
            for g in res.entries:
                found[g.identifier] = {"gId": g.record_id, "identifier": g.identifier,
                                       "size_mb_estimate": round(mean, 2) if mean else None}
            day += timedelta(days=1)

        cands = []
        for ident, g in found.items():
            if ident in all_selected:
                continue
            # parse acquisition time from the filename
            import re
            m = re.match(r"3RIMG_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_L1C_SGP_V01R00\.h5", ident)
            if not m:
                continue
            mon = {x: i for i, x in enumerate(
                ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}[m.group(2)]
            t = datetime(int(m.group(3)), mon, int(m.group(1)), tzinfo=UTC) + timedelta(
                hours=int(m.group(4)[:2]), minutes=int(m.group(4)[2:]))
            nearest = min(fixes, key=lambda f: abs((f - t).total_seconds()))
            dt = abs((nearest - t).total_seconds()) / 60.0
            if dt > 180:
                continue
            w = winds.get(nearest)
            la, lo = lats.get(nearest), lons.get(nearest)
            elev = round(solar_elevation_deg(la, lo, t), 2) if la is not None and lo is not None else None
            cands.append({**g, "utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "nearest_fix_utc": nearest.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "offset_minutes": round(dt, 1), "offset_bin": offset_bin(dt),
                          "imd_wind_kt": w, "imd_category": imd_category_name(w),
                          "imd_lat": la, "imd_lon": lo,
                          "position_source": "IMD/RSMC best-track fix " + nearest.strftime("%Y-%m-%dT%H:%MZ"),
                          "solar_elevation_deg": elev, "daylight": classify_daylight(elev)})
        pool[storm] = cands

    # --- choose replacements
    changes = []
    for storm, idents in replace.items():
        for ident in idents:
            old_rec = next(p for p in old["storms"][storm]["selected"] if p["identifier"] == ident)
            phase = old_rec["lifecycle_phase"]
            wind = old_rec["imd_wind_kt"]
            cands = pool[storm]
            # same lifecycle phase, prefer a known position, then closest in wind and time
            def score(c):
                phase_ok = 0 if c["utc"][:10] == old_rec["utc"][:10] else 1
                pos_ok = 0 if c["imd_lat"] is not None else 1
                dw = abs((c["imd_wind_kt"] or 0) - (wind or 0))
                return (phase_ok, pos_ok, dw, c["offset_minutes"])
            cands = sorted(cands, key=score)
            pick = cands[0]
            changes.append({
                "storm": storm, "removed": ident, "added": pick["identifier"],
                "reason": reasons[storm],
                "removed_daylight": old_rec["daylight"], "added_daylight": pick["daylight"],
                "removed_wind_kt": wind, "added_wind_kt": pick["imd_wind_kt"],
                "removed_phase": phase, "added_phase": None,
                "added_gId": pick["gId"], "added_utc": pick["utc"],
                "added_nearest_fix_utc": pick["nearest_fix_utc"],
                "added_offset_minutes": pick["offset_minutes"],
                "added_solar_elevation_deg": pick["solar_elevation_deg"],
                "added_size_mb_estimate": pick["size_mb_estimate"],
            })

    # --- apply and freeze
    drop = {(c["storm"], c["removed"]) for c in changes}
    add = {(c["storm"], c["added"]): c for c in changes}
    new = json.loads(json.dumps(old))
    for storm in new["storms"]:
        keep = [p for p in new["storms"][storm]["selected"] if (storm, p["identifier"]) not in drop]
        for c in changes:
            if c["storm"] != storm:
                continue
            src = next(x for x in pool[storm] if x["identifier"] == c["added"])
            keep.append({**src, "lifecycle_phase": c["added_phase"] or "replacement",
                         "selection_reason": "Phase-0 repair: " + c["reason"]})
        keep.sort(key=lambda p: p["utc"])
        new["storms"][storm]["selected"] = keep
        new["storms"][storm]["daylight_counts"] = dict(Counter(p["daylight"] for p in keep))

    ids = [p["identifier"] for v in new["storms"].values() for p in v["selected"]]
    payload = {
        "manifest_version": "p15e_1_frozen",
        "supersedes": "p15e_0_candidate_granules.json (P1.5E-0R)",
        "product": PRODUCT, "satellite": "INSAT-3DR",
        "storms": new["storms"],
        "total_selected": len(ids),
        "unique_identifiers": len(set(ids)),
        "changes": changes,
        "duplicate_identifiers": [i for i, n in Counter(ids).items() if n > 1],
    }
    NEW.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"records {len(ids)} | unique {len(set(ids))} | dupes {payload['duplicate_identifiers']}")
    for c in changes:
        print(f"  {c['storm']}: {c['removed']} -> {c['added']}")
        print(f"      {c['reason']} | wind {c['removed_wind_kt']}->{c['added_wind_kt']} kt | "
              f"daylight {c['removed_daylight']}->{c['added_daylight']} | dt {c['added_offset_minutes']} min")
    return 0


if __name__ == "__main__":
    sys.exit(main())
