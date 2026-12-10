# -*- coding: utf-8 -*-
"""P1.5D-A Phase 0 - exact per-granule provider size audit for all 112 granules.

The catalog-mean estimate (6.817 GiB) is only an estimate.  This queries the
official MOSDAC catalog for every pre-registered granule individually so the
transfer can be planned against the 8.0 GiB hard cap with real numbers.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402

CANDIDATES = REPO / "reports/v3/p15d_candidate_granule_manifest.json"
OUT = REPO / "reports/v3/p15d_a_provider_size_audit.json"


def main() -> int:
    cm = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    client = MOSDACSearchClient()
    rows = []
    for storm, v in cm["storms"].items():
        for r in v["selected"]:
            s = client.search(
                cm["product_dataset_id"], r["acquisition_utc"][:10], r["acquisition_utc"][:10],
                granule_id=str(r["gId"]),
            )
            ident = s.entries[0].identifier if s.entries else None
            rows.append({
                "storm": storm,
                "gId": r["gId"],
                "identifier": r["identifier"],
                "catalog_identifier": ident,
                "identifier_match": ident == r["identifier"],
                "provider_size_mb": s.total_size_mb if s.entries else None,
            })
            print(f"{storm:9s} {r['identifier']} match={ident == r['identifier']} "
                  f"size={rows[-1]['provider_size_mb']} MB", flush=True)

    total_mb = sum(r["provider_size_mb"] or 0 for r in rows)
    per_storm = {}
    for r in rows:
        per_storm.setdefault(r["storm"], []).append(r["provider_size_mb"] or 0)
    payload = {
        "product_dataset_id": cm["product_dataset_id"],
        "granules": len(rows),
        "identifier_mismatches": [r["identifier"] for r in rows if not r["identifier_match"]],
        "total_size_mb": round(total_mb, 2),
        "total_size_gib": round(total_mb / 1024, 4),
        "hard_cap_gib": 8.0,
        "cap_margin_gib": round(8.0 - total_mb / 1024, 4),
        "per_storm": {k: {"count": len(v), "total_mb": round(sum(v), 2)} for k, v in per_storm.items()},
        "rows": rows,
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in
                      ("granules", "total_size_gib", "hard_cap_gib", "cap_margin_gib")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
