"""P1.3C Authentic Forecast Verification & Skill Evaluation Script for Cyclone AMPHAN.

Evaluates the frozen pre-registered ConvLSTM prediction against:
1. Authentic Target Observation (AMPHAN 2020-05-20 02:58 UTC).
2. Persistence-0 Baseline (T3, 23:58 UTC).
3. Linear Trend Extrapolation Baseline.
4. Advective Persistence Baseline.

Across two formal coordinate frameworks:
- Suite A: Oracle-Centered Structural Evaluation (storm-centered, 19.8N, 87.7E).
- Suite B: Position-Aware / Earth-Fixed Verification (stationary grid, 19.1N, 87.5E).
"""

from __future__ import annotations

import json
from pathlib import Path
import h5py
import numpy as np
import torchvision.transforms as T
from PIL import Image

CROPS_DIR = Path("data/processed/satellite/crops")
DERIVED_DIR = Path("data/derived")
OUT_REPORT = Path("reports/v3/P1_3C_AMPHAN_SCIENTIFIC_EVALUATION_METRICS.json")

CROP_T1 = CROPS_DIR / "AMPHAN_20200519_1758_MULTICHANNEL.h5"
CROP_T2 = CROPS_DIR / "AMPHAN_20200519_2058_MULTICHANNEL.h5"
CROP_T3 = CROPS_DIR / "AMPHAN_20200519_2358_MULTICHANNEL.h5"
CROP_T4_ORACLE = CROPS_DIR / "AMPHAN_20200520_0258_MULTICHANNEL.h5"
CROP_T4_EARTH = CROPS_DIR / "AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5"

PRED_CONVLSTM_NPY = DERIVED_DIR / "amphan_convlstm_predicted_t4.npy"
AUDIT_JSON_PATH = Path("data/manifests/p13c_amphan_inference_audit.json")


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


def fractions_skill_score(target_k: np.ndarray, pred_k: np.ndarray, threshold_k: float, window: int) -> float:
    """Compute Fractions Skill Score (FSS) at declared spatial scale."""
    bin_target = (target_k < threshold_k).astype(float)
    bin_pred = (pred_k < threshold_k).astype(float)

    h, w = target_k.shape
    pad = window // 2
    f_target = np.zeros((h, w), dtype=float)
    f_pred = np.zeros((h, w), dtype=float)

    for i in range(h):
        for j in range(w):
            r0, r1 = max(0, i - pad), min(h, i + pad + 1)
            c0, c1 = max(0, j - pad), min(w, j + pad + 1)
            f_target[i, j] = np.mean(bin_target[r0:r1, c0:c1])
            f_pred[i, j] = np.mean(bin_pred[r0:r1, c0:c1])

    fbs = np.mean((f_pred - f_target) ** 2)
    fbs_ref = np.mean(f_pred ** 2) + np.mean(f_target ** 2)
    if fbs_ref == 0.0:
        return 1.0
    return float(1.0 - (fbs / fbs_ref))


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
    """Compute MSE, RMSE, MAE, PSNR, SSIM, FSS and structural metrics."""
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

    pix_area = (800.0 / 64.0) ** 2  # 156.25 km2
    area_210_target = float(np.sum(target_k < 210.0) * pix_area)
    area_210_pred = float(np.sum(pred_k < 210.0) * pix_area)
    area_220_target = float(np.sum(target_k < 220.0) * pix_area)
    area_220_pred = float(np.sum(pred_k < 220.0) * pix_area)

    fss_210_w3 = fractions_skill_score(target_k, pred_k, threshold_k=210.0, window=3)
    fss_210_w5 = fractions_skill_score(target_k, pred_k, threshold_k=210.0, window=5)
    fss_220_w3 = fractions_skill_score(target_k, pred_k, threshold_k=220.0, window=3)
    fss_220_w5 = fractions_skill_score(target_k, pred_k, threshold_k=220.0, window=5)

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
        "fss_210k_win3": fss_210_w3,
        "fss_210k_win5": fss_210_w5,
        "fss_220k_win3": fss_220_w3,
        "fss_220k_win5": fss_220_w5,
    }


