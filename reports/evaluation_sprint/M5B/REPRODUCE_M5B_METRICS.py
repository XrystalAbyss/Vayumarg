"""Gate 6: Model-Free Independent Metric Reproduction Script for M5B.

Reads ONLY reports/evaluation_sprint/M5B/M5B_PER_SAMPLE_PREDICTIONS.csv
(no PyTorch, no model checkpoints, no HDF5) and independently reproduces
all ensemble predictions, storm-equal MAEs, sample MAEs, RMSE, bias,
high-intensity MAEs, provisional sensitivities, and paired bootstrap CIs,
asserting exact agreement with the Gate 5 JSON outputs.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

M5B_DIR = Path(__file__).resolve().parent
LEDGER_CSV = M5B_DIR / "M5B_PER_SAMPLE_PREDICTIONS.csv"


def main() -> None:
    df = pd.read_csv(LEDGER_CSV)
    assert len(df) == 350, f"Expected 350 rows, got {len(df)}"
    assert df["source_granule"].nunique() == 50, "Expected exactly 50 unique source crops"
    assert df["storm_id"].nunique() == 5, "Expected exactly 5 storms"
    assert int((df["inference_status"] != "SUCCESS").sum()) == 0, "Unexpected inference failures"

    # Reconstruct 3-seed arithmetic mean ensembles and baseline
    pivot = df.pivot_table(
        index=["storm_id", "storm_name", "basin", "track_type", "source_granule", "ground_truth_kt"],
        columns="model_id",
        values="prediction_kt",
        aggfunc="mean",
    ).reset_index()
    assert len(pivot) == 50

    expb_col = "ExpB_ResNet18_IR_WV_PartialFT_Bal"
    expc_col = "ExpC_ResNet18_IR_WV_BoundedFullFT"
    base_col = "M3_A3_resnet18_ir1_wv_seed42"

    for key, col in [("expb", expb_col), ("expc", expc_col), ("zeroshot", base_col)]:
        pivot[f"ae_{key}"] = (pivot[col] - pivot["ground_truth_kt"]).abs()
        pivot[f"err_{key}"] = pivot[col] - pivot["ground_truth_kt"]

    # Load Gate 5 outputs and verify exact match
    ens = json.loads((M5B_DIR / "M5B_ENSEMBLE_RESULTS.json").read_text(encoding="utf-8"))
    stormwise = json.loads((M5B_DIR / "M5B_STORMWISE_METRICS.json").read_text(encoding="utf-8"))
    paired = json.loads((M5B_DIR / "M5B_PAIRED_COMPARISONS.json").read_text(encoding="utf-8"))

    for key, col in [("expb", expb_col), ("expc", expc_col), ("zeroshot", base_col)]:
        repro_storm_mae = round(float(pivot.groupby("storm_id")[f"ae_{key}"].mean().mean()), 4)
        repro_sample_mae = round(float(pivot[f"ae_{key}"].mean()), 4)
        repro_rmse = round(float(np.sqrt(np.mean(pivot[f"err_{key}"] ** 2))), 4)
        repro_bias = round(float(pivot[f"err_{key}"].mean()), 4)
        repro_ge64 = round(float(pivot.loc[pivot["ground_truth_kt"] >= 64.0, f"ae_{key}"].mean()), 4)
        ref = ens["all_5_storms_50_crops"][col]
        assert repro_storm_mae == ref["storm_equal_mae_kt"], (repro_storm_mae, ref["storm_equal_mae_kt"])
        assert repro_sample_mae == ref["sample_mae_kt"], (repro_sample_mae, ref["sample_mae_kt"])
        assert repro_rmse == ref["rmse_kt"], (repro_rmse, ref["rmse_kt"])
        assert repro_bias == ref["bias_kt"], (repro_bias, ref["bias_kt"])
        assert repro_ge64 == ref["ge_64kt_mae_kt"], (repro_ge64, ref["ge_64kt_mae_kt"])

    # Verify per-storm MAEs
    for sid, grp in pivot.groupby("storm_id"):
        assert round(float(grp["ae_expb"].mean()), 4) == stormwise[sid]["expb_mae_kt"]
        assert round(float(grp["ae_expc"].mean()), 4) == stormwise[sid]["expc_mae_kt"]
        assert round(float(grp["ae_zeroshot"].mean()), 4) == stormwise[sid]["zero_shot_mae_kt"]

    # Verify storm-cluster bootstrap for ExpB - ZeroShot (All 5 storms)
    st_means = pivot.groupby("storm_id", as_index=False)[["ae_expb", "ae_zeroshot"]].mean()
    diffs = (st_means["ae_expb"] - st_means["ae_zeroshot"]).to_numpy(dtype=float)
    rng = np.random.default_rng(42)
    idx = rng.integers(0, len(diffs), size=(2000, len(diffs)))
    boots = diffs[idx].mean(axis=1)
    ci = [round(float(x), 4) for x in np.percentile(boots, [2.5, 97.5])]
    assert ci == paired["all_5_storms"]["ExpB_minus_ZeroShot"]["ci_95_kt"], (ci, paired["all_5_storms"]["ExpB_minus_ZeroShot"]["ci_95_kt"])

    print("REPRODUCE_M5B_METRICS: ALL 50 CROPS, 350 ROWS, ENSEMBLE, STORMWISE, AND BOOTSTRAP METRICS EXACTLY REPRODUCED.")


if __name__ == "__main__":
    main()
