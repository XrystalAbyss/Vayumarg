# VAYUMARG 3.0 — P1.3C INTENSITY COMPARABILITY & WIND AVERAGING STANDARDIZATION

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 6  
**Evaluator:** Principal Tropical Cyclone Research Scientist & Meteorological Verification Lead  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Meteorological Wind Averaging Discrepancy

A fundamental source of error and confusion in tropical cyclone intensity verification is the non-standardized comparison between differing temporal wind averaging conventions:

1. **JTWC / NHC Convention (USA)**: **1-minute maximum sustained surface wind** at $10\text{ m}$ elevation.
2. **IMD Convention (India / WMO Regional Specialized Meteorological Centre New Delhi)**: **3-minute maximum sustained surface wind** at $10\text{ m}$ elevation.
3. **WMO Global / BoM Convention**: **10-minute maximum sustained surface wind**.

### Mathematical Standardization Ratio ($R_{3/1}$)
Due to atmospheric boundary-layer turbulence and gust spectrum decay, longer averaging intervals yield systematically lower peak sustained winds:
$$V_{3\text{-min}} \approx R_{3/1} \times V_{1\text{-min}}$$

Following standard WMO (Harper et al., 2010; WMO-TD No. 1555) recommendations for tropical maritime boundary layers:
$$R_{3/1} \approx 0.88 \iff V_{1\text{-min}} \approx 1.136 \times V_{3\text{-min}}$$

**Mandatory Rule**: The `CycloneConvLSTM` model was trained on NASA/NOAA datasets calibrated against JTWC/NHC 1-minute sustained wind annotations. Comparing raw model output directly against IMD bulletins without applying the $0.88$ factor introduces an artificial $\approx 12\%$ baseline distortion.

---

## 2. Standardized Intensity Verification Results

### Table 1: Standardized Multi-Agency Intensity Verification ($T_4 = 03:00\text{ UTC}$)
```
+---------------------------------------------------------------------------------------------------------+
| CYCLONE EVENT     | MODEL RAW       | IMD GROUND TRUTH | JTWC GROUND TRUTH | STANDARDIZED EVALUATION     |
|                   | (1-min sustained| (3-min sustained)| (1-min sustained) | Space         Delta (Error) |
+-------------------+-----------------+------------------+-------------------+-----------------------------+
| BIPARJOY (2023)   | 77.69 kt        | 85.00 kt         | 88.00 kt          | 1-min (vs JTWC) -10.31 kt   |
|                   |                 |                  |                   | 3-min (vs IMD)  -16.63 kt   |
+-------------------+-----------------+------------------+-------------------+-----------------------------+
| AMPHAN (2020)     | 74.55 kt        | 95.00 kt         | 100.00 kt         | 1-min (vs JTWC) -25.45 kt   |
|                   |                 |                  |                   | 3-min (vs IMD)  -29.39 kt   |
+-------------------+-----------------+------------------+-------------------+-----------------------------+
```
*(Note: For 3-minute space, model equivalent is calculated as $V_{\text{model}} \times 0.88$: $68.37\text{ kt}$ for BIPARJOY, $65.61\text{ kt}$ for AMPHAN).*

---

## 3. Structural Defect in Intensity Regression Head

Analyzing both validation cases reveals a clear architectural limitation in the frozen `CycloneConvLSTM` intensity regression head:

1. **Climatological Mean Compression**:
   - For BIPARJOY (actual intensity $\sim 85-88\text{ kt}$), the model predicted $77.69\text{ kt}$.
   - For AMPHAN (actual intensity $\sim 95-100\text{ kt}$), the model predicted $74.55\text{ kt}$.
   - Despite AMPHAN having an overwhelmingly larger, colder convective shield and central dense overcast than BIPARJOY, the predicted intensity is actually **lower** ($74.55\text{ kt}$ vs $77.69\text{ kt}$).

2. **Root Cause Analysis**:
   - The auxiliary intensity head in `CycloneConvLSTM` averages features globally (`AdaptiveAvgPool2d((1, 1))`) and passes them through a 2-layer MLP trained with MSE loss.
   - Global average pooling strips away localized peak eyewall convection gradients.
   - When storms reach Extreme / Super Cyclonic categories ($>90\text{ kt}$), the regression head saturates near the training sample median ($70 - 78\text{ kt}$), displaying zero sensitivity to extreme pressure gradients.

3. **Operational Recommendation**:
   - In future VAYUMARG versions, intensity forecasting should be decoupled from the spatiotemporal frame generator and handled either by an ensemble Dvorak CNN with localized eye-eyewall annular attention or a physically constrained central pressure deficit module.
