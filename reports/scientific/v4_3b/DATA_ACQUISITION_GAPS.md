# DATA_ACQUISITION_GAPS.md — Vayumarg 4.0 Phase V4.3B
**System:** VAYUMARG 4.0 (AI/ML Decision Support System for Tropical Cyclone Analysis & Forecasting)  
**Target Basin:** North Indian Ocean (Bay of Bengal `BOB` & Arabian Sea `ARB`)  
**Phase:** V4.3B — Scientific Dataset Improvement & NIO Training Readiness  
**Status:** CANONICAL AUDIT COMPLETE — ZERO UNAPPROVED BULK DOWNLOADS  

---

## 1. Executive Summary

Phase V4.3B establishes a strict inventory of existing local scientific assets and defines the targeted data gaps required to transition Vayumarg from prototype baselines to operational-grade North Indian Ocean forecasting. In accordance with Golden Rule 1 and repository governance, **no unapproved bulk archives have been scraped or downloaded**. This document outlines the exact products, authentication pathways, storage budgets, and temporal coverage needed for subsequent phases.

---

## 2. Priority 1: MOSDAC INSAT-3D / INSAT-3DR Geostationary Earth Observations

### Current Local Holding
- **Total Local Granules:** 219 HDF5 files (Level-1B STD and Level-1C SGP).
- **Supervised Cyclone Fix Matches:** 213 granules across 21 named storms (AMPHAN, BIPARJOY, FANI, TAUKTAE, REMAL, DANA, FENGAL, KYARR, OCKHI, etc.).
- **Limitation:** Temporal gaps exist between peak intensity and post-landfall dissipation for several major systems (e.g., FANI and REMAL have only 1-4 full-disk L1B granules locally, rather than continuous 30-minute loops).

### Specific Acquisition Requirements
1. **Product Name:** `L1B_STD` (Standard Full-Disk Level-1B) or `L1C_SGP` (Sector Grid Projected, Indian Ocean sub-basin).
2. **Platform:** INSAT-3D (Imager, 82°E) and INSAT-3DR (Imager, 74°E).
3. **Spectral Channels Required:**
   - TIR-1 (10.8 µm Clean Infrared Window, 4 km)
   - WV (6.9 µm Water Vapour Absorption, 8 km)
   - MIR (3.9 µm Middle Infrared, 4 km)
   - TIR-2 (12.0 µm Split-Window IR, 4 km)
4. **Target Historical Storms (Continuous 3-hourly fixes from genesis to landfall):**
   - **Super Cyclone AMPHAN (May 2020):** Missing May 16-18, 2020 (Rapid Intensification window, 24 granules).
   - **Extremely Severe Cyclone FANI (April-May 2019):** Missing April 27 - May 1, 2019 (Intensification stage, 32 granules).
   - **Severe Cyclonic Storm REMAL (May 2024):** Missing May 24-26, 2024 (Genesis & initial intensification, 20 granules).
   - **Extremely Severe Cyclone MOCHA (May 2023):** Currently only 1 granule local; missing May 10-14, 2023 (Cat 5 equivalent, 40 granules).
5. **Access Pathway & Licensing:**
   - **Portal:** ISRO MOSDAC Open Data Access (`mosdac.gov.in`).
   - **Protocol:** Sanctioned HTTPS user account / API credentials via local `mdapi.zip` / `mosdac_client`.
   - **Storage Impact:** ~300 MB per uncompressed L1B full-disk granule; ~15 MB per coregistered 800 km vortex crop.
   - **Net Storage for 150 targeted granules:** ~2.25 GB if cropped immediately via streaming ingestion pipeline.

---

## 3. Priority 2: Official IMD RSMC New Delhi Cyclone e-Atlas & Final Bulletins

### Current Local Holding
- **IBTrACS v04r01:** 9,467 valid `NEWDELHI_WIND` records across 405 storms (1982–2025).
- **Limitation:** Raw IBTrACS provides center fix, maximum sustained wind (3-minute), and central pressure, but omits:
  - Radius of Maximum Winds ($R_{max}$)
  - Asymmetric Gale / Storm / Hurricane wind radii (34 kt, 50 kt, 64 kt quadrants: NE, SE, SW, NW)
  - Qualitative Dvorak T-number breakdown (Data T-number `DT`, Model T-number `MET`, Pattern T-number `PAT`, Final T-number `FT`).

