# Vayumarg 3.0 — P1.2C Baseline Model Definitions & Future Benchmark Standards

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Forecast Verification Engineering  
**Subject**: Frozen Benchmark Models and Mathematical Formulations  
**Status**: `BASELINE_DEFINITIONS_ESTABLISHED`  

---

## 1. Principles of Scientific Verification

To prevent false claims of predictive skill, every machine learning forecast must be benchmarked against standard, frozen meteorological baselines. A forecast model provides true scientific value only if it outperforms these simple baselines.

Crucially:
- All baselines must receive **strictly the same eligible input observations** available at or before forecast issue time ($t = 00:00\text{ UTC}$).
- **Zero Future Leakage**: No baseline or model may access any observation taken after issue time.
- **Zero Scoring Against Predictions**: Skill must never be evaluated against the model's own output or synthetic frames. Skill evaluation is completely deferred until an authentic future target observation is acquired.

---

## 2. Intensity Forecast Baselines

For a forecast issued at time $t$ predicting intensity at lead time $t + \Delta t$ ($\Delta t = 3\text{ hours}$):

### 2.1 Baseline 1: Last-Observation Intensity Persistence ($\hat{w}_{\text{pers}}$)
The physical persistence baseline assumes the cyclone intensity remains unchanged over the forecast lead time:
$$\hat{w}_{\text{pers}}(t + \Delta t) = w(t)$$
- Given $w(t = 00:00\text{ UTC}) = 85.0\text{ knots}$:
$$\hat{w}_{\text{pers}} = 85.0\text{ knots}$$

### 2.2 Baseline 2: Linear Trend Persistence ($\hat{w}_{\text{trend}}$)
The trend persistence baseline extrapolates the rate of intensity change observed over the preceding sampling interval $[t - \Delta t, t]$:
$$\Delta w_{\text{past}} = w(t) - w(t - \Delta t)$$
$$\hat{w}_{\text{trend}}(t + \Delta t) = w(t) + \Delta w_{\text{past}}$$
- Past observed intensities:
  - $w(t - \Delta t = 21:00\text{ UTC}) = 85.0\text{ knots}$
  - $w(t = 00:00\text{ UTC}) = 85.0\text{ knots}$
  - $\Delta w_{\text{past}} = 85.0 - 85.0 = 0.0\text{ knots}$
$$\hat{w}_{\text{trend}} = 85.0 + 0.0 = 85.0\text{ knots}$$

---

## 3. Spatial Image Forecast Baselines

For image prediction of next-frame raster $\hat{I}(t + \Delta t) \in \mathbb{R}^{64 \times 64}$:

### 3.1 Baseline 3: Frame Persistence ($\hat{I}_{\text{pers}}$)
The zero-motion frame persistence baseline assumes the storm cloud pattern and position remain stationary:
$$\hat{I}_{\text{pers}}(t + \Delta t) = I(t)$$
- Here, $I(t)$ is the normalized pre-standardization image representation of Frame 2 (23:58 UTC / 00:00 UTC) with pixel values bounded in $[0.0, 1.0]$.
- Mean pixel intensity: $0.5878$.

### 3.2 Baseline 4: Pre-Issue Kinematic Advection ($\hat{I}_{\text{adv}}$)
The kinematic advection baseline shifts the cloud pattern according to the storm center motion vector $\vec{v} = (\Delta \phi, \Delta \lambda)$ estimated strictly from preceding fixes:
- Position at $t - \Delta t$ (21:00 UTC): $(20.3^\circ\text{N}, 67.2^\circ\text{E})$
- Position at $t$ (00:00 UTC): $(20.6^\circ\text{N}, 67.0^\circ\text{E})$
- Observed motion vector:
  $$\Delta \phi = +0.3^\circ\text{N} \approx +33.3\text{ km}$$
  $$\Delta \lambda = -0.2^\circ\text{E} \approx -20.8\text{ km}$$
- Projecting this vector forward gives an extrapolated center of:
  $$\vec{x}_{\text{extrap}}(t + \Delta t) = (20.6 + 0.3, 67.0 - 0.2) = (20.9^\circ\text{N}, 66.8^\circ\text{E})$$
- The spatial raster is shifted accordingly using 2D translation without future information.

---

## 4. Summary of Pre-Registered Predictions for Issue Time 00:00 UTC

| Model / Baseline | Type | Predicted Wind Speed ($t+1$) | Next-Frame Pattern Representation |
|---|---|---|---|
| **ConvLSTM Checkpoint** | Neural Spatiotemporal | **`77.69 knots`** | Reconstructed decoder tensor (`[1, 64, 64]`, mean 0.568) |
| **Intensity Persistence** | Meteorological Baseline | **`85.00 knots`** | Not applicable |
| **Intensity Trend** | Kinematic Baseline | **`85.00 knots`** | Not applicable |
| **Frame Persistence** | Visual Baseline | Not applicable | Static copy of Frame 2 (`[1, 64, 64]`, mean 0.588) |
| **Pre-Issue Advection** | Spatial Shift Baseline | Not applicable | Frame 2 shifted by $(\Delta \phi = +0.3^\circ, \Delta \lambda = -0.2^\circ)$ |

*(Note: Actual comparative verification will occur only after acquisition of the authentic fourth observation in Milestone P1.2D.)*
