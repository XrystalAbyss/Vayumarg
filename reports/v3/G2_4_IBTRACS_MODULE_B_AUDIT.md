# VAYUMARG 3.0 — G2.4 Module B IBTrACS Training & Cohort Audit

**Audit Date:** 2026-11-15  
**Auditor Role:** Independent ML Research Auditor, Meteorological Trajectory Specialist  

---

## 1. Training Provenance & Split Architecture

### Source Data
- **Dataset:** NOAA IBTrACS v04r01 North Indian Ocean (1980–2024).
- **Archive Path:** `data/raw/ibtracs_ni_v04r01.csv`
- **Total Storms Parsed:** 473

### Disjoint Partitioning (Seed = 42)
- **Train Set:** 331 storms (8201 sliding sequence windows)
- **Validation Set:** 70 storms (1750 sliding sequence windows)
- **Test Set:** 72 storms allocated, 51 active storms with $\ge 16$ fixes (1216 sliding sequence windows)

---

## 2. Cohort Count Reconciliation ($N = 142$ vs $1,216$)

### Forensic Resolution
- **$1,216$ Sequence Windows:** Exhaustive population count of all valid 8-step history + 8-step horizon sliding windows extracted from the 51 active test storms.
- **$N = 142$ Scorecard:** An earlier condensed benchmark table displaying multi-horizon test subsets across key tropical cyclone cohorts.
- **Authoritative Test Cohort:** All future reports and Model Observatory UI displays must cite **51 Active Storms / 1,216 Windows**.

---

## 3. Data Leakage Forensics: Partition Placements of Key Cyclones

| Cyclone Name | Season | IBTrACS SID | Assigned Partition | Fix Count | Generalization Implication |
|:---|:---:|:---:|:---:|:---:|:---|
| **AMPHAN** | 2020 | `2020136N10088` | **TRAIN** | 51 | In-sample for Track GRU & Hybrid models |
| **BIPARJOY** | 2023 | `2023156N10067` | **VAL** | 113 | Model selection / checkpoint saving sample |
| **TAUKTAE** | 2021 | `2021133N10071` | **VAL** | 49 | Validation sample |
| **REMAL** | 2024 | `2024145N14087` | **TRAIN** | 40 | In-sample |
| **DANA** | 2024 | `2024295N15092` | **TRAIN** | 39 | In-sample |
| **FANI** | 2019 | `2019116N02090` | **TEST** | 71 | **True held-out out-of-sample storm** |

> [!WARNING]
> Because AMPHAN was in the training partition and BIPARJOY in the validation partition, evaluating Track GRU or Hybrid models on Amphan/Biparjoy measures training fitting and validation tuning, NOT out-of-sample generalization. True external validation is represented by the 51 held-out test storms (e.g. Cyclone Fani).

---

## 4. Hybrid Residual Model Forensics

1. **Architecture:** `VayumargHybridTrackModel` (2-layer GRU, 64 hidden units, Great-Circle Geodesic Baseline + Bounded MLP Residual Heads).
2. **Checkpoint:** `models/vayumarg/track_hybrid_residual_best.pt` (SHA-256 `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0`, 210,882 bytes).
3. **Residual Learning:** Successfully trained on `outputs["residual_km"]` with SmoothL1Loss ($eta = 5.0$). Bounded residual corrections clip unconstrained GRU overshooting.
4. **Neural Wind Head Status:** **UNTRAINED**. `train_hybrid_track_gru.py` computed zero loss on `outputs["future_wind_kt"]`. The wind head weights received zero gradients. In production, hybrid intensity output must be transparently designated as persistence baseline.
