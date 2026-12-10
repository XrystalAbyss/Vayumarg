# MODEL_TRAINING_READINESS.md — Vayumarg 4.0 Phase V4.3B
**System:** VAYUMARG 4.0 (AI/ML Decision Support System for Tropical Cyclone Analysis & Forecasting)  
**Target Basin:** North Indian Ocean (Bay of Bengal `BOB` & Arabian Sea `ARB`)  
**Phase:** V4.3B — Scientific Dataset Improvement & NIO Training Readiness  
**Status:** ALL 5 EXPERIMENTS FORMALLY DEFINED & RANKED BY SCIENTIFIC BENEFIT / RISK RATIO  

---

## 1. Executive Summary

Phase V4.3B has established an audited, clean foundation across both satellite imagery (213 supervised INSAT granules, 75 TCIR NIO storms) and meteorological trajectory records (9,467 IMD-native 3-minute observations). 

Before launching compute-intensive neural training runs, this document establishes a **rigorously prioritized and ranked experiment roadmap**. Each experiment specifies:
- Scientific Hypothesis
- Input Features & Preprocessing Invariants
- Architecture & Optimization Details
- Loss Function & Regularization
- Target Performance & Minimum Acceptance Thresholds
- Hard Failure / Abort Criteria
- Hardware Budget & Execution Time Limits

---

## 2. Ranked Experiment Roadmap

```
Rank 1: EXP-W3 (IMD-Native 3-Min CLIPER-Ridge Baseline)
  │     [Zero GPU, High Statistical Significance, Closes Module B Wind Defect]
  ▼
Rank 2: EXP-W4 (IMD-Native Sequence GRU Autoregressive Intensity Model)
  │     [Low GPU, Captures Non-linear Intensification Dynamics on 9,467 Fixes]
  ▼
Rank 3: EXP-A2 (NIO TCIR Single-Channel IR-Only Transfer Model)
  │     [Medium GPU, Establishes Valid Indian Ocean Benchmark at 7.14 kt Target]
  ▼
Rank 4: EXP-A3 (TCIR Controlled IR+WV Multi-Spectral Ablation ABL-03/05)
  │     [Medium GPU, Resolves +0.92 kt Degradation via Decoupled Normalization]
  ▼
Rank 5: EXP-A4 (Calibrated INSAT-3D/3DR Fine-Tuning & Domain Adaptation)
        [Full GPU, Translates TCIR Knowledge to Real Operational MOSDAC Imager Data]
```

---

## 3. Detailed Experiment Specifications

### RANK 1: Experiment EXP-W3 — IMD-Native CLIPER-Ridge Intensity Baseline

- **Primary Objective:** Establish the official, defensible statistical baseline for IMD 3-minute sustained wind forecasts at +6h, +12h, and +24h.
- **Scientific Hypothesis:** A Ridge-regularized Climatology and Persistence (CLIPER) model trained strictly on native IMD 3-minute observations will outperform persistence (W0) by $\ge 15\%$ and provide a non-leaking benchmark for future neural models.
- **Dataset:** `reports/scientific/v4_3b/IMD_WIND_DATASET_MANIFEST.csv` (9,467 fixes; 5,969 with all horizons).
  - Train: 70% (Pre-2021)
  - Validation: 15%
  - Test: 15% (plus post-2021 chronological evaluation cohort)
- **Input Features (Zero Leaking / Zero Future Information):**
  - Current Intensity ($V_0$ in kt)
  - Current Pressure ($P_0$ in hPa)
  - 6-hour past intensity trend ($\Delta V_{-6h} = V_0 - V_{-6h}$)
  - 12-hour past intensity trend ($\Delta V_{-12h} = V_0 - V_{-12h}$)
  - Latitude ($\phi_0$), Longitude ($\lambda_0$), Day of Year (cyclone season sin/cos modulation).
- **Target Horizons:** +6h, +12h, +24h native IMD 3-minute maximum sustained wind.
- **Loss Function & Regularizer:** Huber Loss ($\delta = 3.0$ kt) with $L_2$ Ridge penalty ($\alpha \in [0.1, 10.0]$ tuned via validation cross-validation).
- **Target Performance:**
  - +6h MAE: $\le 3.50$ kt
  - +12h MAE: $\le 6.20$ kt
  - +24h MAE: $\le 10.50$ kt
