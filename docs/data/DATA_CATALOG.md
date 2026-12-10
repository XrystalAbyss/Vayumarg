# VAYUMARG 3.0 — Scientific Data Catalog & Provenance Register

**Document ID:** `DOC-DAT-001`  
**Classification:** Scientific Data Catalog (Single Source of Truth)  
**Milestone:** P1.3I-R Authoritative Reconciliation & Safe Handoff  
**Last Updated:** 2026-11-15  
**Governing Branch:** `chore/v3-p13i-knowledge-consolidation` (base: `45406f8`)  

---

## 1. Data Governance Principles

The Vayumarg data foundation operates under strict scientific reproducibility rules:
1. **Raw Source Immutability:** Raw satellite granules (HDF5) and official best-track archives (IBTrACS/IMD) are never modified in-place or re-interpolated without explicit versioning.
2. **Cryptographic Lineage:** Every external ingestion is logged in a machine-readable JSON manifest containing SHA-256 hashes, byte sizes, and acquisition timestamps.
3. **Preservation of Native Standards:** IMD 3-minute sustained winds and JTWC 1-minute sustained winds must remain attributed to their originating agencies without ad-hoc mathematical harmonisation.
4. **Retrospective Benchmark Classification:** All spatial satellite sequences are evaluated as retrospective benchmarks centered on post-season best-track coordinates.

---

## 2. Core Datasets Catalog

### 2.1 NOAA IBTrACS v04r01 (North Indian Ocean Basin)

- **Source Provider:** NOAA National Centers for Environmental Information (NCEI) / WMO RSMC New Delhi.
- **Geographical Domain:** North Indian Ocean (`BOB` - Bay of Bengal, `ARB` - Arabian Sea, `NIO` - Composite).
- **Temporal Coverage:** 1980 to 2024 (comprehensive historical baseline).
- **Observation Frequency:** Standard synoptic intervals (00:00, 03:00, 06:00, 09:00, 12:00, 15:00, 18:00, 21:00 UTC).
- **Wind Conventions Present:**
  - `wmo_wind` / `agency_wind` from IMD: 3-minute sustained winds (knots).
  - `usa_wind` from JTWC: 1-minute sustained winds (knots).
- **File Format & Ingestion:** Raw CSV / NetCDF parsed into PostgreSQL `storms` and `observations` tables.
- **Manifest Reference:** `data/manifests/ibtracs_ni_v04r01_manifest.json` (6,444 fixes indexed).
- **Usage Constraints:** Primary training source for `track_gru_best.pt`; authoritative ground truth for historical cyclone track evaluation.

---

### 2.2 ISRO MOSDAC INSAT-3DR Level-1B Satellite Granules

- **Source Provider:** ISRO Space Applications Centre (SAC) / MOSDAC portal.
- **Instrument:** INSAT-3DR Meteorological Imager.
- **Spectral Bands Ingested:**
  - `TIR-1` (Thermal Infrared 1): $10.8\,\mu\text{m}$ (Nominal spatial resolution: $4\text{ km}$).
  - `TIR-2` (Thermal Infrared 2): $12.0\,\mu\text{m}$ (Nominal spatial resolution: $4\text{ km}$).
  - `MIR` (Middle Infrared): $3.9\,\mu\text{m}$ (Nominal spatial resolution: $4\text{ km}$).
  - `WV` (Water Vapor): $6.9\,\mu\text{m}$ (Nominal spatial resolution: $8\text{ km}$).
- **Scanning Modes Authenticated:**
  - `FULL_DISK`: Full Indian Ocean disk (scan duration: $\approx 25\text{--}27\text{ minutes}$).
  - `RAPID_SCAN`: Targeted regional sector scan over active cyclonic storm (scan duration: $\mathbf{4\text{ minutes } 17\text{ seconds}}$).
- **Storage Location:** `data/raw/` (authentic HDF5 assets) and `data/processed/` (cropped $64 \times 64$ tensors).
- **Integrity Status:** Verified with cryptographic checksums against official MOSDAC server responses.
- **Usage Constraints:** High-resolution spatial inputs for Module A ConvLSTM and ResNet-18 inference.

---

### 2.3 NASA IMPACT / NOAA GOES Clean IR Benchmark Subset

- **Source Provider:** NASA IMPACT / NOAA Satellite Data.
- **Content:** Storm-centered Clean Infrared ($10.3 - 10.4\,\mu\text{m}$) images with paired JTWC maximum sustained wind speed labels (1-minute knots).
- **Sample Count:** 2,500 curated training/validation samples.
- **Model Trained:** Training source for `satellite_cnn_best.pt` (`CycloneCNNRegressor`, ResNet-18).
- **Usage Constraints:** Distinguish from legacy synthetic TCIR pilot; zero-shot transfer to INSAT-3DR TIR-1 ($10.8\,\mu\text{m}$) exhibits significant domain shift (MAE $23.97\text{ kt}$, $r=0.1504$).

---

## 3. Cryptographic Manifest Registry

All raw and processed scientific assets are tracked through the following authoritative manifest files in `data/manifests/`:

