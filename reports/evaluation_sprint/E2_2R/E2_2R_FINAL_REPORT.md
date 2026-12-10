# VAYUMARG 4.0 — Phase E2.2R Runtime Corrections Final Report

**Generated (UTC):** 2026-11-29  
**Final Status:** `E2_2R_RUNTIME_ACCEPTED_FOR_REVIEW`

## Summary of Corrections

1. **P0-A — Replay Timeline (`TIMELINE_ENDPOINT_TEST.json`):**
   - Removed misplaced `model_id` / `wind_model_id` validation from `ReplayService.get_timeline` while preserving validation in `ReplayService.get_replay_step`.
   - Verified `GET /api/replay/scenarios` (`200`, 6 scenarios) and `GET /api/replay/timeline` for `BIPARJOY` (`200`, 113 steps) and `REMAL` (`200`, 40 steps).

2. **P0-B — Real Wind Model Selection (`WIND_MODEL_EXECUTION_PROOF.json`):**
   - `ReplayService.get_replay_step` now populates primary `wind_forecast` (and updates `forecast_points` + `model_composition`) from the selected model:
     - `w0_persistence` (and legacy `b0_persistence` mapped at boundary): `[85.0, 85.0, 85.0]` kt.
     - `imd_lgbm`: `[87.3, 86.1, 82.8]` kt (exact match to `ExperimentalWindRunner.predict("imd_lgbm")`, SHA-256 `5832b40dc6011dae0d3015fa9e52b8eff6899b814c3fb32d172e0e338dc7635e`).
     - `imd_compact_gru`: `[89.0, 85.9, 76.2]` kt (exact match to `ExperimentalWindRunner.predict("imd_compact_gru")`, SHA-256 `34f1b504c6441ead018fed3eaceed4a9d8d60fc58fee97632b4a123ffeb62a96`).
   - Failed/incompatible experimental selections (`agency="JTWC"`) return `wind_status="INCOMPATIBLE_AGENCY_CONVENTION"`, `executed_wind_model_id=null`, `wind_forecast=[]`, and separate `fallback_wind_forecast`.

3. **P0-C — Offline Demo Cache Provenance (`OFFLINE_IMD_PROVENANCE_TEST.json`):**
   - Enriched `data/demo_cache/storms/*_track.json` via `scripts/e2_2r/enrich_offline_demo_cache.py` against `data/raw/ibtracs_ni_v04r01.csv` (`sha256: 6e0dd2dde1f22c4bf03995beb21944bf5976536c747b23ba85c6d300aeab69ff`).
   - `BIPARJOY` verified with 105 `NEWDELHI_WIND` (`IMD`, `3-min`) and 8 `USA_WIND` (`JTWC`, `1-min`); unmatched storms (`FANI`, `FENGAL`, `TAUKTAE`, `YAAS`) marked `UNVERIFIED` and blocked from IMD-native inference.

4. **P1-A — Standalone Satellite Contract & Safe `torch.load` (`SATELLITE_ANALYSIS_CONTRACT.json`):**
   - `POST /v1/analysis` distinguishes `RETROSPECTIVE_IMAGE_ANALYSIS` (returns archival metadata, no `now()` substitution) and `ISSUANCE_AWARE_ANALYSIS` (rejects `BIPARJOY_20230612_2358_MULTICHANNEL.h5` at `2023-06-13T00:00:00Z` with HTTP `422` `FUTURE_FRAME_REJECTED`; accepts `2058` as `RETROSPECTIVE_HINDCAST` with `ingestion_availability="UNVERIFIED"`).
   - Hardened `SatelliteInferenceEngine.load_cnn` and `load_convlstm` with `weights_only=True` fallback helper.

5. **P1-B — Scientific Claim Cleanup:**
   - Removed `HARPER_2010_MARINE_SPECTRUM_BOUNDED` from `ModuleAInferenceService` (`NON_EQUIVALENT_AVERAGING_PERIOD`).
   - Removed hardcoded `85.0`/`98.0`/`60.0` reference wind fixtures from `/v1/analysis`.
   - Labeled heuristic track radii as `Illustrative Radius (Unvalidated)` / `[ILLUSTRATIVE_UNVALIDATED]` in `ForecastLabScreen.tsx` and `TrackMap.tsx`.

6. **P1-C — Regression, Frontend & Launcher (`REGRESSION_RESULTS.json`, `FRONTEND_WORKFLOW_ACCEPTANCE.md`):**
   - `85 passed, 0 failed` (`72.91s`) across 14 test files.
   - `frontend` Vite build passed (`8.74s`); `start_vayumarg.ps1` started (`HEALTH:OPERATIONAL`) and stopped cleanly (`STOPPED_PID:15896`).
   - Cold replay latency measured at `3428.13 ms` (first-request model/HDF5 load).
