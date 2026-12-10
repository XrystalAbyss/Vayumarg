# -*- coding: utf-8 -*-
"""P1.5D-A Phase 1 - freeze research provenance and historical storm roles."""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "reports/v3/p15d_a_provenance_freeze.json"
sys.path.insert(0, str(REPO / "src"))

from vayumarg.satellite.imd_categories import imd_category_name  # noqa: E402

# Historical roles are IMMUTABLE. They are copied from the pre-registered
# P1.5D partition proposal (which preserved the P1.5B designations).
HISTORICAL = {
    "HAMOON": "candidate_train",
    "MIDHILI": "candidate_train",
    "FENGAL": "candidate_train",
    "NIVAR": "candidate_val",
    "MANDOUS": "candidate_val",
    "TAUKTAE": "candidate_test",
    "GATI": "candidate_test",
    "DANA": "candidate_test",
    "OCKHI": "candidate_test",
    "TITLI": "candidate_test",
    "KYARR": "candidate_test",
    "FANI": "development_only",
    "AMPHAN": "development_only",
    "BIPARJOY": "development_only",
    "REMAL": "development_only",
}

# Future eligibility is a SEPARATE field and does not rewrite history.
FUTURE = {
    "HAMOON": "eligible_train_pending_acquisition",
    "MIDHILI": "eligible_train_pending_acquisition",
    "FENGAL": "eligible_train_pending_acquisition",
    "NIVAR": "eligible_validation_pending_acquisition",
    "MANDOUS": "eligible_validation_pending_acquisition",
    "TAUKTAE": "eligible_external_evaluation",
    "GATI": "eligible_external_evaluation",
    "DANA": "eligible_external_evaluation",
    "OCKHI": "external_evaluation_preregistered",
    "TITLI": "external_evaluation_preregistered",
    "KYARR": "external_evaluation_preregistered",
    "FANI": "development_diagnostic_only",
    "AMPHAN": "development_diagnostic_only",
    "BIPARJOY": "development_diagnostic_only",
    "REMAL": "development_diagnostic_only",
}

PEAK_KT = {
    "TAUKTAE": 100.0, "GATI": 75.0, "NIVAR": 65.0, "MANDOUS": 50.0,
    "HAMOON": 65.0, "MIDHILI": 50.0, "DANA": 60.0, "FENGAL": 45.0,
    "OCKHI": 85.0, "TITLI": 80.0, "KYARR": 130.0,
}

storms = []
for name, role in HISTORICAL.items():
    storms.append(
        {
            "storm": name,
            "historical_role": role,
            "historical_role_mutable": False,
            "future_protocol_status": FUTURE[name],
            "peak_wind_kt_imd_3min": PEAK_KT.get(name),
        }
    )

train_peaks = [PEAK_KT[s] for s, r in HISTORICAL.items() if r == "candidate_train"]
all_peaks = [w for w in PEAK_KT.values() if w is not None]
payload = {
    "partition_status": "NOT_APPROVED_FOR_MODEL_TRAINING",
    "owner_approval_scope": "acquisition and physical scientific validation only",
    "historical_roles_preserved": True,
    "historical_role_field": "historical_role (immutable)",
    "future_eligibility_field": "future_protocol_status",
    "storms": storms,
    "by_historical_role": {
        role: [s for s, r in HISTORICAL.items() if r == role]
        for role in ("candidate_train", "candidate_val", "candidate_test", "development_only")
    },
    "scientific_warnings": [
        f"The proposed training group ({', '.join(s for s, r in HISTORICAL.items() if r == 'candidate_train')}) "
        f"peaks at {max(train_peaks):.0f} kt, i.e. {imd_category_name(max(train_peaks))} intensity.",
        "The proposed training cohort contains no Extremely Severe Cyclonic Storm (90 kt+) examples; "
        "its per-image wind labels top out in the Very Severe Cyclonic Storm band (64-89 kt).",
        f"Held-out test storms include peaks up to {max(all_peaks):.0f} kt, so evaluation is partly "
        "extrapolation in intensity.",
        "P1.5B storms have informed data-pipeline QA and are not wholly untouched external cases.",
    ],
}
OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print("wrote", OUT)
print(json.dumps(payload["by_historical_role"], indent=1))
for w in payload["scientific_warnings"]:
    print(" -", w)
