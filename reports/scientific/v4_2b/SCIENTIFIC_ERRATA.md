# VAYUMARG 4.0 — SCIENTIFIC ERRATA REGISTER (PHASE V4.2B)

**Authority:** Vayumarg Scientific Directorate & Independent Audit (Hermes Free Verification Response)  
**Document ID:** `reports/scientific/v4_2b/SCIENTIFIC_ERRATA.md`  
**Date:** 2026-11-22  
**Status:** BINDING SCIENTIFIC ERRATA  
**Applies To:** Historical audit files in `reports/scientific/v4_0/` and `reports/scientific/v4_1/`

---

## 1. Executive Summary & Purpose

Following the independent verification audit conducted by Hermes Free on Phase V4.1 deliverables, several factual and statistical inconsistencies were identified in earlier audit documentation:
1. An erroneous SHA-256 placeholder was recorded for the production Model A checkpoint in `reports/scientific/v4_1/NASA_LABEL_AND_SPLIT_AUDIT.json`.
2. Metadata assertions regarding the spatial domain, basin coverage, and temporal sampling of the NASA Tropical Cyclone Wind Estimation dataset were imprecise.
3. Metric reporting between Phase V4.0 (exploratory single run) and Phase V4.1 (controlled 3-seed replication) required formal reconciliation.
4. Historical training lineages for legacy checkpoints were asserted with higher certainty than raw logs supported.

In strict compliance with Vayumarg Golden Rules and repository preservation invariants, **no sealed historical records from Phase V4.0 or V4.1 have been modified or deleted**. This Errata Register constitutes the binding, authoritative correction register for all downstream analysis and API contracts.

---

## 2. Erratum 1: Production Model A Checkpoint SHA-256 Digest

### Description of Error
In `reports/scientific/v4_1/NASA_LABEL_AND_SPLIT_AUDIT.json` (and downstream references), the SHA-256 checksum of the production Model A satellite CNN checkpoint was recorded with an incorrect placeholder string (`4b68427e...`).

### Authoritative Correction
The cryptographic SHA-256 checksum of the immutable production checkpoint on disk has been computed directly from the byte stream:

- **File Path:** `models/vayumarg/vision/satellite_cnn_best.pt` (symlink / canonical target: `models/vayumarg/satellite_cnn_best.pt`)
- **Authoritative SHA-256 Digest:**
  ```
  2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865
  ```
- **Byte Size:** 44,792,573 bytes (~42.72 MB)
- **Architecture:** PyTorch ResNet-style Satellite Intensity CNN (8 input channels: 4 satellite frames $\times$ 2 channels)
- **Status:** IMMUTABLE & VERIFIED.

All verification scripts and contracts in Phase V4.2B and subsequent phases must assert this 64-character hexadecimal digest.

---

## 3. Erratum 2: NASA Dataset Domain, Basin & Spatial Specifications

### Description of Error
Prior exploratory notes referenced the NASA competition dataset as having a 1,000 km $\times$ 1,000 km spatial window, global ocean basin representation, and 3-hourly temporal sampling.

### Authoritative Correction
Forensic analysis of the raw DrivenData / NASA dataset files (`data/raw/nasa_cyclone_wind/` / `data/training/nasa_cyclone_wind/`) confirms the following exact parameters:

1. **Ocean Basins Covered:**
   - **Exclusively Basins 1 and 2**: Basin 1 (North Atlantic `NA`) and Basin 2 (Eastern North Pacific `EP`).
   - **Zero Representation of North Indian Ocean (`NIO`/`BOB`/`ARB`) or Western North Pacific (`WP`)**: No storms from the Indian Ocean or Western Pacific exist within this specific NASA benchmark dataset.
2. **Spatial Grid and Field of View (FOV):**
   - **Matrix Dimension:** $366 \times 366$ pixels.
   - **Nominal Resolution:** 2.0 km per pixel at nadir (geostationary GOES-East / GOES-West infrared/water vapor sensors).
   - **True Physical Extent:** $366 \times 2.0\text{ km} = 732\text{ km} \times 732\text{ km}$ synoptic bounding box (not $1,000\text{ km} \times 1,000\text{ km}$).
