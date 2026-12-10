# VAYUMARG 4.0 — Phase M4A Final Report

**Generated (UTC):** 2026-11-29  
**Final Status:** `M4A_NEW_DATA_READY_FOR_TRAINING`

## 1. Gate 1 & Gate 2 — Transfer Root Cause & Fix (`TRANSFER_ROOT_CAUSE.md`, `DOWNLOAD_PROTOCOL_EVIDENCE.json`)
- **Root Cause:** The ephemeral `mdapi.py` harness in `mosdac_client.py` (`_apply_resume_hardening` + per-granule subprocess login/logout + stream exception returning `None` on incomplete `.part`) caused 0 completed granules in M3 despite MOSDAC supporting `206 Partial Content` (`Accept-Ranges: bytes`, `Content-Range`, `Last-Modified`).
- **Fix:** Built `scripts/m4a/mosdac_resumable_downloader.py` with session token reuse, `206` Range-offset + `Last-Modified` validation, atomic `200` restart (never appending `200` to `.part`), explicit `416` handling, `128 KiB` flush + `120s` per-attempt wall-clock guard, and `.verifying.h5` HDF5 + SHA-256 verification before atomic rename.

## 2. Gate 3 & Gate 4 — Progressive Acquisition & 8 New Independent Storms (`MOSDAC_COMPLETED_ACQUISITIONS.json`, `NEW_STORM_SELECTION.json`)
- **Existing 17-Storm Corpus Check:** All 8 prompt candidate names (`TAUKTAE`, `GATI`, `NIVAR`, `MANDOUS`, `HAMOON`, `MIDHILI`, `DANA`, `FENGAL`) were already present in the 17-storm D0 INSAT corpus (`203` crops).
- **8 Genuinely New Storms Selected:** Queried IBTrACS + MOSDAC `3RIMG_L1C_SGP` and selected 8 independent storms (never in D0/M1/M2/M3 or QA/demo):
  - `train`: `YAAS` (2021), `GULAB_SHAHEEN` (2021), `ASANI` (2022), `ASNA` (2024)
  - `val`: `DITWAH` (2025)
  - `test` (protected chronological holdout): `MICHAUNG` (2023), `SHAKHTI` (2025), `MONTHA` (2025)
- **Completed Downloads:**
  - Stage 1: `1` verified `p15e_1` granule (`3RIMG_06NOV2019_1458_L1C_SGP_V01R00.h5`, `0.032 GiB`, SHA-256 `6e231f0aaceea9ae...`).
  - Stage 2: `10/10` verified granules (`0.842 GiB`, `0` failures).
  - Stage 3: `45/45` verified granules (`3.557 GiB`, `0` failures).
  - **Total New Verified Granules:** **`56`** (`4.431 GiB`), maintaining `> 160 GiB` usable disk space above the `40 GiB` reserve.

## 3. Gate 5 & Gate 6 — Pre-Registered Splits & Calibrated Crops (`PRE_REGISTERED_SPLITS.json`, `NEW_CORPUS_READINESS.json`)
- **Usable Labelled Crops:** `55` calibrated `201x201` crops (`0` excluded) across `8` new storms (`train: 27`, `val: 7`, `test: 21`), yielding `25` causal $T=3$ temporal sequences ($\le 18\text{h}$), with `NEWDELHI_WIND` (`3-min`) and `USA_WIND` (`1-min`) preserved separately.

## 4. Gate 7 & Gate 8 — Limited Pilot & Regression (`TRAINING_PILOT_RESULTS.json`)
- **Pilot (`train=144`, `val=36`, protected holdout untouched):**
  - `M4A_Pilot_EffNetB0_IR1`: `val` MAE `12.261 kt` → `11.556 kt`.
  - `M4A_Pilot_ResNet18_IR_WV_PartialFT` (`layer4+fc`): `val` MAE `16.919 kt` → **`8.160 kt`** (epoch 17, `11.51s`).
- **Regression:** `17 passed, 0 failed` (`89.04s`) across `test_d0_mosdac_downloader.py`, `test_mosdac_date_utils.py`, and `test_e2_2r_runtime_corrections.py` (all production checkpoint SHA-256 hashes unchanged).