- **Failure Criteria:** Any target horizon performing worse than W0 Persistence, or any inclusion of 1-minute wind data.
- **Hardware & Budget:** CPU-only, execution time $< 60$ seconds.

---

### RANK 2: Experiment EXP-W4 — IMD-Native Sequence GRU Intensity Network

- **Primary Objective:** Capture non-linear multi-step intensification dynamics, rapid intensification onset, and diurnal convective pulses.
- **Scientific Hypothesis:** A bidirectional Gated Recurrent Unit (Bi-GRU) operating over variable-length past fix sequences ($T_{-24h} \dots T_0$) will reduce +24h intensity forecast MAE by $\ge 1.0$ kt relative to linear CLIPER-Ridge (EXP-W3).
- **Architecture:**
  - Input: Sequence of past states $[V_t, P_t, \phi_t, \lambda_t, \Delta t]_{t=-k}^0$ with causal masking.
  - Encoder: 2-layer Bi-GRU (hidden size 64, dropout 0.2).
  - Forecast Head: Multi-task linear projection generating simultaneous quantile forecasts ($P_{10}, P_{50}, P_{90}$) for +6h, +12h, and +24h.
- **Loss Function:** Quantile Pinball Loss ($\tau \in [0.1, 0.5, 0.9]$) providing calibrated uncertainty intervals.
- **Target Performance:**
  - +24h $P_{50}$ MAE: $\le 9.20$ kt (beating EXP-W3 $\le 10.50$ kt).
  - Rapid Intensification (RI) Brier Score: $\le 0.18$.
- **Failure Criteria:** Validation loss divergence, non-monotonic quantiles ($P_{10} > P_{50}$), or failure to beat persistence at +6h.
- **Hardware & Budget:** NVIDIA RTX GPU, batch size 64, 50 epochs, execution time $< 15$ minutes.

---

### RANK 3: Experiment EXP-A2 — North Indian Ocean TCIR Single-Channel IR-Only Transfer

- **Primary Objective:** Establish the benchmark satellite intensity estimation accuracy on authentic North Indian Ocean cyclones using clean 10.8 µm Clean IR imagery.
- **Scientific Hypothesis:** Pre-training on global TCIR/NASA archives followed by transfer fine-tuning on the 75-storm NIO subset will achieve an intensity estimation MAE of $\le 7.00$ kt on held-out North Indian Ocean storms.
- **Dataset:** 3,205 frames from `data/raw/satellite/tcir/TCIR-CPAC_IO_SH.h5` (`IO` subset).
  - Stratified 5-fold cross-validation by unique storm ID.
- **Input Channels:** IR1 (10.8 µm), normalized to $[-1, 1]$ over physical domain $[170.0, 310.0]$ K.
- **Architecture:** Modified ResNet-18 with GeM (Generalized Mean) pooling and custom cyclone regression head.
- **Loss Function:** Smooth L1 Loss with cosine annealing learning rate scheduler ($\eta_{max} = 10^{-4}, \eta_{min} = 10^{-6}$).
- **Target Performance:**
  - Mean Absolute Error: $\le 7.00$ kt on held-out NIO test folds.
  - Root Mean Squared Error: $\le 9.20$ kt.
- **Failure Criteria:** Test MAE $> 7.50$ kt, or leakage across storm boundaries.
- **Hardware & Budget:** 1 GPU, batch size 32, 40 epochs per fold, execution time $< 45$ minutes.

---

### RANK 4: Experiment EXP-A3 — Controlled TCIR IR+WV Multi-Spectral Ablation

