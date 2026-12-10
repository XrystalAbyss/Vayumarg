# VAYUMARG 4.0 — MODEL EXPERIMENT MATRIX & SCIENTIFIC ROADMAP
**Authority:** Vayumarg Scientific Contract V4.0  
**Authors:** Antigravity (Gemini 3.8 Flash), ChatGPT Plus (Scientific Architecture Review)  
**Date:** November 22, 2026  
**Status:** `PLANNED_AND_READY_FOR_EXECUTION`

---

## 1. Overview & Experiment Prioritization

The objective of Phase V4.0 and beyond is to address the specific empirical weaknesses uncovered during baseline reproduction:
1. **Module A Defect:** High-intensity underestimation ($>64$ kt MAE is $14.5$ kt vs $4.4$ kt for $<34$ kt systems) due to class imbalance and regression-to-the-mean under unweighted MSE loss.
2. **Module B Defect:** Severe directional drift in pure unconstrained recurrent architectures (`B2 GRU` is $-32.61\%$ worse than linear motion at +24h).

Below is the structured experiment matrix outlining hypotheses, architectural modifications, loss designs, target metrics, and hardware requirements.

---

## 2. Module A — Satellite Vision Experiment Matrix

| Experiment ID | Architecture / Variation | Loss Function & Formulation | Target Metric | Feasibility / Compute Budget |
|---|---|---|---|---|
| **`EXP-A1`** *(Active Candidate)* | **Balanced Dual-Head ResNet-18** (Intensity + Category) | $\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{SmoothL1}}(w_i \cdot (\hat{y}-y)) + \lambda \mathcal{L}_{\text{CE}}$ where $w_i = 1.0 + 1.5 \cdot \mathbb{I}(y > 64 \text{ kt})$ | Overall MAE $\le 9.5$ kt; Severe Storm MAE $< 11.0$ kt | **High** (~4 min on RTX 4050, 1.8 GB VRAM, 5 epochs) |
| **`EXP-A2`** | **Dual-Channel TIR-1 + WV CNN** (`TCIR` Full Spectrum) | Asymmetric Huber Loss with gradient penalty on rapid intensification transitions | TCIR NIO Test MAE $< 6.5$ kt; Pearson $r > 0.88$ | **Medium** (~15 min on RTX 4050, 2.5 GB VRAM) |
| **`EXP-A3`** | **Physics-Informed Azimuthal Spatial Attention** | Standard MSE + Azimuthal symmetry penalty to penalize non-physical eye-wall deformation | Category Accuracy $> 52\%$; Out-of-distribution generalization | **Medium** (~20 min on RTX 4050, 3.0 GB VRAM) |
| **`EXP-A4`** | **Multi-Scale Feature Pyramid (ConvNeXt-Tiny / Swin-T)** | Composite loss with Focal Loss on category classification head ($\gamma=2.0$) | Overall MAE $< 8.5$ kt; Within-1 Category $> 92\%$ | **High Compute** (~45 min, 4.5 GB VRAM) |

---

## 3. Module B — Track Trajectory Experiment Matrix

| Experiment ID | Architecture / Variation | Physics Constraint Formulation | Target Metric (+24h) | Feasibility / Compute Budget |
|---|---|---|---|---|
| **`EXP-B1`** *(Active Candidate)* | **Curvature-Constrained Hybrid GRU** | Geodesic base + residual head with maximum allowable turning angle $\Delta \theta \le 25^\circ/\text{6h}$ | +24h Mean Error $< 150.0$ km; Skill vs B1 $> 17\%$ | **High** (~2 min on RTX 4050, 0.8 GB VRAM) |
| **`EXP-B2`** | **Temporal Convolutional Network (TCN) + Physics Prior** | Dilated causal 1D convolutions with residual skip connections over multi-scale history | +24h Mean Error $< 145.0$ km; Zero causality leakage | **High** (~3 min on RTX 4050, 1.0 GB VRAM) |
| **`EXP-B3`** | **Ensemble Physics-ML (B1 + B3 + Atmospheric Steering)** | Variance-weighted Kalman filtering over geodesic and residual predictions | +24h Mean Error $< 135.0$ km; Calibration reliability score | **High** (Analytical + Lightweight ML) |
| **`EXP-B4`** | **Quantile Trajectory Forecaster (Probabilistic Cone)** | Pinball loss on 10th, 50th, 90th percentiles for spatial uncertainty cone estimation | 80% Empirical Coverage with tightest average cone area | **Medium** (~5 min on RTX 4050, 1.2 GB VRAM) |

---

## 4. Controlled Candidate Experiment Selection for Phase V4.0

For the mandatory initial training execution under Phase V4.0:
- **Selected Experiment:** `EXP-A1` (Balanced Dual-Head Satellite CNN Intensity Regressor).
- **Hypothesis:** By incorporating **Smooth L1 Loss** with **intensity-weighted scaling** on high-wind samples ($>64$ kt) alongside the auxiliary cross-entropy classification head, we reduce the high-intensity bias without degrading overall test MAE ($10.00$ kt).
- **Safety Invariant:** All outputs and weights will be saved to `models/vayumarg/candidates/v4/` with unique filenames. **No existing production checkpoints (`models/vayumarg/*.pt`) will be mutated.**