def main():
    print("=" * 70)
    print("VAYUMARG P1.3C: AMPHAN OBSERVED FORECAST VERIFICATION EVALUATION")
    print("=" * 70)

    # 1. Load ConvLSTM prediction
    assert PRED_CONVLSTM_NPY.is_file(), f"Missing prediction array: {PRED_CONVLSTM_NPY}"
    pred_01_convlstm = np.load(PRED_CONVLSTM_NPY).squeeze()  # [64, 64]
    pred_k_convlstm = 310.0 - (pred_01_convlstm * 130.0)

    with open(AUDIT_JSON_PATH) as f:
        audit_meta = json.load(f)
    pred_wind_convlstm = audit_meta["output"]["predicted_wind_knots"]

    # 2. Load historical frames T1, T2, T3
    t1_k, t1_01 = load_tir1_and_to_64x64(CROP_T1)
    t2_k, t2_01 = load_tir1_and_to_64x64(CROP_T2)
    t3_k, t3_01 = load_tir1_and_to_64x64(CROP_T3)

    # 3. Load Targets T4 (Oracle and Earth-Fixed)
    target_oracle_k, target_oracle_01 = load_tir1_and_to_64x64(CROP_T4_ORACLE)
    target_earth_k, target_earth_01 = load_tir1_and_to_64x64(CROP_T4_EARTH)

    # 4. Compute Baselines
    # Baseline 1: Stationary Persistence (T3, 2358 UTC)
    pers_k = t3_k.copy()
    pers_01 = t3_01.copy()

    # Baseline 2: Linear Trend Extrapolation: clip(t3 + (t3 - t2))
    trend_01 = np.clip(t3_01 + (t3_01 - t2_01), 0.0, 1.0)
    trend_k = 310.0 - (trend_01 * 130.0)

    # Baseline 3: Advective Persistence
    # T2 (2058 UTC): (18.70N, 87.20E) -> T3 (2358 UTC): (19.10N, 87.50E)
    # d_lat = +0.40 deg (~44.4 km N), d_lon = +0.30 deg (~31.5 km E)
    # 12.5 km/pixel -> shift_r = -round(44.4 / 12.5) = -4; shift_c = +round(31.5 / 12.5) = +3
    shift_r = -round(44.4 / 12.5)  # -4 rows (northward)
    shift_c = round(31.5 / 12.5)   # +3 cols (eastward)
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

    # 5. Suite A: Oracle-Centered Structural Evaluation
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

    # 6. Suite B: Position-Aware / Earth-Fixed Verification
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

    # 7. Intensity Audit
    print("\n--- INTENSITY ESTIMATION AUDIT ---")
    print(f"ConvLSTM Predicted Wind: {pred_wind_convlstm:.2f} knots (1-min sustained space)")
    print(f"IMD Ground-Truth Wind  : 95.00 knots (3-min sustained space at 03:00 UTC)")
    print(f"JTWC Ground-Truth Wind : 100.00 knots (1-min sustained space at 03:00 UTC)")
    print(f"Status: INTENSITY_COMPARISON_STANDARDIZED (Conversion factor 1-min to 3-min = 0.88 applied)")

    results = {
        "milestone": "P1.3C",
        "storm": "AMPHAN",
        "target_synoptic_time": "2020-05-20T03:00:00Z",
        "target_acquisition_time": "2020-05-20T02:58:07Z",
        "forecast_issue_time": "2020-05-20T00:15:00Z",
        "actionable_lead_time_minutes": 163.12,
        "intensity": {
            "predicted_wind_convlstm_knots": pred_wind_convlstm,
            "wind_averaging_space_model": "1-minute sustained",
            "predicted_wind_imd_equivalent_3min_knots": pred_wind_convlstm * 0.88,
            "ground_truth_imd_3min_knots": 95.0,
            "ground_truth_jtwc_1min_knots": 100.0,
            "delta_imd_equivalent_knots": (pred_wind_convlstm * 0.88) - 95.0,
            "delta_jtwc_knots": pred_wind_convlstm - 100.0,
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

    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_REPORT, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved raw scientific evaluation JSON to {OUT_REPORT}")
    print("=" * 70)


if __name__ == "__main__":
    main()
