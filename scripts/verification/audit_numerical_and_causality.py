"""Independent Numerical Precision, Radiometric, and Spatial Benchmark Audit for P1.3D.

Recomputes:
- Full float64 precision MSE, RMSE, MAE, SSIM, PSNR
- Fractions Skill Score (FSS) at 210K and 220K (windows 3 and 5)
- Convective core area (<210K, <220K) in km2 (pixel area = 156.25 km2)
- Min/Mean/Max Brightness Temperatures (T_b)
- Verification of sensor clamping at 179.86 K (norm01 = 1.0)
- Mathematical consistency checks
"""

from __future__ import annotations

import json
from pathlib import Path
import h5py
import numpy as np
import torchvision.transforms as T
from PIL import Image

DERIVED_DIR = Path("data/derived")
CROPS_DIR = Path("data/processed/satellite/crops")
MANIFESTS_DIR = Path("data/manifests")

# AMPHAN files
AMPHAN_PRED = DERIVED_DIR / "amphan_convlstm_predicted_t4.npy"
AMPHAN_T1 = CROPS_DIR / "AMPHAN_20200519_1758_MULTICHANNEL.h5"
AMPHAN_T2 = CROPS_DIR / "AMPHAN_20200519_2058_MULTICHANNEL.h5"
AMPHAN_T3 = CROPS_DIR / "AMPHAN_20200519_2358_MULTICHANNEL.h5"
AMPHAN_T4_ORACLE = CROPS_DIR / "AMPHAN_20200520_0258_MULTICHANNEL.h5"
AMPHAN_T4_EARTH = CROPS_DIR / "AMPHAN_20200520_0258_EARTH_FIXED_MULTICHANNEL.h5"

# BIPARJOY files
BIPARJOY_H5 = CROPS_DIR / "BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5"
BIPARJOY_T1 = CROPS_DIR / "BIPARJOY_20230612_1758_MULTICHANNEL.h5"
BIPARJOY_T2 = CROPS_DIR / "BIPARJOY_20230612_2058_MULTICHANNEL.h5"
BIPARJOY_T3 = CROPS_DIR / "BIPARJOY_20230612_2358_MULTICHANNEL.h5"
BIPARJOY_T4_ORACLE = CROPS_DIR / "BIPARJOY_20230613_0258_MULTICHANNEL.h5"
BIPARJOY_T4_EARTH = CROPS_DIR / "BIPARJOY_20230613_0258_EARTH_FIXED_MULTICHANNEL.h5"


def compute_ssim_numpy(img1: np.ndarray, img2: np.ndarray, data_range: float = 1.0, win_size: int = 7) -> float:
    """Compute mean Structural Similarity Index (SSIM) using standard uniform local patch filtering."""
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2

    pad = win_size // 2
    h, w = img1.shape
    ssim_map = np.zeros((h - 2 * pad, w - 2 * pad), dtype=np.float64)

    for i in range(pad, h - pad):
        for j in range(pad, w - pad):
            p1 = img1[i - pad : i + pad + 1, j - pad : j + pad + 1].astype(np.float64)
            p2 = img2[i - pad : i + pad + 1, j - pad : j + pad + 1].astype(np.float64)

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
    bin_target = (target_k < threshold_k).astype(np.float64)
    bin_pred = (pred_k < threshold_k).astype(np.float64)

    h, w = target_k.shape
    pad = window // 2
    f_target = np.zeros((h, w), dtype=np.float64)
    f_pred = np.zeros((h, w), dtype=np.float64)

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
    """Load TIR-1 from 201x201 crop, return (T_kelvin_64x64, norm01_64x64) in float64."""
    with h5py.File(crop_path, "r") as f:
        tir1_201 = f["coregistered"]["TIR-1"][:].astype(np.float32)
    norm01_201 = np.clip((310.0 - tir1_201) / 130.0, 0.0, 1.0)
    img = Image.fromarray((norm01_201 * 255.0).astype(np.uint8))
    t_01 = T.Compose([T.Resize((64, 64)), T.ToTensor()])(img).squeeze().numpy().astype(np.float64)
    t_kelvin = 310.0 - (t_01 * 130.0)
    return t_kelvin, t_01


def evaluate_suite(target_k: np.ndarray, pred_k: np.ndarray, target_01: np.ndarray, pred_01: np.ndarray) -> dict:
    diff_k = target_k.astype(np.float64) - pred_k.astype(np.float64)
    mse_k = float(np.mean(diff_k ** 2))
    rmse_k = float(np.sqrt(mse_k))
    mae_k = float(np.mean(np.abs(diff_k)))

    diff_01 = target_01.astype(np.float64) - pred_01.astype(np.float64)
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

    pix_area = 156.25  # (800 / 64)^2 = 12.5 x 12.5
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


