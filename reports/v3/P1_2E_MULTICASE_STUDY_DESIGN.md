# VAYUMARG 3.0 — P1.2E REPORT 7: MULTI-CASE VALIDATION PROTOCOL & RESEARCH DESIGN

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Statistical Evaluation Lead  
**Verdict**: `MULTICASE_PROTOCOL_READY`  

---

## 1. Executive Summary

A single forecast case ($N=1$, Cyclone BIPARJOY) is insufficient to draw statistically robust conclusions regarding model skill, bias, or operational viability. Treating 4,096 spatial pixels as independent observations commits a severe pseudo-replication fallacy.

This protocol designs a comprehensive, bounded multi-case evaluation study across diverse North Indian Ocean tropical cyclones without downloading data or mutating models. The study defines strict storm-level clustering, dual-agency wind validation, and non-parametric statistical hypothesis testing.

---

## 2. Cyclone Cohort Selection & Diversity Matrix

To ensure broad representativeness across basin geometry, seasonality, and storm intensity, five distinct cyclone cases are selected for the future study:

| Cyclone Name | Basin | Season / Year | Peak Intensity (IMD / JTWC) | Primary Sensor | Synoptic Regime |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **FANI** | Bay of Bengal | Pre-Monsoon (May 2019) | $115\text{ kt (3m)} / 150\text{ kt (1m)}$ | INSAT-3D / 3DR | Rapid Intensification, Category 5 equiv. |
| **AMPHAN** | Bay of Bengal | Pre-Monsoon (May 2020) | $130\text{ kt (3m)} / 145\text{ kt (1m)}$ | INSAT-3DR | Super Cyclonic Storm, Large eye |
| **TAUKTAE** | Arabian Sea | Pre-Monsoon (May 2021) | $100\text{ kt (3m)} / 115\text{ kt (1m)}$ | INSAT-3D / 3DR | Coast-parallel track, High shear |
| **BIPARJOY** | Arabian Sea | Monsoon-Onset (June 2023) | $90\text{ kt (3m)} / 105\text{ kt (1m)}$ | INSAT-3DR | Slow translation, Extended lifecycle |
| **MICHAUNG** | Bay of Bengal | Post-Monsoon (Dec 2023) | $55\text{ kt (3m)} / 60\text{ kt (1m)}$ | INSAT-3D / 3DR | Moderate intensity, Heavy coastal rain |

---

## 3. Data Specification & Ingestion Requirements

### 3.1 Temporal Sequence Structure per Case
Each evaluation case requires exactly **4 consecutive, authentic geostationary Level 1B granules** sampled at a nominal $3\text{-hour}$ ($180\text{ min}$) cadence:
- $T_{-6\text{h}}$: Input Frame 1 ($t = 0$)
- $T_{-3\text{h}}$: Input Frame 2 ($t = 1$)
- $T_{0}$: Input Frame 3 ($t = 2$, Issue Time Reference)
- $T_{+3\text{h}}$: Target Verification Frame ($t = 3$, $+3\text{h}$ Forecast Horizon)

Total data footprint for 5 cases (20 granules):
- Raw L1B Storage: $\sim 6.0\text{ GB}$ (in private, git-ignored storage)
- Processed Crops Storage: $\sim 15\text{ MB}$

### 3.2 Granule Quality Acceptance Thresholds
1. **Cadence Tolerance**: Acquisition midpoint within $\pm 15\text{ minutes}$ of nominal synoptic slot ($00, 03, 06, 09, 12, 15, 18, 21\text{ UTC}$).
2. **Channel Completeness**: Uncorrupted decompression of all 6 imager channels (`VIS`, `SWIR`, `MIR`, `TIR1`, `TIR2`, `WV`).
3. **Radiometric Quality**: Verified non-corrupted temperature LUTs with valid range $[175\text{ K}, 345\text{ K}]$.
4. **Spatial Mask Validity**: Combined valid pixel mask $\ge 95.0\%$ over the $800\text{ km} \times 800\text{ km}$ storm crop.

---

## 4. Dual-Track Evaluation Framework

### Track 1: Spatiotemporal Image-Field Forecast Evaluation
Evaluates predicted cloud fields against observed target crops across both **Oracle-Centered** and **Earth-Fixed** grids:
- **Pixel-level Metrics**: MSE, RMSE, MAE, PSNR (referenced to both $130\text{ K}$ and empirical range).
- **Structural Metrics**: Multi-scale SSIM, Fractions Skill Score (FSS at $37.5\text{ km}$ and $62.5\text{ km}$), Convective Core IoU ($T < 220\text{ K}$).
- **Mandatory Baselines**:
  1. *Persistence-0*: $T_0$ frame.
  2. *Linear Trend*: $T_0 + (T_0 - T_{-3\text{h}})$.
  3. *Advective Persistence*: Translated by pre-issue track vector $(\Delta x, \Delta y)$ from $T_{-3\text{h}} \to T_0$.

### Track 2: Cyclone Intensity Estimation Evaluation
- **Dual Accounting**:
  - *Primary Standard*: Homogenous 1-minute comparison against JTWC Best-Track fixes.
  - *Secondary Standard*: Regional 3-minute comparison against IMD RSMC Best-Track fixes, flagged `INTENSITY_COMPARISON_UNSTANDARDIZED` unless empirical basin conversions are formalized.
- **Metrics**: Signed Intensity Error, Absolute Intensity Error, Skill Score relative to Intensity Persistence.

---

## 5. Statistical Hypothesis Testing & Aggregation Plan

To avoid pseudo-replication:
1. **Cluster Unit**: The storm case ($N=5$), not individual pixels.
2. **Primary Hypothesis Test**:
   Two-tailed Wilcoxon signed-rank test comparing ConvLSTM RMSE against Persistence-0 RMSE:
   $$H_0: \text{Median}(\text{RMSE}_{\text{ConvLSTM}} - \text{RMSE}_{\text{Pers}}) = 0$$
   $$H_1: \text{Median}(\text{RMSE}_{\text{ConvLSTM}} - \text{RMSE}_{\text{Pers}}) < 0$$
3. **Uncertainty Quantification**: Clustered bootstrap ($10,000$ iterations) over cases to construct $95\%$ confidence intervals for mean skill score:
   $$\text{SS}_{\text{pers}} = 1 - \frac{\sum_{i=1}^N \text{MSE}_{\text{ConvLSTM}, i}}{\sum_{i=1}^N \text{MSE}_{\text{Pers}, i}}$$

---

## 6. Execution Governance

- **Zero-Download Policy**: No satellite granules shall be downloaded until the project owner explicitly authorizes the multi-case cohort acquisition.
- **Model Freeze**: No retraining, tuning, or architecture revisions shall occur prior to establishing multi-case baseline evidence.
