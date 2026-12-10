import hashlib
import json
import re
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import torch

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from vayumarg.module_a import ModuleAInferenceService, ModuleAInferenceRequest
from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples
from scripts.ml.diagnose_p14d_phase3_norm_parity import load_insat_channels_raw, preprocess_tensor

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

def compute_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    digest = h.hexdigest().lower()
    assert len(digest) == 64 and HEX64_RE.match(digest), f"Invalid SHA-256 for {filepath}: {digest}"
    return digest

# 1. Physical Checkpoint Hashing
ckpt_t0_path = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt"
ckpt_t1_path = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt"
ckpt_nasa_path = BASE_DIR / "models/vayumarg/vision/satellite_cnn_best.pt"
ckpt_convlstm_path = BASE_DIR / "models/vayumarg/vision/satellite_convlstm_best.pt"

t0_sha = compute_sha256(ckpt_t0_path)
t1_sha = compute_sha256(ckpt_t1_path)
nasa_sha = compute_sha256(ckpt_nasa_path)
convlstm_sha = compute_sha256(ckpt_convlstm_path)

print("=== STAGE 1A: PHYSICAL CHECKPOINT HASHES ===")
print(f"T0 Corrected: {t0_sha} ({ckpt_t0_path.stat().st_size} bytes)")
print(f"T1 Corrected: {t1_sha} ({ckpt_t1_path.stat().st_size} bytes)")
print(f"NASA Best:    {nasa_sha} ({ckpt_nasa_path.stat().st_size} bytes)")
print(f"ConvLSTM:     {convlstm_sha} ({ckpt_convlstm_path.stat().st_size} bytes)")

# 2. Canonical INSAT Metric Reconciliation
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
insat_samples = get_authentic_insat_samples()

# Load models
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

# Load original collapsed P1.4C T0
ckpt_t0_old_path = BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_ir1.pt"
t0_old_sha = compute_sha256(ckpt_t0_old_path)
ckpt_t0_old = torch.load(ckpt_t0_old_path, map_location=device, weights_only=False)
t0_old_model = MultispectralCycloneCNN(ablation_id="A0", pretrained_backbone=False).to(device)
t0_old_model.load_state_dict(ckpt_t0_old["model_state_dict"])
t0_old_model.eval()

# Production Module A Service
module_a_service = ModuleAInferenceService()

records = []
for s in insat_samples:
    crop_path = BASE_DIR / s["crop_path"]
    crop_sha = compute_sha256(crop_path)
    truth_wind = float(s["ground_truth_wind_kt"])
    
    # 1. Module A Production NASA CNN
    req = ModuleAInferenceRequest(
        storm_id=s["cyclone_name"],
        observation_timestamp_utc="2023-01-01T00:00:00Z",
        asset_reference=str(crop_path),
        channel="TIR-1",
    )
    res_nasa = module_a_service.run_inference(req)
    nasa_pred = float(res_nasa.native_wind_speed_knots)
    
    # 2. Corrected T0
    raw = load_insat_channels_raw(crop_path)
    t0_tensor = preprocess_tensor(raw, ["IR1"], mode="tcir_standard").to(device)
    with torch.no_grad():
        out_t0, _ = t0_model(t0_tensor)
        t0_corr_pred = float(out_t0.cpu().item() * t0_norm["std"] + t0_norm["mean"])
        
    # 3. Corrected T1
    t1_tensor = preprocess_tensor(raw, ["IR1", "WV"], mode="tcir_standard").to(device)
    with torch.no_grad():
        out_t1, _ = t1_model(t1_tensor)
        t1_corr_pred = float(out_t1.cpu().item() * t1_norm["std"] + t1_norm["mean"])
        
    # 4. Old T0 (P1.4C)
    with torch.no_grad():
        out_t0_old, _ = t0_old_model(t0_tensor)
        t0_old_pred = float(out_t0_old.cpu().item())
        
    records.append({
        "sample_id": s["sample_id"],
        "cyclone_name": s["cyclone_name"],
        "observation_time_utc": s.get("observation_time_utc", "N/A"),
        "source_satellite": "INSAT-3DR" if "3RIMG" in s["crop_path"] else "INSAT-3D",
        "crop_path": s["crop_path"],
        "crop_sha256": crop_sha,
        "ground_truth_wind_kt": truth_wind,
        "agency": "IMD",
        "wind_averaging_period": "3-minute sustained",
        "nasa_pred_kt": round(nasa_pred, 2),
        "nasa_err_kt": round(nasa_pred - truth_wind, 2),
        "nasa_abs_err_kt": round(abs(nasa_pred - truth_wind), 2),
        "t0_old_pred_kt": round(t0_old_pred, 2),
        "t0_old_err_kt": round(t0_old_pred - truth_wind, 2),
        "t0_old_abs_err_kt": round(abs(t0_old_pred - truth_wind), 2),
        "t0_corr_pred_kt": round(t0_corr_pred, 2),
        "t0_corr_err_kt": round(t0_corr_pred - truth_wind, 2),
        "t0_corr_abs_err_kt": round(abs(t0_corr_pred - truth_wind), 2),
        "t1_corr_pred_kt": round(t1_corr_pred, 2),
        "t1_corr_err_kt": round(t1_corr_pred - truth_wind, 2),
        "t1_corr_abs_err_kt": round(abs(t1_corr_pred - truth_wind), 2),
    })

df = pd.DataFrame(records)
out_csv = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_canonical_insat_ledger.csv"
out_json = BASE_DIR / "reports/v3/p14d_diagnostics/p14e_canonical_insat_ledger.json"

df.to_csv(out_csv, index=False)
with open(out_json, "w") as f:
    json.dump(records, f, indent=2)

print("\n=== STAGE 1B: CANONICAL INSAT SUMMARY (N=10) ===")
print(f"NASA Production CNN MAE: {df['nasa_abs_err_kt'].mean():.3f} kt (RMSE: {np.sqrt((df['nasa_err_kt']**2).mean()):.2f} kt, Bias: {df['nasa_err_kt'].mean():.2f} kt)")
print(f"Original TCIR T0 MAE:     {df['t0_old_abs_err_kt'].mean():.3f} kt (RMSE: {np.sqrt((df['t0_old_err_kt']**2).mean()):.2f} kt, Bias: {df['t0_old_err_kt'].mean():.2f} kt)")
print(f"Corrected TCIR T0 MAE:    {df['t0_corr_abs_err_kt'].mean():.3f} kt (RMSE: {np.sqrt((df['t0_corr_err_kt']**2).mean()):.2f} kt, Bias: {df['t0_corr_err_kt'].mean():.2f} kt)")
print(f"Corrected TCIR T1 MAE:    {df['t1_corr_abs_err_kt'].mean():.3f} kt (RMSE: {np.sqrt((df['t1_corr_err_kt']**2).mean()):.2f} kt, Bias: {df['t1_corr_err_kt'].mean():.2f} kt)")
