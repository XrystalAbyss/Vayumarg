# VAYUMARG 3.0 — P1.3H-G2.2R ACCEPTANCE REPORT
## Independent Visual Acceptance, Trajectory Verification & Forecast Studio Hardening

**Milestone:** Gate G2.2R Acceptance  
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`  
**Branch:** `feat/v3-p13h-unified-prototype`  
**Acceptance Commit:** `987444c` (following G2.2 baseline `16d7f07`)  
**Evaluation Date:** November 15, 2026  
**Final Status:** **PASS (ACCEPTED)**

---

## 1. Executive Summary

Gate G2.2R successfully hardened the Cyclone Trajectory Projection Studio, resolved all visual desynchronization and CSS stacking defects, eliminated unscientific category fallbacks, implemented dual map view strategies, and verified the mathematical and causal integrity of the multi-model forecasting engine.

All 39 unit and integration tests across the test suite pass with zero regressions. Real browser interactions via the Playwright automation driver verified live runtime behavior, state synchronization, and UI stability.

---

## 2. Key Hardening Implementations

### A. State Synchronization & Cyclone Selection (P0 Defect Closure)
- **Defect:** In prior builds, selecting AMPHAN in the Replay Screen left the global application header displaying BIPARJOY, risking cross-storm state contamination.
- **Resolution:**
  - In `frontend/src/App.tsx`, lifted and bound authoritative storm state between `AppHeader` and `HistoricalReplayScreen` via bidirectional props `selectedStormName` and `onSelectStorm`.
  - In `HistoricalReplayScreen.tsx`, storm switching immediately clears the active `replayStep` packet to `null`, invalidates stale forecast tracks, and cancels in-flight auto-play timers before fetching the new timeline.
  - Live browser testing confirmed that selecting AMPHAN immediately synchronizes the header combobox to `AMPHAN (2020) — NI`, re-centers the map onto the Bay of Bengal, and loads authentic INSAT-3DR Level-1B multichannel imagery.

### B. Cyclone Category & Missing Wind Safeguards
- **Defect:** Screenshots showed storms defaulting to `"Depression"` when observed wind was missing, obscuring the storm's true intensity.
- **Resolution:**
  - In `src/vayumarg/services/replay_service.py`, normalized observations now include both `wind_knots` and `wind_speed_knots`, and both `category` and `imd_category`.
  - If observed wind is unavailable (`None`), the service searches backwards for the timestamped latest-known category or assigns `"Unknown / Insufficient observation data"`. It never defaults to `"Depression"`.
  - Observed wind for fixes without ground truth displays `"Unavailable"` (3-min sustained) rather than promoting persistence wind into ground-truth observations.
  - Verified in `tests/unit/test_p13h_g22r_hardening.py::test_category_missing_wind_no_depression_fallback`.

### C. Conventions Modal Z-Index, Focus & Escape Dismissal
- **Defect:** Leaflet vector and marker panes (z-index 400–700) bled through the scientific modal dialog (Tailwind `z-50`).
- **Resolution:**
  - Elevated the modal backdrop container to `z-[9999]`.
  - Implemented backdrop click-outside dismissal (`onClick` on overlay with `stopPropagation()` on dialog card).
  - Added an active `keydown` window event listener for the `Escape` key.
  - Constrained modal dialog height to `max-h-[85vh]` with internal smooth scrolling (`overflow-y-auto`).

### D. Trajectory Mapping as Primary Experience: Dual View Modes
- **Forecast Focus Mode (Default):**
  - Dynamically calculates bounding box enclosing the issuance fix, active model forecast endpoints (+6h, +12h, +24h), and the coastline crossing coordinate (if projected).
  - Enforces a minimum bounding box span of $\Delta lat \ge 3.5^\circ, \Delta lon \ge 3.5^\circ$ to prevent over-zooming on slow-moving or stationary storms.
  - Smoothly fits with `[50, 50]` pixel margin.
- **Regional Overview Mode:**
  - Pans and zooms to the full North Indian Ocean basin ($16.0^\circ\text{N}, 76.0^\circ\text{E}$, zoom 5), preserving contextual geographic awareness across the Arabian Sea, Bay of Bengal, and Indian Subcontinent.
  - Accessible via a dedicated high-visibility button in the map control bar (`[Forecast Focus]` / `[Regional Overview]`).
- **Enhanced High-Contrast Trajectory Styling:**
  - **B1 (Constant-Velocity Geodesic):** `#E6AB65` (Amber), solid line, weight 3.5.
  - **B2 (Track GRU):** `#A78BFA` (Violet), dashed line (`dashArray: '6, 6'`), weight 3.2.
  - **B3 (Hybrid Residual):** `#2DD4BF` (Teal), dash-dot line (`dashArray: '8, 4, 2, 4'`), weight 3.2.
  - **B0 (Stationary Persistence):** `#94A3B8` (Slate), dotted line (`dashArray: '2, 5'`), weight 2.5.
- **Fresh Forecast Default:** Retrospective verification ground truth is initialized to `false` by default, allowing prospective demonstration before toggling hindsight verification.

