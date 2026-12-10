# VAYUMARG 4.0 — E3D-R Automated Release Gate Decision

**Verdict:** `E3D_R_AUTOMATED_RELEASE_GATE_PASSED`  
**Human Acceptance:** `DEFERRED` (no human acceptance claimed)  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `7cad158aab9b263dee3720b4cf3bece9f1b807e3`  
**Date (UTC):** `2026-11-30`  

---

## 1. Full Regression Suite Closure (`FULL_SUITE_FINAL.json`)

All `19` legacy failures from E3D (`720/739`) were reconciled to the E3C-R2 / E3C scientific, causality, and opt-in contracts without blanket skipping, `xfail`, or weakening any causality or provenance guard (see [TEST_FAILURE_RECONCILIATION.md](TEST_FAILURE_RECONCILIATION.md)).

- **Command:** `.venv\Scripts\pytest.exe tests/ -q`
- **Collected:** `739`
- **Passed:** `739`
- **Failed:** `0`
- **Skipped / XFailed:** `0`
- **Duration:** `1383.08 s` (`0:23:03`)

---

## 2. Wind Runner Cache Integrity (`WIND_CACHE_INTEGRITY.json`)

Verified `_EXP_WIND_RUNNER` singleton caching via `scripts/e3d_r/verify_wind_cache_integrity.py`:

- **Stateless across storm switching:** `BIPARJOY -> REMAL -> TAUKTAE -> BIPARJOY` identical (`true`).
- **Stateless across model switching:** `w0_persistence -> imd_lgbm -> imd_compact_gru -> w0_persistence` identical (`true`).
- **Concurrency safety:** Parallel `ThreadPoolExecutor` execution (`BIPARJOY` + `imd_lgbm` vs `TAUKTAE` + `imd_compact_gru`) returned clean, uncontaminated outputs and SHA-256 attributions (`5832b40dc6011dae0d3015fa9e52b8eff6899b814c3fb32d172e0e338dc7635e` for `imd_lgbm`; `34f1b504c6441ead018fed3eaceed4a9d8d60fc58fee97632b4a123ffeb62a96` for `imd_compact_gru`).

---

## 3. Live Server, Performance & Memory (`PERFORMANCE_FINAL.json`)

- **Windows Launcher:** `start_vayumarg.ps1 -NoBrowser -Detach -Port 8000 -ForceRestart` (`7/7` `[PASS]`).
- **Clean Shutdown:** `scripts\stop_vayumarg.ps1` stopped Vayumarg cleanly; port `8000` verified free.
- **Warm B3 + `w0_persistence` (10 requests):** `p50 = 164.39 ms`, `p95 = 471.69 ms` (E3D cold start after optimization: `29,112.07 ms`).
- **Warm `imd_lgbm`:** `120.06 ms`
- **Warm `imd_compact_gru`:** `122.20 ms`
- **ExpC (`ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5`):** `37.9 kt` (`99.20 ms` / `162.48 ms`).
- **Backend Memory (PID `35540`):**
  - Working Set RSS: `1162.96 MB` -> `1164.73 MB`
  - Private Bytes: `2530.82 MB` -> `2536.44 MB`
  - GPU (`NVIDIA GeForce RTX 4050 Laptop GPU`): `619.0 MB` / `6141.0 MB` VRAM

---

## 4. Automated Live Workflow & Playwright UI Acceptance (`LIVE_WORKFLOW_ACCEPTANCE.json`)

- **`#satellite-laboratory`:**
  - Default `satellite_cnn` on `BIPARJOY_20230612_2358_MULTICHANNEL.h5`: `80.3 kt (JTWC_1min)`, `PRODUCTION_BASELINE`.
  - Experimental `ExpC_ResNet18_IR_WV_BoundedFullFT` on `BIPARJOY` `L1B_STD`: cleanly rejected with `422 INCOMPATIBLE_INPUT` (0 uncaught page errors).
  - Experimental `ExpC_ResNet18_IR_WV_BoundedFullFT` on `ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5`: `37.9 kt (JTWC_1min)`, `EXPERIMENTAL_CANDIDATE`, `L1C_SGP · arithmetic_mean_3_seeds`.
- **`#replay`:**
  - `CAUSAL (T ≤ T₀)` leakage shield, `B3` Hybrid Residual track, `w0_persistence` / `imd_lgbm` / `imd_compact_gru` wind model switching, and `BIPARJOY` / `REMAL` / `TAUKTAE` / `ASANI` verified with `0` uncaught page errors and `0` unexpected console errors.

---

## 5. Checkpoint & Evidence Integrity (`CHECKPOINT_INTEGRITY.json`)

- **42** production checkpoints verified unchanged against `MODEL_REGISTRY.json`.
- **6** M4B finalist checkpoints verified unchanged against `SELECTED_CANDIDATES.json`.
- **1** M3 baseline checkpoint verified unchanged against `MODEL_ANCESTRY.json`.
- **Frozen M5A/M5B evidence & E3C-R2 provenance protections:** intact and unchanged.
