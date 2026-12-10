# E3C-R2 Scan-Time Causality Root Cause & Correction

**Date:** 2026-11-30  
**Affected Function:** `get_insat_scan_metadata()` in `src/vayumarg/ml/experimental_e2.py`

## 1. Root Cause

`get_insat_scan_metadata()` previously initialized `scan_start = nominal_start_dt` and fell back to `scan_end = scan_start + timedelta(minutes=27)` whenever `Acquisition_End_Time` was missing from both the derived crop and any raw source granule on disk.

As a result, `BIPARJOY_20230612_2058_MULTICHANNEL.h5` (which has no `Acquisition_Start_Time` or `Acquisition_End_Time` in its crop attributes and no raw `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` granule on disk) received a synthetic `scan_end_time_utc = 2023-06-12T21:25:00+00:00`, which was treated as causal evidence in `ISSUANCE_AWARE_ANALYSIS` and `ReplayService`.

## 2. Correction

1. Removed `scan_end = scan_start + timedelta(minutes=27)` completely.
2. Separated `nominal_filename_time_utc`, `scan_start_time_utc`, `scan_end_time_utc`, `product_creation_time_utc`, and `ingestion_time_utc` (`None`).
3. Tagged every metadata lookup with `metadata_provenance_status`:
   - `MEASURED_SOURCE`: backed by actual raw source granule attributes on disk (or verified `source_granule_sha256` matching the raw granule).
   - `INFERRED_NOMINAL`: only nominal filename timestamp exists (`scan_end_time_utc = None`).
   - `UNVERIFIED`: neither measured nor nominal time exists.
4. `ISSUANCE_AWARE_ANALYSIS` in `POST /v1/analysis` now requires `metadata_provenance_status == "MEASURED_SOURCE"` and `scan_end_time_utc is not None`, returning HTTP `422 SCAN_END_UNVERIFIED` otherwise (without running model inference).
5. `RETROSPECTIVE_IMAGE_ANALYSIS` preserves archival demos for `satellite_cnn` (`RETROSPECTIVE_ARCHIVAL_ANALYSIS`, `INFERRED_NOMINAL`).
