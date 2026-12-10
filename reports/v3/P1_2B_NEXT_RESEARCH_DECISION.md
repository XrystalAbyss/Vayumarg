# Vayumarg 3.0 — P1.2B Research Decision & Next-Phase Roadmap

**Milestone**: P1.2B Targeted MOSDAC Source Recovery & First Authentic Temporal Sequence  
**Component**: Scientific Governance & Research Gate  
**Subject**: P1.2B Milestone Verdict & Handoff to P1.2C  
**Overall Verdict**: `CONDITIONAL_DATA_RECOVERY_ACCEPTED`  

---

## 1. Milestone Gate Summary

| Gate | Assessment Subject | Decision | Scientific Rationale |
|---|---|---|---|
| **Gate 1: FANI Acceptance** | Single-frame multi-channel crop & scan timing | `ACCEPTED` | 100% valid mask, internal LUT calibration verified, timing formalized at +21.0s midpoint offset. |
| **Gate 2: TAUKTAE Recovery** | Granule calibration LUT restoration | `BLOCKED (UPSTREAM_DEFECT)` | Proven bit-for-bit upstream archive corruption in ISRO MOSDAC storage. Surrogate calibration rejected. |
| **Gate 3: BIPARJOY Sequence** | 3-frame 3-hour temporal sequence | `VERIFIED_EXPLORATORY` | Acquired 2 authentic granules (1758 & 2058 UTC), stacked with 2358 UTC into [3, 1, 64, 64] ConvLSTM tensor. |
| **Gate 4: Database Isolation** | Acceptance clone staging & primary immutability | `VERIFIED_ISOLATED` | Staged 2 granules, 2 crops, 6 associations, 3 source assets in clone; primary `vayumarg` 100% untouched. |
| **Gate 5: Regression Suite** | Baseline checkpoints & 202-test test suite | `PASSED` | All 4 checkpoints verified bit-identical via SHA-256; 202/202 pytest tests passed cleanly. |

---

## 2. Research Findings & Strategic Learnings

1. **Upstream Defect Detection is an Essential Pipeline Gate**:
   Vayumarg's ability to locate chunk offsets and execute byte-range queries against upstream archives enabled conclusive proof that TAUKTAE's failure was an upstream archive defect rather than local corruption. This prevented wasted downloads and protected against scientifically invalid calibration substitution.

2. **First Verified Authentic Temporal Grounding**:
   Prior to P1.2B, recurrent vision architectures in Vayumarg operated exclusively on synthetic fixtures or isolated static frames. The BIPARJOY 3-frame sequence establishes the project's first genuine temporal ground truth (3 frames spanning 6 hours at 180-minute cadence), demonstrating the viability of automated multi-channel crop temporal coregistration.

3. **Database Schema Version Clarity**:
   The reconciliation of table counts confirmed that historical reference numbers in P1.1 documentation reflected prototype iterations, while the live schema has remained completely stable and verified against the frozen SQL backup.

---

## 3. Recommended Actions for Milestone P1.2C

1. **Formal Request to ISRO / MOSDAC Support**:
   Submit an archive inquiry to MOSDAC regarding granule ID `9293840` (`3RIMG_16MAY2021_2358_L1B_STD_V01R00.h5`), noting the decompression failure on `IMG_*_TEMP` and `IMG_*_RAD` chunks starting at byte offset `38,386,733`.
2. **Exploratory Inference Benchmark**:
   Under Milestone P1.2C, run exploratory inference using `satellite_convlstm_best.pt` on `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5`, logging raw latent activations and output predictions without modifying model weights.
3. **Temporal Ingestion Script Packaging**:
   Promote the manual download and coregistration routines into a permanent, reusable ingestion module (`vayumarg.satellite.temporal_loader`) supporting automated N-frame sequence assembly.
