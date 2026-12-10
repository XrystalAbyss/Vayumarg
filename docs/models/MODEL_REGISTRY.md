# VAYUMARG 3.0 — Model Registry & Benchmark Specification

**Document ID:** `DOC-MOD-001`  
**Classification:** Model Registry & Production Ledger  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Last Updated:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  

---

## 1. Registry Governance & Checkpoint Immutability

All machine learning model weights in VAYUMARG 3.0 are **strictly frozen** for the current release candidate:
- No retraining, transfer fine-tuning, or checkpoint modification is authorized.
- Checkpoints reside in `models/vayumarg/` and are tracked by cryptographic SHA-256 hashes.
- Capabilities and limitations below are derived from reproducible benchmark code in P1.3D (`45406f8`), P1.3E (`513ddc4`), and P1.3F (`ddcfa30`).

---

## 2. Model Cards

### 2.1 Spatiotemporal Satellite Nowcaster (`satellite_convlstm_best.pt`)

```yaml
model_id: "vayumarg-satellite-convlstm"
checkpoint_relative_path: "models/vayumarg/vision/satellite_convlstm_best.pt"
checkpoint_file_size: 4353804 bytes (4.15 MB)
sha256_hash: "007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d"
architecture: "3-Layer Spatiotemporal ConvLSTM + Dual Output Heads"
parameters_count: 361282
```

- **Functional Purpose:** 3-hour forward nowcasting of tropical cyclone cloud-top infrared brightness temperature ($T_b$) fields and auxiliary surface wind intensity estimation.
- **Input Specification:**
  - Shape: `[Batch, 3, 1, 64, 64]` representing 3 consecutive frames at 3-hour intervals ($T_{-6h}, T_{-3h}, T_0$).
  - Channel: Single-band thermal infrared (TIR-1, $10.8\,\mu\text{m}$).
  - Value Range: Normalized $[0.0, 1.0]$ corresponding to physical temperatures $T_b \in [180.0\text{ K}, 310.0\text{ K}]$.
- **Output Specification:**
  - Spatial Head: `[Batch, 1, 64, 64]` predicted normalized brightness temperature field at $T_0+3\text{h}$.
  - Auxiliary Head: `[Batch, 1]` estimated maximum sustained wind speed (native 1-minute knots).
- **Forecast Horizon:** Nominal $\Delta T = 3.0\text{ hours}$.
- **Training Source:** NASA Tropical Cyclone Wind Estimation Dataset (subset of GOES IR cyclones).
- **Scientific Status:** `VERIFIED_BENCHMARK_FROZEN`
- **Accepted Empirical Benchmark (Suite B Earth-Fixed, N=2):**
  - Cyclone BIPARJOY: RMSE $= 19.98\text{ K}$, MAE $= 16.60\text{ K}$, PSNR $= 16.27\text{ dB}$, SSIM $= 0.5286$, Skill vs Persist-0 $= -0.0354$.
  - Cyclone AMPHAN: RMSE $= 20.27\text{ K}$, MAE $= 16.42\text{ K}$, PSNR $= 16.14\text{ dB}$, SSIM $= 0.5035$, Skill vs Persist-0 $= +0.1060$.
- **Known Limitations:**
  1. *L2 Oversmoothing:* Pixel-wise MSE regression causes blurred cloud tops, underestimating deep convective cold area ($T_b < 210\text{ K}$) by 8.3%–12.7%.
  2. *Intensity Compression:* Auxiliary Global Average Pooling dilutes spatial gradients, leading to intensity underestimation on intense cyclones ($-10.31\text{ kt}$ on BIPARJOY, $-23.45\text{ kt}$ on AMPHAN).
  3. *Advective Baseline Dominance:* Outperformed by simple Advective Persistence on RMSE and MAE across both test cases in Suite B.

---

### 2.2 Present-State Satellite Intensity Classifier (`satellite_cnn_best.pt`)

```yaml
model_id: "vayumarg-satellite-cnn"
checkpoint_relative_path: "models/vayumarg/vision/satellite_cnn_best.pt"
checkpoint_file_size: 135432053 bytes (129.16 MB)
sha256_hash: "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865"
architecture: "CycloneCNNRegressor (Modified ResNet-18 IR Single-Channel Backbone)"
parameters_count: 11181642
```

- **Functional Purpose:** Present-state ($T_0$) cyclone intensity estimation and category classification from static single-frame satellite imagery.
- **Input Specification:**
  - Shape: `[Batch, 1, 128, 128]` (normalized IR brightness temperature).
  - Preprocessing: $T_b \in [180\text{ K}, 310\text{ K}] \to [0, 255]$ inverted grayscale, normalized with mean=0.45, std=0.22.
- **Output Specification:**
  - Continuous Head: Native 1-minute sustained wind speed (knots).
  - Categorical Head: Discrete logits and probabilities across **6 experimental native 1-minute wind bins**:
    - Bin 0: $< 28\text{ kt}$ (Tropical Depression)
    - Bin 1: $28 - 33\text{ kt}$ (Deep Depression)
    - Bin 2: $34 - 47\text{ kt}$ (Cyclonic Storm)
    - Bin 3: $48 - 63\text{ kt}$ (Severe Cyclonic Storm)
    - Bin 4: $64 - 89\text{ kt}$ (Very Severe Cyclonic Storm)
    - Bin 5: $\ge 90\text{ kt}$ (Extremely Severe / Super Cyclonic Storm)
