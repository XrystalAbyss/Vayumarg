import sys
from pathlib import Path
import json
import torch
import numpy as np
from torch.utils.data import DataLoader, Subset

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports/v3/p14c_preregistered_experiment_manifest.json"

with open(MANIFEST_PATH, "r") as f:
    manifest = json.load(f)

test_storms = manifest["test_storms"]

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[DEVICE] Compute device: {device}")

ds_full = TCIRMultispectralDataset(HDF5_PATH, channels="T1", target_size=128)
info_df = ds_full.metadata_df
region_col = "basin" if "basin" in info_df.columns else "region"
io_mask = (info_df[region_col].str.upper() == "IO") & (info_df["lat"] >= 0.0)
io_df = info_df.loc[io_mask]

train_storms = manifest["train_storms"]
val_storms = manifest["val_storms"]

train_idx = io_df[io_df["sid"].isin(train_storms)].index.tolist()
val_idx = io_df[io_df["sid"].isin(val_storms)].index.tolist()
test_idx = io_df[io_df["sid"].isin(test_storms)].index.tolist()

train_vmax = io_df.loc[train_idx, "vmax"].dropna().values.astype(float)
val_vmax = io_df.loc[val_idx, "vmax"].dropna().values.astype(float)
test_vmax = io_df.loc[test_idx, "vmax"].dropna().values.astype(float)
test_sids = io_df.loc[test_idx, "sid"].values

print(f"Train intensity range: [{train_vmax.min():.1f}, {train_vmax.max():.1f}] kt, mean: {train_vmax.mean():.2f}, median: {np.median(train_vmax):.1f}")
print(f"Val intensity range:   [{val_vmax.min():.1f}, {val_vmax.max():.1f}] kt, mean: {val_vmax.mean():.2f}, median: {np.median(val_vmax):.1f}")
print(f"Test intensity range:  [{test_vmax.min():.1f}, {test_vmax.max():.1f}] kt, mean: {test_vmax.mean():.2f}, median: {np.median(test_vmax):.1f}")

# Train-set median constant baseline
train_median = float(np.median(train_vmax)) # 35.0 kt
baseline_pred = np.full_like(test_vmax, train_median)
base_mae = float(np.mean(np.abs(baseline_pred - test_vmax)))
base_rmse = float(np.sqrt(np.mean((baseline_pred - test_vmax) ** 2)))
base_bias = float(np.mean(baseline_pred - test_vmax))
base_med_ae = float(np.median(np.abs(baseline_pred - test_vmax)))

print(f"\nTrain-Median Baseline (35.0 kt) on Test Split:")
print(f"  MAE: {base_mae:.2f} kt, RMSE: {base_rmse:.2f} kt, Bias: {base_bias:.2f} kt, Median AE: {base_med_ae:.2f} kt")

checkpoints = {
    "T0_CORRECTED": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt", "A0", ["IR1"]),
    "T1_CORRECTED": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt", "A1", ["IR1", "WV"]),
}

results = {
    "cohort_distribution": {
        "train": {
            "n_storms": len(train_storms), "n_frames": len(train_idx),
            "min_kt": float(train_vmax.min()), "max_kt": float(train_vmax.max()),
            "mean_kt": round(float(train_vmax.mean()), 2), "median_kt": round(float(np.median(train_vmax)), 2),
        },
        "val": {
            "n_storms": len(val_storms), "n_frames": len(val_idx),
            "min_kt": float(val_vmax.min()), "max_kt": float(val_vmax.max()),
            "mean_kt": round(float(val_vmax.mean()), 2), "median_kt": round(float(np.median(val_vmax)), 2),
        },
        "test": {
            "n_storms": len(test_storms), "n_frames": len(test_idx),
            "min_kt": float(test_vmax.min()), "max_kt": float(test_vmax.max()),
            "mean_kt": round(float(test_vmax.mean()), 2), "median_kt": round(float(np.median(test_vmax)), 2),
        }
    },
    "median_baseline": {
        "constant_kt": train_median,
        "mae": round(base_mae, 2),
        "rmse": round(base_rmse, 2),
        "mean_bias": round(base_bias, 2),
        "median_ae": round(base_med_ae, 2),
        "per_storm": {},
    },
    "models": {}
}

