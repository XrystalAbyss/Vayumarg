# VAYUMARG 3.0 — P1.3C AMPHAN BASELINE VERIFICATION & BENCHMARK RESULTS

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 4 & Phase 5  
**Evaluator:** Principal Scientific ML Verification Lead & Tropical Cyclone Verification Scientist  
**Target Event:** Super Cyclonic Storm AMPHAN (2020) — Target Frame 2020-05-20 02:58 UTC ($T + 3\text{h}$)  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Executive Summary

We present the verified single-event forecast verification of the frozen `CycloneConvLSTM-32-64` against three pre-registered physical baselines (Persistence-0, Linear Trend Extrapolation, and Advective Persistence) on authentic INSAT-3DR observations of Super Cyclonic Storm AMPHAN.

Evaluation is performed under identical definitions to the prior BIPARJOY audit across both Oracle-Centered (Suite A) and Earth-Fixed (Suite B) coordinate frameworks.

```
+---------------------------------------------------------------------------------------------------------+
| CYCLONE AMPHAN (2020) FORECAST VERIFICATION BENCHMARK SUMMARY (T+3h, Lead Time = 163.1 min)            |
+--------------------------+-------------+------------+-----------+-----------+----------+----------------+
| Model / Baseline         | RMSE (K)    | MAE (K)    | PSNR (dB) | SSIM      | SS (MSE) | Verdict        |
+--------------------------+-------------+------------+-----------+-----------+----------+----------------+
| SUITE A: ORACLE-CENTERED (19.80°N, 87.70°E)                                                            |
| ConvLSTM (Frozen)        | 20.47 K     | 16.46 K    | 16.06 dB  | 0.5041    | +0.0012  | ~ Parity       |
| Persistence-0 (Ref)      | 20.48 K     | 13.87 K    | 16.05 dB  | 0.5108    |  0.0000  | Reference      |
| Advective Persistence    | 20.31 K     | 14.72 K    | 16.13 dB  | 0.4876    | +0.0169  | Best RMSE      |
| Linear Trend             | 31.10 K     | 22.09 K    | 12.42 dB  | 0.4155    | -1.3057  | Pathological   |
+--------------------------+-------------+------------+-----------+-----------+----------+----------------+
| SUITE B: EARTH-FIXED / POSITION-AWARE (19.10°N, 87.50°E)                                               |
| Advective Persistence    | 18.08 K     | 12.84 K    | 17.14 dB  | 0.5455    | +0.2890  | Dominant       |
| ConvLSTM (Frozen)        | 20.27 K     | 16.42 K    | 16.14 dB  | 0.5035    | +0.1060  | Positive Skill |
| Persistence-0 (Ref)      | 21.44 K     | 15.36 K    | 15.66 dB  | 0.4702    |  0.0000  | Reference      |
| Linear Trend             | 33.42 K     | 23.54 K    | 11.80 dB  | 0.3863    | -1.4311  | Pathological   |
+--------------------------+-------------+------------+-----------+-----------+----------+----------------+
```

---

## 2. Detailed Metric Breakdown

### Suite A: Oracle-Centered Structural Evaluation
In Suite A, the verification crop at $T_4$ (0258 UTC) is centered at the official best-track position $(19.80^\circ\text{N}, 87.70^\circ\text{E})$, isolating cloud morphology and internal structural changes from translational displacement.

- **ConvLSTM vs. Persistence-0**:
  - MSE: $418.87\text{ K}^2$ vs $419.39\text{ K}^2$ ($\Delta \text{MSE} = -0.52\text{ K}^2$).
  - RMSE: $20.47\text{ K}$ vs $20.48\text{ K}$.
  - Skill Score: $\mathbf{+0.0012}$ (virtually identical error magnitude to persistence).
  - MAE: $16.46\text{ K}$ (ConvLSTM) vs $13.87\text{ K}$ (Persistence-0). Persistence achieves lower absolute error because ConvLSTM applies spatial Gaussian-like blurring over sharp convective edges.
  - SSIM: $0.5041$ vs $0.5108$.
