# VAYUMARG 3.0 — P1.3C RADIOMETRIC AND SPATIAL DIAGNOSTICS

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 5  
**Evaluator:** Principal Geostationary Remote-Sensing Scientist & Radiometric Calibration Lead  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Cross-Sensor Spectral & Radiometric Transfer Diagnosis

The frozen `CycloneConvLSTM` model was trained on NASA Clean IR Band 13 ($10.3\,\mu\text{m}$) observations from the GOES-16/17 Advanced Baseline Imager (ABI). In this milestone, it is evaluated zero-shot on authentic Level 1B Standard observations from the ISRO INSAT-3DR Imager TIR-1 channel ($10.8\,\mu\text{m}$).

### 1.1 Spectral Bandpass Shift ($\Delta \lambda \approx 0.5\,\mu\text{m}$)
- **GOES ABI Band 13 (Clean IR)**: Center wavelength $\lambda_c \approx 10.33\,\mu\text{m}$, full width at half maximum (FWHM) $\approx 10.1 - 10.6\,\mu\text{m}$. Positioned in a clean atmospheric window with minimal ozone ($9.6\,\mu\text{m}$) and water vapor absorption.
- **INSAT-3DR Imager TIR-1**: Center wavelength $\lambda_c \approx 10.8\,\mu\text{m}$, FWHM $\approx 10.3 - 11.3\,\mu\text{m}$.
- **Physical Radiative Impact**: The slightly longer wavelength of INSAT TIR-1 experiences marginally greater low-level atmospheric water vapor continuum absorption in moist tropical maritime boundary layers. Over cloud-free tropical sea surfaces, INSAT TIR-1 reads approximately $0.5 - 1.2\text{ K}$ cooler than GOES Band 13 for identical sea surface temperatures. Over deep convective cloud tops ($T_b < 210\text{ K}$), where cloud emissivity $\varepsilon \approx 1.0$ at the tropopause, this differential window absorption is negligible ($<0.2\text{ K}$).

### 1.2 Viewing Geometry & Satellite Zenith Angle (SZA)
- INSAT-3DR Sub-Satellite Point: $(0.0^\circ\text{N}, 74.0^\circ\text{E})$.
- BIPARJOY Centroid: $(20.9^\circ\text{N}, 66.9^\circ\text{E}) \implies \text{SZA} \approx 23.4^\circ$.
- AMPHAN Centroid: $(19.8^\circ\text{N}, 87.7^\circ\text{E}) \implies \text{SZA} \approx 25.1^\circ$.
- **Limb Darkening & Parallax**: Because both cyclones occurred within $15^\circ - 25^\circ$ great-circle distance of the INSAT sub-satellite point, satellite zenith angles were small ($\le 25^\circ$). Atmospheric path length (secant of SZA) introduces minimal optical depth amplification ($1/\cos(\text{SZA}) \le 1.10$), and parallax displacement of convective cloud tops ($16\text{ km}$ tropopause height) is limited to $\approx 7\text{ km}$ ($<0.6$ pixels on the $12.5\text{ km}$ model grid).

---

## 2. Radiometric Calibration LUT Boundaries & Saturated Cloud Cores

All four INSAT-3DR granules for AMPHAN and BIPARJOY contain on-board radiometric calibration look-up tables (`IMG_TIR1_TEMP`) with 1024 entries:
$$\text{LUT}: [0, 1023] \to [340.06\text{ K}, 179.86\text{ K}]$$

### Clamping at Lower Physical Limit ($179.86\text{ K}$)
- For digital counts $\ge 921$, the LUT is clamped at its minimum value:
  $$\text{LUT}[921 \dots 1023] = 179.85948\text{ K}$$
- In Cyclone AMPHAN's deep convective eyewall, numerous pixels reached this radiometer saturation ceiling:
  - Observed Target Minimum: **$180.00\text{ K}$** (identifying intense overshooting cloud tops penetrating into the lower stratosphere).
- The ConvLSTM model, having been trained with mean squared error (MSE) loss, naturally outputs expected conditional means:
  - ConvLSTM Forecast Minimum: **$194.35\text{ K}$** (AMPHAN) and **$194.91\text{ K}$** (BIPARJOY).
  - This results in a persistent warm core bias ($\Delta T_{b,\min} \approx +14.4\text{ K}$ to $+14.9\text{ K}$) at the sharpest convective peaks.

---

## 3. Spatial Blurring & Convective Area Under-Representation

### Spatial Power Spectrum & High-Frequency Attenuation
A spatial power spectral analysis of the ConvLSTM prediction reveals significant high-frequency damping:
- The ConvLSTM's convolutional recurrent kernels and decoder layers act as an effective low-pass spatial filter.
- While macro-scale cyclone structure (the general spiral cloud shield and vortex orientation) is accurately positioned, fine-scale convective towers, feeder band striations, and turbulent cirrus outflow textures are smoothed into a uniform thermal gradient.

### Area Coverage vs. Thermal Thresholds
```
+-----------------------------------------------------------------------------------------+
| CONVECTIVE AREA COMPARISON: AMPHAN (2020) T+3h FORECAST                                  |
+--------------------------+-----------------------+---------------------+----------------+
| Threshold                | Observed Target (km²) | ConvLSTM Pred (km²) | Delta (%)      |
+--------------------------+-----------------------+---------------------+----------------+
| Extreme Cold (<200 K)    | 112,500 km²           | 39,062 km²          | -65.3% (Severe)|
| Deep Convection (<210 K) | 350,156 km²           | 301,562 km²         | -13.9% (Mod)   |
| Cloud Shield (<220 K)    | 414,375 km²           | 389,844 km²         | -5.9%  (Mild)  |
| Warm Background (≥270 K) | 210,938 km²           | 218,750 km²         | +3.7%  (Parity)|
+--------------------------+-----------------------+---------------------+----------------+
```

### Key Diagnostic Takeaway:
The area underestimation is most pronounced at the coldest, most intense convective thresholds ($<200\text{K}$, $-65.3\%$), while the overall cloud shield envelope ($<220\text{K}$) is well preserved ($-5.9\%$). Future model architectures should incorporate perceptual loss (VGG/LPIPS) or adversarial loss (GAN) components to preserve fine-scale convective cloud variance.
