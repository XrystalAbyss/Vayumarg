# VAYUMARG 3.0 — G2.4R INSAT MULTI-CYCLONE DATASET EXPANSION FEASIBILITY STUDY
**Document Version:** 1.0.0-final  
**Lead Auditor:** Principal Tropical Cyclone Research Scientist & Remote-Sensing Calibration Engineer  
**Date:** November 15, 2026  
**Status:** Feasibility & Planning Specification (Zero Active Satellite Downloads Authorized)

---

## 1. Executive Summary & Objective

VAYUMARG 3.0 currently demonstrates zero-shot cross-sensor domain transfer using a CNN trained on NOAA GOES Clean IR Band 13 (10.3 µm) and evaluated on ISRO INSAT-3DR/3DS TIR-1 (10.8 µm). While ordinal intensity ranking is preserved on intense maritime cyclones, a systematic underestimation bias exists due to sensor spectral response differences, spatial MTF differences, and calibration LUT lower-bound clamping (179.86 K).

To transition from academic zero-shot demonstration to operational meteorological guidance, this study designs an authentic multi-cyclone expansion protocol acquiring **30 to 50 North Indian Ocean (NIO) tropical cyclones** observed by the ISRO INSAT constellation (INSAT-3D, INSAT-3DR, and INSAT-3DS) across the 2014–2024 seasons.

---

## 2. Sensor & Archive Specifications

### 2.1 Satellite Platforms & Sensors
1. **INSAT-3D (Launched 2013):** Operational 2014–2024, geostationary orbit at 82.0°E.
2. **INSAT-3DR (Launched 2016):** Operational 2016–present, geostationary orbit at 74.0°E.
3. **INSAT-3DS (Launched 2024):** Operational 2024–present, geostationary orbit at 82.0°E.

### 2.2 Data Product Family
- **Product Code:** `3RIMG_L1B_STD` (INSAT-3DR), `3DIMG_L1B_STD` (INSAT-3D), `3SIMG_L1B_STD` (INSAT-3DS).
- **Format:** Hierarchical Data Format 5 (HDF5).
- **Core Spectral Channels:**
  - **TIR-1 (Thermal Infrared 1):** 10.8 µm, 4 km spatial resolution at nadir.
  - **TIR-2 (Thermal Infrared 2):** 12.0 µm, 4 km spatial resolution at nadir (split-window moisture correction).
  - **WV (Water Vapor):** 6.8 µm, 8 km spatial resolution (coregistered to 4 km grid).
  - **MIR (Middle Infrared):** 3.9 µm, 4 km spatial resolution.
  - **VIS (Visible):** 0.65 µm, 1 km spatial resolution (daytime only).

---

## 3. Storage, Bandwidth & Transfer Budgets

| Parameter | Per Granule | Per Cyclone (12 frames) | 35-Cyclone Target | 50-Cyclone Target |
| :--- | :---: | :---: | :---: | :---: |
| **Raw L1B HDF5 Archive** | ~280 MB – 320 MB | ~3.5 GB | ~122.5 GB | ~175.0 GB |
| **Physical 201×201 Multi-Channel Crops** | ~650 KB – 750 KB | ~8.5 MB | ~297.5 MB | ~425.0 MB |
| **Normalized 64×64 ConvLSTM Tensors** | ~50 KB | ~600 KB | ~21.0 MB | ~30.0 MB |
| **MOSDAC Web Portal Downloads** | 1 granule | 12 granules | 420 granules | 600 granules |
| **Download Time @ 50 Mbps** | ~48 seconds | ~9.5 minutes | ~5.6 hours | ~8.0 hours |

*Storage Strategy:* Raw granules are processed through the standardized physical cropping pipeline (`extract_insat_multichannel_crop.py`) immediately upon ingest. The raw 300 MB granules are archived to cold storage/external disk, while the lightweight 201×201 physical crops (~700 KB) are retained in active repository storage.

---

## 4. Candidate Cyclone Selection Protocol (2014–2024)

### 4.1 Eligibility Criteria
1. **Basin:** Strictly North Indian Ocean (Arabian Sea and Bay of Bengal).
2. **Intensity:** Cyclonic Storm (CS) or higher ($\ge 34\text{ kt}$ IMD 3-minute sustained wind).
3. **Maritime Exposure:** Minimum 24 continuous hours over open water prior to landfall.
4. **Cadence:** Granules spaced at standard 3-hour or 1-hour synoptic intervals.

### 4.2 Candidate Cyclone Pool (36 Exemplars)
- **Bay of Bengal (22 storms):**
  - Super Cyclonic Storms / ESCS: HUDHUD (2014), FANI (2019), AMPHAN (2020), MOCHA (2023).
  - Very Severe Cyclonic Storms: ROANU (2016), VARDAN (2016), TITLI (2018), GAJA (2018), BULBUL (2019), YAAS (2021), ASANI (2022), MANDOUS (2022), MICHAUNG (2023), REMAL (2024), DANA (2024).
  - Severe / Moderate Cyclonic Storms: KOMEN (2015), KYANT (2016), NADA (2016), MORA (2017), PHETHAI (2018), JAWAD (2021), SITRANG (2022).
- **Arabian Sea (14 storms):**
  - Super Cyclonic Storms / ESCS: NILOFAR (2014), CHAPALA (2015), MEGH (2015), KYARR (2019), MAHA (2019), TAUKTAE (2021), BIPARJOY (2023).
  - Very Severe Cyclonic Storms: ASHOBAA (2015), SAGAR (2018), MEKUNU (2018), LUBAN (2018), VAYU (2019), HIKAA (2019), NISARGA (2020), SHAHEEN (2021), TEJ (2023).

---

## 5. Quality Control & Calibration Protocol

1. **LUT Lower-Bound Clamping Detection:** Identify pixels reaching the 179.86 K floor. Flag convective cores where overshooting cloud tops exceed sensor dynamic range.
2. **Missing-Pixel Screening:** Any crop with $>1.0\%$ missing or corrupted scanlines is rejected.
3. **Coregistration Validation:** Cross-correlation between TIR-1 and TIR-2/WV channels must exceed $r = 0.95$ on high-contrast cloud boundaries.
4. **Landmass Contamination:** Automated coastline masking to flag overland post-landfall dissipation (preventing errors such as DANA overland evaluation).

---

## 6. Model Training & Partitioning Strategy

1. **Storm-Disjoint Splitting:**
   - **Training Set (70%):** ~25 cyclones. Used for CNN feature extractor fine-tuning and ConvLSTM sequence learning.
   - **Validation Set (15%):** ~5 cyclones. Used for early stopping, learning rate scheduling, and hyperparameter tuning.
   - **Held-Out Test Set (15%):** ~5 cyclones. Strictly unseen cyclones evaluated only after training is completely sealed.
2. **Loss Formulation for Dual Heads:**
   - Multi-task loss: $\mathcal{L} = \mathcal{L}_{\text{MSE}}(\hat{v}_{\text{reg}}, v) + \lambda \mathcal{L}_{\text{CE}}(\hat{c}_{\text{cls}}, c)$.
   - Prevents the dual-head discrepancy observed in zero-shot models where regression and classification heads gave divergent categories.

---

## 7. Acquisition Boundaries & Next Steps

> [!IMPORTANT]
> This document is an architectural and feasibility specification. In strict adherence to project directives, **zero network connections or data downloads to MOSDAC have been initiated during milestone G2.4R**. Formal acquisition will only commence upon explicit owner authorization in milestone P1.4.
