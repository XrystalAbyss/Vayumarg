# VAYUMARG 3.0 — P1.2D REPORT 3: WIND LABEL COMPARABILITY & STANDARDIZATION AUDIT

**Milestone**: P1.2D — First Authentic Observed Forecast Verification  
**Branch**: `feat/v3-p12d-observed-forecast-verification`  
**Date**: November 2026  
**Auditor**: Principal Tropical Cyclone Forecast Verification Scientist & Independent Statistical Reviewer  
**Status**: COMPLETE / VERIFIED  

---

## 1. Executive Summary

A critical pitfall in machine learning applications for tropical cyclone intensity estimation is comparing wind speed predictions against validation observations that adhere to differing temporal averaging conventions.

In Vayumarg 3.0, the downstream intensity estimation network (`intensity_estimator_resnet.pt`, and downstream intensity inference from `satellite_convlstm_best.pt`) was trained on the NASA/DrivenData Tropical Cyclone Wind Estimation Competition dataset. That benchmark uses National Hurricane Center (NHC) labels, defined under the **1-minute maximum sustained surface wind** standard. Conversely, the operational ground-truth agency for the North Indian Ocean basin is the India Meteorological Department (IMD / RSMC New Delhi), which reports intensity based on a **3-minute sustained wind** standard.

Directly comparing a 1-minute predicted wind against a 3-minute ground-truth observation conflates model error with observational definition differences. This audit prohibits ad-hoc conversion constants and institutes a mandatory verification gate: `INTENSITY_COMPARISON_NOT_STANDARDIZED`.

---

## 2. Baselines & Agency Averaging Standards

| Parameter / Source | NASA Training Benchmark | IMD (RSMC New Delhi) | JTWC (Pearl Harbor) |
| :--- | :--- | :--- | :--- |
| **Primary Region** | Global / Atlantic / E. Pacific | North Indian Ocean (Arabian Sea / Bay of Bengal) | Indo-Pacific Basins |
| **Wind Averaging Period** | **1-minute sustained** | **3-minute sustained** | **1-minute sustained** |
| **Target Cyclone** | Retrospective (2015–2020) | BIPARJOY (`ARB 01/2023`) | BIPARJOY (`02A`) |
| **Fix Valid Time** | N/A | `2023-06-13 03:00:00Z` | `2023-06-13 03:00:00Z` |
| **Observed Intensity** | N/A | **85 knots** (Very Severe Cyclonic Storm) | **88 knots** (Category 2 equivalent) |
| **Observed Pressure** | N/A | **962 hPa** | **965 hPa** |

---

## 3. Physical & Meteorological Divergence

Turbulent boundary layer theory demonstrates that wind gustiness decreases as the averaging interval increases. Consequently, for an identical instantaneous wind field:
$$V_{\text{1-min}} > V_{\text{3-min}} > V_{\text{10-min}}$$

The World Meteorological Organization (WMO Guidelines on Tropical Cyclone Wind Averaging, Harper et al., 2010) notes that while theoretical boundary layer models suggest conversion ratios:
$$\frac{V_{\text{3-min}}}{V_{\text{1-min}}} \approx 0.90 \text{ to } 0.93$$
in reality, this ratio is non-uniform. It varies dynamically across storm intensity, radial distance from the radius of maximum wind (RMW), sea surface temperature, thermodynamic stability, and convective asymmetry.

### Why Ad-Hoc Conversions Are Prohibited
1. **False Precision**: Multiplying an IMD 85-kt report by $1 / 0.91 \approx 1.0989$ to produce $93.4\text{ kt}$ manufactures a synthetic number that IMD never observed and JTWC ($88\text{ kt}$) did not record.
2. **Obscuring Model Error**: Downward-scaling a model output ($77.69\text{ kt} \times 0.91 = 70.70\text{ kt}$) to "fit" IMD observations conceals systematic brightness-temperature transfer deficits under the guise of wind standardization.
3. **Loss of Audit Trail**: Any uncalibrated scalar adjustment compromises scientific peer reproducibility.

---

## 4. Formal Standardization Gate Enacted

In milestone P1.2D, Vayumarg institutes an unalterable rule:

> **Policy Directive**: If a verification report evaluates predicted wind intensity against an observation where averaging standards diverge (e.g. 1-minute model space vs. 3-minute IMD space) and no basin-specific, peer-reviewed transformation function is explicitly codified in configuration:
> The verification status **MUST** output:  
> `INTENSITY_COMPARISON_NOT_STANDARDIZED`

When this status is active:
- Direct Root-Mean-Square Error (RMSE), Mean Absolute Error (MAE), and bias metrics are labeled **non-standardized descriptive indicators**.
- No operational claims of intensity forecasting accuracy or bias can be published.
- Multi-agency reporting (e.g., side-by-side presentation of IMD 3-min $85\text{ kt}$ and JTWC 1-min $88\text{ kt}$) is required to bracket true observational uncertainty.

---

## 5. Verification Test Confirmation

Automated test `test_wind_label_comparability_standardization_gate` in `tests/unit/test_p12d_forecast_verification.py` verifies:
1. Rejection of arbitrary scalar multipliers.
2. Enforcement of `INTENSITY_COMPARISON_NOT_STANDARDIZED` whenever 1-min model outputs are matched against 3-min best-track fixes.
3. Pass-through validation for homogenous 1-min to 1-min comparisons (e.g., JTWC fixes).
