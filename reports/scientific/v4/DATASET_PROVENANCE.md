# Vayumarg 4.0: Scientific Dataset Registry & Provenance Report

**Generated:** 2026-11-22T21:40:00Z  
**Canonical Root:** `C:\Users\astra\Desktop\Project\Vayumarg`  
**Total Cataloged Datasets:** 8  

## 1. Classification & Training Readiness Summary

| Dataset ID | Dataset Name | Classification | Format | Size (GiB) | Usable Samples | Training Suitability |
|---|---|---|---|---|---|---|
| `DS_TCIR_CPAC_IO_SH` | Tropical Cyclone Image and Best Track Dataset (TCIR) - CPAC/IO/SH | `SUPERVISED_READY` | HDF5 | 13.92 GiB | 8740 | HIGH (Standard benchmark for satell |
| `DS_TCIR_NIO_PILOT` | TCIR North Indian Ocean Filtered Pilot Subset | `HISTORICAL_REFERENCE` | HDF5 | 0.005 GiB | 412 | MEDIUM (Useful for quick pilot veri |
| `DS_NASA_CYCLONE_BENCHMARK` | NASA Tropical Cyclone Wind Estimation Competition Dataset | `SUPERVISED_READY` | JPEG (8-bit grayscal | 0.041 GiB | 2500 | HIGH (Primary benchmark for Module  |
| `DS_IBTRACS_NIO_V04R01` | International Best Track Archive for Climate Stewardship (IBTrACS) - North Indian Ocean | `SUPERVISED_READY` | CSV (tabular time-se | 0.026 GiB | 62886 | HIGH (Core dataset for Module B Tra |
| `DS_IBTRACS_PART_INCOMPLETE` | Incomplete IBTrACS Download Chunk (.part) | `INVALID_OR_INCOMPLETE` | CSV.part | 0.024 GiB | N/A | REJECTED (Incomplete transfer artif |
| `DS_INSAT_AUTHENTIC_CROPS` | Authentic INSAT-3D/3DR Storm-Centred Multispectral Crops | `EVALUATION_ONLY` | HDF5 Crops (128x128  | 0.008 GiB | 17 | EVALUATION_ONLY (Sample size N=17 i |
| `DS_INSAT_RAW_GRANULES` | Full-Disk / SGP Level-1B & Level-1C Raw INSAT-3D/3DR Granules | `UNLABELLED_DOMAIN_DATA` | HDF5 Raw Imager Gran | 8.049 GiB | 103 | DOMAIN_PRETRAINING (Requires crop e |
| `DS_INSAT_RAW_INCOMPLETE_PARTS` | Incomplete INSAT Download Artifacts (.part) | `INVALID_OR_INCOMPLETE` | HDF5.part | 0.347 GiB | 3 | REJECTED (Partial network transfers |

---

## 2. Invariant Rules on Incomplete Artifacts

- **Zero Training on `.part` Files:** All `.part` download chunks (e.g., `ibtracs_ni_v04r01.csv.part` [24.3 MB], `3RIMG_04NOV2019_2058_L1C_SGP_V01R00.h5.part` [31.0 MB]) are strictly classified as `INVALID_OR_INCOMPLETE` and quarantined.
- **Independent Label Harmonization:** JTWC 1-minute sustained wind targets and IMD 3-minute sustained wind targets are maintained with distinct agency tags. No blanket 0.88 factor is ever applied.
- **INSAT Evaluation Boundary:** Authentic INSAT crops ($N=17$) are reserved exclusively under `EVALUATION_ONLY` to benchmark cross-sensor generalizability without unregularized over-fitting.
