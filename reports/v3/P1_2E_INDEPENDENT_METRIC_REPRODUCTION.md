# VAYUMARG 3.0 — P1.2E REPORT 1: INDEPENDENT NUMERICAL REPRODUCTION & AUDIT

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Independent Scientific ML Auditor  
**Verdict**: `METRIC_REPRODUCTION_VERIFIED`  

---

## 1. Executive Summary

Milestone P1.2E conducted an independent, clean-room numerical reproduction of all verification scores reported in P1.2D. The reproduction was executed via a dedicated read-only verification harness ([`scripts/ml/verify_p12d_independent.py`](file:///C:/Users/astra/Desktop/Project/Vayumarg/scripts/ml/verify_p12d_independent.py)), parsing the raw unrounded underlying arrays from:
1. Frozen ConvLSTM prediction: `BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5`
2. Authentic target observation: `BIPARJOY_20230613_0258_MULTICHANNEL.h5` (Oracle-centered, $20.9^\circ\text{N}, 66.9^\circ\text{E}$)
3. Authentic target observation: `BIPARJOY_20230613_0258_EARTH_FIXED_MULTICHANNEL.h5` (Earth-fixed, $20.6^\circ\text{N}, 67.0^\circ\text{E}$)
4. Independently reconstructed baselines: Persistence-0, Linear Trend Extrapolation, and Advective Persistence.

All reported P1.2D metrics were successfully reproduced within a maximum absolute numerical tolerance of $\Delta < 0.005\text{ K}$ (well within the declared $\pm 0.05\text{ K}$ threshold).

---

## 2. Independent Numerical Scorecard

### 2.1 Suite A: Oracle-Centered Structural Evaluation ($20.9^\circ\text{N}, 66.9^\circ\text{E}$)

| Method / Model | Reported P1.2D RMSE (K) | Recomputed P1.2E RMSE (K) | Absolute Difference ($\Delta$) | Recomputed MAE (K) | Recomputed SSIM | Recomputed Skill ($\text{SS}_{\text{pers}}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **ConvLSTM (Frozen)** | **17.50 K** | **17.4972 K** | **0.0028 K** | 14.4071 K | **0.5332** | **-0.1293** |
| **Persistence-0 (Ref)** | **16.47 K** | **16.4651 K** | **0.0049 K** | 12.3519 K | 0.4713 | **0.0000** |
| **Advective Persistence**| **16.02 K** | **16.0189 K** | **0.0011 K** | 12.3500 K | 0.4547 | **+0.0535** |
| **Linear Trend** | **23.93 K** | **23.9251 K** | **0.0049 K** | 17.9314 K | 0.3264 | **-1.1114** |

### 2.2 Suite B: Position-Aware Earth-Fixed Verification ($20.6^\circ\text{N}, 67.0^\circ\text{E}$)

| Method / Model | Reported P1.2D RMSE (K) | Recomputed P1.2E RMSE (K) | Absolute Difference ($\Delta$) | Recomputed MAE (K) | Recomputed SSIM | Recomputed Skill ($\text{SS}_{\text{pers}}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **ConvLSTM (Frozen)** | **19.98 K** | **19.9836 K** | **0.0036 K** | 16.5976 K | **0.5286** | **-0.0354** |
| **Persistence-0 (Ref)** | **19.64 K** | **19.6392 K** | **0.0008 K** | 15.0037 K | 0.4548 | **0.0000** |
| **Advective Persistence**| **15.77 K** | **15.7690 K** | **0.0010 K** | 11.8290 K | **0.4810** | **+0.3553** |
| **Linear Trend** | **26.09 K** | **26.0856 K** | **0.0044 K** | 19.2833 K | 0.2861 | **-0.7642** |

---

## 3. PSNR Dynamic Range Investigation

In P1.2D, PSNR was computed as:
$$\text{PSNR}_{130\text{K}} = 10 \cdot \log_{10}\left(\frac{130.0^2}{\text{MSE}}\right) = 17.42\text{ dB}$$

The independent audit investigated whether this range ($130.0\text{ K}$) reflects the true physical scene or the transformation encoding:
1. **Defined Encoding Range ($130.0\text{ K}$)**:
   The affine transform maps $T \in [180.0\text{ K}, 310.0\text{ K}]$ to $[0.0, 1.0]$. The full span is $\Delta T_{\text{enc}} = 310.0 - 180.0 = 130.0\text{ K}$.
2. **Actual Empirical Target Range ($118.78\text{ K}$)**:
   In the resampled $64 \times 64$ target observation array, $T_{\text{min}} = 180.00\text{ K}$ and $T_{\text{max}} = 298.78\text{ K}$, giving an actual physical dynamic range of $\Delta T_{\text{emp}} = 118.78\text{ K}$.
3. **Impact on PSNR**:
   $$\text{PSNR}_{\text{empirical}} = 10 \cdot \log_{10}\left(\frac{118.78^2}{\text{MSE}}\right) = 16.64\text{ dB}$$
   $$\Delta \text{PSNR} = 20 \cdot \log_{10}\left(\frac{118.78}{130.0}\right) = -0.78\text{ dB}$$

**Audit Finding**: While $\text{PSNR}_{130\text{K}}$ correctly evaluates fidelity relative to the normalized model coordinate space, physical reporting should explicitly state whether PSNR is referenced to the $130\text{ K}$ transformation bounds or the empirical scene dynamic range ($118.8\text{ K}$).

---

## 4. Evaluation Domain & Mask Consistency

- **Spatial Extent**: $800.0\text{ km} \times 800.0\text{ km}$ ($64 \times 64$ grid, $12.5\text{ km/pixel}$).
- **Evaluation Mask**: All 4,096 pixels ($100.0\%$) are valid; zero missing pixels or NaNs exist in any candidate field.
- **Coordinate Alignment**: Verified identical corner and center pixel conventions across all methods.
