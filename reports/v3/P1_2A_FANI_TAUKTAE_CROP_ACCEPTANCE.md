# Vayumarg 3.0 — P1.2A FANI & TAUKTAE Crop Acceptance Audit

**Status**: COMPLETED & AUDITED  
**Date**: November 2026  
**Auditor**: Independent Satellite Remote-Sensing QA Lead & Geospatial Data Engineer  
**Output Directory**: `data/processed/satellite/crops/`

---

## 1. Executive Summary

Under milestone P1.2A, the Vayumarg Multi-Channel Crop Engine was evaluated on authentic ISRO MOSDAC INSAT-3DR Level 1B observations for Cyclone FANI (2019) and Cyclone TAUKTAE (2021).

Cyclone FANI was processed with 100% radiometric, geometric, and quality compliance. Cyclone TAUKTAE was determined to be physically blocked by low-level GZIP/zlib decompression corruption in its internal temperature lookup table.

---

## 2. Cyclone FANI Crop Package Acceptance

### 2.1 File & Provenance Identification
- **Artifact Path**: `data/processed/satellite/crops/FANI_20190502_2358_MULTICHANNEL.h5`
- **File Size**: `720,860 bytes` (703.96 KiB)
- **Cryptographic SHA-256**: `f3221a5147b9c87f75d2877b2d88b003cb2aae178664d5ee9f98a74f3fdab5f9`
- **Source Granule**: `data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5`
- **Source Granule SHA-256**: `5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc`
- **Storm Association**: Cyclone FANI (`d2b46c7f-a796-4d73-9bd8-6b52430ad4d0`, IBTrACS SID `2019116N02090`)
- **Center Fix**: $19.1^\circ\text{N}, 85.5^\circ\text{E}$ (IMD Best Track at `2019-05-03 00:00 UTC`)
- **Spatial Extent**: $800.0 \times 800.0\text{ km}$ ($201 \times 201\text{ pixels}$ at $4.0\text{ km/pixel}$)

### 2.2 Quality & Multi-Channel Spectral Statistics

| Channel | Band | Native Shape | Coreg Shape | Min $T_b$ (K) | Max $T_b$ (K) | Mean $T_b$ (K) | Std $T_b$ (K) | Center $T_b$ (K) | Clamped Ratio | Valid Ratio | Resampling |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TIR-1** | $10.8\text{ }\mu\text{m}$ | $(201, 201)$ | $(201, 201)$ | $179.86$ | $292.58$ | $228.33$ | $29.99$ | $199.98$ | $2.31\%$ | $100.0\%$ | None (Native $4\text{ km}$) |
| **TIR-2** | $12.0\text{ }\mu\text{m}$ | $(201, 201)$ | $(201, 201)$ | $179.93$ | $288.75$ | $225.76$ | $28.50$ | $197.15$ | $1.85\%$ | $100.0\%$ | None (Native $4\text{ km}$) |
| **WV** | $6.8\text{ }\mu\text{m}$ | $(101, 101)$ | $(201, 201)$ | $196.70$ | $245.78$ | $224.39$ | $12.27$ | $215.99$ | $0.00\%$ | $100.0\%$ | Bilinear ($8\text{ km} \rightarrow 4\text{ km}$) |
| **MIR** | $3.9\text{ }\mu\text{m}$ | $(201, 201)$ | $(201, 201)$ | $179.69$ | $300.33$ | $255.51$ | $21.95$ | $249.55$ | $1.72\%$ | $100.0\%$ | None (Native $4\text{ km}$) |

- **Combined Valid Pixel Ratio**: **`1.0000` ($100.0\%$ valid pixels)**.
- **Edge Off-Disk Ratio**: **`0.0000` ($0.0\%$ fill)**.
- **`is_fully_on_disk`**: **`True`**.

---

## 3. Cyclone TAUKTAE Crop Evaluation & Blocker Diagnosis

### 3.1 Status
- **Acceptance Verdict**: **`BLOCKED_CALIBRATION (SOURCE CORRUPTION)`**
- **Source Granule**: `data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`
- **File Size**: `301,621,093 bytes`
- **SHA-256**: `7ff7aefedf27576d1f5a837bbe85113f2a28f4c79d93a571a005e4a06c1e0ac4`

### 3.2 Granule Forensic Findings
1. **Raw Counts Accessible**: Raw detector arrays (`IMG_TIR1`, `IMG_TIR2`, `IMG_WV`, `IMG_MIR`) are physically intact around the cyclone eye at row $911$, column $1337$.
2. **Polar Navigation Block**: North polar coordinate chunk 0 (rows 0..186) contains a corrupt filter block. The hardened `MultiChannelCropEngine` bypasses this polar region cleanly.
3. **Fatal LUT Corruption**: Dataset `IMG_TIR1_TEMP` suffers a low-level `zlib.error: Error -3 while decompressing data: incorrect data check` at byte offset `38,386,733`.
4. **Refusal to Falsify**: In accordance with Vayumarg research governance, substituting calibration tables from other granules was audited and rejected because inter-granule calibration drift ($\sim 0.49\text{ K}$) would introduce unverified artifacts.
