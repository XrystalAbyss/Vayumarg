# VAYUMARG 3.0 — P1.3A REPORT 2: LOCAL SATELLITE STORAGE INVENTORY & PHYSICAL AUDIT

**Milestone:** P1.3A — Multi-Cyclone Validation Feasibility & Reproducible Scientific Evidence  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Author:** Principal Geospatial Data Engineer & Remote-Sensing Archive Specialist  
**Date:** November 2026  
**Status:** COMPLETE PHYSICAL DISK & METADATA AUDIT  

---

## 1. Inventory Protocol & Governance Rules

This audit strictly distinguishes between:
1. **Catalog Records:** Historical tracks registered in PostGIS.
2. **Physical Granules On Disk:** Real HDF5 files present in `data/raw/` or `data/staging/`.
3. **Calibrated Crops:** $201 \times 201$ coregistered rasters in `data/processed/satellite/crops/`.

**Scientific Rules:**
- Spectral channels (TIR-1, TIR-2, MIR, WV, VIS) are **co-registered components of a single observation**, NOT independent data points.
- Overlapping temporal frames from the same storm are **serially correlated windows**, NOT independent cyclone events.

---

## 2. Storm-by-Storm Physical Inventory

### 2.1 Cyclone FANI (2019)
- **Canonical SID:** `2019116N02090` (JTWC: `IO012019`, IMD: `BOB 02`)
- **Primary Basin:** Bay of Bengal (North Indian Ocean)
- **Intensity Category:** Super Cyclonic Storm (IMD ESCS / JTWC Category 5, max wind: 150.0 kt)
- **Landfall Timing:** 2019-05-03 ~02:30 UTC near Puri, Odisha, India
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **1 granule** (`data/raw/satellite/insat_real/3RIMG_02MAY2019_2358_L1B_STD_V01R00.h5`, 303,911,822 bytes)
- **Source SHA-256:** `5850b9c489785196d8281ba5ec96b1d441abbb7c580811ee2555e75f10c9dcdc`
- **Unique Valid Timestamps:** 1 (2019-05-02 23:58 UTC)
- **Existing Calibrated Crops:** `FANI_20190502_2358_MULTICHANNEL.h5` ($201 \times 201$, 4 channels)
- **Validity & Clamping:** $100.0\%$ valid pixels (0 NaNs); $0.85\%$ pixels at $179.86\text{ K}$ cold floor.
- **Available Chronological Windows:** Single static frame. **Cannot form a temporal sequence.**
- **Missing Observations:** $T_1$ (17:58 UTC), $T_2$ (20:58 UTC), and Target $T_4$ (02:58 UTC) are missing on disk.
- **HDF5 Corruption Status:** **HEALTHY** (all 4 temperature LUTs read cleanly).
- **Evaluation Suitability:** Suitable for spatial/radiometric representation; **Blocked from temporal forecast verification until $T_1, T_2, T_4$ acquired.**

### 2.2 Cyclone AMPHAN (2020)
- **Canonical SID:** `2020136N10088` (JTWC: `IO012020`, IMD: `BOB 01`)
- **Primary Basin:** Bay of Bengal (North Indian Ocean)
- **Intensity Category:** Super Cyclonic Storm (IMD SuCS / JTWC Category 5, max wind: 145.0 kt)
- **Landfall Timing:** 2020-05-20 ~12:00 UTC near Bakkhali, West Bengal
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **1 granule** (`data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5`, 302,500,294 bytes)
- **Source SHA-256:** `032cde43fbd6741f238535266850c950942007077a726ea72477bb0b212398a6`
- **Unique Valid Timestamps:** 1 (2020-05-19 23:58 UTC)
- **Existing Calibrated Crops:** `AMPHAN_20200519_2358_MULTICHANNEL.h5` ($201 \times 201$, 4 channels)
- **Validity & Clamping:** $100.0\%$ valid pixels; $1.12\%$ pixels clamped at cold floor.
- **Available Chronological Windows:** Single static frame.
- **Missing Observations:** $T_1$ (17:58 UTC), $T_2$ (20:58 UTC), Target $T_4$ (02:58 UTC) missing.
- **HDF5 Corruption Status:** **HEALTHY** (all LUTs valid).
- **Evaluation Suitability:** Blocked from temporal verification pending 3 acquisitions.

