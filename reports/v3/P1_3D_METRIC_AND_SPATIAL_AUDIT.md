# VAYUMARG 3.0 — P1.3D NUMERICAL & SPATIAL BENCHMARK AUDIT REPORT

**Milestone:** P1.3D Scientific Benchmark Correction, Causal Validation & Research Acceptance  
**Author:** Independent Scientific Verification Engineer & Meteorological Data-Quality Auditor  
**Date:** 2026-11-15  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Status:** COMPLETE & INDEPENDENTLY AUDITED  

---

## 1. Executive Summary

This report delivers the full-precision numerical, radiometric, and spatial benchmark audit for the frozen `satellite_convlstm` model and its physical baselines across Cyclones **AMPHAN (2020)** and **BIPARJOY (2023)**.

All metrics have been recomputed directly from the underlying NumPy arrays at IEEE 754 float64 precision. The audit reveals critical structural properties of the models:
1. **Advective Persistence is the superior spatial model across both ocean basins**: Under operational Earth-Fixed conditions (Suite B), Advective Persistence achieves the lowest RMSE, lowest MAE, highest PSNR, and highest Fractions Skill Score (FSS) for both storms.
2. **ConvLSTM exhibits severe regression to the spatial mean**: While ConvLSTM captures large-scale cloud boundary morphology (yielding moderate SSIM of $0.50$–$0.53$), it suffers from severe intensity and contrast compression, consistently underestimating the deep convective area ($T_b < 210\text{ K}$) by $8.3\%$ to $12.7\%$.
3. **Radiometric clamping at $179.86\text{ K}$ represents a sensor saturation floor**: In INSAT-3DR L1B thermal infrared data, deep convective cores saturate at $\approx 180\text{ K}$. ConvLSTM fails to predict temperatures below $194.35\text{ K}$ for AMPHAN and $198.54\text{ K}$ for BIPARJOY, introducing a $+7$ to $+14\text{ K}$ warm core bias.

---

## 2. Recomputed Full-Precision Benchmark Table

### 2.1 Suite B: Position-Aware / Earth-Fixed Verification (Causal Operational Benchmark)

| Cyclone | Model | RMSE (K) | MAE (K) | PSNR (dB) | SSIM | Skill Score ($SS_{pers0}$) | FSS (210K, w=3) | FSS (210K, w=5) |
|---|---|---|---|---|---|---|---|---|
| **AMPHAN (2020)** | **Advective Persistence** | **18.0757** | **12.8439** | **17.14** | **0.5455** | **+0.2890** | **0.8918** | **0.9180** |
| (Bay of Bengal) | ConvLSTM (Frozen) | 20.2688 | 16.4250 | 16.14 | 0.5035 | +0.1060 | 0.8409 | 0.8733 |
| | Persistence-0 (Ref) | 21.4362 | 15.3586 | 15.66 | 0.4702 | 0.0000 | 0.8601 | 0.8870 |
| | Linear Trend Extrap. | 33.4234 | 23.5351 | 11.80 | 0.3863 | −1.4311 | 0.8487 | 0.8797 |
| **BIPARJOY (2023)** | **Advective Persistence** | **15.7690** | **11.8290** | **18.32** | 0.4810 | **+0.3553** | **0.8907** | **0.9149** |
| (Arabian Sea) | Persistence-0 (Ref) | 19.6392 | 15.0037 | 16.42 | 0.4548 | 0.0000 | 0.8670 | 0.8958 |
| | ConvLSTM (Frozen) | 19.9836 | 16.5976 | 16.27 | **0.5286** | −0.0354 | 0.8444 | 0.8747 |
| | Linear Trend Extrap. | 26.0856 | 19.2833 | 13.95 | 0.2861 | −0.7642 | 0.7924 | 0.8351 |

### 2.2 Suite A: Oracle-Centered Structural Diagnostic (Non-Deployable Diagnostic Hindsight)

| Cyclone | Model | RMSE (K) | MAE (K) | PSNR (dB) | SSIM | Skill Score ($SS_{pers0}$) | FSS (210K, w=3) | FSS (210K, w=5) |
|---|---|---|---|---|---|---|---|---|
| **AMPHAN (2020)** | **Advective Persistence** | **20.3056** | 14.7249 | **16.13** | 0.4876 | **+0.0169** | 0.8512 | 0.8795 |
| (Bay of Bengal) | ConvLSTM (Frozen) | 20.4662 | 16.4566 | 16.06 | 0.5041 | +0.0012 | 0.8605 | 0.8848 |
| | Persistence-0 (Ref) | 20.4789 | **13.8704** | 16.05 | **0.5108** | 0.0000 | **0.8849** | **0.9087** |
| | Linear Trend Extrap. | 31.0963 | 22.0937 | 12.42 | 0.4155 | −1.3057 | 0.8499 | 0.8778 |
| **BIPARJOY (2023)** | **Advective Persistence** | **16.0189** | **12.3500** | **18.19** | 0.4547 | **+0.0535** | 0.8423 | 0.8661 |
| (Arabian Sea) | Persistence-0 (Ref) | 16.4651 | 12.3519 | 17.95 | 0.4713 | 0.0000 | **0.8838** | **0.9079** |
| | ConvLSTM (Frozen) | 17.4972 | 14.4071 | 17.42 | **0.5332** | −0.1293 | 0.8412 | 0.8715 |
| | Linear Trend Extrap. | 23.9251 | 17.9314 | 14.70 | 0.3264 | −1.1114 | 0.7936 | 0.8354 |

---

## 3. Spatial and Scale-Aware Analysis (FSS & Convective Area)

