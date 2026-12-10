"""Inspect T0 and T1 predictions on the TCIR held-out test split."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Subset

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
import sys
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data" / "raw" / "satellite" / "tcir" / "TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports" / "v3" / "p14c_preregistered_experiment_manifest.json"
CKPT_T0 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt"
CKPT_T1 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_ir_wv.pt"


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with open(MANIFEST_PATH) as f:
        manifest = json.load(f)

    test_storms = manifest["test_storms"]

    ds_t0 = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    info_df = ds_t0.metadata_df
    region_col = "basin" if "basin" in info_df.columns else "region"
    io_mask = (info_df[region_col].str.upper() == "IO") & (info_df["lat"] >= 0.0)
    io_df = info_df.loc[io_mask]

    test_idx = io_df[io_df["sid"].isin(test_storms)].index.tolist()
    print(f"Loaded {len(test_idx)} test frames across {len(test_storms)} storms.")

    test_loader_t0 = DataLoader(Subset(ds_t0, test_idx), batch_size=32, shuffle=False)

    model_t0 = MultispectralCycloneCNN(ablation_id="A0").to(device)
    ckpt_t0 = torch.load(CKPT_T0, map_location=device, weights_only=False)
    model_t0.load_state_dict(ckpt_t0["model_state_dict"])
    model_t0.eval()

    all_preds = []
    all_targets = []
    with torch.no_grad():
        for batch in test_loader_t0:
            x = batch["tensor"].to(device)
            y = batch["wind_kt"].numpy()
            p, _ = model_t0(x)
            all_preds.extend(p.cpu().numpy().flatten())
            all_targets.extend(y.flatten())

    preds = np.array(all_preds)
    targets = np.array(all_targets)

    print("\n--- TCIR Held-Out Test Evaluation for T0 ---")
    print(f"Targets: min={targets.min():.1f}, max={targets.max():.1f}, mean={targets.mean():.2f}, std={targets.std():.2f}")
    print(f"Predictions: min={preds.min():.2f}, max={preds.max():.2f}, mean={preds.mean():.2f}, std={preds.std():.2f}")
    print(f"Errors (pred - target): min={(preds - targets).min():.2f}, max={(preds - targets).max():.2f}")
    print(f"Positive errors count (pred > target): {(preds > targets).sum()} / {len(preds)}")
    print(f"MAE: {np.mean(np.abs(preds - targets)):.2f} kt")
    print(f"RMSE: {np.sqrt(np.mean((preds - targets)**2)):.2f} kt")
    print(f"Mean Bias: {np.mean(preds - targets):.2f} kt")

    # Label-only baselines on the training set
    train_storms = manifest["train_storms"]
    train_df = io_df[io_df["sid"].isin(train_storms)]
    train_vmax = train_df["vmax"].dropna().values.astype(float)
    train_mean = float(np.mean(train_vmax))
    train_median = float(np.median(train_vmax))

    baseline_mean_mae = float(np.mean(np.abs(train_mean - targets)))
    baseline_median_mae = float(np.mean(np.abs(train_median - targets)))

    print("\n--- Label-Only Training Set Baselines on Same Test Split ---")
    print(f"Train set mean wind:   {train_mean:.2f} kt -> Test MAE: {baseline_mean_mae:.2f} kt")
    print(f"Train set median wind: {train_median:.2f} kt -> Test MAE: {baseline_median_mae:.2f} kt")
    print(f"T0 Model Test MAE:     {np.mean(np.abs(preds - targets)):.2f} kt")


if __name__ == "__main__":
    main()
