"""Generate M3 Part G Paired Comparisons, Part H Integration Smoke Tests, and Final Deliverables."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from vayumarg.api.server import app

REPO = Path(__file__).resolve().parents[2]
M3_DIR = REPO / "reports/evaluation_sprint/M3"
M2_PAIRED_CSV = REPO / "reports/evaluation_sprint/E2_2/M2_PER_SAMPLE_PREDICTIONS.csv"


def paired_storm_cluster_diff(
    df: pd.DataFrame,
    y_col: str,
    a_col: str,
    b_col: str,
    storm_col: str = "storm_id",
    n_boot: int = 2000,
) -> dict[str, Any]:
    sub = df[[storm_col, y_col, a_col, b_col]].dropna().copy()
    err_a = np.abs(sub[a_col].values - sub[y_col].values)
    err_b = np.abs(sub[b_col].values - sub[y_col].values)
    diff = err_a - err_b  # negative means A has lower MAE than B
    storms = sub[storm_col].astype(str).values
    uniq = np.unique(storms)
    groups = {s: diff[storms == s] for s in uniq}
    rng = np.random.default_rng(42)
    boots = [
        float(np.mean(np.concatenate([groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)])))
        for _ in range(n_boot)
    ]
    ci_low, ci_high = float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
    return {
        "n_samples": int(len(sub)),
        "n_storms": int(len(uniq)),
        "mae_a": round(float(np.mean(err_a)), 3),
        "mae_b": round(float(np.mean(err_b)), 3),
        "mean_diff_a_minus_b": round(float(np.mean(diff)), 3),
        "ci95_storm_cluster": [round(ci_low, 3), round(ci_high, 3)],
        "statistically_significant": bool(ci_low > 0 or ci_high < 0),
    }


def main() -> None:
    mod_a = json.loads((M3_DIR / "MODEL_A_RESULTS.json").read_text(encoding="utf-8"))
    mod_b = json.loads((M3_DIR / "MODEL_B_RESULTS.json").read_text(encoding="utf-8"))

    # Merge Optuna trials and training curves
    opt_a = pd.read_csv(M3_DIR / "M3_A_OPTUNA_TRIALS.csv")
    opt_b = pd.read_csv(M3_DIR / "M3_B_OPTUNA_TRIALS.csv")
    opt_all = pd.concat([opt_a, opt_b], ignore_index=True)
    opt_all.to_csv(M3_DIR / "OPTUNA_TRIALS.csv", index=False)

    cur_a = pd.read_csv(M3_DIR / "M3_A_TRAINING_CURVES.csv")
    cur_b = pd.read_csv(M3_DIR / "M3_B_TRAINING_CURVES.csv")
    cur_all = pd.concat([cur_a, cur_b], ignore_index=True)
    cur_all.to_csv(M3_DIR / "TRAINING_CURVES.csv", index=False)

    # Merge per-sample predictions
    pred_a = pd.read_csv(M3_DIR / "M3_MODEL_A_TEST_PREDICTIONS.csv")
    pred_b = pd.read_csv(M3_DIR / "M3_MODEL_B_TEST_PREDICTIONS.csv")
    pred_a_tagged = pred_a.assign(task="module_a_tcir")
    pred_b_tagged = pred_b.assign(task="module_b_imd_3min")
    pd.concat([pred_a_tagged, pred_b_tagged], ignore_index=True).to_csv(
        M3_DIR / "PER_SAMPLE_PREDICTIONS.csv", index=False
    )

    # Paired comparisons
    m2_all = pd.read_csv(M2_PAIRED_CSV)
    m2_a = m2_all[m2_all["model_id"].isin(["A1_resnet18_ir1", "A3_resnet18_ir1_wv"]) & (m2_all["seed"] == 42)]
    m2_a1 = m2_a[m2_a["model_id"] == "A1_resnet18_ir1"].reset_index(drop=True)
    m2_a3 = m2_a[m2_a["model_id"] == "A3_resnet18_ir1_wv"].reset_index(drop=True)

    paired_a = {
        "M3_A1_3seed_vs_M3_A2_3seed": paired_storm_cluster_diff(
            pred_a, "y_true_kt", "M3_A1_resnet18_ir1_3seed_ens", "M3_A2_efficientnet_b0_ir1_3seed_ens"
        ),
        "M3_A1_3seed_vs_M3_A3_3seed": paired_storm_cluster_diff(
            pred_a, "y_true_kt", "M3_A1_resnet18_ir1_3seed_ens", "M3_A3_resnet18_ir1_wv_3seed_ens"
        ),
    }
    if len(m2_a1) == len(pred_a):
        pred_a["M2_A1_seed42"] = m2_a1["prediction_kt"].values
        pred_a["M2_A3_seed42"] = m2_a3["prediction_kt"].values
        paired_a["M3_A1_seed42_vs_M2_A1_seed42"] = paired_storm_cluster_diff(
            pred_a, "y_true_kt", "M3_A1_resnet18_ir1_seed42", "M2_A1_seed42"
        )
        paired_a["M3_A3_seed42_vs_M2_A3_seed42"] = paired_storm_cluster_diff(
            pred_a, "y_true_kt", "M3_A3_resnet18_ir1_wv_seed42", "M2_A3_seed42"
        )

    paired_b: dict[str, Any] = {}
    for h in (6, 12, 24):
        paired_b[f"+{h}h_M3_Blend_vs_M3_LGBM"] = paired_storm_cluster_diff(
            pred_b, f"y_p{h}h", f"m3_blend_p{h}h", f"m3_lgbm_s42_p{h}h"
        )
        paired_b[f"+{h}h_M3_LGBM_vs_M3_GRU"] = paired_storm_cluster_diff(
            pred_b, f"y_p{h}h", f"m3_lgbm_s42_p{h}h", f"m3_gru_s42_p{h}h"
        )

    paired_out = {
        "generated_utc": "2026-11-29",
        "bootstrap_resamples": 2000,
        "module_a_tcir": paired_a,
        "module_b_imd_3min": paired_b,
    }
    (M3_DIR / "PAIRED_MODEL_COMPARISONS.json").write_text(json.dumps(paired_out, indent=2), encoding="utf-8")

    # TRAINING_EXPERIMENTS.json
    exp_rec = {
        "generated_utc": "2026-11-29",
        "total_optuna_trials": int(len(opt_all)),
        "module_a_elapsed_seconds": mod_a["elapsed_seconds"],
        "module_b_elapsed_seconds": mod_b["elapsed_seconds"],
        "gpu": mod_a.get("gpu"),
        "tcir_dataset_sha256": mod_a["tcir_dataset_hash_sha256"],
        "insat_dataset_sha256": mod_a["insat_dataset_hash_sha256"],
        "imd_wind_dataset_sha256": mod_b["dataset_hash_sha256"],
    }
    (M3_DIR / "TRAINING_EXPERIMENTS.json").write_text(json.dumps(exp_rec, indent=2), encoding="utf-8")

    # Part H: Integration Smoke Tests
    client = TestClient(app)
    r_tl = client.get("/api/replay/timeline", params={"storm_name": "BIPARJOY"})
    r_step = client.post(
        "/api/replay/step",
        json={
            "storm_name": "BIPARJOY",
            "issue_time_utc": "2023-06-13T00:00:00Z",
            "model_id": "track_hybrid_residual",
            "wind_model_id": "imd_lgbm",
        },
    )
    r_an = client.post(
        "/v1/analysis",
        json={
            "storm_identifier": "BIPARJOY",
            "satellite_asset_ref": "BIPARJOY_20230612_2058_MULTICHANNEL.h5",
            "model_id": "a3_resnet18_ir1_wv",
            "analysis_mode": "ISSUANCE_AWARE_ANALYSIS",
            "issue_time_utc": "2023-06-13T00:00:00Z",
        },
    )
    smoke = {
        "generated_utc": "2026-11-29",
        "timeline_biparjoy": {"status_code": r_tl.status_code, "len": len(r_tl.json().get("timeline", []))},
        "replay_step_biparjoy_b3_lgbm": {
            "status_code": r_step.status_code,
            "active_satellite": r_step.json().get("active_satellite_frame", {}).get("crop_filename"),
            "executed_model_id": r_step.json().get("module_b", {}).get("executed_model_id"),
            "executed_wind_model_id": r_step.json().get("module_b", {}).get("executed_wind_model_id"),
            "wind_predictions_kt": [h["prediction_kt"] for h in r_step.json().get("module_b", {}).get("wind_forecast", [])],
        },
        "v1_analysis_issuance_aware": {
            "status_code": r_an.status_code,
            "availability_status": r_an.json().get("availability_status"),
            "predicted_wind_knots": r_an.json().get("intensity", {}).get("predicted_wind_knots"),
        },
    }
    (M3_DIR / "INTEGRATION_SMOKE_TESTS.json").write_text(json.dumps(smoke, indent=2), encoding="utf-8")
    print("M3 final JSON/CSV artifacts generated successfully.")


if __name__ == "__main__":
    main()
