# -*- coding: utf-8 -*-
"""P1.5E-0R Gate 3 - authoritative storm identity and basin ledger.

Basin is assigned from the official IMD storm identity and then cross-checked
against the geographic track evidence (Arabian Sea systems track west of the
Indian subcontinent, roughly 55-78 E; Bay of Bengal systems east, roughly 78-95 E).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))
from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402

# Authoritative IMD/RSMC identities (P1.5B/P1.5D-A verified archive)
EXISTING_BASIN = {
    "OCKHI": "AS", "TITLI": "BOB", "KYARR": "AS",
    "TAUKTAE": "AS", "GATI": "AS", "NIVAR": "BOB", "MANDOUS": "BOB",
    "HAMOON": "BOB", "MIDHILI": "BOB", "DANA": "BOB", "FENGAL": "BOB",
}
PROPOSED_BASIN = {
    "MEKUNU": "AS", "MAHA": "AS", "TEJ": "AS", "MOCHA": "BOB",
    "VAYU": "AS", "HIKKA": "AS", "BULBUL": "BOB",
}
ALIASES = {"KYAAR": "KYARR", "HIKAA": "HIKKA", "HIKKA": "HIKKA"}


def main() -> int:
    nt = json.loads((V3 / "p15e_0_named_tracks.json").read_text(encoding="utf-8"))
    # P1.5B storms carry their IMD tracks in the P1.5C ledger
    c_imd = json.loads((V3 / "p15c_imd_best_track.json").read_text(encoding="utf-8"))
    for k, v in c_imd.items():
        nt.setdefault(k, {"track": v.get("records", []), "basin": None, "peak_wind_kt": None})
    led = {}
    problems = []

    for name, basin in {**EXISTING_BASIN, **PROPOSED_BASIN}.items():
        src = "P1.5B/P1.5D-A verified archive" if name in EXISTING_BASIN else "P1.5E-0 named tracks"
        rec = {"canonical": ALIASES.get(name, name), "basin_official": basin,
               "source": src, "aliases": [a for a, c in ALIASES.items() if c == ALIASES.get(name, name)]}
        track = nt.get(name, {}).get("track")
        if track:
            lons = [r["lon"] for r in track if r.get("lon") is not None]
            lats = [r["lat"] for r in track if r.get("lat") is not None]
            mean_lon = round(sum(lons) / len(lons), 2) if lons else None
            mean_lat = round(sum(lats) / len(lats), 2) if lats else None
            # geographic cross-check: AS tracks stay west of ~78 E
            geo = "AS" if (mean_lon is not None and mean_lon < 78.0) else (
                "BOB" if mean_lon is not None else "unknown")
            rec.update({"mean_lon": mean_lon, "mean_lat": mean_lat,
                        "basin_from_track": geo,
                        "track_points": len(track),
                        "peak_wind_kt": max((r.get("wind_kt", r.get("wind_kt_imd_3min")) for r in track
                                   if r.get("wind_kt", r.get("wind_kt_imd_3min")) is not None), default=None)})
            if geo != "unknown" and geo != basin:
                problems.append(f"{name}: official {basin} vs track-derived {geo} (mean lon {mean_lon})")
        led[name] = rec

    # existing-population basin recount from the reconciliation rows
    rec = json.loads((V3 / "p15e_0_partition_reconciliation.json").read_text(encoding="utf-8"))
    raw_basin = Counter(r["basin"] for r in rec["rows"])
    qual_basin = Counter(r["basin"] for r in rec["rows"] if r["qualified"])
    part_basin = {}
    for lbl in ("training", "validation", "held-out"):
        rows = [r for r in rec["rows"] if r["role"] == {
            "training": "candidate_train", "validation": "candidate_val",
            "held-out": "candidate_test"}[lbl]]
        part_basin[lbl] = {"raw": dict(Counter(r["basin"] for r in rows)),
                           "qualified": dict(Counter(r["basin"] for r in rows if r["qualified"]))}

    payload = {
        "identity_source": "IMD/RSMC New Delhi best-track archive (authoritative)",
        "basin_rule": "official identity; cross-checked by mean track longitude (AS < 78 E)",
        "storms": led,
        "discrepancies": problems,
        "existing_population_basins": {
            "raw": dict(raw_basin), "qualified": dict(qual_basin),
            "by_partition": part_basin,
        },
        "corrections_vs_p15d_a": [
            "KYARR/KYAAR was recorded as BOB in the P1.5D-A audit; the official IMD "
            "archive places it in the Arabian Sea. Its 20 observations move AS-ward: "
            "held-out raw becomes 68 AS / 34 BOB (was 48/54)."
        ],
    }
    (V3 / "p15e_0r_storm_identity.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("discrepancies:", problems or "none")
    print("existing raw basins:", dict(raw_basin))
    print("existing qualified basins:", dict(qual_basin))
    for k, v in part_basin.items():
        print(f"  {k}: raw {v['raw']} qualified {v['qualified']}")
    for n in ("KYARR", "TEJ", "MOCHA", "HIKKA"):
        if n in led:
            print(f"  {n}: {led[n]['basin_official']} (track {led[n].get('basin_from_track')}, "
                  f"mean lon {led[n].get('mean_lon')}) peak {led[n].get('peak_wind_kt')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
