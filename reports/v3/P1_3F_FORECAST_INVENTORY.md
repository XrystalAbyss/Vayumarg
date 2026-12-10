# VAYUMARG 3.0 — P1.3F MODULE B FORECAST INVENTORY
## Scientific Audit of Historical Track Registry, Model Checkpoints, Preprocessing & Horizon Capabilities

**Date of Audit:** November 15, 2026  
**Engineering Discipline:** Lead Tropical Cyclone Forecasting Engineer & Time-Series ML Specialist  
**Evaluation Target Deadline:** November 22–24, 2026 (Internal 2–3-Week Evaluation)  
**Governance Scope:** Isolated worktree `feat/v3-p13f-module-b-forecast` from accepted baseline `08c1ea8`  
**Database Guard:** Zero primary database modifications, zero table mutations, zero new external data downloads  

---

### 1. Executive Summary & Audit Mandate

Module B is tasked with delivering an independently working, scientifically valid historical forecasting capability for tropical cyclone track and intensity across 6-hour, 12-hour, and 24-hour lead horizons. 

A critical failure mode identified in early exploratory workflows was the conflation of future satellite brightness-temperature estimation (Module A: ConvLSTM spatiotemporal gridded radiometry) with actual meteorological cyclone center trajectory and surface wind intensity prediction (Module B: kinematic and recurrent time-series forecasting).

This inventory audit establishes the empirical ground truth of the historical registry, audits the existing deep learning checkpoints, verifies preprocessing mechanics, audits storm assignments, and clarifies the exact output dimensions and horizon constraints of all available models.

---

### 2. Empirical Verification of Primary PostgreSQL Database Content

Rather than assuming documentation counts, a direct schema inspection and query was executed against the primary PostgreSQL database (`vayumarg`, port 5433).

#### 2.1 Storm Registry (`storms` & `storm_aliases` Tables)
- **Total Historical Storm Entities (`storms`):** Exactly **1,860** storms.
- **Storm Entity Schema:**
  - `id`: UUID (Primary Key)
  - `canonical_name`: VARCHAR (e.g., `'AMPHAN'`, `'BIPARJOY'`, `'REMAL'`)
  - `season_year`: INTEGER (Historical range: 1842 to 2026)
  - `primary_basin`: VARCHAR (North Indian Ocean: `'NI'`, Arabian Sea: `'AS'`, Bay of Bengal: `'BB'`/`'BOB'`)
  - `nature`: VARCHAR (System classification, e.g., `'TS'`, `'DS'`)
  - `created_at_utc`: TIMESTAMPTZ
- **Cross-Agency Identifier Resolution (`storm_aliases`):**
  - Schema: `storm_id` (FK), `source_agency`, `agency_storm_id`, `agency_storm_name`, `matching_confidence`, `documented_evidence`.
  - Focal Storm Cross-References:
    - **Cyclone AMPHAN (2020):** Storm ID `16501a91-4e33-4393-b6ea-872b6ee1f4e9` $\leftrightarrow$ IBTrACS SID `2020136N10088`, JTWC ATCF ID `IO012020`.
    - **Cyclone BIPARJOY (2023):** Storm ID `b343731d-ed85-4d1b-ab83-27b4210ba5e0` $\leftrightarrow$ IBTrACS SID `2023156N10067`, JTWC ATCF ID `IO022023`.

#### 2.2 Track Observations Registry (`track_observations` Table)
- **Total Reported Track Observations:** Exactly **104,374** rows.
- **Wind Speed Reporting Availability:**
  - Observations with valid `wind_speed_knots`: **33,791** (32.4%).
  - Observations with valid `central_pressure_hpa`: **23,975** (23.0%).
  - Historical fixes with unrecorded/unknown wind speed: **70,583** (pre-satellite/historical low-resolution fixes).
- **Agency Wind Averaging Period Distribution:**
  - `unknown`: **70,583** fixes.
  - `1-min` (JTWC 1-minute sustained wind standard): **16,637** fixes.
  - `3-min` (IMD RSMC New Delhi 3-minute sustained wind standard): **16,509** fixes.
  - `10-min` (WMO 10-minute sustained wind standard): **645** fixes.
