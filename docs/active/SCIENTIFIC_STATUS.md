# VAYUMARG 3.0 — Consolidated Scientific Status & Acceptance Register

**Document ID:** `DOC-ACT-001`  
**Classification:** Authoritative Scientific Status (Single Source of Truth)  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Last Updated:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  
**Verified Source Commits:** P1.3D (`45406f8`), P1.3E (`513ddc4`), P1.3F (`ddcfa30`)  

---

## 1. Scientific Status Taxonomy

- `VERIFIED`: Mathematically or empirically confirmed across independent test suites and forensic audits.
- `REPORTED_NOT_INDEPENDENTLY_VERIFIED`: Claimed in exploratory reports; unverified on held-out benchmarks.
- `CONDITIONAL`: Valid only under explicit physical constraints or domain assumptions.
- `SUPERSEDED`: Formally overturned or corrected by a subsequent accepted milestone.
- `REJECTED`: Scientifically invalid, acausal, or mathematically non-defensible.
- `EXPERIMENTAL`: Active prototype under evaluation; non-production baseline.
- `PENDING`: Active workstream not yet independently audited or formally accepted into release baseline.

---

## 2. Core Project Objectives & Modular Decoupling

| Objective / Invariant | Accepted Scientific Reality | Supporting Artifact & Commit | Status |
|---|---|---|---|
| **Mission Scope** | AI/ML decision-support system for North Indian Ocean (`BOB`, `ARB`) Tropical Cyclones (SIH26070). | `reports/v3/VAYUMARG_3_0_PRODUCT_REQUIREMENTS.md` (`45406f8`) | `VERIFIED` |
| **Strict Decoupling** | Module B (Track & Intensity Forecasting) does **not** consume Module A outputs. | `src/vayumarg/module_b/forecast_adapter.py` (`ddcfa30`) | `VERIFIED` |
| **Evaluation Framework** | All evaluations are classified as **Retrospective Benchmarks** (post-season best-track coordinates used for storm centering). Real-time operational lead time remains unverified in archive metadata. | `reports/v3/P1_3D_FINAL_RESEARCH_DECISION.md` (`45406f8`) | `VERIFIED` |
| **Model Retraining** | Retraining is strictly prohibited prior to curation and QC of the expanded NIO-20 cohort. All 4 checkpoints remain frozen. | `data/manifests/p13d_scientific_correction_manifest.json` (`45406f8`) | `VERIFIED` |

---

## 3. Module A: Satellite Nowcasting & Intensity Classification

**Key Distinction:** Module A contains two distinct model subsystems that must not be conflated:
1. **ConvLSTM Spatiotemporal Nowcaster (`satellite_convlstm_best.pt`):** Generates a 3-hour forward nowcast of the $64 \times 64$ brightness temperature field ($T_b$) from a 6-hour historical input sequence ($T_{-6h}, T_{-3h}, T_0$), with an auxiliary continuous wind output.
2. **ResNet-18 IR Intensity Classifier (`satellite_cnn_best.pt`):** Present-state ($T_0$) static single-image model that outputs continuous 1-minute wind and discrete categories.

> [!NOTE]
> *Cross-Branch Reference:* Module A inference service implementation (`src/vayumarg/module_a/service.py`) originates on workstream branch `feat/v3-p13e-module-a-readiness` (commit `513ddc4`) and is pending merge into unified integration branch `feat/v3-p13h-unified-prototype`.