### E. Coastline Crossing & Landfall Detector Hardening
- **Sea-to-Land Directionality Check:** In `src/vayumarg/module_b/trajectory_engine.py`, intersection points are validated by testing downstream coordinates along the trajectory LineString to verify authentic entry from open water into land polygons, rejecting land-to-sea departures.
- **True Geodesic Distance:** Uses `haversine_km` to measure metric distance to coast (in km) at +6h, +12h, and +24h when no crossing is projected.
- **Disclaimer Enforcement:** Every projected crossing explicitly bears the `EXPERIMENTAL_CENTRELINE_CROSSING` status and disclaims official IMD warning authority.

### F. Metric Provenance & Dynamic Backend Health Probe
- Scorecard clearly labels: `"Best Retrospectively Verified Model for this Case (not a predictive guarantee)"`.
- Module B title explicitly notes: `"Deterministic multi-model comparison (not a calibrated probabilistic ensemble)"`.
- In `src/vayumarg/api/routers/unified_v1.py`, `/v1/health` dynamically tests live database connectivity via `get_db_session()`, accurately reporting `database_connected` as a live boolean rather than a static fixture.

---

## 3. Verification & Test Evidence

### Full Pytest Suite (39 / 39 Passing)
```
tests/unit/test_p13h_g22_trajectory_projection.py ................. [ 43%]
tests/unit/test_p13h_replay_and_v1_api.py ............             [ 74%]
tests/unit/test_wind_conversion_regression.py ....                 [ 84%]
tests/unit/test_p13h_g22r_hardening.py ......                      [100%]

================== 39 passed, 1 warning in 61.59s ===================
```

### New G2.2R Hardening Tests (`tests/unit/test_p13h_g22r_hardening.py`)
1. `test_storm_switching_state_invalidation`: Verifies switching storms clears state, updates origin fix, and fetches distinct canonical crops.
2. `test_category_missing_wind_no_depression_fallback`: Proves missing wind derives latest-known category or Unknown, never defaulting to Depression.
3. `test_adversarial_causal_isolation`: Proves adversarial mutation of future observations ($t > T_0$) strictly leaves the $T_0$ forecast invariant.
4. `test_synthetic_coastline_crossing`: Tests synthetic coastline box fixture, proving exact crossing longitude/latitude and forward sea-to-land direction verification.
5. `test_health_reflects_actual_db_status`: Verifies dynamic database connectivity probe in `/v1/health`.
6. `test_geodesic_distance_metric_calculation`: Confirms metric accuracy and symmetry of `haversine_km`.

---

## 4. Visual Acceptance Evidence

The following screenshots were captured via Playwright in the live runtime environment:

1. **`reports/v3/screenshots/biparjoy_trajectory_studio.png`**:
   - Replay Studio loaded on BIPARJOY benchmark overpass.
   - Synchronized header, active 4-model projection paths, and open-ocean coast distances (+6h: 268.1 km, +12h: 285.4 km, +24h: 223.4 km).
   - Category correctly displayed as `Very Severe Cyclonic Storm (VSCS)` at 85 kt.
2. **`reports/v3/screenshots/amphan_coastline_crossing.png`**:
   - Synchronized AMPHAN selection in both Replay Studio and top header.
   - Active Coastline Crossing Detector projecting intersection with India (Bengal coast) at `21.70°N, 88.52°E` at `+15h` (15:00 UTC).
   - Category correctly displayed as `Extremely Severe Cyclonic Storm (ESCS)` at 95 kt.
3. **`reports/v3/screenshots/scientific_conventions_modal.png`**:
   - Conventions modal rendered cleanly at `z-[9999]` over all map panes with zero bleed.
   - Full scientific governance, wind conventions, and deterministic model comparison notes displayed.
4. **`reports/v3/screenshots/regional_overview_map.png`**:
   - Map switched to Regional Overview mode ($16^\circ\text{N}, 76^\circ\text{E}$, zoom 5).
   - Full North Indian Ocean basin visible with graticule lines and high-contrast trajectory paths.
5. **`reports/v3/screenshots/retrospective_verification_scorecard.png`**:
   - Retrospective verification revealed upon user toggle.
   - Multi-model error comparison table and `"Best Retrospectively Verified Model for this Case (not a predictive guarantee)"` banner.

---

## 5. Gate Acceptance Decision

| Criteria | Status | Evidence |
| :--- | :---: | :--- |
| **Cyclone Selection Synchronization** | **PASS** | `App.tsx` and `HistoricalReplayScreen.tsx` synchronized; verified via Playwright. |
| **Category & Missing Wind Display** | **PASS** | No Depression promotion; verified via unit tests and UI inspection. |
| **Modal CSS Stacking & Dismissal** | **PASS** | Stacking at `z-[9999]`, backdrop click dismiss, Escape listener active. |
| **Dual View Modes (Focus / Overview)** | **PASS** | `TrackMap.tsx` smoothly toggles between Focus ($\Delta \ge 3.5^\circ$) and Regional Overview. |
| **Multi-Model Trajectory Contrast** | **PASS** | B1 solid Amber, B2 dashed Violet, B3 dash-dot Teal, B0 dotted Slate. |
| **Coastline Crossing Verification** | **PASS** | Sea-to-land direction verification and metric distance calculation tested. |
| **Causal Isolation** | **PASS** | Adversarial mutation test proves $T_0$ forecast invariance. |
| **API Health Probe Integrity** | **PASS** | `/v1/health` probes real database connectivity dynamically. |
| **Automated Test Suite** | **PASS** | 39 / 39 tests passing across all suites. |

**Verdict: GATE G2.2R ACCEPTED.**
