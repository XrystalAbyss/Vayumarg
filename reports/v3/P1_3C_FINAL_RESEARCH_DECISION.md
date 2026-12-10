# VAYUMARG 3.0 — P1.3C FINAL RESEARCH DECISION & TWO-CYCLONE BENCHMARK VERDICT

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Final Synthesis  
**Lead Evaluator:** Principal Tropical Cyclone Research Scientist & Scientific ML Verification Lead  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Formal Milestone Verdict

```
+-------------------------------------------------------------------------------+
| FINAL MILESTONE VERDICT:                                                      |
|                                                                               |
| [X] P1_3C_COMPLETED_TWO_CYCLONE_BENCHMARK                                     |
|                                                                               |
| Status:                                                                       |
| 1. Phase 0 Acceptance Forensics:      PASSED & FULLY CLOSED                   |
| 2. Frozen Checkpoints:                100% UNMUTATED & VERIFIED               |
| 3. Primary PostGIS Database:          100% UNTOUCHED (1860 storms, 104374 obs)|
| 4. AMPHAN Deterministic Inference:    REPRODUCIBLE & AUDITED                  |
| 5. Benchmark Baselines (Advect/Pers): FULLY EVALUATED (Suites A & B)          |
| 6. Intensity Standardization:         STANDARDIZED (WMO 0.88 applied)         |
| 7. Full Regression Suite:             280 / 280 PASSED (0 regressions)        |
+-------------------------------------------------------------------------------+
```

---

## 2. Definitive Scientific Findings Across Both Basins

From the rigorous evaluation of Cyclone BIPARJOY (Arabian Sea, 2023) and Cyclone AMPHAN (Bay of Bengal, 2020), five principal scientific conclusions are established:

### 1. Advective Persistence is the Mandatory Reference Baseline
In earth-fixed verification (Suite B), Advective Persistence consistently dominates all competitors:
- **BIPARJOY**: $\text{RMSE} = 15.77\text{ K}$, $\text{Skill} = \mathbf{+0.3553}$
- **AMPHAN**: $\text{RMSE} = 18.08\text{ K}$, $\text{Skill} = \mathbf{+0.2890}$
- Simple kinematic translation beats the deep learning ConvLSTM by $4.21\text{ K}$ (BIPARJOY) and $2.19\text{ K}$ (AMPHAN). Benchmarking deep learning models solely against stationary persistence-0 creates an artificial illusion of superior predictive skill.

### 2. Linear Trend Extrapolation Diverges Universally
Pixel-level temporal differencing ($2T_3 - T_2$) is destabilized by high-frequency turbulent convection and sensor noise:
- Skill scores collapsed to $\mathbf{-0.76}$ to $\mathbf{-1.43}$ across both storms.
- Extrapolation without physical diffusion or conservation bounds must not be used in operational satellite prediction.

### 3. ConvLSTM Captures Advection but Attenuates Deep Convection
- **Translation Skill**: For fast-moving AMPHAN, the ConvLSTM demonstrated genuine skill ($\mathbf{+0.1060}$) over stationary persistence in Suite B, proving that recurrent cells internalized directional translation dynamics.
- **L2 Loss Smoothing**: The model suffers from conditional mean blurring: it under-predicted deep convective cloud area ($<210\text{K}$) by $13.9\%$ in AMPHAN and failed to resolve sub-$190\text{K}$ eyewall overshooting tops ($\Delta T_{b,\min} \approx +14.4\text{ K}$ to $+14.9\text{ K}$).

### 4. Intensity Compression at Extreme Scales
- The auxiliary wind regression head compressed predictions to the training climatological mean ($\approx 70-78\text{ kt}$):
  - BIPARJOY: Predicted $77.69\text{ kt}$ vs $85\text{ kt}$ IMD ($68.37\text{ kt}$ 3-min equivalent, $\Delta = -16.63\text{ kt}$).
  - AMPHAN: Predicted $74.55\text{ kt}$ vs $95\text{ kt}$ IMD ($65.61\text{ kt}$ 3-min equivalent, $\Delta = -29.39\text{ kt}$).
- Global average pooling removes sharp eyewall gradients necessary for severe cyclone intensity discrimination.

### 5. Wind Averaging Standardization is Critical
Comparing 1-minute sustained wind predictions directly to IMD 3-minute sustained bulletins produces an intrinsic $\approx 12\%$ distortion. Applying the WMO conversion factor ($V_{3\text{-min}} \approx 0.88 \times V_{1\text{-min}}$) is mandatory for transparent, defensible meteorological evaluation.

---

## 3. Recommendations & Roadmap for Future Milestones

1. **Architecture Evolution (P1.4 / V3.1)**:
   - Transition from pure MSE frame prediction to a **Residual Advection-Diffusion Architecture** (e.g. learning displacement vectors and convective growth/decay residuals on top of advective persistence).
   - Decouple the intensity regression head into a dedicated eye-annular attention network with physically constrained minimum central pressure ($P_{\min}$) modeling.
2. **Statistical Cohort Expansion**:
   - While $N=2$ provides rigorous proof-of-concept cross-basin validation, statistical generalizability requires expanding to a curated benchmark cohort of $N \ge 10$ authentic INSAT sequences across diverse North Indian Ocean storm typologies.
