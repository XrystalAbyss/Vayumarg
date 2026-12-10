"""Gate 0 & Gate 1: Verify HOLDOUT_LOCK.json & Checkpoints Without Opening Holdout, and Freeze Protocol."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
M4A_DIR = REPO / "reports/evaluation_sprint/M4A"
M4B_DIR = REPO / "reports/evaluation_sprint/M4B"
M4C_DIR = REPO / "reports/evaluation_sprint/M4C"
M4C_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for c in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(c)
    return h.hexdigest()


def main() -> None:
    lock = json.loads((M4B_DIR / "HOLDOUT_LOCK.json").read_text(encoding="utf-8"))
    sel = json.loads((M4B_DIR / "SELECTED_CANDIDATES.json").read_text(encoding="utf-8"))
    anc = json.loads((M4B_DIR / "MODEL_ANCESTRY.json").read_text(encoding="utf-8"))
    dev_splits = json.loads((M4B_DIR / "DEVELOPMENT_SPLITS.json").read_text(encoding="utf-8"))
    readiness = json.loads((M4A_DIR / "NEW_CORPUS_READINESS.json").read_text(encoding="utf-8"))

    assert lock["holdout_evaluated"] is False, "Holdout was already evaluated!"
    expected_holdout = ["2023334N08088", "2025275N22068", "2025298N11089"]
    assert sorted(lock["protected_holdout_storms"]) == sorted(expected_holdout)

    # Check zero storm contamination with dev splits
    dev_storms = {s["storm_id"] for f in dev_splits["folds"].values() for s in f["storms"]}
    assert not (set(expected_holdout) & dev_storms), "Holdout storm leaked into development splits!"

    # Verify all 6 finalist checkpoints + M3 parent checkpoint
    ckpt_checks = {}
    for cid, cinfo in sel["selected"].items():
        for s in cinfo["finalist_seeds"]:
            p = REPO / s["checkpoint"]
            actual = sha256_file(p)
            assert actual == s["checkpoint_sha256"], f"Hash mismatch for {p}"
            ckpt_checks[f"{cid}_seed{s['seed']}"] = {"path": str(p.relative_to(REPO)), "sha256": actual, "verified": True}

    m3_parent_p = REPO / "models/vayumarg/candidates/m3/m3_a3_resnet18_ir1_wv_seed42.pt"
    m3_actual = sha256_file(m3_parent_p)
    assert m3_actual == anc["m3_parent_checkpoints"]["m3_a3_resnet18_ir1_wv_seed42"]
    ckpt_checks["M3_A3_resnet18_ir1_wv_seed42"] = {"path": str(m3_parent_p.relative_to(REPO)), "sha256": m3_actual, "verified": True}

    # Verify H5 dataset hash without reading holdout images/labels
    h5_p = REPO / readiness["h5_path"]
    h5_actual = sha256_file(h5_p)
    assert h5_actual == readiness["h5_sha256"]

    # Verify metadata structure (storm counts, no duplicates) without reading usa_wind_kt labels
    meta_df = pd.read_csv(REPO / readiness["csv_path"], usecols=["h5_index", "storm_id", "storm_name", "split", "source_file"])
    te_meta = meta_df[meta_df["split"] == "test"]
    assert len(te_meta) == 21
    assert te_meta["storm_id"].value_counts().to_dict() == {"2023334N08088": 7, "2025275N22068": 7, "2025298N11089": 7}
    assert te_meta["h5_index"].nunique() == 21
    assert te_meta["source_file"].nunique() == 21

    lock_ver = {
        "generated_utc": "2026-11-29",
        "holdout_evaluated_before_gate0": lock["holdout_evaluated"],
        "protected_storms": {"MICHAUNG": "2023334N08088", "SHAKHTI": "2025275N22068", "MONTHA": "2025298N11089"},
        "scope": "UNSEEN_SATELLITE_MODULE_A_HOLDOUT",
        "not_claimed_as": [
            "Unseen end-to-end cyclone holdout (all 3 appear in Module B IMD corpus)",
            "Strict chronological holdout",
            "Operational real-time validation",
        ],
        "expected_counts": {"crops": 21, "storms": 3, "per_storm": 7},
        "train_test_storm_contamination": False,
        "dataset_h5_sha256": h5_actual,
        "checkpoints_verified": ckpt_checks,
        "preflight_passed": True,
    }
    (M4C_DIR / "PRE_EVALUATION_LOCK_VERIFICATION.json").write_text(json.dumps(lock_ver, indent=2), encoding="utf-8")

    protocol = {
        "generated_utc": "2026-11-29",
        "primary_model": "ExpB_ResNet18_IR_WV_PartialFT_Bal",
        "secondary_model": "ExpC_ResNet18_IR_WV_BoundedFullFT",
        "baseline_model": "M3_A3_resnet18_ir1_wv_seed42",
        "ensemble_rule": "Arithmetic mean of 3 frozen seed predictions (42, 123, 777) in knots; fixed prior to test access.",
        "primary_metric": "storm_equal_mae_kt",
        "secondary_metrics": ["sample_mae_kt", "rmse_kt", "bias_kt", "per_storm_mae_kt", "high_intensity_ge_64kt_mae_kt", "pearson_r", "prediction_failures", "cpu_cuda_latency_ms"],
        "paired_difference_convention": "ExpB MAE minus comparison-model MAE (negative = ExpB lower error)",
        "bootstrap_methodology": {"resamples": 2000, "seed": 42, "level": "storm_cluster", "status": "EXPLORATORY_N3_STORMS"},
        "high_intensity_rule": "Report NOT_ESTIMABLE if 0 samples >= 64 kt exist.",
        "preprocessing_contract": lock["preprocessing_contract"],
        "input_processing_hash": hashlib.sha256(json.dumps(lock["preprocessing_contract"], sort_keys=True).encode()).hexdigest(),
    }
    (M4C_DIR / "FROZEN_EVALUATION_PROTOCOL.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    print("Gate 0 & Gate 1 preflight PASSED. Protocol frozen.")


if __name__ == "__main__":
    main()
