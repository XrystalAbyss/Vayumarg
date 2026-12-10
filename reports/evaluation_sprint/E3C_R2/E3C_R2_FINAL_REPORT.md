# VAYUMARG 4.0 — Phase E3C-R2 Final Report

**FINAL STATUS:** `E3C_R2_CAUSALITY_VERIFIED`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `9ab40cec46509f4bb9619557ef13a7c768d5bea8`  

---

## 1. Root Cause & Correction (Gates 0–3)

- **Root Cause:** `get_insat_scan_metadata()` in `src/vayumarg/ml/experimental_e2.py` previously synthesized `scan_end = scan_start + timedelta(minutes=27)` whenever `Acquisition_End_Time` was absent, giving `BIPARJOY_20230612_2058_MULTICHANNEL.h5` (which has no raw granule on disk) a fabricated `scan_end_time_utc`.
- **Correction:**
  - Removed the `+27 min` fallback completely.
  - Separated `nominal_filename_time_utc`, `scan_start_time_utc`, `scan_end_time_utc`, `product_creation_time_utc`, and `ingestion_time_utc` (`None`).
  - Added `metadata_provenance_status` (`MEASURED_SOURCE`, `INFERRED_NOMINAL`, `UNVERIFIED`).
  - `ISSUANCE_AWARE_ANALYSIS` in `POST /v1/analysis` now requires `metadata_provenance_status == "MEASURED_SOURCE"` and `scan_end_time_utc is not None`, returning HTTP `422 SCAN_END_UNVERIFIED` otherwise (without running model inference).
  - `RETROSPECTIVE_IMAGE_ANALYSIS` preserves archival `satellite_cnn` demos (`RETROSPECTIVE_ARCHIVAL_ANALYSIS`, `INFERRED_NOMINAL`, `scan_end_time_utc: None`).
  - Note: Legacy `test_e2_1_acceptance.py::test_biparjoy_2358_rejected_at_0000z_and_2058_selected` is superseded by this strict removal of the `+27 min` fallback on `2058`.

---

## 2. Performance Instrumentation & Slow Replay Investigation (Gates 5–6)

- **Root Cause of `4.19 MB` RSS Artifact:** `logs/runtime/vayumarg.pid` (`38652`) was the wrapper/parent PID rather than the actual uvicorn backend Python process listening on TCP port `8000` (`PID 2124`).
- **Actual Backend Process Accounting (`PID 2124`, `NVIDIA GeForce RTX 4050 Laptop GPU` 6141 MB):**
  - Before inference: `543.04 MB` RSS (`WorkingSet64`), `1139.51 MB` Private Bytes, `149.0 MB` GPU VRAM.
  - After inference: `991.71 MB` RSS, `2385.70 MB` Private Bytes, `499.0 MB` GPU VRAM.
  - `ExpC` on `ASANI` (`L1C_SGP`): cold load + infer `9600.96 ms` -> warm cached infer `328.08 ms`.
- **Slow Replay (`BIPARJOY`, `track_hybrid_residual`):**
  - Cold `w0_persistence`: `39,413.64 ms` (initializes PyTorch CUDA context, loads all Module B track/wind checkpoints, and queries PostgreSQL storm history).
  - Warm `w0_persistence`: `2,474.38 ms` (call 2), `1,892.30 ms` (call 3).
  - Warm `imd_lgbm`: `1,288.18 ms`; warm `imd_compact_gru`: `679.28 ms`.

---

## 3. Regression & Live Acceptance (Gates 4, 7)

- **Pytest:** `pytest tests/unit/test_e3c_r2_causality.py tests/unit/test_e3c_router_corrections.py tests/unit/test_e3b_expc_integration.py tests/unit/test_e2_2_integrity.py -v` -> **26 passed** in `98.11s`.
- **Live & Playwright:** Verified `#satellite-laboratory` and `#replay` with `0` console errors, `ASANI` `L1C_SGP` `ExpC` = `37.9 kt`, `BIPARJOY_2058` archival `satellite_cnn` = `70.1 kt`, `BIPARJOY_2058` issuance-aware `422 SCAN_END_UNVERIFIED`, `ASANI` future-frame `422 FUTURE_FRAME_REJECTED`, and clean shutdown (`scripts/stop_vayumarg.ps1`).
- **Checkpoints:** All `42` production, `6` M4B finalist, and `1` M3 baseline checkpoints unchanged; frozen M5A/M5B artifacts untouched.

---

## 4. Remaining Release Blockers

- None for `E3C-R2` causality closure. Production promotion of `ExpC` remains blocked pending M5B high-intensity (`>=64 kt` MAE `23.28 kt`) improvement and native `L1C_SGP` ingestion for demo storms.