# Per-storm baseline
for sid in sorted(test_storms):
    mask = (test_sids == sid)
    st_truth = test_vmax[mask]
    results["median_baseline"]["per_storm"][sid] = {
        "n_frames": int(len(st_truth)),
        "truth_mean": round(float(np.mean(st_truth)), 2),
        "mae": round(float(np.mean(np.abs(train_median - st_truth))), 2),
        "bias": round(float(np.mean(train_median - st_truth)), 2),
    }

for name, (ckpt_path, ablation_id, channels) in checkpoints.items():
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    t_mean = ckpt["target_normalization"]["mean"]
    t_std = ckpt["target_normalization"]["std"]
    
    model = MultispectralCycloneCNN(ablation_id=ablation_id, pretrained_backbone=True).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()
    
    ds = TCIRMultispectralDataset(HDF5_PATH, channels=channels, target_size=128)
    loader = DataLoader(Subset(ds, test_idx), batch_size=32, shuffle=False)
    
    preds_list = []
    with torch.no_grad():
        for batch in loader:
            x = batch["tensor"].to(device)
            p_norm, _ = model(x)
            p_kt = p_norm.cpu().numpy().flatten() * t_std + t_mean
            preds_list.extend(p_kt)
            
    preds = np.array(preds_list)
    errs = preds - test_vmax
    abs_errs = np.abs(errs)
    
    mae = float(np.mean(abs_errs))
    rmse = float(np.sqrt(np.mean(errs ** 2)))
    bias = float(np.mean(errs))
    med_ae = float(np.median(abs_errs))
    
    per_storm = {}
    storm_maes = []
    better_count = 0
    
    for sid in sorted(test_storms):
        mask = (test_sids == sid)
        st_truth = test_vmax[mask]
        st_preds = preds[mask]
        st_errs = st_preds - st_truth
        st_mae = float(np.mean(np.abs(st_errs)))
        st_rmse = float(np.sqrt(np.mean(st_errs ** 2)))
        st_bias = float(np.mean(st_errs))
        base_st_mae = results["median_baseline"]["per_storm"][sid]["mae"]
        beats = st_mae < base_st_mae
        if beats:
            better_count += 1
            
        per_storm[sid] = {
            "n_frames": int(len(st_truth)),
            "truth_mean": round(float(np.mean(st_truth)), 2),
            "pred_mean": round(float(np.mean(st_preds)), 2),
            "mae": round(st_mae, 2),
            "rmse": round(st_rmse, 2),
            "bias": round(st_bias, 2),
            "baseline_mae": base_st_mae,
            "beats_baseline": beats,
            "advantage_kt": round(base_st_mae - st_mae, 2),
        }
        storm_maes.append(st_mae)
        
    results["models"][name] = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mean_bias": round(bias, 2),
        "median_ae": round(med_ae, 2),
        "storm_macro_mae": round(float(np.mean(storm_maes)), 2),
        "pred_min": round(float(preds.min()), 2),
        "pred_max": round(float(preds.max()), 2),
        "pred_mean": round(float(preds.mean()), 2),
        "pred_std": round(float(preds.std()), 2),
        "storms_beating_baseline": f"{better_count}/{len(test_storms)}",
        "per_storm": per_storm,
    }
    print(f"\n{name}:")
    print(f"  MAE: {mae:.2f} kt, RMSE: {rmse:.2f} kt, Bias: {bias:.2f} kt, Median AE: {med_ae:.2f} kt")
    print(f"  Storm-Macro MAE: {np.mean(storm_maes):.2f} kt")
    print(f"  Pred range: [{preds.min():.2f}, {preds.max():.2f}], Mean: {preds.mean():.2f}")
    print(f"  Storms beating baseline: {better_count}/{len(test_storms)}")

out_path = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_tcir_test_reproduction.json"
with open(out_path, "w") as f:
    json.dump(results, f, indent=2)
print(f"\nSaved reproduction results to {out_path}")
