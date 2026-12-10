# VAYUMARG 4.1 — AUTHORITATIVE WIND CONVENTION RECONCILIATION
**Document Authority:** Vayumarg Scientific Contract V4.1  
**Supersedes:** `reports/scientific/v4/LABEL_AND_SENSOR_CONTRACT.md` (Section 2)  
**Authors:** Antigravity (Gemini 3.8 Flash), Local Engineering Agent; Approved by ChatGPT Plus  
**Date:** November 22, 2026  
**Status:** `MANDATORY_SCIENTIFIC_INVARIANT`

---

## 1. Context and Foundational Correction

In earlier project exploratory phases and preliminary documentation, confusion arose regarding meteorological wind averaging periods and empirical conversion ratios. Specifically, an informal note suggested that a 0.93 or 0.88 conversion factor could map between 3-minute and 10-minute wind, or between 1-minute and 3-minute wind.

**This document formally and permanently corrects this misconception based on authoritative World Meteorological Organization (WMO) and operational agency standards.**

### 1.1 The WMO Scientific Precedent (Harper et al., 2010)
Under WMO-TD No. 1555 (*Guidelines for Converting Between Various Wind Averaging Periods in Tropical Cyclone Conditions*, Harper, Kepert, & Risk Engineering, 2010):
1. **1-minute to 10-minute conversion ($V_{10} / V_1$):**
   - The at-sea ratio under typical marine boundary layer turbulence is approximately **0.88** (with observed ranges from 0.86 to 0.93 depending on sea surface roughness, atmospheric stability, and eye-wall gust structure).
2. **1-minute to 3-minute conversion ($V_3 / V_1$):**
   - Historically, some regional operational centres improvised constant multipliers (such as 0.88, 0.90, or 0.94) to approximate 3-minute sustained winds from 1-minute US ATCF/JTWC advisories.
   - **However, physical boundary layer dynamics strictly reject fixed scalar conversion.** Turbulent kinetic energy, convective downdrafts, asymmetric eyewall mesovortices, and fetch variability cause the true instant-to-sustained relationship to fluctuate drastically across cyclone quadrants.
   - Applying a single scalar (e.g. 0.88) introduces up to $\pm 15$ knots of non-physical systematic error.

---

## 2. Authoritative Agency Standards Summary

| Agency | Primary Basin Jurisdiction | Sustained Wind Standard | Anemometer Height / Exposure | Official Category Scale |
|---|---|---|---|---|
| **IMD** (India Meteorological Dept) | North Indian Ocean (BOB & ARB) | **3-minute sustained** | 10 meters over open, unobstructed terrain/sea | Depression to Super Cyclonic Storm |
| **JTWC** (Joint Typhoon Warning Center) | NIO, WPAC, CPAC, SH | **1-minute sustained** | 10 meters marine boundary exposure | Saffir-Simpson Equivalent / 1-min knots |
| **NHC** (National Hurricane Center) | Atlantic & East Pacific | **1-minute sustained** | 10 meters marine boundary exposure | Saffir-Simpson Hurricane Wind Scale |
| **WMO / RSMC Tokyo / RSMC La Réunion** | Global Standard / SWIO / WPAC | **10-minute sustained** | 10 meters standard WMO surface exposure | WMO Tropical Cyclone Intensity Scale |

---

## 3. Mandatory Vayumarg Invariants (Rules of Engagement)

1. **Zero Checkpoint Conversion:**
   Model intensity outputs are native. If a model was trained on 1-minute labels (e.g., NASA competition dataset, JTWC ATCF feeds), its output is **strictly 1-minute sustained wind in knots**. It must **never** be multiplied by 0.88 or any other scalar to simulate an IMD value.

2. **Strict Provenance Label Tagging:**
   Every dataset row, API response, and visualization must explicitly display:
   - `raw_wind_value`: The unmanipulated numerical measurement.
   - `averaging_period`: `"1-min"`, `"3-min"`, or `"10-min"`.
   - `source_agency`: E.g. `"IMD"`, `"JTWC"`, `"NASA_DRIVENDATA"`, or `"WMO"`.

3. **Status of Cross-Agency Comparison:**
   Direct quantitative comparison between 1-minute and 3-minute wind values without dynamic boundary layer re-analysis is officially classified:
   $$\text{Status: } \mathbf{NOT\_DIRECTLY\_COMPARABLE}$$

4. **IMD Category Evaluation Shield:**
   - Official IMD Category designations (Depression, Deep Depression, Cyclonic Storm, Severe Cyclonic Storm, Very Severe Cyclonic Storm, Extremely Severe Cyclonic Storm, Super Cyclonic Storm) are defined **strictly and exclusively** on **3-minute sustained winds**.
   - **No model evaluated on 1-minute labels (such as the NASA benchmark) shall advertise or report "IMD Category Accuracy".** Such metrics are scientifically invalid and must be reported as `NOT_COMPARABLE`.
   - Authoritative NIO category evaluation requires authentic IMD 3-minute ground truth (from RSMC New Delhi best tracks).

---

## 4. Official IMD 3-Minute Category Reference Thresholds

For all Module B North Indian Ocean operational track and intensity evaluations, the following IMD 3-minute sustained wind thresholds are binding:

| IMD Category Name | Abbreviation | 3-Minute Wind Speed Range (knots) | Minimum Wind (km/h) |
|---|---|---|---|
| **Low Pressure Area** | LPA | $< 17 \text{ kt}$ | $< 31 \text{ km/h}$ |
| **Depression** | D | $17 - 27 \text{ kt}$ | $31 - 49 \text{ km/h}$ |
| **Deep Depression** | DD | $28 - 33 \text{ kt}$ | $50 - 61 \text{ km/h}$ |
| **Cyclonic Storm** | CS | $34 - 47 \text{ kt}$ | $62 - 88 \text{ km/h}$ |
| **Severe Cyclonic Storm** | SCS | $48 - 63 \text{ kt}$ | $89 - 117 \text{ km/h}$ |
| **Very Severe Cyclonic Storm** | VSCS | $64 - 89 \text{ kt}$ | $118 - 166 \text{ km/h}$ |
| **Extremely Severe Cyclonic Storm** | ESCS | $90 - 119 \text{ kt}$ | $167 - 221 \text{ km/h}$ |
| **Super Cyclonic Storm** | SuCS | $\ge 120 \text{ kt}$ | $\ge 222 \text{ km/h}$ |

---

## 5. Implementation Verification Protocol

Any automated test or evaluation script in Vayumarg must assert:
- `test_no_blanket_088_factor()`: Asserts that no multiplication by 0.88 or 0.93 exists in the predictive path.
- `test_imd_category_not_assigned_to_1min_labels()`: Asserts that 1-minute model outputs are evaluated under continuous error metrics (MAE, RMSE, Pearson $r$) and NOT mapped to IMD operational categories.
