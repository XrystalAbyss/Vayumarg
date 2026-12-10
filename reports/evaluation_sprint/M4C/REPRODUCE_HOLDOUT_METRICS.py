"""Gate 4: Model-Free Reproducible Holdout Metrics Calculator.

Reads ONLY HOLDOUT_PER_SAMPLE_PREDICTIONS.csv and FROZEN_EVALUATION_PROTOCOL.json
without loading any model weights. Generates HOLDOUT_METRICS.json,
HOLDOUT_STORMWISE_RESULTS.json, and PAIRED_HOLDOUT_COMPARISONS.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

M4C_DIR = Path(__file__).resolve().parent
PRED_CSV = M4C_DIR / "HOLDOUT_PER_SAMPLE_PREDICTIONS.csv"
PROTO_JSON = M4C_DIR / "FROZEN_EVALUATION_PROTOCOL.json"
LAT_JSON = M4C_DIR / "HOLDOUT_LATENCIES.json"


def compute_suite(sub: pd.DataFrame) -> dict[str, Any]:
    valid = sub.dropna(subset=["ground_truth_kt", "predicted_wind_kt"]).copy()
    yt = valid["ground_truth_kt"].values.astype(float)
    yp = valid["predicted_wind_kt"].values.astype(float)
    err = yp - yt
    abs_err = np.abs(err)

    storm_means = valid.assign(abs_err=abs_err).groupby("storm_id")["abs_err"].mean()
    hi_mask = yt >= 64.0
    r_val = round(float(pearsonr(yt, yp)[0]), 4) if len(yt) >= 3 and np.std(yp) > 1e-6 else "NOT_ESTIMABLE"

    return {
        "n_eligible_total": int(len(sub)),
        "n_evaluated_with_gt": int(len(valid)),
        "prediction_failures": int((sub["inference_status"] == "FAILED").sum()),
        "missing_ground_truth_count": int((sub["inference_status"] == "MISSING_GROUND_TRUTH").sum()),
        "storm_equal_mae_kt": round(float(storm_means.mean()), 3) if len(storm_means) else None,
        "sample_mae_kt": round(float(np.mean(abs_err)), 3) if len(abs_err) else None,
        "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 3) if len(err) else None,
        "bias_kt": round(float(np.mean(err)), 3) if len(err) else None,
        "pearson_r": r_val,
        "high_intensity_ge_64kt_n": int(hi_mask.sum()),
        "high_intensity_ge_64kt_mae_kt": round(float(np.mean(abs_err[hi_mask])), 3) if hi_mask.any() else "NOT_ESTIMABLE",
        "per_storm_mae_kt": {str(k): round(float(v), 3) for k, v in storm_means.items()},
    }


def paired_storm_cluster(df_a: pd.DataFrame, df_b: pd.DataFrame, n_boot: int = 2000) -> dict[str, Any]:
    m = df_a[["storm_id", "granule_id", "ground_truth_kt", "predicted_wind_kt"]].merge(
        df_b[["storm_id", "granule_id", "predicted_wind_kt"]],
        on=["storm_id", "granule_id"],
        suffixes=("_a", "_b"),
    ).dropna(subset=["ground_truth_kt", "predicted_wind_kt_a", "predicted_wind_kt_b"])

    ea = np.abs(m["predicted_wind_kt_a"].values - m["ground_truth_kt"].values)
    eb = np.abs(m["predicted_wind_kt_b"].values - m["ground_truth_kt"].values)
    diff = ea - eb  # ExpB minus comparison: negative = ExpB lower error
    storms = m["storm_id"].astype(str).values
    uniq = np.unique(storms)

    # Storm-equal paired diff
    storm_diffs = {s: float(np.mean(diff[storms == s])) for s in uniq}
    groups = {s: diff[storms == s] for s in uniq}
    rng = np.random.default_rng(42)
    boots = [
        float(np.mean(np.concatenate([groups[s] for s in rng.choice(uniq, size=len(uniq), replace=True)])))
        for _ in range(n_boot)
    ]
    return {
        "n_paired_samples": int(len(m)),
        "n_storms": int(len(uniq)),
        "mae_a_sample_kt": round(float(np.mean(ea)), 3),
        "mae_b_sample_kt": round(float(np.mean(eb)), 3),
        "mean_diff_a_minus_b_sample_kt": round(float(np.mean(diff)), 3),
        "mean_diff_a_minus_b_storm_equal_kt": round(float(np.mean(list(storm_diffs.values()))), 3),
        "per_storm_diff_a_minus_b_kt": {s: round(v, 3) for s, v in storm_diffs.items()},
        "exploratory_bootstrap_ci95_kt": [round(float(np.percentile(boots, 2.5)), 3), round(float(np.percentile(boots, 97.5)), 3)],
        "uncertainty_note": "EXPLORATORY_N3_STORMS: With only n=3 storms, bootstrap CIs are exploratory and do not establish statistical significance.",
    }


def main() -> None:
    df = pd.read_csv(PRED_CSV)
    proto = json.loads(PROTO_JSON.read_text(encoding="utf-8"))
    lat = json.loads(LAT_JSON.read_text(encoding="utf-8")) if LAT_JSON.is_file() else {}

    per_seed_metrics: dict[str, Any] = {}
    for (mid, seed), g in df.groupby(["model_id", "seed"]):
        per_seed_metrics[f"{mid}_seed{seed}"] = compute_suite(g)

    # Arithmetic mean 3-seed ensemble in knots for ExpB and ExpC
    ens_frames: dict[str, pd.DataFrame] = {}
    ens_metrics: dict[str, Any] = {}
    for mid in ("ExpB_ResNet18_IR_WV_PartialFT_Bal", "ExpC_ResNet18_IR_WV_BoundedFullFT"):
        sub = df[df["model_id"] == mid]
        ens = sub.groupby(["storm_id", "storm_name", "granule_id"], as_index=False).agg({
            "ground_truth_kt": "first",
            "predicted_wind_kt": "mean",
            "inference_status": "first",
        })
        ens_frames[mid] = ens
        ens_metrics[f"{mid}_3seed_ens"] = compute_suite(ens)

    zs_df = df[df["model_id"] == "M3_A3_resnet18_ir1_wv_seed42"].copy()
    ens_frames["M3_A3_resnet18_ir1_wv_seed42"] = zs_df

    metrics_out = {
        "generated_utc": "2026-11-29",
        "scope": "UNSEEN_SATELLITE_MODULE_A_HOLDOUT (21 crops, 3 storms: MICHAUNG, SHAKHTI, MONTHA)",
        "ensemble_metrics": ens_metrics,
        "baseline_zero_shot": {"M3_A3_resnet18_ir1_wv_seed42": compute_suite(zs_df)},
        "per_seed_metrics": per_seed_metrics,
        "latencies_ms_per_sample": lat,
    }
    (M4C_DIR / "HOLDOUT_METRICS.json").write_text(json.dumps(metrics_out, indent=2), encoding="utf-8")

    # Stormwise table
    stormwise: dict[str, Any] = {}
    for sid, g_zs in zs_df.groupby("storm_id"):
        sname = str(g_zs["storm_name"].iloc[0])
        stormwise[str(sid)] = {
            "storm_name": sname,
            "ExpB_3seed_ens": compute_suite(ens_frames["ExpB_ResNet18_IR_WV_PartialFT_Bal"][ens_frames["ExpB_ResNet18_IR_WV_PartialFT_Bal"]["storm_id"] == sid]),
            "ExpC_3seed_ens": compute_suite(ens_frames["ExpC_ResNet18_IR_WV_BoundedFullFT"][ens_frames["ExpC_ResNet18_IR_WV_BoundedFullFT"]["storm_id"] == sid]),
            "M3_A3_ZeroShot": compute_suite(g_zs),
        }
    (M4C_DIR / "HOLDOUT_STORMWISE_RESULTS.json").write_text(json.dumps(stormwise, indent=2), encoding="utf-8")

    paired_out = {
        "generated_utc": "2026-11-29",
        "convention": proto["paired_difference_convention"],
        "ExpB_vs_ZeroShot_M3_A3": paired_storm_cluster(
            ens_frames["ExpB_ResNet18_IR_WV_PartialFT_Bal"],
            ens_frames["M3_A3_resnet18_ir1_wv_seed42"],
        ),
        "ExpB_vs_ExpC": paired_storm_cluster(
            ens_frames["ExpB_ResNet18_IR_WV_PartialFT_Bal"],
            ens_frames["ExpC_ResNet18_IR_WV_BoundedFullFT"],
        ),
    }
    (M4C_DIR / "PAIRED_HOLDOUT_COMPARISONS.json").write_text(json.dumps(paired_out, indent=2), encoding="utf-8")
    print("Gate 4 model-free reproduction complete.")
    print("ExpB 3-seed ens:", ens_metrics["ExpB_ResNet18_IR_WV_PartialFT_Bal_3seed_ens"]["storm_equal_mae_kt"], "kt (sample:", ens_metrics["ExpB_ResNet18_IR_WV_PartialFT_Bal_3seed_ens"]["sample_mae_kt"], ")")
    print("ExpC 3-seed ens:", ens_metrics["ExpC_ResNet18_IR_WV_BoundedFullFT_3seed_ens"]["storm_equal_mae_kt"], "kt (sample:", ens_metrics["ExpC_ResNet18_IR_WV_BoundedFullFT_3seed_ens"]["sample_mae_kt"], ")")
    print("M3_A3 ZeroShot :", metrics_out["baseline_zero_shot"]["M3_A3_resnet18_ir1_wv_seed42"]["storm_equal_mae_kt"], "kt (sample:", metrics_out["baseline_zero_shot"]["M3_A3_resnet18_ir1_wv_seed42"]["sample_mae_kt"], ")")


if __name__ == "__main__":
    main()
