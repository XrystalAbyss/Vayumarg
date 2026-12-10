# VAYUMARG 3.0 — P1.3E MODULE A READINESS & EVALUATION REPORT
## Present-State Satellite Intensity Estimation & Category Classification

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3E Final Report  
**Author:** Lead Satellite ML Engineer & Tropical Cyclone Verification Lead  
**Branch:** `feat/v3-p13e-module-a-readiness`  
**Base Commit:** `08c1ea8` (P1.3C Two-Cyclone Benchmark Base)  
**Evaluation Status:** **DELIVERED & INTEGRATION-READY (EXPERIMENTAL PROTOTYPE WITH DOCUMENTED TRANSFER LIMITATIONS)**

---

## 1. Executive Scientific Verdict

1. **Working & Reproducible Present-State Model**:  
   Module A now possesses a verified, callable inference service (`ModuleAInferenceService` and `predict_current_intensity`) powered by `satellite_cnn` (`CycloneCNNRegressor`, modified ResNet-18 IR Single-Channel; checkpoint SHA-256 `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`). All 10 automated unit tests pass cleanly.
2. **Native Wind Standard**:  
   The model natively outputs **1-minute maximum sustained surface wind (knots)** at $10\text{ m}$ elevation (NOAA/JTWC standard). The invalid historical $0.88$ scalar conversion has been excised. Comparison with operational IMD 3-minute sustained winds is bounded using the Harper et al. (2010) marine boundary-layer turbulence formulation ($R_{3/1} \in [0.93, 0.95]$), and direct IMD comparisons are strictly labeled `NOT_DIRECTLY_COMPARABLE`.
3. **Cross-Sensor Domain Transfer Reality**:  
   Zero-shot transfer from NOAA GOES/Himawari Clean IR ($10.3 - 10.4\ \mu\text{m}$) to ISRO INSAT-3DR/3DS TIR-1 ($10.8\ \mu\text{m}$) across $N=10$ eligible North Indian Ocean observations achieves:
   - **Native Wind MAE**: **$23.97\text{ kt}$** (against JTWC 1-minute ground truth)
   - **Native Wind RMSE**: **$31.00\text{ kt}$**
   - **Mean Bias**: **$-23.97\text{ kt}$** (Systematic severe underestimation on high-intensity cyclones)
   - **Pearson $r$**: **$0.1504$** (Linear correlation is essentially absent across cross-sensor cases)
   - **Exact Category Accuracy (6 bins)**: **$70.0\%$**
   - **Within $\pm 1$ Category Accuracy**: **$90.0\%$**
   - **Macro-F1**: **$0.6947$**
4. **Key Scientific Warnings for University Evaluation**:
   - **Severe Underestimation of Super Cyclones**: The continuous regression head saturates around $75 - 80\text{ kt}$. On Super Cyclone Fani ($135\text{ kt}$ JTWC / $115\text{ kt}$ IMD), the model predicts only $55.7\text{ kt}$ (an error of $-79.3\text{ kt}$ native / $-59.3\text{ kt}$ IMD).
   - **Inverted Intensity Ranking**: The model predicts $80.3\text{ kt}$ for Biparjoy ($85\text{ kt}$ IMD) and $76.1\text{ kt}$ for Amphan ($95\text{ kt}$ IMD / $98\text{ kt}$ JTWC), inverting their true physical intensity order.
   - **Dual-Head Discrepancy**: On both Amphan and Biparjoy, the classification head predicts Category 5 ($\ge 90\text{ kt}$, $55-59\%$ confidence), while the regression head predicts $76-80\text{ kt}$ (Category 4).
   - **Operational Positioning**: The module is suitable as an **academic prototype illustrating deep learning cross-sensor transfer gaps**, but must **never be presented as an operational Dvorak replacement or operational warning guidance**.

---

## 2. Model Architecture & Checkpoint Provenance

```mermaid
flowchart TD
    A["Raw Satellite Asset<br/>INSAT-3DR/3DS HDF5 Crop"] --> B["ModuleAInferenceService<br/>Radiometric & Quality Checks"]
    B --> C["Kelvin to Inverted Grayscale<br/>T_B in [180K, 310K] -> [0, 255]"]
    C --> D["PyTorch Preprocessing<br/>Resize 128x128, Norm mean=0.45, std=0.22"]
    D --> E["CycloneCNNRegressor<br/>Modified ResNet-18 Backbone (1-ch IR Stem)"]
    E --> F["Extract Features<br/>512-dim Global Avg Pool"]
    F --> G["Head 1: Intensity Regressor<br/>Linear 512->128->32->1"]
    F --> H["Head 2: Category Classifier<br/>Linear 512->64->6"]
    G --> I["Native 1-min Wind (kt)<br/>Continuous Prediction"]
    H --> J["Category Logits & Probs<br/>Softmax across 6 Native Bins"]
    I --> K["Harper et al. 2010 Bounds<br/>V_3min in [0.93, 0.95] * V_1min"]
    J --> L["Dual-Head Consistency Diagnostic"]
    K --> M["ModuleAInferenceResponse"]
    L --> M
```

