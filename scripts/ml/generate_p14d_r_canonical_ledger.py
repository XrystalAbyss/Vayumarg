import sys
from pathlib import Path
import json
import hashlib
import torch
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR / "src") not in sys.path:
    sys.path.insert(0, str(BASE_DIR / "src"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples
from scripts.ml.diagnose_p14d_phase3_norm_parity import load_insat_channels_raw, preprocess_tensor

def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1048576):
            h.update(chunk)
    return h.hexdigest()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Load samples
insat_samples = get_authentic_insat_samples()

checkpoints = {
    "NASA_CNN": (BASE_DIR / "models/vayumarg/vision/satellite_cnn_best.pt", None, ["TIR-1"]),
    "T0_P14C": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_ir1.pt", None, ["IR1"]),
    "T1_P14C": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_ir_wv.pt", None, ["IR1", "WV"]),
    "T0_CORRECTED": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t0_corrected.pt", {"mean": 41.40916880891174, "std": 23.521965921243144}, ["IR1"]),
    "T1_CORRECTED": (BASE_DIR / "models/vayumarg/vision/candidates/satellite_cnn_candidate_t1_corrected.pt", {"mean": 41.40916880891174, "std": 23.521965921243144}, ["IR1", "WV"]),
}

# Run raw inference for each model across all 10 authentic frames
ledger_records = []

for model_key, (ckpt_path, norm_params, chs) in checkpoints.items():
    ckpt_hash = compute_sha256(ckpt_path)
    ckpt = torch.load(ckpt_path, map_location=device, weights_only=False)
    
    if model_key == "NASA_CNN":
        from vayumarg.ml.vision.models import CycloneCNNRegressor
        model = CycloneCNNRegressor(pretrained_backbone=False).to(device)
        model.load_state_dict(ckpt["model_state_dict"] if "model_state_dict" in ckpt else ckpt)
    else:
        ablation = ckpt.get("ablation_id", "A0" if len(chs) == 1 else "A1")
        pretrained = ckpt.get("pretrained_backbone", False if "P14C" in model_key else True)
        model = MultispectralCycloneCNN(ablation_id=ablation, pretrained_backbone=pretrained).to(device)
        model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    for s in insat_samples:
        crop_path = BASE_DIR / s["crop_path"]
        crop_hash = compute_sha256(crop_path)
        raw = load_insat_channels_raw(crop_path)
        
        # Preprocess
        if model_key == "NASA_CNN":
            # NASA model expects cold-bright standard format (same as TCIR)
            tensor = preprocess_tensor(raw, ["IR1"], mode="tcir_standard").to(device)
            with torch.no_grad():
                out, _ = model(tensor)
                p_kt = float(out.cpu().numpy().flatten()[0])
        else:
            tensor = preprocess_tensor(raw, chs, mode="tcir_standard").to(device)
            with torch.no_grad():
                out, _ = model(tensor)
                if norm_params is not None:
                    p_kt = float(out.cpu().item() * norm_params["std"] + norm_params["mean"])
                else:
                    p_kt = float(out.cpu().item())

        source_wind = float(s["ground_truth_wind_kt"])
        # In Indian Ocean:
        # IMD uses 3-minute sustained wind.
        # JTWC uses 1-minute sustained wind.
        agency = "IMD" if s["cyclone_name"] in ["BIPARJOY", "AMPHAN", "REMAL", "FANI"] else "JTWC"
        convention = "3-min sustained (IMD RSMC New Delhi)" if agency == "IMD" else "1-min sustained (JTWC)"
        
        err = p_kt - source_wind
        abs_err = abs(err)

        ledger_records.append({
            "model_key": model_key,
            "checkpoint_sha256": ckpt_hash,
            "sample_id": s["sample_id"],
            "canonical_sid": s.get("canonical_sid", "N/A"),
            "cyclone_name": s["cyclone_name"],
            "observation_time_utc": s.get("observation_time_utc", "N/A"),
            "crop_path": s["crop_path"],
            "crop_sha256": crop_hash,
            "channel": "+".join(chs),
            "verifying_agency": agency,
            "wind_averaging_convention": convention,
            "source_wind_kt": source_wind,
            "predicted_wind_kt": round(p_kt, 2),
            "signed_error_kt": round(err, 2),
            "absolute_error_kt": round(abs_err, 2),
        })

df_ledger = pd.DataFrame(ledger_records)
out_csv = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_canonical_insat_prediction_ledger.csv"
out_json = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_canonical_insat_prediction_ledger.json"

df_ledger.to_csv(out_csv, index=False)
with open(out_json, "w") as f:
    json.dump(ledger_records, f, indent=2)

print(f"Generated canonical ledger with {len(ledger_records)} entries.")

# Print aggregated summary directly computed from df_ledger
summary = {}
for m in df_ledger["model_key"].unique():
    sub = df_ledger[df_ledger["model_key"] == m]
    mae = sub["absolute_error_kt"].mean()
    rmse = np.sqrt((sub["signed_error_kt"] ** 2).mean())
    bias = sub["signed_error_kt"].mean()
    summary[m] = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "bias": round(bias, 2),
        "min_pred": round(sub["predicted_wind_kt"].min(), 2),
        "max_pred": round(sub["predicted_wind_kt"].max(), 2),
        "mean_pred": round(sub["predicted_wind_kt"].mean(), 2),
    }
    print(f"Model {m:14s}: MAE = {mae:6.2f} kt, RMSE = {rmse:6.2f} kt, Bias = {bias:6.2f} kt, Range = [{sub['predicted_wind_kt'].min():.2f}, {sub['predicted_wind_kt'].max():.2f}]")

out_summary = BASE_DIR / "reports/v3/p14d_diagnostics/p14dr_canonical_insat_summary.json"
with open(out_summary, "w") as f:
    json.dump(summary, f, indent=2)