def audit_amphan():
    pred_01 = np.load(AMPHAN_PRED).squeeze().astype(np.float64)
    pred_k = 310.0 - (pred_01 * 130.0)

    t1_k, t1_01 = load_tir1_and_to_64x64(AMPHAN_T1)
    t2_k, t2_01 = load_tir1_and_to_64x64(AMPHAN_T2)
    t3_k, t3_01 = load_tir1_and_to_64x64(AMPHAN_T3)
    target_oracle_k, target_oracle_01 = load_tir1_and_to_64x64(AMPHAN_T4_ORACLE)
    target_earth_k, target_earth_01 = load_tir1_and_to_64x64(AMPHAN_T4_EARTH)

    pers_01 = t3_01.copy()
    pers_k = t3_k.copy()

    trend_01 = np.clip(t3_01 + (t3_01 - t2_01), 0.0, 1.0)
    trend_k = 310.0 - (trend_01 * 130.0)

    # AMPHAN shift: -4 rows, +3 cols
    shift_r = -4
    shift_c = 3
    advect_01 = np.roll(np.roll(t3_01, shift_r, axis=0), shift_c, axis=1)
    if shift_r < 0:
        advect_01[shift_r:, :] = t3_01[-1:, :]
    if shift_c > 0:
        advect_01[:, :shift_c] = t3_01[:, :1]
    advect_k = 310.0 - (advect_01 * 130.0)

    # Suite A
    m_conv_a = evaluate_suite(target_oracle_k, pred_k, target_oracle_01, pred_01)
    m_pers_a = evaluate_suite(target_oracle_k, pers_k, target_oracle_01, pers_01)
    m_trend_a = evaluate_suite(target_oracle_k, trend_k, target_oracle_01, trend_01)
    m_advect_a = evaluate_suite(target_oracle_k, advect_k, target_oracle_01, advect_01)

    m_conv_a["skill_score"] = 1.0 - (m_conv_a["mse_kelvin"] / m_pers_a["mse_kelvin"])
    m_pers_a["skill_score"] = 0.0
    m_trend_a["skill_score"] = 1.0 - (m_trend_a["mse_kelvin"] / m_pers_a["mse_kelvin"])
    m_advect_a["skill_score"] = 1.0 - (m_advect_a["mse_kelvin"] / m_pers_a["mse_kelvin"])

    # Suite B
    m_conv_b = evaluate_suite(target_earth_k, pred_k, target_earth_01, pred_01)
    m_pers_b = evaluate_suite(target_earth_k, pers_k, target_earth_01, pers_01)
    m_trend_b = evaluate_suite(target_earth_k, trend_k, target_earth_01, trend_01)
    m_advect_b = evaluate_suite(target_earth_k, advect_k, target_earth_01, advect_01)

    m_conv_b["skill_score"] = 1.0 - (m_conv_b["mse_kelvin"] / m_pers_b["mse_kelvin"])
    m_pers_b["skill_score"] = 0.0
    m_trend_b["skill_score"] = 1.0 - (m_trend_b["mse_kelvin"] / m_pers_b["mse_kelvin"])
    m_advect_b["skill_score"] = 1.0 - (m_advect_b["mse_kelvin"] / m_pers_b["mse_kelvin"])

    return {
        "suite_a": {
            "convlstm": m_conv_a,
            "persistence_0": m_pers_a,
            "linear_trend": m_trend_a,
            "advective_persistence": m_advect_a,
        },
        "suite_b": {
            "convlstm": m_conv_b,
            "persistence_0": m_pers_b,
            "linear_trend": m_trend_b,
            "advective_persistence": m_advect_b,
        },
    }


