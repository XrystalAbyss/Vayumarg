# VAYUMARG 3.0 — P1.3F CAUSAL BASELINE VALIDATION
## Mathematical Specification, Causality Enforcement, Geodesic Mechanics & Baseline Verification

**Author:** Lead Tropical Cyclone Forecasting Engineer & Time-Series ML Specialist  
**Evaluation Scope:** Module B Prototype Track & Intensity Baseline Subsystem  
**Target Date:** November 15, 2026  
**Reference Baseline Commit:** `08c1ea8` (Worktree: `feat/v3-p13f-module-b-forecast`)  

---

### 1. The Three Mandatory Forecast Approaches

To ensure rigorous meteorological benchmarking, three independent modeling paradigms were implemented and evaluated across identical forecast issuance cases:

```
+--------------------------------------------------------------------------------------------------+
|                                    INPUT DATA (t <= t_issue)                                     |
+--------------------------------------------------------------------------------------------------+
                                                 |
         +---------------------------------------+---------------------------------------+
         |                                       |                                       |
         v                                       v                                       v
+-------------------+                 +---------------------+                 +--------------------+
|  B0: Persistence  |                 | B1: Constant Motion |                 |    B2: Learned     |
|                   |                 |     Geodesic        |                 |   Track GRU /      |
| Lat(t+h) = Lat(t) |                 | Speed, bearing from |                 |      Hybrid        |
| Lon(t+h) = Lon(t) |                 | fixes at t-dt & t;  |                 | Recurrent feature  |
| Wind(t+h)= Wind(t)|                 | project along great |                 | sequence ->        |
| Zero displacement |                 | circle arc.         |                 | Displacement head  |
+-------------------+                 +---------------------+                 +--------------------+
```

#### 1.1 Baseline B0: Stationary & Intensity Persistence
- **Track Formulation:** The future center position at all horizons remains frozen at the latest known observation coordinate:
  $$\hat{\phi}_{t+h} = \phi_t, \quad \hat{\lambda}_{t+h} = \lambda_t \quad \forall h \in \{6, 12, 24\}$$
- **Intensity Formulation:** The future sustained wind speed remains equal to the latest reported wind fix:
  $$\hat{W}_{t+h} = W_t \quad \forall h \in \{6, 12, 24\}$$
- **Meteorological Role:** Standard reference zero-skill baseline. Any operational forecast model that fails to outperform B0 has negative practical utility.

#### 1.2 Baseline B1: Constant-Motion Geodesic Extrapolation
- **Translational Motion Estimation:** Derived exclusively from the two most recent valid historical fixes at or before issuance time ($t_{\text{prev}}$ and $t_{\text{curr}} \le t_{\text{issue}}$):
  $$\Delta t = \frac{t_{\text{curr}} - t_{\text{prev}}}{3600} \text{ hours}$$
  $$d_{\text{hist}} = \text{GreatCircle}(\phi_{\text{prev}}, \lambda_{\text{prev}}, \phi_{\text{curr}}, \lambda_{\text{curr}}) \text{ km}$$
  $$V_{\text{trans}} = \frac{d_{\text{hist}}}{\Delta t} \text{ km/h}$$
  $$\theta_{\text{bearing}} = \text{Bearing}(\phi_{\text{prev}}, \lambda_{\text{prev}}, \phi_{\text{curr}}, \lambda_{\text{curr}}) \text{ degrees}$$
- **Forward Extrapolation:** Forward position at lead time $h$ is projected along the true great-circle arc:
  $$d_{\text{proj}}(h) = V_{\text{trans}} \times h \text{ km}$$
  $$(\hat{\phi}_{t+h}, \hat{\lambda}_{t+h}) = \text{DestinationPoint}(\phi_{\text{curr}}, \lambda_{\text{curr}}, \theta_{\text{bearing}}, d_{\text{proj}}(h))$$
- **Intensity Formulation:** Retains persistence intensity ($\hat{W}_{t+h} = W_t$) or applies a bounded damped trend:
  $$\Delta W = \frac{W_{\text{curr}} - W_{\text{prev}}}{\Delta t}$$
  $$\hat{W}_{t+h} = \text{clamp}\left(W_{\text{curr}} + \Delta W \cdot h \cdot \max\left(0, 1 - \frac{h}{36}\right), 15.0, 185.0\right)$$

