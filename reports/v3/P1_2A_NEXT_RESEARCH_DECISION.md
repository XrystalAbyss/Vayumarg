# Vayumarg 3.0 — P1.2A Next Research Decision & Release Gate Summary

**Status**: DECISION SUBMITTED  
**Date**: November 2026  
**Auditor**: Principal Research Software Auditor & Release Gate Owner  
**Final Milestone Verdict**: **`CONDITIONAL_SOURCE_OR_QUALITY`**

---

## 1. Release Gate Summary

| Gate | Assessment Scope | Decision | Detailed Rationale |
| :--- | :--- | :--- | :--- |
| **Gate 1: FANI 2019 Pilot** | Crop extraction, coregistration, calibration | **`PASSED`** | 100% valid multi-channel crop package ($201 \times 201$, 4 km resolution, 800 km extent). $0.00\text{ km}$ spatial offset, $-1.8\text{ min}$ temporal offset. Clean calibration and clamping. |
| **Gate 2: TAUKTAE 2021 Pilot** | Crop extraction, coregistration, calibration | **`BLOCKED_CALIBRATION`** | Raw counts intact around cyclone eye (row 911, col 1337). Low-level GZIP/zlib decompression error (`Error -3`) in `IMG_TIR1_TEMP` at byte offset 38,386,733. Rejection of unverified sister-LUT substitution. |
| **Gate 3: Temporal Readiness** | Authentic multi-frame temporal sequences ($T \ge 3$) | **`TEMPORAL_DATA_INSUFFICIENT`** | Local archive contains exactly 1 granule per storm across all 6 historical cyclones. Zero synthetic frames permitted. ConvLSTM temporal sequences cannot be formed from local assets. |
| **Gate 4: Database Staging** | Isolated staging on acceptance clone | **`PASSED`** | Clean staging on `vayumarg_acceptance_clone`. Verified dry-run rollbacks, zero duplicates on idempotency re-run, primary production database `vayumarg` completely untouched. |
| **Gate 5: Scientific Regressions** | Production models, historical snapshots, test suite | **`PASSED`** | All 4 production PyTorch checkpoints bit-for-bit matched to authorized hashes. All 188 automated tests passed. Zero regressions. |

**Composite Milestone Status**: **`CONDITIONAL_SOURCE_OR_QUALITY`**

---

## 2. Research Decision & Recommendations

The P1.2A pilot conclusively proves that Vayumarg's spatial coregistration and multi-channel crop calibration pipeline is scientifically sound, robust, and capable of generating production-grade $201 \times 201$ multi-spectral arrays from authentic ISRO MOSDAC INSAT-3DR data, as demonstrated on Cyclone FANI.

However, two empirical external blockers prevent immediate end-to-end temporal multi-frame retraining:
1. The local TAUKTAE Level 1B HDF5 archive contains a corrupted temperature calibration chunk.
2. The local repository has only isolated single-frame snapshots for each cyclone, precluding genuine temporal sequence validation.

### 2.1 Next Milestone Options for Owner Decision

* **Option A (Recommended — Staged Science Advancement)**:
  - Formally accept Cyclone FANI's multi-channel crop into the verified evaluation suite.
  - Advance single-frame spatial CNN evaluation and multi-channel cross-validation using the verified authentic archives (FANI, AMPHAN, BIPARJOY, REMAL, DANA).
  - Defer recurrent temporal (`SatelliteConvLSTM`) fine-tuning until authentic consecutive multi-frame sequences are acquired.

* **Option B (Targeted MOSDAC Data Acquisition)**:
  - Authorize an external data ingestion task to download a clean replacement L1B granule for Cyclone TAUKTAE (`2021-05-16 23:58 UTC`).
  - Authorize acquisition of 3 consecutive granules for Cyclone BIPARJOY (e.g. `2023-06-12 18:00`, `21:00`, `23:58 UTC`) to unlock authentic temporal sequence modeling.

* **Option C (Standby & Consolidation)**:
  - Merge the hardened multi-channel crop engine and isolated database cloner improvements into `main`.
  - Maintain the existing frozen research baseline while formulating external data partnerships.
