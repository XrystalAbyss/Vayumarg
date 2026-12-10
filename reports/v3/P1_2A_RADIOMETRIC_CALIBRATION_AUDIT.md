# Vayumarg 3.0 — P1.2A Radiometric Calibration & Sensor Audit

**Status**: AUDITED & VERIFIED  
**Date**: November 2026  
**Auditor**: INSAT Radiometric Calibration Engineer & Scientific ML Dataset Architect  
**Modules Audited**: `src/vayumarg/satellite/crop_engine.py`, `src/vayumarg/satellite/mosdac_adapter.py`

---

## 1. Executive Summary

ISRO SAC MOSDAC INSAT-3DR Level 1B data archives optical and infrared radiometer measurements in 10-bit digital counts ($0..1023$). Authentic physical evaluation requires converting these raw detector counts to Spectral Radiance ($\text{mW}\cdot\text{m}^{-2}\cdot\text{sr}^{-1}\cdot\text{cm}$) and Brightness Temperature ($T_b$ in Kelvin) using spacecraft-calibrated lookup tables (LUTs).

This audit verifies the radiometric calibration pipeline, bounds clamping behavior, and documents a physical bit-level decompression failure in the TAUKTAE granule.

---

## 2. Sensor & Radiometric Calibration Architecture

### 2.1 Optical & Infrared Channels Audited
The INSAT-3DR Imager provides six spectral bands. Four thermal and infrared channels are processed by the Vayumarg Multi-Channel Engine:

1. **Thermal Infrared 1 (TIR-1, $10.8\text{ }\mu\text{m}$)**: Native resolution $4.0\text{ km}$, full-disk shape $2816 \times 2816$. Primary window for cloud-top temperature and deep convective core tracking.
2. **Thermal Infrared 2 (TIR-2, $12.0\text{ }\mu\text{m}$)**: Native resolution $4.0\text{ km}$, full-disk shape $2816 \times 2816$. Secondary window; split-window difference ($\Delta T = T_{\text{TIR1}} - T_{\text{TIR2}}$) measures optical depth and moisture.
3. **Water Vapor (WV, $6.8\text{ }\mu\text{m}$)**: Native resolution $8.0\text{ km}$, full-disk shape $1408 \times 1408$. Measures upper-tropospheric humidity and environmental shear.
4. **Mid-Infrared (MIR, $3.9\text{ }\mu\text{m}$)**: Native resolution $4.0\text{ km}$, full-disk shape $2816 \times 2816$. Resolves nighttime cloud structure and fires without solar contamination.

### 2.2 LUT Ingestion & Count Mapping
- **Digital Count Range**: $0$ to $1023$ ($10\text{ bits}$).
- **Fill Value**: $1023$ denotes off-earth space pixels, missing scanlines, or detector saturation.
- **Conversion Equation**: $T_b(r, c) = \text{LUT}_{\text{TEMP}}[\text{counts}(r, c)]$.
- **Lower LUT Boundary & Clamping**:
  - For counts $\ge 921$, detector response reaches the cryogenic noise floor.
  - The minimum calibratable temperature in the ISRO LUT is clamped at $179.86\text{ K}$ ($-93.29^\circ\text{C}$).
  - Any raw counts exceeding count $920$ map to this floor value.
  - In FANI's violent central convective ring, $2.31\%$ of TIR-1 pixels and $1.85\%$ of TIR-2 pixels reach this physical clamp. The pipeline correctly flags these in `clamped_mask` without corrupting physical continuity.

---

## 3. Forensic Analysis of TAUKTAE LUT Decompression Failure

During the audit of `3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`, reading the radiometric calibration table `IMG_TIR1_TEMP` failed with:
```
OSError: Can't synchronously read data (filter returned failure during read)
```

### 3.1 Bit-Level Root Cause Investigation
Low-level chunk analysis revealed:
1. **Byte Offset**: The compressed HDF5 chunk header begins at byte offset `38,386,733`.
2. **Compression Filter**: GZIP / Deflate filter (HDF5 Filter ID 1).
3. **Decompression Error**: `zlib.error: Error -3 while decompressing data: incorrect data check`.
4. **Conclusion**: The specific HDF5 chunk storing the TIR-1 temperature calibration array in this local file suffered bit-rot or an incomplete download during archive collection in 2021.

### 3.2 Sister-Granule Cross-Calibration Assessment
An investigation was performed to determine whether an adjacent INSAT-3DR calibration table (e.g. from the FANI granule or 2020 AMPHAN) could be substituted:
- **Orbital Thermal Drift**: INSAT-3DR experiences seasonal and diurnal thermal fluctuations in its geostationary slot.
- **LUT Divergence**: Comparing `IMG_TIR1_TEMP` across different INSAT-3DR granules revealed a mean absolute difference of $0.49\text{ K}$, with maximum deviations exceeding $2.8\text{ K}$ in cold cloud-top regions ($<200\text{ K}$).
- **Scientific Audit Decision**: Substituting an uncalibrated sister-satellite LUT violates scientific reproducibility and falsifies physical observation records.
- In accordance with Vayumarg research governance rules, TAUKTAE is classified as **`BLOCKED_CALIBRATION (SOURCE CORRUPTION)`** rather than patched with artificial or transferred LUT data.
