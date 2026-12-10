# VAYUMARG 3.0 — P1.2E REPORT 2: PRE-REGISTRATION CHRONOLOGY & CAUSALITY AUDIT

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Research Reproducibility Engineer  
**Verdict**: `EVALUATION_CAUSALITY_VERIFIED` (Classification: `RETROSPECTIVE_PRE_REGISTERED_SINGLE_CASE_EVALUATION`)  

---

## 1. Executive Summary

A core vulnerability in retrospective meteorological machine learning is post-hoc target leakage—where model parameters, preprocessing thresholds, or coordinate cropping are adjusted after inspecting the target verification observation.

This audit investigated the physical and cryptographic timeline of the P1.2D experiment. By cross-referencing Git commit history, filesystem timestamps, execution logs, and cryptographic hashes, this audit confirms:
1. The model forward pass was executed and its prediction was locked in the repository **prior to the download of the target granule**.
2. Strict physical temporal causality was enforced: issue time succeeded the completion of the input satellite scan.
3. Because the evaluation evaluates a historical event (June 2023) using archived observations, it is formally classified as a **Retrospective Pre-Registered Single-Case Evaluation**.

---

## 2. Cryptographic & Temporal Event Timeline

| Event / Artifact | Timestamp (UTC) | Git Commit / Evidence | Verification Status |
| :--- | :---: | :---: | :--- |
| **Model Checkpoint Frozen** | Historical | `51a0a88` (`v3.1.0-backend-stabilized`) | SHA-256 `007aa523...` frozen |
| **Standardized Input Tensor Created** | 2026-11-14 | `c15e2eb` (Milestone P1.2C) | Input sequence $T_1, T_2, T_3$ standardized |
| **Pre-Registered Prediction Locked** | 2026-11-14 | `c15e2eb` (Milestone P1.2C) | `predicted_next_frame` & 77.69 kt locked in HDF5 (`9369df41...`) |
| **Evaluation Protocol Locked** | 2026-11-14 11:14Z | `7c9ab83` (Milestone P1.2D Gate) | Metrics, baselines, & issue time frozen in reports |
| **Target Pre-Acquisition Audit** | 2026-11-14 11:14Z | `7c9ab83` (`test_no_unauthorized...`) | Automated test proved 4th frame did NOT exist on disk |
| **Owner Acquisition Authorization** | 2026-11-14 11:41Z | Interactive User Command | Explicit permission for gId `11790060` |
| **Target Granule Downloaded** | 2026-11-14 11:48Z | `task-7197` / `scripts/acquire_...` | File `3RIMG_13JUN2023_0258...` created (SHA `73968d18...`) |
| **Target Crops Extracted** | 2026-11-14 11:51Z | Python engine execution | Oracle crop (`f22d99ff...`) & Earth crop (`552317eb...`) |
| **Verification Metrics Computed** | 2026-11-14 11:57Z | `task-7331` / `evaluate_p12d...` | Output [P1_2D_SCIENTIFIC_EVALUATION_METRICS.json](file:///C:/Users/astra/Desktop/Project/Vayumarg/reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json) |

The prediction array and expected metrics structure were verifiably committed to disk and git before the target granule was fetched from the MOSDAC gateway.

---

## 3. Radiometer Scan Dynamics & Lead-Time Intervals

The input and target observations are full-disc rapid scan rasters from the INSAT-3DR Imager payload. The exact scan timestamps extracted from root HDF5 attributes are:

### 3.1 Input Observation Scan ($T_3$, Slot 23:58 UTC)
- `Acquisition_Start_Time`: `2023-06-12T23:58:30Z`
- `Acquisition_End_Time`: `2023-06-13T00:02:47Z`
- Total scan duration: **257 seconds** ($4.28\text{ minutes}$)
- Representative scan midpoint: `2023-06-13T00:00:38.5Z`

### 3.2 Target Observation Scan ($T_4$, Slot 02:58 UTC)
- `Acquisition_Start_Time`: `2023-06-13T02:58:30Z`
- `Acquisition_End_Time`: `2023-06-13T03:02:47Z`
- Total scan duration: **257 seconds** ($4.28\text{ minutes}$)
- Representative scan midpoint: `2023-06-13T03:00:38.5Z`

---

## 4. Deconstruction of Forecasting Temporal Intervals

Four distinct temporal intervals govern this evaluation:

1. **Nominal Image-to-Image Cadence**:
   $$\Delta T_{\text{nominal}} = \text{03:00:00Z} - \text{00:00:00Z} = 180.0\text{ minutes } (3.00\text{ hours})$$
   *(The catalog synoptic interval separating the two observation slots)*.
2. **Scan Midpoint-to-Midpoint Interval**:
   $$\Delta T_{\text{midpoint}} = \text{2023-06-13T03:00:38.5Z} - \text{2023-06-13T00:00:38.5Z} = 180.0\text{ minutes } (3.00\text{ hours})$$
   *(The exact elapsed physical time between identical scan mirror positions over the Arabian Sea)*.
3. **Forecast Issuance-to-Target Actionable Lead Time**:
   $$\Delta T_{\text{actionable}} = \text{2023-06-13T03:00:38.5Z} - \text{2023-06-13T00:15:00Z} = 165.64\text{ minutes } (2.76\text{ hours})$$
   *(The true operational window available to human forecasters after allowing a $12\text{ min } 13\text{ s}$ telemetry downlink, geometric correction, and model inference buffer)*.
4. **Valid Time of Best-Track Intensity Labels**:
   $$\text{Epoch}_{\text{valid}} = \text{2023-06-13 03:00:00 UTC}$$
   *(The standard synoptic reporting time for IMD and JTWC cyclone advisories, offset by only $+38.5\text{ seconds}$ from the satellite scan midpoint)*.

**Conclusion**: Physical causality is strictly preserved. No future data was utilized during inference or baseline initialization.