### 3.1 Convective Core Underestimation by ConvLSTM

Deep convection in tropical cyclones is characterized by overshooting cloud tops where brightness temperatures drop below $210\text{ K}$ (very deep convection) and $220\text{ K}$ (general inner-core convection).

| Cyclone & Evaluation Suite | Metric | Target Ground Truth ($T_4$) | ConvLSTM Prediction | Stationary Persistence ($T_3$) | Advective Persistence | ConvLSTM Deficit |
|---|---|---|---|---|---|---|
| **AMPHAN (Suite B)** | Area $T_b < 210\text{ K}$ | $345,468.8\text{ km}^2$ | $301,562.5\text{ km}^2$ | $378,906.2\text{ km}^2$ | $373,906.2\text{ km}^2$ | **$-43,906.3\text{ km}^2$ ($-12.7\%$)** |
| | Area $T_b < 220\text{ K}$ | $405,156.2\text{ km}^2$ | $389,843.8\text{ km}^2$ | $440,937.5\text{ km}^2$ | $436,406.2\text{ km}^2$ | **$-15,312.4\text{ km}^2$ ($-3.8\%$)** |
| **BIPARJOY (Suite B)** | Area $T_b < 210\text{ K}$ | $197,187.5\text{ km}^2$ | $180,781.2\text{ km}^2$ | $221,093.8\text{ km}^2$ | $215,312.5\text{ km}^2$ | **$-16,406.3\text{ km}^2$ ($-8.3\%$)** |
| | Area $T_b < 220\text{ K}$ | $267,343.8\text{ km}^2$ | $242,656.2\text{ km}^2$ | $280,937.5\text{ km}^2$ | $275,468.8\text{ km}^2$ | **$-24,687.6\text{ km}^2$ ($-9.2\%$)** |

**Physical Interpretation:**
The L2 pixel-wise MSE loss function penalizes large deviations, leading the neural network to output the conditional spatial expectation. As a result, the sharp, extremely cold peaks of the convective cloud shield are smoothed out into warmer, diffuse clouds. This causes ConvLSTM to systematically underestimate the spatial footprint of deep convection by $\approx 8\%$ to $13\%$.

### 3.2 Fractions Skill Score (FSS) Scale Verification

The Fractions Skill Score (FSS; Roberts & Lean 2008) assesses the spatial alignment of binary features (here, $T_b < 210\text{ K}$) over varying spatial window neighborhoods:
- At window size $w=3$ ($37.5\text{ km}$ neighborhood), Advective Persistence achieves FSS of **0.8918** (AMPHAN) and **0.8907** (BIPARJOY) in Suite B, outperforming ConvLSTM (0.8409 and 0.8444).
- At window size $w=5$ ($62.5\text{ km}$ neighborhood), Advective Persistence reaches FSS of **0.9180** (AMPHAN) and **0.9149** (BIPARJOY), again superior to ConvLSTM (0.8733 and 0.8747).
- In operational conditions, simply advecting the historical high-resolution convection pattern along the observed trajectory places the deep convective core closer to its true future location than ConvLSTM's smoothed prediction.

---

## 4. Radiometric Calibration & Sensor Saturation Analysis

### 4.1 Conversion Mapping & Precision

The coregistered TIR-1 arrays are transformed according to the standard physical formula:
$$Y_{01} = \text{clip}\left(\frac{310.0 - T_b}{130.0}, 0.0, 1.0\right)$$
$$T_b = 310.0 - (Y_{01} \times 130.0)$$

In the image pipeline, $Y_{01} \in [0.0, 1.0]$ is quantized to 8-bit unsigned integers $[0, 255]$ for `torchvision.transforms.Resize((64, 64))`:
- Step size $\Delta T_b = 130.0 / 255 \approx 0.5098\text{ K/count}$.
- Any floating-point difference between float32 and float64 at 64x64 is strictly bounded by machine epsilon ($\approx 10^{-7}\text{ K}$), well below sensor digitization noise.

### 4.2 INSAT-3DR L1B Radiometric Clamping

In Cyclone AMPHAN's target frame `3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5`:
- Raw 201x201 TIR-1 minimum brightness temperature: **$179.8595\text{ K}$**.
- In the normalized space: $(310.0 - 179.8595) / 130.0 = 1.00108 \implies$ clamped to **$1.00000$**.
- This $179.86\text{ K}$ floor is not necessarily the exact cloud-top thermodynamic temperature, but rather the **cold calibration saturation limit** of the INSAT-3DR TIR-1 detector channel and onboard blackbody lookup tables.
- In contrast, the lowest temperature predicted by ConvLSTM was **$194.35\text{ K}$** ($Y_{01, max} = 0.88959$), exhibiting an inability to penetrate into the coldest $14\text{ K}$ of the convective core.

---

## 5. Summary of Numerical & Spatial Findings

1. **Advective Persistence Dominance:** Under genuine operational forecasting conditions (Suite B), Advective Persistence achieves positive skill ($+0.29$ for AMPHAN, $+0.36$ for BIPARJOY) and outperforms all competing models in RMSE, MAE, PSNR, and FSS.
2. **ConvLSTM Inadequacy as an Operational Nowcaster:** On an earth-fixed grid, ConvLSTM does not beat a simple Lagrangian advection of the previous frame. It fails to displace features dynamically without suffering severe blur.
3. **SSIM Artifact:** ConvLSTM achieves slightly higher SSIM ($0.53$ vs $0.48$ on BIPARJOY) primarily because its blurred, smoothed field avoids sharp gradient mismatch penalties that lower SSIM when edges are slightly misaligned.
