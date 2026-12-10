# -*- coding: utf-8 -*-
"""P1.5E-0 Phase 4/5/7 - partition proposal, A0-A3 protocol and transfer budget."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
V3 = REPO / "reports/v3"
sys.path.insert(0, str(REPO / "src"))
from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402

HARD_CAP_GIB = 8.0
MIN_FREE_GIB = 40.0


def load(name):
    return json.loads((V3 / name).read_text(encoding="utf-8"))


def main() -> int:
    sel = load("p15e_0_candidate_granules.json")
    nt = load("p15e_0_named_tracks.json")
    rec = load("p15e_0_partition_reconciliation.json")

    # ---- budget
    per_storm = {}
    total_mb = 0.0
    for name, v in sel["storms"].items():
        picks = v.get("selected", [])
        mb = sum(p.get("size_mb_estimate") or 0 for p in picks)
        total_mb += mb
        per_storm[name] = {"granules": len(picks), "estimated_mb": round(mb, 1),
                           "estimated_gib": round(mb / 1024, 4)}
    free_gib = shutil.disk_usage(str(REPO)).free / 1073741824
    budget = {
        "sizing_basis": "catalog query-level mean size per day (per-granule size is not published)",
        "per_storm": per_storm,
        "granules": sum(v["granules"] for v in per_storm.values()),
        "estimated_mb": round(total_mb, 1),
        "estimated_gib": round(total_mb / 1024, 4),
        "with_retries_x1_2_gib": round(total_mb / 1024 * 1.2, 4),
        "existing_archive_gib": 7.3994,
        "combined_gib": round(7.3994 + total_mb / 1024, 4),
        "free_space_gib": round(free_gib, 1),
        "free_after_gib": round(free_gib - total_mb / 1024, 1),
        "min_free_reserve_gib": MIN_FREE_GIB,
        "acquisition_requires_owner_approval": True,
        "model_training_authorized": False,
    }

    # ---- proposed partition (planning only; existing roles unchanged)
    existing = {
        "training": ["HAMOON", "MIDHILI", "FENGAL"],
        "validation": ["NIVAR", "MANDOUS"],
        "held_out": ["TAUKTAE", "GATI", "DANA", "OCKHI", "TITLI", "KYARR"],
        "development_only": ["FANI", "AMPHAN", "BIPARJOY", "REMAL"],
    }
    proposal = {
        "status": "PROPOSAL_ONLY_NOT_APPROVED",
        "existing_roles_unchanged": True,
        "existing": existing,
        "proposed_training_additions": ["MAHA", "MEKUNU", "TEJ"],
        "proposed_validation_additions": ["MOCHA", "VAYU"],
        "held_out_unchanged": existing["held_out"],
        "rationale": {
            "MAHA": "Arabian Sea, 100 kt peak, 16 pairable observations - adds AS + ESCS coverage",
            "MEKUNU": "Arabian Sea, 95 kt peak, 42-fix lifecycle - adds AS + ESCS coverage",
            "TEJ": "Arabian Sea, 90 kt peak, rapid intensification case - adds AS + ESCS coverage",
            "MOCHA": "Bay of Bengal, 115 kt peak - BOB high-intensity validation, keeps AS/BOB balanced",
            "VAYU": "Arabian Sea, 80 kt peak, moderate case - AS moderate representation",
        },
        "resulting_training_cohort": {
            "storms": existing["training"] + ["MAHA", "MEKUNU", "TEJ"],
            "arabian_sea_storms": ["MAHA", "MEKUNU", "TEJ"],
            "bay_of_bengal_storms": existing["training"],
            "independent_90kt_plus_storms": ["MAHA", "MEKUNU", "TEJ"],
        },
        "cross_validation": (
            "With 6 training storms, leave-one-storm-out (LOSO) or grouped 3-fold CV becomes "
            "feasible; images within a storm must never be split across folds."
        ),
        "effective_sample_size_note": (
            "Observations within one cyclone are strongly correlated (3-hourly fixes, overlapping "
            "1000 km crops). The effective independent sample size is closer to the storm count than "
            "to the image count; report storm-clustered confidence intervals."
        ),
        "shared_source_scene_check": (
            "Granules are selected per storm window; two storms could share a source scene only if "
            "their windows overlap. The proposed windows are disjoint in time, and each crop is "
            "derived from its own granule, so no cross-partition reuse of derived files arises."
        ),
    }

    # ---- A0-A3 experiment protocol
    protocol = {
        "status": "DESIGNED_NOT_EXECUTED",
        "arms": {
            "A0": ["TIR1"],
            "A1": ["TIR1", "WV"],
            "A2": ["TIR1", "TIR2", "WV"],
            "A3": ["TIR1", "TIR2", "WV", "MIR"],
        },
        "controls": [
            "NASA CNN and TCIR baselines reproduced unchanged as reference points",
            "matched parameter budgets across arms (or matched FLOPs), so a gain cannot be attributed to capacity",
            "identical physical calibration (direct DN -> IMG_*_TEMP LUT) for every arm",
            "WV kept at its native resolution; the resampled representation is never silently substituted",
            "MIR arm is evaluated separately for day and night because of reflected-solar contamination",
        ],
        "initialization": ["pretrained", "trained-from-scratch (matched capacity)"],
        "metrics": [
            "MAE (kt)", "RMSE (kt)", "bias (kt)",
            "error per IMD intensity tier", "per-storm error",
            "day vs night", "Arabian Sea vs Bay of Bengal",
            "label-offset sensitivity (0-30 / 30-90 / 90-180 min)",
            "storm-clustered bootstrap confidence intervals",
        ],
        "risks": [
            "intensity-range extrapolation: the training cohort tops out at 100 kt, held-out reaches 130 kt",
            "rare extreme-cyclone observations (15 Super-CS images) are too few for a stable tail estimate",
            "correlated images inflate naive significance; clustered CIs are mandatory",
            "label-offset uncertainty up to 180 min during rapid intensification",
        ],
        "no_significance_promise": True,
    }

    plan = {
        "partition_status": "NOT_APPROVED_FOR_MODEL_TRAINING",
        "acquisition_status": "ACQUISITION_REQUIRES_OWNER_APPROVAL",
        "budget": budget,
        "partition_proposal": proposal,
        "a0_a3_protocol": protocol,
        "label_offset_limitations": {
            "bins": dict(Counter(r["label_offset_bin"] for r in rec["rows"] if r["label_offset_bin"])),
            "note": ("Labels are nearest original IMD 3-hourly fixes, never interpolated. Offsets up to "
                     "180 min mean rapid intensification between fixes is not captured; treat intensity "
                     "labels as ±1 fix uncertain and report the offset bins as a sensitivity axis."),
        },
    }
    (V3 / "p15e_0_plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(json.dumps({k: plan[k] for k in ("partition_status", "acquisition_status")}, indent=2))
    print(json.dumps(budget, indent=2)[:1200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
