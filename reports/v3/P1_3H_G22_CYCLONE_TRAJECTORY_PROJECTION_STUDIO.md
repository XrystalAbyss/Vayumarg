# VAYUMARG 3.0 — P1.3H-G2.2: Cyclone Trajectory Projection Studio & Geospatial Forecast Intelligence

**Release Date:** November 15, 2026  
**Engineering Milestone:** Gate G2.2  
**Target Delivery:** November 18, 2026 (Completed ahead of schedule)  
**Worktree:** `C:\Users\astra\Desktop\Project\Vayumarg-p13h`  
**Branch:** `feat/v3-p13h-unified-prototype`  
**Base Commit:** `b0c14f2` (P1.3H-G1R Accepted Release)  

---

## 1. Executive Summary

Milestone **P1.3H-G2.2** elevates VAYUMARG from a static coordinate display into a **Cyclone Trajectory Projection Studio & Geospatial Forecast Intelligence System**. 

The system answers the central operational meteorological questions at any discrete historical issue time $T_0$:
1. **Past Track:** Where has the cyclone travelled from genesis to $T_0$?
2. **Current State:** What is its observed ground-truth intensity and spatial fix?
3. **Multi-Model Continuous Projections:** Where do different forecasting paradigms project it to move over the next $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$?
4. **Coastline Crossing / Landfall Risk:** Will the projected centreline intersect a coastal boundary within 24 hours, and if so, at what estimated time UTC and coordinate? If remaining in open ocean, what is its minimum distance to coast?
5. **Retrospective Verification:** When viewed in post-hoc evaluation mode, how did each model perform against verified future ground truth, and which model achieved the lowest Haversine error?

All components operate with **strict temporal leakage protection** ($\le T_0$), authentic **Natural Earth vector coastline geometry**, versioned **RFC 7946 GeoJSON** outputs, and explicit **scientific epistemic status tagging**.

---

## 2. Core Technical Architecture & Implementation

### 2.1 Continuous Projected Trajectory & Geodesic Interpolation
- Implemented in `src/vayumarg/module_b/trajectory_engine.py`:
  - **Spherical SLERP Great-Circle Arc Interpolation:** Calculates continuous coordinates at 1-hour intervals between $T_0 \to +6\text{h} \to +12\text{h} \to +24\text{h}$ (25 points total per model).
  - **Strict Endpoint Preservation:** Forecast endpoints at $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$ exactly match model outputs with zero spline overshoot or smoothing drift.
  - **Epistemic Tagging:**
    - `ORIGIN_FIX` (lead $0\text{h}$)
    - `MODEL_FORECAST_ENDPOINT` (lead $+6\text{h}, +12\text{h}, +24\text{h}$)
    - `VISUALIZATION_INTERPOLATION` (intermediate 1-hour points, preventing misrepresentation as independent numerical model runs).

### 2.2 Multi-Model Forecasting Ensemble
Vayumarg executes and simultaneously renders four Module B models:
1. **B0 — Stationary Persistence (`persistence_stationary`):**
   - Assumes zero translational displacement; $(lat_0, lon_0)$ held fixed; wind persistence from $T_0$.
   - Serves as the fundamental no-skill anchor baseline.
2. **B1 — Constant-Velocity Geodesic Extrapolation (`constant_velocity_geodesic`):**
   - Forward spherical trigonometric extrapolation along great-circle arc derived from the last two chronological fixes.
   - Proven operational baseline: $35.32\text{ km}$ mean error at $+6\text{h}$, $91.5\text{ km}$ at $+12\text{h}$, $182.1\text{ km}$ at $+24\text{h}$.
3. **B2 — Learned Track GRU (`learned_track_gru`):**
   - Recurrent displacement neural network (`models/vayumarg/track_gru_best.pt`) with temporal attention predicting $\Delta x, \Delta y$ from 8-step motion history.
   - Evaluated candidate model ($42.19\text{ km}$ error at $+6\text{h}$).
4. **B3 — Geodesic + Hybrid Residual Model (`hybrid_residual`):**
   - Hybrid architecture (`models/vayumarg/track_hybrid_residual_best.pt`) combining B1 geodesic velocity with neural residual displacement corrections bounded within $\pm 45\text{ km}$ ($+6\text{h}$), $\pm 90\text{ km}$ ($+12\text{h}$), and $\pm 200\text{ km}$ ($+24\text{h}$).
   - Intensity utilizes $T_0$ persistence wind with an explicit disclosure of the untrained neural wind head.

