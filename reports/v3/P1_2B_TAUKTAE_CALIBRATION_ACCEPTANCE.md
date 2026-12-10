# Vayumarg 3.0 — P1.2B Calibration Acceptance Decision: Cyclone TAUKTAE (2021)

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Radiometric Calibration Gate  
**Subject**: Cyclone TAUKTAE (2021) Observation Feasibility Assessment  
**Verdict**: `REJECTED_BLOCKED_CALIBRATION (UPSTREAM_ARCHIVE_DEFECT)`  

---

## 1. Acceptance Criteria Evaluation

Under Vayumarg's scientific governance rules established in P1.0 and reinforced in P1.2A, an authentic satellite observation is accepted for machine learning and scientific analysis only if it satisfies all four criteria:

| Criterion | Requirement | TAUKTAE Status | Evidence |
|---|---|---|---|
| **1. Bit Integrity** | Valid HDF5 container and datasets | ❌ FAILED | Internal zlib CRC error on all calibration tables |
| **2. Radiometric Traceability** | Documented sensor look-up table calibration | ❌ FAILED | All 4 temperature LUTs (`IMG_*_TEMP`) unreadable |
| **3. Ground Truth Alignment** | Valid spatial/temporal alignment with IMD best-track | ⚠️ PENDING | Cannot proceed without calibrated physical units |
| **4. Mask Completeness** | Valid pixel mask covering cyclone vortex | ⚠️ PENDING | Blocked by calibration step |

---

## 2. Prohibition on Surrogate Calibration Substitution

It was evaluated whether calibration look-up tables from neighboring granules (e.g. FANI 2019 or BIPARJOY 2023) could be applied as a surrogate to convert TAUKTAE raw counts into brightness temperatures.

This approach was **unambiguously rejected** for the following scientific reasons:
1. **Instrument Gain Drift**: Geostationary infrared radiometers experience thermal variations and gradual detector degradation over multi-year intervals. Applying a 2019 or 2023 LUT to May 2021 raw counts introduces systematic radiometric biases of several Kelvin.
2. **Spacecraft Calibration Coefficients**: INSAT-3DR Level 1B look-up tables are dynamically derived from on-board blackbody calibration views taken during the specific orbit and diurnal cycle.
3. **Scientific Fraud Risk**: Generating machine learning inputs from spliced calibration tables creates synthetic data disguised as authentic observations, violating Vayumarg's core mandate.

---

## 3. Formal Gate Verdict

```text
STATUS: BLOCKED_CALIBRATION (UPSTREAM_ARCHIVE_DEFECT)
ACTION: Retain raw granule in archive as reference artifact.
        Do NOT stage into satellite_processed_crops.
        Do NOT compute synthetic brightness temperatures.
        Mark observation unavailable for ConvLSTM or CNN inference.
```
