# VAYUMARG 3.0 — NOVEMBER 27 RELEASE INTEGRATION CONTRACT
**Version:** 1.0.0-PROTOTYPE  
**Effective Date:** 2026-11-15  
**Interface Freeze Date:** 2026-11-18 (Gate G1)  
**Target Release:** 2026-11-27 University Internal Evaluation Release  
**Owner:** Integration & Release Lead (P1.3H)  
**Stakeholders:** P1.3D (Scientific Audit), P1.3E (Module A), P1.3F (Module B)  

---

## 1. Architectural Scope & Operating Principles

1. **Decoupled Architecture:** Module A (present-state satellite intensity estimation) and Module B (trajectory and intensity forecasting) are independent systems. Failure or absence of one module must not disable the other.
2. **Backward Compatibility:** Existing internal endpoints (`/api/storms`, `/api/forecast/generate`, `/api/ml/infer/*`) remain active. Canonical versioned endpoints (`/v1/*`) act as unified contracts and adapters.
3. **Temporal Leakage Shield:** Historical forecast queries at issue time $T_0$ must NEVER consume or expose observations where $t > T_0$. Future observations are delivered strictly via the segregated hindsight verification contract.
4. **Physical & Unit Discipline:**
   - All timestamps MUST be ISO 8601 UTC strings (`YYYY-MM-DDTHH:MM:SSZ` or with `+00:00`).
   - All geographical coordinates MUST use explicit floating-point numbers: `latitude` (degrees North $[-90, 90]$) and `longitude` (degrees East $[-180, 180]$). GeoJSON coordinates strictly follow RFC 7946 `[longitude, latitude]`.
   - All wind speeds MUST be reported in knots (`kt`), accompanied by an explicit `averaging_period` (`"1-min"`, `"3-min"`, or `"10-min"`).
   - Direct numerical subtraction across mismatched wind-averaging periods is strictly prohibited (`NOT_DIRECTLY_COMPARABLE`).

---

## 2. Universal Epistemic Status Taxonomy

Every data point and model prediction MUST declare one of the following epistemic states:

| State Code | Definition | Scientific Meaning |
|---|---|---|
| `OBSERVED` | Confirmed historical measurement | Ground-truth best track (e.g., IMD or JTWC archived fix). |
| `MODEL_PREDICTION` | Machine learning model output | Direct output from a frozen neural checkpoint. |
| `BASELINE` | Deterministic benchmark | Physical extrapolation (e.g., Advective Persistence, Constant-Velocity Geodesic). |
| `RETROSPECTIVE_VERIFICATION` | Ex-post evaluation | Metric comparison evaluated strictly after issuance against ground truth. |
| `UNAVAILABLE` | Checkpoint or asset missing | Required file not found or feature not supported. |
| `UNVERIFIED` | Out-of-distribution or uncalibrated | Input data or sensor domain not officially validated. |

---

## 3. Versioned API Endpoints

### 3.1 `GET /v1/health`
Operational readiness probe for services, databases, and model checkpoints.

**Response Schema (`200 OK`):**
```json
{
  "status": "OPERATIONAL",
  "version": "3.0.0-rc1",
  "system_time_utc": "2026-11-15T03:30:00Z",
  "database_backend": "PostgreSQL 16.4 / PostGIS 3.4.3" | "Offline Demo Cache",
  "database_connected": true,
  "modules": {
    "module_a": {
      "status": "READY" | "DEGRADED" | "UNAVAILABLE",
      "model_id": "satellite_cnn",
      "checkpoint_verified": true
    },
    "module_b": {
      "status": "READY" | "DEGRADED" | "UNAVAILABLE",
      "primary_model": "constant_velocity_geodesic",
      "ml_models_available": ["track_gru", "track_hybrid_residual"]
    }
  },
  "available_satellite_crops": 17,
  "license": "WMO / Open Science / Non-commercial Research"
}
```

---

