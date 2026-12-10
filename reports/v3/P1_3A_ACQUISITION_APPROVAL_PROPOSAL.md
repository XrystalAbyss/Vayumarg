# P1.3A FORMAL SATELLITE ACQUISITION APPROVAL PROPOSAL

## TO: Principal Project Sponsor & Data Owner
## FROM: Principal Satellite Remote-Sensing Scientist & Scientific Verification Team
## DATE: 2026-11-14
## SUBJECT: Formal Request for Bounded Multi-Cyclone Satellite Data Acquisition (P1.3B)

---

## 1. OBJECTIVE & AUTHORIZATION SCOPE

Following the successful mathematical reconciliation of the P1.2D BIPARJOY single-case evaluation and the completion of the P1.3A Feasibility Study, approval is formally requested to acquire **up to 14 authentic ISRO MOSDAC INSAT-3D/3DR Level 1B granules** to enable the **Tier 1 (N=5) Multi-Cyclone External Validation Study**.

**No data acquisition will occur without your explicit, written authorization.**

---

## 2. SPECIFIC CANDIDATE GRANULE MANIFEST

The proposed acquisition is strictly bounded to the 14 candidate granules detailed below:

### Priority Batch 1: Cyclone FANI (2019) — Bay of Bengal
- **Platform**: INSAT-3D (Geostationary, 82.0°E)
- **Target Ingress**: 3 Granules (~930 MB)
  1. `3IMG_02MAY2019_1758_L1B_STD_V01R00.h5` (T-6h Input 1)
  2. `3IMG_02MAY2019_2058_L1B_STD_V01R00.h5` (T-3h Input 2)
  3. `3IMG_03MAY2019_0258_L1B_STD_V01R00.h5` (T+3h Verification Target)
  *(Note: T0 Input 3 `3IMG_02MAY2019_2358` is already verified and locally cached)*

### Priority Batch 2: Cyclone AMPHAN (2020) — Bay of Bengal
- **Platform**: INSAT-3D (Geostationary, 82.0°E)
- **Target Ingress**: 3 Granules (~935 MB)
  1. `3IMG_19MAY2020_1758_L1B_STD_V01R00.h5` (T-6h Input 1)
  2. `3IMG_19MAY2020_2058_L1B_STD_V01R00.h5` (T-3h Input 2)
  3. `3IMG_20MAY2020_0258_L1B_STD_V01R00.h5` (T+3h Verification Target)
  *(Note: T0 Input 3 `3IMG_19MAY2020_2358` is already verified and locally cached)*

### Priority Batch 3: Cyclone TAUKTAE (2021) — Arabian Sea
- **Platform**: INSAT-3D (Geostationary, 82.0°E)
- **Target Ingress**: Up to 4 Granules (~1.24 GB)
  1. `3IMG_16MAY2021_1758_L1B_STD_V01R00.h5` (T-6h Input 1)
  2. `3IMG_16MAY2021_2058_L1B_STD_V01R00.h5` (T-3h Input 2)
  3. `3IMG_16MAY2021_2358_L1B_STD_V01R00.h5` (T0 Input 3 - Re-download due to local LUT corruption)
  4. `3IMG_17MAY2021_0258_L1B_STD_V01R00.h5` (T+3h Verification Target)
- **Contingency Substitution Clause**: If MOSDAC upstream archive exhibits identical `CORRUPT_FILTER_FAILURE` on TAUKTAE calibration tables, TAUKTAE will be immediately halted and replaced with **REMAL (2024)** (3 granules: `1200`, `1500`, `2100` UTC).

### Priority Batch 4: Cyclone MICHAUNG (2023) — Bay of Bengal
- **Platform**: INSAT-3D / INSAT-3DR (Geostationary, 82.0°E / 74.0°E)
- **Target Ingress**: 4 Granules (~1.25 GB)
  1. `3IMG_03DEC2023_1758_L1B_STD_V01R00.h5` (T-6h Input 1)
  2. `3IMG_03DEC2023_2058_L1B_STD_V01R00.h5` (T-3h Input 2)
  3. `3IMG_03DEC2023_2358_L1B_STD_V01R00.h5` (T0 Input 3)
  4. `3IMG_04DEC2023_0258_L1B_STD_V01R00.h5` (T+3h Verification Target)

---

## 3. STRICT SCIENTIFIC & SECURITY GOVERNANCE PROTOCOLS

If approved, the acquisition process will adhere strictly to the following binding constraints:

1. **Zero Financial Cost**: Only products available under free academic/research terms from ISRO MOSDAC will be requested.
2. **Strict Bound**: No more than 14 granules will be downloaded under any circumstances.
3. **Atomic File Ingestion**: Downloads will stream to temporary `.part` files and rename only upon successful SHA-256 and HDF5 checksum verification.
4. **Git Isolation**: All raw granules will reside strictly in `data/raw/mosdac/` which is protected by `.gitignore`.
5. **No Model Alterations**: The 4 model checkpoints remain strictly read-only. No retraining or fine-tuning will take place.
6. **No Primary DB Writes**: The PostgreSQL/PostGIS database `vayumarg` remains strictly read-only.
7. **Immediate Calibrations Quality Gates**: Each granule will be audited immediately upon transfer for `IMG_TIR1_TEMP` lookup table readability. Corrupted files will trigger immediate abort.
8. **Public Release Prohibition**: No raw satellite rasters or proprietary credentials will be committed to Git or pushed remotely.

---

## 4. REQUESTED OWNER AUTHORIZATION FORMAT

To authorize this acquisition, the user should provide explicit approval referencing P1.3B, such as:

> **"I explicitly authorize the bounded acquisition of up to 14 INSAT Level 1B granules from ISRO MOSDAC for the P1.3B multi-cyclone validation study subject to the 10 safety and governance protocols."**