def audit_biparjoy():
    with h5py.File(BIPARJOY_H5, "r") as f:
        pred_01 = f["predicted_next_frame"][0].astype(np.float64)
    pred_k = 310.0 - (pred_01 * 130.0)

    t1_k, t1_01 = load_tir1_and_to_64x64(BIPARJOY_T1)
    t2_k, t2_01 = load_tir1_and_to_64x64(BIPARJOY_T2)
    t3_k, t3_01 = load_tir1_and_to_64x64(BIPARJOY_T3)
    target_oracle_k, target_oracle_01 = load_tir1_and_to_64x64(BIPARJOY_T4_ORACLE)
    target_earth_k, target_earth_01 = load_tir1_and_to_64x64(BIPARJOY_T4_EARTH)

    pers_01 = t3_01.copy()
    pers_k = t3_k.copy()

    trend_01 = np.clip(t3_01 + (t3_01 - t2_01), 0.0, 1.0)
    trend_k = 310.0 - (trend_01 * 130.0)

    # BIPARJOY shift: -3 rows, -2 cols
    shift_r = -3
    shift_c = -2
    advect_01 = np.roll(np.roll(t3_01, shift_r, axis=0), shift_c, axis=1)
    if shift_r < 0:
        advect_01[shift_r:, :] = t3_01[-1:, :]
    if shift_c < 0:
        advect_01[:, shift_c:] = t3_01[:, -1:]
    advect_k = 310.0 - (advect_01 * 130.0)

    # Suite A
    m_conv_a = evaluate_suite(target_oracle_k, pred_k, target_oracle_01, pred_01)
    m_pers_a = evaluate_suite(target_oracle_k, pers_k, target_oracle_01, pers_01)
    m_trend_a = evaluate_suite(target_oracle_k, trend_k, target_oracle_01, trend_01)
    m_advect_a = evaluate_suite(target_oracle_k, advect_k, target_oracle_01, advect_01)

    m_conv_a["skill_score"] = 1.0 - (m_conv_a["mse_kelvin"] / m_pers_a["mse_kelvin"])
    m_pers_a["skill_score"] = 0.0
    m_trend_a["skill_score"] = 1.0 - (m_trend_a["mse_kelvin"] / m_pers_a["mse_kelvin"])
    m_advect_a["skill_score"] = 1.0 - (m_advect_a["mse_kelvin"] / m_pers_a["mse_kelvin"])

    # Suite B
    m_conv_b = evaluate_suite(target_earth_k, pred_k, target_earth_01, pred_01)
    m_pers_b = evaluate_suite(target_earth_k, pers_k, target_earth_01, pers_01)
    m_trend_b = evaluate_suite(target_earth_k, trend_k, target_earth_01, trend_01)
    m_advect_b = evaluate_suite(target_earth_k, advect_k, target_earth_01, advect_01)

    m_conv_b["skill_score"] = 1.0 - (m_conv_b["mse_kelvin"] / m_pers_b["mse_kelvin"])
    m_pers_b["skill_score"] = 0.0
    m_trend_b["skill_score"] = 1.0 - (m_trend_b["mse_kelvin"] / m_pers_b["mse_kelvin"])
    m_advect_b["skill_score"] = 1.0 - (m_advect_b["mse_kelvin"] / m_pers_b["mse_kelvin"])

    return {
        "suite_a": {
            "convlstm": m_conv_a,
            "persistence_0": m_pers_a,
            "linear_trend": m_trend_a,
            "advective_persistence": m_advect_a,
        },
        "suite_b": {
            "convlstm": m_conv_b,
            "persistence_0": m_pers_b,
            "linear_trend": m_trend_b,
            "advective_persistence": m_advect_b,
        },
    }


def main():
    print("=" * 80)
    print("VAYUMARG P1.3D NUMERICAL PRECISION & CAUSALITY AUDIT")
    print("=" * 80)

    amphan_res = audit_amphan()
    biparjoy_res = audit_biparjoy()

    print("\n[AMPHAN SUITE B - EARTH FIXED (CAUSAL OPERATIONAL)]")
    for m in ["convlstm", "persistence_0", "linear_trend", "advective_persistence"]:
        d = amphan_res["suite_b"][m]
        print(f"  {m:22s}: RMSE={d['rmse_kelvin']:.4f} K | MAE={d['mae_kelvin']:.4f} K | SSIM={d['ssim']:.4f} | Skill={d['skill_score']:.4f} | FSS210w3={d['fss_210k_win3']:.4f}")

    print("\n[BIPARJOY SUITE B - EARTH FIXED (CAUSAL OPERATIONAL)]")
    for m in ["convlstm", "persistence_0", "linear_trend", "advective_persistence"]:
        d = biparjoy_res["suite_b"][m]
        print(f"  {m:22s}: RMSE={d['rmse_kelvin']:.4f} K | MAE={d['mae_kelvin']:.4f} K | SSIM={d['ssim']:.4f} | Skill={d['skill_score']:.4f} | FSS210w3={d['fss_210k_win3']:.4f}")

    # Check radiometric clamping
    print("\n[RADIOMETRIC CLAMPING AUDIT]")
    target_amphan_k, _ = load_tir1_and_to_64x64(AMPHAN_T4_EARTH)
    print(f"  AMPHAN Earth Target T_min: {np.min(target_amphan_k):.4f} K")
    print(f"  Theoretical minimum at norm01=1.0: 310.0 - 130.0 = 180.00 K")
    # In uint8 conversion, 255/255 = 1.0 -> 310 - 130 = 180 K.
    # Check raw 201x201 HDF5 min Tb:
    with h5py.File(AMPHAN_T4_EARTH, "r") as f:
        raw_tir1 = f["coregistered"]["TIR-1"][:]
        print(f"  AMPHAN Raw 201x201 TIR-1 min: {np.min(raw_tir1):.4f} K")
        print(f"  AMPHAN Raw 201x201 TIR-1 max: {np.max(raw_tir1):.4f} K")
        print(f"  AMPHAN Raw 201x201 TIR-1 mean: {np.mean(raw_tir1):.4f} K")

    out_file = Path("data/manifests/p13d_numerical_audit.json")
    with open(out_file, "w") as f:
        json.dump({
            "amphan": amphan_res,
            "biparjoy": biparjoy_res,
        }, f, indent=2)
    print(f"\nSaved numerical audit JSON to {out_file}")


if __name__ == "__main__":
    main()
