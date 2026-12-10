# VAYUMARG 3.0 — P1.3D PHASE 0 BASELINE INTEGRITY AUDIT

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3D Phase 0  
**Role:** Independent Scientific Verification Engineer, Meteorological Data-Quality Auditor & ML Evaluation Lead  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Base Commit:** `08c1ea8` (`feat/v3-p13c-two-cyclone-validation`)  
**Protected Main:** `51a0a8888aa30df02e070f3511ed27c0e6878919`  

---

## 1. Executive Summary & Verification Verdict

An exhaustive baseline integrity audit was conducted across the physical disk assets, frozen machine learning model checkpoints, relational geospatial database, and regression test suites prior to implementing any scientific corrections.

```
+-------------------------------------------------------------------------------+
| PHASE 0 BASELINE INTEGRITY VERDICT: PASSED                                     |
|                                                                               |
| [X] All 4 Frozen Model Checkpoints: 100% Bit-for-Bit Verified (Unmutated)      |
| [X] All 14 Core Astronomical & Sensor HDF5/NumPy Assets: 100% Verified        |
| [X] PostgreSQL PostGIS Database: 100% Read-Only Unmutated (1,860 storms)      |
| [X] Pre-Existing Regression Baseline: 280 / 280 Passing (0 Regressions)       |
| [X] Causal Timestamps & Coordinate Geometries: Fully Reconstructed            |
+-------------------------------------------------------------------------------+
```

---

## 2. Model Checkpoint Verification

All four core deep learning checkpoints were verified against their pre-registered cryptographic digests directly from disk using chunked SHA-256:

| Checkpoint Name | File Path | File Size | SHA-256 Digest | Status |
|---|---|---|---|---|
| `satellite_convlstm` | `models/vayumarg/vision/satellite_convlstm_best.pt` | 5,420,131 B | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | **UNMUTATED** |
| `satellite_cnn` | `models/vayumarg/vision/satellite_cnn_best.pt` | 44,792,851 B | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | **UNMUTATED** |
| `track_gru` | `models/vayumarg/track_gru_best.pt` | 134,743 B | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | **UNMUTATED** |
| `track_hybrid_residual` | `models/vayumarg/track_hybrid_residual_best.pt` | 273,535 B | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | **UNMUTATED** |

---

## 3. Authentic Satellite Granule & Derived Tensor Inventory

All raw ISRO INSAT-3DR Level 1B Standard Full-Disk HDF5 granules and processed arrays for both benchmark cyclones were re-verified:

### Cyclone AMPHAN (Bay of Bengal, May 2020)
| Asset Name | Relative Path | Byte Size | SHA-256 Digest |
|---|---|---|---|
| $T_1$ Raw Granule (1758 UTC) | `data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5` | 290,904,381 B | `f4d3b197d6d2eedf4c8b4f4a56aae940bade7e1142ae177dba3a792578222b02` |
| $T_2$ Raw Granule (2058 UTC) | `data/staging/satellite/mosdac_p13b/3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5` | 295,396,209 B | `d2b9166642b9a0d12fea3b859632a57f187ab3419fe2fe2832aa59f6de44883e` |
| $T_3$ Anchor Granule (2358 UTC)| `data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | 302,500,294 B | `032cde43fbd6741fd85e86e118144f63137c60f7ce023555cdf04ac38a3f0abb` |
| $T_4$ Target Granule (0258 UTC)| `data/staging/satellite/mosdac_p13b/3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` | 307,619,443 B | `c415d2958fdf63f56bbffcc9f6ee50643fc84f629e9b5c95936b56005efe2283` |
| Standardized Sequence Container| `data/processed/satellite/crops/AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5` | 46,197 B | `598b53230384b84cd07f379deff29eb599bb135a2722152163e1c6c6968ddedd` |
| ConvLSTM Input Tensor $[1, 3, 1, 64, 64]$ | `data/derived/amphan_convlstm_t3_input.npy` | 49,280 B | `d035a15b7f1c6bfc66be20d0aa2c1d4d3d62d391c05f059d9378bc5594b3274d` |
| Oracle Target Ground Truth | `data/derived/amphan_observed_target_t3_gt.npy` | 16,512 B | `3f6213008f223916c853bb021174a2db3a74905c6469d24836a3efd832eb07e5` |
| Earth-Fixed Target Ground Truth| `data/derived/amphan_observed_target_t3_earth_fixed_gt.npy` | 16,512 B | `b5ab32edea1e7341194ff09b44400f303fd0b8e707c23f8c00461ed69c37c5a9` |
| ConvLSTM Predicted Frame $T_4$ | `data/derived/amphan_convlstm_predicted_t4.npy` | 16,512 B | `1df6486fd860df372a8bb230c038d791106009c780ecddce701beab3c444d661` |

### Cyclone BIPARJOY (Arabian Sea, June 2023)
| Asset Name | Relative Path | Byte Size | SHA-256 Digest |
|---|---|---|---|
| $T_1$ Raw Granule (1758 UTC) | `data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` | 294,490,783 B | `a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a` |
| $T_2$ Raw Granule (2058 UTC) | `data/staging/satellite/mosdac_p12b/3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` | 296,863,157 B | `c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6` |
| $T_3$ Anchor Granule (2358 UTC)| `data/raw/satellite/insat_real/3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` | 303,022,442 B | `b2f15cae5139468e2bac1804fd25138bff402b266c7939a7f2cd91a4b5a15220` |
| $T_4$ Target Granule (0258 UTC)| `data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` | 309,107,199 B | `73968d1823493d4648cc927a6b167dfb066746bc3713d6aa70d91a4a6b6c0292` |
| Standardized Sequence Container| `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5` | 78,782 B | `9369df411900c9c6180b661f04110fc419d544fe6faa479f7dabfa5289789d21` |

---

## 4. Database Preservation & Spatial Verification

Direct SQL query against the primary PostGIS database confirms exact preservation of historical research records:
```sql
SELECT count(*) FROM storms;              -- Count: 1860 (100% match)
SELECT count(*) FROM track_observations; -- Count: 104374 (100% match)
```

The database was not altered during P1.3C or P1.3D.

---

## 5. Definition of Evaluation Suites & Coordinates

| Parameter | Suite A: Oracle-Centered Diagnostic | Suite B: Earth-Fixed Causal Evaluation |
|---|---|---|
| **Scientific Purpose** | Isolates morphology/convection from track error | Evaluates genuine translation across stationary grid |
| **Operational Feasibility** | **Retrospective Diagnostic Only (Non-Deployable)** | **Causally Deployable Operational Baseline** |
| **AMPHAN Target Center** | $(19.80^\circ\text{N}, 87.70^\circ\text{E})$ [Observed at $T_4$] | $(19.10^\circ\text{N}, 87.50^\circ\text{E})$ [Known at $T_3$] |
| **BIPARJOY Target Center** | $(20.90^\circ\text{N}, 66.90^\circ\text{E})$ [Observed at $T_4$] | $(20.60^\circ\text{N}, 67.00^\circ\text{E})$ [Known at $T_3$] |
| **Future Center Required?**| **YES (Oracle Leakage if claimed as forecast)**| **NO (Strictly Causal)** |
| **Advection Vector Input** | Historical motion ($T_2 \to T_3$) | Historical motion ($T_2 \to T_3$) |

With Phase 0 complete and fully verified, execution moves to Phase 1 (Critical Wind-Averaging Correction).
