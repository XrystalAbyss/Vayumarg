# TRACK_SIGNIFICANCE_ERRATA.md — Scientific Errata Record

**Phase:** Vayumarg 4.0 — Phase V4.2D  
**Target Reference:** `reports/scientific/v4_2b/TRACK_PAIRED_SIGNIFICANCE.json` & `TRACK_PAIRED_SIGNIFICANCE.md`  
**Evaluator:** Antigravity (Gemini 3.8 Flash)  
**Verification Authority:** Hermes Free Independent Audit  
**Date:** 2026-11-23  
**Status:** FORMAL SCIENTIFIC ERRATA ISSUED  

---

## 1. Summary of Reported Discrepancy

In Phase V4.2B, paired cluster-bootstrap comparisons between the candidate track model `EXP-B1` (Curvature-Constrained Hybrid GRU) and the production champion `B3` (Geodesic Hybrid Residual) were evaluated on the held-out test split.

An independent audit by Hermes identified a critical interpretive contradiction in the V4.2B report regarding the +24h paired bootstrap confidence interval:
- The reported 95% bootstrap confidence interval was $[-3.74, -0.10]\text{ km}$ (independently reproduced by Hermes as approximately $[-3.67, -0.11]\text{ km}$).
- **Crucial Finding:** This interval **DOES NOT cross zero**. Both bounds are strictly negative.
- However, the explanatory narrative in V4.2B conflated the +6h/12h non-significance with the +24h result, suggesting that the +24h advantage was not statistically significant.

---

## 2. Formal Errata & Corrected Scientific Interpretation

### A. Statistical Significance at +24h
- **Errata Correction:** The paired difference $\Delta = \text{MAE}(\text{EXP-B1}) - \text{MAE}(\text{B3})$ at +24h **is nominally statistically significant** at the $\alpha = 0.05$ level ($95\%\text{ CI: } [-3.74, -0.10]\text{ km}$, 2,000 storm-level cluster resamples).
- **Effect Size:** The observed window-weighted mean advantage is $-1.92\text{ km}$ ($156.14\text{ km}$ for EXP-B1 vs $158.06\text{ km}$ for B3), representing a small **$\approx 1.2\%$ relative error reduction**.
- **Storm-Equal Effect:** On a storm-equal basis, the mean difference is $-1.86\text{ km}$ ($169.38\text{ km}$ vs $171.24\text{ km}$, $\approx 1.1\%$).

### B. Shorter Horizons (+6h and +12h)
- At **+6h**: Observed mean difference is $-0.16\text{ km}$, with $95\%\text{ CI: } [-0.37, +0.04]\text{ km}$. **Crosses zero (Not statistically significant)**.
- At **+12h**: Observed mean difference is $-0.39\text{ km}$, with $95\%\text{ CI: } [-1.00, +0.15]\text{ km}$. **Crosses zero (Not statistically significant)**.

### C. Test Cohort Clarification (72 Allocated vs 51 Evaluable Storms)
The repository's documentation previously cited both 72 storms and 51 storms in relation to the test partition:
1. **72 Storms:** Total storm SIDs assigned to the test partition by `split_storm_disjoint(all_storms, train_ratio=0.70, val_ratio=0.15, seed=42)` across the entire 473-storm corpus ($\ge 1980$).
2. **51 Storms:** Evaluated storm subset meeting the strict continuous sequence criteria (requiring at least 8 consecutive 3-hourly history fixes [21 hours] followed by valid +6h, +12h, and +24h forecast verification fixes). The remaining 21 storms consisted of short-lived depressions (< 24 hours total duration) that could not generate valid evaluation windows.

---

## 3. Operational Promotion Decision Rationale

Although EXP-B1 demonstrates a nominally significant $1.92\text{ km}$ advantage at +24h, **it remains rejected for production promotion** based on the following pre-established scientific criteria:
1. **Marginal Practical Impact:** A $1.92\text{ km}$ improvement on a $158\text{ km}$ forecast represents an uncertainty reduction well below the typical 15–25 km observational center-fix error from geostationary satellite imagery.
2. **Lack of Early Horizon Skill:** EXP-B1 demonstrates zero statistically significant benefit at +6h and +12h, failing the requirement for multi-horizon consistency.
3. **Repeated Test-Set Risk:** As noted by Hermes, multiple exploratory candidate evaluations on the same test set inflate family-wise error rates. A borderline significant result at the $p \approx 0.04$ margin must not trigger production model displacement without independent out-of-sample confirmation.
4. **Conclusion:** **B3 Hybrid Residual remains the sole authoritative production track champion.** EXP-B1 remains strictly in staging under `models/vayumarg/candidates/v4/exp_b1_seed42.pt`.
