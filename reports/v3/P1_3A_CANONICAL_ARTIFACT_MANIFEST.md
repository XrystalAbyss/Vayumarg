# VAYUMARG 3.0 — P1.3A REPORT 1: CANONICAL SCIENTIFIC ARTIFACT & PROVENANCE MANIFEST

**Milestone:** P1.3A — Multi-Cyclone Validation Feasibility & Reproducible Scientific Evidence  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Parent Reconciliation Commit:** `8f575a8e85b0ef86a60313766e59728956cdb746`  
**Author:** Principal Tropical Cyclone Research Scientist & Reproducibility Auditor  
**Date:** November 2026  
**Status:** MACHINE-RECONCILED & CRYPTOGRAPHICALLY LOCKED  

---

## 1. Executive Summary & Purpose

Milestone P1.3A establishes the authoritative machine-readable inventory of all existing scientific assets in the Vayumarg repository. In accordance with Phase A requirements, every raw source HDF5 file, derived multichannel crop, frozen prediction tensor, baseline array, evaluation mask, and model checkpoint has been hashed and cross-referenced against the physical filesystem and live PostGIS database.

This manifest forms the immutable baseline from which any multi-cyclone expansion must be planned. Zero narrative assertions are accepted without bit-level cryptographic verification.

---

## 2. Authoritative Model Checkpoint Registry

All four production model checkpoints reside in `models/vayumarg/` and have been verified bit-for-bit against their protected baseline hashes:

| Checkpoint Identifier | Canonical Relative Path | File Size | SHA-256 Checksum | Architecture & Tensor Contract | Verification Status |
| :--- | :--- | :---: | :--- | :--- | :---: |
| **MODEL_SATELLITE_CNN** | `models/vayumarg/vision/satellite_cnn_best.pt` | 135,432,053 bytes | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | ResNet-50 backbone; input `[B, 4, 128, 128]`; predicts scalar wind intensity (kt). | **VERIFIED** |
| **MODEL_SATELLITE_CONVLSTM** | `models/vayumarg/vision/satellite_convlstm_best.pt` | 4,353,804 bytes | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | 2-layer ConvLSTM + Conv2d head; input `[B, 3, 1, 64, 64]`; outputs next frame `[B, 1, 64, 64]`. | **VERIFIED** |
| **MODEL_TRACK_GRU** | `models/vayumarg/track_gru_best.pt` | 1,729,622 bytes | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | 2-layer bidirectional GRU; input `[B, T, 7]`; outputs track displacements $(\Delta \text{lat}, \Delta \text{lon})$. | **VERIFIED** |
| **MODEL_TRACK_HYBRID_RESIDUAL**| `models/vayumarg/track_hybrid_residual_best.pt` | 210,882 bytes | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | Residual MLP network; input `[B, 16]`; outputs physical drift corrections. | **VERIFIED** |

