# VAYUMARG 3.0 — MOSDAC Historical Satellite Archive Acquisition Plan
## Gate G2.4A: Fani (2019) & Remal (2024) Multi-Frame Episode Expansion

**Document Version:** 1.0  
**Date:** November 15, 2026  
**Target Milestone:** Gate G2.4 Acceptance / Release Candidate G2  
**Affiliation:** VAYUMARG Cyclone Intelligence Research & Development  

---

## 1. Executive Summary

VAYUMARG currently maintains authentic single-frame Level-1B 4-channel crops for **Cyclone Fani (2019)** and **Cyclone Remal (2024)**:
- `FANI_20190502_2358_MULTICHANNEL.h5` (INSAT-3D, 2019-05-02 23:58 UTC)
- `REMAL_20240526_1802_MULTICHANNEL.h5` (INSAT-3DR, 2024-05-26 18:02 UTC)

While these authentic single frames allow rigorous single-frame PyTorch ResNet-18 Module A intensity inference (Fani: 55.7 kt; Remal: 46.9 kt), multi-frame temporal nowcasting (Module A ConvLSTM) strictly requires $\ge 3$ consecutive chronological acquisitions separated by synoptic intervals ($\Delta t \approx 30\text{ min}$ or $3\text{ hours}$).

In compliance with scientific governance and access control boundaries, this document defines the exact satellite granules, spatial bounding boxes, calibration procedures, and authenticated retrieval protocols required to expand Fani and Remal into full multi-frame replay episodes without unapproved bulk network downloads.

---

## 2. Granule Requirements Specification

### A. Cyclone Fani (2019) — Canonical SID: `2019116N02090`
- **Platform:** INSAT-3D (Geostationary, 82.0°E orbital slot)
- **Sensor:** 6-Channel Meteorological Imager
- **Core Channels Required:**
  1. TIR-1 (Thermal Infrared 1): $10.8\,\mu\text{m}$ (spatial resolution: $4.0\,\text{km}$)
  2. TIR-2 (Thermal Infrared 2): $12.0\,\mu\text{m}$ (spatial resolution: $4.0\,\text{km}$)
  3. MIR (Middle Infrared): $3.9\,\mu\text{m}$ (spatial resolution: $4.0\,\text{km}$)
  4. WV (Water Vapor): $6.8\,\mu\text{m}$ (spatial resolution: $8.0\,\text{km}$, resampled to $4.0\,\text{km}$)
- **Product Type:** `3DIMG_L1B_STD` (HDF5 format)
- **Target Temporal Window:** 2019-05-02 12:00 UTC to 2019-05-03 06:00 UTC (18-hour episode capturing peak intensity and Odisha landfall)
- **Key Acquisition Timestamps (6 granules minimum, 30-min synoptic spacing):**
  - `3DIMG_02MAY2019_1800_L1B_STD.h5` (Pre-landfall intense vortex)
  - `3DIMG_02MAY2019_2100_L1B_STD.h5` (Eye wall structure)
  - `3DIMG_02MAY2019_2358_L1B_STD.h5` (**Currently Verified Locally**)
  - `3DIMG_03MAY2019_0130_L1B_STD.h5` (Immediate pre-landfall)
  - `3DIMG_03MAY2019_0300_L1B_STD.h5` (Puri coast intercept)
  - `3DIMG_03MAY2019_0430_L1B_STD.h5` (Post-landfall inland interaction)

