# VAYUMARG 3.0 — P1.3H-G2.4A Acceptance Report
## Full Historical Storm Coverage, Remal/Fani Recovery & Scientific Data Completeness

**Date:** November 15, 2026  
**Auditor:** Senior Full-Stack Release Engineer & Scientific Verification Architect  
**Milestone:** Gate G2.4A Acceptance Verification  

---

### STATUS:
**ACCEPTED** — Full historical storm coverage, Remal/Fani recovery, canonical IBTrACS SID identity resolution, and 51-storm test cohort validation successfully verified. All 26/26 Gate G2.4A verification tests pass; 55/55 full regression tests pass; 10 real browser screenshots captured and archived.

---

### BRANCH / COMMIT:
- **Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`
- **Branch:** `feat/v3-p13h-unified-prototype`
- **Baseline Commit:** `a88df96`
- **Runtime Environment:** PostgreSQL 16 (Port 5433), FastAPI Uvicorn (Port 8000), Vite React 19 (Port 5174)

---

### TOTAL UNIQUE HISTORICAL STORMS:
- **Database Catalog:** 1,860 total cyclonic systems archived in PostgreSQL with 104,374 validated synoptic track fixes.
- **NIO Re-Analysis Corpus (1980–2024):** Exactly 473 unique North Indian Ocean cyclonic systems audited in `data/manifests/g24_historical_coverage_manifest.json`.
- **Temporal Span:** 1980-05-12 through 2024-11-28.
- **Basin Distribution:** 67.4% Bay of Bengal (BOB), 32.6% Arabian Sea (ARB).

---

### VERIFIED TEST COHORT:
- **Mathematical Origin:** Formed by partitioning the 473 historical NIO storms (1980–2024) using deterministic disjoint hashing (`seed=42`, split ratios: 70% train / 15% val / 15% test).
- **Test Set Partition:** Exactly 72 test storms.
- **Sequence Window Criterion:** Sliding 16-fix window requiring 8 consecutive historical fixes ($t \le t_0$) + 8 future ground-truth fixes ($t > t_0$) at 3-hour synoptic intervals (48-hour continuous synoptic history).
- **Active Test Cohort:** **Exactly 51 active test storms** meeting the 16-fix sequence criterion, generating **exactly 1,216 valid evaluation sequence windows**.
- **Cohort Accessibility:** 100% accessible via canonical IBTrACS SID and display name across backend API, 2D Trajectory Studio, 3D Earth, and Dataset Explorer.

---

### FANI COVERAGE:
- **Canonical SID:** `2019116N02090` (Corrected from legacy typo `2019117N09088`).
- **Synoptic Track:** 71 continuous track fixes from equatorial Bay of Bengal genesis ($2.7^\circ\text{N}, 88.7^\circ\text{E}$) to Extremely Severe Cyclonic Storm landfall near Puri, Odisha ($19.8^\circ\text{N}, 85.8^\circ\text{E}$) and decay.
- **Test Cohort Status:** **Active Test Cohort Member** with 56 valid 16-fix evaluation windows.
- **Satellite Coverage:** Authentic Level-1B 4-channel crop `FANI_20190502_2358_MULTICHANNEL.h5` ($201 \times 201$ px, 65,631 bytes).
- **Module A Intensity:** ResNet-18 PyTorch CNN predicts $55.7\text{ kt}$ (Severe Cyclonic Storm, 48–63 kt).
- **Module B Forecasts:** All four models (B0 Persistence, B1 Geodesic, B2 Track GRU, B3 Physics-Guided Hybrid) fully operational across track fixes.

---

### REMAL COVERAGE:
- **Canonical SID:** `2024145N14087`.
- **Synoptic Track:** 40 continuous track fixes spanning depression stage in central Bay of Bengal through Severe Cyclonic Storm landfall near Sagar Island / Khepupara.
- **Cohort Partition:** Train split member with 10 valid 16-fix evaluation windows.
- **Satellite Coverage:** Authentic Level-1B 4-channel crop `REMAL_20240526_1802_MULTICHANNEL.h5` ($201 \times 201$ px, 52,278 bytes).
- **Module A Intensity:** ResNet-18 PyTorch CNN predicts $46.9\text{ kt}$ (Severe Cyclonic Storm).
- **Module B Forecasts:** B0, B1, B2, B3 fully operational across all track fixes.

---

### STORM IDENTITY FIX:
- **Zero `UNKNOWN STORM` Occurrences:** Eradicated across all application views and endpoints.
- **Unified Canonical Naming Hierarchy:** Implemented in `cyclone_service.py` via `format_storm_display_name()`:
  1. *Named Storms:* `NAME (YYYY)` (e.g., `FANI (2019)`, `REMAL (2024)`).
  2. *Unnamed Storms:* `Unnamed Cyclone — YYYY — [verified SID]` (e.g., `Unnamed Cyclone — 2019 — 2019218N21088`).
  3. *Unresolved Fallback:* `Identity unresolved — [source SID]`.
- **UI De-Hardcoding:** Replaced lingering static strings (e.g., `BIPARJOY` and `JTWC 02A // IMD BOB/ARB 01-2023`) in 3D Cesium Earth and Trajectory Studio with reactive, dynamic state bindings.