| Scientific Component | Empirical Finding & Evidence | Supporting Artifact | Status |
|---|---|---|---|
| **ConvLSTM Image Stability** | Produces bounded, stable brightness temperature fields in $[0, 1]$ ($180\text{ K}$ to $310\text{ K}$) on CPU within 51–206 ms. | `data/manifests/p13c_two_cyclone_benchmark_manifest.json` (`08c1ea8`) | `VERIFIED` |
| **ConvLSTM Spatial Skill** | In Suite B (Earth-fixed), ConvLSTM is beaten on RMSE and MAE by simple Advective Persistence across both test storms ($N=2$). Skill vs Advective Persistence is negative. | `data/manifests/p13d_numerical_audit.json` (`45406f8`) | `VERIFIED` |
| **L2 Convective Damping** | Pixel-wise MSE regression causes spatial oversmoothing, under-predicting deep convective cold area ($T_b < 210\text{ K}$) by 8.3%–12.7%. | `reports/v3/P1_3D_METRIC_AND_SPATIAL_AUDIT.md` (`45406f8`) | `VERIFIED` |
| **Causal Suite B Verification** | Anchors bounding box to stationary geographical coordinates at issue time $T_0$. Sole causally valid evaluation. | `reports/v3/P1_3D_CAUSALITY_AND_ORACLE_AUDIT.md` (`45406f8`) | `VERIFIED` |
| **Suite A Oracle Rejection** | Re-centers crop on future $T_0+3\text{h}$ storm eye. Requires unknowable future coordinates; rejected as operational framework. | `reports/v3/P1_3D_CAUSALITY_AND_ORACLE_AUDIT.md` (`45406f8`) | `REJECTED` |
| **CNN Category Output** | Discrete classifier head outputs **6 experimental native 1-minute wind bins** (Bin 0: <28 kt to Bin 5: $\ge$90 kt), **not** 7 IMD categories. | `src/vayumarg/module_a/contracts.py` (`513ddc4`) | `VERIFIED` |
| **CNN Training Source** | NASA IMPACT / NOAA GOES Clean IR (11 µm) subset (2,500 samples). Not trained on synthetic TCIR pilot. | `reports/v3/P1_3E_MODULE_A_READINESS.md` (`513ddc4`) | `VERIFIED` |
| **CNN Zero-Shot Transfer Gap** | Transfer to INSAT-3DR ($N=10$ cases) yields MAE $23.97\text{ kt}$, RMSE $31.00\text{ kt}$, bias $-23.97\text{ kt}$, and linear correlation $r = 0.1504$. Saturates on Category 4/5 storms (e.g. Fani $135\text{ kt}$ JTWC predicted as $55.7\text{ kt}$). | `data/manifests/p13e_module_a_benchmark_manifest.json` (`513ddc4`) | `VERIFIED_LIMITATION` |
| **CNN Dual-Head Discrepancy** | On intense storms (Amphan, Biparjoy), classification head predicts Bin 5 ($\ge 90\text{ kt}$), while regression head predicts $76-80\text{ kt}$ (Bin 4). | `reports/v3/P1_3E_MODULE_A_READINESS.md` (`513ddc4`) | `VERIFIED_LIMITATION` |

---

## 4. Module B: Track & Intensity Forecasting

> [!NOTE]
> *Cross-Branch Reference:* Module B forecast adapter implementation (`src/vayumarg/module_b/forecast_adapter.py`) originates on workstream branch `feat/v3-p13f-module-b-forecast` (commit `ddcfa30`) and is pending merge into unified integration branch `feat/v3-p13h-unified-prototype`.

