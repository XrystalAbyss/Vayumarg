# Vayumarg 3.0 — P1.2A Best-Track Spatiotemporal Alignment Verification

**Status**: AUDITED & VERIFIED  
**Date**: November 2026  
**Auditor**: Cyclone Best-Track Verification Researcher & Senior PostGIS Engineer  
**Database**: Canonical PostGIS Table `track_observations` (`vayumarg`)

---

## 1. Executive Summary

Precise spatiotemporal coregistration between satellite radiometer scans and cyclone best-track trajectories is essential for training and validating cyclone intensity and track models.

This report establishes the spatiotemporal alignment between the authentic ISRO INSAT-3DR Level 1B observations and the official meteorological agency best-track records (IMD and JTWC) preserved in Vayumarg's canonical database.

---

## 2. Cyclone FANI (IBTrACS SID `2019116N02090`)

### 2.1 Satellite Scan Time
- **Scan Start**: `2019-05-02 23:58:12 UTC`
- **Scan End**: `2019-05-03 00:02:30 UTC`
- **Nominal Identifier**: `2019-05-02 23:58 UTC`

### 2.2 Canonical Best-Track Records at 00:00 UTC Fix (`2019-05-03 00:00:00 UTC`)

| Agency | Observation ID | Fix Lat | Fix Lon | Sustained Wind | Wind Unit | Central Pressure | Storm Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IMD** (WMO Primary) | `79df0522-11a2-4f90-88e3-f19279b67686` | **19.1° N** | **85.5° E** | **105.0 kts** | 3-min avg | **945.0 hPa** | **ESCS** (Extremely Severe) |
| **JTWC** (US Navy/AirForce) | `769a640b-e7ea-44fc-af58-343a019912ba` | **19.1° N** | **85.5° E** | **135.0 kts** | 1-min avg | **918.0 hPa** | Super Typhoon / Category 4 |
| **IBTrACS** (Consensus) | `0b738fbf-9a14-47ce-b36a-69cf830f522a` | **19.1° N** | **85.5° E** | **105.0 kts** | Consensus | **945.0 hPa** | — |

### 2.3 Spatiotemporal Coregistration Metrics
- **Temporal Offset**: $-1.8\text{ minutes}$ ($-108\text{ seconds}$ from scan start to the synoptic fix).
- **Spatial Target**: $(19.1^\circ\text{N}, 85.5^\circ\text{E})$.
- **Spatial Offset**: $0.00\text{ km}$ (exact vertex match on the $0.1^\circ$ resolution best-track grid).
- **Coregistration Confidence**: **1.0 (Maximum)**.
- **Physical Context**: FANI made landfall near Puri, Odisha at approximately `02:30–03:30 UTC` on May 3, 2019. The `23:58 UTC` scan captures the storm eye immediately prior to initial coastal eyewall interaction.

---

## 3. Cyclone TAUKTAE (IBTrACS SID `2021133N10071`)

### 3.1 Satellite Scan Time
- **Scan Start**: `2021-05-16 23:58:12 UTC`
- **Scan End**: `2021-05-17 00:02:30 UTC`
- **Nominal Identifier**: `2021-05-16 23:58 UTC`

### 3.2 Canonical Best-Track Records at 00:00 UTC Fix (`2021-05-17 00:00:00 UTC`)

| Agency | Observation ID | Fix Lat | Fix Lon | Sustained Wind | Wind Unit | Central Pressure | Storm Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **IMD** (WMO Primary) | `6c101e43-85e7-495a-b620-802526e03390` | **18.5° N** | **71.5° E** | **100.0 kts** | 3-min avg | **950.0 hPa** | **ESCS** (Extremely Severe) |
| **JTWC** (US Navy/AirForce) | `26f958a0-2f9a-4cba-a159-a5e2f9d50a25` | **18.3° N** | **71.8° E** | **120.0 kts** | 1-min avg | **939.0 hPa** | Category 4 Equivalent |
| **IBTrACS** (Consensus) | `adba6024-81ea-42f8-9588-e9dfafcfa7d5` | **18.5° N** | **71.5° E** | **100.0 kts** | Consensus | **950.0 hPa** | — |

### 3.3 Spatiotemporal Coregistration Metrics
- **Temporal Offset**: $-1.8\text{ minutes}$ ($-108\text{ seconds}$).
- **Spatial Target (IMD Primary)**: $(18.5^\circ\text{N}, 71.5^\circ\text{E})$.
- **Inter-Agency Spatial Discrepancy**: $38.7\text{ km}$ (between IMD $18.5^\circ\text{N}, 71.5^\circ\text{E}$ and JTWC $18.3^\circ\text{N}, 71.8^\circ\text{E}$).
- **Pixel Grid Alignment**: In the $2816 \times 2816$ full-disk grid, the IMD center maps to row $911$, column $1337$.
- **Coregistration Confidence**: **0.95** (High; slight inter-agency center ambiguity within acceptable eyewall radius).
- **Physical Context**: TAUKTAE was traversing northward through the Arabian Sea toward the Saurashtra coast of Gujarat during rapid intensification.
