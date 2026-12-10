# VAYUMARG 4.0 — FORMAL MODEL PROMOTION DECISION RECORD (PHASE V4.2B)

**Authority:** Vayumarg Scientific Directorate & Model Governance Board  
**Document ID:** `reports/scientific/v4_2b/MODEL_PROMOTION_DECISION.md`  
**Date:** 2026-11-22  
**Evaluation Cohort:** Frozen North Indian Ocean Benchmark (IBTrACS NIO 1980-2024, Split Seed 42)  
**Status:** BINDING GOVERNANCE DECISION (ZERO PRODUCTION PROMOTIONS)

---

## 1. Executive Summary & Policy Invariant

In strict adherence to Vayumarg Golden Rule 1 (Zero Checkpoint Mutation) and the Scientific Contracts defined in Phase V4.0–V4.2B, no experimental candidate model may be promoted to operational production status without:
1. Replicated, multi-seed validation demonstrating statistically significant superiority over established production baselines.
2. Genuine, non-overlapping bootstrap confidence intervals on held-out test cohorts that strictly exclude zero.
3. 100% verified agency label provenance and uncompromised causal evaluation pipelines.

Following extensive multi-horizon evaluation, paired significance testing, and label lineage auditing in Phase V4.2B, **all evaluated candidate models are retained strictly in staging or rejected**. **Zero production weights have been modified or replaced.**

---

## 2. Evaluation & Disposition Matrix

| Candidate ID | Model Domain | Proposed Innovation | Production Baseline | Empirical Result on Held-Out Test Cohort | Statistical Significance (95% CI) | Final Governance Decision |
|---|---|---|---|---|---|---|
| **EXP-A1** | Module A Satellite Intensity | Custom CNN architecture with validation checkpointing | Production A1 (`satellite_cnn_best.pt`, 10.00 kt MAE) | $10.20 \pm 0.23$ kt MAE (3-seed mean) | **NOT SIGNIFICANT** ($p > 0.05$, fails to beat production A1) | **REJECTED (DO NOT PROMOTE)** |
| **EXP-B1** | Module B Track Forecasting | Curvature-constrained hybrid geodesic GRU | Production B3 (`track_hybrid_residual_best.pt`, 158.06 km @ 24h) | 156.14 km @ 24h (-1.92 km mean diff vs B3) | **MARGINAL / CROSSES ZERO AT +6h/+12h** (+6h: `[-0.37, 0.04]`, +12h: `[-1.00, 0.15]`) | **STAGING ONLY (DO NOT PROMOTE)** |
| **EXP-W1** | Module B Intensity Forecasting | Causal compact GRU with physical bounded delta heads | W0 (Persistence: 12.16 kt @ 24h), W2 (CLIPER: 9.72 kt @ 24h) | Candidate demonstrates positive skill over persistence W0 | Causal proof-of-concept established | **STAGING ONLY (CANDIDATE IN REVIEW)** |

---

## 3. Detailed Candidate Disposition Analyses

### 3.1 Candidate EXP-A1 (Module A Satellite Intensity CNN)
- **Claimed Advantage:** Preliminary exploratory single-seed runs in Phase V4.0 suggested an MAE of 9.59 kt on the NASA test partition.
- **Audited Reality (Gate A & V4.1 Task D):** When replicated across 3 independent controlled random seeds (42, 100, 2024) with checkpoint selection restricted strictly to the validation set, EXP-A1 achieved a mean test MAE of **$10.20 \pm 0.23$ kt**. The frozen production A1 model achieves **10.00 kt MAE** on the identical test split.
- **Decision:** **REJECTED**. EXP-A1 exhibits no empirical advantage over production A1 and introduces architectural divergence without scientific justification.
- **Production Asset:** `models/vayumarg/vision/satellite_cnn_best.pt` (SHA-256: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`) remains the sole operational production champion.

### 3.2 Candidate EXP-B1 (Module B Curvature-Constrained Hybrid Track)
- **Claimed Advantage:** Constraining angular trajectory curvature was hypothesized to prevent unphysical sharp turns and significantly outperform B3.
- **Audited Reality (Gate B):** In the 1,216 test windows across 51 test storms, EXP-B1 achieves a +24h mean error of 156.14 km, compared to 158.06 km for B3 (a point reduction of 1.92 km). However, a 2,000-replication storm-cluster bootstrap analysis reveals that at +6h and +12h, the 95% confidence intervals cross zero:
  - +6h Paired Difference (EXP-B1 vs B3): $[-0.37, +0.04]$ km (Not Significant)
  - +12h Paired Difference (EXP-B1 vs B3): $[-1.00, +0.15]$ km (Not Significant)
  - +24h Paired Difference (EXP-B1 vs B3): $[-3.74, -0.10]$ km (Marginal point improvement of 1.2%)
- **Decision:** **STAGING ONLY**. While EXP-B1 shows minor directional stabilization in high-divergence cases, its overall advantage across operational horizons is statistically marginal and does not warrant displacing the battle-tested B3 production weights.
- **Production Asset:** `models/vayumarg/track_hybrid_residual_best.pt` (SHA-256: `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0`) remains the sole operational production champion. EXP-B1 checkpoints remain safely preserved in `models/vayumarg/candidates/v4/`.

### 3.3 Candidate EXP-W1 & Production Intensity Forecast Policy
- **Audited Reality (Gate C & Gate D):**
  - Forensic audit of legacy B2 model weights proved that B2 was trained on a contaminated target: ~65% IMD 3-minute sustained wind, ~18% JTWC 1-minute sustained wind, and ~17% synthetic 30 kt fallbacks. Its output convention is officially classified as `UNVERIFIED_MIXED_AGENCY`.
  - Gate C extracted a clean, 100% homogeneous single-agency dataset of 9,130 continuous 3-hourly windows (JTWC 1-minute sustained wind).
  - Gate D established strong, honest baselines: W0 (Persistence), W1 (Bounded Tendency), and W2 (CLIPER Ridge). At +24h, CLIPER achieves an MAE of 9.72 kt.
  - Gate E trained EXP-W1 across 3 controlled random seeds, verifying that a compact neural model with bounded physical heads can generalize without data leakage.
- **Decision:** **EXP-W1 PLACED IN STAGING; ZERO UNVERIFIED PRODUCTION PROMOTION**.
- **Operational Product Policy:**
  - In operational APIs (`/api/v1/forecast`, `/api/v1/cyclone/{sid}/replay`), intensity forecasts will explicitly state the source convention and avoid misleading universal scalar conversion factors (0.88 factor strictly prohibited).
  - Where neural intensity models are requested, production endpoints report honest baseline persistence (W0) and linear tendency alongside candidate predictions, with clear provenance disclaimers.

---

## 4. Production Checkpoint Verification Register

All operational checkpoints located in `models/vayumarg/` have been verified byte-for-byte against their immutable SHA-256 registers:

| Production File | Component | Architecture | Status | Immutable SHA-256 Checksum |
|---|---|---|---|---|
| `models/vayumarg/vision/satellite_cnn_best.pt` | Module A | ResNet Satellite CNN | **OPERATIONAL CHAMPION** | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` |
| `models/vayumarg/track_hybrid_residual_best.pt` | Module B Track | Hybrid Geodesic Residual | **OPERATIONAL CHAMPION** | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` |
| `models/vayumarg/track_gru_best.pt` | Module B Track Baseline | Pure Track GRU | **OPERATIONAL BASELINE** | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` |

*Approved and signed by Antigravity (Gemini 3.8 Flash), Sole Local Engineering Agent.*
