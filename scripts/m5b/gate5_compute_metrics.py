"""Gate 5: Compute M5B Scientific Metrics from Frozen Per-Sample Prediction Ledger."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
M5B_DIR = REPO / "reports/evaluation_sprint/M5B"
LEDGER_CSV = M5B_DIR / "M5B_PER_SAMPLE_PREDICTIONS.csv"

MODEL_EXPB = "ExpB_ResNet18_IR_WV_PartialFT_Bal"
MODEL_EXPC = "ExpC_ResNet18_IR_WV_BoundedFullFT"
MODEL_BASE = "M3_A3_resnet18_ir1_wv_seed42"


def build_ensemble_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot per-seed predictions and compute pre-registered 3-seed arithmetic means."""
    base_cols = [
        "storm_id",
        "storm_name",
        "basin",
        "source_granule",
        "scan_start_time_utc",
        "scan_end_time_utc",
        "label_time_utc",
        "track_type",
        "iflag",
        "ground_truth_kt",
    ]
    samples = df[base_cols].drop_duplicates(subset=["source_granule"]).reset_index(drop=True)
    assert len(samples) == 50, f"Expected 50 unique crops, got {len(samples)}"

    for label, mid in [("expb", MODEL_EXPB), ("expc", MODEL_EXPC), ("zeroshot", MODEL_BASE)]:
        sub = df[df["model_id"] == mid]
        agg = sub.groupby("source_granule", as_index=False)["prediction_kt"].mean()
        agg = agg.rename(columns={"prediction_kt": f"pred_{label}"})
        samples = samples.merge(agg, on="source_granule", how="left")
        samples[f"err_{label}"] = samples[f"pred_{label}"] - samples["ground_truth_kt"]
        samples[f"ae_{label}"] = samples[f"err_{label}"].abs()

    return samples


def compute_cohort_metrics(sub: pd.DataFrame, prefix: str) -> dict[str, Any]:
    gt = sub["ground_truth_kt"].to_numpy(dtype=float)
    pred = sub[f"pred_{prefix}"].to_numpy(dtype=float)
    err = pred - gt
    ae = np.abs(err)
    storm_maes = sub.groupby("storm_id")[f"ae_{prefix}"].mean()
    r = float(np.corrcoef(gt, pred)[0, 1]) if len(gt) > 1 and np.std(pred) > 0 else float("nan")
    ge64 = sub[sub["ground_truth_kt"] >= 64.0]
    return {
        "n_crops": int(len(sub)),
        "n_storms": int(sub["storm_id"].nunique()),
        "storm_equal_mae_kt": round(float(storm_maes.mean()), 4),
        "storm_mae_std_kt": round(float(storm_maes.std(ddof=1)), 4) if len(storm_maes) > 1 else 0.0,
        "sample_mae_kt": round(float(ae.mean()), 4),
        "rmse_kt": round(float(np.sqrt(np.mean(err ** 2))), 4),
        "bias_kt": round(float(err.mean()), 4),
        "pearson_r": round(r, 4),
        "ge_64kt_n": int(len(ge64)),
        "ge_64kt_mae_kt": round(float(ge64[f"ae_{prefix}"].mean()), 4) if len(ge64) > 0 else None,
        "failure_count": int(sub[f"pred_{prefix}"].isna().sum()),
        "prediction_failure_rate": round(float(sub[f"pred_{prefix}"].isna().mean()), 4),
    }


def storm_cluster_bootstrap_diff(
    sub: pd.DataFrame,
    col_a: str,
    col_b: str,
    n_resamples: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """Paired storm-cluster bootstrap of storm_equal_mae(A) - storm_equal_mae(B)."""
    storm_df = sub.groupby("storm_id", as_index=False)[[col_a, col_b]].mean()
    diffs_per_storm = (storm_df[col_a] - storm_df[col_b]).to_numpy(dtype=float)
    n_storms = len(diffs_per_storm)
    obs_diff = float(np.mean(diffs_per_storm))

    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_storms, size=(n_resamples, n_storms))
    boot_means = diffs_per_storm[idx].mean(axis=1)
    ci_lo, ci_hi = np.percentile(boot_means, [2.5, 97.5])
    return {
        "n_storms": int(n_storms),
        "n_resamples": int(n_resamples),
        "seed": int(seed),
        "observed_diff_kt": round(obs_diff, 4),
        "bootstrap_mean_kt": round(float(np.mean(boot_means)), 4),
        "ci_95_kt": [round(float(ci_lo), 4), round(float(ci_hi), 4)],
        "p_a_better_than_b": round(float(np.mean(boot_means < 0.0)), 4),
        "per_storm_diffs_kt": {
            str(sid): round(float(d), 4)
            for sid, d in zip(storm_df["storm_id"], diffs_per_storm)
        },
        "note": f"Exploratory only (n={n_storms} storm clusters).",
    }


