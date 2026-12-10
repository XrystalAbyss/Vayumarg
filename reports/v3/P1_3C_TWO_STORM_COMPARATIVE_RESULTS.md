# VAYUMARG 3.0 — P1.3C TWO-STORM COMPARATIVE RESULTS & BENCHMARK SYNTHESIS

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3C Phase 5 & Phase 7  
**Evaluator:** Principal Scientific ML Verification Lead & Statistical Evaluation Scientist  
**Sample:** $N = 2$ Authentic INSAT-3DR Tropical Cyclone Events  
- **Event 1:** Cyclone BIPARJOY (Arabian Sea, June 2023)  
- **Event 2:** Cyclone AMPHAN (Bay of Bengal, May 2020)  
**Branch:** `feat/v3-p13c-two-cyclone-validation`

---

## 1. Cross-Storm Evaluation Synthesis ($N=2$)

A direct side-by-side comparison of the frozen `CycloneConvLSTM-32-64` and reference baselines is presented below under identical mathematical formulations:

### Table 1: Dual-Storm Verification Benchmark Comparison
```
+---------------------------------------------------------------------------------------------------------+
| METRIC / BASELINE          | BIPARJOY (2023) — Arabian Sea             | AMPHAN (2020) — Bay of Bengal          |
|                            | ConvLSTM    Persist-0     Advect-Pers     | ConvLSTM    Persist-0     Advect-Pers   |
+----------------------------+-------------------------------------------+----------------------------------------+
| SUITE A: ORACLE-CENTERED   |                                           |                                        |
| RMSE (Kelvin)              | 17.50 K     16.47 K       16.02 K         | 20.47 K     20.48 K       20.31 K       |
| MAE (Kelvin)               | 14.41 K     12.35 K       12.35 K         | 16.46 K     13.87 K       14.72 K       |
| PSNR (dB, 130K scale)      | 17.42 dB    17.95 dB      18.19 dB        | 16.06 dB    16.05 dB      16.13 dB      |
| SSIM (7x7 window)          | 0.5332      0.4713        0.4547          | 0.5041      0.5108        0.4876        |
| Skill Score (vs Persist-0) | -0.1293     0.0000        +0.0535         | +0.0012     0.0000        +0.0169       |
| Linear Trend Skill Score   |             -1.1114                       |             -1.3057                    |
+----------------------------+-------------------------------------------+----------------------------------------+
| SUITE B: EARTH-FIXED       |                                           |                                        |
| RMSE (Kelvin)              | 19.98 K     19.64 K       15.77 K         | 20.27 K     21.44 K       18.08 K       |
| MAE (Kelvin)               | 16.60 K     15.00 K       11.83 K         | 16.42 K     15.36 K       12.84 K       |
| PSNR (dB, 130K scale)      | 16.27 dB    16.42 dB      18.32 dB        | 16.14 dB    15.66 dB      17.14 dB      |
| SSIM (7x7 window)          | 0.5286      0.4548        0.4810          | 0.5035      0.4702        0.5455        |
| Skill Score (vs Persist-0) | -0.0354     0.0000        +0.3553         | +0.1060     0.0000        +0.2890       |
| Linear Trend Skill Score   |             -0.7642                       |             -1.4311                    |
+----------------------------+-------------------------------------------+----------------------------------------+
| INTENSITY AUDIT            |                                           |                                        |
| Model Predicted Wind (kt)  | 77.69 kt (1-min)                          | 74.55 kt (1-min)                       |
| IMD Ground Truth (3-min)   | 85.00 kt                                  | 95.00 kt                               |
| JTWC Ground Truth (1-min)  | 88.00 kt                                  | 100.00 kt                              |
| IMD-Equivalent Pred (kt)   | 68.37 kt                                  | 65.61 kt                               |
| Intensity Delta (IMD-eq)   | -16.63 kt (Under-predicted)               | -29.39 kt (Severely under-predicted)   |
| Intensity Delta (JTWC)     | -10.31 kt (Under-predicted)               | -25.45 kt (Severely under-predicted)   |
+----------------------------+-------------------------------------------+----------------------------------------+
```

---

## 2. Invariant Scientific Findings Across Both Basins

1. **Advective Persistence is the Uncontested Benchmark Winner**:
   - In both Arabian Sea (BIPARJOY) and Bay of Bengal (AMPHAN), simple kinematic advection based on pre-issue storm motion is the top-performing model across Earth-Fixed verification:
     - BIPARJOY: $\text{RMSE} = 15.77\text{ K}$, $\text{Skill} = \mathbf{+0.3553}$
     - AMPHAN: $\text{RMSE} = 18.08\text{ K}$, $\text{Skill} = \mathbf{+0.2890}$
   - Kinematic advection beats the neural ConvLSTM by $4.21\text{ K}$ in BIPARJOY and by $2.19\text{ K}$ in AMPHAN.
   - **Operational Recommendation**: Any future deep learning model deployed in VAYUMARG must be compared against advective persistence, not merely stationary persistence-0.

2. **Linear Trend Extrapolation Universally Diverges**:
   - Across both cases and both coordinate suites, linear trend extrapolation produces catastrophic degradation:
     - BIPARJOY: $\text{Skill} = -0.76$ to $-1.11$, $\text{RMSE} = 23.9\text{K} - 26.1\text{K}$
     - AMPHAN: $\text{Skill} = -1.31$ to $-1.43$, $\text{RMSE} = 31.1\text{K} - 33.4\text{K}$
   - Satellite pixel-level differential heating and turbulent convection exhibit high spatial noise that causes first-order temporal differencing ($2T_3 - T_2$) to blow up.

3. **ConvLSTM Shows Basin-Dependent Spatial Skill**:
   - In BIPARJOY (slow, curving Arabian Sea track), ConvLSTM underperformed stationary persistence in both suites ($\text{Skill} = -0.129$ in Suite A, $-0.035$ in Suite B).
   - In AMPHAN (fast, northward translation in Bay of Bengal), ConvLSTM achieved **positive skill** in both suites ($\text{Skill} = +0.001$ in Suite A, $\mathbf{+0.106}$ in Suite B).
   - Because AMPHAN moved rapidly ($\sim 15\text{ km/h}$ northward), stationary persistence suffered heavy spatial mismatch errors ($\text{RMSE} = 21.44\text{ K}$), allowing the ConvLSTM's recurrent advection dynamics to demonstrate genuine skill over a stationary frame.

4. **Systematic Intensity Saturation**:
   - For BIPARJOY (Category 1/2 intensity), the model predicted $77.7\text{ kt}$ vs $85\text{ kt}$ IMD / $88\text{ kt}$ JTWC.
   - For AMPHAN (Super Cyclone / Category 4/5 intensity), the model predicted $74.6\text{ kt}$ vs $95\text{ kt}$ IMD / $100\text{ kt}$ JTWC.
   - The frozen model's intensity regression head compresses extreme storm intensities towards the training dataset mean ($\approx 70-80\text{ kt}$), underestimating catastrophic cyclones like AMPHAN by $\sim 25-29\text{ kt}$.

---

## 3. Methodological Boundary & Statistical Power ($N=2$)

> [!WARNING]
> With exactly $N = 2$ external validation cases, **no general statistical significance can be claimed** regarding the overall superiority or operational viability of the ConvLSTM architecture. These findings serve as an authentic, empirical two-storm case study establishing baseline performance bounds and highlighting critical areas for future physical-loss regularization.