- **Source Agency Breakdown:**
  - `IBTRACS`: **62,885** fixes.
  - `JTWC`: **30,730** fixes.
  - `IMD`: **10,759** fixes.

> [!IMPORTANT]
> Scientific wind speed comparisons must NEVER conflate JTWC 1-minute sustained winds with IMD 3-minute sustained winds without explicit labeling. IMD 3-minute sustained winds are approximately 88% of JTWC 1-minute peak gusts/sustained wind values ($V_{\text{IMD}} \approx 0.88 \times V_{\text{JTWC}}$). Raw agency values must be preserved with their native convention tags.

---

### 3. Checkpoint Audit & Model Provenance

Two pre-trained PyTorch model checkpoints were discovered in `models/vayumarg/`:

| Attribute | `track_gru_best.pt` | `track_hybrid_residual_best.pt` |
| :--- | :--- | :--- |
| **Model ID** | `vayumarg-track-gru-v1` | `vayumarg-track-hybrid-residual-v1` |
| **Architecture** | 2-Layer Recurrent GRU + Temporal Self-Attention | 2-Layer Recurrent GRU + Bounded Tanh Residual Heads |
| **SHA-256 Checksum** | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` |
| **Parameter Count** | 141,802 parameters | 28,326 parameters |
| **Input Dimensionality** | Sequence tensor: `[B, 8, 10]` | Sequence tensor: `[B, 8, 10]` + Geodesic baseline `[B, 3, 2]` |
| **Hidden Size / Dropout**| $H = 96$, Dropout = $0.15$ | $H = 64$, Dropout = $0.15$ |
| **Residual Bounds** | N/A (Direct displacement output) | $\pm 45$ km (+6h), $\pm 90$ km (+12h), $\pm 200$ km (+24h) |
| **Training Dataset** | IBTrACS v04r01 North Indian Ocean (1980–2024) | IBTrACS v04r01 North Indian Ocean (1980–2024) |
| **Epochs Trained** | 25 epochs (best epoch: 24, val loss: 60.50) | 15 epochs (best epoch: 12, val mean: 79.8 km) |

---

### 4. Identification of Model Output Types & Supported Horizons

It is vital to categorize what these checkpoints predict to avoid mislabeling.

#### 4.1 Output Dimensionality Breakdown
1. **Does the GRU predict absolute coordinates ($Lat, Lon$)?**
   - **NO.** The model predicts local Cartesian displacement vectors $(\Delta x, \Delta y)$ in kilometers from the issuance fix origin. 
   - Geographic coordinates are reconstructed post-inference via spherical projection:
     $$\phi_{\text{target}} = \phi_{\text{origin}} + \frac{\Delta y}{111.12}$$
     $$\lambda_{\text{target}} = \lambda_{\text{origin}} + \frac{\Delta x}{111.12 \cos(\phi_{\text{origin}})}$$
2. **Does the GRU predict wind intensity?**
   - **YES.** The model has a dedicated `wind_head` that outputs predicted wind speed in knots for supported horizons.
3. **Does the Hybrid Residual model predict wind intensity?**
   - **NO (Untrained Head).** While the `VayumargHybridTrackModel` Python class defines a `wind_head`, the empirical training script (`train_hybrid_track_gru.py`) only optimized `criterion_res(outputs["residual_km"], res_target)`. The weights in `wind_head` were never trained (yielding a random initialization error of ~40.4 kt MAE). Consequently, the hybrid model is strictly a **track displacement corrector**, and intensity defaults to persistence or GRU intensity.
4. **Supported Lead Horizons:**
   - Both checkpoints support **only discrete horizons of +6h, +12h, and +24h**.
   - Neither model supports 1-hour step interpolation, 3-hour steps, 48-hour, or 72-hour forecasts.
   - Presenting an unsupported horizon (e.g. +48h or +72h) as a model output is scientifically invalid and is barred by the forecast adapter.

---

### 5. Preprocessing & Temporal Windowing Mechanics

The dataset extraction pipeline (`src/vayumarg/ml/track/dataset.py`) enforces strict sliding-window rules:
1. **Window Geometry:**
   - Historical lookback: 8 steps at 3-hourly intervals = **24 hours of history**.
   - Target horizons: +6h (+2 steps), +12h (+4 steps), +24h (+8 steps).
   - Total window span: $8 + 8 = 16$ contiguous 3-hourly fixes (**48 hours total**).
2. **Interval Tolerance:**
   - Consecutive fixes must fall within $3.0 \pm 0.5$ hours. Irregular or missing intervals cause the window to be skipped.
3. **Normalized Feature Vector ($D=10$):**
   - Feature 0: $\phi / 30.0$ (Latitude normalized)
   - Feature 1: $(\lambda - 75.0) / 30.0$ (Longitude normalized relative to Central NIO)
   - Feature 2: $\Delta x_{\text{prev}} / 50.0$ (Zonal displacement in km)
   - Feature 3: $\Delta y_{\text{prev}} / 50.0$ (Meridional displacement in km)
   - Feature 4: $V_{\text{trans}} / 50.0$ (Translational speed in km/h)
   - Feature 5: $\sin(\theta_{\text{bearing}})$ (Direction sine)
   - Feature 6: $\cos(\theta_{\text{bearing}})$ (Direction cosine)
   - Feature 7: $W_{\text{current}} / 150.0$ (Wind speed in knots)
   - Feature 8: $\Delta W_{\text{prev}} / 10.0$ (3-hour intensity change)
   - Feature 9: $t / 7.0$ (Relative historical progression index $[0, 1]$)

---

### 6. Train / Validation / Test Storm Assignments & Model Exposure Disclosure

A disjoint split was performed on 473 historical North Indian Ocean storms (1980–2024) using random seed 42 (70% train / 15% validation / 15% test):
- **Train Set:** 331 storms (8,201 sequence windows)
- **Validation Set:** 70 storms (1,750 sequence windows)
- **Held-Out Test Set:** 72 storms allocated, of which **51 storms** have $\ge 16$ contiguous fixes, yielding **1,216 test sequence windows**.

#### 6.1 CRITICAL EXPOSURE AUDIT: Amphan and Biparjoy
A verification query was run to determine the exact split assignment for the focal evaluation storms:
- **Cyclone AMPHAN (`2020136N10088`): Assigned to `TRAIN` set.**
  - AMPHAN's sequence windows were seen directly by the optimizer during model training.
- **Cyclone BIPARJOY (`2023156N10067`): Assigned to `VAL` set.**
  - BIPARJOY was used for validation loss monitoring and checkpoint early-stopping selection.

> [!WARNING]
> **Scientific Integrity Disclosure:**
> Neither Cyclone AMPHAN nor Cyclone BIPARJOY represents an unseen out-of-sample test case for `track_gru_best.pt` or `track_hybrid_residual_best.pt`. Evaluating the neural checkpoints on Amphan or Biparjoy demonstrates retrospective historical replay, **NOT unseen generalization**. 
> Unseen generalization is evaluated on the 51 genuinely untouched test storms (e.g., Cyclone FANI 2019, Cyclone MEKUNU 2018, Cyclone MORA 2017, Cyclone MEGH 2015, Cyclone LEHAR 2013).

---

### 7. Existing Forecasting Functions & Service Interfaces

- `src/vayumarg/module_b/forecast_engine.py`: Contains core spherical trigonometry (`calculate_great_circle_distance_km`, `calculate_bearing_deg`, `extrapolate_geodesic`), input validation, and PostgreSQL read functions.
- `src/vayumarg/module_b/baseline.py`: Standalone kinematic reference model.
- `src/vayumarg/ml/track/inference.py`: Production inference engine (`TrackInferenceEngine`) supporting dual checkpoint loading and feature tensor assembly.
- `src/vayumarg/module_b/forecast_adapter.py`: Newly delivered modular integration adapter providing unified schema output for all four models with strict anti-leakage guards.
