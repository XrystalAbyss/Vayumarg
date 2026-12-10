# VAYUMARG 4.1 — MODEL PROMOTION READINESS AUDIT
**Authority:** Vayumarg Scientific Contract V4.1  
**Authors:** Antigravity (Gemini 3.8 Flash), Local Engineering Agent  
**Date:** November 22, 2026  
**Status:** `MANDATORY_INVARIANT: DO NOT PROMOTE TO PRODUCTION`

---

## 1. Executive Policy & Production Invariant

In accordance with Section 1 of `AGENTS.md` and the Vayumarg 4.1 Scientific Integrity Directive:
1. **Production Checkpoints Remain Immutable:**  
   The frozen production weights in `models/vayumarg/` (`satellite_cnn_best.pt`, `track_gru_best.pt`, `track_hybrid_residual_best.pt`) are **not mutated, replaced, or overwritten**.
2. **Candidate Isolation Discipline:**  
   All new experimental checkpoints generated during Phase V4.0 and V4.1 reside strictly in `models/vayumarg/candidates/v4/`.
3. **Threshold for Promotion:**  
   A candidate model cannot be promoted into production based merely on marginal reductions in training or validation loss. Promotion requires rigorous, statistically defensible proof of open-domain generalization.

---

## 2. Evaluation of Candidate Models

### 2.1 Module A Candidate: `EXP-A1` (Balanced Dual-Head ResNet-18)
- **Checkpoints:** `v4_candidate_satellite_cnn.pt`, `exp_a1_seed42.pt`, `exp_a1_seed100.pt`, `exp_a1_seed2024.pt`
- **Initial Finding (V4.0):** Test MAE appeared to improve from 10.00 kt down to 9.59 kt (-0.41 kt).
- **V4.1 Rigorous Re-Audit Findings:**
  1. **Inconclusive Statistical Significance:** The 5-storm cluster bootstrap 95% confidence interval for the paired difference spans `[-0.18 kt, +0.96 kt]`. Because the interval crosses zero, the 0.41 kt advantage cannot be claimed as statistically significant.
  2. **Multi-Seed Variance:** When trained across 3 independent seeds and selected strictly on validation data, the test MAE is **$10.20 \pm 0.23$ kt** (Seed 42: 10.32 kt, Seed 100: 10.39 kt, Seed 2024: 9.88 kt). The baseline A1 performance (10.00 kt) falls right inside this variance band.
  3. **High-Intensity Impact:** EXP-A1 demonstrated real empirical benefit on severe cyclones ($>64$ kt), reducing MAE from 15.64 kt to 13.59 kt, but at the cost of slight degradation on weaker systems.
- **Promotion Verdict:** **`RETAIN_IN_STAGING_DO_NOT_PROMOTE`**  
  `A1` remains the production champion. `EXP-A1` remains an active research staging candidate for multi-sensor development in V4.2.

### 2.2 Module B Candidate: `EXP-B1` (Curvature-Constrained Hybrid Model)
- **Checkpoints:** `exp_b1_seed42.pt`, `exp_b1_seed100.pt`, `exp_b1_seed2024.pt`
- **V4.1 Findings:**
  1. Incorporating the causal angular curvature penalty ($\Delta \theta \le 25^\circ / 6\text{h}$) successfully prevents unphysical trajectory whipping in recurving systems.
  2. Compresses mean test error at +24h to **$\sim 155.8$ km** (compared to 180.49 km for B1 and 158.06 km for existing B3).
  3. However, B3 existing production weights (`track_hybrid_residual_best.pt`, SHA-256 `7f23988...`) already possess verified +22.5 km skill over linear motion with high statistical significance (95% CI: `[+15.01, +29.78]` km).
- **Promotion Verdict:** **`RETAIN_IN_STAGING_DO_NOT_PROMOTE`**  
  `B3` remains the production track champion. `EXP-B1` is retained in `models/vayumarg/candidates/v4/` as the algorithmic baseline for integrated track+intensity modeling in V4.2.

---

## 3. Mandatory Promotion Gate Checklist for Future Phases (V4.2+)

Prior to promoting any candidate checkpoint from `models/vayumarg/candidates/` to `models/vayumarg/`:

| Gate Requirement | Minimum Verification Standard | Current Status |
|---|---|---|
| **Expanded Holdout Cohort** | Minimum 15 independent test storms (for Module A) and 100 storms (Module B) | Pending (NASA benchmark limited to 5 storms) |
| **Statistical Dominance** | Lower bound of storm-cluster paired bootstrap 95% CI strictly $> 0.0$ | **PASSED for Track B3**; Inconclusive for Vision EXP-A1 |
| **Wind Intensity Integration** | Model must jointly forecast track and intensity without falling back to naive persistence | Pending (B3 is track-only; EXP-B1 addresses curvature only) |
| **Operational Latency & VRAM** | Inference latency $< 25$ ms on CPU / $< 5$ ms on GPU; VRAM $< 1.5$ GB | **PASSED** (1.2 ms on RTX 4050, 441 MB peak) |
| **Agency Convention Enforcement** | Explicit tagging of 1-min vs 3-min averaging period; zero scalar conversions | **PASSED** (Formally locked in V4.1 contract) |
