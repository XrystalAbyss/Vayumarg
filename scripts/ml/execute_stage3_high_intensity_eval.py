import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Subset

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import TCIRMultispectralDataset

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[DEVICE] Compute device: {device}")

# 1. Dataset metadata
ds_base = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
df = ds_base.metadata_df
region_col = "basin" if "basin" in df.columns else "region"

# CPAC indices
cpac_mask = (df[region_col].str.upper() == "CPAC")
cpac_indices = df[cpac_mask].index.tolist()
cpac_df = df.loc[cpac_mask]

# SH indices
sh_mask = (df[region_col].str.upper() == "SH")
sh_indices = df[sh_mask].index.tolist()
sh_df = df.loc[sh_mask]

manifest = {
    "cpac": {
        "n_storms": int(cpac_df["sid"].nunique()),
        "n_frames_total": len(cpac_indices),
        "n_frames_ge65": int((cpac_df["vmax"] >= 65).sum()),
        "n_frames_ge90": int((cpac_df["vmax"] >= 90).sum()),
        "n_frames_ge115": int((cpac_df["vmax"] >= 115).sum()),
        "vmax_range": [float(cpac_df["vmax"].min()), float(cpac_df["vmax"].max())],
        "storm_ids": cpac_df["sid"].unique().tolist(),
    },
    "sh": {
        "n_storms": int(sh_df["sid"].nunique()),
        "n_frames_total": len(sh_indices),
        "n_frames_ge65": int((sh_df["vmax"] >= 65).sum()),
        "n_frames_ge90": int((sh_df["vmax"] >= 90).sum()),
        "n_frames_ge115": int((sh_df["vmax"] >= 115).sum()),
        "vmax_range": [float(sh_df["vmax"].min()), float(sh_df["vmax"].max())],
    }
}

manifest_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_external_high_intensity_manifest.json"
with open(manifest_file, "w") as f:
    json.dump(manifest, f, indent=2)
print(f"Locked external evaluation manifest saved to {manifest_file}")

# Load models
ckpt_t0_path = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt"
ckpt_t1_path = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt"

ckpt_t0 = torch.load(ckpt_t0_path, map_location=device, weights_only=False)
t0_model = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=True).to(device)
t0_model.load_state_dict(ckpt_t0["model_state_dict"])
t0_model.eval()
t0_norm = ckpt_t0["target_normalization"]

ckpt_t1 = torch.load(ckpt_t1_path, map_location=device, weights_only=False)
t1_model = MultispectralCycloneCNN(ablation_id="A1", pretrained_backbone=True).to(device)
t1_model.load_state_dict(ckpt_t1["model_state_dict"])
t1_model.eval()
t1_norm = ckpt_t1["target_normalization"]