### Checkpoint Integrity Specifications
- **Checkpoint Location**: `models/vayumarg/vision/satellite_cnn_best.pt`
- **Physical Size**: `135,432,053` bytes ($129.16\text{ MiB}$)
- **SHA-256 Checksum**: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`
- **Training Epochs**: 15 epochs with AdamW and Cosine Annealing on RTX 4050 Laptop GPU (71.35 seconds)
- **Loss Function**: Multi-task Smooth L1 (Huber, $\beta=1.0$) + $0.2 \times$ Cross-Entropy Loss

---

## 3. Minimal Evaluation Suite & Cross-Sensor Benchmark ($N=10$)

### 3.1 Comprehensive Performance Ledger

| Case ID | Cyclone Event | Satellite | Observation Time (UTC) | Predicted Wind (kt) | Predicted Native Bin | JTWC 1-min Ground Truth | JTWC Error (kt) | IMD 3-min Ground Truth | IMD Equivalent Range [0.93, 0.95] | Dual-Head Agreement | LUT Saturated? | Exposure Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `BIPARJOY_T1` | BIPARJOY | INSAT-3DR | 2023-06-12 17:58 | 72.4 kt | Bin 4 (64-89 kt) | 85.0 kt | **-12.6 kt** | 85.0 kt | [67.3, 68.8] kt | YES | YES | Exposed |
| `BIPARJOY_T2` | BIPARJOY | INSAT-3DR | 2023-06-12 20:58 | 70.1 kt | Bin 4 (64-89 kt) | 85.0 kt | **-14.9 kt** | 85.0 kt | [65.2, 66.6] kt | YES | YES | Exposed |
| `BIPARJOY_T3` | BIPARJOY | INSAT-3DR | 2023-06-12 23:58 | 80.3 kt | Bin 5 ($\ge$90 kt) | 85.0 kt | **-4.7 kt** | 85.0 kt | [74.7, 76.3] kt | **DISCREPANCY** | YES | Exposed |
| `BIPARJOY_T4` | BIPARJOY | INSAT-3DR | 2023-06-13 02:58 | 71.2 kt | Bin 4 (64-89 kt) | 88.0 kt | **-16.8 kt** | 85.0 kt | [66.2, 67.6] kt | YES | YES | Exposed |
| `AMPHAN_T1` | AMPHAN | INSAT-3DR | 2020-05-19 17:58 | 79.7 kt | Bin 5 ($\ge$90 kt) | 105.0 kt | **-25.3 kt** | 100.0 kt | [74.1, 75.7] kt | **DISCREPANCY** | YES | Exposed |
| `AMPHAN_T2` | AMPHAN | INSAT-3DR | 2020-05-19 20:58 | 78.9 kt | Bin 5 ($\ge$90 kt) | 100.0 kt | **-21.1 kt** | 100.0 kt | [73.4, 75.0] kt | **DISCREPANCY** | YES | Exposed |
| `AMPHAN_T3` | AMPHAN | INSAT-3DR | 2020-05-19 23:58 | 76.1 kt | Bin 5 ($\ge$90 kt) | 98.0 kt | **-21.9 kt** | 95.0 kt | [70.8, 72.3] kt | **DISCREPANCY** | YES | Exposed |
| `AMPHAN_T4` | AMPHAN | INSAT-3DR | 2020-05-20 02:58 | 60.0 kt | Bin 4 (64-89 kt) | 90.0 kt | **-30.0 kt** | 90.0 kt | [55.8, 57.0] kt | **DISCREPANCY** | YES | Exposed |
| `REMAL_1802` | REMAL | INSAT-3DR | 2024-05-26 18:02 | 46.9 kt | Bin 3 (48-63 kt) | 60.0 kt | **-13.1 kt** | 60.0 kt | [43.6, 44.6] kt | **DISCREPANCY** | NO | Unexposed |
| `FANI_2358` | FANI | INSAT-3DR | 2019-05-02 23:58 | 55.7 kt | Bin 3 (48-63 kt) | 135.0 kt | **-79.3 kt** | 115.0 kt | [51.8, 52.9] kt | **DISCREPANCY** | YES | Unexposed |
| `DANA_2330` | DANA | INSAT-3DS | 2024-10-25 23:30 | 35.6 kt | Bin 2 (34-47 kt) | 20.0 kt | *+15.6 kt* | *None* | [33.1, 33.8] kt | YES | NO | Ineligible |

### 3.2 Statistical Metrics Summary

```
========================================================================================
VAYUMARG 3.0 MODULE A BENCHMARK SUMMARY (N = 10 Eligible Maritime Observations)
========================================================================================
Primary Native Space (vs JTWC 1-min):
  - Mean Absolute Error (MAE):         23.97 knots (44.4 km/h)
  - Root Mean Square Error (RMSE):     31.00 knots (57.4 km/h)
  - Mean Bias Error (MBE):            -23.97 knots (Severe systematic underestimation)
  - Pearson Correlation Coefficient:   0.1504 (Weak positive correlation across domain)
  - Exact Category Accuracy:          70.0% (7 / 10 observations)
  - Within ±1 Category Accuracy:      90.0% (9 / 10 observations)
  - Macro-F1 Score:                    0.6947