### B. Cyclone Remal (2024) — Canonical SID: `2024145N14087`
- **Platform:** INSAT-3DR (Geostationary, 74.0°E orbital slot)
- **Sensor:** 6-Channel Meteorological Imager
- **Core Channels Required:** TIR-1 ($10.8\,\mu\text{m}$), TIR-2 ($12.0\,\mu\text{m}$), MIR ($3.9\,\mu\text{m}$), WV ($6.8\,\mu\text{m}$)
- **Product Type:** `3RIMG_L1B_STD` (HDF5 format)
- **Target Temporal Window:** 2024-05-26 06:00 UTC to 2024-05-27 00:00 UTC (18-hour episode capturing severe cyclonic storm intensification and West Bengal / Bangladesh landfall)
- **Key Acquisition Timestamps (6 granules minimum):**
  - `3RIMG_26MAY2024_0900_L1B_STD.h5` (Deep convective banding)
  - `3RIMG_26MAY2024_1200_L1B_STD.h5` (Approaching Sunderbans)
  - `3RIMG_26MAY2024_1500_L1B_STD.h5` (Outer spiral band landfall)
  - `3RIMG_26MAY2024_1802_L1B_STD.h5` (**Currently Verified Locally**)
  - `3RIMG_26MAY2024_2100_L1B_STD.h5` (Eye crossing coast)
  - `3RIMG_27MAY2024_0000_L1B_STD.h5` (Inland decay)

---

## 3. Storage and Bandwidth Budget

| Acquisition Scope | Raw Full-Disk Granules | Size per Raw Granule | Total Raw Staging | Cropped Patch Size ($201 \times 201 \times 4$) | Net Repository Volume |
|:---|:---:|:---:|:---:|:---:|:---:|
| **Fani Episode (6 fixes)** | 6 | $\sim 1.15\text{ GB}$ | $\sim 6.9\text{ GB}$ | $\sim 2.1\text{ MB}$ | $\sim 12.6\text{ MB}$ |
| **Remal Episode (6 fixes)** | 6 | $\sim 1.22\text{ GB}$ | $\sim 7.3\text{ GB}$ | $\sim 2.1\text{ MB}$ | $\sim 12.6\text{ MB}$ |
| **Combined Acquisition** | **12** | **—** | **$\sim 14.2\text{ GB}$** | **—** | **$\sim 25.2\text{ MB}$** |

> [!IMPORTANT]
> Raw full-disk granules ($\sim 14.2\text{ GB}$) must be staged in a temporary cache directory outside version control. Once cropped into standardized $201 \times 201$ pixel multichannel matrices via `scripts/crop_insat_h5.py`, the net storage requirement is only **$25.2\text{ MB}$**, perfectly suited for production inclusion.

---

## 4. Official MOSDAC Retrieval Protocol

1. **Authorization:**
   - Registration at ISRO MOSDAC: `https://www.mosdac.gov.in/`
   - Scientific Research API access key obtained via user profile.
2. **Sanctioned Download Procedure:**
   - Use official MOSDAC HTTPS REST endpoints or OGC Web Coverage Service (WCS).
   - Target product identifier:
     - INSAT-3D: `IMG_L1B_STD`
     - INSAT-3DR: `3RIMG_L1B_STD`
3. **Automated Pipeline Integration:**
   - Execute staging download using authenticated credentials:
     ```powershell
     python scripts/acquisition/fetch_mosdac_granule.py --satellite 3D --product L1B_STD --timestamp 2019-05-02T18:00:00 --credentials-file ~/.mosdac_auth
     ```
   - Automatically trigger standardized spatial cropping:
     ```powershell
     python scripts/crop_insat_h5.py --input-raw cache/3DIMG_02MAY2019_1800_L1B_STD.h5 --storm FANI --sid 2019116N02090 --output-dir data/crops/
     ```
   - Automatically purge raw full-disk staging file to preserve disk quota.
4. **Data Integrity & Provenance Verification:**
   - Validate SHA-256 checksum against official MOSDAC manifest.
   - Verify calibrated brightness temperature range ($160\text{ K} \le T_B \le 330\text{ K}$) across TIR-1 and TIR-2 channels.
   - Register new crops in `data/manifests/g24_historical_coverage_manifest.json`.

---

## 5. Implementation Status at Gate G2.4A

- [x] Authentic single-frame crops validated and operational for Fani and Remal.
- [x] PyTorch single-frame ResNet-18 intensity inference active.
- [x] Temporal nowcasting disclosure correctly communicating frame requirements.
- [x] Acquisition plan finalized for post-evaluation data expansion.
