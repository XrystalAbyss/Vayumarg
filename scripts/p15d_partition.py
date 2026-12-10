# -*- coding: utf-8 -*-
"""P1.5D Phase 4 - storm-disjoint partition manifest.

Pre-registered roles from reports/v3/P1_5B_INSAT_DATA_EXPANSION_REPORT.md are
preserved verbatim.  NIVAR and MANDOUS carry no pre-registered role, so they are
the only storms proposed for the empty `candidate_val` slot; that proposal is
flagged as pending owner approval and changes nothing by itself.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "reports/v3"

# Pre-registered roles (source: P1_5B_INSAT_DATA_EXPANSION_REPORT.md storm table)
PRE_REGISTERED = {
    "OCKHI": "candidate_test",
    "TITLI": "candidate_test",
    "TAUKTAE": "candidate_test",
    "KYARR": "candidate_test",
    "GATI": "candidate_test",
    "DANA": "candidate_test",
    "HAMOON": "candidate_train",
    "MIDHILI": "candidate_train",
    "FENGAL": "candidate_train",
    "FANI": "development_only",
    "AMPHAN": "development_only",
    "BIPARJOY": "development_only",
    "REMAL": "development_only",
}

# Storms with no pre-registered role - safe to propose without altering the design
PROPOSED_VAL = ["MANDOUS", "NIVAR"]


def main() -> int:
    sel = json.loads((OUT / "p15d_candidate_granule_manifest.json").read_text(encoding="utf-8"))
    rows = []
    covered = set()
    for storm, info in sel["storms"].items():
        covered.add(storm)
        if info["status"] != "SELECTED":
            rows.append(
                {
                    "storm": storm,
                    "pre_registered_role": PRE_REGISTERED.get(storm),
                    "proposed_role": None,
                    "role_status": "NO_CATALOG_SELECTION",
                    "selected_granules": 0,
                }
            )
            continue
        pre = PRE_REGISTERED.get(storm)
        proposed = pre if pre is not None else ("candidate_val" if storm in PROPOSED_VAL else "unassigned")
        rows.append(
            {
                "storm": storm,
                "basin": info["basin"],
                "peak_wind_kt": info["peak_wind_kt"],
                "pre_registered_role": pre,
                "proposed_role": proposed,
                "role_status": "PRE_REGISTERED" if pre else "PROPOSED_PENDING_OWNER_APPROVAL",
                "selected_granules": info["selected_count"],
                "catalog_total_in_window": info["catalog_total_in_window"],
            }
        )

    # pre-registered storms with no new selection (already acquired or diagnostics-only)
    for storm, role in PRE_REGISTERED.items():
        if storm in covered:
            continue
        rows.append(
            {
                "storm": storm,
                "pre_registered_role": role,
                "proposed_role": role,
                "role_status": "PRE_REGISTERED_EXISTING",
                "selected_granules": 0,
                "note": "already acquired in P1.5B or reserved as development-only diagnostics",
            }
        )

    # storm-disjointness guard: one storm may appear in exactly one partition
    seen = {}
    conflicts = []
    for r in rows:
        role = r["proposed_role"]
        if role is None:
            continue
        if r["storm"] in seen and seen[r["storm"]] != role:
            conflicts.append(r["storm"])
        seen[r["storm"]] = role

    by_role = {}
    for r in rows:
        by_role.setdefault(r["proposed_role"], []).append(r["storm"])

    out = {
        "partition_unit": "storm (never granule)",
        "pre_registered_source": "reports/v3/P1_5B_INSAT_DATA_EXPANSION_REPORT.md",
        "pre_registered_roles_preserved": True,
        "proposed_candidate_val": PROPOSED_VAL,
        "proposal_requires_owner_approval": True,
        "storms": rows,
        "by_role": by_role,
        "storm_disjointness_conflicts": conflicts,
        "notes": [
            "Same-cyclone frames must never span partitions.",
            "OCKHI / TITLI / KYARR retain their pre-registered candidate_test role.",
            "FANI / AMPHAN / BIPARJOY / REMAL remain development_only diagnostics.",
            "candidate_val was empty in the pre-registered design; MANDOUS and NIVAR "
            "carry no pre-registered role, so proposing them changes nothing already fixed.",
            "P1.5B storms have informed data-pipeline QA and are therefore not wholly "
            "untouched external cases; genuinely unexamined storms are reserved for final confirmation.",
        ],
    }
    (OUT / "p15d_partition_manifest.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("by_role", "storm_disjointness_conflicts")}, indent=2))
    print("wrote", OUT / "p15d_partition_manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
