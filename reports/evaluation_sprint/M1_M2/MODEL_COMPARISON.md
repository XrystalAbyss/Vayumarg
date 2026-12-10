# VAYUMARG 3.0 — Phase M1/M2 Model Comparison

## 1. Model A — Satellite Intensity Estimation (TCIR NIO `JTWC_1min`, 11 Test Storms / 427 Frames)

| Experiment / Model | Val MAE (kt) | Test MAE (kt) | Test RMSE (kt) | Pearson r | Notes |
|---|---:|---:|---:|---:|---|
| A0 Prior `p14c` IR1 Baseline | 41.64 | 30.19 | 32.04 | — | Legacy 8-epoch baseline |
| A0 Climatology Mean | — | 14.428 | 20.013 | — | Constant train mean |
| **A1 `ResNet-18 IR1` (3-seed mean)** | **9.303** | **8.526 ± 0.283** | 13.315 | 0.7637 | **Best Val & Test MAE** |
| **A3 `ResNet-18 IR1+WV` (3-seed mean)** | 9.332 | 8.650 ± 0.507 | **12.956** | **0.7871** | **Best RMSE & Pearson r** |
| A2 `EfficientNet-B0 IR1` (Optuna best) | 9.850 | — | — | — | Not selected as top-2 finalist |
| A2 `ConvNeXt-Tiny IR1` (Optuna best) | 11.503 | — | — | — | Overfit / slower convergence |
| A4 `Temporal T=3` ResNet18-GRU | 13.718 | 9.425 | 15.300 | 0.6738 | Past-only <=18h sequences |

### A5 INSAT-3DR `L1C_SGP` Transfer (`JTWC_1min`, separate from `IMD_3min`)
- **Zero-shot (201 crops / 17 storms):** MAE = **18.704 kt**, r = **0.8089** (vs 86.15 kt in `p14c`).
- **Storm-disjoint fine-tuned (3 test storms / 49 crops):** MAE = **13.907 kt**, r = **0.9275**.

## 2. Model B — IMD 3-Minute Future Wind Forecasting (59 Test Storms / 1,227 Samples)

| Model | +6h MAE (kt) | +12h MAE (kt) | +24h MAE (kt) | Mean 3-Horizon MAE (kt) |
|---|---:|---:|---:|---:|
| B0_persistence | 3.320 | 6.688 | 11.917 | 7.308 |
| B1_bounded_tendency | 3.069 | 6.110 | 11.252 | 6.810 |
| Ridge | 3.311 | 6.127 | 10.203 | 6.547 |
| ElasticNet | 3.375 | 6.174 | 10.282 | 6.610 |
| **LightGBM (3-seed mean)** | 3.144 | 5.563 | 8.863 | **5.857** |
| **CompactGRU (3-seed mean)** | 2.955 | 5.861 | 9.983 | **6.243** |
| **CompactTCN (3-seed mean)** | 2.994 | 5.846 | 9.900 | **6.249** |

## 3. Model C — Track Forecasting (Frozen 1,216 Windows / 51 Active Storms)

| Model | +6h Mean (km) | +12h Mean (km) | +24h Mean (km) | Status |
|---|---:|---:|---:|---|
| B0 Persistence | 97.51 | 193.84 | 388.47 | Baseline |
| B1 Geodesic | 35.32 | 78.27 | 180.49 | Baseline |
| **B3 Hybrid (Champion)** | **33.31** | **70.62** | **158.06** | **Retained Champion** |
