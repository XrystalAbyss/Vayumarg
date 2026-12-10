# -*- coding: utf-8 -*-
"""P1.5E-0R Gate 6 - source-scene overlap audit.

Different storm IDs do not imply different satellite source files: two cyclones
active at the same time are imaged by the same full-sector INSAT-3DR scenes.
This audit finds granules that are literally the same file, or the same
acquisition instant, across the proposed partitions.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
NAME_RE = re.compile(r"3RIMG_(\d{2})([A-Z]{3})(\d{4})_(\d{4})_L1C_SGP_V01R00\.h5")
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}

PROPOSED_ROLE = {
    "MAHA": "proposed_training", "MEKUNU": "proposed_training", "TEJ": "proposed_training",
    "HIKKA": "proposed_unassigned", "BULBUL": "proposed_unassigned",
    "MOCHA": "proposed_validation", "VAYU": "proposed_validation",
}
EXISTING_ROLE = {
    "OCKHI": "held_out", "TITLI": "held_out", "KYARR": "held_out",
    "TAUKTAE": "held_out", "GATI": "held_out", "DANA": "held_out",
    "HAMOON": "training", "MIDHILI": "training", "FENGAL": "training",
    "NIVAR": "validation", "MANDOUS": "validation",
    "FANI": "development", "AMPHAN": "development", "BIPARJOY": "development", "REMAL": "development",
}


def utc_of(ident: str):
    m = NAME_RE.match(ident)
    if not m:
        return None
    dd, mon, yyyy, hhmm = m.groups()
    try:
        return datetime(int(yyyy), MONTHS[mon], int(dd), tzinfo=UTC) + \
            __import__("datetime").timedelta(hours=int(hhmm[:2]), minutes=int(hhmm[2:]))
    except (KeyError, ValueError):
        return None


def main() -> int:
    sel = json.loads((V3 / "p15e_0_candidate_granules.json").read_text(encoding="utf-8"))
    ver_a = json.loads((V3 / "p15d_a_verification.json").read_text(encoding="utf-8"))
    ver_b = json.loads((V3 / "p15b_verification.json").read_text(encoding="utf-8"))

    by_ident = {}
    by_minute = defaultdict(list)

    def add(ident, role, storm):
        t = utc_of(ident)
        rec = {"identifier": ident, "role": role, "storm": storm, "utc": t}
        by_ident.setdefault(ident, []).append(rec)
        if t is not None:
            by_minute[t.strftime("%Y-%m-%dT%H:%MZ")].append(rec)

    for storm, v in sel["storms"].items():
        for p in v.get("selected", []):
            add(p["identifier"], PROPOSED_ROLE.get(storm, "proposed_unassigned"), storm)
    for r in ver_a["rows"]:
        add(r["identifier"], EXISTING_ROLE.get(r["storm"], "existing"), r["storm"])
    for r in ver_b["rows"]:
        add(r["identifier"], EXISTING_ROLE.get(r["storm"], "existing"), r["storm"])

    duplicate_files = {k: v for k, v in by_ident.items() if len(v) > 1}
    shared_instants = {k: v for k, v in by_minute.items() if len({x["identifier"] for x in v}) > 1}

    # only collisions that cross a partition boundary matter
    def crosses(records):
        return len({x["role"] for x in records}) > 1

    crossing_files = {k: v for k, v in duplicate_files.items() if crosses(v)}
    crossing_instants = {k: v for k, v in shared_instants.items() if crosses(v)}

    # TEJ vs HAMOON specifically (both active Oct 2023)
    flat = [r for recs in by_ident.values() for r in recs]
    tej_ids = {x["identifier"] for x in flat if x["storm"] == "TEJ"}
    hamoon_ids = {x["identifier"] for x in flat if x["storm"] == "HAMOON"}
    tej_t = {x["utc"].strftime("%Y-%m-%dT%H:%MZ") for x in flat if x["storm"] == "TEJ" and x["utc"]}
    hamoon_t = {x["utc"].strftime("%Y-%m-%dT%H:%MZ") for x in flat if x["storm"] == "HAMOON" and x["utc"]}
    overlap_window = {
        "TEJ_first_acquisition": min(tej_t) if tej_t else None,
        "shared_identifiers": sorted(tej_ids & hamoon_ids),
        "shared_instants": sorted(tej_t & hamoon_t),
    }

    payload = {
        "totals": {
            "proposed_records": sum(len(v.get("selected", [])) for v in sel["storms"].values()),
            "existing_records": len(ver_a["rows"]) + len(ver_b["rows"]),
            "unique_files": len(by_ident),
            "unique_instants": len(by_minute),
        },
        "duplicate_identifiers": {k: v for k, v in duplicate_files.items()},
        "cross_partition_duplicate_files": crossing_files,
        "cross_partition_shared_instants": crossing_instants,
        "tej_vs_hamoon": overlap_window,
        "note": ("A shared instant is not automatically leakage: the two storms are "
                 "different cyclones imaged by the same full-sector scene. It becomes "
                 "leakage only if a crop derived from one is reused across partitions, "
                 "which the per-granule crop derivation prevents."),
    }
    (V3 / "p15e_0r_overlap.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    print("unique files:", len(by_ident))
    print("cross-partition duplicate files:", len(crossing_files))
    print("cross-partition shared instants:", len(crossing_instants))
    print("TEJ/HAMOON shared identifiers:", len(overlap_window["shared_identifiers"]),
          "| shared instants:", len(overlap_window["shared_instants"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
