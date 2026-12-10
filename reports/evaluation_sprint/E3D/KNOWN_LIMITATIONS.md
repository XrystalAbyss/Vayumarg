# VAYUMARG 4.0 — Known Limitations & Evaluator Guide

## 1. What VAYUMARG Does
- **Module A (Satellite Intensity):** Instantaneous JTWC 1-minute sustained wind estimation from single-frame INSAT-3DR/3DS infrared crops (`satellite_cnn` production baseline on `TIR-1`, plus opt-in `ExpC_ResNet18_IR_WV_BoundedFullFT` 3-seed ensemble on genuine `L1C_SGP` `TIR1+WV`).
- **Module B (Track & Future Wind):** Decoupled `+6h`, `+12h`, `+24h` cyclone center track forecasting (`B1` Geodesic, `B2` Track GRU, `B3` Hybrid Residual) and IMD 3-minute future wind (`w0_persistence`, `imd_lgbm`, `imd_compact_gru`).
- **Wind Conventions:** Module A outputs **JTWC 1-minute** wind; Module B IMD models output **IMD 3-minute** wind. Never mix them or apply a universal `0.88` scalar conversion.

## 2. Launch, Prerequisites & Demo Assets
- **Launch:** `powershell -File .\start_vayumarg.ps1` (works from any directory, no admin rights).
- **Stop:** `powershell -File .\scripts\stop_vayumarg.ps1`
- **Prerequisites:** Python 3.12 `.venv`, built `frontend/dist`, and optional local PostgreSQL 16.4 / PostGIS 3.4.3 (falls back to explicit offline IBTrACS cache when PostgreSQL is unreachable).
- **Demo Assets (`18` crops):** `L1B_STD` archival demos (`BIPARJOY`, `AMPHAN`, `REMAL`, `FANI`, `DANA`) work with `satellite_cnn` (`RETROSPECTIVE_IMAGE_ANALYSIS`). `ExpC` requires genuine `L1C_SGP` Mercator imagery (`ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5`) and fails closed (`422 INCOMPATIBLE_INPUT`) on `L1B_STD`.

## 3. Scientific & Latency Limitations
- **High-Intensity Error:** `ExpC` M5B 5-storm test MAE is `16.18 kt` overall and `23.28 kt` at `>=64 kt` (opt-in only; not deployed by IMD or JTWC).
- **Causality:** `ISSUANCE_AWARE_ANALYSIS` requires `MEASURED_SOURCE` `scan_end_time_utc <= issue_time_utc`; operational ingestion availability remains `UNVERIFIED`.
- **Cold-Start Latency:** First cold `B3 + w0_persistence` replay takes ~`29.1s` (PyTorch/CUDA + Module B import/load); warm requests drop to `259.5 ms` p50 (`384.6 ms` p95).
