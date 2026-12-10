"""Phase 3: Deterministic Frozen ConvLSTM Inference for Cyclone AMPHAN.

Loads:
- Input tensor: data/derived/amphan_convlstm_t3_input.npy [1, 3, 1, 64, 64]
- Model: models/vayumarg/vision/satellite_convlstm_best.pt (SHA-256: 007aa523...)

Executes:
- 10 deterministic forward passes for latency benchmarking.
- Extracts predicted next-frame image [1, 1, 64, 64] and predicted wind intensity.
- Saves outputs to data/derived/ and records machine-readable audit metadata.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
import numpy as np
import torch

from vayumarg.ml.vision.models import CycloneConvLSTM

CHECKPOINT_PATH = Path("models/vayumarg/vision/satellite_convlstm_best.pt")
INPUT_NPY_PATH = Path("data/derived/amphan_convlstm_t3_input.npy")
OUTPUT_NPY_PATH = Path("data/derived/amphan_convlstm_predicted_t4.npy")
OUTPUT_JSON_PATH = Path("data/manifests/p13c_amphan_inference_audit.json")

EXPECTED_CHECKPOINT_SHA256 = "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"
EXPECTED_INPUT_SHA256 = "d035a15b7f1c6bfc66be20d0aa2c1d4d3d62d391c05f059d9378bc5594b3274d"


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    print("=" * 70)
    print("VAYUMARG P1.3C PHASE 3: AMPHAN FROZEN CONVLSTM INFERENCE")
    print("=" * 70)

    # 1. Verify inputs
    assert CHECKPOINT_PATH.is_file(), f"Missing checkpoint: {CHECKPOINT_PATH}"
    actual_ckpt_sha = compute_sha256(CHECKPOINT_PATH)
    assert actual_ckpt_sha == EXPECTED_CHECKPOINT_SHA256, f"Checkpoint mutated! {actual_ckpt_sha}"
    print(f"Verified Checkpoint: {CHECKPOINT_PATH} (SHA-256={actual_ckpt_sha})")

    assert INPUT_NPY_PATH.is_file(), f"Missing input: {INPUT_NPY_PATH}"
    actual_inp_sha = compute_sha256(INPUT_NPY_PATH)
    assert actual_inp_sha == EXPECTED_INPUT_SHA256, f"Input mutated! {actual_inp_sha}"
    print(f"Verified Input Array: {INPUT_NPY_PATH} (SHA-256={actual_inp_sha})")

    inp_arr = np.load(INPUT_NPY_PATH)
    assert inp_arr.shape == (1, 3, 1, 64, 64)
    assert inp_arr.dtype == np.float32

    # 2. Load model
    device = torch.device("cpu")
    model = CycloneConvLSTM(in_channels=1, hidden_dims=(32, 64))
    ckpt = torch.load(CHECKPOINT_PATH, map_location=device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    inp_t = torch.from_numpy(inp_arr).to(device)

    # 3. Warmup
    with torch.inference_mode():
        _ = model(inp_t)

    # 4. Benchmarking Latency (10 runs)
    latencies = []
    with torch.inference_mode():
        for i in range(10):
            t0 = time.perf_counter()
            pred_wind, pred_frame = model(inp_t)
            t1 = time.perf_counter()
            latencies.append((t1 - t0) * 1000.0)

    pred_wind_kt = float(pred_wind.item())
    pred_frame_arr = pred_frame.squeeze().cpu().numpy()  # [64, 64] float32

    mean_lat = float(np.mean(latencies))
    std_lat = float(np.std(latencies))
    median_lat = float(np.median(latencies))

    print(f"\nInference Results:")
    print(f"  Predicted Wind Speed: {pred_wind_kt:.4f} knots ({pred_wind_kt * 1.852:.2f} km/h)")
    print(f"  Predicted Frame Shape: {pred_frame_arr.shape}")
    print(f"  Predicted Frame Min  : {pred_frame_arr.min():.4f}")
    print(f"  Predicted Frame Max  : {pred_frame_arr.max():.4f}")
    print(f"  Predicted Frame Mean : {pred_frame_arr.mean():.4f}")
    print(f"  Latency (10 runs)   : mean={mean_lat:.2f} ms, median={median_lat:.2f} ms, std={std_lat:.2f} ms")

    # 5. Save output prediction array [1, 1, 64, 64]
    pred_out_4d = pred_frame_arr[np.newaxis, np.newaxis, :, :].astype(np.float32)
    np.save(OUTPUT_NPY_PATH, pred_out_4d)
    out_sha = compute_sha256(OUTPUT_NPY_PATH)
    print(f"\nSaved Output Prediction: {OUTPUT_NPY_PATH} (SHA-256={out_sha})")

    audit = {
        "milestone": "P1.3C",
        "phase": "PHASE_3_FROZEN_INFERENCE",
        "storm": "AMPHAN",
        "checkpoint": {
            "path": str(CHECKPOINT_PATH),
            "sha256": actual_ckpt_sha,
            "architecture": "CycloneConvLSTM-32-64",
        },
        "input": {
            "path": str(INPUT_NPY_PATH),
            "sha256": actual_inp_sha,
            "shape": list(inp_arr.shape),
            "dtype": str(inp_arr.dtype),
        },
        "output": {
            "path": str(OUTPUT_NPY_PATH),
            "sha256": out_sha,
            "shape": list(pred_out_4d.shape),
            "dtype": str(pred_out_4d.dtype),
            "predicted_wind_knots": pred_wind_kt,
            "predicted_wind_kmh": pred_wind_kt * 1.852,
            "frame_min": float(pred_frame_arr.min()),
            "frame_max": float(pred_frame_arr.max()),
            "frame_mean": float(pred_frame_arr.mean()),
        },
        "benchmarking": {
            "device": "cpu",
            "runs": 10,
            "mean_latency_ms": mean_lat,
            "median_latency_ms": median_lat,
            "std_latency_ms": std_lat,
            "all_latencies_ms": latencies,
        },
    }

    OUTPUT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON_PATH, "w") as f:
        json.dump(audit, f, indent=2)
    print(f"Saved inference audit to {OUTPUT_JSON_PATH}")
    print("=" * 70)


if __name__ == "__main__":
    main()