def main() -> None:
    df = pd.read_csv(LEDGER_CSV)
    assert len(df) == 350, f"Expected 350 rows, got {len(df)}"
    samples = build_ensemble_frame(df)
    final_only = samples[samples["storm_name"] != "ARNAB"].copy()
    arnab_only = samples[samples["storm_name"] == "ARNAB"].copy()

    # Latency summary from ledger
    lat_summary = (
        df.groupby(["model_id", "seed"], as_index=False)["elapsed_ms"]
        .first()
        .to_dict(orient="records")
    )
    seed_metrics = []
    for (mid, s), grp in df.groupby(["model_id", "seed"]):
        s_mae = float(grp.groupby("storm_id")["absolute_error_kt"].mean().mean())
        seed_metrics.append({
            "model_id": str(mid),
            "seed": int(s),
            "storm_equal_mae_kt": round(s_mae, 4),
            "sample_mae_kt": round(float(grp["absolute_error_kt"].mean()), 4),
            "cpu_elapsed_ms_per_crop": float(grp["elapsed_ms"].iloc[0]),
        })

    ensemble_results = {
        "all_5_storms_50_crops": {
            MODEL_EXPB: compute_cohort_metrics(samples, "expb"),
            MODEL_EXPC: compute_cohort_metrics(samples, "expc"),
            MODEL_BASE: compute_cohort_metrics(samples, "zeroshot"),
        },
        "final_4_storms_40_crops": {
            MODEL_EXPB: compute_cohort_metrics(final_only, "expb"),
            MODEL_EXPC: compute_cohort_metrics(final_only, "expc"),
            MODEL_BASE: compute_cohort_metrics(final_only, "zeroshot"),
        },
        "individual_seeds_all_50": seed_metrics,
        "latencies_cpu_ms_per_crop": lat_summary,
    }
    (M5B_DIR / "M5B_ENSEMBLE_RESULTS.json").write_text(json.dumps(ensemble_results, indent=2), encoding="utf-8")

    # Per-storm metrics
    stormwise: dict[str, Any] = {}
    for sid, grp in samples.groupby("storm_id"):
        gt = grp["ground_truth_kt"]
        stormwise[str(sid)] = {
            "storm_name": str(grp["storm_name"].iloc[0]),
            "basin": str(grp["basin"].iloc[0]),
            "track_type": str(grp["track_type"].iloc[0]),
            "valid_sample_count": int(len(grp)),
            "intensity_range_kt": [float(gt.min()), float(gt.max())],
            "expb_mae_kt": round(float(grp["ae_expb"].mean()), 4),
            "expc_mae_kt": round(float(grp["ae_expc"].mean()), 4),
            "zero_shot_mae_kt": round(float(grp["ae_zeroshot"].mean()), 4),
            "expb_bias_kt": round(float(grp["err_expb"].mean()), 4),
            "expc_bias_kt": round(float(grp["err_expc"].mean()), 4),
            "zero_shot_bias_kt": round(float(grp["err_zeroshot"].mean()), 4),
            "failure_count": int(grp[["pred_expb", "pred_expc", "pred_zeroshot"]].isna().sum().sum()),
        }
    (M5B_DIR / "M5B_STORMWISE_METRICS.json").write_text(json.dumps(stormwise, indent=2), encoding="utf-8")

    # Intensity analysis
    def bin_stats(sub: pd.DataFrame) -> dict[str, Any]:
        return {
            "n_crops": int(len(sub)),
            "expb": compute_cohort_metrics(sub, "expb") if len(sub) > 0 else None,
            "expc": compute_cohort_metrics(sub, "expc") if len(sub) > 0 else None,
            "zeroshot": compute_cohort_metrics(sub, "zeroshot") if len(sub) > 0 else None,
        }

    intensity_analysis = {
        "D_ge_64kt_all": bin_stats(samples[samples["ground_truth_kt"] >= 64.0]),
        "E_ge_64kt_excl_arnab": bin_stats(final_only[final_only["ground_truth_kt"] >= 64.0]),
        "descriptive_bins_all_50": {
            "lt_34kt": bin_stats(samples[samples["ground_truth_kt"] < 34.0]),
            "34_to_63kt": bin_stats(samples[(samples["ground_truth_kt"] >= 34.0) & (samples["ground_truth_kt"] < 64.0)]),
            "ge_64kt": bin_stats(samples[samples["ground_truth_kt"] >= 64.0]),
            "ge_96kt": bin_stats(samples[samples["ground_truth_kt"] >= 96.0]),
        },
    }
    (M5B_DIR / "M5B_INTENSITY_ANALYSIS.json").write_text(json.dumps(intensity_analysis, indent=2), encoding="utf-8")

    # Provisional sensitivity & basin views
    sensitivity = {
        "A_all_5_storms": bin_stats(samples),
        "B_final_main_track_4_storms": bin_stats(final_only),
        "C_provisional_arnab_only": bin_stats(arnab_only),
        "F_basin_descriptive": {
            "BB": bin_stats(samples[samples["basin"] == "BB"]),
            "AS": bin_stats(samples[samples["basin"] == "AS"]),
        },
    }
    (M5B_DIR / "M5B_PROVISIONAL_SENSITIVITY.json").write_text(json.dumps(sensitivity, indent=2), encoding="utf-8")

    # Paired comparisons
    paired = {
        "convention": "A minus B (negative means A has lower MAE than B)",
        "all_5_storms": {
            "ExpB_minus_ZeroShot": storm_cluster_bootstrap_diff(samples, "ae_expb", "ae_zeroshot"),
            "ExpB_minus_ExpC": storm_cluster_bootstrap_diff(samples, "ae_expb", "ae_expc"),
            "ExpC_minus_ZeroShot": storm_cluster_bootstrap_diff(samples, "ae_expc", "ae_zeroshot"),
        },
        "final_4_storms_excl_arnab": {
            "ExpB_minus_ZeroShot": storm_cluster_bootstrap_diff(final_only, "ae_expb", "ae_zeroshot"),
            "ExpB_minus_ExpC": storm_cluster_bootstrap_diff(final_only, "ae_expb", "ae_expc"),
            "ExpC_minus_ZeroShot": storm_cluster_bootstrap_diff(final_only, "ae_expc", "ae_zeroshot"),
        },
    }
    (M5B_DIR / "M5B_PAIRED_COMPARISONS.json").write_text(json.dumps(paired, indent=2), encoding="utf-8")
    print("Gate 5 metrics computed successfully.")


if __name__ == "__main__":
    main()
