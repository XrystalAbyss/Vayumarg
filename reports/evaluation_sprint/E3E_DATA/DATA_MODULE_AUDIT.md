# VAYUMARG 4.0 — E3E Gate 0 Data Module Scientific & Storage Audit

**Final Status:** `E3E_DATA_MODULE_SYNCHRONIZED`  
**Base Commit:** `aa03ec649710db5978f05461f8bdd49228c0cf35`  
**Date (UTC):** `2026-12-06`

---

## 1. Current-State Matrix (10 Existing Subviews & 6 Dataset Profiles)

| Subview | Data Source | Pre-Sync Values | Authoritative Post-Sync Values | Resolution / Gap Closed |
|---|---|---|---|---|
| **Overview** (`overview`) | `/api/datamodule/summary`, `/datasets`, `/models`, `/eda` | D0 cohort only (`204` raw / `196` qualified / `18` cyclones); no storage status badges | Separate D0 (`204`/`196`/`18`), M4A (`55` crops/`8` storms), and M5A/M5B (`69` usable / `5` test storms / `50` crops / `21` ≥64 kt) cohorts + live `EXTERNAL_ARCHIVED` / `LOCAL_CORE` badges | Added separate non-summed cohort panel & live `DataResolver` badges |
| **Dataset Library** (`library`) | `/api/datamodule/datasets/{id}` (6 profiles: `nasa_tropical_cyclone`, `tcir`, `ibtracs`, `insat3dr_l1c`, `imd_rsmc`, `module_b_windows`) | `storage_status` missing; implied local absence without `D:` or HF distinction | Live `LOCAL_CORE`, `EXTERNAL_ARCHIVED`, `HF_PRIVATE_ARCHIVED`, `UNAVAILABLE` with explicit raw MOSDAC external-only notice | Integrated lightweight `_probe_storage_status()` (zero multi-GB downloads) |
| **Models & Training** (`models`) | `/api/datamodule/models`, `/compare` | Missing `ExpC`, `ExpB`, `M3_A3`, `imd_lgbm`, `imd_compact_gru`; had `a0_a3 PROPOSED_NOT_TRAINED` | `PRODUCTION_BASELINE`, `EXPERIMENTAL_CANDIDATE`, `RESEARCH_BASELINE`; ExpC M5B MAE `16.1828 kt`, ≥64 kt MAE `23.2822 kt`, `ExpB` `18.1254 kt`, `M3_A3` `20.728 kt` on same 5-storm cohort | Synchronized all 9 active/frozen models & conventions (`JTWC_1min` vs `IMD_3min`) |
| **Sources** (`sources`) | `/api/datamodule/sources` | Authoritative source descriptions | Preserved; matches IBTrACS + MOSDAC + TCIR + NASA provenance | Current |
| **Explorer** (`explorer`) | `/api/datamodule/observations` | Static `verified_on_disk` from pre-cleanup `C:` | Live `storage_status` (`EXTERNAL_ARCHIVED` when `D:` connected, `UNAVAILABLE` when `D:` disconnected) | Updated dynamically via `DataResolver.external_root` |
| **Image Gallery** (`gallery`) | `/api/datamodule/options`, `/api/satellite/crops` | Uses lightweight 18 local demo crops + `/api/satellite/crop/{storm}/image` | Verified zero multi-GB downloads; renders local thumbnails | Current |
| **EDA** (`eda`) | `/api/datamodule/eda` | D0 corpus EDA distributions | Preserved with explicit cohort denominator (`D0 INSAT`) | Current |
| **Pipeline** (`pipeline`) | `/api/datamodule/pipeline` | Authoritative QC/preprocessing stages | Preserved | Current |
| **Splits & Readiness** (`splits`) | `/api/datamodule/splits`, `/summary` | D0 storm splits | Preserved alongside M4A (`27/7/21`) & M5B (`5` storms / `50` crops) cohort cards | Current |
| **Evaluator Q&A** (`qa`) | `/api/datamodule/qa` | Authoritative scientific Q&A | Preserved | Current |

---

## 2. Verification Summary
- **Frontend Build:** `npm run build` (`vite v8.3.5`) succeeded (`0` TypeScript errors).
- **Archive Availability Tests (`ARCHIVE_AVAILABILITY_TESTS.json`):** `D:` connected (`EXTERNAL_ARCHIVED` / `LOCAL_CORE`) vs `D:` disconnected (`HF_PRIVATE_ARCHIVED` for TCIR/NASA/Module B, `UNAVAILABLE` for raw MOSDAC `insat3dr_l1c`, `LOCAL_CORE` for IBTrACS/IMD).
- **Playwright Browser (`DATA_MODULE_BROWSER_ACCEPTANCE.json`):** `0` console errors, `0` warnings, `0` unintended multi-GB downloads; verified `ExpC` `16.1828 kt` / `23.2822 kt` and storage badges.
