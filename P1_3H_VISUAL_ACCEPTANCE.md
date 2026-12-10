# VAYUMARG 3.0 — P1.3H Visual Acceptance Report
**Milestone:** Gate G1 Visual & User Experience Sign-Off  
**Author:** Geospatial Visualization Specialist & UX Designer (Session P1.3H)  
**Date:** November 15, 2026  
**Status:** ACCEPTED & VERIFIED  

---

## 1. Executive Summary

This report provides the visual and interaction acceptance verification for the **Unified Prototype & Historical Replay Workspace** (`HistoricalReplayScreen.tsx`). The interface is designed as a research-grade scientific intelligence dashboard tailored for university internal evaluation and operational meteorological demonstrations.

The UI emphasizes:
* **Zero external network dependencies:** 100% offline Natural Earth vector basemap for the North Indian Ocean basin.
* **Authentic telemetry rendering:** Real ISRO MOSDAC INSAT-3DR/3DS Level-1B HDF5 multispectral imagery.
* **Scientific clarity over decorative fluff:** No neon animations, no generic admin card grids, and strict epistemic honesty badges.
* **Visual differentiation of temporal paths:** Historical observations (Cyan), Causal forecasts (Amber), and Retrospective ground truth (Pale Gray).

---

## 2. Component-by-Component Acceptance Matrix

### 2.1 Cyclone Replay Control Bar
* **Location:** Top persistent navigation bar.
* **Controls:**
  * Cyclone dropdown selector: Clearly labels completeness (`FULL VERTICAL SLICE` for Biparjoy and Amphan; `PARTIAL` for Remal and Fani).
  * Temporal Leakage Shield badge: High-visibility green badge (`Temporal Leakage Shield: CAUSAL`) confirming future information is blocked at $T_0$.
  * Module B Model selector: Supports Geodesic B1 (Operational Benchmark), Persistence B0 (Stationary Baseline), and Track GRU (Research Model).
  * Retrospective Verification toggle: Allows post-hoc ground-truth revelation on demand.
  * Conventions modal trigger: One-click scientific methodology and limitation guidelines.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.2 Curated Milestones & Timeline Scrubber
* **Location:** Secondary horizontal scrubber band.
* **Features:**
  * Quick-jump chips for key scientific events: Genesis, Peak Open-Ocean Intensification, and Overpass 1 through 4 (including the G1 Benchmark fix at 23:58 UTC).
  * Transport controls: Rewind to Genesis, Step Back, Play/Pause toggle (with 0.5x, 1x, 2x playback speed options), Step Forward.
  * Continuous timeline slider: Ranges across all chronological IBTrACS fixes.
  * Live status pills: Issue timestamp $T_0$ in UTC, fix index (e.g. `Fix 24 / 51`), and an `INSAT SCAN` badge when an authentic satellite overpass is synchronized.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.3 Geospatial Workspace (`TrackMap`)
* **Location:** Left column, top panel.
* **Features:**
  * Local Natural Earth GeoJSON vector basemap centered on $16.0^\circ\text{N}, 76.0^\circ\text{E}$ covering the Arabian Sea, Bay of Bengal, and equatorial Indian Ocean.
  * 5-degree meteorological graticule lines with coordinates labels ($5^\circ\text{N}$ to $35^\circ\text{N}$, $45^\circ\text{E}$ to $105^\circ\text{E}$).
  * Continuous Cyan track line with interactive micro-markers showing fix metadata on hover.
  * High-contrast marker at current issue time $T_0$.
  * Amber dashed forecast trajectory extending $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$ with physical uncertainty radii.
  * Pale Gray retrospective verification dots connected to predicted fixes via dashed error vectors.
  * Crisp map legend explaining observation vs forecast vs verification styling.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.4 Authentic Satellite Radiance Viewer
* **Location:** Left column, bottom panel.
* **Features:**
  * Real-time PNG rendering of authentic ISRO MOSDAC Level-1B HDF5 crops.
  * Spectral channel toggle buttons: `TIR-1` (10.8 µm), `TIR-2` (12.0 µm), `WV` (6.8 µm), and `MIR` (3.9 µm).
  * Quantitative Planck brightness temperature display in calibrated Kelvin.
  * Physical metadata details: Granule filename, UTC acquisition timestamp, grid dimensions ($201 \times 201$ px, $800 \times 800$ km), and sensor provenance.
  * Informative research placeholder for timesteps lacking an authentic overpass, explaining the ~3-hour rapid-scan observation cycle with zero synthetic imagery generation.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.5 Cyclone Header & Present-State Reference
* **Location:** Right column, top card.
* **Features:**
  * Official storm name, season year, basin, and canonical IBTrACS SID.
  * Official IMD classification badge (e.g. `Very Severe Cyclonic Storm (VSCS)`).
  * Ground-truth observation card at $T_0$: 3-min sustained wind speed, center coordinates, and explicit `OBSERVED` epistemic status badge.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.6 Module A Panel: Present-State Intensity
* **Location:** Right column, second card.
* **Features:**
  * Live model inference outputs from `satellite_cnn_best.pt` (ResNet-18 Dual Head).
  * Native 1-minute predicted wind speed (knots).
  * Converted IMD category and 3-minute sustained wind estimate.
  * Prominent **Cross-Sensor Domain Shift Warning banner**: Highlights that the model was trained on NASA GOES/Himawari imagery and evaluated on INSAT-3DR without sensor fine-tuning, explaining the known negative bias ($-10.3$ to $-23.5$ kt) and preventing misleading interpretations.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.7 Module B Panel: Track & Intensity Forecast
* **Location:** Right column, third card.
* **Features:**
  * Multi-horizon cards for $+6\text{h}$, $+12\text{h}$, and $+24\text{h}$ lead times.
  * Valid UTC timestamp for each horizon.
  * Predicted coordinates (latitude/longitude) and predicted 3-min sustained wind speed.
  * Uncertainty envelope radius (km) per horizon.
  * Explicit `BASELINE` or `MODEL_PREDICTION` epistemic status badges.
* **Acceptance:** `VERIFIED & OPERATIONAL`

### 2.8 Retrospective Verification & Error Assessment
* **Location:** Right column, fourth card.
* **Features:**
  * Side-by-side tabular comparison of forecast fixes against future IBTrACS ground truth.
  * Exact Haversine track error in kilometers (rounded to 1 decimal place).
  * Intensity error in knots.
  * Epistemic badge: `RETROSPECTIVE_VERIFICATION`.
  * Scientific notes clarifying that Geodesic B1 serves as the benchmark, illustrating how error expands over 24 hours due to track recurvature, and re-affirming that ConvLSTM is an experimental 3-hour nowcasting diagnostic rather than an operational track model.
* **Acceptance:** `VERIFIED & OPERATIONAL`

---

## 3. Epistemic Transparency Verification

Every data element presented to the user is explicitly contextualized:
* **No fake precision:** Coordinates are displayed to 2 decimal places; wind speeds to integer or 1 decimal place.
* **No invented probabilities:** If calibrated conformal prediction or ensemble dispersion is not present, no pseudo-Bayesian probabilities are shown.
* **No unverified green badges:** Model predictions carry amber or blue badges indicating experimental status rather than unconditional "success".

---

## 4. Visual Verification Sign-Off

The Historical Replay workspace fulfills all aesthetic and scientific visualization requirements for **Gate G1**. It is approved for university evaluation demonstrations.