---

### TRACK REPLAY COVERAGE:
- **Service Decoupling:** `replay_service.py` decoupled from static scenario definitions; dynamically fetches IBTrACS track fixes for **any** catalog or test cohort storm by name or canonical SID.
- **Zero-Satellite Fallback:** Complete historical track replay, synoptic timeline scrubbing, and multi-model trajectory forecasting operate reliably even when satellite crops are absent.

---

### SATELLITE FRAME INVENTORY:
- **Biparjoy (2023):** 4 distinct chronological timestamps (full multi-frame episode).
- **Amphan (2020):** 4 distinct chronological timestamps (full multi-frame episode).
- **Fani (2019):** 1 authentic timestamp (`FANI_20190502_2358_MULTICHANNEL.h5`).
- **Remal (2024):** 1 authentic timestamp (`REMAL_20240526_1802_MULTICHANNEL.h5`).
- **Dana (2024):** 1 authentic timestamp (`DANA_20241024_1745_MULTICHANNEL.h5`).
- **Scientific Truthfulness:** Single-frame CNN intensity inference operates on real L1B pixels. ConvLSTM temporal nowcasting honestly reports `INSUFFICIENT_FRAMES` (requires $\ge 3$ distinct acquisitions) with zero fabricated or duplicated synthetic frames.

---

### MODEL ELIGIBILITY COUNTS:
| Model Architecture | Eligibility Prerequisite | Eligible NIO Storms | Percentage | Fallback Behavior |
|:---|:---|:---:|:---:|:---|
| **B0: Stationary Persistence** | $\ge 1$ synoptic fix | 473 / 473 | 100.0% | Raises `TRACK_UNAVAILABLE` if 0 fixes |
| **B1: Geodesic Velocity** | $\ge 2$ consecutive fixes | 473 / 473 | 100.0% | Honest `INSUFFICIENT_HISTORY` error |
| **B2: Learned Track GRU** | $\ge 4$ history fixes ($\Delta t \le 6\text{h}$) | 468 / 473 | 98.9% | Honest `INSUFFICIENT_HISTORY` error |
| **B3: Physics-Guided Hybrid** | B1 + B2 eligible | 468 / 473 | 98.9% | Honest `INSUFFICIENT_HISTORY` error |

> [!NOTE]
> B1 silent masquerading has been eliminated: when B2 or B3 cannot run due to history constraints, the system explicitly returns error codes rather than silently spoofing B1 output.

---

### MISSING METEOROLOGICAL FIELDS:
- **Wind Conventions:** IMD 3-minute sustained wind vs. JTWC/USA 1-minute sustained wind explicitly reported with agency provenance.
- **Sea Surface Temperature (SST):** Honestly marked `NOT INSTRUMENTED` for pure satellite L1B granules without reanalysis coupling.
- **Central Pressure & Deficit:** Estimated from background pressure ($1010\text{ hPa}$) where synoptically recorded; missing values displayed with standard meteorological dashes (`-- kt`, `-- hPa`).

---

