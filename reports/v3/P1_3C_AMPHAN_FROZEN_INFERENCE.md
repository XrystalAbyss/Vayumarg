# VAYUMARG 3.0 — P1.3C AMPHAN FROZEN CONVLSTM INFERENCE

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 3  
**Evaluator:** Principal Scientific ML Validation Lead & Deep Learning Verification Auditor  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Executive Summary

Deterministic forward inference was executed on the frozen pre-registered `CycloneConvLSTM-32-64` checkpoint using the authentic 3-frame INSAT-3DR standardized input tensor for Super Cyclonic Storm AMPHAN (2020).

```
+-------------------------------------------------------------------------------+
| PHASE 3 INFERENCE EXECUTION SUMMARY:                                          |
|                                                                               |
| Cyclone:                 AMPHAN (2020) — Bay of Bengal                        |
| Input Sequence:          T1 (1758 UTC), T2 (2058 UTC), T3 (2358 UTC)          |
| Input Tensor Shape:      [1, 3, 1, 64, 64] float32                            |
| Input SHA-256:           d035a15b7f1c6bfc66be20d0aa2c1d4d3d62d391c05f059d9378bc5594b3274d |
| Frozen Checkpoint:       models/vayumarg/vision/satellite_convlstm_best.pt    |
| Checkpoint SHA-256:      007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d |
|                                                                               |
| PREDICTED WIND SPEED:    74.5533 knots (138.07 km/h) [1-min sustained space]  |
| PREDICTED FRAME SHAPE:   [1, 1, 64, 64] float32 in [0, 1]                     |
| PREDICTED FRAME RANGE:   [0.1549, 0.8896] (mean = 0.7014)                    |
| PREDICTED OUTPUT SHA:    1df6486fd860df372a8bb230c038d791106009c780ecddce701beab3c444d661 |
|                                                                               |
| CPU Latency (10 runs):   mean = 246.64 ms, median = 231.37 ms, std = 49.21 ms  |
| Output Storage:          data/derived/amphan_convlstm_predicted_t4.npy        |
+-------------------------------------------------------------------------------+
```

---

## 2. Radiometric Interpretation of Forecast Cloud Field

In the VAYUMARG normalized radiometric scale:
$$\text{norm}_{01} = \text{clip}\left(\frac{310.0 - T_b}{130.0}, 0.0, 1.0\right) \iff T_b = 310.0 - (\text{norm}_{01} \times 130.0)\text{ K}$$

- **Predicted Minimum Brightness Temperature ($T_{b,\min}$)**:
  $$T_{b,\min} = 310.0 - (0.8896 \times 130.0) = \mathbf{194.35\text{ K}}$$
- **Predicted Mean Brightness Temperature ($T_{b,\text{mean}}$)**:
  $$T_{b,\text{mean}} = 310.0 - (0.7014 \times 130.0) = \mathbf{218.82\text{ K}}$$
- **Predicted Maximum Brightness Temperature ($T_{b,\max}$)**:
  $$T_{b,\max} = 310.0 - (0.1549 \times 130.0) = \mathbf{289.86\text{ K}}$$

The model projects an extensive, intensely cold convective shield ($T_b \le 220\text{K}$) across the cyclone core, with minimum core temperatures reaching $\approx 194.35\text{ K}$ (consistent with strong Central Dense Overcast / deep eyewall convection).

---

## 3. Computational Performance & Reproducibility Audit

- **Environment**: Intel x86_64, Windows, Single-thread PyTorch CPU execution.
- **Warmup Passes**: 1 full forward evaluation.
- **Benchmarked Forward Passes**: 10 consecutive executions.
- **Latency Distribution**:
  - Min: $209.12\text{ ms}$
  - Median: $231.37\text{ ms}$
  - Mean: $246.64\text{ ms}$
  - Max: $382.45\text{ ms}$
  - Std Dev: $49.21\text{ ms}$
- **Actionable Production Feasibility**: An inference latency of $\sim 247\text{ ms}$ is well within operational requirements, consuming $<0.003\%$ of the $163\text{ minute}$ lead time window between satellite downlink ($T_3 \approx 00:15\text{ UTC}$) and target validation ($T_4 = 02:58\text{ UTC}$).

All outputs are saved with full provenance in `data/manifests/p13c_amphan_inference_audit.json`.
