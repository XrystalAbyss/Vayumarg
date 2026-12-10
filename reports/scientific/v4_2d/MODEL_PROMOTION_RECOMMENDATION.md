# MODEL_PROMOTION_RECOMMENDATION.md — Vayumarg 4.0 Phase V4.2D

**Document Type:** Formal Scientific Model Promotion Recommendation  
**Evaluator:** Antigravity (Gemini 3.8 Flash), Sole Local Engineering Agent  
**Date:** 2026-11-23  
**Status:** COMPLETE & SEALED  

---

## 1. Executive Promotion Decision

| Domain | Model Evaluated | Incumbent Baseline / Champion | Promotion Decision | Scientific Justification |
|:---:|:---:|:---:|:---:|---|
| **Track** | `EXP-B1` (Curvature GRU) | `B3` (Geodesic Hybrid Residual) | **REJECTED FOR PROMOTION** | Small ~1.2% error reduction at +24h (156.1 vs 158.1 km); zero statistically significant benefit at +6h or +12h. B3 remains sole production track champion. |
| **Wind** | `EXP-W1` (Causal Neural GRU) | `W0` (Persistence) / `W2` (CLIPER-Ridge) | **REJECTED FOR PROMOTION** | Although beating W0 persistence, EXP-W1 is statistically indistinguishable from W2 CLIPER-Ridge at +24h (95% CI $[-0.27, +0.44]\text{ kt}$ crosses zero). W2 is 120x faster, zero GPU requirement, 15 parameters vs 21,843, and robust to sparse history. Both models remain staged experimental options. |
| **Wind** | `W2` (CLIPER-Ridge) | `W0` (Persistence) | **STAGED EXPERIMENTAL OPTION** | Statistically superior to W0 across all horizons (+2.44 kt MAE improvement at +24h, 95% CI $[-3.54, -1.34]$). Exists as an opt-in research option; production default remains W0. |

---

## 2. Track Promotion Analysis: B3 vs EXP-B1

### A. Evidence Synthesis
- Evaluated across 1,216 test sequence windows across 51 continuous test storms.
- At +6h: $\Delta = -0.16\text{ km}$, $95\%\text{ CI: } [-0.37, +0.04]\text{ km}$ (crosses zero).
- At +12h: $\Delta = -0.39\text{ km}$, $95\%\text{ CI: } [-1.00, +0.15]\text{ km}$ (crosses zero).
- At +24h: $\Delta = -1.92\text{ km}$, $95\%\text{ CI: } [-3.74, -0.10]\text{ km}$ (does not cross zero, nominally significant).

### B. Why EXP-B1 Is Not Promoted
1. **Marginality of the Effect:** The $1.92\text{ km}$ difference on a $158\text{ km}$ trajectory is only $1.2\%$ of the total error. Observational satellite fix error itself is 15–25 km.
2. **Horizon Inconsistency:** A forecasting system cannot justify model replacement when 2 out of 3 operating horizons demonstrate zero detectable gain.
3. **Repeated Evaluation Risk:** Exploring multiple candidates against the same test partition increases false discovery risk. Borderline significance at $p \approx 0.04$ does not warrant altering operational baselines.

---

## 3. Wind Promotion Analysis: W0 vs W2 vs EXP-W1

### A. Evidence Synthesis (1,304 Test Windows across 39 Test Storms)
- **+6h:**
  - W0: $3.33\text{ kt}$
  - W2: $2.74\text{ kt}$ ($\Delta = -0.59\text{ kt}$, $95\%\text{ CI: } [-0.98, -0.20]$, significant)
  - EXP-W1: $2.53\text{ kt}$ ($\Delta = -0.80\text{ kt}$, $95\%\text{ CI: } [-1.17, -0.43]$, significant)
  - EXP-W1 vs W2: $\Delta = -0.21\text{ kt}$ ($95\%\text{ CI: } [-0.29, -0.14]$, significant)
- **+12h:**
  - W0: $6.55\text{ kt}$
  - W2: $5.25\text{ kt}$ ($\Delta = -1.30\text{ kt}$, $95\%\text{ CI: } [-2.03, -0.70]$, significant)
  - EXP-W1: $5.10\text{ kt}$ ($\Delta = -1.45\text{ kt}$, $95\%\text{ CI: } [-2.20, -0.85]$, significant)
  - EXP-W1 vs W2: $\Delta = -0.16\text{ kt}$ ($95\%\text{ CI: } [-0.31, -0.01]$, borderline)
- **+24h:**
  - W0: $12.16\text{ kt}$
  - W2: $9.71\text{ kt}$ ($\Delta = -2.44\text{ kt}$, $95\%\text{ CI: } [-3.54, -1.34]$, significant)
  - EXP-W1: $9.83\text{ kt}$ ($\Delta = -2.33\text{ kt}$, $95\%\text{ CI: } [-3.43, -1.25]$, significant)
  - **EXP-W1 vs W2:** $\Delta = +0.12\text{ kt}$, **$95\%\text{ CI: } [-0.27, +0.44]\text{ kt}$ (crosses zero, NOT statistically significant)**

### B. Predeclared Scientific Selection Rule
The V4.2D task specification explicitly directs:
> *"If W2 and EXP-W1 are statistically similar, prefer the simpler W2 unless there is compelling validation evidence otherwise."*

1. **Test-Set Equality at +24h:** The $95\%$ bootstrap confidence interval for EXP-W1 minus W2 $[-0.27, +0.44]\text{ kt}$ spans zero. In fact, W2 achieves a slightly lower window-weighted test MAE ($9.71\text{ kt}$ vs $9.83\text{ kt}$).
2. **Validation Advantage Was Minor:** On the validation partition, EXP-W1 led W2 by only $0.43\text{ kt}$ ($10.08\text{ kt}$ vs $10.51\text{ kt}$), which failed to replicate on the test partition.
3. **Simplicity and Reliability:** W2 consists of 15 transparent closed-form linear ridge weights. EXP-W1 is a 21,843-parameter GRU with attention pooling that requires 8 complete past fixes and GPU/CPU tensor graphs.
4. **Conclusion:** **W2 is declared the primary clean research candidate.** EXP-W1 is preserved as an experimental benchmark. Production wind intensity defaults to W0 persistence to prevent any unverified operational claims.

---

## 4. Final System Composition

- **Production Track Champion:** `B3 Hybrid Residual Transient` (Immutable, SHA-256: `81f9b313...`)
- **Production Wind Baseline:** `W0 Persistence` (Zero Neural Leakage, preserves origin fix provenance)
- **Staged Experimental Research Suite:**
  - Track: `EXP-B1 Curvature Hybrid` (seed 42)
  - Wind: `W2 CLIPER-Ridge` (primary) and `EXP-W1 Causal GRU` (seed 100)
- **Zero Production Checkpoint Mutation:** Verified.
