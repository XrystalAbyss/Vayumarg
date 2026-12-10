# -*- coding: utf-8 -*-
"""P1.5E-1 Phase 6 + 7 - combined research inventory and experiment readiness."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))
from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402

ROLE = {}
for s in ("HAMOON", "MIDHILI", "FENGAL", "MAHA", "MEKUNU", "TEJ", "HIKKA", "BULBUL"):
    ROLE[s] = "candidate_train"
for s in ("NIVAR", "MANDOUS", "MOCHA", "VAYU"):
    ROLE[s] = "candidate_val"
for s in ("TAUKTAE", "GATI", "DANA", "OCKHI", "TITLI", "KYARR"):
    ROLE[s] = "held_out"
for s in ("FANI", "AMPHAN", "BIPARJOY", "REMAL"):
    ROLE[s] = "development"

BASIN = {"OCKHI": "AS", "KYARR": "AS", "TAUKTAE": "AS", "GATI": "AS", "MAHA": "AS",
         "MEKUNU": "AS", "TEJ": "AS", "VAYU": "AS", "HIKKA": "AS",
         "TITLI": "BOB", "NIVAR": "BOB", "MANDOUS": "BOB", "HAMOON": "BOB", "MIDHILI": "BOB",
         "DANA": "BOB", "FENGAL": "BOB", "MOCHA": "BOB", "BULBUL": "BOB",
         "FANI": "BOB", "AMPHAN": "BOB", "BIPARJOY": "AS", "REMAL": "BOB"}


def load(n):
    return json.loads((V3 / n).read_text(encoding="utf-8"))


def main() -> int:
    # existing eras
    c_qa = load("p15c_granule_quality_ledger.json")
    c_lab = {r["identifier"]: r for r in load("p15c_besttrack_labels.json")}
    a_qa = load("p15d_a_granule_quality_ledger.json")
    a_lab = {r["identifier"]: r for r in load("p15d_a_besttrack_labels.json")}
    n_qa = load("p15e_1_quality_ledger.json")
    n_lab = {r["identifier"]: r for r in load("p15e_1_labels.json")}

    rows = []
    for src, qa, lab in (("P1.5B", c_qa, c_lab), ("P1.5D-A", a_qa, a_lab), ("P1.5E-1", n_qa, n_lab)):
        for q in qa:
            if q.get("status") == "MISSING_GRANULE":
                continue
            l = lab.get(q["identifier"], {})
            imd = l.get("imd", l.get("imd_primary", {}))
            w = imd.get("wind_kt", imd.get("wind_kt_imd_3min"))
            rows.append({
                "identifier": q["identifier"], "storm": q["storm"], "source": src,
                "qualified": q["status"].startswith("VALID"),
                "four_channel": q.get("four_channel_ok", q["status"].startswith("VALID")),
                "wind_kt": w, "wind_category": imd.get("grade") or imd_category_name(w),
                "daylight": q.get("daylight", imd.get("daylight")),
                "offset_bin": imd.get("offset_bin"),
                "basin": BASIN.get(q["storm"], "unknown"),
                "role": ROLE.get(q["storm"], "unassigned"),
            })

    per_storm = Counter(r["storm"] for r in rows)
    combined = {
        "raw_observation_records": len(rows),
        "unique_physical_granules": len({r["identifier"] for r in rows}),
        "valid_four_channel_crops": sum(1 for r in rows if r["four_channel"]),
        "partial_or_rejected": sum(1 for r in rows if not r["four_channel"]),
        "independent_cyclones": len(per_storm),
        "observations_per_storm": dict(per_storm),
        "wind_categories": dict(Counter(r["wind_category"] for r in rows if r["wind_category"])),
        "obs_ge_90kt": sum(1 for r in rows if (r["wind_kt"] or 0) >= 90),
        "basins": dict(Counter(r["basin"] for r in rows)),
        "daylight": dict(Counter(r["daylight"] for r in rows if r["daylight"])),
        "label_offset_bins": dict(Counter(r["offset_bin"] for r in rows if r["offset_bin"])),
        "by_source": dict(Counter(r["source"] for r in rows)),
    }

    # ---- readiness per proposed partition
    part = {}
    for grp, label in (("candidate_train", "training"), ("candidate_val", "validation"),
                       ("held_out", "held-out")):
        sub = [r for r in rows if r["role"] == grp]
        storms = sorted({r["storm"] for r in sub})
        ws = [r["wind_kt"] for r in sub if r["wind_kt"] is not None]
        part[label] = {
            "storms": storms,
            "independent_storms": len(storms),
            "raw_observations": len(sub),
            "qualified": sum(1 for r in sub if r["four_channel"]),
            "obs_ge_90kt": sum(1 for r in sub if (r["wind_kt"] or 0) >= 90),
            "storms_with_90kt": sorted({r["storm"] for r in sub if (r["wind_kt"] or 0) >= 90}),
            "wind_min_kt": min(ws) if ws else None,
            "wind_max_kt": max(ws) if ws else None,
            "basins": dict(Counter(r["basin"] for r in sub)),
            "daylight": dict(Counter(r["daylight"] for r in sub if r["daylight"])),
            "label_offset_bins": dict(Counter(r["offset_bin"] for r in sub if r["offset_bin"])),
        }

    ov = load("p15e_0r_overlap.json")
    readiness = {
        "partition_status": "PREREGISTERED_NOT_APPROVED_FOR_TRAINING",
        "model_training_authorized": False,
        "production_models_frozen": True,
        "partitions": part,
        "grouped_cv": ("8 training storms permit leave-one-storm-out or grouped 3-fold CV; "
                       "images of one cyclone must never be split across folds."),
        "shared_source_scenes": len(ov["cross_partition_duplicate_files"]),
        "held_out_max_intensity_kt": 130.0,
        "remaining_gap": ("the training cohort tops out at 100 kt (MAHA) while the held-out set "
                          "reaches 130 kt (KYARR): evaluation remains extrapolation in intensity, "
                          "and Super Cyclonic Storm examples are absent from training."),
    }
    payload = {"combined": combined, "readiness": readiness, "rows": rows}
    (V3 / "p15e_1_inventory.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps({"combined": combined, "readiness": readiness}, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
