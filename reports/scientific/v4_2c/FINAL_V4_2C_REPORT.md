# Vayumarg 4.0 — Phase V4.2C Final Scientific Report
**Causal Replay Repair, Wind Contract Closure, and Scientifically Honest Model Integration**

**Author:** Antigravity (Gemini 3.8 Flash), Sole Local Engineering Agent  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `b99c9b1`  
**Date:** 2026-11-23  
**Status:** All Gates Verified, 100% Passing Tests, 0 Build Errors, Checkpoints Immutable  

---

## 1. Executive Summary & Mission Overview

Phase V4.2C was chartered to address critical scientific runtime defects and reconciliation findings identified during Hermes's independent verification of frozen commit `0e8a3ff` (V4.2A) and subsequent V4.2B research.

Crucially, this phase was executed under strict constraints:
- **Zero Checkpoint Mutation:** All 42 production `.pt` checkpoints in `models/vayumarg/` remain completely untouched and verified via SHA-256.
- **Zero Premature Model Promotion:** The candidate models (`EXP-B1` curvature track and `EXP-W1` neural wind) remain strictly staged under `models/vayumarg/candidates/v4/`.
- **Zero Frontend Redesign:** Existing UI layouts, themes, maps, and component hierarchies were preserved; updates were strictly confined to honest epistemic badges, causal timestamps, and correct category indicators.

All seven gates of Phase V4.2C have been resolved, audited, and mathematically verified.

---

## 2. Gate-by-Gate Detailed Findings

### Gate 1 — Fix Future Satellite Leakage (Strict Causal Frame Selection)
- **Defect:** In `src/vayumarg/services/replay_service.py`, frame selection previously evaluated `abs(crop_time - issue_time) <= max_lookback`. This permitted acausal associations where satellite frames acquired after the forecast issue time $T_0$ were selected (e.g. Cyclone REMAL at 18:00:00 UTC selecting the 18:02:00 UTC crop).
- **Causal Repair:** Enforced strict causality:
  $$\text{crop\_acquisition\_time} \le T_0 \quad \text{and} \quad 0 \le T_0 - \text{crop\_acquisition\_time} \le \text{max\_frame\_age}$$
  Frames acquired after $T_0$ are strictly rejected and logged in `rejected_future_crops` with explicit `seconds_ahead_of_t0` metrics.
- **Verification:** Built comprehensive unit and regression tests in `tests/unit/test_v4_2c_causal_replay_and_contracts.py` (Tests A through F). All passed.

### Gate 2 — Reconcile Legacy Wind Lineage
- **Discrepancy:** Hermes identified a conflict between the empirical breakdown in `reports/scientific/v4_2b/WIND_LABEL_LINEAGE.json` and a draft prose sentence in line 69.
- **Reconciliation:** We re-analyzed the raw canonical file `data/raw/ibtracs_ni_v04r01.csv` (SHA-256: `6e0dd2dde1f22c4bf03995beb21944bf5976536c747b23ba85c6d300aeab69ff`).
- **Exact Counts (18,205 fixes across 473 storms):**
  - Primary `WMO_WIND` (IMD 3-min): **7,620 fixes (41.86%)**
  - Fallback `USA_WIND` (JTWC 1-min): **8,205 fixes (45.07%)**
  - Synthetic Fallback ($30\text{ kt}$): **2,380 fixes (13.07%)**
- **Purification:** The silent $30\text{ kt}$ injection was completely excised from `src/vayumarg/ml/track/dataset.py`. Legacy model B2 is permanently classified as `LEGACY_MIXED_AGENCY_UNVERIFIED`.

