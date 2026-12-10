# VAYUMARG 4.0 — Phase E3D Final Report

**FINAL STATUS:** `E3D_AUTOMATED_RELEASE_CANDIDATE_READY`  
**HUMAN ACCEPTANCE:** `DEFERRED`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `7122a34557bcc25a581797a35ca74186d65262f0`  

---

## 1. Full Test Suite & Reconciliation (Gates 0–1)

- Reconciled `tests/unit/test_e2_1_acceptance.py::test_biparjoy_2358_rejected_at_0000z_and_unverified_2058_not_promoted` to the E3C-R2 provenance contract.
- **Full Pytest Suite (`pytest tests/ -q`):** `739` collected, **`720` passed**, `19` failed (`0` skipped, `0` xfailed) in `557.07s`.
  - Fixed `seconds_ahead_of_t0` in `src/vayumarg/services/replay_service.py` (`1` failure).
  - Remaining `18` failures are legacy tests superseded by E3C-R2 `SCAN_END_UNVERIFIED` (`11`), E3C opt-in `include_verification` (`5`), M4A/M5A raw downloads (`1`), and built `frontend/dist` (`1`). See [LEGACY_TEST_RECONCILIATION.md](LEGACY_TEST_RECONCILIATION.md).
- **Targeted Release Suite:** `26 passed` in `98.11s`.

---

## 2. Cold-Start & Warm Performance (Gates 2–3)

- **Bottleneck Root Cause:** Cold-start `B3 + w0_persistence` (`39.4s` in E3C-R2) is dominated by `torch` import (`15.1s`), `replay_service` module imports (`14.9s`), DB storm load (`5.2s`), CUDA context init (`1.0s`), and per-request `ExperimentalWindRunner` instantiation.
- **Selective Optimization:** Cached `_EXP_WIND_RUNNER` as a thread-safe singleton in `src/vayumarg/services/replay_service.py`.
- **Before vs After (`PID 12396`):**
  - Cold `B3 + w0_persistence`: `39,413.64 ms` -> **`29,112.07 ms`** (-10.3s)
  - Warm `B3 + w0_persistence`: `2,474.38 ms` / `1,892.30 ms` -> **`259.51 ms` p50, `384.59 ms` p95** (7–9× faster)
  - Warm `imd_lgbm`: **`348.68 ms`**; warm `imd_compact_gru`: **`189.08 ms`**
  - `ExpC` (`ASANI` `L1C_SGP`): cold **`3,023.92 ms`** -> warm **`136.59 ms`**
  - Backend RAM (`PID 12396`): `538.78 MB` -> `1161.18 MB` RSS (`1139.55 MB` -> `2443.12 MB` Private); GPU VRAM: `127.0 MB` -> `465.0 MB` / `6141.0 MB`.

---

## 3. Windows Launcher, Live Journeys & Integrity (Gates 4–7)

- **Windows 11 / PS 5.1 Launcher:** Verified external-directory launch (`48.03s`, `7/7` `[PASS]`), port-conflict / no-duplicate detection, and clean `scripts/stop_vayumarg.ps1` shutdown.
- **Playwright & Live API:** Verified `#satellite-laboratory` (`satellite_cnn` on `BIPARJOY`, `ExpC` fail-closed `L1B_STD`, `ExpC` `37.9 kt` on `ASANI` `L1C_SGP`) and `#replay` (`BIPARJOY`, `REMAL`, `TAUKTAE`, `B3`, `W0`, `LightGBM`, `CompactGRU`) with `0` console errors.
- **Checkpoints & Evidence:** All `42` production, `6` M4B finalist, and `1` M3 baseline checkpoints verified unchanged; frozen M5A/M5B evidence untouched.
