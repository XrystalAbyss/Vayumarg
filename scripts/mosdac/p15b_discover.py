"""P1.5B MOSDAC catalog discovery (anonymous, search-only).

Queries the official MOSDAC OpenSearch endpoint. No login, no download, no
credentials. Download is a separate owner-gated action.

Usage:
    python scripts/mosdac/p15b_discover.py --dataset 3RIMG_L1C_SGP \
        --start 2017-11-29 --end 2017-12-02 --bbox 60,-10,100,35 --count 10

Search hits are archive matches, not unique usable acquisitions.
"""

from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request

SEARCH_URL = "https://mosdac.gov.in/apios/datasets.json"
DEFAULT_BBOX = "60.0,-10.0,100.0,35.0"


def search(dataset_id: str, start: str | None = None, end: str | None = None,
           bbox: str | None = None, count: int = 10, g_id: str = "") -> dict:
    params = {"datasetId": dataset_id, "count": str(count)}
    if start:
        params["startTime"] = start
    if end:
        params["endTime"] = end
    if bbox:
        params["boundingBox"] = bbox
    if g_id:
        params["gId"] = g_id
    req = urllib.request.Request(SEARCH_URL + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--bbox", default=DEFAULT_BBOX)
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--gid", default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    body = search(args.dataset, args.start, args.end, args.bbox, args.count, args.gid)
    if args.json:
        print(json.dumps(body, indent=2))
        return 0
    entries = body.get("entries", [])
    print(f"dataset={args.dataset} totalResults={body.get('totalResults')} "
          f"totalSizeMB={body.get('totalSizeMB')} returned={len(entries)}")
    for e in entries:
        print(f"  {e.get('identifier')} | {e.get('updated')} | id={e.get('id')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
