# VAYUMARG 4.0 — Scientific Claim Corrections (Phase E2.2 Gate 4)

1. **Removed 0.93 / 0.95 Scalar Wind Conversion (`src/vayumarg/module_a/service.py`):**
   - Previously computed `wind_3min_min = predicted_wind_kt * 0.93` and `wind_3min_max = predicted_wind_kt * 0.95` and mapped the midpoint to an IMD operational category.
   - **Correction:** `imd_wind_range` is now `None` and `imd_operational_category` is `"NOT_COMPARABLE (1-min model output)"`. No universal scalar conversion is applied between 1-minute and 3-minute sustained winds.

2. **Removed Hardcoded `±8 kt` Satellite Confidence Intervals (`unified_v1.py`, `replay_service.py`):**
   - Previously returned `[raw_1min - 8.0, raw_1min + 8.0]` without empirical calibration.
   - **Correction:** `confidence_interval_knots` is now `None` with `confidence_interval_status: "UNAVAILABLE_UNCALIBRATED"`.

3. **Flagged Illustrative Track Uncertainty Radii (`trajectory_engine.py`):**
   - Hardcoded radii (`35/75/150 km`, `48/98/178 km`, `42/95/185 km`, `38/88/172 km`) are now explicitly tagged with `uncertainty_status: "ILLUSTRATIVE_HEURISTIC_UNVALIDATED"`.
