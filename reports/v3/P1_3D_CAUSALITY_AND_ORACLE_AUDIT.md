# VAYUMARG 3.0 — P1.3D.1 CAUSALITY, TIMING & RETROSPECTIVE BENCHMARK AUDIT REPORT

**Milestone:** P1.3D.1 Independent Review Closure  
**Author:** Independent Scientific Verification Engineer & Meteorological Data-Quality Auditor  
**Date:** 2026-11-15  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Status:** RECONCILED & AUDITED  

---

## 1. Executive Summary

This report establishes the physical and procedural boundaries between **retrospective benchmark evaluation** and **contemporaneous operational forecasting** within the VAYUMARG framework.

Following independent review feedback, this audit reconciles:
1. **Actual INSAT-3DR Satellite Granule Timestamps:** Authentic Level-1B HDF5 metadata reveal that the evaluated AMPHAN granules were acquired in **`RAPID_SCAN`** mode (scan duration of **4 minutes 17 seconds**, from 23:58:07 to 00:02:24 UTC), rather than standard 25–27 minute full-disk scanning.
2. **Elimination of Pseudo-Exact Lead Times:** Because real-time telemetry dissemination logs are absent from historical MOSDAC archive files (which record batch archival `Product_Creation_Time` hours later at 05:36:23 UTC), the previously claimed operational issuance time of 00:15 UTC and exact lead time of "163.12 minutes" were scientifically unfounded and have been retracted.
3. **Decoupling of Observation, Ingestion, and Issuance:** The 3-hour forecast horizon is defined by the **nominal observation interval** ($\Delta T_{nom} = 3.0\text{ hours}$, 23:58 to 02:58 UTC).
4. **Retrospective Best-Track Center Inputs:** The historical coordinates ($T_1, T_2, T_3$) used to extract the input crops were derived from post-season retrospective best-track fixes (IBTrACS / IMD), rather than real-time operational advisory bulletins. Consequently, all evaluations are formally classified as **`RETROSPECTIVE_BENCHMARK`**.
5. **Absence of Future Target Leakage:** The audit confirms the total absence of $T_4$ future data leakage in both ConvLSTM inference and Advective Persistence.

---

## 2. Reconciled Satellite Acquisition & Timing Architecture

### 2.1 Authentic INSAT-3DR L1B Metadata Audit

Forensic inspection of the raw HDF5 product attributes for Cyclone AMPHAN reveals the true instrument acquisition parameters:

```
Granule: 3RIMG_19MAY2020_2358_L1B_STD_V01R00.h5 (T3 Anchor)
  • Product_Type             : RAPID_SCAN
  • Acquisition_Start_Time   : 19-MAY-2020T23:58:07
  • Acquisition_End_Time     : 20-MAY-2020T00:02:24
  • Scan Duration            : 4 minutes, 17 seconds
  • Product_Creation_Time    : 2020-05-20T05:36:23 (Archival generation)

Granule: 3RIMG_20MAY2020_0258_L1B_STD_V01R00.h5 (T4 Target)
  • Product_Type             : RAPID_SCAN
  • Acquisition_Start_Time   : 20-MAY-2020T02:58:07
  • Acquisition_End_Time     : 20-MAY-2020T03:02:24
  • Scan Duration            : 4 minutes, 17 seconds
  • Product_Creation_Time    : 2020-05-20T08:36:37 (Archival generation)
```

### 2.2 Reconciled Timing Taxonomies

To prevent future conflation between nominal times, processing latency, and true operational dissemination, VAYUMARG adopts the following rigorous timing framework:

1. **Nominal Observation Interval ($\Delta T_{nom}$):**
   $$\Delta T_{nom} = T_{4, nom} - T_{3, nom} = \text{02:58 UTC} - \text{23:58 UTC} = 3.0\text{ hours (180 minutes)}$$
