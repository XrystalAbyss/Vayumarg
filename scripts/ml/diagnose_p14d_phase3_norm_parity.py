"""Phase 3: Critical Experiment - No Retraining.

Evaluates existing frozen T0 and T1 checkpoints against 10 authentic INSAT maritime frames
under multiple preprocessing and normalization hypotheses:
1. TCIR Training Standard (Meteorological cold-bright: (max - K)/(max - min) + standardize (mean=0.45, std=0.22))
2. Unstandardized Meteorological ((max - K)/(max - min) in [0, 1])
3. Inverted Radiometric ((K - min)/(max - min) in [0, 1])
4. Inverted Radiometric + Standardize
"""

import json
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
import h5py

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
import sys
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from vayumarg.ml.vision.multispectral_models import MultispectralCycloneCNN
from scripts.ml.train_multispectral_experiment import get_authentic_insat_samples

OUT_DIR = BASE_DIR / "reports" / "v3" / "p14d_diagnostics"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CKPT_T0 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t0_ir1.pt"
CKPT_T1 = BASE_DIR / "models" / "vayumarg" / "vision" / "candidates" / "satellite_cnn_candidate_t1_ir_wv.pt"


def load_insat_channels_raw(crop_path: Path) -> dict[str, np.ndarray]:
    with h5py.File(crop_path, "r") as h5:
        tir1 = h5["native/TIR-1/brightness_temperature_k"][:].astype(np.float32)
        wv = h5["native/WV/brightness_temperature_k"][:].astype(np.float32)
    return {"TIR-1": tir1, "WV": wv}


def preprocess_tensor(
    raw_channels: dict[str, np.ndarray],
    channels: list[str],
    mode: str,
    target_size: int = 128,
) -> torch.Tensor:
    """Preprocess raw Kelvin channels under various normalization hypotheses.
    
    Modes:
    - 'tcir_standard': (max - K)/(max - min) clipped [0, 1], bilinear resize, standardized with mean=0.45, std=0.22
    - 'tcir_unstandardized': (max - K)/(max - min) clipped [0, 1], bilinear resize (no standardization)
    - 'linear_kelvin_clipped': (K - min)/(max - min) clipped [0, 1], bilinear resize
    - 'linear_kelvin_standardized': (K - min)/(max - min) clipped [0, 1], resize, standardize with mean=0.45, std=0.22
    """
    bounds = {
        "IR1": (170.0, 310.0),
        "TIR-1": (170.0, 310.0),
        "WV": (190.0, 260.0),
    }

    tensors = []
    for ch in channels:
        k_key = "TIR-1" if ch in ("IR1", "TIR-1") else "WV"
        arr = raw_channels[k_key]
        min_k, max_k = bounds[k_key]

        if mode == "tcir_standard":
            norm = np.clip((max_k - arr) / (max_k - min_k), 0.0, 1.0)
            t = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).float()
            t = F.interpolate(t, size=(target_size, target_size), mode="bilinear", align_corners=False)
            t = (t - 0.45) / 0.22
        elif mode == "tcir_unstandardized":
            norm = np.clip((max_k - arr) / (max_k - min_k), 0.0, 1.0)
            t = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).float()
            t = F.interpolate(t, size=(target_size, target_size), mode="bilinear", align_corners=False)
        elif mode == "linear_kelvin_clipped":
            norm = np.clip((arr - min_k) / (max_k - min_k), 0.0, 1.0)
            t = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).float()
            t = F.interpolate(t, size=(target_size, target_size), mode="bilinear", align_corners=False)
        elif mode == "linear_kelvin_standardized":
            norm = np.clip((arr - min_k) / (max_k - min_k), 0.0, 1.0)
            t = torch.from_numpy(norm).unsqueeze(0).unsqueeze(0).float()
            t = F.interpolate(t, size=(target_size, target_size), mode="bilinear", align_corners=False)
            t = (t - 0.45) / 0.22
        else:
            raise ValueError(f"Unknown mode: {mode}")

        tensors.append(t.squeeze(0))

    return torch.cat(tensors, dim=0).unsqueeze(0)  # (1, C, H, W)


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    insat_samples = get_authentic_insat_samples()

    # Load frozen T0 and T1 models
    model_t0 = MultispectralCycloneCNN(ablation_id="A0").to(device)
    model_t0.load_state_dict(torch.load(CKPT_T0, map_location=device, weights_only=False)["model_state_dict"])
    model_t0.eval()

    model_t1 = MultispectralCycloneCNN(ablation_id="A1").to(device)
    model_t1.load_state_dict(torch.load(CKPT_T1, map_location=device, weights_only=False)["model_state_dict"])
    model_t1.eval()

    modes = [
        "tcir_standard",
        "tcir_unstandardized",
        "linear_kelvin_clipped",
        "linear_kelvin_standardized",
    ]

    results = {}

    print("=======================================================")
    print("PHASE 3: NORMALIZATION HYPOTHESIS EVALUATION ON INSAT")
    print("=======================================================")

    for mode in modes:
        results[mode] = {"T0": [], "T1": []}
        t0_errors = []
        t1_errors = []
        t0_preds = []
        t1_preds = []
        targets = []

        for sample in insat_samples:
            crop_path = Path(sample["crop_path"])
            raw = load_insat_channels_raw(crop_path)
            truth = float(sample["ground_truth_wind_kt"])
            targets.append(truth)

            # T0 (IR1)
            t_t0 = preprocess_tensor(raw, ["IR1"], mode=mode).to(device)
            with torch.no_grad():
                pred_t0, _ = model_t0(t_t0)
            p0 = float(pred_t0.cpu().item())
            err0 = p0 - truth
            t0_preds.append(p0)
            t0_errors.append(abs(err0))
            results[mode]["T0"].append({
                "sample_id": sample["sample_id"],
                "cyclone": sample["cyclone_name"],
                "truth_kt": truth,
                "pred_kt": round(p0, 2),
                "error_kt": round(err0, 2),
            })

            # T1 (IR1+WV)
            t_t1 = preprocess_tensor(raw, ["IR1", "WV"], mode=mode).to(device)
            with torch.no_grad():
                pred_t1, _ = model_t1(t_t1)
            p1 = float(pred_t1.cpu().item())
            err1 = p1 - truth
            t1_preds.append(p1)
            t1_errors.append(abs(err1))
            results[mode]["T1"].append({
                "sample_id": sample["sample_id"],
                "cyclone": sample["cyclone_name"],
                "truth_kt": truth,
                "pred_kt": round(p1, 2),
                "error_kt": round(err1, 2),
            })

        print(f"\n[MODE: {mode}]")
        print(f"  T0 Preds: min={min(t0_preds):.2f}, max={max(t0_preds):.2f}, mean={np.mean(t0_preds):.2f} kt")
        print(f"  T0 MAE:   {np.mean(t0_errors):.2f} kt, Bias: {np.mean(np.array(t0_preds) - np.array(targets)):.2f} kt")
        print(f"  T1 Preds: min={min(t1_preds):.2f}, max={max(t1_preds):.2f}, mean={np.mean(t1_preds):.2f} kt")
        print(f"  T1 MAE:   {np.mean(t1_errors):.2f} kt, Bias: {np.mean(np.array(t1_preds) - np.array(targets)):.2f} kt")

    out_file = OUT_DIR / "p14d_phase3_normalization_experiments.json"
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n[SAVED] Normalization experiment results written to: {out_file}")


if __name__ == "__main__":
    main()
