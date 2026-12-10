# VAYUMARG 3.0 — P1.2E REPORT 3: RADIOMETRIC INTERPRETABILITY & NORMALIZATION AUDIT

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Remote-Sensing Calibration Engineer & Scientific ML Auditor  
**Verdict**: `KELVIN_EQUIVALENT_ONLY`  

---

## 1. Executive Summary

This audit traces the complete data transformation pipeline from raw detector counts to reported forecast errors in Kelvin.

A critical methodological distinction must be drawn:
The reported RMSE and MAE values in Kelvin do **not** represent true physical radiative transfer brightness-temperature errors. Instead, they represent **linearly projected grayscale image reconstruction errors, expressible in Kelvin-equivalent units**.

Furthermore, this audit confirms that the observed minimum of $180.00\text{ K}$ is artificially anchored to the preprocessing clipping floor (and the INSAT-3DR sensor's $179.86\text{ K}$ lower calibration boundary), while the predicted minimum of $194.91\text{ K}$ reflects a combination of training corpus saturation limits and Mean Squared Error variance-smoothing.

---

## 2. End-to-End Transformation Pipeline Decomposition

The transformation pipeline comprises seven distinct steps:

$$\begin{aligned}
\text{INSAT Raw Counts} &\xrightarrow{\text{Step 1}} \text{Physical LUT (Kelvin)} \xrightarrow{\text{Step 2}} \text{Polarity Inversion \& Clip} \xrightarrow{\text{Step 3}} \text{8-bit Quantization} \\
&\xrightarrow{\text{Step 4}} \text{Spatial Resampling} \xrightarrow{\text{Step 5}} \text{Z-Score Standardization} \xrightarrow{\text{Step 6}} \text{ConvLSTM (Sigmoid)} \\
&\xrightarrow{\text{Step 7}} \text{Inverse Projection (Kelvin-Equivalent)}
\end{aligned}$$

| Step | Operation | Mathematical Formula | Reversibility | Information Loss / Artifact |
| :---: | :--- | :--- | :---: | :--- |
| **1** | Calibration LUT Lookup | $T_K = \text{LUT}[\text{Count}_{0\dots 1023}]$ | **Irreversible** | Detector count $\le 921$ clamps to sensor floor ($179.86\text{ K}$). Space fill = 1023. |
| **2** | Polarity Inversion & Clip | $\text{norm}_{01} = \text{clip}\left(\frac{310.0 - T_K}{130.0}, 0.0, 1.0\right)$ | **Irreversible** | Cold clouds ($<180.0\text{ K}$) clamped to 1.0; warm surfaces ($>310.0\text{ K}$) clamped to 0.0. |
| **3** | Grayscale Quantization | $I_8 = \text{uint8}(\text{norm}_{01} \times 255.0)$ | **Irreversible** | 8-bit quantization introduces discrete step size $\Delta T \approx \frac{130}{255} \approx 0.51\text{ K}$. |
| **4** | Spatial Bilinear Resampling | $(201, 201) \to (64, 64)$ via PIL | **Irreversible** | Downsampling by $3.14\times$ ($4\text{ km} \to 12.5\text{ km}$). Sub-grid overshooting cloud tops smoothed. |
| **5** | Standardization | $Z = \frac{I_{01} - 0.45}{0.22}$ | **Reversible** | Pure affine scaling matching NASA training distribution. |
| **6** | ConvLSTM Forward Pass | $\hat{Y} = \sigma(\text{ConvLSTM}(Z)) \in [0, 1]$ | Non-linear | Output bounded in open interval $(0, 1)$ via Sigmoid. |
| **7** | Inverse Kelvin Projection | $\hat{T}_{\text{eq}} = 310.0 - (\hat{Y} \times 130.0)$ | **Reversible** | Linear rescale of grayscale output back into temperature units. |

---

## 3. Radiometric Error Nature: Physical vs. Kelvin-Equivalent

In meteorological remote sensing, genuine physical brightness temperature errors require forward radiative transfer modeling, instrument spectral response function (SRF) deconvolution, and atmospheric correction.

In Vayumarg:
1. The ConvLSTM was trained on DrivenData synthetic/NHC proxy images with an $\mathcal{L}_2$ loss in the normalized domain $[0, 1]$:
   $$\mathcal{L}_{\text{MSE}} = \frac{1}{N} \sum_{i=1}^N (Y_i - \hat{Y}_i)^2$$
2. When the error is expressed in Kelvin:
   $$\text{RMSE}_{\text{Kelvin}} = \sqrt{\frac{1}{N} \sum_{i=1}^N \Big((310 - Y_i \cdot 130) - (310 - \hat{Y}_i \cdot 130)\Big)^2} = 130.0 \times \text{RMSE}_{\text{normalized}}$$
3. **Formal Verification Verdict**:
   $$\text{RMSE}_{\text{Kelvin}} = 130.0 \times 0.13459 = 17.50\text{ K}$$
   This metric is mathematically identical to scaled image error. It must be reported as a **linearly transformed grayscale reconstruction error in Kelvin-equivalent units** (`KELVIN_EQUIVALENT_ONLY`), not an absolute physical radiometric measurement.

---

## 4. Temperature Extremes Analysis ($T_{\text{min}}$: 180.00 K vs. 194.91 K)

The authentic target observation recorded $T_{\text{min}} = 180.00\text{ K}$, whereas the frozen ConvLSTM predicted $T_{\text{min}} = 194.91\text{ K}$ ($\Delta T_{\text{min}} = +14.91\text{ K}$).

### Why the Observed Minimum is Exactly 180.00 K:
- In the native INSAT-3DR granule, the eyewall of Cyclone BIPARJOY exhibited deep convective cloud tops with detector counts $\le 921$, which mapped to the physical calibration floor of $179.86\text{ K}$.
- In Step 2, the formula `np.clip((310.0 - T) / 130.0, 0.0, 1.0)` explicitly clamped $179.86\text{ K}$ to $1.0$ (which corresponds to exactly $180.00\text{ K}$ upon inversion).
- Thus, the observed $180.00\text{ K}$ is an **instrument-and-transform saturation floor**, not an unconstrained physical measurement.

### Why the Predicted Minimum is 194.91 K:
1. **Variance Smoothing Under MSE Loss**:
   Because extreme convective bursting has high spatial and temporal variance, an MSE-optimized network predicts the conditional mean $\mathbb{E}[Y|X]$. Averaging over plausible future convective evolutions inevitably depresses peak values, preventing the network from asserting extreme saturation ($\hat{Y} \to 1.0$).
2. **Sigmoid Saturation Penalty**:
   The output sigmoid requires large logit activations ($z > 3.0$) to reach $\hat{Y} > 0.95$. Under weight regularization ($L_2$ decay), the model settles at a maximum activation of $\hat{Y}_{\text{max}} = 0.8853 \implies 310.0 - (0.8853 \times 130.0) = 194.91\text{ K}$.
3. **Spatial Resampling Attenuation**:
   Resampling from $(201, 201)$ to $(64, 64)$ averages multiple 4-km pixels into single 12.5-km pixels, naturally elevating local minimum temperatures.

---

## 5. Normalized Grayscale vs. Kelvin-Equivalent Summary Table

| Metric / Dimension | Normalized Image Space $[0, 1]$ | Kelvin-Equivalent Space $[180, 310]\text{ K}$ |
| :--- | :---: | :---: |
| **ConvLSTM RMSE** | **0.1346** | **17.50 K** |
| **Persistence-0 RMSE** | **0.1267** | **16.47 K** |
| **Advection RMSE** | **0.1232** | **16.02 K** |
| **Linear Trend RMSE** | **0.1840** | **23.93 K** |
| **ConvLSTM MAE** | 0.1108 | 14.41 K |
| **Persistence-0 MAE** | 0.0950 | 12.35 K |
| **PSNR (Encoding Range)**| **17.42 dB** | **17.42 dB** ($130\text{ K}$ span) |
| **PSNR (Empirical Range)**| **16.64 dB** | **16.64 dB** ($118.8\text{ K}$ span) |
| **SSIM** | **0.5332** | **0.5332** |
| **Persistence Skill Score**| **-0.1293** | **-0.1293** |
