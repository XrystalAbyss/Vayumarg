# VAYUMARG 3.0 — P1.3A REPORT 6: FAIR FORECAST VERIFICATION PROTOCOL & METRIC FRAMEWORK

**Milestone:** P1.3A — Multi-Cyclone Validation Feasibility & Reproducible Scientific Evidence  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Author:** Principal Meteorological Forecast Verification Scientist & ML Evaluation Lead  
**Date:** November 2026  
**Status:** PROTOCOL FROZEN & SCIENTIFICALLY BALANCED  

---

## 1. Executive Summary & Evaluation Philosophy

A fair forecast verification framework must hold machine learning models and classical baselines to strictly identical information boundaries, spatial domains, and physical assumptions. 

This protocol establishes a dual-track verification architecture that separates **storm-centered structural evolution** from **Earth-fixed translational tracking**, while strictly guarding against future-information leakage.

---

## 2. Models and Baselines Specification

Across every eligible cyclone in the validation suite, five candidate systems will be evaluated simultaneously:

```
[Candidate Forecast Systems]
       │
       ├── 1. Frozen ConvLSTM ────────── (satellite_convlstm_best.pt; 3-frame TIR-1 input [64, 64])
       │
       ├── 2. Stationary Persistence ─── (OPERATIONAL_ZERO_KNOWLEDGE: Holds T3 static; latency = 0)
       │
       ├── 3. Pre-Issue Kinematic Adv ── (OPERATIONAL_TRACK_EXTRAPOLATED: Extrapolates vector from T2 -> T3)
       │
       ├── 4. Retrospective Track Adv ── (RETROSPECTIVE_BEST_TRACK_INFORMED: Uses verified post-hoc T3 -> T4 track)
       │
       └── 5. Linear Trend Extrap ────── (OPERATIONAL_ZERO_KNOWLEDGE: 2*T3 - T2, clamped to [0, 1])
```

### Information Boundary Classifications:
1. **Stationary Persistence (`OPERATIONAL_ZERO_KNOWLEDGE`):**
   Requires zero external data; available instantly upon reception of Frame 3.
2. **Pre-Issue Kinematic Advection (`OPERATIONAL_TRACK_EXTRAPOLATED`):**
   Computes the displacement vector $(\Delta x, \Delta y)$ between historical frames $T_2$ and $T_3$, and linearly projects that displacement forward to $T_4$. Operates with **zero future track information**.
3. **Retrospective Best-Track Advection (`RETROSPECTIVE_BEST_TRACK_INFORMED`):**
   Displaces Frame 3 using the post-storm verified best-track translational vector between $T_3$ and $T_4$. Must always be explicitly labeled as a retrospective benchmark.
4. **Frozen ConvLSTM (`SPATIOTEMPORAL_NEURAL_NOWCAST`):**
   Evaluated with fixed weights (`007aa523...`), frozen preprocessing affine bounds ($[180\text{ K}, 310\text{ K}]$), and pure image recurrence.

---

## 3. Dual-Track Evaluation Architecture

Evaluation is executed across two distinct spatial coordinate frameworks:

### Track A: Storm-Centered Structural Evaluation (Oracle Center Tracking)
- **Grid Coordinates:** Centered on the cyclone's observed eye location at $T_4$.
- **Domain Dimensions:** $800.0\text{ km} \times 800.0\text{ km}$ ($64 \times 64$ pixels, $12.5\text{ km/pixel}$).
- **Scientific Objective:** Isolates cloud morphology, eyewall symmetry, rainband curvature, and convective deepening independently of track displacement errors.

### Track B: Earth-Fixed Position-Aware Verification (Static Geographic Grid)
- **Grid Coordinates:** Fixed geographic latitude/longitude grid centered on the cyclone location at forecast issue time ($T_3$).
- **Scientific Objective:** Evaluates the combined real-world capability of the system to predict both the storm's physical translation across the Earth's surface and its structural evolution.

---

## 4. Authoritative Verification Metrics

Every candidate system is evaluated across seven core mathematical metrics:

1. **Mean Squared Error (MSE):**
   $$\text{MSE}_K = \frac{1}{|\Omega|} \sum_{(i,j) \in \Omega} (Y_{i,j} - \hat{Y}_{i,j})^2 \quad [\text{K}^2]$$
2. **Root Mean Squared Error (RMSE):**
   $$\text{RMSE}_K = \sqrt{\text{MSE}_K} \quad [\text{K equivalent}]$$
3. **Mean Absolute Error (MAE):**
   $$\text{MAE}_K = \frac{1}{|\Omega|} \sum_{(i,j) \in \Omega} |Y_{i,j} - \hat{Y}_{i,j}| \quad [\text{K equivalent}]$$
4. **Structural Similarity Index (SSIM):**
   Uniform $7 \times 7$ patch filtering with standard stability constants ($c_1 = (0.01)^2, c_2 = (0.03)^2$).
5. **Persistence Skill Score ($SS_{\text{pers}}$):**
   $$SS_{\text{pers}} = 1 - \frac{\text{MSE}_{\text{model}}}{\text{MSE}_{\text{persistence}}}$$
   - $SS > 0$: Outperforms stationary persistence.
   - $SS = 0$: Identical to persistence.
   - $SS < 0$: Inferior to persistence.
6. **Convective Core Overlap (IoU at $220\text{ K}$):**
   $$\text{IoU}_{220} = \frac{|\{(i,j) : Y_{i,j} < 220\text{ K}\} \cap \{(i,j) : \hat{Y}_{i,j} < 220\text{ K}\}|}{|\{(i,j) : Y_{i,j} < 220\text{ K}\} \cup \{(i,j) : \hat{Y}_{i,j} < 220\text{ K}\}|}$$
7. **Fractions Skill Score (FSS at $37\text{ km}$ scale, $3 \times 3$ window, threshold $210\text{ K}$):**
   Evaluates spatial placement accuracy of localized intense convective cells.

---

## 5. Physical Unit Declaration

All reported error metrics are formally designated as:
$$\mathbf{KELVIN\_EQUIVALENT\_ONLY}$$
They reflect errors in linearly projected 8-bit rescaled radiance space, not direct physical brightness temperatures. Direct physical interpretations must acknowledge the $179.86\text{ K}$ instrument clamping floor and affine clipping boundaries.

*Gate Status:* `INFERENCE_PROTOCOL_READY`.
