# P1.3A-G2 CATALOG VERIFICATION REPORT

**Date:** 2026-11-14  
**Milestone:** P1.3A-G2 Catalog Verification  
**Branch:** `feat/v3-p13a-multicyclone-validation-design`  
**Status:** `P1_3A_G2_VERIFIED_AWAITING_AUTHORIZATION`  
**Authorization Gate:** `NO_DOWNLOAD_AUTHORIZATION` (Stopped at gate; zero bytes downloaded)

---

## 1. EXECUTIVE SUMMARY

In accordance with the P1.3A-G2 mandate, we performed a direct, live metadata inspection of the official Indian Space Research Organisation (ISRO) MOSDAC archive (`https://mosdac.gov.in/apios/datasets.json`) using the authenticated search interface, targeting candidate sequences to complete a second 4-frame temporal sequence alongside Cyclone BIPARJOY (2023).

### Key Breakthrough Findings:
1. **Cyclone AMPHAN (2020) — 100% Sequence Feasibility Established**:
   - The existing local anchor file on disk is `data/raw/satellite/insat_real/3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` ($T_0 = \text{2020-05-19 23:58 UTC}$).
   - The platform is **INSAT-3DR** (geostationary orbital slot 74.0°E, product `3RIMG_L1B_STD`).
   - All three missing frames ($T-6\text{h}$, $T-3\text{h}$, and $T+3\text{h}$) were directly discovered, verified, and catalog-confirmed in the official MOSDAC catalog with exact numeric record IDs and HTTPS enclosure links.
2. **Cyclone FANI (2019) — Archive Gap Uncovered**:
   - Querying the MOSDAC archive for `3RIMG_02MAY2019` revealed that no INSAT-3DR observations exist between `17:36 UTC` (record `7206034`) and `22:15 UTC` (record `7206084`).
   - Consequently, the synoptic slots `17:58 UTC` ($T-6\text{h}$) and `20:58 UTC` ($T-3\text{h}$) do not exist in the INSAT-3DR archive for Cyclone FANI.
   - **Scientific Decision**: Cyclone AMPHAN is definitively selected over FANI for the minimum verified acquisition batch.
3. **Minimum Verified Acquisition Batch**:
   - **Cyclone**: AMPHAN (2020)
   - **Batch Size**: Exactly **3 granules**
   - **Total Estimated Download Transfer**: $\sim 935.4\text{ MB}$ ($\sim 0.935\text{ GB}$, estimated at $\sim 311.8\text{ MB}$ per granule; exact file sizes UNKNOWN until retrieved).

---

## 2. DIRECTLY VERIFIED METADATA VS ESTIMATES

| Field | T-6h Input Frame | T-3h Input Frame | T0 Anchor Frame (Local) | T+3h Target Frame |
| :--- | :--- | :--- | :--- | :--- |
| **Cyclone** | AMPHAN (2020) | AMPHAN (2020) | AMPHAN (2020) | AMPHAN (2020) |
| **MOSDAC Record ID (`gId`)** | `8352670` (VERIFIED) | `8353049` (VERIFIED) | `8353650` (VERIFIED) | `8354282` (VERIFIED) |
| **Granule Filename** | `3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5` | `3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5` | `3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5` | `3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5` |
| **Platform** | `INSAT-3DR` (74.0°E) | `INSAT-3DR` (74.0°E) | `INSAT-3DR` (74.0°E) | `INSAT-3DR` (74.0°E) |
| **Dataset ID** | `3RIMG_L1B_STD` | `3RIMG_L1B_STD` | `3RIMG_L1B_STD` | `3RIMG_L1B_STD` |
| **Nominal Observation UTC** | `2020-05-19T17:58:00Z` | `2020-05-19T20:58:00Z` | `2020-05-19T23:58:00Z` | `2020-05-20T02:58:00Z` |
| **Catalog Availability** | Available (ISRO MOSDAC) | Available (ISRO MOSDAC) | On Local Disk (Verified) | Available (ISRO MOSDAC) |
| **Evidence URL** | `https://mosdac.gov.in/uops/?metaid=8352670` | `https://mosdac.gov.in/uops/?metaid=8353049` | `data/raw/satellite/insat_real/` | `https://mosdac.gov.in/uops/?metaid=8354282` |
| **Source Byte Size** | UNKNOWN (Est. $\sim 311.8\text{ MB}$) | UNKNOWN (Est. $\sim 311.8\text{ MB}$) | `327,143,194` bytes (Verified) | UNKNOWN (Est. $\sim 311.8\text{ MB}$) |
| **Local Status** | Missing (Requires Acquisition) | Missing (Requires Acquisition) | Present (`SHA-256: 90b1ad0b...`) | Missing (Requires Acquisition) |

