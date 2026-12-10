"""P1.5B catalog fetch + deduplication for the approved three-storm pilot.

Anonymous official MOSDAC search only. Saves literal paginated JSON responses,
then deduplicates by granule identity and by acquisition UTC.

No download, no credentials.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

SEARCH = "https://mosdac.gov.in/apios/datasets.json"
BASE = Path(__file__).resolve().parent.parent.parent
RAW = BASE / "reports/v3/p15b_evidence/catalog_pages"
OUT = BASE / "reports/v3/p15b_evidence/pilot_dedup_analysis.json"

STORMS = {
    "OCKHI": ("2017-11-29", "2017-12-02"),
    "TITLI": ("2018-10-08", "2018-10-11"),
    "KYARR": ("2019-10-24", "2019-10-28"),
}
BBOX = "60.0,-10.0,100.0,35.0"
DATASET = "3RIMG_L1C_SGP"


def fetch_page(dataset, start, end, bbox, start_index, count=100, retries=4):
    params = {
        "datasetId": dataset,
        "startTime": start,
        "endTime": end,
        "boundingBox": bbox,
        "count": str(count),
        "startIndex": str(start_index),
    }
    url = SEARCH + "?" + urllib.parse.urlencode(params)
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                body = json.loads(r.read().decode("utf-8"))
            return {"url": url, "params": params, "status": 200, "body": body}
        except Exception as exc:  # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
            time.sleep(2 * (attempt + 1))
    return {"url": url, "params": params, "status": None, "error": last}


def acquisition_utc(entry):
    ident = entry.get("identifier", "")
    m = re.search(r"_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_", ident)
    if not m:
        return entry.get("updated")
    day, mon, year, hhmm = m.groups()
    months = {m: i + 1 for i, m in enumerate(
        ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"])}
    return f"{year}-{months[mon]:02d}-{int(day):02d}T{hhmm[:2]}:{hhmm[2:]}:00Z"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--count", type=int, default=100)
    args = ap.parse_args(argv)
    RAW.mkdir(parents=True, exist_ok=True)

    all_pages = {}
    for storm, (start, end) in STORMS.items():
        first = fetch_page(DATASET, start, end, BBOX, 1, args.count)
        (RAW / f"{storm}_{DATASET}_startIndex1.json").write_text(
            json.dumps(first, indent=2), encoding="utf-8")
        body = first.get("body") or {}
        total = body.get("totalResults") or 0
        per = body.get("itemsPerPage") or len(body.get("entries") or [])
        pages = []
        pages.append(first)
        print(f"{storm}: totalResults={total} itemsPerPage={per}")
        start_index = 1 + args.count
        while start_index <= total:
            page = fetch_page(DATASET, start, end, BBOX, start_index, args.count)
            (RAW / f"{storm}_{DATASET}_startIndex{start_index}.json").write_text(
                json.dumps(page, indent=2), encoding="utf-8")
            pages.append(page)
            got = len((page.get("body") or {}).get("entries") or [])
            print(f"  startIndex={start_index} got={got}")
            if got == 0:
                break
            start_index += args.count
        all_pages[storm] = {"start": start, "end": end, "pages": pages}

    analysis = {"dataset": DATASET, "bounding_box": BBOX, "storms": {}}
    for storm, bundle in all_pages.items():
        entries = []
        seen_page_entry_ids = set()
        duplicate_page_entries = 0
        for p in bundle["pages"]:
            for e in (p.get("body") or {}).get("entries") or []:
                key = (e.get("identifier"), e.get("id"))
                if key in seen_page_entry_ids:
                    duplicate_page_entries += 1
                    continue
                seen_page_entry_ids.add(key)
                entries.append(e)

        by_identity = {}
        for e in entries:
            by_identity.setdefault(e.get("identifier"), []).append(e)
        identity_dupes = {k: len(v) for k, v in by_identity.items() if len(v) > 1}

        times = defaultdict(list)
        for e in entries:
            times[acquisition_utc(e)].append(e)

        time_dupes = {k: [x.get("identifier") for x in v] for k, v in times.items() if len(v) > 1}

        sizes = [ (p.get("body") or {}).get("totalSizeMB") for p in bundle["pages"][:1] ]
        total_size_mb = sizes[0] if sizes else None

        analysis["storms"][storm] = {
            "window_start": bundle["start"],
            "window_end": bundle["end"],
            "catalog_total_results": (bundle["pages"][0].get("body") or {}).get("totalResults"),
            "catalog_total_size_mb": total_size_mb,
            "pages_fetched": len(bundle["pages"]),
            "raw_entries_after_page_merge": len(entries),
            "duplicate_page_entries": duplicate_page_entries,
            "unique_granule_identities": len(by_identity),
            "identity_duplicates": identity_dupes,
            "unique_acquisition_utc": len(times),
            "acquisition_utc_collisions": time_dupes,
            "catalog_size_mb_for_unique_identities": round(total_size_mb * len(by_identity) / (len(entries) or 1), 1) if total_size_mb else None,
            "earliest": min(times) if times else None,
            "latest": max(times) if times else None,
        }

    OUT.write_text(json.dumps(analysis, indent=2), encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("identity_duplicates", "acquisition_utc_collisions")}
                      for k, v in analysis["storms"].items()}, indent=2))
    print(f"\n[SAVE] {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
