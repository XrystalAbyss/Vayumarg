# Vayumarg 3.0 — P1.2A Source Granule Forensic Inventory

**Status**: AUDITED & VERIFIED  
**Date**: November 2026  
**Auditor**: Independent Satellite Remote-Sensing & Geospatial Verification Lead  
**Scope**: Authentic ISRO MOSDAC INSAT-3DR L1B Granules for Cyclones FANI and TAUKTAE

---

## 1. Executive Summary

A bit-level forensic audit of the local satellite assets was conducted under milestone P1.2A. Two authentic ISRO MOSDAC Level 1B Hierarchical Data Format (HDF5) full-disk granules were identified, audited, and cryptographically fingerprinted.

This forensic audit resolved a significant discrepancy in prior handoff documentation regarding Cyclone FANI's observation timestamp and coordinates, and uncovered a low-level physical compression block defect in the TAUKTAE granule.

---

## 2. Granule Forensic Ledger

| Attribute | Cyclone FANI (2019) | Cyclone TAUKTAE (2021) |
| :--- | :--- | :--- |
| **Filename** | `3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5` | `3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5` |
| **Workspace Path** | `data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5` | `data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5` |
| **File Size** | `303,911,822 bytes` (289.83 MiB) | `301,621,093 bytes` (287.65 MiB) |
| **Cryptographic SHA-256** | `5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc` | `7ff7aefedf27576d1f5a837bbe85113f2a28f4c79d93a571a005e4a06c1e0ac4` |
| **Satellite Platform** | INSAT-3DR | INSAT-3DR |
| **Sensor / Instrument** | IMAGER (Multi-spectral 6-Channel Optical/IR) | IMAGER (Multi-spectral 6-Channel Optical/IR) |
| **Processing Level** | Level 1B Standard (`L1B_STD_V01R00`) | Level 1B Standard (`L1B_STD_V01R00`) |
| **Scan Start (UTC)** | `2019-05-02T23:58:12` | `2021-05-16T23:58:12` |
| **Scan End (UTC)** | `2019-05-03T00:02:30` | `2021-05-17T00:02:30` |
| **Nominal Scan Time** | `2019-05-02 23:58 UTC` | `2021-05-16 23:58 UTC` |
| **Sub-Satellite Longitude** | 74.0° East (Geostationary slot) | 74.0° East (Geostationary slot) |
| **Physical Integrity** | **100% Intact** (All chunks & LUTs decompress cleanly) | **Defective LUT Block** (Decompression failure in `IMG_TIR1_TEMP` at offset 38,386,733) |

---

## 3. Discrepancy Reconciliation on Handoff Documentation

Prior internal handoff notes (`reports/v3/P1_2_SCIENTIFIC_DATA_HANDOFF.md`) stated:
- *Claimed FANI*: `2019-05-02 06:00 UTC` at `16.0°N, 84.5°E`.
- *Empirical Reality*: No `06:00 UTC` file exists on disk. The physical file present is `3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5`, representing the 23:58 UTC scan.
- *Scientific Consequence*: The actual granule corresponds to the landfall phase of Extremely Severe Cyclonic Storm (ESCS) FANI near Puri, Odisha at `19.1°N, 85.5°E` on `2019-05-03 00:00 UTC` (IMD 105 kts, 945 hPa; JTWC 135 kts, 918 hPa).
- Centering at `19.1°N, 85.5°E` places the storm vortex directly in the center of the extraction window with 100% valid coverage and zero edge clipping.

---

## 4. Internal Granule Structure & Channel Layout

Both granules feature standard ISRO SAC/MOSDAC HDF5 Level 1B layout:
- **`IMG_TIR1`**: Thermal Infrared 1 (10.8 µm), native resolution 4.0 km ($2816 \times 2816$).
- **`IMG_TIR2`**: Thermal Infrared 2 (12.0 µm), native resolution 4.0 km ($2816 \times 2816$).
- **`IMG_MIR`**: Mid-Infrared (3.9 µm), native resolution 4.0 km ($2816 \times 2816$).
- **`IMG_WV`**: Water Vapor (6.8 µm), native resolution 8.0 km ($1408 \times 1408$).
- **`IMG_VIS`**: Visible (0.65 µm), native resolution 1.0 km ($11264 \times 11264$, nighttime scan).
- **`IMG_SWIR`**: Short-Wave Infrared (1.625 µm), native resolution 1.0 km ($11264 \times 11264$).
- **Coordinate Grids**: `Latitude`, `Longitude` ($2816 \times 2816$, 4.0 km); `Latitude_WV`, `Longitude_WV` ($1408 \times 1408$, 8.0 km).
- **Calibration Tables**: `IMG_TIR1_TEMP`, `IMG_TIR2_TEMP`, `IMG_WV_TEMP`, `IMG_MIR_TEMP` (1024-element float arrays).