| Scientific Component | Empirical Finding & Evidence | Supporting Artifact | Status |
|---|---|---|---|
| **Supported Forecast Horizons** | Evaluated and supported lead times are **+6 hours, +12 hours, and +24 hours**. Horizons of +48h and +72h are **unsupported** by the forecast adapter. | `src/vayumarg/module_b/forecast_adapter.py` (`ddcfa30`) | `VERIFIED` |
| **Pure GRU Drift (Negative Skill)** | Pure GRU track error is worse than Geodesic Constant Motion across all horizons: +6h: $42.2\text{ km}$ vs $35.3\text{ km}$ ($-19.4\%$ skill); +12h: $89.8\text{ km}$ vs $78.3\text{ km}$ ($-14.7\%$ skill); +24h: $239.4\text{ km}$ vs $180.5\text{ km}$ ($-32.6\%$ skill). | `reports/v3/P1_3F_TRACK_INTENSITY_RESULTS.md` (`ddcfa30`) | `VERIFIED` |
| **Hybrid Residual Forecaster** | Geodesic constant-motion extrapolation + bounded neural residual displacement ($\tanh(\cdot) \times M_h$). Beats constant motion: +6h: $33.3\text{ km}$ (+5.7% skill); +12h: $70.6\text{ km}$ (+9.8% skill); +24h: $158.1\text{ km}$ (+12.4% skill). Statistically significant over 10,000 bootstrap iterations. | `data/manifests/p13f_forecast_evaluation_manifest.json` (`ddcfa30`) | `VERIFIED` |
| **Hybrid Model Wind Head** | The hybrid model's auxiliary intensity head is **UNTRAINED** (MAE $40.39\text{ kt}$ at +6h). Simple persistence of intensity is the superior intensity baseline (MAE $3.98\text{ kt}$ at +6h). | `reports/v3/P1_3F_TRACK_INTENSITY_RESULTS.md` (`ddcfa30`) | `VERIFIED_LIMITATION` |
| **Unsupported Module B Outputs** | Claims that Module B outputs central pressure, category probability distributions, or CLIPER uncertainty ellipses are **factually incorrect** and unsupported by code. | `src/vayumarg/module_b/forecast_adapter.py` (`ddcfa30`) | `REJECTED_CLAIM` |

---

## 5. Meteorological Conventions & Wind Averaging Standards

| Principle | Accepted Standard | Supporting Evidence | Status |
|---|---|---|---|
| **Rejection of 0.88 Factor** | $0.88$ (Atkinson-Holliday) converts 1-minute to **10-minute** wind, not 3-minute. Its application in P1.3C falsely penalized model errors by $4.5$–$5.2\text{ kt}$. Permanently rejected. | `WMO/TD-No. 1555`; `reports/v3/P1_3D_WIND_STANDARD_CORRECTION.md` | `REJECTED_FACTOR` |
| **Cross-Standard Comparison** | Comparing native 1-minute model predictions directly to IMD 3-minute ground truth without an authenticated boundary-layer turbulence model is strictly classified: | `reports/v3/P1_3D_WIND_STANDARD_CORRECTION.md` (`45406f8`) | `NOT_DIRECTLY_COMPARABLE` |
| **Native Ground Truth Sources** | Model winds must be compared against native 1-minute JTWC/IBTrACS fixes. Exploratory sensitivity using Harper et al. (2010) marine turbulence factor ($R_{3/1} \in [0.93, 0.95]$) is purely illustrative. | `reports/v3/P1_3E_MODULE_A_READINESS.md` (`513ddc4`) | `CONDITIONAL_ILLUSTRATION` |

---

## 6. Accepted Benchmark Results (Suite B Earth-Fixed, N=2)

The numerical metrics below are verified directly against `data/manifests/p13d_numerical_audit.json` (`45406f8`):

> [!IMPORTANT]
> **Observation Span vs Forecast Horizon Distinction:**
> - **Total Sequence Duration:** **9.0 hours** from earliest historical input $T_1$ (17:58 UTC) to target verification $T_4$ (02:58 UTC next day).
> - **Historical Input Duration:** **6.0 hours** across three frames: $T_1$ (17:58 UTC, $T_0-6\text{h}$), $T_2$ (20:58 UTC, $T_0-3\text{h}$), and $T_3$ (23:58 UTC, $T_0$).
> - **Forecast Horizon:** **3.0 hours** lead time from issue time $T_3$ ($T_0$, 23:58 UTC) to target validity $T_4$ (02:58 UTC next day).

### Cyclone BIPARJOY (Chronology: 2023-06-12 17:58 UTC to 2023-06-13 02:58 UTC)
- **Granules & Measured Durations (source: `data/manifests/p12e_r_reconciliation_ledger.json`):**
  - $T_1$ (17:58 UTC): `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` — Scan duration: **258 seconds (4m 18s)** (17:58:29 to 18:02:47 UTC)
  - $T_2$ (20:58 UTC): `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` — Scan duration: **258 seconds (4m 18s)** (20:58:31 to 21:02:49 UTC)
  - $T_3$ / $T_0$ (23:58 UTC): `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` — Scan duration: **257 seconds (4m 17s)** (23:58:30 to 00:02:47 UTC)
  - $T_4$ / Target (02:58 UTC): `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` — Scan duration: **257 seconds (4m 17s)** (02:58:30 to 03:02:47 UTC)
