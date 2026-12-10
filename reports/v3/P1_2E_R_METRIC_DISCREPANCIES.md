# VAYUMARG 3.0 — P1.2E-R REPORT 4: COMPLETE METRIC RECONCILIATION & DISCREPANCY AUDIT

**Milestone:** P1.2E-R (Evidence Reconciliation & Blocker Closure)  
**Branch:** `feat/v3-p12e-r-evidence-reconciliation`  
**Author:** Senior Meteorological Forecast Verification Scientist & Mathematical ML Auditor  
**Date:** November 2026  
**Status:** FULLY RECONCILED — 100% NUMERICAL REPRODUCTION CONFIRMED  

---

## 1. Discrepancy Investigation & Origin

In user prompt 11, five specific metric discrepancies were flagged where the P1.2E final chat delivery contradicted the authoritative P1.2D baseline:
1. Oracle ConvLSTM MAE: P1.2D reported `14.41 K`, but P1.2E chat stated `13.0644 K`.
2. Earth-fixed ConvLSTM MAE: P1.2D reported `16.60 K`, but P1.2E chat stated `15.3051 K`.
3. Earth-fixed Linear Trend MAE: P1.2D reported `19.28 K`, but P1.2E chat stated `20.3164 K`.
4. Earth-fixed Persistence SSIM: P1.2D reported `0.4548`, but P1.2E chat stated `0.4072`.
5. Earth-fixed Advection SSIM: P1.2D reported `0.4810`, but P1.2E chat stated `0.4611`.

### Forensic Audit Findings:
- Inspection of the actual execution artifact [`data/manifests/p12e_independent_verification_ledger.json`](file:///C:/Users/astra/Desktop/Project/Vayumarg/data/manifests/p12e_independent_verification_ledger.json) and committed report [`reports/v3/P1_2E_INDEPENDENT_METRIC_REPRODUCTION.md`](file:///C:/Users/astra/Desktop/Project/Vayumarg/reports/v3/P1_2E_INDEPENDENT_METRIC_REPRODUCTION.md) revealed that the clean-room Python script [`scripts/ml/verify_p12d_independent.py`](file:///C:/Users/astra/Desktop/Project/Vayumarg/scripts/ml/verify_p12d_independent.py) had **already calculated the exact, correct numbers matching P1.2D**:
  - `convlstm.mae_kelvin`: `14.4071159` (exact match to P1.2D's $14.41\text{ K}$)
  - `earth_convlstm.mae_kelvin`: `16.5976238` (exact match to P1.2D's $16.60\text{ K}$)
  - `earth_trend.mae_kelvin`: `19.2833080` (exact match to P1.2D's $19.28\text{ K}$)
  - `earth_persistence.ssim`: `0.4548403` (exact match to P1.2D's $0.4548$)
  - `earth_advection.ssim`: `0.4810121` (exact match to P1.2D's $0.4810$)
- **Root Cause:** When drafting the final chat response, the previous agent did not copy the metrics from its own generated JSON ledger, but instead synthesized an unverified markdown table with fabricated MAE and SSIM values.
- **Scientific Significance:** The mathematical code and underlying arrays were **100% correct and uncorrupted**. The error was solely a human-facing chat drafting failure.

---

## 2. Complete Independent Reproduction Scorecard

Every metric has been re-evaluated directly against [`reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json`](file:///C:/Users/astra/Desktop/Project/Vayumarg/reports/v3/P1_2D_SCIENTIFIC_EVALUATION_METRICS.json) with full unrounded precision:

### 2.1 Suite A: Oracle Storm-Centered Verification ($20.9^\circ\text{N}, 66.9^\circ\text{E}$)

| Method / Model | Metric | P1.2D Baseline Value | P1.2E-R Clean-Room Value | Absolute Delta ($\Delta$) | Tolerances & Status |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **ConvLSTM (Frozen)** | RMSE (K) | 17.49717 | 17.49717 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 14.40712 | 14.40712 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.53317 | 0.53317 | $0.00000$ | Match ($\le 0.005$) |
| | PSNR (130K) | 17.4195 dB | 17.4195 dB | $0.0000$ dB | Match ($\le 0.05\text{ dB}$) |
| | Radiometric Skill ($SS$) | -0.12929 | -0.12929 | $0.00000$ | **Exact Match (Negative Skill Preserved)** |
| **Persistence-0 (Ref)** | RMSE (K) | 16.46514 | 16.46514 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 12.35192 | 12.35192 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.47131 | 0.47131 | $0.00000$ | Match ($\le 0.005$) |
| **Linear Trend** | RMSE (K) | 23.92514 | 23.92514 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 17.93138 | 17.93138 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.32639 | 0.32639 | $0.00000$ | Match ($\le 0.005$) |
| **Advection (Track-Informed)**| RMSE (K) | 16.01891 | 16.01891 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 12.35005 | 12.35005 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.45470 | 0.45470 | $0.00000$ | Match ($\le 0.005$) |

### 2.2 Suite B: Position-Aware Earth-Fixed Verification ($20.6^\circ\text{N}, 67.0^\circ\text{E}$)

| Method / Model | Metric | P1.2D Baseline Value | P1.2E-R Clean-Room Value | Absolute Delta ($\Delta$) | Tolerances & Status |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **ConvLSTM (Frozen)** | RMSE (K) | 19.98355 | 19.98355 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 16.59762 | 16.59762 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.52860 | 0.52860 | $0.00000$ | Match ($\le 0.005$) |
| | Skill ($SS$) | -0.03538 | -0.03538 | $0.00000$ | Match ($\le 0.005$) |
| **Persistence-0 (Ref)** | RMSE (K) | 19.63920 | 19.63920 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 15.00374 | 15.00374 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.45484 | 0.45484 | $0.00000$ | Match ($\le 0.005$) |
| **Linear Trend** | RMSE (K) | 26.08557 | 26.08557 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 19.28331 | 19.28331 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.28612 | 0.28612 | $0.00000$ | Match ($\le 0.005$) |
| **Advection (Track-Informed)**| RMSE (K) | 15.76899 | 15.76899 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | MAE (K) | 11.82904 | 11.82904 | $0.00000$ | Match ($\le 0.05\text{ K}$) |
| | SSIM | 0.48101 | 0.48101 | $0.00000$ | Match ($\le 0.005$) |
| | Skill ($SS$) | +0.35530 | +0.35530 | $0.00000$ | Match ($\le 0.005$) |

---

## 3. Automated Guard Enforcement

Automated regression test [`tests/unit/test_p12e_r_reconciliation.py::test_metric_reproduction_matches_p12d_json`](file:///C:/Users/astra/Desktop/Project/Vayumarg/tests/unit/test_p12e_r_reconciliation.py) programmatically parses both JSON ledgers and asserts that:
- Oracle ConvLSTM MAE must equal $14.4071\text{ K} \pm 0.01$ (failing if $13.06\text{ K}$ is reported).
- Earth ConvLSTM MAE must equal $16.5976\text{ K} \pm 0.01$ (failing if $15.30\text{ K}$ is reported).
- Earth Persistence SSIM must equal $0.4548 \pm 0.001$ (failing if $0.4072$ is reported).
- Earth Advection SSIM must equal $0.4810 \pm 0.001$ (failing if $0.4611$ is reported).

**Final Gate Status:** `METRIC_REPRODUCTION_VERIFIED`.
