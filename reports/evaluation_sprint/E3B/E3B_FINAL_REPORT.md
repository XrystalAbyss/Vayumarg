# VAYUMARG 4.0 — Phase E3B Final Report

**FINAL STATUS:** `E3B_READY_FOR_HUMAN_ACCEPTANCE`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base M5B Commit:** `da55360c435c056971320844ca5f40c351e00e2e`  

---

## 1. Scientific Evidence Preservation & Errata (Gate 1)

- Frozen M5A/M5B evaluation artifacts and prediction ledgers remain untouched.
- Created [M5B_SCIENTIFIC_ERRATA.md](../M5B/M5B_SCIENTIFIC_ERRATA.md) documenting:
  - Linear commit sequence: M5A (`588e1d5abd1193f70f346883bc1e455133762456`) → E3A (`2a6c72ebfa596267ef2af3bff2f39d997cc68f75`) → M5B (`da55360c435c056971320844ca5f40c351e00e2e`).
  - Storm-level bias nuance (`GAJA` had positive bias `+4.00 kt` for `ExpC`, `+10.04 kt` for `ExpB`), bootstrap empirical resampling vs posterior probability clarification, `n=5` exploratory scope, prediction range (`22.71–115.57 kt` ExpC ensemble; `22.53–124.56 kt` raw ExpC), `>=96 kt` count reconciliation (`2` in 50-crop test split vs `3` in 69-crop M5A corpus), and basin corrections (`MORA` = Bay of Bengal `BB`; `NISARGA` = Arabian Sea `AS`).

---

## 2. Experimental Model Integration & Output Contract (Gates 2–5, 8)

- Registered `ExpC_ResNet18_IR_WV_BoundedFullFT` in `src/vayumarg/ml/experimental_e2.py` with `status: EXPERIMENTAL_CANDIDATE`, `wind_convention: JTWC_1min`, `ensemble_method: arithmetic_mean_3_seeds` (`seed42`, `seed123`, `seed777` verified via SHA-256 before load), and frozen M4B/M5B preprocessing (`TIR1` `(clip(170,320)-245)/35`, `WV` `(clip(180,270)-235)/18`, `224x224` resize).
- Production default `satellite_cnn` remains unchanged.
- `POST /v1/analysis` enforces `IncompatibleSatelliteInputError` (`422 INCOMPATIBLE_INPUT`) and `UNKNOWN_MODEL_ID` (`422`), returning full provenance (`requested_model_id`, `executed_model_id`, `model_status`, `checkpoint_sha256s`, `ensemble_method`, `source_satellite`, `source_granule`, `scan_start_time_utc`, `scan_end_time_utc`, `wind_averaging_period`, `wind_convention`, `prediction_knots`, `confidence_interval_status`, `analysis_mode`, `availability_status`, `scientific_limitations`).
- Updated `/v1/health` version from stale `3.0.0-rc1` to `4.0.0` and added `satellite_crops_scope: DEMO_AND_REPLAY_SHOWCASE_INVENTORY`.
- Added opt-in `ExpC_ResNet18_IR_WV_BoundedFullFT` selector, concise M5B research metadata, and collapsible `Scientific Guide & Conventions` in `frontend/src/components/SatelliteScreen.tsx`.

---

## 3. Live API, Browser & Regression Acceptance (Gates 6–7, 9)

- **Windows Launcher:** `start_vayumarg.ps1 -NoBrowser -Detach -Port 8000 -ForceRestart` (`7/7` preflight `[PASS]`) and `scripts/stop_vayumarg.ps1` clean shutdown verified.
- **Live Experimental Inference (`POST /v1/analysis`, `ISSUANCE_AWARE_ANALYSIS`):**
  - `BIPARJOY` (`BIPARJOY_20230612_2058_MULTICHANNEL.h5`): `satellite_cnn` -> `70.1 kt` (`3978.69 ms`); `ExpC_ResNet18_IR_WV_BoundedFullFT` -> `44.5 kt` (`seed_42: 44.33`, `seed_123: 44.14`, `seed_777: 44.98`, `3204.35 ms`).
  - `REMAL` (`REMAL_20240526_1802_MULTICHANNEL.h5`): `satellite_cnn` -> `46.9 kt` (`1337.09 ms`); `ExpC_ResNet18_IR_WV_BoundedFullFT` -> `27.3 kt` (`seed_42: 27.46`, `seed_123: 26.28`, `seed_777: 28.16`, `2443.58 ms`).
  - Unknown model rejection: `422 UNKNOWN_MODEL_ID` (`25.39 ms`).
- **Live Replay & Module B (`BIPARJOY`, `REMAL`, `TAUKTAE`):** Verified `B3` (`hybrid_residual`), `w0_persistence`, `imd_lgbm`, and `imd_compact_gru`.
- **Browser Acceptance (Playwright):** Fixed `/api/v1/analysis` 404 in `frontend/src/api.ts`, rebuilt `frontend/dist`, restarted server, and verified `#satellite-laboratory` (`satellite_cnn` `80.3 kt` -> `ExpC` `41.1 kt`) and `#replay` with `0 errors, 0 warnings`.
- **Regression Suite & Checkpoints:** `pytest tests/unit/test_e3b_expc_integration.py tests/unit/test_e2_1_acceptance.py tests/unit/test_e2_2_integrity.py -v` -> **12 passed** in `126.71s`. All `42` production + `6` M4B + `1` M3 checkpoints verified unchanged.

---

## 4. Human Acceptance Instructions

1. Start the application: `powershell -File .\start_vayumarg.ps1`
2. Open `http://127.0.0.1:8000/#satellite-laboratory` -> confirm `satellite_cnn` is the default (`PRODUCTION_BASELINE`), then switch `Intensity Model Selection` to `ExpC_ResNet18_IR_WV_BoundedFullFT (Experimental Opt-In · IR+WV 3-Seed)` and verify `EXPERIMENTAL_CANDIDATE`, `JTWC_1min`, and the M5B disclosure notice.
3. Open `http://127.0.0.1:8000/#replay` -> test `BIPARJOY`, `REMAL`, and `TAUKTAE` with `B3` track and `w0_persistence` / `imd_lgbm` / `imd_compact_gru`.
4. Stop cleanly when finished: `powershell -File .\scripts\stop_vayumarg.ps1`