Descriptive Operational Comparison (vs IMD 3-min, NOT_DIRECTLY_COMPARABLE):
  - Mean Absolute Difference:          20.87 knots
  - Harper et al. (2010) Marine Ratio: [0.93, 0.95]
========================================================================================
```

### 3.3 Confusion Matrix (6 Native 1-minute Bins)

```
                       Predicted Bin (Classifier Head)
                 Bin 0    Bin 1    Bin 2    Bin 3    Bin 4    Bin 5   | Total
Actual JTWC:   (<28kt)  (28-33)  (34-47)  (48-63)  (64-89)  (>=90kt) |
----------------------------------------------------------------------|------
Bin 0 (<28 kt)     0        0        0        0        0        0     |   0
Bin 1 (28-33 kt)   0        0        0        0        0        0     |   0
Bin 2 (34-47 kt)   0        0        0        0        0        0     |   0
Bin 3 (48-63 kt)   0        0        0        1        0        0     |   1 (Remal)
Bin 4 (64-89 kt)   0        0        0        0        3        1     |   4 (Biparjoy)
Bin 5 (>=90 kt)    0        0        0        1        1        3     |   5 (Amphan, Fani)
----------------------------------------------------------------------|------
Total Predicted    0        0        0        2        4        4     |  10
```

- **Per-Class Metrics**:
  - `Bin 3 (48-63 kt)`: Recall = $1.000$ ($1/1$), Precision = $0.500$ ($1/2$), $\text{F1} = 0.667$
  - `Bin 4 (64-89 kt)`: Recall = $0.750$ ($3/4$), Precision = $0.750$ ($3/4$), $\text{F1} = 0.750$
  - `Bin 5 (>=90 kt)`: Recall = $0.600$ ($3/5$), Precision = $0.750$ ($3/4$), $\text{F1} = 0.667$

### 3.4 Breakdown by Storm Intensity Grade

1. **Severe Cyclonic Storms ($48 - 63\text{ kt}$)**:
   - Sample: REMAL ($N=1$).
   - MAE: $13.1\text{ kt}$, Bias: $-13.1\text{ kt}$.
2. **Very Severe Cyclonic Storms ($64 - 89\text{ kt}$)**:
   - Sample: BIPARJOY ($N=4$, $T_1$ to $T_4$).
   - MAE: $12.25\text{ kt}$, Bias: $-12.25\text{ kt}$.
3. **Extremely Severe / Super Cyclones ($\ge 90\text{ kt}$)**:
   - Sample: AMPHAN ($N=4$), FANI ($N=1$).
   - MAE: **$35.52\text{ kt}$**, Bias: **$-35.52\text{ kt}$**.

---

## 4. Deep Forensic Analysis of Model Failure Modes

### 4.1 Severe Intensity Saturation & Underestimation
The ResNet-18 continuous regression head was trained on the NASA dataset, where storm frames with winds $>100\text{ kt}$ represent a small fraction ($<5\%$) of the training distribution. Consequently:
- For Super Cyclone Fani ($135\text{ kt}$ JTWC / $115\text{ kt}$ IMD), the model predicts only **$55.7\text{ kt}$** (residual of **$-79.3\text{ kt}$**).
- For Super Cyclone Amphan ($105\text{ kt}$ JTWC / $100\text{ kt}$ IMD at $T_1$), the model predicts **$79.7\text{ kt}$** (residual of **$-25.3\text{ kt}$**).
- **Physical Reason**: Deep convective cores in INSAT imagery saturate at the $179.86\text{ K}$ LUT floor. Without multispectral sounding or microwave inner-core information, the single IR channel cannot distinguish between a $75\text{ kt}$ storm and a $130\text{ kt}$ storm when both exhibit a cold central dense overcast (CDO).

### 4.2 Ordinal Ranking Inversion
A major claim in earlier unverified documentation was that the model "preserves correct ordinal intensity rankings". Forensic evaluation disproves this claim:
$$\text{AMPHAN } T_3 \text{ Ground Truth: } 98\text{ kt JTWC } (95\text{ kt IMD}) \quad > \quad \text{BIPARJOY } T_3 \text{ Ground Truth: } 85\text{ kt JTWC } (85\text{ kt IMD})$$
However, the model predicts:
$$\text{AMPHAN } T_3 \text{ Prediction: } \mathbf{76.1\text{ kt}} \quad < \quad \text{BIPARJOY } T_3 \text{ Prediction: } \mathbf{80.3\text{ kt}}$$
The model mistakenly assigns higher wind speed to the weaker storm.

### 4.3 Dual-Head Discrepancy
Across 7 of the 10 evaluated observations, the classification head and the continuous regression head disagree:
- In `AMPHAN_T1`, `AMPHAN_T2`, `AMPHAN_T3`, and `BIPARJOY_T3`, the classifier head assigns highest probability ($55 - 60\%$) to **Bin 5 ($\ge 90\text{ kt}$)**.
- Simultaneously, the continuous regression head predicts wind speeds between **$76.1\text{ kt}$ and $80.3\text{ kt}$**, which fall strictly into **Bin 4 ($64 - 89\text{ kt}$)**.
- **Root Cause**: The classification head loss penalizes misclassification across discrete bounds, while the Smooth L1 regression loss penalizes large deviations, pulling the continuous scalar toward the dataset mean ($\sim 52.5\text{ kt}$).

---

## 5. Historical Case Study Artifacts

### 5.1 Case Study 1: Cyclone BIPARJOY at $T_3$ (2023-06-12 23:58 UTC)
- **Artifact Path**: [reports/v3/artifacts/biparjoy_t3_module_a_overlay.png](file:///c:/Users/astra/Desktop/Project/Vayumarg_p13e/reports/v3/artifacts/biparjoy_t3_module_a_overlay.png)
- **Observation**: INSAT-3DR Imager TIR-1 crop centered at $20.6^\circ\text{N}, 67.0^\circ\text{E}$.
- **Ground Truth**: JTWC $85.0\text{ kt}$ (1-min) | IMD $85.0\text{ kt}$ (VSCS, 3-min).
- **Model Output**: Predicted $80.3\text{ kt}$ native (1-min) | Category Head: Bin 5 ($\ge 90\text{ kt}$, $55.9\%$ prob).
- **Diagnostic**: Regression error is small ($-4.7\text{ kt}$ native), but dual heads disagree. Harper et al. 2010 marine equivalent 3-min range is $[74.7, 76.3]\text{ kt}$.

### 5.2 Case Study 2: Cyclone AMPHAN at $T_3$ (2020-05-19 23:58 UTC)
- **Artifact Path**: [reports/v3/artifacts/amphan_t3_module_a_overlay.png](file:///c:/Users/astra/Desktop/Project/Vayumarg_p13e/reports/v3/artifacts/amphan_t3_module_a_overlay.png)
- **Observation**: INSAT-3DR Imager TIR-1 crop centered at $19.1^\circ\text{N}, 87.5^\circ\text{E}$.
- **Ground Truth**: JTWC $98.0\text{ kt}$ (1-min) | IMD $95.0\text{ kt}$ (ESCS, 3-min).
- **Model Output**: Predicted $76.1\text{ kt}$ native (1-min) | Category Head: Bin 5 ($\ge 90\text{ kt}$, $58.9\%$ prob).
- **Diagnostic**: Severe underestimation ($-21.9\text{ kt}$ native / $-18.9\text{ kt}$ IMD). Inverted ranking against Biparjoy. Harper et al. 2010 marine equivalent 3-min range is $[70.8, 72.3]\text{ kt}$.

---

## 6. Scientific Guidelines for University Evaluation

When presenting Module A to university evaluators:
1. **Highlight Engineering Rigor**: Present the full typed contract pipeline, the automated input quality checks (LUT floor detection, overland flagging), and deterministic execution under strict checksum validation.
2. **Be Scientifically Honest**: Transparently show the $23.97\text{ kt}$ cross-sensor MAE and the Fani underestimation case. Evaluators reward scientific honesty and critical error analysis far more than exaggerated accuracy claims.
3. **Clarify Averaging Conventions**: Point out the difference between JTWC 1-minute and IMD 3-minute sustained winds, explaining why applying a single $0.88$ multiplier is unphysical and how Harper et al. (2010) bounds are used instead.
4. **Distinguish Module A from ConvLSTM**: ConvLSTM is for spatiotemporal sequence extrapolation ($T=3 \rightarrow t+1$), while Module A (`satellite_cnn`) is for single-frame current-state analysis.