- **Suite B Earth-Fixed Spatial Metrics:**
  - **ConvLSTM:** RMSE $= 19.98\text{ K}$, MAE $= 16.60\text{ K}$, PSNR $= 16.27\text{ dB}$, SSIM $= 0.5286$, Skill vs Persist-0 $= \mathbf{-0.0354}$
  - **Advective Persistence:** RMSE $= 15.77\text{ K}$, MAE $= 11.83\text{ K}$, PSNR $= 18.32\text{ dB}$, SSIM $= 0.4810$, Skill vs Persist-0 $= \mathbf{+0.3553}$
  - **Zero-Order Persistence:** RMSE $= 19.64\text{ K}$, MAE $= 15.00\text{ K}$, PSNR $= 16.42\text{ dB}$, SSIM $= 0.4548$, Skill $= 0.0$
- **Target Intensity at $T_4$ (2023-06-13 03:00 UTC):**
  - IMD Ground Truth (3-min): $85.0\text{ kt}$ | JTWC Ground Truth (1-min): $88.0\text{ kt}$
  - ConvLSTM native 1-min prediction: $77.69\text{ kt}$ (Error vs JTWC: $\mathbf{-10.31\text{ kt}}$, $-11.7\%$)

### Cyclone AMPHAN (Chronology: 2020-05-19 17:58 UTC to 2020-05-20 02:58 UTC)
- **Granules & Measured Durations (source: HDF5 header audit in `reports/v3/P1_3D_CAUSALITY_AND_ORACLE_AUDIT.md`):**
  - $T_1$ (17:58 UTC): `AMPHAN_20200519_1758_MULTICHANNEL.h5` (derived from `3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5`)
  - $T_2$ (20:58 UTC): `AMPHAN_20200519_2058_MULTICHANNEL.h5` (derived from `3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5`)
  - $T_3$ / $T_0$ (23:58 UTC): `AMPHAN_20200519_2358_MULTICHANNEL.h5` — Scan duration: **257 seconds (4m 17s)** (23:58:07 to 00:02:24 UTC, HDF5 header confirmed `Product_Type: RAPID_SCAN`)
  - $T_4$ / Target (02:58 UTC): `AMPHAN_20200520_0258_MULTICHANNEL.h5` — Scan duration: **257 seconds (4m 17s)** (02:58:07 to 03:02:24 UTC, HDF5 header confirmed `Product_Type: RAPID_SCAN`)
- **Suite B Earth-Fixed Spatial Metrics:**
  - **ConvLSTM:** RMSE $= 20.27\text{ K}$, MAE $= 16.42\text{ K}$, PSNR $= 16.14\text{ dB}$, SSIM $= 0.5035$, Skill vs Persist-0 $= \mathbf{+0.1060}$
  - **Advective Persistence:** RMSE $= 18.08\text{ K}$, MAE $= 12.84\text{ K}$, PSNR $= 17.14\text{ dB}$, SSIM $= 0.5455$, Skill vs Persist-0 $= \mathbf{+0.2890}$
  - **Zero-Order Persistence:** RMSE $= 21.44\text{ K}$, MAE $= 15.36\text{ K}$, PSNR $= 15.66\text{ dB}$, SSIM $= 0.4702$, Skill $= 0.0$
- **Target Intensity at $T_4$ (2020-05-20 03:00 UTC):**
  - IMD Ground Truth (3-min): $90.0\text{ kt}$ (synoptic best-track $95.0\text{ kt}$) | JTWC Ground Truth (1-min): $98.0\text{ kt}$ (interpolated `USA_WIND`)
  - ConvLSTM native 1-min prediction: $74.55\text{ kt}$ (Error vs JTWC: $\mathbf{-23.45\text{ kt}}$, $-23.9\%$)