### Specific Acquisition Requirements
1. **Source:** RSMC New Delhi Tropical Cyclone Reports & Annual Summary Publications (IMD Cyclone Warning Division).
2. **Parameters Needed:**
   - 4-quadrant wind radii ($R_{34}$, $R_{50}$, $R_{64}$) for all named storms from 2015 to 2024.
   - Objective Dvorak classification logs (`DT`, `PT`, `MET`, `FT`, `CI`).
3. **Format:** Tabular ASCII / Structured JSON / PDF extraction.
4. **Estimated Size:** < 50 MB total. Zero licensing constraints (official government public domain release).

---

## 4. Priority 3: ASCAT & Spaceborne Scatterometer Surface Wind Vectors

### Scientific Rationale
Geostationary infrared imagery estimates cloud-top thermodynamic temperatures, which correlate with intensity but decouple during high-shear or dry-air intrusion. Active microwave scatterometry (MetOp ASCAT-A/B/C, Oceansat-3 OSCAT) provides direct ocean surface wind vector measurements (10-meter neutral wind) unaffected by cloud cover.

### Acquisition Plan
1. **Source Agency:** EUMETSAT OSI SAF / NASA JPL PO.DAAC / ISRO SAC.
2. **Products:**
   - MetOp-A/B/C ASCAT Level-2 25 km Coastal Surface Wind Vectors.
   - Oceansat-3 Scatterometer Level-2 Ocean Winds.
3. **Target Scope:** Coincident overpasses for North Indian Ocean cyclones (2018–2024).
4. **Storage Budget:** ~100 MB per storm lifecycle (~1.5 GB total for top 15 storms).

---

## 5. Priority 4: ERA5 Reanalysis Synoptic Steering Fields (ECMWF)

### Scientific Rationale
Module B track forecasting currently utilizes historical track kinematic features (lags, displacement, forward speed). Synoptic environmental fields (500 hPa and 200 hPa geopotential height, 850-200 hPa vertical wind shear, 850 hPa relative vorticity) provide the physical steering flow governing track curvature and recurvature.

### Acquisition Plan
1. **Source:** Copernicus Climate Data Store (CDS API).
2. **Grid Domain:** North Indian Ocean (0°N - 35°N, 45°E - 105°E) at 0.25° or 0.5° spatial resolution, 6-hourly intervals.
3. **Variables:**
   - Geopotential Height ($z$ at 200, 500, 850 hPa)
   - U and V wind components ($u, v$ at 200, 500, 850 hPa)
   - Sea Surface Temperature ($SST$)
   - Total Column Water Vapour ($TCWV$)
4. **Protocol:** Sanctioned CDS API key (free academic / non-commercial open access).
5. **Storage Impact:** ~25 MB per storm day (~2.5 GB for 2018–2024 test cohort).

---

## 6. Synthesis: Recommended Phased Acquisition Schedule

| Phase | Dataset | Target Volume | Primary Scientific Objective | Storage Footprint |
|---|---|---|---|---|
| **Phase V4.4** | Targeted MOSDAC L1B Crops (AMPHAN, FANI, MOCHA) | 120 Granules | Continuous 3h rapid intensification training for Module A | ~1.8 GB |
| **Phase V4.4** | RSMC New Delhi Quad Wind Radii (2015-2024) | 45 Storms | Multi-quadrant wind hazard mapping in Module B | ~25 MB |
| **Phase V4.5** | ERA5 Deep Synoptic Steering Fields | 50 Storms | Environmental wind shear & steering integration into Module B | ~2.5 GB |
| **Phase V4.5** | ASCAT Overpasses (2019-2024) | 60 Overpasses | Multi-sensor ground-truth calibration for Module A CNN | ~800 MB |

**Total Estimated Phased Storage:** ~5.1 GB (easily accommodated within local disk space headroom).
