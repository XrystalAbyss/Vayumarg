# VAYUMARG 4.0 — BASELINE COMPARISON & ERROR DECOMPOSITION
**Authority:** Vayumarg Scientific Contract V4.0  
**Evaluator:** Antigravity (Gemini 3.8 Flash), Local Engineering Agent  
**Date:** November 22, 2026  
**Hardware:** NVIDIA GeForce RTX 4050 Laptop GPU (CUDA 12.4)  
**Evaluation Status:** `REPRODUCED_VERIFIED`

---

## 1. Executive Summary

This report delivers the rigorous, machine-verified scientific comparison of frozen baselines across **Module A (Satellite Infrared Vision)** and **Module B (Track & Trajectory Forecasting)** under strict storm-disjoint, causally monotonic evaluation splits.

All reported numbers are derived directly from the canonical datasets (`data/processed/satellite/nasa_cyclone/` and `data/raw/ibtracs_ni_v04r01.csv`) using immutable frozen checkpoints.

```
+---------------------------------------------------------------------------------------------------+
| METEOROLOGICAL MODULE EVALUATION SUMMARY                                                          |
+-------------------+----------------------------+-----------------------+--------------------------+
| Module            | Baseline Reference         | Primary Benchmark     | Key Scientific Finding   |
+-------------------+----------------------------+-----------------------+--------------------------+
| Module A (Vision) | A0: Median Wind (22.72 kt) | A1: CNN (10.00 kt)    | Severe high-intensity    |
|                   |                            |                       | underestimation (>64 kt) |
| Module B (Track)  | B0: Stationary (388.5 km)  | B3: Hybrid (158.1 km) | Pure GRU loses to linear |
|                   | B1: Geodesic (180.5 km)    |                       | motion at +24h lead      |
+-------------------+----------------------------+-----------------------+--------------------------+
```

---

## 2. Module A — Satellite Vision Intensity Baselines

### 2.1 Benchmark Protocol
- **Dataset:** NASA Cyclone Benchmark (Held-out Test Split: 5 unseen storms `['dzw', 'gme', 'hig', 'qpq', 'xtd']`, $N=414$ frames).
- **Normalization:** $\mu = 0.45, \sigma = 0.22$ (IR 11 µm single-channel brightness).
- **Baselines Evaluated:**
  - `A0_Persistence_Median`: Fixed median prediction from training distribution ($45.0$ kt).
  - `A1_Satellite_CNN_Best`: Frozen production ResNet-18 regressor + auxiliary classifier (`models/vayumarg/vision/satellite_cnn_best.pt`).

### 2.2 Global Performance Metrics
| Metric | A0 (Train Median) | A1 (Production CNN) | Historical Claim | Reproduction Status |
|---|---|---|---|---|
| **Mean Absolute Error (MAE)** | 22.72 kt | **10.00 kt** | 10.00 kt | **EXACT MATCH** |
| **Root Mean Squared Error (RMSE)** | 29.48 kt | **14.26 kt** | 14.26 kt | **EXACT MATCH** |
| **Pearson Correlation ($r$)** | 0.0000 | **0.8642** | 0.8642 | **EXACT MATCH** |
| **Category Exact Accuracy** | 22.46% | **45.17%** | 45.17% | **EXACT MATCH** |
| **Within $\pm 1$ Category** | 56.76% | **86.96%** | — | **CONFIRMED** |

### 2.3 Intensity-Stratified Error Decomposition
Stratification reveals a critical vulnerability in `A1_Satellite_CNN_Best`: **asymmetric regression-to-the-mean**.

```
Error by Intensity Stage (knots MAE):
  Depression (<28 kt)         [N=44]:  ==== (3.68 kt)
  Deep Depression (28-33 kt)  [N=59]:  ===== (5.11 kt)
  Cyclonic Storm (34-47 kt)   [N=93]:  ========== (10.33 kt)
  Severe Cyclone (48-63 kt)   [N=78]:  ======== (8.52 kt)
  Very Severe (64-89 kt)      [N=70]:  =============== (15.64 kt)
  Super Cyclone (>=90 kt)     [N=70]:  ============= (13.67 kt)
```

