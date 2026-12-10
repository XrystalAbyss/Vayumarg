import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torchvision.transforms.functional as TF
import h5py

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.ml.vision.tcir_dataset import (
    TCIRMultispectralDataset,
    TCIR_CHANNEL_INDICES,
    TCIR_PHYSICAL_BOUNDS,
)
from vayumarg.satellite.crop_engine import MultiChannelCropEngine

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"[DEVICE] Compute device: {device}")

HDF5_PATH = BASE_DIR / "data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5"
MANIFEST_PATH = BASE_DIR / "reports/v3/p14c_preregistered_experiment_manifest.json"

with open(MANIFEST_PATH, "r") as f:
    manifest = json.load(f)

test_storms = manifest["test_storms"]

# Load metadata for test indices
ds_base = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
info_df = ds_base.metadata_df
region_col = "basin" if "basin" in info_df.columns else "region"
io_mask = (info_df[region_col].str.upper() == "IO") & (info_df["lat"] >= 0.0)
io_df = info_df.loc[io_mask]
test_indices = io_df[io_df["sid"].isin(test_storms)].index.tolist()

print(f"[STAGE 4] Loaded NIO held-out test split: {len(test_indices)} frames across {len(test_storms)} storms")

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

# =========================================================================
# PART A: TCIR Central Crop (1560 km vs 800 km FOV) on 444 NIO Test Frames
# =========================================================================
print("\n--- PART A: TCIR FOV Experiment (1560 km Native vs 800 km Central Crop) ---")