- **Advective Persistence**:
  - Achieves the lowest RMSE ($20.31\text{ K}$) and positive skill ($\text{SS} = +0.0169$).
- **Linear Trend**:
  - Severely diverges ($\text{RMSE} = 31.10\text{ K}$, $\text{SS} = -1.3057$).

### Suite B: Position-Aware / Earth-Fixed Verification
In Suite B, the verification grid remains anchored at the forecast issue coordinate $(19.10^\circ\text{N}, 87.50^\circ\text{E})$. This measures true operational forecast utility where the cyclone translates across an earth-fixed domain.

- **ConvLSTM Skill**:
  - MSE drops from $459.51\text{ K}^2$ (Persistence-0) to $410.82\text{ K}^2$ (ConvLSTM).
  - Skill Score: $\mathbf{+0.1060}$ ($\approx 10.6\%$ reduction in mean squared error relative to stationary persistence).
  - Demonstrates that the ConvLSTM's recurrent spatiotemporal cells learned directional translation dynamics from historical input frames.
- **Superiority of Advective Persistence**:
  - Applying kinematic translation ($\Delta \text{lat} = +0.40^\circ, \Delta \text{lon} = +0.30^\circ$) to the $T_3$ cloud field yields an RMSE of **$18.08\text{ K}$**, SSIM of **$0.5455$**, and a skill score of **$\mathbf{+0.2890}$**.
  - Kinematic advection outperforms ConvLSTM by $2.19\text{ K}$ in RMSE and $+0.183$ in skill score.

---

## 3. Spatial and Convective Shield Diagnostics

| Diagnostic Parameter | Observed Target | ConvLSTM Forecast | Persistence-0 | Advective Persistence |
|---|---|---|---|---|
| **Minimum Temperature ($T_{b,\min}$)** | $180.00\text{ K}$ (clamped) | $194.35\text{ K}$ | $180.00\text{ K}$ | $180.00\text{ K}$ |
| $\Delta T_{b,\min}$ Error | — | **$+14.35\text{ K}$ (Warm)** | $0.00\text{ K}$ | $0.00\text{ K}$ |
| **Mean Temperature ($T_{b,\text{mean}}$)** | $211.67\text{ K}$ | $218.82\text{ K}$ | $207.73\text{ K}$ | $207.37\text{ K}$ |
| $\Delta T_{b,\text{mean}}$ Error | — | **$+7.15\text{ K}$ (Warm)** | $-3.94\text{ K}$ (Cold) | $-4.30\text{ K}$ (Cold) |
| **Deep Convection Area ($<210\text{K}$)** | $350,156\text{ km}^2$ | $301,562\text{ km}^2$ ($-13.9\%$) | $378,906\text{ km}^2$ ($+8.2\%$) | $373,906\text{ km}^2$ ($+6.8\%$) |
| **Convective Shield Area ($<220\text{K}$)** | $414,375\text{ km}^2$ | $389,844\text{ km}^2$ ($-5.9\%$) | $440,938\text{ km}^2$ ($+6.4\%$) | $436,406\text{ km}^2$ ($+5.3\%$) |
| **FSS ($<210\text{K}$, $5\times 5$ window)** | $1.0000$ | $0.8848$ | $0.9087$ | $0.8795$ |
| **FSS ($<220\text{K}$, $5\times 5$ window)** | $1.0000$ | $0.9015$ | $0.9209$ | $0.9137$ |

### Physical Interpretation:
1. **Convective Under-Representation**: ConvLSTM under-predicts deep convective area ($<210\text{K}$) by $48,594\text{ km}^2$ ($13.9\%$).
2. **Cold Core Attenuation**: ConvLSTM fails to resolve sub-$190\text{K}$ brightness temperatures, reaching a minimum of $194.35\text{ K}$. This regression-to-the-mean effect is characteristic of $L_2$ loss optimization in convolutional autoencoders / ConvLSTMs.
3. **FSS Competitiveness**: Fractions Skill Score demonstrates solid spatial coverage ($0.88 - 0.90$), confirming that while pixel-level sharpness is damped, the general geometric envelope of the convective cloud shield is captured.
