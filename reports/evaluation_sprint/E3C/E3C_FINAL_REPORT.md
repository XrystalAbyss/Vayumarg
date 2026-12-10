# VAYUMARG 4.0 — Phase E3C Final Report

**FINAL STATUS:** `E3C_AUTOMATED_ACCEPTANCE_PASSED`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `f7d91835dd452830c445e559a5e31103ae684c73`  

---

## 1. Scientific Input Compatibility Verdict (Gate 1)

- **Physical Kelvin & Normalization Parity:** `BIPARJOY_20230612_2058_MULTICHANNEL.h5`, `BIPARJOY_20230612_2358_MULTICHANNEL.h5`, and `REMAL_20240526_1802_MULTICHANNEL.h5` use ISRO MOSDAC INSAT-3DR physical Kelvin LUTs (`TIR-1` 4 km, `WV` 8 km resampled to 4 km on a `201×201` `800×800 km` grid) and identical M4B/M5B normalization (`(clip(TIR1,170,320)-245)/35`, `(clip(WV,180,270)-235)/18`, `224×224` resize).
- **WV Border-Fill Defect Found & Fixed:** `REMAL_20240526_1802_MULTICHANNEL.h5` had `401` zero-value (`0.0 K`) border pixels (`0.99%`) in `coregistered/WV` from bilinear resampling of `native/WV/brightness_temperature_k` (`179.69–256.25 K`). `src/vayumarg/ml/experimental_e2.py` now validates both `TIR1` and `WV` against `[100, 360] K`, rejects `>25%` invalid pixels with `422 INCOMPATIBLE_INPUT`, and masks `<=25%` border-fill pixels to neutral `NaN -> 235.0 K` instead of clipping `0.0 K` to `180.0 K`.
- **Product-Level Domain Caveat (`L1B_STD` vs `L1C_SGP`):** Demo crops are derived from `L1B_STD` granules (`3RIMG_*_L1B_STD_V01R00.h5`), whereas M4B/M5B `ExpC` was trained and evaluated on Mercator-projected `L1C_SGP` granules. M5B's `16.18 kt` held-out MAE on `L1C_SGP` is therefore not claimed as directly validated on `L1B_STD` demo crops.

---

## 2. Explanation of E3B Output Discrepancies & API/Browser Parity (Gate 2)

- **Root Cause of E3B Discrepancy:** Direct API tested `BIPARJOY_20230612_2058_MULTICHANNEL.h5` (`3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5`, center `20.3°N, 67.2°E`), whereas the Satellite Laboratory browser UI loaded `BIPARJOY_20230612_2358_MULTICHANNEL.h5` (`3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5`, center `20.6°N, 67.0°E`) — two distinct overpasses 3 hours apart.
- **Verified Exact Parity on Identical Inputs:**
  - `BIPARJOY_20230612_2058_MULTICHANNEL.h5`: API `satellite_cnn = 70.1 kt`, `ExpC = 44.5 kt` (`44.33 / 44.14 / 44.98`)
  - `BIPARJOY_20230612_2358_MULTICHANNEL.h5`: API = Browser (`satellite_cnn = 80.3 kt`, `ExpC = 41.1 kt` [`41.41 / 40.96 / 40.93`])
  - `REMAL_20240526_1802_MULTICHANNEL.h5`: API = Browser (`satellite_cnn = 46.9 kt`, `ExpC = 28.3 kt` [`28.53 / 27.39 / 29.06`])

---

## 3. Automated User Journeys, Performance & Regression (Gates 3–6)

- **Experimental Safety:** `satellite_cnn` remains default; `ExpC` is opt-in, loads 3 SHA-256-verified seeds, computes exact arithmetic mean, rejects unknown models (`422 UNKNOWN_MODEL_ID`) and invalid inputs (`422 INCOMPATIBLE_INPUT`), and preserves `JTWC_1min` vs `IMD 3-min` separation.
- **Automated Journeys (`BIPARJOY`, `REMAL`, `TAUKTAE`):** Verified launcher (`7/7` `[PASS]`), `/v1/health` (`4.0.0`), timelines (`113`, `40`, `49` fixes), `B3` (`hybrid_residual`), `w0_persistence`, `imd_lgbm`, `imd_compact_gru`, Playwright `#satellite-laboratory` (`0` console errors), and clean shutdown (`scripts/stop_vayumarg.ps1`).
- **Performance Hardening:** Added thread-safe singleton `_get_exp_sat_runner()` in `src/vayumarg/api/routers/unified_v1.py`, eliminating per-request 3-checkpoint reloads (`ExpC` first call `4116.46 ms` -> cached repeat `73.79 ms`; `GET /v1/health` `759.23 ms`; GPU memory `839.0 / 6141.0 MB`).
- **Regression & Integrity:** `pytest tests/unit/test_e3b_expc_integration.py tests/unit/test_e2_1_acceptance.py tests/unit/test_e2_2_integrity.py -v` -> **12 passed** in `152.50s`. All `42` production, `6` M4B finalist, and `1` M3 baseline checkpoints verified unchanged; frozen M5A/M5B artifacts untouched.

---

## 4. Remaining Defects & Recommended Next Engineering Phase

- **Remaining Caveats:** High-intensity (`>=64 kt`) MAE (`23.28 kt` on M5B `L1C_SGP`) and `L1B_STD` vs `L1C_SGP` projection mismatch mean `ExpC` must remain `EXPERIMENTAL_CANDIDATE` (opt-in only).
- **Recommended Next Phase:** **Module A High-Intensity & L1C Unification (M6)** — harmonize `L1C_SGP` ingestion for live/demo crops and target `>=64 kt` intensity calibration/training before any production promotion candidate review.