### 2.3 Experimental Coastline Crossing & Landfall Detector
- Powered by `shapely 2.2.0` and authentic Natural Earth GeoJSON vector boundaries (`frontend/src/data/nio_basemap.json`):
  - Builds a 24-hour `LineString` from the continuous trajectory.
  - Performs spatial intersection against 50 coastal country polygons covering the North Indian Ocean basin.
  - **Landfall Crossing Identified:**
    - Detects earliest boundary intersection coordinate $(lat, lon)$.
    - Computes estimated crossing time UTC by trajectory segment interpolation.
    - Status: `EXPERIMENTAL_CENTRELINE_CROSSING`.
    - Mandatory scientific disclaimer: *"Experimental centreline projection only. Does not represent official IMD landfall warning, meteorological strike probability, or cone of uncertainty."*
  - **Open Ocean (No Landfall within 24h):**
    - Status: `NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON`.
    - Calculates geodesic distance from cyclone center to nearest coastline boundary at $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$.

### 2.4 Geospatial TrackMap Elevation
- Primary centerpiece of Historical Replay Studio (`frontend/src/components/TrackMap.tsx`):
  - Offline WGS84 vector basemap with 5-degree graticule grid and geographic basin typography.
  - Multi-model rendering with distinct color-coding and dash patterns:
    - **B1 Geodesic:** Solid Amber (`#E6AB65`), weight 3.5.
    - **B2 Track GRU:** Dashed Violet (`#A78BFA`), weight 2.0.
    - **B3 Hybrid Residual:** Dash-Dot Teal (`#2DD4BF`), weight 2.0.
    - **B0 Stationary:** Dotted Slate (`#94A3B8`), weight 1.5.
  - Pulsing Coral target marker (`#F43F5E`) at projected coastline intersection point.
  - Interactive model comparison toggles (`[x] B1 [x] B2 [x] B3 [ ] B0`) and horizon filters (`[All] [+6h] [+12h] [+24h]`).
  - Empirical uncertainty radii (benchmark spreads, clearly distinguished from official cones of uncertainty).

### 2.5 Retrospective Verification Scorecard
- Hindsight evaluation mode compares all four models side-by-side at $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$.
- Highlights winning model for each lead time and computes mean track error across sequence.
- Shows dynamic "Best Performing Model on this Sequence" banner.

---

## 3. Empirical Test Ledger & Verification Results

A dedicated test suite `tests/unit/test_p13h_g22_trajectory_projection.py` was created covering all 17 requirements:

| Test ID | Test Name | Target Requirement | Status |
|---|---|---|---|
| 1 | `test_geodesic_interpolation_endpoints` | Exact preservation of forecast coordinates at +6/12/24h | **PASSED** |
| 2 | `test_interpolation_point_tagging` | Tagging `VISUALIZATION_INTERPOLATION` vs `MODEL_FORECAST_ENDPOINT` | **PASSED** |
| 3 | `test_longitude_normalization` | Antimeridian wrapping within $[-180, 180]^\circ$ | **PASSED** |
| 4 | `test_coordinate_ordering` | RFC 7946 GeoJSON format compliance `[lon, lat]` | **PASSED** |
| 5 | `test_model_determinism_b0_stationary` | B0 Stationary persistence coordinates & wind identity | **PASSED** |
| 6 | `test_model_determinism_b1_geodesic` | B1 Geodesic constant-velocity extrapolation determinism | **PASSED** |
| 7 | `test_model_determinism_b2_gru` | B2 Track GRU neural displacement outputs | **PASSED** |
| 8 | `test_model_determinism_b3_hybrid` | B3 Hybrid residual model bounding & persistence wind | **PASSED** |
| 9 | `test_no_ground_truth_leakage` | Strict causal shielding ($\le T_0$) | **PASSED** |
| 10 | `test_coastline_crossing_detection_amphan` | Amphan Bengal crossing detection (`EXPERIMENTAL_CENTRELINE_CROSSING`) | **PASSED** |
| 11 | `test_open_ocean_no_crossing_status` | Open-ocean status & valid distance to coast at +6/12/24h | **PASSED** |
| 12 | `test_landfall_disclaimer_presence` | Mandatory scientific disclaimer on landfall outputs | **PASSED** |
| 13 | `test_multi_model_trajectories_payload` | Multi-model payload structure in `all_models` | **PASSED** |
| 14 | `test_geojson_feature_collection_validity` | Full FeatureCollection with LineStrings and Points | **PASSED** |
| 15 | `test_retrospective_verification_scorecard` | Multi-model error matrix and best model selection | **PASSED** |
| 16 | `test_v1_forecast_router_contract` | `POST /v1/forecast` versioned API contract parity | **PASSED** |
| 17 | `test_zero_drift_on_stationary` | Zero drift when translation velocity is zero | **PASSED** |

### Complete Test Execution Summary:
- `test_p13h_g22_trajectory_projection.py`: **17 passed**
- `test_p13h_replay_and_v1_api.py`: **12 passed**
- `test_wind_conversion_regression.py`: **4 passed**
- **Total:** **33 passed in 36.26s**, **0 failures**, **0 regressions**.