def evaluate_cohort(cohort_indices, cohort_df, cohort_name):
    print(f"\n=======================================================")
    print(f"EVALUATING COHORT: {cohort_name} (N = {len(cohort_indices)})")
    print(f"=======================================================")
    
    ds_t0 = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
    ds_t1 = TCIRMultispectralDataset(HDF5_PATH, channels="T1", target_size=128)
    
    loader_t0 = DataLoader(Subset(ds_t0, cohort_indices), batch_size=64, shuffle=False)
    loader_t1 = DataLoader(Subset(ds_t1, cohort_indices), batch_size=64, shuffle=False)
    
    # Run T0
    preds_t0 = []
    with torch.no_grad():
        for batch in loader_t0:
            x = batch["tensor"].to(device)
            p_norm, _ = t0_model(x)
            p_kt = p_norm.cpu().numpy().flatten() * t0_norm["std"] + t0_norm["mean"]
            preds_t0.extend(p_kt)
            
    # Run T1
    preds_t1 = []
    with torch.no_grad():
        for batch in loader_t1:
            x = batch["tensor"].to(device)
            p_norm, _ = t1_model(x)
            p_kt = p_norm.cpu().numpy().flatten() * t1_norm["std"] + t1_norm["mean"]
            preds_t1.extend(p_kt)
            
    p0 = np.array(preds_t0)
    p1 = np.array(preds_t1)
    truth = cohort_df.loc[cohort_indices, "vmax"].values.astype(float)
    sids = cohort_df.loc[cohort_indices, "sid"].values
    
    def get_tier_metrics(pred, true_v):
        err = pred - true_v
        abs_err = np.abs(err)
        return {
            "n_frames": int(len(true_v)),
            "truth_mean": round(float(true_v.mean()), 2),
            "pred_mean": round(float(pred.mean()), 2),
            "pred_min": round(float(pred.min()), 2),
            "pred_max": round(float(pred.max()), 2),
            "mae": round(float(abs_err.mean()), 2),
            "rmse": round(float(np.sqrt((err**2).mean())), 2),
            "mean_bias": round(float(err.mean()), 2),
            "median_ae": round(float(np.median(abs_err)), 2),
        }
        
    out = {
        "all_samples": {
            "T0": get_tier_metrics(p0, truth),
            "T1": get_tier_metrics(p1, truth),
        },
        "strong_ge65": {
            "T0": get_tier_metrics(p0[truth >= 65], truth[truth >= 65]),
            "T1": get_tier_metrics(p1[truth >= 65], truth[truth >= 65]),
        },
        "intense_ge90": {
            "T0": get_tier_metrics(p0[truth >= 90], truth[truth >= 90]),
            "T1": get_tier_metrics(p1[truth >= 90], truth[truth >= 90]),
        },
    }
    if np.sum(truth >= 115) > 0:
        out["extreme_ge115"] = {
            "T0": get_tier_metrics(p0[truth >= 115], truth[truth >= 115]),
            "T1": get_tier_metrics(p1[truth >= 115], truth[truth >= 115]),
        }
        
    print(f"  Overall:        T0 MAE = {out['all_samples']['T0']['mae']:.2f} kt (Bias: {out['all_samples']['T0']['mean_bias']:.2f} kt), T1 MAE = {out['all_samples']['T1']['mae']:.2f} kt")
    print(f"  Strong (>=65):  T0 MAE = {out['strong_ge65']['T0']['mae']:.2f} kt (Bias: {out['strong_ge65']['T0']['mean_bias']:.2f} kt, PredMax: {out['strong_ge65']['T0']['pred_max']:.2f} kt)")
    print(f"  Intense (>=90): T0 MAE = {out['intense_ge90']['T0']['mae']:.2f} kt (Bias: {out['intense_ge90']['T0']['mean_bias']:.2f} kt, PredMax: {out['intense_ge90']['T0']['pred_max']:.2f} kt)")
    if "extreme_ge115" in out:
        print(f"  Extreme (>=115): T0 MAE = {out['extreme_ge115']['T0']['mae']:.2f} kt (Bias: {out['extreme_ge115']['T0']['mean_bias']:.2f} kt)")
    return out

eval_results = {}
# 1. Central Pacific (CPAC) - 1,479 frames (Same Northern Hemisphere rotation!)
eval_results["CPAC"] = evaluate_cohort(cpac_indices, cpac_df, "Central Pacific (CPAC)")

# 2. Southern Hemisphere Strong Cohort (4,255 frames >= 65 kt)
# Subsample 1,500 representative frames across all SH strong storms to conserve compute
sh_strong_indices = sh_df[sh_df["vmax"] >= 65].index.tolist()
eval_results["SH_STRONG"] = evaluate_cohort(sh_strong_indices, sh_df, "Southern Hemisphere Strong Cyclones (SH >= 65 kt)")

out_results_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_high_intensity_evaluation.json"
with open(out_results_file, "w") as f:
    json.dump(eval_results, f, indent=2)
print(f"\nSaved high intensity evaluation results to {out_results_file}")
