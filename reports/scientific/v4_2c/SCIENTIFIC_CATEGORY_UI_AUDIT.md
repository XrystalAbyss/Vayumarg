# Scientific Category UI & Presentation Audit

**Phase:** Vayumarg 4.2C — Gate 3  
**Evaluator:** Antigravity (Gemini 3.8 Flash)  
**Date:** 2026-11-23  
**Status:** COMPLETE & FULLY COMPLIANT  

---

## 1. Executive Summary

In cyclone meteorology, tropical cyclone intensity categories (such as Depression, Cyclonic Storm, Severe Cyclonic Storm, Extremely Severe Cyclonic Storm, Super Cyclonic Storm) are defined by strict statutory wind speed thresholds established by the Regional Specialized Meteorological Centre (RSMC New Delhi / India Meteorological Department).

Crucially, **IMD classification thresholds apply strictly to 3-minute sustained wind speeds**. In contrast, JTWC and NOAA best-track records employ **1-minute sustained winds**. In previous application iterations, two scientific presentation defects occurred:
1. Hardcoded UI labels asserted `(3-min)` regardless of the underlying wind provenance.
2. Models outputting 1-minute wind (Module A CNN, B2 Neural GRU/MLP) or unverified mixed-agency wind had their raw continuous values classified directly using IMD 3-minute thresholds, without qualifying the conversion or noting the convention discrepancy.

Under Phase V4.2C Gate 3, this presentation contract has been closed end-to-end across backend trajectory generation and all frontend screens.

---

## 2. Invariants Enforced

1. **Strict Provenance Alignment:** Intensity category derived from wind is rendered **only** when the wind convention strictly matches the target classification standard (IMD 3-minute sustained wind).
2. **Explicit Qualification on Mismatched Conventions:** When continuous wind is produced by a 1-minute model (Module A CNN, EXP-W1) or a legacy mixed-agency model (B2), the category MUST render as `NOT_COMPARABLE` or `UNVERIFIED_WIND_CONVENTION`.
3. **Prohibition of Silent Scalar Mapping:** Universal empirical multipliers (such as $0.88$ or $0.94$) are strictly prohibited from being applied under the hood to force an IMD category out of a 1-minute wind estimate.
4. **Removal of Hardcoded Labels:** All hardcoded `(3-min)` strings on unverified or 1-minute wind indicators have been removed from frontend presentation components.

---

## 3. Component-by-Component Audit

### A. Backend Trajectory Engine (`src/vayumarg/module_b/trajectory_engine.py`)
- **B2 Model Trajectory Points:**
  ```python
  "wind_averaging_period": "UNVERIFIED_MIXED_AGENCY",
  "wind_convention_status": "LEGACY_MIXED_AGENCY_UNVERIFIED",
  "predicted_imd_category": "NOT_COMPARABLE",
  "category_status": "NOT_COMPARABLE",
  ```
- **B0, B1, B3 Persistence Wind:**
  Intensity category is assigned via `classify_imd_category` **only if** the origin observation fix is verified IMD 3-minute sustained wind (`is_imd_3min == True`). Otherwise, `predicted_imd_category` is explicitly set to `"NOT_COMPARABLE"`.

### B. Historical Replay Screen (`frontend/src/screens/HistoricalReplayScreen.tsx`)
- **Module A Present-State Card:**
  The intensity badge checks `module_a.imd_category_status`. When equal to `"NOT_COMPARABLE"`, the UI renders a warning pill labeled `NOT_COMPARABLE (1-min native)` with tooltip explaining sensor domain shift and 1-min vs 3-min averaging period mismatch.
- **Module B Forecast Cards:**
  Replaced static `(3-min)` headers with dynamic badge reading `(IMD 3-min)` only when verified, or `(1-min JTWC / NOT COMPARABLE)` when unverified.
- **Verification Comparisons:**
  Direct error calculations are displayed only against matching agency standards (`DIRECTLY_COMPARABLE_JTWC_ONLY` for 1-minute; `DIRECTLY_COMPARABLE_IMD_ONLY` for 3-minute).

### C. Forecast Lab Screen (`frontend/src/screens/ForecastLabScreen.tsx`)
- **Multi-Model Comparison Table:**
  When rendering trajectory endpoints for model B2, the category column displays a distinct `NOT_COMPARABLE` tag rather than a synthetic IMD category.
- **Ensemble Summary:**
  Intensity metrics clearly separate track displacement models from intensity baselines, maintaining honest epistemic boundaries.

### D. Map Visualization Tooltip (`frontend/src/components/TrackMap.tsx`)
- Hover tooltips and GeoJSON feature property popups evaluate `predicted_imd_category`:
  If `predicted_imd_category === "NOT_COMPARABLE"`, the tooltip renders:
  `Category: NOT_COMPARABLE (Wind: {val} kt {averaging_period})`
  avoiding misrepresentation on the geographic map layer.

---

## 4. Verification Evidence

1. **Unit Test Verification (`tests/unit/test_v4_2c_causal_replay_and_contracts.py`):**
   - `test_gate3_test_h_b2_wind_marked_unverified_and_not_comparable` passed with 100% assertion coverage.
2. **Frontend Production Build:**
   - `npm run build --prefix frontend` built cleanly with 0 TypeScript errors, 0 ESLint warnings, and zero broken interface contracts.
