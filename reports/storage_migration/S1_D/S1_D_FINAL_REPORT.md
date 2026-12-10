# VAYUMARG 4.0 — Phase S1-D Final External Storage Migration Report

**Final Status:** `S1_D_EXTERNAL_MIGRATION_VERIFIED`  
**Base Commit:** `0bdccc4ea8fe92af721ef0c8e9cf16034076bf9f`  
**External Drive:** `D:\VAYUMARG_ARCHIVE\` (`Disk 1`, `WDC WD50 00LPLX-75ZNTT0`, USB, NTFS, `Volume{9ea64e8a-9fa7-4978-ab29-9c444513850c}`, `454,206,771,200` bytes free before copy, `NOT Dirty`)  
**C: Originals Deleted:** `0` (awaiting separate explicit destructive cleanup authorization)

---

## 1. Copy & SHA-256 Verification Summary (`COPY_LEDGER.json`)
- **A. HF Research (`D:\VAYUMARG_ARCHIVE\hf_research\`, `HF_EXTERNAL_VERIFICATION.json`):**
  - `2,563 / 2,563` files copied & SHA-256 verified (`21,369,358,031` bytes / `21.369 GB`, `0` failures).
  - Reconciled `2,504`-byte difference vs HF remote (`21,369,360,535` bytes): HF `.gitattributes` (`2,504` bytes).
  - Redundancy after `C:` cleanup: **Dual-verified** (Private HF `XrystalAbyss/Vayumarg-Research-Archive` @ `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` + `D:\`).
- **B. Restricted Raw MOSDAC (`D:\VAYUMARG_ARCHIVE\mosdac_raw\`, `MOSDAC_EXTERNAL_VERIFICATION.json`):**
  - `350 / 350` files copied & SHA-256 verified (`26,909,034,061` bytes / `26.909 GB`, `0` failures).
  - Never uploaded to Hugging Face or GitHub.
  - **Single-Copy Warning:** After `C:` cleanup, `D:\VAYUMARG_ARCHIVE\mosdac_raw\` will be the **ONLY verified copy** of raw MOSDAC granules.
- **Total Safely Copied & Verified:** **`2,913` files, `48,278,392,092` bytes (`48.278 GB`)** in `980.36 s` (`0` failures).

---

## 2. Direct `D:` Data Access & Compatibility (`EXTERNAL_DATA_RESOLVER_TESTS.json`)
- Extended [resolver.py](file:///c:/Users/astra/Desktop/Project/Vayumarg/src/vayumarg/data/resolver.py) with order `1. C: local -> 2. D:\VAYUMARG_ARCHIVE (auto-detected via ARCHIVE_IDENTITY.json or VAYUMARG_EXTERNAL_ARCHIVE_ROOT) -> 3. Private HF (HF-permitted only) -> 4. Offline error`.
- Verified direct `D:` reads without copying to `C:` across MOSDAC L1B, MOSDAC L1C, `TCIR-CPAC_IO_SH.h5`, `insat_l1c_crops_d0.h5`, candidate `.pt`, and `tcir_io_metadata.csv`.
- Verified rejection of invalid hashes, wrong `expected_product`, missing files, and graceful `D:` disconnection (blocking HF fallback for restricted MOSDAC).
- Fixed `src/vayumarg/ml/vision/inference.py` root-traversal check (`pyproject.toml` or `data` + `models`) so `src/vayumarg/data/` never shadows the repository root.

---

## 3. Application Regression (`POST_MIGRATION_APP_TESTS.json`)
- **Windows Launcher (`start_vayumarg.ps1`):** `7/7 [PASS]` (`OFFLINE CACHE` mode), clean shutdown via `stop_vayumarg.ps1`.
- **Live API Workflows:**
  - `Satellite Laboratory`: `BIPARJOY` `satellite_cnn` (`70.1 kt`), `BIPARJOY` `ExpC` (`422 INCOMPATIBLE_INPUT`), `ASANI` `ExpC` L1C (`37.9 kt`).
  - `Replay`: `BIPARJOY`, `REMAL`, `TAUKTAE` with `track_hybrid_residual` (`B3`) across `w0_persistence`, `imd_lgbm`, and `imd_compact_gru`.
- **Focused `pytest` (6 core suites):** `54 passed in 47.95s` (`0` failures).
- **Full-Suite Note:** DB-dependent tests in `tests/integration/test_database_*` and `tests/unit/test_f2_4_gate_c1r_metadata_closure.py` require Docker Desktop's `vayumarg-postgis` container on `127.0.0.1:5433` (Windows `postgresql-x64-16` listens on `5432`).

---

## 4. Expected Remaining `C:` Footprint & Cleanup Authorization (`FINAL_SPACE_RECOVERY_PLAN.md`)
- **Current `C:` Repo (excl. `.git`):** `56,724,651,758` bytes (`56.725 GB`)
- **Eligible for Deletion (`Manifest A + B`):** `48,278,392,092` bytes (`48.278 GB`, `2,913` files)
- **Expected Remaining `C:` Footprint:** `~8,446,259,666` bytes (`~8.446 GB`)
- **Separate Cleanup Manifests (Require Explicit User Authorization):**
  - `reports/storage_migration/S1_D/D_VERIFIED_HF_CLEANUP_MANIFEST.json` (`2,563` files, `21.369 GB`, dual-verified HF + `D:`)
  - `reports/storage_migration/S1_D/D_VERIFIED_MOSDAC_CLEANUP_MANIFEST.json` (`350` files, `26.909 GB`, single copy on `D:` only)
