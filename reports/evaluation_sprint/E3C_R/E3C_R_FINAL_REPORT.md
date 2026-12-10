# VAYUMARG 4.0 — Phase E3C-R Final Report

**FINAL STATUS:** `E3C_SCIENTIFIC_INPUT_ACCEPTED`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `72126fcadf6f4c802e8e021fbdcadb132f5b8743` (on top of `e054a9001bc6faef2aac02063b61ba55ef345349`)  

---

## 1. Product Compatibility Verdict (Gates 1–3)

- **Demo Crop Lineage (`BIPARJOY`, `REMAL`):** **Category B (Reprojected `L1B_STD`-derived products)** (`3RIMG_*_L1B_STD_V01R00.h5`, `800×800 km`, `4.0 km/px`). Raw `L1B_STD` geolocation granules for those timestamps are absent, so an exact `L1B_STD -> L1C_SGP` Mercator reprojection cannot be verified.
- **Fail-Closed Policy:** `ExpC_ResNet18_IR_WV_BoundedFullFT` **blocks `L1B_STD` inputs** in `src/vayumarg/ml/experimental_e2.py` with **`422 INCOMPATIBLE_INPUT`**, preserving production `satellite_cnn` functionality on `L1B_STD` demo crops and offering a one-click switch in `SatelliteScreen.tsx` to a genuine `L1C_SGP` sample (`ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5`).

---

## 2. Genuine `L1C_SGP` Live Inference & Parity (Gates 4–5)

- **Development `L1C_SGP` Asset:** `ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5` (`2022126N07095`, M4A `train` split, `3RIMG_08MAY2022_0602_L1C_SGP_V01R00.h5`, SHA-256 `6ff71769a927d6d62463f1fc93420d38a445050c50a43cb5813954d742dfa2f1`, Mercator `201×201`).
- **3-Way Numerical Parity (`ASANI`):**
  - Direct frozen 3-seed `ExpC` inference (`insat_l1c_crops_m4a_v2.h5[18]`): **`37.9 kt`**
  - Live `POST /v1/analysis` (`ExpC_ResNet18_IR_WV_BoundedFullFT`): **`37.9 kt`** (`product_level: L1C_SGP`, `0.0 kt` diff)
  - Playwright Browser (`#satellite-laboratory`): **`37.9 kt (JTWC_1min)`**
- **Fail-Closed & Error Handling Verified:** `ExpC` on `BIPARJOY` (`L1B_STD`) and `REMAL` (`L1B_STD`) returned `422 INCOMPATIBLE_INPUT`; unknown model ID returned `422 UNKNOWN_MODEL_ID`; path traversal returned `422 INVALID_SATELLITE_ASSET_REF`; `satellite_cnn` on `BIPARJOY_2358` returned `80.3 kt` in both API and browser.

---

## 3. Regression & Checkpoint Integrity (Gate 6)

- `pytest tests/unit/test_e3c_router_corrections.py tests/unit/test_e3b_expc_integration.py tests/unit/test_e2_1_acceptance.py tests/unit/test_e2_2_integrity.py -v` -> **24 passed** in `94.99s`.
- All `42` production, `6` M4B finalist, and `1` M3 baseline checkpoints verified unchanged; frozen M5A/M5B evidence untouched; Windows launcher (`start_vayumarg.ps1` / `stop_vayumarg.ps1`) verified clean.

---

## 4. Remaining Limitations

- `ExpC` remains `EXPERIMENTAL_CANDIDATE` (opt-in only) due to M5B `>=64 kt` MAE (`23.28 kt`) and because `L1B_STD` demo crops remain incompatible until native `L1C_SGP` ingestion is used for those storms.
