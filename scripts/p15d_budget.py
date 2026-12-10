# -*- coding: utf-8 -*-
"""P1.5D Phase 5 - storage / transfer budget for the proposed expansion.

Uses the catalog's own reported size statistics (no download).
"""
from __future__ import annotations

import json
import sys
from datetime import timedelta
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from vayumarg.ingestion.mosdac_client import MOSDACSearchClient  # noqa: E402

OUT = REPO / "reports/v3"
MANIFEST = OUT / "p15d_candidate_granule_manifest.json"
STORMS = OUT / "p15d_storm_selection_ledger.json"


def main() -> int:
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    storms = json.loads(STORMS.read_text(encoding="utf-8"))
    client = MOSDACSearchClient()

    per_storm = {}
    total_bytes = 0.0
    total_granules = 0
    for name, info in man["storms"].items():
        if info["status"] != "SELECTED":
            continue
        s = datetime.strptime(storms[name]["first_utc"][:10], "%Y-%m-%d").date()
        e = datetime.strptime(storms[name]["last_utc"][:10], "%Y-%m-%d").date()
        summary = client.search("3RIMG_L1C_SGP", s.isoformat(), (e + timedelta(days=1)).isoformat(), count=1)
        avg_mb = (summary.total_size_mb / summary.total_results) if summary.total_results else 0.0
        n = info["selected_count"]
        bytes_est = avg_mb * n * 1024 * 1024
        total_bytes += bytes_est
        total_granules += n
        per_storm[name] = {
            "selected_granules": n,
            "catalog_total_in_window": summary.total_results,
            "catalog_total_size_mb": round(summary.total_size_mb, 1),
            "catalog_mean_size_mb": round(avg_mb, 2),
            "estimated_bytes": round(bytes_est),
        }
        print(
            f"{name:9s} n={n:2d} catalog_mean={avg_mb:6.2f} MB  est={bytes_est/1024**3:.3f} GiB"
        )

    budget = {
        "granules": total_granules,
        "estimated_transfer_bytes": round(total_bytes),
        "estimated_transfer_gib": round(total_bytes / 1024**3, 3),
        "estimated_on_disk_gib": round(total_bytes / 1024**3, 3),
        "existing_p15c_on_disk_bytes": 3355415886,
        "combined_on_disk_gib": round((total_bytes + 3355415886) / 1024**3, 3),
        "free_space_gib_now": None,
        "per_storm": per_storm,
        "basis": "catalog-reported mean granule size (totalSizeMB / totalResults) x selected granules",
    }
    import shutil

    budget["free_space_gib_now"] = round(shutil.disk_usage(str(REPO)).free / 1024**3, 1)
    (OUT / "p15d_storage_transfer_budget.json").write_text(json.dumps(budget, indent=2), encoding="utf-8")
    print(json.dumps({k: budget[k] for k in ("granules", "estimated_transfer_gib", "combined_on_disk_gib", "free_space_gib_now")}, indent=2))
    print("wrote", OUT / "p15d_storage_transfer_budget.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
