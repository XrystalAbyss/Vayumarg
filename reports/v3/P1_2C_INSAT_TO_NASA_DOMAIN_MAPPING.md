# Vayumarg 3.0 — P1.2C Radiometric-to-Image Domain Mapping Report

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Radiometric Cross-Domain Calibration  
**Subject**: INSAT-3DR Imager TIR-1 vs NASA Training Domain Spectral Transfer Analysis  
**Classification**: `DOMAIN_MAPPING_UNCERTAIN`  

---

## 1. Executive Summary

The frozen satellite vision models (`CycloneCNNRegressor` and `CycloneConvLSTM`) were trained on NASA-sourced tropical cyclone infrared imagery. In contrast, Vayumarg's authentic observational pipeline ingests native ISRO MOSDAC Level 1B standard products from INSAT-3DR.

This report evaluates the physical and statistical mapping between:
1. Native INSAT-3DR brightness temperatures ($T_b$ in Kelvin).
2. The grayscale visual encoding applied during training ($[0, 255]$ uint8).
3. The normalized $[0.0, 1.0]$ tensor representation.
4. The standardized $z$-score input distribution ($[-2.0, +2.5]$).

While empirical alignment is achieved using standard meteorological inversion `np.clip((310.0 - arr_k) / (310.0 - 180.0), 0.0, 1.0)`, systematic differences in sensor spectral response functions, sub-satellite view angles, and training dataset compositions prevent establishing an exact physical equivalence. Consequently, the transfer is classified under scientific governance as **`DOMAIN_MAPPING_UNCERTAIN`**.

---

## 2. Sensor & Spectral Domain Discrepancies

| Characteristic | NASA Training Dataset Domain | Authentic ISRO INSAT-3DR Pipeline |
|---|---|---|
| **Primary Sensors** | GOES-16/17 ABI, Himawari-8 AHI | INSAT-3DR IMAGER |
| **Spectral Channel** | Clean IR Band 13 ($\lambda_c \approx 10.3\ \mu\text{m}$) | TIR-1 Channel ($\lambda_c \approx 10.8\ \mu\text{m}$) |
| **Wavelength Offset ($\Delta \lambda$)** | Reference baseline | $\approx +0.5\ \mu\text{m}$ (higher atmospheric water vapor absorption) |
| **Sub-Satellite Longitude** | $75.2^\circ\text{W}$ (GOES-East), $140.7^\circ\text{E}$ (Himawari) | $74.0^\circ\text{E}$ (Geostationary over Indian Ocean) |
| **View Zenith Angle (VZA)** | Variable across Atlantic / East Pacific | Fixed high-zenith view over North Indian Ocean / Arabian Sea |
| **Calibration Basis** | On-orbit solar diffuser & blackbody | On-board blackbody calibration lookup tables (LUTs) |

---

## 3. Contrast Polarity & Statistical Distribution Audit

### 3.1 Polarity Verification
- **NASA Training Domain**: Grayscale values reflect the standard meteorological convention: **Cold-Cloud-Bright**. High, cold convective cloud tops (dense overcast / eyewall) have higher pixel intensities (mean $151.47 / 255 \approx 0.59$), while the warm surrounding ocean background is darker (mean $90.67 / 255 \approx 0.35$).
- **INSAT Mapping**: The linear mapping:
  $$\hat{I} = \text{clip}\left(\frac{310.0 - T_b}{130.0},\ 0.0,\ 1.0\right)$$
  maps $180\text{ K} \rightarrow 1.0$ (pure white) and $310\text{ K} \rightarrow 0.0$ (pure black), matching the cold-cloud-bright convention.

### 3.2 Empirical Distribution Comparison

| Distribution Metric | NASA Training Dataset ($N=150$ frames) | BIPARJOY INSAT Mapped ($N=3$ frames) | P1.2B Unstandardized Formula |
|---|---|---|---|
| **Mean Value** | `0.3493` | `0.5895` | `0.2572` |
| **Standard Deviation** | `0.2117` | `0.2640` | `0.2206` |
| **5th Percentile ($p_5$)** | `0.0824` | `0.1584` | `0.0000` |
| **25th Percentile ($p_{25}$)** | `0.1725` | `0.3679` | `0.0107` |
| **50th Percentile (Median)** | `0.3059` | `0.5791` | `0.2480` |
| **75th Percentile ($p_{75}$)** | `0.5020` | `0.8346` | `0.4441` |
| **95th Percentile ($p_{95}$)** | `0.7490` | `1.0000` | `0.6386` |

**Statistical Insight**: The higher mean and median in the BIPARJOY sample ($0.5895$ vs $0.3493$) is meteorologically consistent: Cyclone BIPARJOY at 18:00–00:00 UTC was an active Very Severe Cyclonic Storm (VSCS, 85 knots) with an expansive, thick central dense overcast (CDO) filling most of the 800 km crop box, whereas the NASA training corpus contains hundreds of small, weak tropical depressions ($<28$ kt) dominated by dark ocean background.

---

## 4. Scientific Conclusion & Governance Classification

While the mathematical interface executes cleanly, the absence of sensor-to-sensor inter-calibration functions (e.g. GSICS hyperspectral AIRS/IASI transfer tables) means that brightness temperature transfers carry inherent cross-sensor uncertainty.

**Classification**: **`DOMAIN_MAPPING_UNCERTAIN`**  
Model predictions on authentic INSAT rasters must be interpreted as **cross-domain exploratory transfers**, not verified operational guidance.
