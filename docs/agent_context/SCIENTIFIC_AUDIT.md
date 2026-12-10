# Agent Context Pack: Scientific Verification & Audits

**Target Role:** Independent Scientific Auditor / Meteorological Reviewer  
**Domain:** Causal verification, benchmark audits, and provenance compliance  
**Core Authority:** [../active/SCIENTIFIC_STATUS.md](../active/SCIENTIFIC_STATUS.md) | [../decisions/RESEARCH_DECISIONS.md](../decisions/RESEARCH_DECISIONS.md)  

---

## 1. Domain Purpose & Responsibilities
Audits scientific claims, evaluation methodologies, and data integrity to ensure that Vayumarg publications, benchmarks, and dashboard outputs adhere strictly to meteorological physical laws and causal standards.

---

## 2. Core Audit Findings & Accepted Truths

1. **Wind Averaging Standards & Factor Correction:**
   - The $0.88$ factor is an invalid 1-min to 10-min factor (WMO/TD-No. 1555) erroneously applied in P1.3C; permanently rejected.
   - Native 1-minute errors: BIPARJOY $-10.31\text{ kt}$ ($-11.7\%$), AMPHAN $-23.45\text{ kt}$ ($-23.9\%$).
   - Direct comparison between native 1-min model winds and IMD 3-min ground truth is classified as `NOT_DIRECTLY_COMPARABLE`.
2. **Causality & Oracle Leakage (Suite B vs Suite A):**
   - Suite B (Earth-fixed bounding box anchored at $T_0$) is the sole causally valid operational evaluation framework.
   - Suite A (future-centered) requires unknowable future eye coordinates; rejected as a diagnostic oracle.
   - Advective Persistence ($\vec{v} = (\vec{x}_{T_0} - \vec{x}_{T_{-3h}})/3\text{h}$) is 100% causal and outperformed ConvLSTM across both test cases in Suite B.
3. **Module A Findings (P1.3E):**
   - ResNet-18 IR (`satellite_cnn_best.pt`) classifies into **6 experimental native 1-minute wind bins**, not 7 IMD categories.
   - Trained on NASA IMPACT / NOAA GOES Clean IR subset (2,500 samples), not synthetic TCIR pilot.
   - Zero-shot transfer to INSAT-3DR ($N=10$) has MAE $23.97\text{ kt}$, $r=0.1504$; dual-head discrepancy on Category 4/5 storms.
4. **Module B Findings (P1.3F):**
   - Supported horizons are **+6h, +12h, and +24h** only (+48h/+72h unsupported).
   - Pure GRU exhibits unconstrained drift (negative skill vs Geodesic Constant Motion).
   - Hybrid Residual model beats Constant Motion with +5.7% to +12.4% skill.
   - Hybrid model wind head is **untrained** (persistence intensity used). No central pressure or uncertainty ellipses output.
5. **Exact Suite B Verification Metrics (from `data/manifests/p13d_numerical_audit.json`):**
   - BIPARJOY (2023-06-12 17:58 UTC to 2023-06-13 02:58 UTC): ConvLSTM RMSE $19.98\text{ K}$, MAE $16.60\text{ K}$, SSIM $0.5286$, Skill $-0.0354$. Advective Persistence RMSE $15.77\text{ K}$, MAE $11.83\text{ K}$, SSIM $0.4810$, Skill $+0.3553$.
   - AMPHAN (2020-05-19 17:58 UTC to 2020-05-20 02:58 UTC): ConvLSTM RMSE $20.27\text{ K}$, MAE $16.42\text{ K}$, SSIM $0.5035$, Skill $+0.1060$. Advective Persistence RMSE $18.08\text{ K}$, MAE $12.84\text{ K}$, SSIM $0.5455$, Skill $+0.2890$.

---

## 3. Trusted Ledgers & Verification Commands
- `data/manifests/p13d_numerical_audit.json` (Numerical ground truth)
- `data/manifests/p13d_scientific_correction_manifest.json`
- `data/manifests/p13e_module_a_benchmark_manifest.json`
- `data/manifests/p13f_forecast_evaluation_manifest.json`
- Verification Command: `pytest tests/unit/test_p13d_scientific_correction.py -v`
