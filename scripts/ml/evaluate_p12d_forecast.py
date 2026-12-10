"""P1.2D Authentic Forecast Verification & Skill Evaluation Script.

Evaluates the frozen pre-registered ConvLSTM prediction against:
1. Authentic Target Observation (BIPARJOY 2023-06-13 02:58 UTC).
2. Persistence-0 Baseline (T3, 23:58 UTC).
3. Linear Trend Extrapolation Baseline.
4. Advective Persistence Baseline.

Across two formal coordinate frameworks:
- Oracle-Centered Structural Evaluation (storm-centered, 20.9N, 66.9E).
- Position-Aware / Earth-Fixed Verification (stationary grid, 20.6N, 67.0E).
"""

from __future__ import annotations

import json
from pathlib import Path
import h5py
import numpy as np
import torch
import torchvision.transforms as T
from PIL import Image

STANDARDIZED_FILE = Path("data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5")
CROP_T1 = Path("data/processed/satellite/crops/BIPARJOY_20230612_1758_MULTICHANNEL.h5")
CROP_T2 = Path("data/processed/satellite/crops/BIPARJOY_20230612_2058_MULTICHANNEL.h5")
CROP_T3 = Path("data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5")
CROP_T4_ORACLE = Path("data/processed/satellite/crops/BIPARJOY_20230613_0258_MULTICHANNEL.h5")
CROP_T4_EARTH = Path("data/processed/satellite/crops/BIPARJOY_20230613_0258_EARTH_FIXED_MULTICHANNEL.h5")

OUT_REPORT = Path("reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json")


def compute_ssim_numpy(img1: np.ndarray, img2: np.ndarray, data_range: float = 1.0, win_size: int = 7) -> float:
    """Compute mean Structural Similarity Index (SSIM) using standard uniform local patch filtering."""
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2

    pad = win_size // 2
    h, w = img1.shape
    ssim_map = np.zeros((h - 2 * pad, w - 2 * pad), dtype=float)

    for i in range(pad, h - pad):
        for j in range(pad, w - pad):
            p1 = img1[i - pad : i + pad + 1, j - pad : j + pad + 1]
            p2 = img2[i - pad : i + pad + 1, j - pad : j + pad + 1]

            mu1 = np.mean(p1)
            mu2 = np.mean(p2)
            sigma1_sq = np.var(p1)
            sigma2_sq = np.var(p2)
            sigma12 = np.mean((p1 - mu1) * (p2 - mu2))

            num = (2.0 * mu1 * mu2 + c1) * (2.0 * sigma12 + c2)
            den = (mu1 ** 2 + mu2 ** 2 + c1) * (sigma1_sq + sigma2_sq + c2)
            ssim_map[i - pad, j - pad] = num / max(1e-8, den)

    return float(np.mean(ssim_map))


