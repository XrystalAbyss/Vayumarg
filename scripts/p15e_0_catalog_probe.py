# -*- coding: utf-8 -*-
"""P1.5E-0 Phase 2 - anonymous MOSDAC catalog discovery for candidate storms.

No HDF5 is downloaded: this queries the catalog only and records provider
granule identity, exact filename, UTC time, reported size and duplicate status.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402

V3 = REPO / "reports/v3"
PRODUCT = "3RIMG_L1C_SGP"          # INSAT-3DR L1C SGP; coverage from 2016-10-03
PRODUCT_START = "2016-10-03"


def main() -> int:
    nt = json.loads((V3 / "p15e_0_named_tracks.json").read_text(encoding="utf-8"))
    disc = json.loads((V3 / "p15e_0_storm_discovery.json").read_text(encoding="utf-8"))
    pool = [s for s in disc["storm_summary_2017_2025"]
            if not s["excluded"] and (s["peak_wind_kt"] or 0) >= 60]
    order = [n for n in ("MEKUNU", "MAHA", "TEJ", "MOCHA")]
    seen = set(order)
    for s in pool:
        if s["name"] not in seen:
            order.append(s["name"])
        if len(order) >= 8:
            break

    meta = {}
    for s in disc["storm_summary_2017_2025"]:
        meta[s["name"]] = dict(s)
    for k, v in nt.items():                       # verified named-storm windows win
        meta[k] = {**meta.get(k, {}), "name": k, "year": v["year"], "basin": v["basin"],
                   "peak_wind_kt": max(v["peak_wind_kt"] or 0, meta.get(k, {}).get("peak_wind_kt") or 0),
                   "first_utc": v["first_utc"], "last_utc": v["last_utc"]}
    client = MOSDACSearchClient()
    out = {"product": PRODUCT, "product_coverage_start": PRODUCT_START, "storms": {}}

    from datetime import datetime as _dt
    for name in order:
        m = meta[name]
        first, last = m["first_utc"], m["last_utc"]
        # reject windows that are clearly parser bleed rather than a cyclone lifecycle
        try:
            span = (_dt.strptime(last, "%Y-%m-%dT%H:%M:%SZ") - _dt.strptime(first, "%Y-%m-%dT%H:%M:%SZ")).days
        except ValueError:
            span = 999
        if span > 20:
            out["storms"][name] = {"rejected": f"implausible lifecycle window ({span} d) - parser bleed", "window": [first, last]}
            print(f"{name}: REJECTED (window {span} d)")
            continue
        if first < PRODUCT_START:
            out["storms"][name] = {"rejected": "pre-dates INSAT-3DR coverage", "first_utc": first}
            print(f"{name}: REJECTED (pre-dates {PRODUCT_START})")
            continue
        s, e = first[:10], last[:10]
        try:
            res = client.search(PRODUCT, s, e, count=100)
        except Exception as exc:  # noqa: BLE001
            out["storms"][name] = {"error": str(exc)}
            print(f"{name}: ERROR {exc}")
            continue
        entries = [
            {"gId": g.record_id, "identifier": g.identifier,
             "size_mb": getattr(g, "file_size_mb", None)}
            for g in res.entries
        ]
        ids = [x["identifier"] for x in entries]
        out["storms"][name] = {
            "basin": m["basin"], "year": m["year"], "peak_wind_kt": m["peak_wind_kt"],
            "window": [s, e], "catalog_results": res.total_results,
            "total_size_mb": res.total_size_mb,
            "unique_identifiers": len(set(ids)),
            "duplicates": len(ids) - len(set(ids)),
            "granules": entries,
        }
        print(f"{name:8s} {m['basin']} {m['year']} peak={m['peak_wind_kt']:.0f}kt | "
              f"catalog {res.total_results} granules, {len(set(ids))} unique, "
              f"{res.total_size_mb:.1f} MB, window {s}..{e}")

    (V3 / "p15e_0_catalog_probe.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("\nwrote p15e_0_catalog_probe.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