- **Primary Objective:** Scientifically resolve why naive IR+WV concatenation degraded performance from 7.14 kt to 8.06 kt in preliminary baselines.
- **Scientific Hypothesis:** Applying **Decoupled Thermodynamic Normalization (ABL-03)** and **Dual-Stem Feature Extraction (ABL-05)** will eliminate upper-tropospheric noise amplification, allowing WV to provide valuable upper-level divergence signals and beating the single-channel IR baseline.
- **Ablation Configurations:**
  - **ABL-01:** IR1 Baseline (control, replicate 7.14 kt).
  - **ABL-02:** IR1 + WV Naive Concatenation (control, replicate 8.06 kt).
  - **ABL-03:** IR1 + WV Decoupled Normalization (IR1 $[170, 310]$ K, WV $[190, 260]$ K).
  - **ABL-04:** IR1 + Core-Gated WV (Gaussian attenuation of peripheral WV noise outside 250 km radius).
  - **ABL-05:** IR1 + WV Dual-Stem CNN with Cross-Attention Fusion.
- **Target Performance:**
  - ABL-03 / ABL-05 achieving MAE $\le 6.85$ kt (statistically significant improvement over single-channel 7.14 kt).
- **Failure Criteria:** All two-channel configurations continuing to perform worse than single-channel IR1.
- **Hardware & Budget:** 1 GPU, 5 comparative runs, 30 epochs each, execution time $< 90$ minutes total.

---

### RANK 5: Experiment EXP-A4 — Calibrated INSAT-3D/3DR Imager Fine-Tuning

- **Primary Objective:** Adapt the top-performing deep CNN from TCIR to real-world operational MOSDAC Level-1B and Level-1C INSAT imagery.
- **Scientific Hypothesis:** Physical calibration via the onboard 1024-entry Kelvin LUTs enables direct zero-shot or low-shot domain transfer of TCIR-trained weights to operational INSAT-3D/3DR imagery with minimal domain shift.
- **Dataset:**
  - 213 supervised INSAT granules matched across 21 North Indian Ocean cyclones (from `reports/scientific/v4_3b/INSAT_STORM_MATCHING_MANIFEST.csv`).
  - Preprocessed 201x201 coregistered crops from `data/processed/satellite/crops/`.
- **Domain Adaptation Strategy:**
  - Freeze convolutional backbone stages 1-3.
  - Fine-tune stage 4 and dense regression head with low learning rate ($\eta = 10^{-5}$) and heavy rotational/fluvial augmentations.
- **Target Performance:**
  - Zero-shot evaluation MAE: $\le 9.50$ kt on INSAT crops.
  - Post-fine-tuning MAE: $\le 7.50$ kt against verified IMD best-track ground truth.
- **Failure Criteria:** Post-fine-tuning MAE $> 10.0$ kt or catastrophic forgetting of TCIR benchmark representations.
- **Hardware & Budget:** 1 GPU, batch size 16, 25 epochs, execution time $< 30$ minutes.

---

## 4. Summary Matrix of Experiment Readiness

| Experiment ID | Focus Area | Data Asset | Primary Metric | Target Bound | GPU Compute | Readiness Status |
|---|---|---|---|---|---|---|
| **EXP-W3** | IMD CLIPER-Ridge | `IMD_WIND_DATASET_MANIFEST.csv` | +24h Wind MAE | $\le 10.50$ kt | 0 hr (CPU) | **READY TO EXECUTE** |
| **EXP-W4** | IMD Sequence GRU | `IMD_WIND_DATASET_MANIFEST.csv` | +24h Wind MAE | $\le 9.20$ kt | 0.25 hr | **READY TO EXECUTE** |
| **EXP-A2** | NIO IR-Only CNN | `TCIR-CPAC_IO_SH.h5` | Intensity MAE | $\le 7.00$ kt | 0.75 hr | **READY TO EXECUTE** |
| **EXP-A3** | IR+WV Ablation | `TCIR-CPAC_IO_SH.h5` | Ablation MAE | $\le 6.85$ kt | 1.50 hr | **READY TO EXECUTE** |
| **EXP-A4** | INSAT Fine-Tuning | `INSAT_STORM_MATCHING_MANIFEST.csv` | Transfer MAE | $\le 7.50$ kt | 0.50 hr | **READY TO EXECUTE** |

**Total Estimated GPU Time across All 5 Experiments:** ~3.0 hours.
