# VAYUMARG 3.0 — Gate D0.1 Data & Workspace Inventory

**Generated (UTC):** 2026-11-28T15:36:48Z
**Canonical Root:** `C:\Users\astra\Desktop\Project\Vayumarg`

## 1. Disk & Capacity Summary

- **Canonical Repo Size:** 41.866 GiB (42,484 files)
- **Drive Total / Free:** 475.67 GiB / 222.62 GiB
- **Reserved Safety Capacity:** 40.0 GiB
- **Usable Disk Budget:** 182.62 GiB

## 2. Top-Level Directory Breakdown (Why the Repo is ~41.8 GiB)

| Directory | Size (GiB) | Files |
|---|---:|---:|
| `data/` | 34.317 | 3,003 |
| `.venv/` | 4.737 | 25,053 |
| `models/` | 2.244 | 56 |
| `frontend/` | 0.297 | 11,111 |
| `archive/` | 0.124 | 976 |
| `reports/` | 0.054 | 880 |
| `.git/` | 0.041 | 244 |
| `.playwright-mcp/` | 0.021 | 270 |
| `docs/` | 0.009 | 89 |
| `hackathon/` | 0.006 | 43 |
| `tests/` | 0.003 | 187 |
| `submission/` | 0.002 | 24 |
| `src/` | 0.002 | 172 |
| `scripts/` | 0.002 | 243 |

## 3. File-Type Breakdown

| Category | Count | Size (GiB) |
|---|---:|---:|
| `hdf5` | 241 | 29.7802 |
| `archives` | 8 | 4.1419 |
| `satellite_images_arrays` | 4,364 | 0.1264 |
| `csv_parquet` | 58 | 0.0486 |
| `download_manifests` | 65 | 0.0101 |
| `model_checkpoints` | 56 | 2.2444 |
| `incomplete_part_tmp` | 4 | 0.3712 |

## 4. Incomplete `.part`/`.tmp` Files

- `data/raw/ibtracs_ni_v04r01.csv.part` (25,493,504 bytes)
- `data/raw/satellite/insat/p15e_1/3RIMG_04NOV2019_2058_L1C_SGP_V01R00.h5.part` (32,505,856 bytes)
- `data/raw/satellite/insat_real/3RIMG_27MAY2024_1915_L1B_STD_V01R00.h5.part` (31,457,280 bytes)
- `data/raw/satellite/insat_real/3SIMG_29NOV2024_2330_L1B_STD_V01R00.h5.part` (309,133,312 bytes)

## 5. Dataset Breakdown

| Dataset | Source | Product | Files | Raw (GiB) | Compressed (GiB) | Verified | Corrupt | Missing | Usability |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| INSAT-3DR L1C_SGP (P15B Pilot: OCKHI/TITLI/KYARR) | ISRO MOSDAC | `3RIMG_L1C_SGP` | 60 | 3.125 | 0.000 | 60 | 0 | 1,539 | `USABLE_AFTER_CROPPING_AND_CALIBRATION_CHECK` |
| INSAT-3DR L1C_SGP (P15D-A Multi-Storm Cohort) | ISRO MOSDAC | `3RIMG_L1C_SGP` | 112 | 7.399 | 0.000 | 112 | 0 | 0 | `USABLE_AFTER_CROPPING_AND_CALIBRATION_CHECK` |
| INSAT-3DR L1C_SGP (P15E-1 High-Intensity Cohort) | ISRO MOSDAC | `3RIMG_L1C_SGP` | 32 | 1.912 | 0.000 | 32 | 0 | 80 | `PARTIAL_COHORT_USABLE` |
| INSAT-3DR/3DS L1B_STD (Diagnostic Reference Granules) | ISRO MOSDAC | `3RIMG_L1B_STD / 3SIMG_L1B_STD` | 6 | 1.658 | 0.000 | 6 | 0 | 2 | `DIAGNOSTIC_ONLY_2_PART_INCOMPLETE` |
| TCIR Authentic Archive (CPAC_IO_SH) | NTU TCIR (Chen et al.) | `TCIR-CPAC_IO_SH.h5` | 1 | 13.920 | 4.140 | 1 | 0 | 0 | `READY_FOR_NIO_EXTRACTION_AND_TRAINING` |
| TCIR NIO Synthetic Pilot (DO NOT TRAIN) | Historical Synthetic Pilot | `tcir_nio_pilot.h5` | 1 | 0.005 | 0.000 | 0 | 0 | 0 | `EXCLUDED_SYNTHETIC_PILOT` |
| NASA Tropical Cyclone Competition (Small Pilot) | NASA Radiant MLHub | `GOES-16/Himawari-8 IR Band 13` | 2,500 | 0.041 | 0.000 | 2,500 | 0 | 0 | `LEGACY_SMALL_PILOT_ONLY` |
| Wind Forecast / Best-Track Dataset (Module B) | IBTrACS v04r01 / IMD | `wind_forecast_manifest_v4_2b.csv` | 1 | 0.001 | 0.000 | 1 | 0 | 0 | `NEEDS_SINGLE_CONVENTION_IMD_3MIN_CONTRACT` |