| Manifest Filename | Byte Size | Scope & Description | Governing Milestone |
|---|---|---|---|
| `ibtracs_ni_v04r01_manifest.json` | 867 B | IBTrACS North Indian Ocean canonical ingestion record | F0.1 / P1.1 |
| `p12e_r_reconciliation_ledger.json` | 10,987 B | Biparjoy authentic granule chronology and calibration ledger | P1.2E-R |
| `p13b_amphan_crop_manifest.json` | 7,274 B | 4-frame temporal sequence crops for AMPHAN TIR-1, TIR-2, MIR, WV | P1.3B |
| `p13c_two_cyclone_benchmark_manifest.json` | 4,796 B | BIPARJOY & AMPHAN two-cyclone frozen benchmark evaluation ledger | P1.3C |
| `p13d_scientific_correction_manifest.json` | 5,454 B | Audit ledger for wind averaging factor correction & causal validation | P1.3D |
| `p13d_numerical_audit.json` | 17,250 B | Complete Suite A & Suite B numerical metric audit for BIPARJOY and AMPHAN | P1.3D |
| `p13e_module_a_benchmark_manifest.json` | 24,500 B | Module A ResNet-18 cross-sensor transfer benchmark on INSAT-3DR | P1.3E |
| `p13f_forecast_evaluation_manifest.json` | 14,800 B | Module B 1,216 test window evaluation ledger across 51 test storms | P1.3F |

---

## 4. Evaluated Storm Case Studies (N=2 Retrospective Benchmark)

> [!IMPORTANT]
> **Observation Span vs Forecast Horizon Distinction:**
> - **Total Sequence Duration:** **9.0 hours** from earliest historical input frame $T_1$ (17:58 UTC) to target verification frame $T_4$ (02:58 UTC next day).
> - **Historical Input Duration:** **6.0 hours** across three historical frames: $T_1$ (17:58 UTC, $T_0-6\text{h}$), $T_2$ (20:58 UTC, $T_0-3\text{h}$), and $T_3$ (23:58 UTC, $T_0$).
> - **Forecast Horizon:** **3.0 hours** lead time from forecast issue time $T_3$ ($T_0$, 23:58 UTC) to target validity time $T_4$ (02:58 UTC next day).

### 4.1 Cyclone BIPARJOY (Arabian Sea, June 2023)
- **NOAA SID:** `2023156N10067`
- **Peak IMD Classification:** Extremely Severe Cyclonic Storm (ESCS).
- **Chronology & Observation Span:** **2023-06-12 17:58 UTC to 2023-06-13 02:58 UTC** (9.0-hour total sequence duration; 3.0-hour forecast lead from 23:58 to 02:58 UTC).
- **Authentic Satellite Granules & Measured Scan Durations (source: `data/manifests/p12e_r_reconciliation_ledger.json`):**
  - $T_1$ (2023-06-12 17:58 UTC): `3RIMG_12JUN2023_1758_L1B_STD_V01R00.h5` — Scan duration: **258 seconds (4m 18s)** (17:58:29 to 18:02:47 UTC)
  - $T_2$ (2023-06-12 20:58 UTC): `3RIMG_12JUN2023_2058_L1B_STD_V01R00.h5` — Scan duration: **258 seconds (4m 18s)** (20:58:31 to 21:02:49 UTC)
  - $T_3$ / $T_0$ (2023-06-12 23:58 UTC): `3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5` — Scan duration: **257 seconds (4m 17s)** (23:58:30 to 00:02:47 UTC)
  - $T_4$ / Target (2023-06-13 02:58 UTC): `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` — Scan duration: **257 seconds (4m 17s)** (02:58:30 to 03:02:47 UTC)
- **Ground Truth Intensity at $T_4$ (2023-06-13 03:00 UTC):**
  - IMD Ground Truth (3-min MSW): $85.0\text{ kt}$
  - JTWC Ground Truth (1-min MSW): $88.0\text{ kt}$
  - ConvLSTM native 1-min prediction: $77.69\text{ kt}$ (Error vs JTWC: $\mathbf{-10.31\text{ kt}}$, $-11.7\%$)

### 4.2 Cyclone AMPHAN (Bay of Bengal, May 2020)
- **NOAA SID:** `2020136N10087`
- **Peak IMD Classification:** Super Cyclonic Storm (SuCS).
- **Chronology & Observation Span:** **2020-05-19 17:58 UTC to 2020-05-20 02:58 UTC** (9.0-hour total sequence duration; 3.0-hour forecast lead from 23:58 to 02:58 UTC).
- **Authentic Satellite Granules & Measured Scan Durations (source: HDF5 header audit in `reports/v3/P1_3D_CAUSALITY_AND_ORACLE_AUDIT.md`):**
  - $T_1$ (2020-05-19 17:58 UTC): `AMPHAN_20200519_1758_MULTICHANNEL.h5` (derived from `3RIMG_19MAY2020_1758_L1B_STD_V01R00.h5`)
  - $T_2$ (2020-05-19 20:58 UTC): `AMPHAN_20200519_2058_MULTICHANNEL.h5` (derived from `3RIMG_19MAY2020_2058_L1B_STD_V01R00.h5`)
  - $T_3$ / $T_0$ (2020-05-19 23:58 UTC): `AMPHAN_20200519_2358_MULTICHANNEL.h5` — Scan duration: **257 seconds (4m 17s)** (23:58:07 to 00:02:24 UTC, HDF5 global attribute `Product_Type: RAPID_SCAN`)
  - $T_4$ / Target (2020-05-20 02:58 UTC): `AMPHAN_20200520_0258_MULTICHANNEL.h5` — Scan duration: **257 seconds (4m 17s)** (02:58:07 to 03:02:24 UTC, HDF5 global attribute `Product_Type: RAPID_SCAN`)
- **Ground Truth Intensity at $T_4$ (2020-05-20 03:00 UTC):**
  - IMD Ground Truth (3-min MSW): $90.0\text{ kt}$ (best track synoptic $95.0\text{ kt}$)
  - JTWC Ground Truth (1-min MSW): $98.0\text{ kt}$ (interpolated `USA_WIND`)
  - ConvLSTM native 1-min prediction: $74.55\text{ kt}$ (Error vs JTWC: $\mathbf{-23.45\text{ kt}}$, $-23.9\%$)