#### 1.3 Baseline B2: Learned Recurrent Models
- **Pure GRU (`track_gru_best.pt`):** Consumes an 8-step sequence of historical fixes ($t-21\text{h}$ to $t$). Predicts relative Cartesian displacements $(\Delta x_h, \Delta y_h)$ and future wind $\hat{W}_h$ for $h \in \{6, 12, 24\}$.
- **Hybrid Forecaster (`track_hybrid_residual_best.pt`):** Anchors the prediction to the geodesic baseline $B1$ and uses a bounded neural residual:
  $$\hat{\mathbf{r}}_{t+h} = \mathbf{r}_{\text{geodesic}}(h) + \tanh(\text{Head}_h(\mathbf{c})) \odot \mathbf{M}_h$$
  where $\mathbf{M}_6 = [45, 45]$ km, $\mathbf{M}_{12} = [90, 90]$ km, $\mathbf{M}_{24} = [200, 200]$ km.

---

### 2. Spherical Geodesic Mathematics & Antimeridian Handling

All spatial distances and forward projections are computed using spherical trigonometry assuming a mean Earth radius $R = 6,371.0$ km.

#### 2.1 Great-Circle Distance (Haversine Formula)
$$\Delta \phi = \phi_2 - \phi_1, \quad \Delta \lambda = (\lambda_2 - \lambda_1 + \pi) \pmod{2\pi} - \pi$$
$$a = \sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)$$
$$c = 2 \arctan2\left(\sqrt{a}, \sqrt{1 - a}\right)$$
$$d = R \cdot c$$

#### 2.2 Initial Compass Bearing
$$y = \sin(\Delta \lambda) \cos(\phi_2)$$
$$x = \cos(\phi_1)\sin(\phi_2) - \sin(\phi_1)\cos(\phi_2)\cos(\Delta \lambda)$$
$$\theta = (\text{degrees}(\arctan2(y, x)) + 360) \pmod{360}$$

#### 2.3 Great-Circle Destination Point
Given starting fix $(\phi_1, \lambda_1)$, initial bearing $\theta$, and angular distance $\delta = d / R$:
$$\phi_2 = \arcsin\left(\sin(\phi_1)\cos(\delta) + \cos(\phi_1)\sin(\delta)\cos(\theta)\right)$$
$$\lambda_2 = \lambda_1 + \arctan2\left(\sin(\theta)\sin(\delta)\cos(\phi_1), \cos(\delta) - \sin(\phi_1)\sin(\phi_2)\right)$$
$$\lambda_2 = (\text{degrees}(\lambda_2) + 540) \pmod{360} - 180$$

> [!NOTE]
> The longitude normalization formula $((\text{lon} + 540) \pmod{360} - 180)$ correctly wraps coordinates across the antimeridian (e.g., from $+179^\circ$ to $-179^\circ$), preventing erroneous westward circumference loops.

---

### 3. Forecast-Time Causality Principles & Anti-Leakage Shielding

Every forecast generated by Module B strictly enforces five core causality principles:

1. **Temporal Cutoff Strict Inequality ($t_{\text{obs}} \le t_{\text{issue}}$):**
   - The query filters observations strictly prior to or equal to issuance time.
   - Any track point with timestamp $t_{\text{obs}} > t_{\text{issue}}$ is immediately dropped during pre-processing and never converted into model features.
2. **Anti-Leakage Verification:**
   - Automated tests deliberately inject synthetic future points with aberrant coordinates (e.g., latitude $45^\circ$, wind $250$ kt) at $t+1\text{h}$, $t+6\text{h}$, etc.
   - The forecast output is verified to be bitwise identical before and after future injection, proving that future data cannot leak into the inference graph.
3. **Observation Cadence & Recency Guard:**
   - A forecast requires at least 2 usable fixes prior to issuance time. If fewer than 2 fixes exist, the adapter returns `ForecastStatus.UNAVAILABLE` rather than extrapolating blindly.
   - If the most recent usable fix is older than 24 hours relative to $t_{\text{issue}}$, the system flags the issue as stale and rejects execution.
4. **Separation of Forecast Generation and Hindsight Verification:**
   - Forecast prediction functions produce only `ForecastHorizonPoint` objects.
   - Ground-truth comparison is handled in a completely segregated data structure (`GroundTruthVerificationItem`) that is populated only when future fixes are explicitly provided for post-facto verification.
5. **Retrospective Best-Track vs. Real-Time Operational Labeling:**
   - Retrospective IBTrACS/IMD best tracks represent post-season re-analyses rather than operational real-time bulletins.
   - All evaluation outputs generated from historical best tracks are formally labeled:
     `"Retrospective best tracks serve as simulated real-time inputs. Does not reflect real-time operational fix noise."`

---

### 4. Preservation of Native Wind Standards

