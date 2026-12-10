# Vayumarg 3.0 — P1.2B Acquisition Ledger: Cyclone BIPARJOY Temporal Pair

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Satellite Data Acquisition  
**Subject**: ISRO MOSDAC INSAT-3DR Granule Downloads for Cyclone BIPARJOY (2023)  
**Status**: `ACQUISITION_SUCCESSFUL`  

---

## 1. Acquisition Authorization & Constraints

- **Authorized Transfers**: Maximum 2 new granules (forming a 3-frame sequence with existing 23:58 UTC granule).
- **Bandwidth Budget**: 1.2 GiB maximum aggregate transfer.
- **Protocol**: Authenticated ISRO MOSDAC REST API with HTTP Range resumption.
- **Staging Directory**: `data/staging/satellite/mosdac_p12b/` (Git-ignored).
- **Target Storm**: Cyclone BIPARJOY (June 2023, Arabian Sea, VSCS mature stage).

---

## 2. Acquired Granule Cryptographic Registry

### 2.1 BIPARJOY Frame 1 (17:58 UTC)
| Property | Value |
|---|---|
| **MOSDAC Granule ID (`gId`)** | `11787480` |
| **Filename** | `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` |
| **Nominal Timestamp** | `2023-06-12T17:58:00Z` |
| **Acquisition Window** | `2023-06-12T17:58:12Z` to `2023-06-12T18:02:30Z` |
| **File Size on Disk** | `294,490,783` bytes (280.85 MiB) |
| **SHA-256 Checksum** | `a56110e54b4b9a8761976e618e10d1bc3ee9d58ac1d1366dc28a876402bd530a` |
| **HDF5 Datasets** | 36 datasets (all root and nested datasets verified accessible) |
| **Radiometric Calibration Tables** | `IMG_TIR1_TEMP`, `IMG_TIR2_TEMP`, `IMG_WV_TEMP`, `IMG_MIR_TEMP` all valid |
| **Temperature Ranges** | TIR1: 179.86–340.06 K, TIR2: 179.93–340.07 K, WV: 179.69–324.69 K, MIR: 179.69–339.79 K |

### 2.2 BIPARJOY Frame 2 (20:58 UTC)
| Property | Value |
|---|---|
| **MOSDAC Granule ID (`gId`)** | `11788602` |
| **Filename** | `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` |
| **Nominal Timestamp** | `2023-06-12T20:58:00Z` |
| **Acquisition Window** | `2023-06-12T20:58:12Z` to `2023-06-12T21:02:30Z` |
| **File Size on Disk** | `296,863,157` bytes (283.11 MiB) |
| **SHA-256 Checksum** | `c6e7102a35296f076fa0090ef6f785618134a07aa4bad35dbb0b5ec74bf099a6` |
| **HDF5 Datasets** | 36 datasets (all root and nested datasets verified accessible) |
| **Radiometric Calibration Tables** | `IMG_TIR1_TEMP`, `IMG_TIR2_TEMP`, `IMG_WV_TEMP`, `IMG_MIR_TEMP` all valid |
| **Temperature Ranges** | TIR1: 179.86–340.06 K, TIR2: 179.93–340.07 K, WV: 179.69–326.95 K, MIR: 179.69–339.79 K |

---

## 3. Bandwidth Accounting

- Total data transferred: `294,490,783 + 296,863,157 = 591,353,940 bytes` (~563.96 MiB).
- Budget: `1,288,490,188 bytes` (1.2 GiB).
- **Budget Consumption**: `46.99%` of authorized allocation.
- Network integrity: Both files completed with zero chunk dropouts and matched HDF5 dataset counts.