*Guard Enforcement:* Automated test [`test_canonical_manifest_exists_and_reconciles`](file:///C:/Users/astra/Desktop/Project/Vayumarg/tests/unit/test_p13a_manifest_reconciliation.py) programmatically validates these four hashes on every test execution.

---

## 3. Raw Satellite Granules Inventory (9 Granules On Disk)

Extracted from private scientific storage (`data/raw/` and `data/staging/`):

| Granule Filename | Associated Cyclone | Scan Start (UTC) | Scan End (UTC) | File Size | SHA-256 Checksum | Calibration LUT Status |
| :--- | :--- | :---: | :---: | :---: | :--- | :---: |
| `3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5` | FANI (2019) | 2019-05-02 23:58:12 | 2019-05-03 00:02:29 | 303,911,822 | `5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | AMPHAN (2020) | 2020-05-19 23:58:07 | 2020-05-20 00:02:25 | 302,500,294 | `032cde43fbd6741f238535266850c950942007077a726ea72477bb0b212398a6` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5` | TAUKTAE (2021) | 2021-05-16 23:58:12 | 2021-05-17 00:02:29 | 301,621,093 | `7ff7aefedf27576d1f5a837bbe85113f2a28f4c79d93a571a005e4a06c1e0ac4` | **CORRUPT_FILTER_FAILURE** |
| `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` | BIPARJOY (2023) | 2023-06-12 17:58:29 | 2023-06-12 18:02:47 | 294,490,783 | `a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` | BIPARJOY (2023) | 2023-06-12 20:58:31 | 2023-06-12 21:02:49 | 296,863,157 | `c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` | BIPARJOY (2023) | 2023-06-12 23:58:30 | 2023-06-13 00:02:47 | 303,022,442 | `b2f15cae5139468e2bac1804fd25138bff402b266c7939a7f2cd91a4b5a15220` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` | BIPARJOY (2023) | 2023-06-13 02:58:30 | 2023-06-13 03:02:47 | 309,107,199 | `73968d1823493d4648cc927a6b167dfb066746bc3713d6aa70d91a4a6b6c0292` | **VALID (179.9 - 340.1 K)** |
| `3RIMG_26MAY2024_1802_L1B_STD_V01R00.h5` | REMAL (2024) | 2024-05-26 18:02:58 | 2024-05-26 18:07:16 | 294,275,518 | `5cfa552f68cebd1ad4f8c47b5ae17e88ef22b78a9c2d153835e38104c4fca2b0` | **VALID (179.9 - 340.1 K)** |
| `3SIMG_25OCT2024_2330_L1B_STD_V01R00.h5` | DANA (2024) | 2024-10-25 23:30:12 | 2024-10-25 23:59:00 | 275,275,100 | `98f3e5640bbc8c1d53fece1506bf446d0a79da525287f3ce10e0aa8ea1f56860` | **VALID (180.0 - 340.0 K)** |

---

## 4. BIPARJOY Evaluation Arrays & Mask Cryptography

Recomputed directly from `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5` and target observations:

| Array Description | Dimensions | Data Type | Value Range | SHA-256 Checksum |
| :--- | :---: | :---: | :---: | :--- |
| **Model Prediction ($\hat{Y}_{01}$)** | `[64, 64]` | `float32` | $[0.0000, 0.8853]$ | `89a7950613b102e4107efcd06cc791c7421838acdbf7168edc8c9a8dc2db1717` |
| **Model Prediction ($\hat{Y}_K$)** | `[64, 64]` | `float32` | $[194.91\text{ K}, 310.00\text{ K}]$ | `c091e19c1efca8022720c77d3a5eaec44425043df2dd10ce83a8d89fac1b9701` |
| **Persistence-0 Baseline ($F_{3, 01}$)** | `[64, 64]` | `float32` | $[0.0000, 1.0000]$ | `6f7191b85b5d2ef55767a2b9c74fef72dac3652997fe342c0324922d0a6b2137` |
| **Persistence-0 Baseline ($F_{3, K}$)** | `[64, 64]` | `float32` | $[180.00\text{ K}, 310.00\text{ K}]$ | `078ad35e37e1dddcbba28883328ce6078baf8f4c8ce2778e0311f96d9c02f7b7` |
| **Linear Trend Baseline ($T_{01}$)** | `[64, 64]` | `float32` | $[0.0000, 1.0000]$ | `6f9a2ed512bcb4bf4344e26963ccf9ac0f580df7a3f1117d055f2fe386931445` |
| **Advective Persistence ($A_{01}$)** | `[64, 64]` | `float32` | $[0.0000, 1.0000]$ | `d660bf876f933c3fd24a1cf192e931a2d2714d3316c040578a15a38c1dd76214` |
| **Target Oracle ($Y_{\text{oracle}, 01}$)** | `[64, 64]` | `float32` | $[0.0863, 1.0000]$ | `7692c0b0c33e01af8bda578f334dab48efc54744fe1db47f288c540f701484a7` |
| **Target Earth-Fixed ($Y_{\text{earth}, 01}$)**| `[64, 64]` | `float32` | $[0.0980, 1.0000]$ | `f0e44a6c91d21e6bf22e31e1284819815ef046acb73985a1a46f5032eed7b034` |
| **Common Valid Pixel Mask** | `[64, 64]` | `uint8` | $\{1\}$ (4,096 valid) | `3431383721510cf1c211de027cf958c183e16db5fabb6b230eb284c85e196aa9` |

*Reconciliation Status:* All hashes match the machine manifest [`data/manifests/p13a_canonical_artifact_manifest.json`](file:///C:/Users/astra/Desktop/Project/Vayumarg/data/manifests/p13a_canonical_artifact_manifest.json).