**Diagnostic Analysis:**
1. **Low-End Fidelity:** Excellent performance on systems under 34 kt (MAE $\le 5.1$ kt).
2. **High-End Saturation:** Systems exceeding 64 knots suffer large underestimation errors (MAE $> 13.6$ kt). Because the training set is heavily dominated by moderate storms, MSE loss penalizes rare extreme storm predictions, pulling intense storms toward the population median ($45.0$ kt).
3. **Operational Consequence:** A Category 4/5 cyclone is consistently predicted as a Category 2/3 storm, posing a severe public safety risk if uncorrected.

---

## 3. Module B — Track Trajectory Forecasting Baselines

### 3.1 Benchmark Protocol
- **Dataset:** IBTrACS North Indian Ocean (1980–2024, 72 held-out test storms, $N=1,216$ sliding windows).
- **History Window:** 8 steps (24 hours at 3-hour cadence).
- **Target Horizons:** +6h, +12h, and +24h.
- **Models Evaluated:**
  - `B0_Persistence`: Stationary assumption ($\Delta \mathbf{x} = 0$, position held at $T_0$).
  - `B1_Constant_Motion`: Spherical geodesic forward projection based on instantaneous $T_{-1} \to T_0$ velocity vector.
  - `B2_Learned_GRU`: Pure recurrent neural network (`VayumargTrackGRU`, `models/vayumarg/track_gru_best.pt`).
  - `B3_Hybrid_Residual`: Geodesic motion prior + bounded neural residual head (`VayumargHybridTrackModel`, `models/vayumarg/track_hybrid_residual_best.pt`).

### 3.2 Metric Summary by Forecast Horizon
| Horizon | Model | Mean Error (km) | Median Error (km) | RMSE (km) | Skill vs B0 (%) | Skill vs B1 (%) |
|---|---|---|---|---|---|---|
| **+6h** | **B0 Persistence** | 97.51 | 93.71 | 108.68 | 0.00% | -176.08% |
| | **B1 Constant Motion** | 35.32 | 30.15 | 48.24 | 63.78% | 0.00% |
| | **B2 Learned GRU** | 42.19 | 36.00 | 50.77 | 56.73% | -19.44% |
| | **B3 Hybrid Residual** | **33.31** | **26.93** | **44.19** | **65.84%** | **+5.71%** |
|---|---|---|---|---|---|---|
| **+12h** | **B0 Persistence** | 193.84 | 186.89 | 213.73 | 0.00% | -147.66% |
| | **B1 Constant Motion** | 78.27 | 66.42 | 98.70 | 59.62% | 0.00% |
| | **B2 Learned GRU** | 89.77 | 77.50 | 105.49 | 53.69% | -14.70% |
| | **B3 Hybrid Residual** | **70.62** | **60.28** | **87.45** | **63.57%** | **+9.78%** |
|---|---|---|---|---|---|---|
| **+24h** | **B0 Persistence** | 388.47 | 380.50 | 425.58 | 0.00% | -115.24% |
| | **B1 Constant Motion** | 180.49 | 156.74 | 218.19 | 53.54% | 0.00% |
| | **B2 Learned GRU** | 239.35 | 217.93 | 276.14 | 38.39% | **-32.61%** |
| | **B3 Hybrid Residual** | **158.06** | **138.96** | **189.35** | **59.31%** | **+12.43%** |

### 3.3 The Core Module B Finding: The "Pure ML Failure" at +24h
1. **The Fall of Pure GRU:** While `B2 Learned GRU` outperforms stationary persistence (38.39% skill at +24h), it **loses catastrophically to the trivial physics baseline `B1`** ($239.35$ km vs $180.49$ km, $-32.61\%$ skill). Unconstrained neural extrapolation accumulates directional drift over multi-step recurrent projections.
2. **The Triumph of Hybrid Modeling:** `B3 Hybrid Residual` enforces the physical constant-velocity geodesic as an immutable prior and trains neural attention layers solely to predict small bounded orthogonal corrections ($[-200, +200]$ km max). This guarantees that physics dominates long horizons, beating both B0 ($59.31\%$ skill) and B1 ($+12.43\%$ skill).

---

## 4. Verification Checkpoint Audit
All baseline metric reproduction files are preserved in machine-readable format:
- `reports/scientific/v4/MODULE_A_BASELINE_RESULTS.json`
- `reports/scientific/v4/MODULE_B_BASELINE_RESULTS.json`
- `reports/scientific/v4/FROZEN_SPLITS.json`
- `reports/scientific/v4/LEAKAGE_TEST_RESULTS.json`