2. **Instrument Scan Duration ($\Delta t_{scan}$):**
   - Rapid Scan Mode: **$4.28\text{ minutes}$** (verified from HDF5 header).
   - Standard Sector / Full-Disk Mode: **$25 - 27\text{ minutes}$** (when full-disk imaging is active).
3. **Telemetry, Ingest & Calibration Latency ($\Delta t_{proc}$):**
   - Telemetry transmission, radiometric coregistration, thermal lookup calibration, and Level-1B formatting introduce variable real-time latency ($15–45\text{ minutes}$ in operational centers).
   - Archive files record `Product_Creation_Time` at 05:36:23 UTC, indicating post-event batch processing. Real-time broadcast receipt timestamps were not archived with the data.
4. **Forecast Issuance ($T_{issue}$):**
   - Because verified real-time dissemination logs are absent from the historical archive, **no precise operational issuance time or exact actionable lead time (e.g. 163.12 min) can be asserted**.
   - Any operational deployment would require real-time telemetry logs establishing exact timestamp of file arrival at the forecast workstation.

---

## 3. Retrospective Best-Track vs. Operational Advisory Inputs

A critical distinction must be maintained between post-event retrospective validation and real-time operational nowcasting:

### 3.1 Input Center Fix Provenance
- In this study, the centers for extracting the 201x201 crops at $T_1$, $T_2$, and $T_3$ were taken from **post-season Best Track archives** (IBTrACS v04 / IMD post-season track).
- **Post-Season Best Track:** Re-analyzed after storm dissipation with access to all satellite, radar, scatterometer, and in-situ observations. Center fix uncertainty is minimized ($\approx \pm 10 - 20\text{ km}$).
- **Operational Advisory Bulletins:** Generated in real time during the storm event under high operational stress. Center fix uncertainty can range from $\pm 25\text{ km}$ (for clear eyes) to $\pm 60\text{ km}$ (for sheared or developing systems).
- **Audit Verdict:** The evaluated forecast is a **`RETROSPECTIVE_BENCHMARK`** (evaluating model behavior given accurate historical storm centering), not an operationally reproducible real-time advisory.

---

## 4. Formal Framework Definitions: Suite A vs. Suite B

| Dimension | Suite A: Oracle-Centered Diagnostic | Suite B: Earth-Fixed Verification |
|---|---|---|
| **Target Grid Center** | Future storm center at $T_4$ ($(19.8^\circ\text{N}, 87.7^\circ\text{E})$ for AMPHAN) | Issue storm center at $T_3$ ($(19.1^\circ\text{N}, 87.5^\circ\text{E})$ for AMPHAN) |
| **Information Dependency** | **Requires future storm coordinate at $T_4$** | **Uses only coordinates available at $T_3$** |
| **Causal Status** | Diagnostic oracle (non-deployable without track oracle) | Causally valid retrospective benchmark |
| **Primary Utility** | Isolates cloud-top morphology from translation error | Measures total forecast error (morphology + translation) |
| **Official Label** | `DIAGNOSTIC_ORACLE_ONLY` | `RETROSPECTIVE_EARTH_FIXED_BENCHMARK` |

---

## 5. Proven Absence of $T_4$ Future Data Leakage

The audit proves that neither ConvLSTM inference nor the Advective Persistence baseline incorporated any future information from $T_4$:
1. **ConvLSTM Input:** Evaluated exclusively on $[T_1, T_2, T_3]$ tensor `amphan_convlstm_t3_input.npy` (SHA-256: `d035a15b...`).
2. **Advective Persistence Vector:** The displacement vector $\vec{v} = (\vec{x}_{T_3} - \vec{x}_{T_2}) / 3\text{h}$ relies strictly on observed historical displacement between $T_2$ (20:58 UTC) and $T_3$ (23:58 UTC). Zero target information from $T_4$ is ingested.
3. **Pipeline Invariant Protection:** Adversarial test suite `tests/unit/test_p13d_scientific_correction.py` enforces anti-leakage guards, asserting that injecting future timestamps or future target coordinates into an operational pipeline immediately raises a `ValueError`.
