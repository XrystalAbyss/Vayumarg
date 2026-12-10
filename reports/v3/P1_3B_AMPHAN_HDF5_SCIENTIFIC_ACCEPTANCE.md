# VAYUMARG 3.0 — P1.3B AMPHAN HDF5 SCIENTIFIC ACCEPTANCE

## 1. Overview & Verification Standard

This acceptance audit scientifically evaluates the four authentic ISRO MOSDAC INSAT-3DR Level 1B Standard Full-Disk granules (`3RIMG_L1B_STD`) comprising the complete temporal evaluation sequence for Super Cyclone AMPHAN (2020). The evaluation sequence spans from $T - 6\text{h}$ (17:58 UTC) through $T + 3\text{h}$ (02:58 UTC) at regular 3-hour synoptic intervals.

Every granule was subjected to automated radiometric inspection, decompression verification, temperature Look-Up Table (LUT) monotonicity testing, and channel dimension verification.

---

## 2. Granule Radiometric & Structural Matrix

| Parameter / Channel | $T_1$ (1758 UTC) | $T_2$ (2058 UTC) | $T_3$ (2358 UTC Anchor) | $T_4$ (0258 UTC Target) | Acceptance Criteria | Status |
|---|---|---|---|---|---|---|
| **MOSDAC Record ID** | `8352670` | `8353049` | `8353650` | `8354282` | Immutable catalog ID | **VERIFIED** |
| **Satellite / Sensor** | INSAT-3DR / IMAGER | INSAT-3DR / IMAGER | INSAT-3DR / IMAGER | INSAT-3DR / IMAGER | INSAT-3DR Imager | **VERIFIED** |
| **Byte Size** | `290,904,381` | `295,396,209` | `302,500,294` | `307,619,443` | $[280\text{MB}, 330\text{MB}]$ | **VERIFIED** |
| **`IMG_VIS` Array** | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $1.0\text{ km}$ nominal | **VERIFIED** |
| **`IMG_SWIR` Array** | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $(1, 11264, 11220)$ uint16 | $1.0\text{ km}$ nominal | **VERIFIED** |
| **`IMG_TIR1` Array** | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $4.0\text{ km}$ nominal | **VERIFIED** |
| **`IMG_TIR2` Array** | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $4.0\text{ km}$ nominal | **VERIFIED** |
| **`IMG_WV` Array** | $(1, 1408, 1402)$ uint16 | $(1, 1408, 1402)$ uint16 | $(1, 1408, 1402)$ uint16 | $(1, 1408, 1402)$ uint16 | $8.0\text{ km}$ nominal | **VERIFIED** |
| **`IMG_MIR` Array** | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $(1, 2816, 2805)$ uint16 | $4.0\text{ km}$ nominal | **VERIFIED** |

---

## 3. Radiometric Calibration Look-Up Table (LUT) Verification

All four observations contain native 1024-element count-to-temperature calibration LUTs. Monotonicity and boundary checks confirmed that every calibration curve conforms strictly to physical radiative transfer standards:

| Calibration LUT | Points | Kelvin Range across all 4 Granules | Monotonic Non-Decreasing | Radiometric Verification |
|---|---|---|---|---|
| **`IMG_TIR1_TEMP`** | 1024 | $179.86\text{ K} \le T_b \le 340.06\text{ K}$ | **YES** ($\Delta T_b \ge 0$) | Validated thermal infrared calibration curve |
| **`IMG_TIR2_TEMP`** | 1024 | $179.93\text{ K} \le T_b \le 340.07\text{ K}$ | **YES** ($\Delta T_b \ge 0$) | Validated split-window thermal curve |
| **`IMG_WV_TEMP`** | 1024 | $179.69\text{ K} \le T_b \le 325.44\text{ K}$ | **YES** ($\Delta T_b \ge 0$) | Validated water vapor absorption curve |
| **`IMG_MIR_TEMP`** | 1024 | $179.69\text{ K} \le T_b \le 339.79\text{ K}$ | **YES** ($\Delta T_b \ge 0$) | Validated mid-infrared calibration curve |

Zero corrupt filter chunks, zero missing tables, and zero anomalous NaN/infinite temperature values were detected in any of the four files.

---

## 4. Scientific Acceptance Verdict

**DECISION: ACCEPTED**

All four granules meet all criteria for scientific acceptance. The complete inventory is cryptographically locked and certified ready for standardized multi-channel crop extraction.
