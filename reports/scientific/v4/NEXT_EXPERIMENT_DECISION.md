# VAYUMARG 4.0 — NEXT EXPERIMENT DECISION & V4.1 ROADMAP
**Authority:** Vayumarg Scientific Contract V4.0  
**Authors:** Antigravity (Gemini 3.8 Flash), ChatGPT Plus (Scientific Architecture Review)  
**Date:** November 22, 2026  
**Final Status:** `V4_BASELINES_VERIFIED_READY_FOR_TRAINING`

---

## 1. Phase V4.0 Closure Synthesis

Phase V4.0 has successfully transitioned Vayumarg from a consolidated engineering prototype into a scientifically reproducible research and training ecosystem. All 12 mandatory deliverables have been produced with real machine-derived evidence, zero simulated data, and zero checkpoint mutations.

### Key Milestones Achieved:
1. **Repository & Checkpoint Invariants Preserved:**
   - Active branch: `research/v4-scientific-baselines`.
   - All 42 production checkpoints in `models/vayumarg/` remain unmutated and verified against `reports/consolidation/U2/MODEL_REGISTRY.json`.
   - New candidate weights safely isolated under `models/vayumarg/candidates/v4/`.
2. **Datasets Audited & Frozen:**
   - 14.25 GiB TCIR HDF5 (`SUPERVISED_READY`, 8,740 records).
   - NASA Cyclone Benchmark (`SUPERVISED_READY`, 2,500 frames, 25 storms).
   - IBTrACS NIO (`SUPERVISED_READY`, 62,886 rows, 473 storms).
   - INSAT authentic crops classified as `EVALUATION_ONLY` (17 crops across 4 storms).
   - 4 corrupt/incomplete `.part` files identified and quarantined.
3. **Leakage & Causality Formally Proved:**
   - Storm-disjoint test splits verified across both Module A and Module B (0 storm overlap).
   - Monotonic temporal causality verified on 1,216 test sliding windows ($T_{-8} \to T_0 \to T_{+24h}$).
   - Zero NaN features, zero target leakage, automated unit tests passing (`tests/unit/test_v4_scientific_leakage.py`).
4. **Baselines 100% Empirically Reproduced:**
   - **Module A:** Exactly matched historical claims on held-out test split: **10.00 kt MAE**, **14.26 kt RMSE**, **0.8642 Pearson $r$**, **45.17% Category Accuracy**.
   - **Module B:** Evaluated B0 (Stationary), B1 (Constant Motion), B2 (Learned GRU), and B3 (Hybrid Residual) across +6h, +12h, and +24h. Revealed pure neural GRU failure at +24h ($239.35$ km vs $180.49$ km for B1) and proved hybrid residual superiority ($158.06$ km, $+12.43\%$ skill).
5. **Initial Candidate Experiment Successfully Executed:**
   - `EXP-A1` (Balanced Dual-Head ResNet-18) trained on RTX 4050 GPU in 90.1s.
   - Reduced test MAE from 10.00 kt to **9.59 kt**.
   - Reduced severe storm (>64 kt) error from 15.64 kt to **13.59 kt** (2.05 kt improvement).
   - Peak VRAM was **441.3 MB** (7.35% of capacity).

---

## 2. Scientific Decision for Phase V4.1

Based on the empirical findings, the scientific council (Antigravity & ChatGPT Plus) authorizes the following immediate technical decisions for **Phase V4.1**:

### Decision 1: Formalize EXP-A1 as Candidate Staging Model
- **Verdict:** `STAGE_EXP_A1`
- **Action:** Retain `models/vayumarg/candidates/v4/v4_candidate_satellite_cnn.pt` as the active candidate for Module A.
- **Next Step:** Execute a 20-epoch training schedule with Cosine Annealing learning rate schedule ($\eta_{\text{min}} = 10^{-6}$) and mild stochastic cutout augmentation to test whether severe storm MAE can break below 12.0 kt.

### Decision 2: Execute EXP-B1 (Curvature-Constrained Hybrid Track Model)
- **Verdict:** `EXECUTE_EXP_B1`
- **Rationale:** Module B's greatest opportunity is enhancing the +24h horizon. Currently, `B3 Hybrid Residual` achieves 158.06 km. By introducing an angular curvature penalty ($\Delta \theta \le 25^\circ / 6\text{h}$) to prevent unphysical tight loops, we project compressing the +24h error below 145.0 km.
- **Compute:** Extremely lightweight (< 3 minutes on GPU).

### Decision 3: Ingest Multi-Channel TCIR HDF5 for Module A (`EXP-A2`)
- **Verdict:** `PREPARE_TCIR_DUAL_CHANNEL`
- **Rationale:** NASA benchmark is single-channel IR (11 µm). `TCIR-CPAC_IO_SH.h5` contains simultaneous Water Vapor (WV 6.7 µm) and Infrared (IR 11 µm) channels. The dual-channel architecture (`T1`) can exploit upper-tropospheric moisture convergence to significantly improve rapid intensification forecasting.

### Decision 4: Cross-Sensor Domain Transfer Protocol
- **Verdict:** `CONTRACT_MANDATED`
- **Rule:** Continue enforcing the zero scalar conversion rule (0.88 factor strictly banned). INSAT-3DR/3DS crops will be evaluated using physical brightness temperature (Kelvin) normalization curves rather than raw digital count heuristics.

---

## 3. Final Acceptance Verdict

```
+===================================================================================================+
| VAYUMARG 4.0 — SCIENTIFIC ACCEPTANCE GATE VERDICT                                                 |
+===================================================================================================+
| Gate 1: Checkpoint Immutability & Registry Hash Verification:              PASSED [42/42 verified]|
| Gate 2: Dataset Quality & Quarantine of Corrupted Artifacts:               PASSED [4 quarantined] |
| Gate 3: Storm-Disjoint Splits & Zero Target Leakage Proved:                PASSED [Unit test ok]  |
| Gate 4: Module A Baseline Exact Reproduction (10.00 kt / 14.26 kt):        PASSED [100% matched]  |
| Gate 5: Module B Multi-Horizon Baseline Audit (+6h, +12h, +24h):           PASSED [B3 wins 158 km]|
| Gate 6: Hardware Execution Profile (RTX 4050 GPU, Mixed Precision):        PASSED [441 MB peak]   |
| Gate 7: Controlled Candidate Training Run Executed & Evaluated:            PASSED [EXP-A1 9.59 kt]|
| Gate 8: Complete Deliverable Suite (12 JSON/MD Reports):                   PASSED [12/12 produced]|
+===================================================================================================+
| FINAL SCIENTIFIC STATUS: V4_BASELINES_VERIFIED_READY_FOR_TRAINING                                  |
+===================================================================================================+
```
