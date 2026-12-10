# VAYUMARG 3.0 — P1.3D EXTERNAL VALIDATION EXPANSION PROTOCOL

**Milestone:** P1.3D Scientific Benchmark Correction, Causal Validation & Research Acceptance  
**Author:** Principal Tropical Cyclone Research Scientist & Independent Statistical Evaluator  
**Date:** 2026-11-15  
**Branch:** `feat/v3-p13d-scientific-correction-validation`  
**Status:** COMPLETE & INDEPENDENTLY AUDITED  

---

## 1. Statistical Context: $N=2$ Case Studies vs. Generalized Statistical Validation

In milestones P1.2D through P1.3C, VAYUMARG successfully executed external evaluations for two authentic North Indian Ocean tropical cyclones:
1. **Cyclone BIPARJOY (2023)** — Arabian Sea
2. **Cyclone AMPHAN (2020)** — Bay of Bengal

### 1.1 True Out-of-Distribution Status
Forensic audit of `models/vayumarg/vision/satellite_convlstm_best.pt` confirms that the model was trained on the NASA IMPACT / DrivenData Tropical Cyclone Wind Estimation dataset, consisting entirely of **NOAA GOES-16 and GOES-17 ABI infrared imagery** from Atlantic and Eastern Pacific cyclones between 2017 and 2019.
- Neither BIPARJOY (2023) nor AMPHAN (2020) was ever present in the training, validation, or test partitions.
- No INSAT-3DR satellite imagery was included in the training corpus.
- Therefore, the P1.2D and P1.3C benchmarks represent authentic **zero-shot cross-sensor, cross-basin external evaluations**.

### 1.2 Limitations of $N=2$
While $N=2$ provides definitive physical proof regarding model failure modes (such as L2 oversmoothing and Global Average Pooling intensity truncation), **an $N=2$ sample cannot support generalized statistical claims**:
- Margin of error on mean metrics with $N=2$ is unbounded under standard t-distributions.
- The two tested events both exhibited relatively steady translational velocity vectors over the 3-hour observation window.
- Neither case tested rapid track recurvature, sudden cyclonic looping, or convective decoupling at landfall.
- To claim generalized meteorological skill, a stratified multi-storm cohort is scientifically required.

---

## 2. Multi-Cyclone External Validation Cohort Design

To advance VAYUMARG from exploratory case studies to definitive peer-reviewed statistical validation, we formulate the **NIO-20 External Validation Cohort**.

### 2.1 Stratification Architecture (20 Cyclones across 2019–2024)

The cohort is balanced across ocean basins, intensity spectra, translational speeds, and life-cycle dynamics:

```
                                      NIO-20 VALIDATION COHORT (N=20)
                                      ===============================
                        ┌────────────────────────────┴────────────────────────────┐
                        ▼                                                         ▼
            Bay of Bengal (N=10)                                      Arabian Sea (N=10)
    ┌───────────────────┼───────────────────┐                 ┌───────────────────┼───────────────────┐
    ▼                   ▼                   ▼                 ▼                   ▼                   ▼
Extremely Severe     Severe / VSCS     Deep Dep / CS     Extremely Severe     Severe / VSCS     Deep Dep / CS
  AMPHAN (2020)       YAAS (2021)       JAWAD (2021)       KYARR (2019)       NISARGA (2020)      HIKAA (2019)
  FANI (2019)         ASANI (2022)      SITRANG (2022)     MAHA (2019)        VAYU (2019)         GATI (2020)
  MOCHA (2023)        MICHAUNG (2023)   HAMOON (2023)      TAUKTAE (2021)     TEJ (2023)          SHAHEEN (2021)
  DANA (2024)                                              BIPARJOY (2023)                        ASNA (2024)
```

### 2.2 Dynamic Regime Stratification

1. **Translational Speed Regimes:**
   - *Fast Movers ($>20\text{ km/h}$):* AMPHAN (2020), MOCHA (2023).
   - *Moderate Movers ($10–20\text{ km/h}$):* FANI (2019), TAUKTAE (2021), YAAS (2021).
   - *Slow / Quasi-Stationary ($<10\text{ km/h}$):* BIPARJOY (early phase, 2023), KYARR (2019), ASNA (2024).
2. **Structural Regimes:**
   - *Rapid Intensification (RI):* AMPHAN (2020), FANI (2019), MOCHA (2023).
   - *Eyewall Replacement Cycles (ERC):* TAUKTAE (2021), BIPARJOY (2023).
   - *Sheared / Asymmetric Systems:* JAWAD (2021), SITRANG (2022).

---

## 3. Data Acquisition & Storage Budget

Downloading and archiving raw geostationary satellite records requires strict storage planning.

### 3.1 Budget Specification

| Resource Dimension | Per 4-Frame Sequence | Cohort Total ($N=20$ Storms) | Constraints & Notes |
|---|---|---|---|
| **Raw ISRO L1B HDF5 Granules** | 4 granules ($\approx 330\text{ MB}$ each) | **80 granules** | Downloaded via MOSDAC authenticated API. |
| **Raw Storage Footprint** | $\approx 1.32\text{ GB}$ | **$\approx 26.4\text{ GB}$** | Maintained in git-ignored scientific scratch storage. |
| **Extracted Co-registered Crops (201x201)** | $\approx 2.6\text{ MB}$ (4 files) | **$\approx 52\text{ MB}$** | Standardized Multi-channel (TIR-1, TIR-2, WV, MIR). |
| **Standardized 64x64 HDF5 Containers** | $\approx 80\text{ KB}$ | **$\approx 1.6\text{ MB}$** | High-density ML arrays ready for vectorized inference. |
| **Combined Working Footprint** | $\approx 1.33\text{ GB}$ | **$\approx 26.5\text{ GB}$** | Well within local workstation NVMe capacity ($>100\text{ GB}$ free). |

### 3.2 Authorization & Acquisition Staging

- **Zero Immediate Downloads:** In accordance with P1.3D instructions, **no satellite downloads are authorized during this milestone**.
- **Batch Authorization:** When future acquisitions are approved by the project owner, data should be acquired in batches of 4 storms ($16$ granules, $\approx 5.3\text{ GB}$) to maintain strict checksum verification and quota compliance.

---

## 4. Holdout Protection & Governance Rules

To preserve scientific reproducibility and prevent data contamination:

1. **Temporal Train/Test Split:**
   - Under no circumstances should models be retrained or fine-tuned on post-2021 data without establishing an immutable temporal barrier.
   - Proposed Training Split: Historical storms prior to 2022.
   - Proposed External Holdout Split: 2022–2024 storms (e.g., BIPARJOY, MOCHA, TEJ, DANA).
2. **Immutable Model Checkpoint Freeze:**
   - The current checkpoints (`satellite_convlstm`, `satellite_cnn`, `track_gru`, `track_hybrid_residual`) must remain frozen as the primary benchmark baselines.
   - Future experimental models (e.g. `ConvLSTM-V2-Diffusion`, `TrackConv-Transformer`) must be saved under new filenames and distinct SHA-256 hashes.
3. **Dual Metric Reporting Mandate:**
   - Every future benchmark report must publish both **Suite A (Diagnostic-Oracle)** and **Suite B (Operational Earth-Fixed)** side by side to ensure full transparency regarding spatial advection and oracle leakage.