### ARCHIVE ACQUISITION REQUIREMENTS:
- Formulated in `reports/v3/MOSDAC_ARCHIVE_ACQUISITION_PLAN.md`.
- Requires 6 raw full-disk granules for Fani (INSAT-3D, May 2-3, 2019) and 6 granules for Remal (INSAT-3DR, May 26-27, 2024).
- Raw download cache: $14.2\text{ GB}$; final cropped repository footprint: $25.2\text{ MB}$.
- Authenticated via official ISRO MOSDAC credentials without unapproved web crawling.

---

### TESTS PASSED / FAILED / SKIPPED:
- **Gate G2.4A Coverage & Identity Suite (`test_p13h_g24a_coverage_and_identity.py`):** **26 / 26 PASSED** (0 failed, 0 skipped, 19.06s).
- **Full Repository Regression Suite (4 test modules):** **55 / 55 PASSED** (0 failed, 0 skipped, 52.12s).
  - `test_p13h_g22_trajectory_projection.py`: 17 / 17 PASSED.
  - `test_p13h_g23_c3dr_integrity.py`: 8 / 8 PASSED.
  - `test_g2_4_provenance_and_negative_fallback.py`: 4 / 4 PASSED.
  - `test_p13h_g24a_coverage_and_identity.py`: 26 / 26 PASSED.

---

### REAL SCREENSHOTS:
Archived in `reports/v3/screenshots/`:
1. `g24a_01_cyclone_explorer_all.png` — Cyclone Explorer showing 100+ systems, verified test cohort filter, and L1B crop badges.
2. `g24a_02_cyclone_explorer_fani.png` — Cyclone Explorer filtered to Fani 2019 showing `1 L1B CROP`, `TEST COHORT`, and canonical SID `2019116N02090`.
3. `g24a_03_trajectory_studio_fani.png` — Trajectory Studio displaying Fani 2019 full 71-fix track, multi-model trajectories, and T0 causal anchor.
4. `g24a_04_trajectory_studio_remal.png` — Trajectory Studio displaying Remal 2024 track, multi-model forecasts, and landfall intercept.
5. `g24a_05_trajectory_studio_dana.png` — Trajectory Studio displaying Dana 2024 track and multi-model projections.
6. `g24a_06_3d_earth_fani.png` — Cesium 3D Earth rendering Fani 2019 Bay of Bengal trajectory, SID `2019116N02090`, IMD 3-min wind convention, zero `UNKNOWN STORM` or lingering Biparjoy labels.
7. `g24a_07_3d_earth_remal.png` — Cesium 3D Earth rendering Remal 2024 trajectory, SID `2024145N14087`, causal separation shield.
8. `g24a_08_satellite_lab_fani.png` — Satellite Laboratory showing authentic INSAT-3D Fani crop, ResNet-18 intensity inference, and single-frame disclosure badge.
9. `g24a_09_satellite_lab_remal.png` — Satellite Laboratory showing authentic INSAT-3DR Remal crop, ResNet-18 intensity inference, and single-frame disclosure badge.
10. `g24a_10_satellite_lab_biparjoy_regression.png` — Satellite Laboratory confirming Biparjoy 4-channel multi-frame replay remains fully operational without regressions.

---

### REMAINING LIMITATIONS:
1. **Single Satellite Observations for Remal & Fani:** While single-frame CNN intensity inference is active and valid, multi-frame ConvLSTM nowcasting requires the 6-granule MOSDAC acquisition plan to be executed.
2. **Historical Pre-Satellite Era:** Cyclones prior to the geostationary meteorological imager era (pre-2014) are track-only and do not possess 4-channel L1B standard crops.

---

### NEXT THREE ACTIONS:
1. **Gate G2 Freeze Preparation:** Freeze PyTorch model checkpoints, SQLite/PostgreSQL schemas, and API contracts ahead of the November 24 release-candidate target.
2. **Production Bundle Verification:** Execute production frontend build (`npm run build`) in `frontend/` to confirm zero TypeScript/Vite compilation warnings.
3. **Internal Evaluation Rehearsal:** Run through the end-to-end multi-screen demonstration script (Landing Atlas $\to$ Cyclone Explorer $\to$ 3D Cesium Earth $\to$ Trajectory Studio $\to$ Satellite Lab) for the November 27 university evaluation.
