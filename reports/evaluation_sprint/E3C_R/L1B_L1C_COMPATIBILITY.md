# E3C-R L1B_STD vs L1C_SGP Compatibility Decision

**Date:** 2026-11-30  
**Verdict:** **FAIL CLOSED FOR `ExpC` ON `L1B_STD`-DERIVED DEMONSTRATION ASSETS; GENUINE `L1C_SGP` PATH ENABLED**

---

## 1. Source Product Provenance (Gate 1)

- `BIPARJOY_20230612_2058_MULTICHANNEL.h5`, `BIPARJOY_20230612_2358_MULTICHANNEL.h5`, and `REMAL_20240526_1802_MULTICHANNEL.h5` carry `granule_filename = 3RIMG_*_L1B_STD_V01R00.h5` (**Category B: Reprojected `L1B_STD`-derived products**, `extent_km = 800.0`, `4.0 km/px`).
- Raw `L1B_STD` geolocation granules for those timestamps are not present in `data/raw/satellite/`, so an exact `L1B_STD -> L1C_SGP` Mercator reprojection cannot be executed or verified against matching `L1C_SGP` acquisitions.

## 2. Frozen `ExpC` Contract & Decision (Gates 2–3)

- `ExpC_ResNet18_IR_WV_BoundedFullFT` was trained and evaluated (M4B/M5B) exclusively on **ISRO MOSDAC `L1C_SGP`** Mercator-projected `201×201` (`804×804 km`, `4 km/px` TIR1, `8 km` native WV) crops.
- **Fail-Closed Policy:** `src/vayumarg/ml/experimental_e2.py` now checks `product_level == "L1C_SGP"`, `"L1C_SGP"` in `granule_filename`, and `projection == "Mercator"` for `ExpC`. Any `L1B_STD` or unknown-provenance crop is rejected with **`422 INCOMPATIBLE_INPUT`**, explaining the mismatch and suggesting `ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5` (or switching to `satellite_cnn`).

## 3. Genuine `L1C_SGP` Development Inference (Gate 4)

- Exported genuine `L1C_SGP` development crop `ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5` (`2022126N07095`, M4A `train` split, `3RIMG_08MAY2022_0602_L1C_SGP_V01R00.h5`, SHA-256 `6ff71769a927d6d62463f1fc93420d38a445050c50a43cb5813954d742dfa2f1`).
- **3-Way Parity Verified:** Direct frozen `ExpC` inference (`37.9 kt`) == Live `POST /v1/analysis` (`37.9 kt`) == Playwright Browser `#satellite-laboratory` (`37.9 kt`).
