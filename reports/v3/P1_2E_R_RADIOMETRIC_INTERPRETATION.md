# VAYUMARG 3.0 — P1.2E-R REPORT 6: RADIOMETRIC CALIBRATION & CLAMPING FLOOR RE-EXAMINATION

**Milestone:** P1.2E-R (Evidence Reconciliation & Blocker Closure)  
**Branch:** `feat/v3-p12e-r-evidence-reconciliation`  
**Author:** Remote-Sensing Calibration Engineer & Radiometric Verification Scientist  
**Date:** November 2026  
**Status:** FULLY RECONCILED — PHYSICAL LUT DIRECTIONALITY VERIFIED  

---

## 1. Discrepancy Investigation & Monotonicity Correction

The P1.2E report narrative stated:
```
"Lower LUT count clamping (<= 921 -> 179.86 K) establishes the lower calibration floor."
```
This description inverted the physical convention of the instrument.

### Authoritative LUT Inspection (`IMG_TIR1_TEMP`):
Direct extraction from raw ISRO MOSDAC granule `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5`:
- **Array Dimensions:** 1,024 10-bit integer count bins ($0 \text{ to } 1023$).
- **Monotonicity:** $\frac{dT}{d(\text{count})} \le 0.0$ across all 1,023 intervals (strictly non-increasing).
- **Physical Sign Convention:** INSAT-3DR Thermal Infrared channels (TIR-1, TIR-2, WV) operate on an **inverted radiometer detector response**:
  - **Low counts** correspond to **high radiance / high brightness temperatures** (warm sea surface / land).
  - **High counts** correspond to **low radiance / low brightness temperatures** (cold high convective cloud tops).

```
Count Range:    0 ------------- 71 --------------------- 920 ---------- 1023
Temperature:    340.06 K (Warm) -> Smooth Decline (K) -> 179.86 K (Cold Floor)
State:          [Warm Clamped]      [Physical Slope]      [Cold Clamped]
```

### Exact Clamping Boundaries:
1. **Warm Saturation Ceiling:** Counts $0 \le \text{count} \le 71$ (72 bins) clamp at $T_{\text{max}} = \mathbf{340.05972\text{ K}}$.
2. **Dynamic Meteorological Response:** Counts $72 \le \text{count} \le 919$ (848 bins) vary smoothly from $340.06\text{ K}$ down to $179.86\text{ K}$.
3. **Cold Calibration Floor:** Counts $\mathbf{920 \le \text{count} \le 1023}$ (104 bins) clamp at $T_{\text{min}} = \mathbf{179.85948\text{ K}}$.

**Reconciliation Conclusion:** The cold calibration floor is produced by **HIGH count indices ($\ge 920$)**, NOT low indices. The previous claim of $\le 921$ was an inverted indexing typo.

---

## 2. Analysis of the Observed 180.00 K Scene Minimum

In the resampled $64 \times 64$ target observation array of Cyclone BIPARJOY:
- Observed scene minimum: $T_{\min} = \mathbf{180.00\text{ K}}$.
- Target pixels at floor: Exactly 42 pixels ($1.03\%$) in the central dense overcast (CDO).

### Causality Deconstruction:
1. **Physical Cloud-Top Temperatures:** Deep convective overshooting tops in Category 2+ tropical cyclones frequently drop below $180\text{ K}$ (often reaching $170\text{--}175\text{ K}$).
2. **Sensor Floor Clamping:** Because the INSAT-3DR LUT sets a hard calibration boundary at $179.86\text{ K}$ (counts $\ge 920$), all overshooting tops below $179.86\text{ K}$ are truncated at $179.86\text{ K}$.
3. **Model Normalization Clipping:** The Vayumarg ingestion pipeline enforces an affine clip to $[180.0\text{ K}, 310.0\text{ K}]$, rounding $179.86\text{ K}$ up to $180.00\text{ K}$.
4. **Conclusion:** The $180.00\text{ K}$ minimum is a **hybrid artifact of the instrument calibration floor and pipeline polarity clipping**, obscuring deeper overshooting cloud tops.

---

## 3. Empirical Verification of the Variance-Smoothing Hypothesis

The hypothesis that the frozen ConvLSTM suffers from conditional mean variance-smoothing was empirically evaluated by comparing spatial standard deviations and residual distributions between target and prediction:

| Metric | Authentic Target Observation | Frozen ConvLSTM Prediction | Baseline Persistence-0 | Scientific Meaning |
| :--- | :---: | :---: | :---: | :--- |
| **Spatial Mean ($T_{\text{mean}}$)** | $230.55\text{ K}$ | $236.15\text{ K}$ | $231.65\text{ K}$ | ConvLSTM shows a positive warm bias ($+5.60\text{ K}$). |
| **Spatial Minimum ($T_{\min}$)** | **$180.00\text{ K}$** | **$194.91\text{ K}$** | **$180.00\text{ K}$** | **Blunting distortion of $+14.91\text{ K}$ at convective core.** |
| **Spatial Std Dev ($\sigma_T$)** | **$28.32\text{ K}$** | **$23.14\text{ K}$** | **$28.18\text{ K}$** | **18.3% loss of spatial variance under MSE loss.** |
| **Convective Area ($T < 210\text{ K}$)** | $198,125\text{ km}^2$ | $180,781\text{ km}^2$ | $221,094\text{ km}^2$ | Under-prediction of intense convective coverage. |

### Diagnostic Conclusion:
Because the ConvLSTM was trained using mean squared error ($L_2$ norm), the optimal mathematical minimizer is the conditional expectation:
$$\hat{Y} = \mathbb{E}[Y \mid X]$$
This inherently averages across possible convective cell developments, smoothing high-frequency thermal gradients and blunting the sharp cold peaks of the convective core. Persistence, by preserving the raw unblurred previous frame, maintains true spatial variance ($\sigma_T = 28.18\text{ K}$) and exact cold core minimum ($180.00\text{ K}$).

---

## 4. Automated Guard Enforcement

Automated regression test [`tests/unit/test_p12e_r_reconciliation.py::test_radiometric_lut_monotonicity_and_high_count_clamping`](file:///C:/Users/astra/Desktop/Project/Vayumarg/tests/unit/test_p12e_r_reconciliation.py) now verifies:
1. Monotonic non-increase of `IMG_TIR1_TEMP`.
2. Hard assertion that cold floor ($179.86\text{ K}$) occurs at count indices $920 \le \text{count} \le 1023$.

**Final Gate Status:** `RADIOMETRIC_INTERPRETABILITY_VERIFIED`.
