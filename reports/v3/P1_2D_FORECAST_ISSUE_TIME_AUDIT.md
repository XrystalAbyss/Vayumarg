# VAYUMARG 3.0 — P1.2D REPORT 2: FORECAST ISSUE-TIME TIMING STRUCTURE & CAUSALITY AUDIT

**Milestone**: P1.2D — First Authentic Observed Forecast Verification  
**Branch**: `feat/v3-p12d-observed-forecast-verification`  
**Date**: November 2026  
**Auditor**: Principal Tropical Cyclone Forecast Verification Scientist & Satellite Remote-Sensing Engineer  
**Status**: COMPLETE / VERIFIED  

---

## 1. Executive Summary

In operational satellite meteorology and machine learning verification, strict temporal causality must be maintained. A forecast cannot be physically issued before the sensor finishes scanning the target scene and ground systems receive, process, and ingest the raster data.

This audit establishes the formal timing hierarchy for the BIPARJOY 3-frame sequence ($T_1=18:00\text{Z}, T_2=21:00\text{Z}, T_3=00:00\text{Z}$) and target verification time ($T_4=03:00\text{Z}$). It corrects common retrospective simplifications where issue time is erroneously equated with nominal slot time ($00:00\text{Z}$).

---

## 2. Radiometer Scan Dynamics & Physical Acquisition

The third input frame is derived from ISRO MOSDAC granule:
`3RIMG_12JUN2023_2358_L1B_STD_V01R00.h5`

Inspection of HDF5 root attributes yields the exact satellite scan metadata:
- **Nominal Slot Time**: 2023-06-12 23:58:00 UTC (Operational IMD/MOSDAC slot mapping to 2023-06-13 00:00:00 UTC best-track fix).
- **Acquisition Start Time (`Acquisition_Start_Time`)**: `2023-06-12T23:58:30Z`
- **Acquisition End Time (`Acquisition_End_Time`)**: `2023-06-13T00:02:47Z`
- **Total Scan Duration**: $257\text{ seconds}$ ($4\text{ minutes } 17\text{ seconds}$).
- **Scan Midpoint**: `2023-06-13T00:00:38.5Z`.

Because INSAT-3DR conducts a south-to-north or north-to-south stepped scan of the full earth disc, photons comprising the Arabian Sea region for Cyclone BIPARJOY were collected within this scan window. The full file was not physically complete until `2023-06-13T00:02:47Z`.

---

## 3. Strict Physical Causality Hierarchy

To eliminate any risk of future data leakage or non-causal inference, Vayumarg 3.0 enforces the following temporal relationship:

$$\text{FORECAST\_ISSUE\_TIME} \ge \text{LATEST\_INPUT\_ACQUISITION\_TIME} > \text{OBSERVATION\_REFERENCE\_TIME}$$

### Specific Timestamp Assignments:
1. **Observation Reference Time ($T_3$)**: `2023-06-13T00:00:00Z`  
   *(The meteorological synoptic reference epoch assigned to the third input frame)*.
2. **Latest Input Acquisition Time**: `2023-06-13T00:02:47Z`  
   *(The exact physical instant the raw satellite scan concluded)*.
3. **Earliest Theoretical Issue Time**: `2023-06-13T00:02:48Z`  
   *(Immediate availability assuming instantaneous downlink and zero processing latency)*.
4. **Realistic Operational Forecast Issue Time**: `2023-06-13T00:15:00Z`  
   *(Accounts for realistic telemetry downlink, level-1B radiometric calibration, geo-registration, HDF5 crop generation, and ConvLSTM tensor forward pass: $\sim 12\text{ minutes}$)*.
5. **Target Observation Acquisition Midpoint ($T_4$)**: `2023-06-13T03:00:38Z`  
   *(Matching the nominal $03:00\text{Z}$ synoptic target)*.

---

## 4. Nominal Cadence vs. Actionable Operational Lead Time

Retrospective studies frequently cite a "3-hour forecast lead time" based purely on the nominal slot difference:
$$\Delta T_{\text{nominal}} = T_4 - T_3 = 03:00\text{Z} - 00:00\text{Z} = 180.0\text{ minutes } (3.00\text{ hours})$$

However, for operational disaster management, emergency warnings, and navigation advisory, the actionable lead time is measured from when the forecast is issued to when the storm condition manifests:

$$\Delta T_{\text{actionable}} = T_{4,\text{midpoint}} - \text{FORECAST\_ISSUE\_TIME}$$
$$\Delta T_{\text{actionable}} = \text{2023-06-13T03:00:38Z} - \text{2023-06-13T00:15:00Z} = 165.63\text{ minutes } (2.76\text{ hours})$$

If instantaneous issue is assumed at scan end (`00:02:47Z`), actionable lead time is:
$$\Delta T_{\text{instantaneous}} = \text{2023-06-13T03:00:38Z} - \text{2023-06-13T00:02:47Z} = 177.85\text{ minutes } (2.96\text{ hours})$$

Under no operational or physical circumstances is an actionable lead time of $180\text{ minutes}$ achievable from a $00:00\text{Z}$ slot scan. All future Vayumarg forecasting benchmarks must explicitly disclose both nominal cadence ($180\text{ min}$) and operational actionable lead time ($165.6\text{ min}$).

---

## 5. Automated Verification

This timing contract is codified and verified in test suite `tests/unit/test_p12d_forecast_verification.py::test_forecast_issue_time_precedence`, guaranteeing that no verification evaluation in Vayumarg can run with backwards or simultaneous issue timing.