def process_tcir_frame(h5, frame_idx, channels, central_crop_pixels=None):
    ch_indices = [TCIR_CHANNEL_INDICES[c] for c in channels]
    raw = h5["matrix"][frame_idx, :, :, ch_indices].astype(np.float32) # (201, 201, C)
    
    # If central_crop_pixels is set (e.g. 103 for 800 km equivalent)
    if central_crop_pixels is not None:
        start = (201 - central_crop_pixels) // 2
        raw = raw[start : start + central_crop_pixels, start : start + central_crop_pixels, :]
        
    tensors = []
    for i, ch_name in enumerate(channels):
        arr = raw[:, :, i]
        nan_mask = np.isnan(arr) | (arr < 0.0) | (arr > 400.0)
        min_k, max_k = TCIR_PHYSICAL_BOUNDS.get(ch_name, (180.0, 310.0))
        clean_arr = np.where(nan_mask, (min_k + max_k) / 2.0, arr)
        norm_arr = np.clip((max_k - clean_arr) / (max_k - min_k), 0.0, 1.0)
        t = torch.from_numpy(norm_arr).unsqueeze(0).float()
        t = TF.resize(t, [128, 128], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
        tensors.append(t)
    tensor = torch.cat(tensors, dim=0)
    # Standardize
    mean = torch.tensor([0.45] * len(channels)).view(-1, 1, 1)
    std = torch.tensor([0.22] * len(channels)).view(-1, 1, 1)
    return (tensor - mean) / std

# Load metadata for test indices
ds_base = TCIRMultispectralDataset(HDF5_PATH, channels="T0", target_size=128)
meta = ds_base.metadata_df.iloc[test_indices]
truth_vmax = meta["vmax"].values.astype(float)

preds_native_t0, preds_cropped_t0 = [], []
preds_native_t1, preds_cropped_t1 = [], []

with h5py.File(HDF5_PATH, "r") as h5:
    for idx in test_indices:
        # Native 201x201 (1560 km)
        t0_nat = process_tcir_frame(h5, idx, ["IR1"]).unsqueeze(0).to(device)
        t1_nat = process_tcir_frame(h5, idx, ["IR1", "WV"]).unsqueeze(0).to(device)
        # Cropped 103x103 (800 km equivalent)
        t0_crp = process_tcir_frame(h5, idx, ["IR1"], central_crop_pixels=103).unsqueeze(0).to(device)
        t1_crp = process_tcir_frame(h5, idx, ["IR1", "WV"], central_crop_pixels=103).unsqueeze(0).to(device)
        
        with torch.no_grad():
            p_t0_nat, _ = t0_model(t0_nat)
            p_t1_nat, _ = t1_model(t1_nat)
            p_t0_crp, _ = t0_model(t0_crp)
            p_t1_crp, _ = t1_model(t1_crp)
            
            preds_native_t0.append(float(p_t0_nat.cpu() * t0_norm["std"] + t0_norm["mean"]))
            preds_native_t1.append(float(p_t1_nat.cpu() * t1_norm["std"] + t1_norm["mean"]))
            preds_cropped_t0.append(float(p_t0_crp.cpu() * t0_norm["std"] + t0_norm["mean"]))
            preds_cropped_t1.append(float(p_t1_crp.cpu() * t1_norm["std"] + t1_norm["mean"]))

p_nat_t0 = np.array(preds_native_t0)
p_crp_t0 = np.array(preds_cropped_t0)
p_nat_t1 = np.array(preds_native_t1)
p_crp_t1 = np.array(preds_cropped_t1)

def calc_stats(pred, true_v):
    err = pred - true_v
    return {
        "mae": round(float(np.abs(err).mean()), 2),
        "rmse": round(float(np.sqrt((err**2).mean())), 2),
        "bias": round(float(err.mean()), 2),
        "median_ae": round(float(np.median(np.abs(err))), 2),
    }

part_a_stats = {
    "T0_1560km_native": calc_stats(p_nat_t0, truth_vmax),
    "T0_800km_cropped": calc_stats(p_crp_t0, truth_vmax),
    "T1_1560km_native": calc_stats(p_nat_t1, truth_vmax),
    "T1_800km_cropped": calc_stats(p_crp_t1, truth_vmax),
}

print(f"  T0 Native 1560 km:  MAE = {part_a_stats['T0_1560km_native']['mae']} kt (Bias: {part_a_stats['T0_1560km_native']['bias']} kt)")
print(f"  T0 Cropped 800 km:  MAE = {part_a_stats['T0_800km_cropped']['mae']} kt (Bias: {part_a_stats['T0_800km_cropped']['bias']} kt)")
print(f"  T1 Native 1560 km:  MAE = {part_a_stats['T1_1560km_native']['mae']} kt (Bias: {part_a_stats['T1_1560km_native']['bias']} kt)")
print(f"  T1 Cropped 800 km:  MAE = {part_a_stats['T1_800km_cropped']['mae']} kt (Bias: {part_a_stats['T1_800km_cropped']['bias']} kt)")

# =========================================================================
# PART B: Authentic INSAT 800 km vs 1560 km Crop Extraction & Evaluation
# =========================================================================
print("\n--- PART B: INSAT FOV Experiment (800 km vs 1560 km native crops) ---")

# Storms with available complete L1B granules
insat_cases = [
    {
        "name": "BIPARJOY",
        "granule": "3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5",
        "lat": 20.6,
        "lon": 67.1,
        "truth_kt": 85.0,
    },
    {
        "name": "AMPHAN",
        "granule": "3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5",
        "lat": 18.2,
        "lon": 87.2,
        "truth_kt": 105.0,
    },
    {
        "name": "TAUKTAE",
        "granule": "3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5",
        "lat": 14.5,
        "lon": 72.8,
        "truth_kt": 80.0,
    },
    {
        "name": "FANI",
        "granule": "3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5",
        "lat": 18.1,
        "lon": 85.6,
        "truth_kt": 100.0,
    },
    {
        "name": "REMAL",
        "granule": "3RIMG_26MAY2024_1802_L1B_STD_V01R00.h5",
        "lat": 21.6,
        "lon": 89.2,
        "truth_kt": 60.0,
    },
    {
        "name": "DANA",
        "granule": "3SIMG_25OCT2024_2330_L1B_STD_V01R00.h5",
        "lat": 21.2,
        "lon": 86.8,
        "truth_kt": 60.0,
    },
]

insat_results = []
insat_raw_dir = BASE_DIR / "data/raw/satellite/insat_real"

crop_engine_800 = MultiChannelCropEngine(extent_km=800.0, target_resolution_km=4.0)
crop_engine_1560 = MultiChannelCropEngine(extent_km=1560.0, target_resolution_km=4.0)

for case in insat_cases:
    granule_path = insat_raw_dir / case["granule"]
    if not granule_path.is_file():
        print(f"Skipping {case['name']}: granule not found: {granule_path}")
        continue
    
    print(f"Processing INSAT case {case['name']} ({case['granule']})...")
    
    try:
        # 1. Extract 800 km crop
        res_800 = crop_engine_800.extract_crop(granule_path, case["lat"], case["lon"], channels=["TIR-1"])
        tir1_800 = res_800.channels["TIR-1"].coregistered_temps_k
        
        # 2. Extract 1560 km crop
        res_1560 = crop_engine_1560.extract_crop(granule_path, case["lat"], case["lon"], channels=["TIR-1"])
        tir1_1560 = res_1560.channels["TIR-1"].coregistered_temps_k
    except Exception as exc:
        print(f"  [ERROR] Failed to extract crops for {case['name']} ({case['granule']}): {exc}")
        continue
    
    # Prepare tensors for T0 model
    def prep_insat_tensor(k_arr):
        # Clip to physical bounds (170 - 310 K)
        clean = np.nan_to_num(k_arr, nan=240.0)
        norm = np.clip((310.0 - clean) / (310.0 - 170.0), 0.0, 1.0)
        t = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).float()
        t = TF.resize(t, [128, 128], interpolation=TF.InterpolationMode.BILINEAR, antialias=True)
        # Standardize (0.45, 0.22)
        return (t - 0.45) / 0.22
        
    t_800 = prep_insat_tensor(tir1_800).to(device)
    t_1560 = prep_insat_tensor(tir1_1560).to(device)
    
    with torch.no_grad():
        p800_norm, _ = t0_model(t_800)
        p1560_norm, _ = t0_model(t_1560)
        
        pred_800 = float(p800_norm.cpu() * t0_norm["std"] + t0_norm["mean"])
        pred_1560 = float(p1560_norm.cpu() * t0_norm["std"] + t0_norm["mean"])
        
    row = {
        "cyclone_name": case["name"],
        "granule": case["granule"],
        "truth_kt": case["truth_kt"],
        "pred_800km_kt": round(pred_800, 2),
        "err_800km_kt": round(pred_800 - case["truth_kt"], 2),
        "abs_err_800km_kt": round(abs(pred_800 - case["truth_kt"]), 2),
        "pred_1560km_kt": round(pred_1560, 2),
        "err_1560km_kt": round(pred_1560 - case["truth_kt"], 2),
        "abs_err_1560km_kt": round(abs(pred_1560 - case["truth_kt"]), 2),
    }
    insat_results.append(row)
    print(f"  {case['name']} (Truth={case['truth_kt']} kt): 800km Pred = {row['pred_800km_kt']} kt (Err: {row['err_800km_kt']} kt) | 1560km Pred = {row['pred_1560km_kt']} kt (Err: {row['err_1560km_kt']} kt)")

