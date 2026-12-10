# VAYUMARG 4.0 — Phase M4B Scientific Satellite Transfer Optimization Report

**Generated (UTC):** 2026-11-29  
**Final Status:** `M4B_CANDIDATES_LOCKED_FOR_INDEPENDENT_REVIEW`

## 1. Gate 0 & Gate 1 — Data Integrity, Pilot Reconciliation & Overlap Audit
- **Combined Inventory (`M4B_DATASET_INTEGRITY.json`):** `207` previous + `56` new granules (`263` total), `203` previous + `55` new usable crops (`258` total), `17` previous + `8` new storm identities (`25` total, `0` storm overlap between D0 and M4A).
- **M4A Pilot Reconciliation (`PILOT_SPLIT_RECONCILIATION.json`):**
  - `train=144` = D0 `train` finite `usa_wind_kt` (`122`) + M4A `train` finite `usa_wind_kt` (`22`).
  - `val=36` = D0 `val` finite `usa_wind_kt` (`30`) + M4A `val` finite `usa_wind_kt` (`6`).
- **Model B Overlap Scope:** All 3 M4A protected holdout storms (`2023334N08088` MICHAUNG: `39` val rows; `2025275N22068` SHAKHTI: `45` train rows; `2025298N11089` MONTHA: `37` train rows) appeared in `dataset_b_imd_sequences.csv`. Accordingly, this holdout is strictly scoped as an **UNSEEN_SATELLITE_MODULE_A_HOLDOUT**, not an untouched end-to-end system holdout.
- **3-Fold Storm-Grouped Development Splits (`DEVELOPMENT_SPLITS.json`):** `19` legitimate development storms (`14` D0 `train+val` + `5` M4A `train+val`, `180` samples total), stratified by peak `usa_wind_kt`. D0 `test` (`LUBAN`, `KYARR`, `MOCHA`) and M4A `test` (`MICHAUNG`, `SHAKHTI`, `MONTHA`) are strictly excluded.

## 2. Gate 2–5 — Controlled Transfer Results (3-Fold Storm-Grouped OOF, 19 Dev Storms / 180 Samples)
- **Gate 2 Zero-Shot M3 Baselines:**
  - `Gate2_ZS_M3_EffNetB0_IR1`: storm-equal MAE `13.163 kt` (`13.447 kt` sample MAE).
- **Top Ranked Transfer Configurations (`MODEL_COMPARISON.json`, `SELECTED_CANDIDATES.json`):**
  1. **`ExpB_ResNet18_IR_WV_PartialFT_Bal`** (`layer4+fc`, storm-balanced severity-weighted Huber):
     - 3-fold OOF storm-equal MAE: **`10.611 kt`** (sample MAE `11.417 kt`, RMSE `15.487 kt`, bias `-5.275 kt`, `>=64 kt` MAE `20.270 kt`, `<34 kt` MAE `6.235 kt`).
     - 3-seed finalist SHA-256s (`models/vayumarg/candidates/m4b/`):
       - `seed42`: `2bc643f99b537339e8835a57e22995a4ca1f1c66aee6cf6e8ad0e7486dbe9bf5`
       - `seed123`: `06c7adacb3b8e42463332c2f25554492033b379efabe9a56895b265e47060c53`
       - `seed777`: `e0a848d1e0938aca784f6e34c8268c0103515d4ef7f3b8047990adfb6eaa4bd8`
  2. **`ExpC_ResNet18_IR_WV_BoundedFullFT`** (`all` layers bounded `lr=3e-5`, `smooth_l1`):
     - 3-fold OOF storm-equal MAE: **`10.954 kt`** (sample MAE `12.126 kt`, RMSE `16.592 kt`, bias `-7.935 kt`, `>=64 kt` MAE `24.619 kt`, `<34 kt` MAE `5.455 kt`).
     - 3-seed finalist SHA-256s:
       - `seed42`: `6c94364fac664d323771761d85eb057719117940c5945ba299de4d10b792d0ba`
       - `seed123`: `df5e9bfbd1154e383cccd2c57117eb2355e1649d7cc7968fe74c2f3eccc5f9b0`
       - `seed777`: `c6bd647a6009c4cb8dfc2a9b72814c1625ca54844e478671902a669fb05cb968`
- **3rd–9th Ranked:** `ExpB_ResNet18_IR_WV_PartialFT_L1` (`11.107 kt`), `ExpB_EffNetB0_IR1_PartialFT_Bal` (`11.248 kt`), `ExpB_EffNetB0_IR1_PartialFT_L1` (`11.294 kt`), `ExpB_ResNet18_IR1_PartialFT_L1` (`11.438 kt`), `ExpC_EffNetB0_IR1_BoundedFullFT` (`11.685 kt`), `ExpA_ResNet18_IR_WV_FrozenHead` (`12.220 kt`), `ExpA_EffNetB0_IR1_FrozenHead` (`12.735 kt`).

## 3. Gate 6 & Gate 7 — Protected Holdout Lock & Integration Smoke (`HOLDOUT_LOCK.json`, `INTEGRATION_SMOKE_TESTS.json`)
- **Holdout Locked:** `holdout_evaluated = false`; `MICHAUNG`, `SHAKHTI`, `MONTHA` (`21` crops) remain untouched pending independent review.
- **Integration Smoke:** Verified both selected candidates on development storm `DITWAH` (`cpu` + `cuda`) with all production checkpoint SHA-256 hashes unchanged.
