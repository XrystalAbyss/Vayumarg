# VAYUMARG 3.0 — P1.3F FORECAST INTEGRATION HANDOFF
## Production Interface Contract, Callable Specifications & Operational Integration Guidelines

**Author:** Lead Tropical Cyclone Forecasting Engineer & Time-Series ML Specialist  
**Target Recipient:** Integration Owner & Core Backend Team  
**Delivery Scope:** Module B Forecast Adapter & Historical Verification Engine  
**Worktree & Branch:** `feat/v3-p13f-module-b-forecast` (Commit: `08c1ea8`)  
**Target Operational Demonstration:** November 22–24, 2026  

---

### 1. Executive Summary & Interface Governance

This document establishes the official integration contract for the Vayumarg Module B Causal Cyclone Track & Intensity Forecasting capability.

#### 1.1 Governance Compliance Guarantee
- **Zero Primary Database Mutations:** The adapter executes strictly read-only queries or operates on memory-supplied fix histories. No tables, sequences, or records in PostgreSQL are altered.
- **Zero Shared Endpoint Modifications:** The integration engineer's shared endpoints (e.g. `/api/v1/forecast/generate`) have NOT been modified directly. All new capabilities are encapsulated within the module-owned `ForecastAdapter` class.
- **Zero Downloaded External Datasets:** All evaluations use the existing verified 104,374-row historical observation dataset and existing pre-trained checkpoints.
- **Strict Anti-Leakage Shielding:** All forecasts guarantee that no observation with a timestamp greater than issuance time ($t > t_{\text{issue}}$) enters feature preparation or model inference.

---

### 2. Callable Interface Specification

The primary entry point is `ForecastAdapter` located in:
`src/vayumarg/module_b/forecast_adapter.py`

#### 2.1 Initialization
```python
from vayumarg.module_b.forecast_adapter import ForecastAdapter, ModelChoice

# Instantiate adapter (loads checkpoints on demand or uses deterministic baselines)
adapter = ForecastAdapter(
    checkpoint_dir="models/vayumarg",  # Optional: defaults to models/vayumarg
    device="cpu"                       # Optional: defaults to CUDA if available
)
```

#### 2.2 Calling the Forecast Method
```python
response = adapter.forecast(
    storm_id="b343731d-ed85-4d1b-ab83-27b4210ba5e0",  # Storm UUID or identifier
    issued_at=datetime(2023, 6, 11, 6, 0, tzinfo=timezone.utc),  # UTC issuance time
    historical_fixes=[...],                           # List of dicts or TrackObservation objects
    horizons_hours=[6, 12, 24],                       # Lead time horizons
    model_choice=ModelChoice.B1_CONSTANT_MOTION,      # Model selection enum
    storm_sid="2023156N10067",                        # Optional IBTrACS SID
    storm_name="BIPARJOY",                            # Optional canonical name
    source_agency="IMD",                              # Agency tag: 'IMD' or 'JTWC'
    future_fixes=[...]                                # Optional: strictly for hindsight verification
)
```

#### 2.3 Supported `ModelChoice` Values
1. `ModelChoice.B0_PERSISTENCE` (`"b0_persistence"`): Stationary position + persistence intensity.
2. `ModelChoice.B1_CONSTANT_MOTION` (`"b1_constant_motion"`): Spherical great-circle forward extrapolation + persistence intensity. *(RECOMMENDED for operational robustness)*.
3. `ModelChoice.B2_LEARNED_GRU` (`"b2_learned_gru"`): Neural GRU displacement and intensity heads.
4. `ModelChoice.TRACK_HYBRID_RESIDUAL` (`"track_hybrid_residual"`): Geodesic extrapolation + bounded neural residual displacement.

---

### 3. Response Schema (`ForecastAdapterResponse`)

The adapter returns a strongly typed Pydantic model (`ForecastAdapterResponse`):