### 3.2 `GET /v1/storms/{id}`
Retrieve canonical storm metadata and chronological historical fixes. `{id}` accepts canonical name (e.g., `BIPARJOY`) or IBTrACS SID (e.g., `2023156N10067`).

**Query Parameters:**
- `up_to_time_utc` *(optional)*: ISO 8601 UTC timestamp acting as a temporal leakage filter.

**Response Schema (`200 OK`):**
```json
{
  "canonical_sid": "2023156N10067",
  "canonical_name": "BIPARJOY",
  "season_year": 2023,
  "ocean_basin": "AS",
  "start_time_utc": "2023-06-06T06:00:00Z",
  "end_time_utc": "2023-06-19T12:00:00Z",
  "max_wind_observed_knots": 90.0,
  "max_wind_averaging_period": "3-min",
  "peak_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
  "has_authentic_satellite_crops": true,
  "observations": [
    {
      "observation_time_utc": "2023-06-11T06:00:00Z",
      "latitude": 18.3,
      "longitude": 67.8,
      "wind_speed_knots": 90.0,
      "central_pressure_hpa": 950.0,
      "source_agency": "IMD",
      "averaging_period": "3-min",
      "imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "epistemic_status": "OBSERVED"
    }
  ]
}
```

---

### 3.3 `POST /v1/analysis` (Module A Contract)
Estimate present-state cyclone intensity and structural classification from satellite imagery.

**Request Schema:**
```json
{
  "storm_identifier": "BIPARJOY",
  "observation_time_utc": "2023-06-12T23:58:00Z",
  "satellite_asset_ref": "BIPARJOY_20230612_2358_MULTICHANNEL.h5",
  "channel": "TIR-1",
  "model_id": "satellite_cnn"
}
```

**Response Schema (`200 OK`):**
```json
{
  "storm_identifier": "BIPARJOY",
  "observation_time_utc": "2023-06-12T23:58:00Z",
  "epistemic_status": "MODEL_PREDICTION",
  "model": {
    "model_id": "satellite_cnn",
    "checkpoint_version": "satellite_cnn_best.pt",
    "checkpoint_sha256": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
    "architecture": "ResNet-18 IR Dual-Head Regressor"
  },
  "intensity": {
    "predicted_wind_knots": 77.69,
    "native_averaging_period": "1-min",
    "wind_unit": "kt",
    "estimated_imd_category": "Very Severe Cyclonic Storm (VSCS)",
    "category_classification_basis": "1-min wind threshold mapping",
    "confidence_interval_knots": [70.0, 85.0]
  },
  "ground_truth_reference": {
    "available": true,
    "jtwc_1min_wind_knots": 88.0,
    "imd_3min_wind_knots": 85.0,
    "native_error_knots": -10.31,
    "comparability_flag": "DIRECTLY_COMPARABLE_JTWC"
  },
  "quality_flags": {
    "cross_sensor_shift": "NASA_GOES_TRAINED_TO_INSAT_EVALUATED",
    "sensor_channel_matched": true,
    "input_grid_resolution_km": 4.0
  },
  "status": "SUCCESS"
}
```

---

### 3.4 `POST /v1/forecast` (Module B Contract)
Generate forward trajectory and intensity forecasts across supported horizons (+6h, +12h, +24h).

**Request Schema:**
```json
{
  "storm_identifier": "BIPARJOY",
  "issue_time_utc": "2023-06-11T06:00:00Z",
  "agency": "IMD",
  "requested_horizons_hours": [6, 12, 24],
  "model_id": "constant_velocity_geodesic"
}
```
*Supported `model_id` values:*
- `constant_velocity_geodesic` (B1 Operational Baseline — always supported)
- `persistence_0` (B0 Persistence — stationary)
- `track_gru` (B2 Learned Recurrent)
- `hybrid_residual` (Physics-Guided Residual)