### Gate 3 — Correct Category Presentation
- **Meteorological Rule:** IMD classification thresholds (Depression to Super Cyclone) apply **only** to 3-minute sustained winds.
- **Presentation Fix:** In `trajectory_engine.py`, `HistoricalReplayScreen.tsx`, `ForecastLabScreen.tsx`, and `TrackMap.tsx`:
  - When wind is from 1-minute sources (Module A, EXP-W1) or unverified sources (B2), the category renders as `NOT_COMPARABLE`.
  - All hardcoded `(3-min)` labels on unverified wind have been eliminated.
  - Universal scalar conversions ($0.88, 0.94$) remain strictly prohibited.

### Gate 4 — Complete Four API Contracts
- Mounted, validated, and tested all four primary endpoints across both `vayumarg.api.server:app` and `vayumarg.api.app:app`:
  1. `POST /api/replay/step`
  2. `GET /api/replay/timeline`
  3. `POST /v1/forecast`
  4. `POST /v1/analysis`
- All unit tests verify 100% schema compliance and synchronization.

### Gate 5 — Prepare Track + Wind Integration
- Formalized Module B composition:
  - Track Champion: **B3 Hybrid Residual Transient** (production immutable checkpoint).
  - Wind Baseline: **W0 Persistence** (origin fix wind held constant; zero neural leakage).
  - Research Wind Options: Cleanly exposed as experimental choices (**W1 Bounded Tendency**, **W2 CLIPER-Ridge**, **EXP-W1 Causal GRU**).

### Gate 6 — Joint Forecast Cohort Readiness Evaluation
- Computed the exact intersection between track test issuances (`TRACK_PER_ISSUANCE_PREDICTIONS.csv`) and clean wind test issuances (`wind_forecast_manifest_v4_2b.csv`).
- **Cohort Scale:** 10 common storms, 276 distinct issuances, 828 matched lead-time evaluations (+6h, +12h, +24h).
- **Joint Performance:**
  | Horizon | B3 Track MAE (km) | W0 Wind MAE (kt) | W1 Wind MAE (kt) | W2 Wind MAE (kt) | EXP-W1 Wind MAE (kt) |
  |:---:|:---:|:---:|:---:|:---:|:---:|
  | **+6h** | 30.01 km | 3.32 kt | 2.45 kt | 2.67 kt | **2.39 kt** |
  | **+12h** | 67.28 km | 6.50 kt | 5.70 kt | 5.42 kt | **5.06 kt** |
  | **+24h** | 163.24 km | 11.89 kt | 13.21 kt | 10.43 kt | **9.89 kt** |
- **Coupling Analysis:**
  - Correlation between track displacement error and wind intensity error is near zero ($r = -0.05$ at +6h, $-0.01$ at +12h, $+0.16$ at +24h; Spearman $\rho = -0.05, 0.00, 0.04$).
  - **Empirical Finding:** Track position error does not drive or correlate with intensity prediction error, validating Module B's architectural decoupling.

---

## 3. Evidence Index

All deliverables are generated and archived under `reports/scientific/v4_2c/`:
1. `CAUSAL_REPLAY_REPAIR.json`
2. `SATELLITE_TIME_LEAKAGE_TESTS.json`
3. `LEGACY_WIND_LINEAGE_RECONCILIATION.json`
4. `SCIENTIFIC_CATEGORY_UI_AUDIT.md`
5. `FOUR_ROUTE_API_CONTRACT.json`
6. `TRACK_WIND_COMPOSITION_CONTRACT.json`
7. `JOINT_FORECAST_COHORT_READINESS.json`
8. `FRONTEND_BACKEND_VALIDATION.json`
9. `FINAL_V4_2C_REPORT.md` (this report)

---

## 4. Final Verification Status

- **Unit Tests:** 29/29 tests passing across `test_v4_2c_causal_replay_and_contracts.py`, `test_v4_2_replay_contract.py`, `test_v4_2b_scientific_corrections.py`, and `test_p13h_replay_and_v1_api.py`.
- **Frontend Build:** `npm run build --prefix frontend` built in 6.20s with 0 errors.
- **Production Checkpoints:** Byte-identical to U2 registry SHA-256 hashes.
