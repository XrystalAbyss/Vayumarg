# VAYUMARG 3.0 — P1.3D.1 FINAL RESEARCH DECISION REPORT

**Milestone:** P1.3D.1 Independent Review Closure  
**Author:** Independent Scientific Verification Engineer, Meteorological Data-Quality Auditor & ML Evaluation Lead  
**Date:** 2026-11-15  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Status:** RECONCILED, AUDITED & CLOSED  

---

## 1. Executive Mandate & Governing Principles

Milestone P1.3D.1 closes the independent review findings with focused scientific corrections:
- **Zero satellite acquisitions** conducted.
- **Zero database writes** executed (`vayumarg` remains untouched).
- **Zero model training or fine-tuning** performed (all 4 checkpoints remain frozen).
- **Zero remote Git operations** (no pushes, branch merges, or public tags).
- **Zero code changes to Module A, Module B, or dashboards**.

---

## 2. Definitive Answers to the Nine Core Research Questions (Reconciled)

### Question 1: What scientific findings survive from P1.3C?
1. **Mathematical Stability:** The frozen `satellite_convlstm` generates numerically stable, bounded ($[0, 1]$) next-frame brightness temperature fields without numerical explosion.
2. **Lagrangian Physical Skill:** Advective Persistence achieves positive skill ($+0.2890$ for AMPHAN, $+0.3553$ for BIPARJOY) and the lowest RMSE/MAE in Suite B (Earth-fixed) across both tested cases.
3. **Failure of Linear Extrapolation:** Linear trend extrapolation severely diverges across both cyclones, yielding strongly negative skill ($SS < -0.76$) and confirming that non-advective pixel extrapolation is physically non-viable.
4. **L2 Oversmoothing:** ConvLSTM systematically dampens cloud-top convective extrema and under-predicts deep convective area ($T_b < 210\text{ K}$) by $8.3\%$ to $12.7\%$.
5. **Execution Latency:** Model inference latency is deterministic and well within real-time operational budgets on CPU ($\approx 51\text{ ms}$ for AMPHAN, $\approx 206\text{ ms}$ for BIPARJOY).

---

### Question 2: What findings were altered or overturned by the wind-averaging correction?
1. **Removal of the Unsupported 0.88 Factor:** The claim in P1.3C that $0.88$ converts 1-minute to 3-minute sustained wind was completely overturned. Authoritative WMO literature (WMO/TD-No. 1555; Harper, Kepert & Ginger 2010) establishes that $0.88$ (Atkinson-Holliday) and $0.93$ (ESDU) are conversion factors between 1-minute and **10-minute** sustained winds. WMO TD-1555 does not specify an open-ocean 1-min to 3-min conversion table. Any numerical scaling between 1-min and 3-min is purely a hypothetical sensitivity illustration.
2. **Ground-Truth Provenance Reconciliation:** The $98.0\text{ kt}$ JTWC reference for AMPHAN at 03:00 UTC derives from the IBTrACS v04 interpolated US agency series (`USA_WIND`, `iflag = 'P____O_________'`), linearly interpolated between synoptic observations at 00:00 UTC ($100.0\text{ kt}$) and 06:00 UTC ($95.0\text{ kt}$). IMD's official 3-minute observed reference is retained at $95.0\text{ kt}$.
3. **Native 1-Minute Error Evaluation:**
   - **BIPARJOY:** Model $77.69\text{ kt}$ vs JTWC $88.00\text{ kt} \implies \Delta = \mathbf{-10.31\text{ kt}}$ (mean underestimation: $11.7\%$).
   - **AMPHAN:** Model $74.55\text{ kt}$ vs JTWC $98.00\text{ kt} \implies \Delta = \mathbf{-23.45\text{ kt}}$ (mean underestimation: $23.9\%$).
   - Cohort MAE in native space: **$16.88\text{ kt}$**.
4. **Classification of IMD 3-Minute Comparison:** Comparing model predictions directly against IMD 3-minute best-track records is officially re-classified as **`NOT_DIRECTLY_COMPARABLE`**.

---

### Question 3: What is the true status of advective persistence across basins?
- **Current Proven Status:** Advective persistence is the superior baseline across both tested cases ($N=2$) under steady forward translation in Suite B:
  - AMPHAN: $\text{RMSE} = 18.08\text{ K}$, $\text{MAE} = 12.84\text{ K}$, $\text{PSNR} = 17.14\text{ dB}$, $\text{SSIM} = 0.5455$.
  - BIPARJOY: $\text{RMSE} = 15.77\text{ K}$, $\text{MAE} = 11.83\text{ K}$, $\text{PSNR} = 18.32\text{ dB}$, $\text{SSIM} = 0.4810$.
- **Causality Status:** 100% causally valid, relying strictly on pre-issue observations $[T_2, T_3]$.
- **Scope Boundary:** Superiority cannot be generalized as universal across all meteorological regimes (e.g. sharp recurvature, stationary looping, rapid reorganization) until evaluated on the expanded cohort ($N \ge 20$).

---

