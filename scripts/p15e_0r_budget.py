# -*- coding: utf-8 -*-
"""P1.5E-0R Gate 7 - separate physical on-disk bytes from network transfer.

The P1.5E-0 report reused 7.3994 GiB (the P1.5D-A *accounted network transfer*)
as if it were the physical archive size.  This rebuilds both quantities from the
verified source-file ledgers and keeps GiB, provider means and measured bytes
apart.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
GIB = 1073741824.0


def load(n):
    return json.loads((V3 / n).read_text(encoding="utf-8"))


def dir_size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) if path.is_dir() else 0


def main() -> int:
    ver_b = load("p15b_verification.json")
    ver_a = load("p15d_a_verification.json")
    led_a = load("p15d_a_acquisition_ledger.json")
    sel = load("p15e_0_candidate_granules.json")

    p15b_bytes = sum(r.get("size", r.get("actual_size")) for r in ver_b["rows"])
    p15d_a_bytes = sum(r["actual_size"] for r in ver_a["rows"])
    raw_total = p15b_bytes + p15d_a_bytes

    derived = dir_size(REPO / "reports/v3/p15c_derived")
    gallery = dir_size(REPO / "reports/v3/p15c_derived")

    proposed_mb = sum(p.get("size_mb_estimate") or 0
                      for v in sel["storms"].values() for p in v.get("selected", []))
    proposed_bytes_est = int(proposed_mb * 1048576)      # provider MB are binary MiB
    retry_headroom = int(proposed_bytes_est * 0.2)

    free = shutil.disk_usage(str(REPO)).free

    payload = {
        "units": "bytes unless suffixed; GiB = 2**30",
        "physical_on_disk": {
            "p15b_raw_bytes": p15b_bytes,
            "p15b_raw_gib": round(p15b_bytes / GIB, 4),
            "p15d_a_raw_bytes": p15d_a_bytes,
            "p15d_a_raw_gib": round(p15d_a_bytes / GIB, 4),
            "current_raw_total_bytes": raw_total,
            "current_raw_total_gib": round(raw_total / GIB, 4),
            "derived_crops_bytes": derived,
            "derived_crops_mib": round(derived / 1048576, 1),
        },
        "network_transfer": {
            "p15d_a_accounted_transfer_bytes": led_a.get("accounted_bytes"),
            "p15d_a_accounted_transfer_gib": led_a.get("accounted_gib"),
            "note": ("accounted *network* bytes from the P1.5D-A milestone; this is what the "
                     "P1.5E-0 report mistakenly reused as the physical archive size"),
        },
        "proposed": {
            "granules": sum(len(v.get("selected", [])) for v in sel["storms"].values()),
            "sizing_basis": "catalog query-level day mean (per-granule size not published)",
            "estimated_raw_bytes": proposed_bytes_est,
            "estimated_raw_gib": round(proposed_bytes_est / GIB, 4),
            "retry_headroom_20pct_bytes": retry_headroom,
            "planning_transfer_gib": round((proposed_bytes_est + retry_headroom) / GIB, 4),
            "temporary_download_allowance_gib": round((proposed_bytes_est + retry_headroom) / GIB, 4),
        },
        "after_acquisition": {
            "projected_raw_total_gib": round((raw_total + proposed_bytes_est) / GIB, 4),
            "derived_expansion_estimate_gib": 0.2,
            "free_space_now_gib": round(free / GIB, 1),
            "free_space_after_gib": round((free - proposed_bytes_est) / GIB, 1),
            "reserve_gib": 40.0,
        },
        "corrections": [
            "7.3994 GiB is the P1.5D-A accounted network transfer, not the on-disk archive size",
            "physical raw total is the sum of measured source-file bytes from the two ledgers",
            "provider MB are treated as binary MiB; the estimate is labelled uncertain",
        ],
    }
    (V3 / "p15e_0r_budget.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
