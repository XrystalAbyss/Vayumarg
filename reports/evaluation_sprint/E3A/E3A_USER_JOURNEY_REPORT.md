# E3A User Journey Report

**Date:** 2026-11-30  
**Base Commit:** `588e1d5abd1193f70f346883bc1e455133762456` (`research/v4-scientific-baselines`)  
**Database Backend:** `PostgreSQL 16.4 / PostGIS 3.4.3` (`database_connected: true`)  

## End-to-End Workflows Verified (A–G)

| Workflow | Description | Outcome | Evidence |
|---|---|---|---|
| **A. Launch & Health** | Launched via `start_vayumarg.ps1 -NoBrowser -Detach -Port 8000 -ForceRestart`. Verified `/v1/health` (`OPERATIONAL`, `module_a: READY`, `module_b: READY`, `available_satellite_crops: 17`) and clean shutdown via `scripts/stop_vayumarg.ps1` (PID 15420 terminated). | PASS | `LIVE_API_ACCEPTANCE.json` |
| **B. Historical Cyclone Selection** | `GET /api/replay/scenarios` returned 6 scenarios (`BIPARJOY`, `AMPHAN`, `REMAL`, `FANI`, `DANA`, `TAUKTAE`). `GET /api/replay/timeline` returned 113 fixes for `BIPARJOY`, 40 for `REMAL`, and 49 for `TAUKTAE` (all HTTP 200). | PASS | `HISTORICAL_CASE_STUDIES.json` |
| **C. Module A Intensity Estimation** | `POST /v1/analysis` with `a3_resnet18_ir1_wv` (`ISSUANCE_AWARE_ANALYSIS`) returned `availability_status: RETROSPECTIVE_HINDCAST`, `native_averaging_period: 1-min`, and scan metadata (`BIPARJOY_20230612_2058_MULTICHANNEL.h5` scan end `2023-06-12T21:25:00+00:00` -> `49.2 kt`; `REMAL_20240526_1802_MULTICHANNEL.h5` scan end `2024-05-26T18:07:16+00:00` -> `34.5 kt`). | PASS | `HISTORICAL_CASE_STUDIES.json` |
| **D. Module B Track Forecasting** | `POST /api/replay/step` and `POST /v1/forecast` with `model_id: track_hybrid_residual` (`B3`) executed `hybrid_residual` with verified checkpoint SHA-256 `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` across all 3 storms. | PASS | `MODEL_ATTRIBUTION_CHECKS.json`, `HISTORICAL_CASE_STUDIES.json` |
| **E. Future-Wind Models** | Verified `w0_persistence`, `imd_lgbm` (SHA `5832b40dc6011dae0d3015fa9e52b8eff6899b814c3fb32d172e0e338dc7635e`), and `imd_compact_gru` (SHA `34f1b504c6441ead018fed3eaceed4a9d8d60fc58fee97632b4a123ffeb62a96`) across `BIPARJOY` (`[85.0,85.0,85.0]`, `[83.5,78.5,77.4]`, `[82.8,79.0,67.3]`), `REMAL` (`[60.0,60.0,60.0]`, `[53.7,45.3,38.5]`, `[59.0,57.3,55.9]`), and `TAUKTAE` (`[100.0,100.0,100.0]`, `[94.6,81.5,47.5]`, `[100.1,97.6,88.6]`). | PASS | `HISTORICAL_CASE_STUDIES.json` |
| **F. Retrospective vs Issuance-Time** | UI and API explicitly label `Temporal Leakage Shield: CAUSAL (T ≤ T₀)`, `Show Retrospective Verification` toggle, `OBSERVED / IBTrACS Ground Truth`, `MODEL_PREDICTION`, and `EXPERIMENTAL_CROSS_DOMAIN_ESTIMATE` / `RETROSPECTIVE_HINDCAST`. | PASS | `BROWSER_ACCEPTANCE.md` |
| **G. Uncertainty Framing** | Module B card explicitly states `Deterministic multi-model comparison (not a calibrated probabilistic ensemble)`. | PASS | `BROWSER_ACCEPTANCE.md` |