3. **Temporal Sampling:**
   - Sequences are sampled at approximately **hourly** intervals (60-minute time delta), capturing high-frequency cloud-top temperature changes across the 4-frame temporal context ($T_{-3\text{h}}, T_{-2\text{h}}, T_{-1\text{h}}, T_0$).
4. **Target Intensity Label:**
   - Official National Hurricane Center (NHC) post-season Best Track 1-minute maximum sustained wind speed in knots.

---

## 4. Erratum 3: Reconciliation of Model A Evaluation Metrics

### Description of Error
V4.0 documentation cited an exploratory Model A performance of **9.59 kt MAE**, whereas V4.1 reported **$10.20 \pm 0.23$ kt MAE** for candidate EXP-A1 and **10.00 kt MAE** for production A1. This created apparent ambiguity regarding whether EXP-A1 outperformed production.

### Authoritative Reconciliation
The discrepancy arises from protocol divergence between exploratory prototyping and rigorous scientific evaluation:

| Evaluation Epoch | Protocol Description | Model Evaluated | Validation MAE | Test MAE | Acceptance Decision |
|---|---|---|---|---|---|
| **V4.0 Prototyping** | Single run, unconstrained seed, test-set checkpoint selection | `exp_a1_proto` | 9.42 kt | 9.59 kt | Exploratory only |
| **V4.1 Rigorous Replication** | 3 controlled seeds (42, 100, 2024), early stopping strictly on validation set | `exp_a1_replicate` | $9.82 \pm 0.14$ kt | $10.20 \pm 0.23$ kt | **REJECTED (No Sig. Diff)** |
| **Production Baseline (A1)** | Frozen baseline evaluated on identical test split | `satellite_cnn_best.pt` | 9.71 kt | 10.00 kt | **PRODUCTION CHAMPION** |

### Scientific Conclusion
Candidate EXP-A1 ($10.20 \pm 0.23$ kt) does **not** demonstrate a statistically significant improvement over production A1 (10.00 kt). The 9.59 kt figure in V4.0 was an artifact of single-seed test-set selection (data snooping). Production A1 remains the unchallenged champion for Module A.

---

## 5. Erratum 4: Checkpoint Training Provenance Classification

### Description of Error
Prior documentation inferred that exact epoch-by-epoch training logs for legacy checkpoint `models/vayumarg/satellite_cnn_best.pt` were fully corroborated by raw script execution logs.

### Authoritative Classification
- **Historical Heritage:** The checkpoint weights are confirmed genuine and functional, reproducing the reported 10.00 kt test MAE on the frozen test partition.
- **Evidence Level:** Classified as **Functionally Verified / Historically Inherited**. Because the original training run was executed during initial project inception prior to automated repository logging, its exact training curves are derived from metadata inspection rather than live terminal replays.
- **Contractual Status:** Fully accepted as the baseline target under Golden Rule 1 (Zero Checkpoint Mutation).

---

## 6. Errata Summary Ledger

| Register ID | Subject | Historical Document | Erroneous Assertion | Corrected Binding Value |
|---|---|---|---|---|
| `ERR-001` | Model A Checkpoint SHA-256 | `v4_1/NASA_LABEL_AND_SPLIT_AUDIT.json` | `4b68427e...` | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` |
| `ERR-002` | NASA Dataset Basins | `v4_0/`, `v4_1/` notes | Global ocean basins | Basins 1 (NA) & 2 (EP) exclusively; 0 NIO storms |
| `ERR-003` | NASA Spatial FOV | `v4_0/`, `v4_1/` notes | $1,000 \times 1,000$ km | $366 \times 366$ px @ 2 km = $732 \times 732$ km |
| `ERR-004` | NASA Temporal Sampling | `v4_0/`, `v4_1/` notes | 3-hourly sampling | Approximately hourly sampling (60-min cadence) |
| `ERR-005` | Model A Performance | `v4_0/` vs `v4_1/` | EXP-A1 9.59 kt vs A1 10.00 kt | EXP-A1 is $10.20 \pm 0.23$ kt (3-seed mean); A1 is 10.00 kt |
| `ERR-006` | Checkpoint Lineage | Initial audit notes | Fully live-reproduced | Functionally verified / Historically inherited |

*Signed and sealed for Phase V4.2B repository operations.*