### 2.3 Cyclone TAUKTAE (2021)
- **Canonical SID:** `2021133N10071` (JTWC: `IO012021`, IMD: `ARB 01`)
- **Primary Basin:** Arabian Sea (North Indian Ocean)
- **Intensity Category:** Extremely Severe Cyclonic Storm (IMD ESCS / JTWC Category 4, max wind: 120.0 kt)
- **Landfall Timing:** 2021-05-17 ~15:00 UTC southern coast of Saurashtra, Gujarat
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **1 granule** (`data/raw/satellite/insat_real/3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`, 301,621,093 bytes)
- **Source SHA-256:** `7ff7aefedf27576d1f5a837bbe85113f2a28f4c79d93a571a005e4a06c1e0ac4`
- **Unique Valid Timestamps:** 0 usable (Calibration corrupted).
- **Existing Calibrated Crops:** 0 valid crops.
- **HDF5 Corruption Status:** **`CORRUPT_FILTER_FAILURE`** (all 4 temperature LUTs fail with `filter returned failure during read`).
- **Evaluation Suitability:** **STRICTLY BLOCKED**. Cannot be used for scientific verification without re-downloading from MOSDAC.

### 2.4 Cyclone BIPARJOY (2023)
- **Canonical SID:** `2023156N10067` (JTWC: `IO022023`, IMD: `ARB 01`)
- **Primary Basin:** Arabian Sea (North Indian Ocean)
- **Intensity Category:** Very Severe Cyclonic Storm (IMD VSCS / JTWC Category 3, max wind: 110.0 kt)
- **Landfall Timing:** 2023-06-15 ~17:30 UTC near Naliya, Gujarat
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **4 granules** (Complete continuous 3-hourly sequence):
  1. `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` (294,490,783 bytes)
  2. `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` (296,863,157 bytes)
  3. `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` (303,022,442 bytes)
  4. `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` (309,107,199 bytes)
- **Unique Valid Timestamps:** 4 ($17:58, 20:58, 23:58, 02:58\text{ UTC}$).
- **Existing Calibrated Crops:** All 4 crops present ($201 \times 201$), standardized tensor ($64 \times 64$).
- **Validity & Clamping:** $100.0\%$ valid pixels; $1.03\%$ clamped at $180.00\text{ K}$.
- **Available Chronological Windows:** Exactly 1 non-overlapping sequence ($T_1, T_2, T_3 \to T_4$).
- **Missing Observations:** 0. Sequence is complete.
- **HDF5 Corruption Status:** **HEALTHY** (all LUTs verified).
- **Evaluation Suitability:** **FULLY RECONCILED BENCHMARK ANCHOR**.

### 2.5 Cyclone MICHAUNG (2023)
- **Canonical SID:** `2023334N08088` (JTWC: `IO082023`, IMD: `BOB 05`)
- **Primary Basin:** Bay of Bengal (North Indian Ocean)
- **Intensity Category:** Severe Cyclonic Storm (IMD SCS / JTWC Category 1, max wind: 65.0 kt)
- **Landfall Timing:** 2023-12-05 ~07:30 UTC near Bapatla, Andhra Pradesh
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **0 granules**.
- **Missing Observations:** All 4 granules required from MOSDAC catalog.
- **Evaluation Suitability:** High priority for representing low-intensity Bay of Bengal storm; pending acquisition.

### 2.6 Cyclone REMAL (2024) — Contingency Reserve
- **Canonical SID:** `2024145N14087` (JTWC: `IO012024`, IMD: `BOB 01`)
- **Primary Basin:** Bay of Bengal (North Indian Ocean)
- **Intensity Category:** Severe Cyclonic Storm (IMD SCS / JTWC TS, max wind: 60.0 kt)
- **Platform & Sensor:** INSAT-3DR Imager
- **Physical Granules On Disk:** **1 granule** (`3RIMG_26MAY2024_1802_L1B_STD_V01R00.h5`, 294,275,518 bytes)
- **HDF5 Corruption Status:** **HEALTHY** (all LUTs intact).
- **Role:** Direct contingency replacement for TAUKTAE if MOSDAC TAUKTAE archive remains uncalibrated.

### 2.7 Cyclone DANA (2024) — Cross-Sensor Reserve
- **Canonical SID:** `2024295N15092` (JTWC: `IO032024`, IMD: `BOB 06`)
- **Platform & Sensor:** **INSAT-3DS Imager** (New 2024 platform, native 8 km WV reprojected to 4 km).
- **Physical Granules On Disk:** **1 granule** (`3SIMG_25OCT2024_2330_L1B_STD_V01R00.h5`, 275,275,100 bytes)
- **HDF5 Corruption Status:** **HEALTHY**.
- **Role:** Cross-platform validation study (reserved for future milestone).