- **Training Source:** NASA IMPACT / NOAA GOES Clean IR ($10.3 - 10.4\,\mu\text{m}$) subset (2,500 samples). Not trained on synthetic TCIR pilot.
- **Scientific Status:** `EXPERIMENTAL_TRANSFER_PROTOTYPE`
- **Zero-Shot Transfer Benchmark on INSAT-3DR ($N=10$):**
  - Native Wind MAE: $23.97\text{ kt}$ | Native Wind RMSE: $31.00\text{ kt}$ | Mean Bias: $-23.97\text{ kt}$
  - Pearson Linear Correlation: $r = 0.1504$ (linear correlation essentially absent).
  - Exact Category Accuracy: $70.0\%$ | Within $\pm 1$ Category: $90.0\%$
- **Known Limitations:**
  1. *Saturation on Severe Cyclones:* Regressor saturates around $75 - 80\text{ kt}$. On Super Cyclone Fani ($135\text{ kt}$ JTWC), predicts only $55.7\text{ kt}$ (error $-79.3\text{ kt}$).
  2. *Inverted Intensity Ranking:* Predicts $80.3\text{ kt}$ for Biparjoy and $76.1\text{ kt}$ for Amphan, inverting true physical ranking.
  3. *Dual-Head Discrepancy:* On Category 4/5 storms, classification head predicts Bin 5 ($\ge 90\text{ kt}$) while regression head predicts $76 - 80\text{ kt}$ (Bin 4).

---

### 2.3 Cyclone Trajectory Predictor (`track_gru_best.pt`)

```yaml
model_id: "vayumarg-track-gru-v1"
checkpoint_relative_path: "models/vayumarg/track_gru_best.pt"
checkpoint_file_size: 1729622 bytes (1.65 MB)
sha256_hash: "24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986"
architecture: "2-Layer Gated Recurrent Unit (GRU) with Linear Projection Heads"
parameters_count: 141802
```

- **Functional Purpose:** Multi-step forward trajectory prediction from historical best-track sequences.
- **Input Specification:** Historical track fixes: `[Batch, SeqLen=8, Features=7]` (`lat`, `lon`, $\Delta\text{lat}$, $\Delta\text{lon}$, `wind_kt`, `pressure_mb`, `heading`).
- **Output Specification:** Predicted coordinates for supported lead horizons: **+6h, +12h, and +24h**.
- **Supported Horizons:** **+6h, +12h, +24h** only (+48h and +72h are unsupported by `ForecastAdapter`).
- **Training Source:** IBTrACS v04r01 North Indian Ocean basin archive (1980–2024; 8,201 training fixes across 331 cyclones).
- **Scientific Status:** `BENCHMARK_BASELINE_FROZEN`
- **Known Limitations:**
  - *Drift and Negative Skill:* Pure unconstrained GRU exhibits negative skill relative to simple Geodesic Constant Motion across all lead times:
    - +6h: $42.19\text{ km}$ vs $35.32\text{ km}$ ($-19.4\%$ skill)
    - +12h: $89.77\text{ km}$ vs $78.27\text{ km}$ ($-14.7\%$ skill)
    - +24h: $239.35\text{ km}$ vs $180.49\text{ km}$ ($-32.6\%$ skill)

---

### 2.4 Hybrid Residual Track Forecaster (`track_hybrid_residual_best.pt`)

```yaml
model_id: "vayumarg-track-hybrid-v1"
checkpoint_relative_path: "models/vayumarg/track_hybrid_residual_best.pt"
checkpoint_file_size: 210882 bytes (0.20 MB)
sha256_hash: "7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0"
architecture: "Geodesic Constant Motion + Bounded Neural Residual (tanh * M_h)"
parameters_count: 18434
```

- **Functional Purpose:** Physics-guided track forecasting. Anchors the trajectory to geodesic constant-motion extrapolation and applies a neural residual network with bounded displacement constraints.
- **Input Specification:** Recent historical fixes (at least 2 consecutive synoptic observations to compute velocity vector).
- **Output Specification:** Refined coordinates for **+6h, +12h, and +24h** lead times.
- **Supported Horizons:** **+6h, +12h, +24h**.
- **Scientific Status:** `VERIFIED_RESEARCH_PROTOTYPE`
- **Empirical Track Performance (1,216 test sequence windows across 51 held-out storms):**
  - +6h Mean Error: **$33.31\text{ km}$** (+5.71% skill vs Geodesic, +21.06% vs GRU)
  - +12h Mean Error: **$70.62\text{ km}$** (+9.78% skill vs Geodesic, +21.34% vs GRU)
  - +24h Mean Error: **$158.06\text{ km}$** (+12.43% skill vs Geodesic, +33.96% vs GRU)
  - *Statistical Significance:* 95% bootstrap confidence interval strictly positive across all horizons.
- **Known Limitations:**
  1. *Untrained Intensity Head:* The hybrid model's wind head is **untrained** (MAE $40.39\text{ kt}$ at +6h). Persistence of intensity must be used instead.
  2. *No Pressure or Ellipse Outputs:* Does not generate central pressure predictions or CLIPER uncertainty ellipses.

---

## 3. Comprehensive Verification Matrix

| Model Key | Checkpoint Size | Parameter Count | Causal Status | Verified Horizons | Primary Evaluated Task |
|---|---|---|---|---|---|
| `satellite_convlstm` | 4.15 MB | 361,282 | Verified Causal (Suite B) | +3h nominal | 3h Spatial Nowcasting ($T_b$) |
| `satellite_cnn` | 129.16 MB | 11,181,642 | Verified Causal | Present ($T_0$) | 1-min Wind & 6-Bin Class |
| `track_gru` | 1.65 MB | 141,802 | Verified Causal | +6h, +12h, +24h | Multi-Step Trajectory (Drifts) |
| `track_hybrid_residual` | 0.20 MB | 18,434 | Verified Causal | +6h, +12h, +24h | Geodesic + Neural Residual Track |