---

## 4. Visual Evidence Catalog

The following high-resolution browser verification screenshots were captured directly from the live application using the Playwright MCP engine:

1. **`10_g22_trajectory_projection_studio.png`**:
   - Cyclone Biparjoy Replay Studio with continuous geodesic trajectories (B1 Amber, B2 Violet, B3 Teal).
   - Top projection toolbar with model comparison toggles (`B1 Geo`, `B2 GRU`, `B3 Hyb`, `B0 Stat`) and horizon filter pills (`All`, `+6h`, `+12h`, `+24h`).
   - Coastline Crossing & Landfall Detector in Open Ocean mode displaying distance to coast ($629.2\text{ km}$).
   - Retrospective Verification Scorecard showing multi-model comparison table and "Best Performing Model" banner.
2. **`11_g22_amphan_coastline_crossing_landfall.png`**:
   - Super Cyclone Amphan approaching West Bengal / Sundarbans coastline.
   - Projected Coastline Crossing Marker (pulsing rose ring + inner target) rendered at $21.70^\circ\text{N}, 88.52^\circ\text{E}$.
   - Landfall Detector card displaying `CROSSING PROJECTED`, estimated crossing time `2020-05-20 15:00 UTC (+15.0h)`, and mandatory scientific disclaimer.
3. **`12_g22_scientific_conventions_modal.png`**:
   - Full scientific governance modal documenting continuous geodesic interpolation, experimental centreline crossing vs official warnings, multi-model ensemble definitions, and wind averaging standards.

---

## 5. Artifacts and Files Modified

1. **`src/vayumarg/module_b/trajectory_engine.py`** *(New)*:
   - Geodesic continuous interpolation (`slerp_geodesic`, `interpolate_continuous_trajectory`).
   - Coastline crossing detection (`detect_coastline_crossing`) using Shapely 2.2.0.
   - Distance to coast calculation for open ocean fixes.
   - Multi-model execution (`compute_all_model_trajectories`).
   - RFC 7946 GeoJSON FeatureCollection builder (`build_geojson_feature_collection`).
2. **`src/vayumarg/services/replay_service.py`**:
   - Wired multi-model trajectory calculation into `get_replay_step`.
   - Attached `all_models`, `continuous_trajectory`, `landfall_candidate`, and `geojson_trajectories` to `module_b`.
   - Enhanced `verification` to generate a multi-model comparison scorecard and identify `best_overall_model`.
   - Unified robust datetime parsing with `_parse_utc_datetime`.
3. **`src/vayumarg/api/routers/unified_v1.py`**:
   - Updated `/v1/forecast` endpoint to return versioned continuous trajectory, landfall candidate, and GeoJSON collection.
   - Hardened datetime parsing against mixed `datetime`/string observation types.
4. **`frontend/src/types.ts`**:
   - Added interfaces `ContinuousTrajectoryPoint`, `LandfallCandidate`, `ModelTrajectoryData`.
   - Updated `ReplayModuleBResult` and `ReplayVerification` types.
5. **`frontend/src/components/TrackMap.tsx`**:
   - Added support for multi-model trajectories with distinct styling and colors.
   - Added pulsing landfall crossing marker.
   - Added reset extent / fit track control.
   - Added dynamic projection reference legend.
6. **`frontend/src/components/HistoricalReplayScreen.tsx`**:
   - Added model comparison toggle chips.
   - Added lead-time horizon filter pills.
   - Added Coastline Crossing & Landfall Detector card.
   - Added Multi-Model Retrospective Verification Scorecard with winning model highlights.
7. **`tests/unit/test_p13h_g22_trajectory_projection.py`** *(New)*:
   - 17 comprehensive unit and integration tests.

---

## 6. Scientific Governance & Compliance

- **No Data Fabrication:** All models utilize authentic IBTrACS historical tracks and verified checkpoints.
- **Strict Temporal Causal Shield:** Ground truth $\le T_0$ strictly enforced across all components.
- **Preservation of Wind Standards:** IMD 3-minute sustained wind and JTWC 1-minute sustained wind are preserved in their native forms without invalid scalar multipliers ($0.88, 0.94$).
- **No Conflation of Roles:** ConvLSTM remains strictly a 3-hour satellite nowcasting diagnostic and is never presented as an operational 24-hour track forecaster.
- **Transparent Epistemic Status:** Every trajectory point and landfall candidate is explicitly labeled with its epistemic status (`ORIGIN_FIX`, `MODEL_FORECAST_ENDPOINT`, `VISUALIZATION_INTERPOLATION`, `EXPERIMENTAL_CENTRELINE_CROSSING`, `NO_PROJECTED_LANDFALL_WITHIN_SUPPORTED_HORIZON`).
