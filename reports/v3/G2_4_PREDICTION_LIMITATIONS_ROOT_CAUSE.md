# VAYUMARG 3.0 — G2.4 Technical Root-Cause Analysis of Prediction Limitations

**Audit Date:** {time.strftime("%Y-%m-%d", time.gmtime())}  
**Auditor Role:** Independent ML Research Auditor, Satellite Remote-Sensing & NWP Specialist  

---

## 1. Module A: Satellite Intensity Estimation Limitations

### A.1 Sensor-Domain Spectral Shift ($\Delta \lambda \approx 0.5\ \mu\text{m}$)
- **Pretraining Sensor:** NOAA GOES-16/17 Advanced Baseline Imager (ABI) Band 13 Clean IR, centered at $10.3\ \mu\text{m}$ (bandwidth $10.1 - 10.6\ \mu\text{m}$).
- **Evaluation Sensor:** ISRO MOSDAC INSAT-3DR/3DS Imager TIR-1, centered at $10.8\ \mu\text{m}$ (bandwidth $10.3 - 11.3\ \mu\text{m}$).
- **Physical Consequence:** Atmospheric transmissivity, tropospheric water vapor continuum absorption, and aerosol extinction differ systematically between $10.3\ \mu\text{m}$ and $10.8\ \mu\text{m}$. Brightness temperatures of identical convective cloud systems differ by $1.5 - 3.5\text{ K}$ across these bands.

### A.2 Radiometric Calibration Saturation Floor ($179.86\text{ K}$)
- The ISRO MOSDAC Level 1B radiometer lookup tables enforce a strict lower temperature floor at $179.86\text{ K}$.
- In mature Super Cyclones (e.g. Amphan, Fani), vigorous convective overshooting tops often reach $170 - 175\text{ K}$.
- INSAT TIR-1 clips all pixels colder than $179.86\text{ K}$ into a completely flat plateau, destroying spatial texture, eye-wall gradients, and central cold cover contrast that the ResNet-18 filters rely upon.

### A.3 Spatial Resolution & MTF Mismatch
- GOES ABI Clean IR has a spatial resolution of $2.0\text{ km}$ at subsatellite nadir.
- INSAT-3DR TIR-1 has a spatial resolution of $4.0\text{ km}$ at subsatellite nadir.
- A $4\text{ km}$ sensor area integrates over $4\times$ the ground area of a $2\text{ km}$ pixel, smoothing sharp temperature gradients at the eyewall-cloud boundary.

### A.4 Training Set Imbalance & Regression Loss Saturation
- The NASA GOES training dataset has a mean intensity of $52.56\text{ kt}$ with standard deviation $27.18\text{ kt}$. Only a minuscule fraction of samples exceed $100\text{ kt}$.
- The Smooth L1 (Huber) regression loss with $\beta = 1.0$ penalizes large extreme predictions, causing the continuous regression head to become highly conservative and plateau at $75 - 80\text{ kt}$.
- Consequently, on Super Cyclone Fani ($135\text{ kt}$ JTWC), the model predicts only $55.7\text{ kt}$ (an error of $-79.3\text{ kt}$).

### A.5 Dual-Head Inconsistency
- The classification head with 6 categorical bins classifies Amphan and Biparjoy as Category 5 ($\ge 90\text{ kt}$) with $55-66\%$ confidence.
- Simultaneously, the continuous regression head outputs $76-80\text{ kt}$ (which belongs to Category 4).
- This discrepancy arises because cross-entropy loss preserves ordinal ranking through non-linear softmax separation, whereas Huber loss shrinks continuous outputs toward the dataset prior mean ($52.6\text{ kt}$).

---

## 2. Module B: Trajectory Prediction Limitations

### B.1 Absence of Synoptic Environmental Steering
- The Track GRU input vector has dimension $(8, 10)$, consisting exclusively of:
  - Coordinate positions ($\text{lat}, \text{lon}$)
  - Kinematic displacement vectors ($\Delta x, \Delta y$)
  - Translation speed and bearing ($\sin \theta, \cos \theta$)
  - Intensity and intensity trend ($\text{wind}, \Delta\text{wind}$)
  - Progression index
- **Zero Synoptic Predictors:** The model receives no information regarding:
  - $500\text{ hPa}$ geopotential height fields
  - Deep-layer ($850 - 200\text{ hPa}$) environmental vertical wind shear
  - Location and orientation of the subtropical anticyclonic ridge
  - Sea surface temperatures or ocean heat content
- Without environmental steering flow, pure recurrent networks act as statistical inertial extrapolators.

### B.2 Recurvature Failure Mode
- During recurvature events (e.g. Cyclone Biparjoy June 10-12, 2023), tropical cyclones slow down to a quasi-stationary drift ($< 5\text{ km/h}$) before sharply accelerating northward or northeastward.
- Because the GRU relies heavily on recent 24-hour displacement history, it under-shoots forward speed or projects continuation along earlier headings, predicting premature landfall near Karachi rather than Saurashtra.
- The Physics-Guided Hybrid model (B3) resolves this by clipping unconstrained deviations to a bounded envelope ($\pm 35\text{ km}$ via $\tanh$), cutting along-track error from $64.2\text{ km}$ to $18.6\text{ km}$.

### B.3 Horizon Error Compounding
- Track errors grow non-linearly with forecast lead time:
  - $+6\text{h}$: $42.2\text{ km}$ (GRU) / $41.3\text{ km}$ (Hybrid) / $35.3\text{ km}$ (Geodesic)
  - $+12\text{h}$: $89.8\text{ km}$ (GRU) / $80.6\text{ km}$ (Hybrid) / $78.3\text{ km}$ (Geodesic)
  - $+24\text{h}$: $239.3\text{ km}$ (GRU) / $158.1\text{ km}$ (Hybrid) / $180.5\text{ km}$ (Geodesic)
- Note that at $+6\text{h}$ and $+12\text{h}$, the simple constant-velocity Geodesic baseline actually outperforms the pure GRU! Only when combined in the hybrid formulation does neural correction yield positive skill ($+12.4\%$ vs Geodesic, $+34.0\%$ vs pure GRU at $+24\text{h}$).
- The operational forecast horizon must strictly terminate at $+24\text{h}$. Extrapolations beyond $+24\text{h}$ without synoptic NWP fields are scientifically unsupportable.
