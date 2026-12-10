# -*- coding: utf-8 -*-
"""P1.5D Phase 3 - label-first satellite selection for candidate cyclones.

Searches the official MOSDAC catalog (metadata only - no download) over each
storm's IMD track window, pairs every available granule with the nearest IMD
best-track fix, and selects a deterministic, lifecycle-spanning set.
"""
from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402
from vayumarg.satellite.insat_l1c import classify_label, label_timing_bin  # noqa: E402

OUT = REPO / "reports/v3"
STORMS = json.loads((OUT / "p15d_storm_selection_ledger.json").read_text(encoding="utf-8"))
TARGET_PER_STORM = 14
MAX_LABEL_OFFSET_MIN = 180.0


def track_times(storm):
    return [
        (datetime.strptime(r["valid_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC), r)
        for r in storm["track"]
        if r.get("lat") is not None
    ]


def nearest(track, t):
    return min(track, key=lambda x: abs((x[0] - t).total_seconds()))


def approx_local_solar_time(t, lon):
    return (t.hour + t.minute / 60.0 + lon / 15.0) % 24


def select_lifecycle(candidates: list[dict], t0: datetime, t1: datetime, n: int) -> list[dict]:
    """Deterministically pick granules spread evenly across a storm's lifecycle.

    The storm window is divided into ``n`` equal time slots; the unused candidate
    closest to each slot centre is selected.  Fully deterministic for a given
    input ordering.
    """
    span = max((t1 - t0).total_seconds(), 1.0)
    selected, used = [], set()
    for k in range(n):
        centre = t0 + timedelta(seconds=span * k / max(n - 1, 1))
        pool = [c for c in candidates if c["identifier"] not in used]
        if not pool:
            break
        best = min(
            pool,
            key=lambda c: abs(
                (
                    datetime.strptime(c["acquisition_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
                    - centre
                ).total_seconds()
            ),
        )
        used.add(best["identifier"])
        best["selection_reason"] = f"lifecycle slot {k + 1}/{n}"
        selected.append(best)
    selected.sort(key=lambda c: c["acquisition_utc"])
    return selected


def search_all(client, start_date: str, end_date: str, page: int = 100):
    """Page through the whole catalog window (the API caps `count` well below 2000)."""
    out, total, idx = [], 0, 1
    while idx <= 5000:
        s = client.search("3RIMG_L1C_SGP", start_date, end_date, count=page, start_index=idx)
        total = s.total_results
        if not s.entries:
            break
        out.extend(s.entries)
        if len(out) >= total:
            break
        idx += page
    return out, total


def main() -> int:
    client = MOSDACSearchClient()
    manifest = {"product_dataset_id": "3RIMG_L1C_SGP", "storms": {}}
    for name, storm in STORMS.items():
        if storm["status"] != "FOUND":
            manifest["storms"][name] = {"status": "TRACK_NOT_FOUND"}
            continue
        first = datetime.strptime(storm["first_utc"][:10], "%Y-%m-%d").date()
        last = datetime.strptime(storm["last_utc"][:10], "%Y-%m-%d").date()
        entries, total = search_all(client, first.isoformat(), (last + timedelta(days=1)).isoformat())
        track = track_times(storm)
        candidates = []
        for e in entries:
            try:
                t = datetime.strptime(e.product_date_utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
            except (ValueError, TypeError):
                continue
            (tt, rec) = nearest(track, t)
            dt_min = abs((tt - t).total_seconds()) / 60.0
            if dt_min > MAX_LABEL_OFFSET_MIN:
                continue
            candidates.append(
                {
                    "identifier": e.identifier,
                    "gId": e.record_id,
                    "acquisition_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "nearest_imd_valid_utc": tt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "offset_minutes": round(dt_min, 1),
                    "offset_bin": label_timing_bin(dt_min * 60.0),
                    "label_class": classify_label(dt_min * 60.0, "direct", rec.get("wind_kt")),
                    "imd_wind_kt_3min": rec.get("wind_kt"),
                    "imd_grade": rec.get("grade"),
                    "storm_lat": rec.get("lat"),
                    "storm_lon": rec.get("lon"),
                    "approx_local_solar_time_h": round(approx_local_solar_time(t, rec.get("lon") or 80.0), 1),
                }
            )
        # deterministic lifecycle selection: divide the storm into equal time slots
        # and take the candidate closest to each slot centre.
        t0 = datetime.strptime(storm["first_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        t1 = datetime.strptime(storm["last_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        span = max((t1 - t0).total_seconds(), 1.0)
        selected, used = [], set()
        for k in range(TARGET_PER_STORM):
            centre = t0 + timedelta(seconds=span * k / max(TARGET_PER_STORM - 1, 1))
            pool = [c for c in candidates if c["identifier"] not in used]
            if not pool:
                break
            best = min(pool, key=lambda c: abs(
                (datetime.strptime(c["acquisition_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC) - centre).total_seconds()
            ))
            used.add(best["identifier"])
            best["selection_reason"] = f"lifecycle slot {k + 1}/{TARGET_PER_STORM} of {name}"
            selected.append(best)
        selected.sort(key=lambda c: c["acquisition_utc"])
        manifest["storms"][name] = {
            "status": "SELECTED",
            "basin": storm["basin"],
            "peak_wind_kt": storm["peak_wind_kt"],
            "imd_records": storm["records"],
            "catalog_total_in_window": total,
            "catalog_label_pairable": len(candidates),
            "selected_count": len(selected),
            "selected": selected,
        }
        winds = [c["imd_wind_kt_3min"] for c in selected if c["imd_wind_kt_3min"] is not None]
        print(
            f"{name:9s} catalog={total:5d} pairable={len(candidates):4d} "
            f"selected={len(selected):2d} wind={min(winds) if winds else '-'}..{max(winds) if winds else '-'} kt"
        )

    (OUT / "p15d_candidate_granule_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total = sum(s.get("selected_count", 0) for s in manifest["storms"].values())
    print(f"\ntotal selected acquisitions: {total}")
    print("wrote", OUT / "p15d_candidate_granule_manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
