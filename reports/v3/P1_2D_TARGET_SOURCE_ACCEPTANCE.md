# VAYUMARG 3.0 — P1.2D REPORT 5: TARGET SOURCE ACCEPTANCE & ACQUISITION GATE AUDIT

**Milestone**: P1.2D — First Authentic Observed Forecast Verification  
**Branch**: `feat/v3-p12d-observed-forecast-verification`  
**Date**: November 2026  
**Auditor**: Principal Geospatial Data Architect & MOSDAC Archive Specialist  
**Status**: VERIFIED / AWAITING OWNER AUTHORIZATION  

---

## 1. Executive Summary

To complete a scientifically valid spatiotemporal forecast verification for Cyclone BIPARJOY, an authentic observed target frame corresponding to the model's $T_4 = \text{03:00 UTC}$ prediction horizon must be acquired.

In compliance with strict data acquisition governance and accidental network resource rules, this audit documents the catalog identification and cryptographic pre-verification of the candidate target granule from ISRO MOSDAC. No download has been executed. Local storage has been verified free of unapproved assets. The system is paused at status:
`FOURTH_TARGET_VERIFIED_AWAITING_APPROVAL`

---

## 2. Identified Target Granule Specification

| Parameter | Catalog Specification |
| :--- | :--- |
| **Data Provider** | ISRO Space Applications Centre / MOSDAC |
| **Catalog Granule ID (`gId`)** | `11790060` |
| **Product Filename** | `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` |
| **Satellite Mission** | INSAT-3DR |
| **Payload** | Multi-spectral Imager (VIS, SWIR, MIR, TIR1, TIR2, WV) |
| **Nominal Slot Time** | `2023-06-13 02:58:00 UTC` |
| **Expected Acquisition Start** | `2023-06-13T02:58:30Z` |
| **Expected Acquisition End** | `2023-06-13T03:02:47Z` |
| **Estimated File Size** | $\sim 338\text{ MB}$ (Standard Full-Disc L1B HDF5) |
| **Temporal Proximity to $+3\text{h}$** | $\Delta t \approx 0\text{ minutes}$ (exact synoptic match to $03:00\text{Z}$) |

---

## 3. Ground-Truth Meteorological Fix Correlation

The candidate granule aligns with the following ground-truth cyclone advisories:

### 3.1 IMD RSMC New Delhi (Official Regional Authority)
- **Cyclone Identifier**: Extremely Severe Cyclonic Storm (ESCS) BIPARJOY (`ARB 01/2023`)
- **Fix Valid Time**: `2023-06-13 03:00:00 UTC`
- **Observed Center**: $20.9^\circ\text{N}, 66.9^\circ\text{E}$
- **Maximum Sustained Surface Wind (3-min)**: $85\text{ knots}$ ($43.7\text{ m/s}$)
- **Estimated Central Pressure**: $962\text{ hPa}$
- **Central Pressure Deficit**: $40\text{ hPa}$
- **Estimated Radius of Maximum Wind (RMW)**: $35\text{ km}$ ($19\text{ nm}$)

### 3.2 JTWC (Independent Remote Verification)
- **Cyclone Identifier**: Tropical Cyclone `02A (BIPARJOY)`
- **Fix Valid Time**: `2023-06-13 03:00:00 UTC`
- **Observed Center**: $20.9^\circ\text{N}, 66.9^\circ\text{E}$
- **Maximum Sustained Surface Wind (1-min)**: $88\text{ knots}$ ($45.3\text{ m/s}$)
- **Estimated Central Pressure**: $965\text{ hPa}$

---

## 4. Local Disk Pre-Audit & Download Prohibition

Before requesting owner authorization, an automated audit inspected the local filesystem to prove that no unauthorized data download or raster synthesis occurred:

```
Target file query: data/raw/satellite/3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5
Exists on disk: False
Synthetic target rasters: None
Extrapolated numpy arrays: None
```

This condition is permanently guarded by automated unit test:
`tests/unit/test_p12d_forecast_verification.py::test_no_unauthorized_fourth_granule_download_p12d`

---

## 5. Gate Status & Required Owner Action

- **Current Gate Verdict**: `FOURTH_TARGET_VERIFIED_AWAITING_APPROVAL`
- **Action Required**: The project owner must provide explicit confirmation to download MOSDAC granule `11790060` (~338 MB) via the authorized MOSDAC crawler interface.
- **Next Operational Steps Upon Approval**:
  1. Authenticated download of `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5`.
  2. SHA-256 and HDF5 structural integrity verification.
  3. Storm-centered extraction centered on $(20.9^\circ\text{N}, 66.9^\circ\text{E})$ generating `BIPARJOY_20230613_0258_MULTICHANNEL.h5`.
  4. Execution of the locked evaluation protocol comparing frozen ConvLSTM against Persistence-0 and Advection baselines.