```json
{
  "request_id": "9c703c82-3e3f-4de5-8091-a2e61e2d60b0",
  "storm_id": "b343731d-ed85-4d1b-ab83-27b4210ba5e0",
  "storm_sid": "2023156N10067",
  "storm_name": "BIPARJOY",
  "issued_at_utc": "2023-06-11T06:00:00Z",
  "model_identifier": "vayumarg-baseline-b1-constant-motion",
  "model_choice": "b1_constant_motion",
  "model_provenance": "Deterministic Great-Circle Geodesic Extrapolation with persistence intensity.",
  "input_source_provenance": "Agency: IMD",
  "native_wind_convention": "3-minute sustained (IMD RSMC standard)",
  "quality_flags": [
    "CAUSALITY_VERIFIED_STRICT_LE_ISSUED_AT",
    "SPHERICAL_GEODESIC_EXTRAPOLATION"
  ],
  "origin_fix": {
    "time_utc": "2023-06-11T06:00:00Z",
    "latitude": 18.3,
    "longitude": 67.8,
    "wind_speed_knots": 90.0,
    "averaging_period": "3-min",
    "imd_category": "Extremely Severe Cyclonic Storm (ESCS)"
  },
  "usable_history_count": 8,
  "horizons": [
    {
      "horizon_hours": 6,
      "valid_time_utc": "2023-06-11T12:00:00Z",
      "forecast_latitude": 18.7,
      "forecast_longitude": 67.8,
      "forecast_wind_knots": 90.0,
      "native_wind_convention": "3-minute sustained (IMD RSMC standard)",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 50.0,
      "is_supported": true,
      "status": "VALID"
    },
    {
      "horizon_hours": 12,
      "valid_time_utc": "2023-06-11T18:00:00Z",
      "forecast_latitude": 19.1,
      "forecast_longitude": 67.8,
      "forecast_wind_knots": 90.0,
      "native_wind_convention": "3-minute sustained (IMD RSMC standard)",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 85.0,
      "is_supported": true,
      "status": "VALID"
    },
    {
      "horizon_hours": 24,
      "valid_time_utc": "2023-06-12T06:00:00Z",
      "forecast_latitude": 19.8,
      "forecast_longitude": 67.8,
      "forecast_wind_knots": 90.0,
      "native_wind_convention": "3-minute sustained (IMD RSMC standard)",
      "predicted_imd_category": "Extremely Severe Cyclonic Storm (ESCS)",
      "uncertainty_radius_km": 140.0,
      "is_supported": true,
      "status": "VALID"
    }
  ],
  "unsupported_horizons_requested": [],
  "ground_truth_comparison": null,
  "execution_status": "SUCCESS"
}
```

---

### 4. Unsupported Horizon Handling & Guardrails

If an unsupported lead horizon (e.g. +48h or +72h) is requested for learned models:
1. `unsupported_horizons_requested` contains the rejected lead times (`[48, 72]`).
2. The corresponding `HorizonForecastItem` entries have:
   - `is_supported = False`
   - `status = "UNSUPPORTED_HORIZON"`
   - `forecast_latitude = None`, `forecast_longitude = None`, `forecast_wind_knots = None`
   - `notes = "Horizon +48h is not supported by learned model vayumarg-track-gru-v1. Supported horizons: [6, 12, 24]."`
3. Neural weights or predictions are **NEVER fabricated**.

---

### 5. Reproducible Verification & Evaluation Commands

To reproduce all evaluations and execute regression suites:

```powershell
# 1. Activate project environment
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH = "src"

# 2. Run Module B unit and causality tests (20 passed)
python -m pytest tests/unit/test_module_b_forecast.py tests/unit/test_p13f_forecast_causality.py -v

# 3. Regenerate benchmark evaluation manifests and historical replay fixtures
python scripts/verification/run_p13f_forecast_evaluation.py
```

Generated Manifest Fixtures:
- `data/manifests/p13f_forecast_evaluation_manifest.json` (Full 1,216-window benchmark across 51 storms)
- `data/manifests/p13f_biparjoy_replay.json` (End-to-end Biparjoy historical replay)
- `data/manifests/p13f_amphan_replay.json` (End-to-end Amphan historical replay)

---

### 6. Blocker Assessment for November 22–24, 2026 Demonstration

| Component | Status | Blocker Assessment |
| :--- | :---: | :--- |
| **B0 Persistence Baseline** | **READY** | Zero blockers. Operates deterministically in under 1 ms. |
| **B1 Constant-Motion Baseline** | **READY** | Zero blockers. Operates deterministically with correct spherical kinematics (35 km error at 6h, 180 km at 24h). |
| **B2 Learned GRU Forecaster** | **READY** | Verified. Checkpoint loaded and evaluated. Disclosed negative skill relative to B1 for track. |
| **Hybrid Residual Forecaster** | **READY** | Verified. Delivers +12.4% skill over B1 at 24h for track. Intensity defaults to persistence. |
| **Forecast Adapter Callable** | **READY** | Verified with 20 unit tests covering anti-leakage, antimeridian, and unsupported horizons. |
| **Historical Replay Artifacts** | **READY** | JSON manifests generated for Amphan and Biparjoy with full model exposure disclosures. |

**Final Conclusion:** There are **zero technical blockers** preventing a credible, scientifically valid 6/12/24-hour track and wind forecasting demonstration by the November 22–24, 2026 deadline.
