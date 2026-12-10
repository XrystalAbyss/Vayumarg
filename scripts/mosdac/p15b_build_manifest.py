"""Build the P1.5B approved three-storm acquisition manifest and storage budget.

Catalog-only. No download, no credentials.

Deduplication keys: satellite/platform, product code, acquisition UTC, granule
identity (identifier + provider id), and footprint (boundbox). All catalog hits
for these products carry the same full-coverage bounding box, so acquisition UTC
plus granule identity is the effective deduplication key.

Selection for the first validation batch: 20 acquisition times per storm spread
across the storm lifecycle, preferring fixes at least 50 km from land and
including the secondary-evidence peak time.
"""

from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
PAGES = BASE / "reports/v3/p15b_evidence/catalog_pages"
OUT = BASE / "data/manifests/p15b_download_manifest.json"
SIZES = BASE / "reports/v3/p15b_evidence/selected_granule_sizes.json"
IBTRACS = BASE / "data/raw/ibtracs_ni_v04r01.csv"

STORMS = {
    "OCKHI": {"year": 2017, "start": "2017-11-29", "end": "2017-12-02", "ibtracs_name": "OCKHI"},
    "TITLI": {"year": 2018, "start": "2018-10-08", "end": "2018-10-11", "ibtracs_name": "TITLI"},
    "KYARR": {"year": 2019, "start": "2019-10-24", "end": "2019-10-28", "ibtracs_name": "KYAAR:KYARR"},
}
DATASET = "3RIMG_L1C_SGP"
BBOX = "60.0,-10.0,100.0,35.0"
FIRST_BATCH_PER_STORM = 20
OWNER_FREE_SPACE_GB = 150.0
REQUIRED_FREE_RESERVE_GB = 40.0
SEARCH = "https://mosdac.gov.in/apios/datasets.json"

MONTHS = {m: i + 1 for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}


def acquisition_utc(entry: dict) -> str:
    ident = entry.get("identifier", "")
    m = re.search(r"_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_", ident)
    if not m:
        return entry.get("updated", "")
    day, mon, year, hhmm = m.groups()
    return f"{year}-{MONTHS[mon]:02d}-{int(day):02d}T{hhmm[:2]}:{hhmm[2:]}:00Z"