---

## 3. CANONICAL MODEL RECONCILIATION & FROZEN CONTRACTS

The 4 protected model checkpoints were verified directly against `reports/v3/checkpoint_cloud_registry_v3.json` and hashed on disk:

| Model ID | Relative Path | Verified SHA-256 | Contract Tensor Shape |
| :--- | :--- | :--- | :--- |
| `satellite_cnn_best` | `models/vayumarg/vision/satellite_cnn_best.pt` | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | `[1, 1, 128, 128]` |
| `satellite_convlstm_best` | `models/vayumarg/vision/satellite_convlstm_best.pt` | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | `[1, 3, 1, 64, 64]` |
| `track_gru_best` | `models/vayumarg/track_gru_best.pt` | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | `[1, 8, 10]` |
| `track_hybrid_residual_best` | `models/vayumarg/track_hybrid_residual_best.pt` | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | `[1, 8, 10]` |

### Frozen Geometry & Preprocessing Contracts:
- **Physical Crop Engine**: $201 \times 201$ grid nodes over an $800\text{ km}$ nominal extent at $4.0\text{ km}$ nominal output pitch.
- **ConvLSTM Model Input**: 3 temporal frames, single TIR-1 channel, resampled to $64 \times 64$, standardized with `mean = 0.45` and `std = 0.22`.
- **Database Safety**: Persistent PostGIS research database `vayumarg` (1,860 storms, 104,374 observations) preserved strictly read-only on port 5433.

---

## 4. VALIDATION & TEST EXECUTION METRICS

1. **Focused Gate-1 Validator (`scripts/verification/verify_p13a_g1.py --verify-local`)**:
   - `static_manifest_valid`: `true`
   - `local_models_verified`: `true`
   - `catalog_verified_count`: `3`
   - `acquisition_ready`: `false`
   - `verdict`: `P1_3A_G1_CONDITIONAL`
   - `errors`: `[]` (zero errors)
2. **Targeted Unit Tests (`tests/unit/test_p13a_g1_manifest.py`)**:
   - `10 passed in 0.29s` (100% pass)
3. **Full VAYUMARG Regression Suite (`pytest -q`)**:
   - `248 passed, 1 warning in 107.93s` (100% pass across all integration and unit modules)

---

## 5. REMAINING BLOCKERS & OWNER AUTHORIZATION REQUEST

### Remaining Blockers:
1. **Explicit Owner Acquisition Authorization**: No downloads can occur without written owner approval for the 3 verified AMPHAN granules.
2. **Unverified Records for Remaining Cohort**: TAUKTAE (known calibration table defect) and MICHAUNG (0 local frames) remain `CATALOG_NOT_VERIFIED` in the long-range planning ledger.

### Owner-Authorization Request Template:
> **"I explicitly authorize the bounded acquisition of the 3 verified ISRO MOSDAC INSAT-3DR Level 1B granules for Cyclone AMPHAN (Record IDs: 8352670, 8353049, 8354282; estimated ~935 MB total transfer) under the strict non-negotiable governance protocols: atomic download, SHA-256 verification, zero database writes, and zero model retraining."**
