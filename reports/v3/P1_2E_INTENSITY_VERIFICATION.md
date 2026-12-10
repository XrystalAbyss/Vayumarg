# VAYUMARG 3.0 — P1.2E REPORT 6: INTENSITY VERIFICATION ACCOUNTING & MULTI-AGENCY AUDIT

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Statistical Evaluation Lead  
**Verdict**: `INTENSITY_COMPARISON_UNSTANDARDIZED` (IMD) / `HOMOGENOUS_ONE_MINUTE_COMPARABLE` (JTWC)  

---

## 1. Executive Summary

This audit evaluates the intensity estimation output of the frozen ConvLSTM against official operational ground-truth advisories for Cyclone BIPARJOY at $T_4 = \text{2023-06-13 03:00:00 UTC}$.

The investigation rigorously untangles the divergence between reporting agencies and enforces two distinct verification accounting paths:
1. **Homogenous 1-Minute Comparison (JTWC Reference)**:  
   $$\mathbf{ONE\_CASE\_SIGNED\_INTENSITY\_ERROR = -10.31\text{ knots}}$$
   *(Model: $77.69\text{ kt}$ vs. JTWC: $88.00\text{ kt}$)*. In accordance with statistical governance, this is classified as a single-case signed deviation, **not** a generalized systematic model bias.
2. **Heterogenous 3-Minute Comparison (IMD Reference)**:  
   Classified strictly as `INTENSITY_COMPARISON_UNSTANDARDIZED`. Direct comparison between model output (trained on 1-min winds) and IMD reports ($85.00\text{ kt}$, 3-min winds) is prohibited without empirical boundary-layer calibration.

---

## 2. Agency Lineage & Wind Standard Specifications

| Agency / Dataset | Averaging Interval | Target Fix (03:00Z) | Central Pressure | Training / Verification Role |
| :--- | :---: | :---: | :---: | :--- |
| **NASA DrivenData Corpus** | **1-minute sustained** | Retrospective | Varies | **Model Training Ground-Truth** (NHC/ATCF standard) |
| **Vayumarg ConvLSTM** | **1-minute space** | **77.69 knots** | N/A | Model Inferred Output |
| **JTWC (Pearl Harbor)** | **1-minute sustained** | **88.00 knots** | $965\text{ hPa}$ | **Homogenous Independent Verification Target** |
| **IMD (RSMC New Delhi)** | **3-minute sustained** | **85.00 knots** | $962\text{ hPa}$ | **Regional Operational Target (Non-Standardized)** |

---

## 3. Single-Case Error Quantification & Persistence Benchmarking

To ensure rigorous statistical hygiene, persistence baselines must not conflate distinct agency standards:

### 3.1 JTWC 1-Minute Verification Framework
- Observed intensity at issue time ($T_3$, 00:00 UTC): **85.00 knots** (1-min)
- Observed intensity at target time ($T_4$, 03:00 UTC): **88.00 knots** (1-min)
- **Persistence-0 Forecast**: $85.00\text{ knots}$
  $$\text{Error}_{\text{pers}} = 85.00 - 88.00 = \mathbf{-3.00\text{ knots}}$$
- **ConvLSTM Forecast**: $77.69\text{ knots}$
  $$\text{Error}_{\text{ConvLSTM}} = 77.69 - 88.00 = \mathbf{-10.31\text{ knots}}$$
- **Intensity Skill**:
  In this single case, ConvLSTM underperformed Persistence-0 on intensity by $7.31\text{ knots}$ because BIPARJOY underwent moderate strengthening ($+3\text{ kt}$), while the model predicted slight relaxation.

### 3.2 IMD 3-Minute Verification Framework
- Observed intensity at issue time ($T_3$, 00:00 UTC): **85.00 knots** (3-min)
- Observed intensity at target time ($T_4$, 03:00 UTC): **85.00 knots** (3-min)
- **Persistence-0 Forecast**: $85.00\text{ knots}$ ($\text{Error} = 0.00\text{ knots}$)
- **ConvLSTM Comparison**: Prohibited. Applying an uncalibrated scalar constant (e.g. $77.69 \times 0.91 = 70.70\text{ kt}$) manufactures artificial data. The gate remains locked at `INTENSITY_COMPARISON_UNSTANDARDIZED`.

---

## 4. Scientific Governance Directives

1. **Prohibition of Bias Claims on $N=1$**:
   A deviation of $-10.31\text{ kt}$ on one convective scene cannot be extrapolated to characterize network calibration or general bias across tropical cyclone categories.
2. **Persistence Integrity**:
   IMD 3-minute values must never be substituted into JTWC 1-minute persistence baselines.
3. **Radiometric Coupling**:
   The intensity underestimation is consistent with the radiometric brightness temperature deficit ($\Delta T_{\text{min}} = +14.91\text{ K}$), as higher minimum temperatures correspond to shallower convection and lower inferred wind speeds.
