# VAYUMARG 3.0 — P1.3C TWO-STORM EVALUATION PROTOCOL

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 1  
**Lead Evaluator:** Principal Scientific ML Validation Lead & Tropical Cyclone Verification Scientist  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Scientific Objective & Scope

This evaluation protocol establishes an immutable, mathematically rigorous benchmarking framework to compare the frozen spatiotemporal `CycloneConvLSTM-32-64` against physically meaningful statistical and kinematic baselines across two independent tropical cyclones:

1. **Cyclone BIPARJOY (June 2023, Arabian Sea)**: Asymmetric, slow-moving cyclone during pre-landfall recurvature over the northern Arabian Sea.
2. **Cyclone AMPHAN (May 2020, Bay of Bengal)**: High-intensity, fast-moving Super Cyclonic Storm advancing northward toward the West Bengal / Bangladesh coastline.

The goal is an honest, cross-basin external validation of the frozen model without modifying weights, hyperparameters, or evaluation definitions.

---

## 2. Frozen Model Registry & Cryptographic Invariants

Under strict architectural governance, zero training or fine-tuning is permitted. All models are frozen at their pre-registered checkpoints:

| Model Role | File Path | Expected SHA-256 Digest | Status |
|---|---|---|---|
| Spatiotemporal Forecaster | `models/vayumarg/vision/satellite_convlstm_best.pt` | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | **FROZEN** |
| Infrared CNN Regressor | `models/vayumarg/vision/satellite_cnn_best.pt` | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | **FROZEN** |
| Track GRU Baseline | `models/vayumarg/track_gru_best.pt` | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | **FROZEN** |
| Track Hybrid Residual | `models/vayumarg/track_hybrid_residual_best.pt` | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | **FROZEN** |

---

## 3. Input & Target Contracts

### Input Tensor Contract
- **Shape**: $[1, 3, 1, 64, 64]$ representing 3 past consecutive observation frames $(T_1, T_2, T_3)$ spaced at 3-hour intervals ($\Delta t = 180\text{ min}$).
- **Radiometric Normalization**:
  $$\text{norm}_{01} = \text{clip}\left(\frac{310.0 - T_b}{130.0}, 0.0, 1.0\right)$$
- **Z-Score Standardization**:
  $$\hat{X} = \frac{\text{norm}_{01} - 0.45}{0.22}$$

### Target Observation Contract
- **Shape**: $[1, 1, 64, 64]$ in $[0, 1]$ normalized space.
- Physical temperature recovery:
  $$T_b = 310.0 - (Y_{01} \times 130.0)\text{ K}$$

---

## 4. Benchmark Baselines (No Future Leakage)

To provide scientifically defensible evaluation, the model is benchmarked against three pre-registered physical baselines constructed strictly from pre-issue observations:

1. **Persistence-0 ($T_3$, Issue Time)**:
   Assumes zero structural or thermal evolution between $T_3$ and $T_4$:
   $$\hat{Y}_{\text{pers}}(t_4) = Y(t_3)$$

2. **Linear Trend Extrapolation**:
   Extrapolates the rate of thermal change observed over the preceding 3-hour window ($T_2 \to T_3$):
   $$\hat{Y}_{\text{trend}}(t_4) = \text{clip}(Y(t_3) + [Y(t_3) - Y(t_2)], 0.0, 1.0)$$

3. **Advective Persistence**:
   Displaces the $T_3$ cloud field by the past observed storm displacement velocity vector $\vec{v} = (\vec{x}_{T_3} - \vec{x}_{T_2}) / \Delta t$ with boundary edge replication:
   $$\hat{Y}_{\text{advect}}(r, c) = Y(r - \Delta r, c - \Delta c)$$

---

## 5. Dual Coordinate Frameworks

1. **Suite A: Oracle-Centered Structural Evaluation**:
   The validation crop at $T_4$ is centered at the actual observed cyclone position at $T_4$. This isolates morphological and convection-evolution prediction error from track forecasting error.
2. **Suite B: Position-Aware / Earth-Fixed Verification**:
   The validation crop at $T_4$ remains fixed at the cyclone position at $T_3$. This measures forward skill in an earth-stationary reference frame where the forecast model must account for storm displacement.

---

## 6. Formal Verification Metrics

Let $Y \in \mathbb{R}^{H \times W}$ be the observed ground truth and $\hat{Y} \in \mathbb{R}^{H \times W}$ be the forecast (evaluated in both Kelvin and normalized $[0, 1]$ spaces, $N = H \times W = 4096$):

1. **Mean Squared Error (MSE)**:
   $$\text{MSE} = \frac{1}{N} \sum_{i=1}^H \sum_{j=1}^W (Y_{i,j} - \hat{Y}_{i,j})^2$$
2. **Root Mean Squared Error (RMSE)**:
   $$\text{RMSE} = \sqrt{\text{MSE}}$$
3. **Mean Absolute Error (MAE)**:
   $$\text{MAE} = \frac{1}{N} \sum_{i=1}^H \sum_{j=1}^W |Y_{i,j} - \hat{Y}_{i,j}|$$
4. **Structural Similarity Index (SSIM)**:
   Computed with standard uniform $7 \times 7$ window ($c_1 = (0.01 \times 1.0)^2, c_2 = (0.03 \times 1.0)^2$):
   $$\text{SSIM} = \frac{1}{M} \sum \frac{(2\mu_x\mu_y + c_1)(2\sigma_{xy} + c_2)}{(\mu_x^2 + \mu_y^2 + c_1)(\sigma_x^2 + \sigma_y^2 + c_2)}$$
5. **Peak Signal-to-Noise Ratio (PSNR)**:
   With physical dynamic range $\text{MAX} = 130.0\text{ K}$:
   $$\text{PSNR} = 10 \log_{10}\left(\frac{130.0^2}{\max(10^{-8}, \text{MSE}_{\text{Kelvin}})}\right)$$
6. **Heidke / Brier-Style Forecast Skill Score (SS)**:
   Relative to the standard operational reference baseline (Persistence-0):
   $$\text{SS} = 1 - \frac{\text{MSE}_{\text{model}}}{\text{MSE}_{\text{persistence}}}$$
   - $\text{SS} > 0$: Forecast outperforms persistence.
   - $\text{SS} = 0$: Forecast equal to persistence.
   - $\text{SS} < 0$: Forecast underperforms persistence.
7. **Convective Area Diagnostics**:
   Area in $\text{km}^2$ (pixel area $= 12.5 \times 12.5 = 156.25\text{ km}^2$) of deep convective cloud tops below critical brightness temperature thresholds:
   - Deep convection: $T_b < 210.0\text{ K}$
   - Convective envelope: $T_b < 220.0\text{ K}$