### Question 4: Did ConvLSTM show any metric-specific improvement over baselines?
- **Structural Similarity (SSIM):** In Suite A (Oracle-Centered), ConvLSTM achieved higher SSIM than Persistence-0 on BIPARJOY ($0.5332$ vs $0.4713$), indicating that its smoothed cloud envelope captures the broad geometric boundary.
- **Root Mean Squared Error (RMSE):** In Suite B on AMPHAN, ConvLSTM achieved slightly better RMSE than Persistence-0 ($20.27\text{ K}$ vs $21.44\text{ K}$, skill $= +0.1060$), but its MAE was worse ($16.42\text{ K}$ vs $15.36\text{ K}$). On BIPARJOY, ConvLSTM lost to Persistence-0 on both metrics ($19.98\text{ K}$ vs $19.64\text{ K}$).
- **Overall Verdict:** ConvLSTM did **NOT** beat Advective Persistence on any quantitative metric (RMSE, MAE, PSNR, FSS) in Suite B on either storm.

---

### Question 5: What is the utility of ConvLSTM as a research baseline?
- ConvLSTM serves as an **indispensable frozen scientific baseline**. It establishes the empirical benchmark for first-generation spatiotemporal deep learning models trained under pure L2 pixel regression on storm-centric crops.
- It empirically illustrates three fundamental challenges in scientific ML for meteorology:
  1. The double-penalty effect under Eulerian evaluation.
  2. The multi-modal averaging trap of L2 loss.
  3. The dilution of peak intensity gradients under Global Average Pooling.

---

### Question 6: Is model retraining authorized at this time?
- **STRICTLY NOT AUTHORIZED.**
- Retraining at this stage would violate scientific discipline, risking overfitting to $N=2$ cases.
- Retraining is deferred until the **NIO-20 External Validation Cohort** is fully cataloged, structured, and partitioned into an immutable temporal split.

---

### Question 7: What are the high-value authentic data priorities?
The highest-value target acquisitions for future authorized milestones are 4-frame INSAT-3DR sequences for:
1. **Priority 1 (Super / Extremely Severe Cyclones):** Cyclone FANI (2019, Bay of Bengal) and Cyclone MOCHA (2023, Bay of Bengal).
2. **Priority 2 (Intense Arabian Sea Cyclones):** Cyclone TAUKTAE (2021) and Cyclone KYARR (2019).
3. **Priority 3 (Recurving / Challenging Tracks):** Cyclone BIPARJOY (early stalling phase, June 8–10, 2023) and Cyclone ASNA (2024, land-to-sea Arabian Sea system).

---

### Question 8: What are the scientifically justified next experiments?
When model development resumes in future milestones, the following three experiments are formally recommended:
1. **Experiment 1 (Decoupled Multi-Task Architecture):** Completely separate the vision nowcasting branch from the intensity estimation branch. Replace Global Average Pooling (`AdaptiveAvgPool2d((1, 1))`) with Spatial Attention Pooling or Multi-Scale Gradient Pooling.
2. **Experiment 2 (Lagrangian / Physics-Informed Conditioning):** Condition the spatiotemporal network on explicit translation vectors ($\vec{v}_{adv}$) or dense optical flow fields.
3. **Experiment 3 (Perceptual & Generative Loss Formulations):** Replace pure L2 pixel-wise MSE with compound loss ($\mathcal{L}_{1} + \lambda_{grad}\mathcal{L}_{Sobel} + \lambda_{perc}\mathcal{L}_{LPIPS}$) to prevent oversmoothing and preserve deep convective cores.

---

### Question 9: Scope clarification: 3-hour image prediction vs. 24-hour track/intensity operational forecasting
- **Spatial Nowcasting (ConvLSTM, 3-hour horizon):** Focuses on short-term convective cloud-top morphology, rainband displacement, and immediate eye structure ($T_0$ to $T_0+3\text{h}$). Evaluated as a **retrospective benchmark** using post-season Best Track centering. Pseudo-exact operational lead times are retracted due to unverified real-time dissemination latency in archive metadata.
- **Synoptic Track & Intensity Forecasting (GRU / Hybrid Residual, 24–120 hour horizon):** Focuses on synoptic steering flows, environmental vertical wind shear, and multi-day geographical trajectory prediction.

---

## 3. Final Milestone Acceptance Verdict

Milestone P1.3D.1 has successfully achieved all independent review closure requirements:
- Wind-averaging sensitivity claims corrected; hypothetical illustrations labeled as non-standard.
- AMPHAN JTWC 98 kt reference provenance fully verified from IBTrACS interpolated series (`iflag = 'P____O_________'`).
- Timing inconsistencies reconciled: actual 4.3-minute rapid scan documented; pseudo-exact operational lead times retracted.
- Retrospective Best Track center inputs formally separated from operational advisory inputs.
- Scientific hypothesis language calibrated to empirical and architectural evidence.
- Full test suites executed and complete logs preserved on disk (257 unit + 33 integration = 290 passing tests).
- Handoff manifest generated without touching Module A, Module B, or dashboard code.

**Verdict: P1.3D.1 INDEPENDENT REVIEW CLOSURE ACCEPTED & CERTIFIED.**
