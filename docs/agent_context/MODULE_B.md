# Agent Context Pack: Module B (Track & Intensity Forecasting)

**Target Role:** Time-Series ML Meteorologist / Forecast Engineer  
**Domain:** Synoptic cyclone track forecasting & causal multi-horizon prediction  
**Workstream Boundary:** `feat/v3-p13f-module-b-forecast` (Worktree: `../Vayumarg-p13f`)  
**Core Authority:** [../active/SCIENTIFIC_STATUS.md](../active/SCIENTIFIC_STATUS.md) | [../models/MODEL_REGISTRY.md](../models/MODEL_REGISTRY.md)  

---

## 1. Domain Scope & Supported Horizons

Module B forecasts future cyclone center coordinates from historical best-track trajectories.

- **Supported Horizons:** **+6h, +12h, and +24h** only. Horizons beyond 24 hours (+48h, +72h) are **unsupported** by the forecast adapter.
- **Callable Interface:** `src/vayumarg/module_b/forecast_adapter.py` (`ForecastAdapter`)
- **Supported Models & Baselines:**
  1. `B0_PERSISTENCE`: Stationary position baseline.
  2. `B1_CONSTANT_MOTION`: Geodesic forward extrapolation. Strong physical baseline; statistically outperforms pure unconstrained GRU.
  3. `B2_LEARNED_GRU` (`models/vayumarg/track_gru_best.pt`, 141K params): Neural displacement predictor. Exhibits unconstrained drift (-14.7% to -32.6% skill vs Constant Motion).
  4. `TRACK_HYBRID_RESIDUAL` (`models/vayumarg/track_hybrid_residual_best.pt`, 18K params): Geodesic constant motion + bounded neural residual ($\tanh(\cdot) \times M_h$). Beats Constant Motion with +5.7% (+6h), +9.8% (+12h), +12.4% (+24h) skill (statistically significant).
- **Intensity Forecasting:** The hybrid model's wind head is **untrained** (MAE $40.39\text{ kt}$ at +6h). Persistence of intensity is the verified standard.
- **Unsupported Capabilities:** Module B does **not** output central pressure, category probability distributions, or CLIPER uncertainty ellipses.

---

## 2. Strict Scientific & Operational Constraints
- **Module Decoupling Invariant:** Module B does **not** import, condition on, or consume satellite nowcast grids or Module A outputs.
- **Agency Attribution:** Preserve native agency wind standards in track feeds: IMD fixes are 3-minute sustained wind; JTWC/IBTrACS fixes are 1-minute. Do not enforce a blanket 1-minute conversion across historical track inputs.
- **Anti-Leakage Shielding:** No observation with timestamp $t > t_{\text{issue}}$ may enter feature preparation.

---

## 3. Implementation Files & Tests
- Implementation: `src/vayumarg/module_b/forecast_adapter.py` (`ForecastAdapter`)
- Tests: `pytest tests/unit/test_module_b_forecast.py -v`
