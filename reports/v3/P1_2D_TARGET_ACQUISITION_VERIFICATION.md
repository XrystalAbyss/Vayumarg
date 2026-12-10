# VAYUMARG 3.0 — P1.2D REPORT 8: AUTHORIZED TARGET GRANULE ACQUISITION & PHYSICAL VALIDATION

**Milestone**: P1.2D — First Authentic Observed Forecast Verification  
**Branch**: `feat/v3-p12d-observed-forecast-verification`  
**Date**: November 2026  
**Auditor**: Principal Geospatial Data Architect & MOSDAC Archive Specialist  
**Status**: ACQUIRED / CRYPTOGRAPHICALLY & RADIOMETRICALLY VERIFIED  

---

## 1. Executive Summary

Under explicit project owner authorization, Milestone P1.2D acquired exactly one authentic Level 1B observation from the Indian Space Research Organisation (ISRO) Space Applications Centre MOSDAC archive.

The acquisition was executed via the authenticated, zero-cost MOSDAC Open Data API using resumable, chunked streaming and atomic renaming. Pre-acquisition checks confirmed permitted research access without payment. Post-acquisition checks verified exact byte count, 64-character lowercase hexadecimal SHA-256 integrity, HDF5 root structure, six-channel availability, and physical validity of all four radiometric calibration temperature lookup tables (LUTs).

---

## 2. Acquired Granule Metadata & Cryptographic Identity

| Attribute | Verified Value |
| :--- | :--- |
| **Catalog Granule ID (`gId`)** | `11790060` |
| **Product Filename** | `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` |
| **Physical Storage Location** | `data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` |
| **Exact File Size** | **309,107,199 bytes** ($\approx 294.79\text{ MB}$) |
| **SHA-256 Checksum** | `73968d1823493d4648cc927a6b167dfb066746bc3713d6aa70d91a4a6b6c0292` |
| **Satellite Mission** | INSAT-3DR |
| **Payload Sensor** | IMAGER (6 Spectral Channels) |
| **Product Type** | `RAPID_SCAN` / Level 1B Standard Full-Disc HDF5 |
| **Sub-Satellite Longitude** | $74.0^\circ\text{E}$ Geostationary Orbital Slot |
| **Acquisition Start Time** | `2023-06-13T02:58:30Z` |
| **Acquisition End Time** | `2023-06-13T03:02:47Z` |
| **Scan Duration** | **257 seconds** ($4\text{ minutes } 17\text{ seconds}$) |
| **Representative Scan Midpoint** | `2023-06-13T03:00:38.5Z` |
| **Synoptic Alignment Offset** | **+38.5 seconds** relative to IMD 03:00:00 UTC Best-Track Fix |

---

## 3. Radiometric & Structural Integrity Audit

The raw HDF5 container was directly parsed to verify that no file corruption, partial packet loss, or uncalibrated datasets exist:

### 3.1 Spectral Channels
- `IMG_VIS`: shape `(1, 11264, 11220)`, dtype `uint16` ($1.0\text{ km}$ nominal resolution).
- `IMG_SWIR`: shape `(1, 11264, 11220)`, dtype `uint16` ($1.0\text{ km}$ nominal resolution).
- `IMG_MIR`: shape `(1, 2816, 2805)`, dtype `uint16` ($4.0\text{ km}$ nominal resolution).
- `IMG_TIR1`: shape `(1, 2816, 2805)`, dtype `uint16` ($4.0\text{ km}$ nominal resolution, $10.8\,\mu\text{m}$).
- `IMG_TIR2`: shape `(1, 2816, 2805)`, dtype `uint16` ($4.0\text{ km}$ nominal resolution, $12.0\,\mu\text{m}$).
- `IMG_WV`: shape `(1, 1408, 1402)`, dtype `uint16` ($8.0\text{ km}$ nominal resolution, $6.8\,\mu\text{m}$).

### 3.2 Radiometric Calibration Temperature LUTs
All four thermal infrared calibration arrays were decompressed and checked against physical atmospheric boundaries:
- `IMG_TIR1_TEMP`: shape `(1024,)`, range: **179.86 K to 340.06 K** (Plausible physical atmospheric bounds: PASSED).
- `IMG_TIR2_TEMP`: shape `(1024,)`, range: **179.93 K to 340.07 K** (Plausible physical atmospheric bounds: PASSED).
- `IMG_WV_TEMP`: shape `(1024,)`, range: **179.69 K to 324.35 K** (Plausible upper tropospheric bounds: PASSED).
- `IMG_MIR_TEMP`: shape `(1024,)`, range: **179.69 K to 339.79 K** (Plausible thermal bounds: PASSED).

---

## 4. Derived Multispectral Crop Products

Two standardized, physically aligned $800\text{ km} \times 800\text{ km}$ ($201 \times 201$ pixel at $4.0\text{ km}$ resolution) multichannel crops were extracted using `MultiChannelCropEngine`:

### 4.1 Oracle-Centered Target Crop (Storm Navigation Reference)
- **File**: `data/processed/satellite/crops/BIPARJOY_20230613_0258_MULTICHANNEL.h5`
- **File Size**: `705,755 bytes`
- **SHA-256**: `f22d99ffdd9398e9d967a83a751f2b6d50800a870ee38d9306c295093654e891`
- **Center**: $20.9^\circ\text{N}, 66.9^\circ\text{E}$ (IMD 03:00 UTC fix)
- **Mask Validity**: **100.0% valid** (40,401 of 40,401 pixels valid, 0 NaNs).
- **TIR-1 Temperature**: min: $179.86\text{ K}$, max: $300.03\text{ K}$, mean: $230.32\text{ K}$, std: $36.79\text{ K}$.

### 4.2 Position-Aware Earth-Fixed Target Crop (Stationary Grid Reference)
- **File**: `data/processed/satellite/crops/BIPARJOY_20230613_0258_EARTH_FIXED_MULTICHANNEL.h5`
- **File Size**: `708,644 bytes`
- **SHA-256**: `552317eb031d00510417b0be3b14997239e68e3ea1621f9fe87ba4c6fdb0c15f`
- **Center**: $20.6^\circ\text{N}, 67.0^\circ\text{E}$ (Issue-time $00:00\text{ UTC}$ fix)
- **Mask Validity**: **100.0% valid** (40,401 of 40,401 pixels valid, 0 NaNs).
- **TIR-1 Temperature**: min: $179.86\text{ K}$, max: $300.03\text{ K}$, mean: $229.85\text{ K}$, std: $36.88\text{ K}$.

Both files reside in git-ignored scientific storage and are recorded in the master ledger.