df_insat = pd.DataFrame(insat_results)
part_b_stats = {
    "n_cases": len(df_insat),
    "mae_800km": round(float(df_insat["abs_err_800km_kt"].mean()), 2),
    "rmse_800km": round(float(np.sqrt((df_insat["err_800km_kt"]**2).mean())), 2),
    "bias_800km": round(float(df_insat["err_800km_kt"].mean()), 2),
    "mae_1560km": round(float(df_insat["abs_err_1560km_kt"].mean()), 2),
    "rmse_1560km": round(float(np.sqrt((df_insat["err_1560km_kt"]**2).mean())), 2),
    "bias_1560km": round(float(df_insat["err_1560km_kt"].mean()), 2),
    "cases": insat_results,
}

print(f"\nINSAT Summary:")
print(f"  800 km Extent:  MAE = {part_b_stats['mae_800km']} kt, Bias = {part_b_stats['bias_800km']} kt")
print(f"  1560 km Extent: MAE = {part_b_stats['mae_1560km']} kt, Bias = {part_b_stats['bias_1560km']} kt")

out_payload = {
    "part_a_tcir_fov": part_a_stats,
    "part_b_insat_fov": part_b_stats,
}

out_file = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_spatial_fov_experiment.json"
with open(out_file, "w") as f:
    json.dump(out_payload, f, indent=2)

print(f"\nSaved spatial FOV experiment results to {out_file}")