**Response Schema (`200 OK`):**
```json
{
  "forecast_id": "8f3767f4-d53b-4899-b13c-0e2410313cb1",
  "storm_identifier": "BIPARJOY",
  "issue_time_utc": "2023-06-11T06:00:00Z",
  "model_id": "constant_velocity_geodesic",
  "epistemic_status": "BASELINE",
  "origin_fix": {
    "latitude": 18.3,
    "longitude": 67.8,
    "wind_speed_knots": 90.0,
    "averaging_period": "3-min",
    "imd_category": "Extremely Severe Cyclonic Storm (ESCS)"
  },
  "motion_vector": {
    "speed_kmh": 14.8,
    "bearing_deg": 352.4,
    "derived_from_hours": 6.0
  },
  "forecast_points": [
    {
      "lead_time_hours": 6,
      "valid_time_utc": "2023-06-11T12:00:00Z",
      "predicted_latitude": 19.10,
      "predicted_longitude": 67.68,
      "predicted_wind_knots": 90.0,
      "averaging_period": "3-min",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 48.2,
      "epistemic_status": "BASELINE"
    },
    {
      "lead_time_hours": 12,
      "valid_time_utc": "2023-06-11T18:00:00Z",
      "predicted_latitude": 19.90,
      "predicted_longitude": 67.56,
      "predicted_wind_knots": 90.0,
      "averaging_period": "3-min",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 98.7,
      "epistemic_status": "BASELINE"
    },
    {
      "lead_time_hours": 24,
      "valid_time_utc": "2023-06-12T06:00:00Z",
      "predicted_latitude": 21.48,
      "predicted_longitude": 67.31,
      "predicted_wind_knots": 90.0,
      "averaging_period": "3-min",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 178.5,
      "epistemic_status": "BASELINE"
    }
  ],
  "status": "SUCCESS"
}
```

---

### 3.5 Evaluation & Hindsight Verification Schema
Used by the historical replay engine to reveal ex-post ground-truth outcomes strictly after forecast issuance.

```json
{
  "evaluation_mode": "RETROSPECTIVE_VERIFICATION",
  "evaluated_at_utc": "2026-11-15T03:30:00Z",
  "verification_agency": "IMD",
  "horizons": [
    {
      "lead_time_hours": 6,
      "valid_time_utc": "2023-06-11T12:00:00Z",
      "observed_latitude": 19.0,
      "observed_longitude": 67.7,
      "observed_wind_knots": 90.0,
      "observed_averaging_period": "3-min",
      "track_error_km": 11.4,
      "wind_error_knots": 0.0,
      "epistemic_status": "RETROSPECTIVE_VERIFICATION"
    },
    {
      "lead_time_hours": 12,
      "valid_time_utc": "2023-06-11T18:00:00Z",
      "observed_latitude": 19.7,
      "observed_longitude": 67.6,
      "observed_wind_knots": 90.0,
      "observed_averaging_period": "3-min",
      "track_error_km": 22.8,
      "wind_error_knots": 0.0,
      "epistemic_status": "RETROSPECTIVE_VERIFICATION"
    },
    {
      "lead_time_hours": 24,
      "valid_time_utc": "2023-06-12T06:00:00Z",
      "observed_latitude": 21.1,
      "observed_longitude": 67.3,
      "observed_wind_knots": 90.0,
      "observed_averaging_period": "3-min",
      "track_error_km": 42.3,
      "wind_error_knots": 0.0,
      "epistemic_status": "RETROSPECTIVE_VERIFICATION"
    }
  ]
}
```

---

## 4. Operational Guardrails & Acceptance Thresholds

1. **Gate G1 (November 18):**
   - Application boots via `start_vayumarg.ps1`.
   - Real cyclone (BIPARJOY or AMPHAN) selectable.
   - Historical observations load without leakage.
   - Authentic INSAT satellite crop renders on screen.
   - Baseline forecast (+6h, +12h, +24h) accessible and visually distinguishable from observations.
   - Transparent error handling when checkpoints or satellite assets are absent.

2. **Gate G2 (November 24):**
   - Accepted Module A and Module B adapter responses verified.
   - Complete end-to-end replay workflow demonstrable offline.
   - Ground truth never substituted for model predictions.