In tropical cyclone forecasting, different meteorological centers use different sustained wind averaging intervals:
- **IMD (India Meteorological Department / RSMC New Delhi):** 3-minute sustained wind.
- **JTWC (Joint Typhoon Warning Center) / NHC:** 1-minute sustained wind.
- **WMO Standard:** 10-minute sustained wind.

According to WMO Technical Document No. 560, the theoretical conversion factors are:
$$V_{\text{10-min}} \approx 0.88 \times V_{\text{1-min}}$$
$$V_{\text{3-min}} \approx 0.88 \times V_{\text{1-min}}$$

To prevent artificial skill Inflation or deflation, **the forecast adapter does not apply implicit wind conversion factors**. The adapter preserves the source agency's native averaging period and tags the output with `native_wind_convention`:
- For IMD inputs: `"3-minute sustained (IMD RSMC standard)"`
- For JTWC inputs: `"1-minute sustained (JTWC / ATCF standard)"`

---

### 5. Automated Test Suite Execution Summary

Twenty comprehensive unit and regression tests were executed across the test suite (`tests/unit/test_module_b_forecast.py` and `tests/unit/test_p13f_forecast_causality.py`).

| Test Case | Module | Result | Validation Focus |
| :--- | :--- | :--- | :--- |
| `test_classify_imd_category` | `forecast_engine` | **PASSED** | Official IMD wind speed thresholds (D, DD, CS, SCS, VSCS, ESCS, SuCS) |
| `test_great_circle_distance_and_bearing_equator` | `forecast_engine` | **PASSED** | 111.19 km/deg along Equator; cardinal compass bearings (0°, 90°, 180°, 270°) |
| `test_longitude_wrap_distance_and_bearing` | `forecast_engine` | **PASSED** | Antimeridian distance (+179° to -179° = 222.39 km) and forward projection |
| `test_zero_displacement_stationary_storm` | `forecast_engine` | **PASSED** | Stationary cyclone handling (zero speed, zero bearing, invariant coordinates) |
| `test_irregular_observation_intervals` | `forecast_engine` | **PASSED** | Non-standard elapsed times (1.5h, 4.5h) velocity calculation |
| `test_missing_and_nonfinite_coordinates_filtered` | `forecast_engine` | **PASSED** | Robust rejection of NaN, Inf, None, and out-of-range latitude (>90°) |
| `test_insufficient_history_returns_unavailable` | `forecast_engine` | **PASSED** | Rejection when < 2 valid fixes exist without inventing tracks |
| `test_distant_fix_recency_rejection` | `forecast_engine` | **PASSED** | Rejection when latest fix is > 24 hours prior to issuance time |
| `test_wind_averaging_period_and_intensity_baselines` | `forecast_engine` | **PASSED** | Preservation of 3-min vs 1-min wind averaging; persistence intensity |
| `test_hindsight_verification_geodesic_error` | `forecast_engine` | **PASSED** | Post-facto verification error calculation without predictive leakage |
| `test_geojson_coordinate_ordering_rfc7946` | `forecast_engine` | **PASSED** | RFC 7946 compliance ([longitude, latitude] ordering) |
| `test_anti_leakage_strict_filtering` | `forecast_adapter` | **PASSED** | Strict temporal inequality ($t_{\text{obs}} \le t_{\text{issue}}$) |
| `test_antimeridian_longitude_wrapping` | `forecast_adapter` | **PASSED** | Adapter antimeridian distance and destination projection |
| `test_adapter_b0_persistence` | `forecast_adapter` | **PASSED** | Baseline B0 output: identical coordinates and wind across 6h, 12h, 24h |
| `test_adapter_b1_constant_motion` | `forecast_adapter` | **PASSED** | Baseline B1 output: forward extrapolation along geodesic trajectory |
| `test_adapter_b2_learned_gru` | `forecast_adapter` | **PASSED** | Baseline B2 output: valid displacement and intensity predictions |
| `test_adapter_hybrid_residual` | `forecast_adapter` | **PASSED** | Hybrid output: geodesic base + bounded residual displacement |
| `test_adapter_unsupported_horizon_rejection` | `forecast_adapter` | **PASSED** | Explicit rejection of 48h/72h without weight fabrication |
| `test_hindsight_ground_truth_segregation` | `forecast_adapter` | **PASSED** | Zero ground truth leakage into forecast horizons |
| `test_native_wind_convention_preservation` | `forecast_adapter` | **PASSED** | Correct tagging of IMD 3-min vs JTWC 1-min standards |

**Total Suite Result:** 20 passed, 0 failed in 11.88s.