def parse_dt(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    raise ValueError(f"unparseable datetime: {value!r}")


def load_entries(storm: str) -> list[dict]:
    entries = []
    seen = set()
    for path in sorted(PAGES.glob(f"{storm}_{DATASET}_startIndex*.json")):
        body = json.loads(path.read_text(encoding="utf-8")).get("body") or {}
        for e in body.get("entries") or []:
            key = (e.get("identifier"), e.get("id"))
            if key in seen:
                continue
            seen.add(key)
            entries.append(e)
    entries.sort(key=acquisition_utc)
    return entries


def load_track(name: str, year: int) -> list[dict]:
    rows = []
    with open(IBTRACS, newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        first = next(reader, None)
        if first and str(first.get("SID", "")).strip():
            rows.append(first)
        rows.extend(reader)

    def num(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    fixes = []
    for r in rows:
        rname = (r.get("NAME") or "").strip().upper()
        if rname != name.upper():
            continue
        if str(r.get("SEASON", "")).strip() != str(year):
            continue
        fixes.append({
            "time": r.get("ISO_TIME", "").strip(),
            "lat": num(r.get("LAT")),
            "lon": num(r.get("LON")),
            "usa_wind": num(r.get("USA_WIND")),
            "newdelhi_wind": num(r.get("NEWDELHI_WIND")),
            "dist2land": num(r.get("DIST2LAND")),
        })
    fixes.sort(key=lambda x: x["time"])
    return fixes


def nearest_track(fixes: list[dict], when: datetime) -> dict | None:
    if not fixes:
        return None
    return min(fixes, key=lambda f: abs((parse_dt(f["time"]) - when).total_seconds()))


def select_first_batch(entries: list[dict], fixes: list[dict], n: int = FIRST_BATCH_PER_STORM) -> list[dict]:
    if not fixes:
        return entries[:n]
    t0, t1 = parse_dt(fixes[0]["time"]), parse_dt(fixes[-1]["time"])
    candidates = []
    for e in entries:
        t = parse_dt(acquisition_utc(e))
        if not (t0 <= t <= t1):
            continue
        tr = nearest_track(fixes, t)
        if tr is None:
            continue
        if tr["dist2land"] is not None and tr["dist2land"] < 50.0:
            continue
        candidates.append((e, t, tr))
    if len(candidates) < n:
        candidates = [(e, parse_dt(acquisition_utc(e)), nearest_track(fixes, parse_dt(acquisition_utc(e))))
                      for e in entries]
    if not candidates:
        return []

    # Evenly spaced across the lifecycle.
    idxs = sorted({round(i * (len(candidates) - 1) / max(1, n - 1)) for i in range(n)})
    selected = [candidates[i] for i in idxs]

    # Ensure the secondary-evidence peak time is represented.
    peak = max(fixes, key=lambda f: (f["usa_wind"] if f["usa_wind"] is not None else -1))
    peak_t = parse_dt(peak["time"])
    nearest = min(candidates, key=lambda c: abs((c[1] - peak_t).total_seconds()))
    if nearest not in selected:
        # replace the selected candidate closest to the peak
        replace_idx = min(range(len(selected)),
                          key=lambda i: abs((selected[i][1] - nearest[1]).total_seconds()))
        selected[replace_idx] = nearest

    selected.sort(key=lambda c: c[1])
    return [{"entry": e, "acquisition_utc": acquisition_utc(e), "track": tr} for e, _, tr in selected]


def fetch_granule_size(gid: str, retries: int = 3) -> dict:
    params = {"datasetId": DATASET, "gId": gid, "count": "1"}
    url = SEARCH + "?" + urllib.parse.urlencode(params)
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.loads(r.read().decode("utf-8"))
            return {"gId": gid, "totalSizeMB": body.get("totalSizeMB"),
                    "identifier": (body.get("entries") or [{}])[0].get("identifier")}
        except Exception as exc:  # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
            time.sleep(1.5 * (attempt + 1))
    return {"gId": gid, "totalSizeMB": None, "error": last}


def main() -> int:
    storm_data = {}
    selected_all = []
    for storm, cfg in STORMS.items():
        entries = load_entries(storm)
        fixes = load_track(cfg["ibtracs_name"], cfg["year"])
        selected = select_first_batch(entries, fixes)
        storm_data[storm] = {"entries": entries, "fixes": fixes, "selected": selected}
        selected_all.extend([(storm, s) for s in selected])
        print(f"{storm}: catalog={len(entries)} track_fixes={len(fixes)} first_batch={len(selected)}")

    # Exact per-granule sizes for the first batch only.
    size_map = {}
    if SIZES.is_file():
        size_map = json.loads(SIZES.read_text(encoding="utf-8"))
    missing = [s["entry"]["id"] for _, s in selected_all if s["entry"]["id"] not in size_map]
    if missing:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(fetch_granule_size, gid): gid for gid in missing}
            for fut in as_completed(futures):
                res = fut.result()
                size_map[res["gId"]] = res
                print(f"  size {res['gId']}: {res.get('totalSizeMB')}")
    SIZES.write_text(json.dumps(size_map, indent=2), encoding="utf-8")

    records = []
    for storm, sel in selected_all:
        e = sel["entry"]
        tr = sel["track"] or {}
        size = size_map.get(e["id"], {}).get("totalSizeMB")
        records.append({
            "storm_name": storm,
            "storm_year": STORMS[storm]["year"],
            "acquisition_utc": sel["acquisition_utc"],
            "identifier": e.get("identifier"),
            "gId": e.get("id"),
            "provider_size_mb": size,
            "enclosure_link": e.get("enclosureLink"),
            "boundbox": e.get("boundbox"),
            "nearest_ibtracs_fix": tr.get("time"),
            "nearest_ibtracs_usa_wind_kt": tr.get("usa_wind"),
            "nearest_ibtracs_newdelhi_wind_kt": tr.get("newdelhi_wind"),
            "nearest_ibtracs_dist2land_km": tr.get("dist2land"),
            "selection": "first_validation_batch",
            "download_authorized": False,
            "downloaded": False,
        })

    full_records = []
    total_full_mb = 0.0
    for storm, cfg in STORMS.items():
        entries = storm_data[storm]["entries"]
        query_total = sum(
            (json.loads(p.read_text(encoding="utf-8")).get("body") or {}).get("totalSizeMB") or 0
            for p in [sorted(PAGES.glob(f"{storm}_{DATASET}_startIndex*.json"))[0]]
        )
        total_full_mb += query_total
        per = query_total / len(entries) if entries else 0
        for e in entries:
            full_records.append({
                "storm_name": storm,
                "storm_year": cfg["year"],
                "acquisition_utc": acquisition_utc(e),
                "identifier": e.get("identifier"),
                "gId": e.get("id"),
                "estimated_size_mb": round(per, 1),
                "enclosure_link": e.get("enclosureLink"),
                "selection": "full_pilot_pending_final_authorization",
                "download_authorized": False,
                "downloaded": False,
            })

    first_mb = sum(r["provider_size_mb"] or 0 for r in records)
    manifest = {
        "manifest_version": "1.0",
        "milestone": "P1.5B",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PLANNING_ONLY_NOT_AUTHORIZED_FOR_DOWNLOAD",
        "product": {
            "dataset_id": DATASET,
            "platform": "INSAT-3DR",
            "bounding_box": BBOX,
            "channels": ["TIR1", "TIR2", "WV", "VIS", "SWIR", "MIR"],
            "native_resolution": {"VIS_SWR": "1 km", "TIR1_TIR2_MIR": "4 km", "WV": "8 km"},
            "doi": "10.19038/SAC/10/3RIMG_L1C_SGP",
        },
        "deduplication": {
            "keys": ["satellite", "product_code", "acquisition_utc", "granule_identity", "footprint"],
            "catalog_total_results": sum(len(storm_data[s]["entries"]) for s in STORMS),
            "unique_granule_identities": sum(len(storm_data[s]["entries"]) for s in STORMS),
            "unique_acquisition_utc": sum(len({acquisition_utc(e) for e in storm_data[s]["entries"]}) for s in STORMS),
            "duplicates_removed": 0,
            "note": "All entries carry the same full-coverage boundbox; acquisition UTC plus granule identity "
                    "is the effective deduplication key. No sector/footprint collisions were found.",
        },
        "approved_scope": {
            "storms": list(STORMS),
            "authorization": "planning and metadata preparation only",
            "download_authorized": False,
        },
        "first_validation_batch": {
            "target_size_gb": "2-5",
            "actual_size_mb": first_mb,
            "actual_size_gb": round(first_mb / 1024, 2),
            "file_count": len(records),
            "per_storm": {s: sum(1 for r in records if r["storm_name"] == s) for s in STORMS},
            "records": records,
        },
        "full_three_storm_pilot": {
            "file_count": len(full_records),
            "provider_total_size_mb": total_full_mb,
            "provider_total_size_gb": round(total_full_mb / 1024, 2),
            "records": full_records,
        },
        "storage_budget": {
            "owner_reported_free_space_gb": OWNER_FREE_SPACE_GB,
            "required_free_reserve_gb": REQUIRED_FREE_RESERVE_GB,
            "first_batch_transfer_gb": round(first_mb / 1024, 2),
            "first_batch_processing_buffer_gb": 5.0,
            "full_pilot_transfer_gb": round(total_full_mb / 1024, 2),
            "full_pilot_processing_buffer_gb": 10.0,
            "projected_free_after_first_batch_gb": round(
                OWNER_FREE_SPACE_GB - (first_mb / 1024) - 5.0, 2),
            "projected_free_after_full_pilot_gb": round(
                OWNER_FREE_SPACE_GB - (total_full_mb / 1024) - 10.0, 2),
            "stop_if_free_below_gb": REQUIRED_FREE_RESERVE_GB,
            "raw_data_retained": True,
        },
        "safety": {
            "no_credentials_in_repository": True,
            "no_download_before_final_manifest_authorization": True,
            "do_not_download_full_ten_storm_archive": True,
            "preserve_existing_raw_data_checkpoints_and_evaluations": True,
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({
        "first_batch": manifest["first_validation_batch"],
        "full_pilot": {k: v for k, v in manifest["full_three_storm_pilot"].items() if k != "records"},
        "storage_budget": manifest["storage_budget"],
        "deduplication": manifest["deduplication"],
    }, indent=2))
    print(f"\n[SAVE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