def load_tir1_and_to_64x64(crop_path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Load TIR-1 from 201x201 crop, return (T_kelvin_64x64, norm01_64x64)."""
    with h5py.File(crop_path, "r") as f:
        tir1_201 = f["coregistered"]["TIR-1"][:].astype(np.float32)
    norm01_201 = np.clip((310.0 - tir1_201) / 130.0, 0.0, 1.0)
    img = Image.fromarray((norm01_201 * 255.0).astype(np.uint8))
    t_01 = T.Compose([T.Resize((64, 64)), T.ToTensor()])(img).squeeze().numpy()  # [64, 64] in [0, 1]
    t_kelvin = 310.0 - (t_01 * 130.0)
    return t_kelvin, t_01


def compute_metrics(target_k: np.ndarray, pred_k: np.ndarray, target_01: np.ndarray, pred_01: np.ndarray) -> dict:
    """Compute MSE, RMSE, MAE, PSNR, SSIM and structural metrics."""
    diff_k = target_k - pred_k
    mse_k = float(np.mean(diff_k ** 2))
    rmse_k = float(np.sqrt(mse_k))
    mae_k = float(np.mean(np.abs(diff_k)))

    diff_01 = target_01 - pred_01
    mse_01 = float(np.mean(diff_01 ** 2))
    rmse_01 = float(np.sqrt(mse_01))
    mae_01 = float(np.mean(np.abs(diff_01)))

    max_k = 130.0
    psnr_k = float(10.0 * np.log10((max_k ** 2) / max(1e-8, mse_k)))
    val_ssim = compute_ssim_numpy(target_01, pred_01, data_range=1.0)

    t_min_target = float(np.min(target_k))
    t_min_pred = float(np.min(pred_k))
    delta_t_min = float(t_min_pred - t_min_target)

    t_mean_target = float(np.mean(target_k))
    t_mean_pred = float(np.mean(pred_k))
    delta_t_mean = float(t_mean_pred - t_mean_target)

    pix_area = (800.0 / 64.0) ** 2
    area_210_target = float(np.sum(target_k < 210.0) * pix_area)
    area_210_pred = float(np.sum(pred_k < 210.0) * pix_area)
    area_220_target = float(np.sum(target_k < 220.0) * pix_area)
    area_220_pred = float(np.sum(pred_k < 220.0) * pix_area)

    return {
        "mse_kelvin": mse_k,
        "rmse_kelvin": rmse_k,
        "mae_kelvin": mae_k,
        "mse_normalized": mse_01,
        "rmse_normalized": rmse_01,
        "mae_normalized": mae_01,
        "psnr_db": psnr_k,
        "ssim": val_ssim,
        "t_min_target_k": t_min_target,
        "t_min_pred_k": t_min_pred,
        "delta_t_min_k": delta_t_min,
        "t_mean_target_k": t_mean_target,
        "t_mean_pred_k": t_mean_pred,
        "delta_t_mean_k": delta_t_mean,
        "convective_area_210k_target_km2": area_210_target,
        "convective_area_210k_pred_km2": area_210_pred,
        "convective_area_220k_target_km2": area_220_target,
        "convective_area_220k_pred_km2": area_220_pred,
    }


def main():
    print("=" * 70)
    print("VAYUMARG P1.2D: OBSERVED FORECAST VERIFICATION EVALUATION")
    print("=" * 70)

    with h5py.File(STANDARDIZED_FILE, "r") as f:
        pred_01_convlstm = f["predicted_next_frame"][0].astype(np.float32)  # [64, 64]
        pred_wind_convlstm = float(f.attrs["predicted_wind_knots"])
    pred_k_convlstm = 310.0 - (pred_01_convlstm * 130.0)

    t1_k, t1_01 = load_tir1_and_to_64x64(CROP_T1)
    t2_k, t2_01 = load_tir1_and_to_64x64(CROP_T2)
    t3_k, t3_01 = load_tir1_and_to_64x64(CROP_T3)

    target_oracle_k, target_oracle_01 = load_tir1_and_to_64x64(CROP_T4_ORACLE)
    target_earth_k, target_earth_01 = load_tir1_and_to_64x64(CROP_T4_EARTH)

    pers_k = t3_k.copy()
    pers_01 = t3_01.copy()

    trend_01 = np.clip(t3_01 + (t3_01 - t2_01), 0.0, 1.0)
    trend_k = 310.0 - (trend_01 * 130.0)

    shift_r = -round(33.3 / 12.5)  # -3 rows (northward shift)
    shift_c = -round(20.8 / 12.5)  # -2 cols (westward shift)
    advect_01 = np.roll(np.roll(t3_01, shift_r, axis=0), shift_c, axis=1)
    if shift_r < 0:
        advect_01[shift_r:, :] = t3_01[-1:, :]
    elif shift_r > 0:
        advect_01[:shift_r, :] = t3_01[:1, :]
    if shift_c < 0:
        advect_01[:, shift_c:] = t3_01[:, -1:]
    elif shift_c > 0:
        advect_01[:, :shift_c] = t3_01[:, :1]
    advect_k = 310.0 - (advect_01 * 130.0)

    print("\n--- EVALUATION SUITE A: ORACLE-CENTERED STRUCTURAL EVALUATION ---")
    metrics_convlstm_oracle = compute_metrics(target_oracle_k, pred_k_convlstm, target_oracle_01, pred_01_convlstm)
    metrics_pers_oracle = compute_metrics(target_oracle_k, pers_k, target_oracle_01, pers_01)
    metrics_trend_oracle = compute_metrics(target_oracle_k, trend_k, target_oracle_01, trend_01)
    metrics_advect_oracle = compute_metrics(target_oracle_k, advect_k, target_oracle_01, advect_01)

    ss_convlstm_oracle = 1.0 - (metrics_convlstm_oracle["mse_kelvin"] / metrics_pers_oracle["mse_kelvin"])
    ss_trend_oracle = 1.0 - (metrics_trend_oracle["mse_kelvin"] / metrics_pers_oracle["mse_kelvin"])
    ss_advect_oracle = 1.0 - (metrics_advect_oracle["mse_kelvin"] / metrics_pers_oracle["mse_kelvin"])

    print(f"Target T_min: {metrics_convlstm_oracle['t_min_target_k']:.2f} K | T_mean: {metrics_convlstm_oracle['t_mean_target_k']:.2f} K")
    print(f"ConvLSTM     : RMSE={metrics_convlstm_oracle['rmse_kelvin']:.2f} K | MAE={metrics_convlstm_oracle['mae_kelvin']:.2f} K | SSIM={metrics_convlstm_oracle['ssim']:.4f} | Skill={ss_convlstm_oracle:.4f}")
    print(f"Persistence-0: RMSE={metrics_pers_oracle['rmse_kelvin']:.2f} K | MAE={metrics_pers_oracle['mae_kelvin']:.2f} K | SSIM={metrics_pers_oracle['ssim']:.4f} | Skill=0.0000 (Reference)")
    print(f"Linear Trend : RMSE={metrics_trend_oracle['rmse_kelvin']:.2f} K | MAE={metrics_trend_oracle['mae_kelvin']:.2f} K | SSIM={metrics_trend_oracle['ssim']:.4f} | Skill={ss_trend_oracle:.4f}")
    print(f"Advection    : RMSE={metrics_advect_oracle['rmse_kelvin']:.2f} K | MAE={metrics_advect_oracle['mae_kelvin']:.2f} K | SSIM={metrics_advect_oracle['ssim']:.4f} | Skill={ss_advect_oracle:.4f}")

    print("\n--- EVALUATION SUITE B: POSITION-AWARE / EARTH-FIXED VERIFICATION ---")
    metrics_convlstm_earth = compute_metrics(target_earth_k, pred_k_convlstm, target_earth_01, pred_01_convlstm)
    metrics_pers_earth = compute_metrics(target_earth_k, pers_k, target_earth_01, pers_01)
    metrics_trend_earth = compute_metrics(target_earth_k, trend_k, target_earth_01, trend_01)
    metrics_advect_earth = compute_metrics(target_earth_k, advect_k, target_earth_01, advect_01)

    ss_convlstm_earth = 1.0 - (metrics_convlstm_earth["mse_kelvin"] / metrics_pers_earth["mse_kelvin"])
    ss_trend_earth = 1.0 - (metrics_trend_earth["mse_kelvin"] / metrics_pers_earth["mse_kelvin"])
    ss_advect_earth = 1.0 - (metrics_advect_earth["mse_kelvin"] / metrics_pers_earth["mse_kelvin"])

    print(f"Target T_min: {metrics_convlstm_earth['t_min_target_k']:.2f} K | T_mean: {metrics_convlstm_earth['t_mean_target_k']:.2f} K")
    print(f"ConvLSTM     : RMSE={metrics_convlstm_earth['rmse_kelvin']:.2f} K | MAE={metrics_convlstm_earth['mae_kelvin']:.2f} K | SSIM={metrics_convlstm_earth['ssim']:.4f} | Skill={ss_convlstm_earth:.4f}")
    print(f"Persistence-0: RMSE={metrics_pers_earth['rmse_kelvin']:.2f} K | MAE={metrics_pers_earth['mae_kelvin']:.2f} K | SSIM={metrics_pers_earth['ssim']:.4f} | Skill=0.0000 (Reference)")
    print(f"Linear Trend : RMSE={metrics_trend_earth['rmse_kelvin']:.2f} K | MAE={metrics_trend_earth['mae_kelvin']:.2f} K | SSIM={metrics_trend_earth['ssim']:.4f} | Skill={ss_trend_earth:.4f}")
    print(f"Advection    : RMSE={metrics_advect_earth['rmse_kelvin']:.2f} K | MAE={metrics_advect_earth['mae_kelvin']:.2f} K | SSIM={metrics_advect_earth['ssim']:.4f} | Skill={ss_advect_earth:.4f}")

    print("\n--- INTENSITY ESTIMATION AUDIT ---")
    print(f"ConvLSTM Predicted Wind: {pred_wind_convlstm:.2f} knots (1-min sustained space)")
    print(f"IMD Ground-Truth Wind  : 85.00 knots (3-min sustained space)")
    print(f"JTWC Ground-Truth Wind : 88.00 knots (1-min sustained space)")
    print(f"Status: INTENSITY_COMPARISON_NOT_STANDARDIZED (Direct 1-min vs 3-min comparison prohibited)")

    results = {
        "milestone": "P1.2D",
        "storm": "BIPARJOY",
        "target_synoptic_time": "2023-06-13T03:00:00Z",
        "target_acquisition_time": "2023-06-13T02:58:30Z",
        "forecast_issue_time": "2023-06-13T00:15:00Z",
        "actionable_lead_time_minutes": 165.63,
        "intensity": {
            "predicted_wind_convlstm_knots": pred_wind_convlstm,
            "wind_averaging_space_model": "1-minute sustained",
            "ground_truth_imd_3min_knots": 85.0,
            "ground_truth_jtwc_1min_knots": 88.0,
            "status": "INTENSITY_COMPARISON_NOT_STANDARDIZED",
        },
        "oracle_centered_structural_evaluation": {
            "convlstm": {**metrics_convlstm_oracle, "skill_score": ss_convlstm_oracle},
            "persistence_0": {**metrics_pers_oracle, "skill_score": 0.0},
            "linear_trend": {**metrics_trend_oracle, "skill_score": ss_trend_oracle},
            "advective_persistence": {**metrics_advect_oracle, "skill_score": ss_advect_oracle},
        },
        "position_aware_earth_fixed_verification": {
            "convlstm": {**metrics_convlstm_earth, "skill_score": ss_convlstm_earth},
            "persistence_0": {**metrics_pers_earth, "skill_score": 0.0},
            "linear_trend": {**metrics_trend_earth, "skill_score": ss_trend_earth},
            "advective_persistence": {**metrics_advect_earth, "skill_score": ss_advect_earth},
        },
    }

    OUT_REPORT.write_text(json.dumps(results, indent=2))
    print(f"\nSaved raw scientific evaluation JSON to {OUT_REPORT}")
    print("=" * 70)


if __name__ == "__main__":
    main()
