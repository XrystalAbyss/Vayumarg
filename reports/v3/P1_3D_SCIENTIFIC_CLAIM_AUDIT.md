# VAYUMARG 3.0 — P1.3D.1 SCIENTIFIC HYPOTHESIS & EVIDENCE AUDIT

**Milestone:** P1.3D.1 Independent Review Closure  
**Author:** Independent Scientific Verification Engineer & ML Evaluation Lead  
**Date:** 2026-11-15  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Status:** RECONCILED & SCIENTIFICALLY CALIBRATED  

---

## 1. Overview & Methodological Scope

This audit re-evaluates five core scientific hypotheses concerning `satellite_convlstm` performance, inductive biases, and architectural behavior.

In accordance with independent review standards:
- **No causal claims are asserted without controlled ablation experiments.**
- Findings are classified strictly by what is directly established by:
  1. The underlying mathematical loss function and model source code (`src/vayumarg/ml/vision/models.py`).
  2. The empirical quantitative metrics (RMSE, MAE, SSIM, FSS, convective area).
  3. The structural properties of the training data.

---

## 2. Reclassified Hypothesis & Evidence Table

| Hypothesis ID | Scientific Hypothesis | Direct Empirical & Architectural Evidence | Alternative Hypotheses / Confounders | Calibrated Scientific Classification | Required Controlled Experiment |
|---|---|---|---|---|---|
| **H1** | **ConvLSTM internalizes physical storm translation.** | In Suite B (Earth-fixed), ConvLSTM achieves RMSE of $20.27\text{ K}$ (AMPHAN) and $19.98\text{ K}$ (BIPARJOY). It does not track spatial translation as effectively as a simple advective shift of the prior frame ($18.08\text{ K}$ and $15.77\text{ K}$). | The model was trained on storm-centered NASA TC crops where the vortex is centered at $(32, 32)$ across all frames. The network may simply reflect its training frame prior. | **EMPIRICALLY UNSUPPORTED ON TESTED CASES.** The model does not exhibit effective Eulerian translation on an earth-fixed grid; formal disproof of translation learning requires controlled shift experiments. | Controlled synthetic translation benchmark with shifted training sequences. |
| **H2** | **Pixel-wise MSE loss causes convective cloud-top oversmoothing.** | Recomputed minimum brightness temperature in predictions is $194.35\text{ K}$ (AMPHAN) and $198.54\text{ K}$ (BIPARJOY), whereas actual observations reach $180.00\text{ K}$ and $191.75\text{ K}$. Convective area $<210\text{ K}$ is underestimated by $8.3\%$ to $12.7\%$. | Architectural capacity constraints (hidden dims 32, 64; 3x3 kernels) or downsampling operations could also limit high-frequency rendering. | **CONSISTENT WITH THEORETICAL L2 CONDITIONAL MEAN DAMPING.** High empirical consistency with L2 spatial smoothing, but not causally isolated without loss ablation. | Loss-function ablation: L2 vs. L1 vs. Perceptual (LPIPS) vs. Sobel gradient loss on identical data. |
| **H3** | **Global Average Pooling causes intensity compression.** | In `src/vayumarg/ml/vision/models.py` (line 185), `AdaptiveAvgPool2d((1, 1))` averages all spatial feature activations across the 64x64 domain. Model predicts $77.69\text{ kt}$ for BIPARJOY ($88\text{ kt}$) and $74.55\text{ kt}$ for AMPHAN ($98\text{ kt}$). | Training label distribution imbalance (majority of NASA TC dataset is Category 1–2 storms, $60–80\text{ kt}$) could independently bias linear regression outputs toward the dataset mean. | **ARCHITECTURALLY PLAUSIBLE & EMPIRICALLY OBSERVED.** GAP spatial averaging dilutes peak eyewall features, but cannot be claimed as sole causal driver without pooling ablation. | Architectural ablation: Global Average Pooling vs. Global Max Pooling vs. Spatial Attention Pooling. |
| **H4** | **Advective persistence is superior to ConvLSTM across basins.** | In Suite B, Advective Persistence achieved lower RMSE ($18.08\text{ K}$ vs $20.27\text{ K}$ on AMPHAN; $15.77\text{ K}$ vs $19.98\text{ K}$ on BIPARJOY) and positive skill ($+0.29$ and $+0.36$) across both tested storms. | Both tested events featured relatively steady translational velocity over the 3-hour window. Advective persistence is expected to degrade during rapid track recurvature, stalling, or structural reorganization. | **DEMONSTRATED ON TESTED STEADY-MOTION CASES ($N=2$).** Valid empirical finding for these specific events; cannot be generalized as universal across all meteorological regimes. | Multi-storm benchmark evaluation on expanded cohort ($N \ge 20$) stratified by track curvature and translation speed. |
| **H5** | **Cloud-top reconstruction errors cause surface-wind errors.** | In `CycloneConvLSTM`, `future_wind = self.intensity_regressor(pooled)` and `next_frame = self.frame_decoder(final_h)` branch in parallel from `final_h`. The wind regressor does not ingest `next_frame`. | Both heads share the upstream spatiotemporal feature encoder; representation deficiencies in the encoder affect both outputs simultaneously. | **COMPUTATIONALLY DECOUPLED IN FORWARD GRAPH.** Next-frame image reconstruction error does not causally propagate into the intensity prediction head, though shared latent features may covary. | Decoupled training: train vision nowcaster and intensity regressor independently and measure error correlation. |

---

## 3. Methodological Rigor & Future Direction

1. **Unchanged Quantitative Baseline:** The empirical numerical metrics (RMSE, MAE, PSNR, SSIM, FSS, convective area) remain fully validated and unmutated.
2. **Controlled Experiment Protocol:** Future milestones will conduct formal ablation studies (loss function comparisons, pooling variants, and coordinate shift benchmarks) before publishing causal assertions.
