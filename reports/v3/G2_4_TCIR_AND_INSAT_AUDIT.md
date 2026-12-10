# VAYUMARG 3.0 — G2.4 TCIR Pretraining & INSAT Fine-Tuning Forensics Audit

**Audit Date:** {time.strftime("%Y-%m-%d", time.gmtime())}  
**Auditor Role:** Independent ML Research Auditor, Tropical Cyclone Forensics Specialist  
**Milestone:** G2.4 Model Training Provenance & Checkpoint Forensics  

---

## 1. TCIR Pretraining Verification

### Official Verdict: `TCIR_PRETRAINING_NOT_VERIFIED`

### Forensic Findings
1. **Actual Training Dataset:** The production satellite CNN (`satellite_cnn_best.pt`, SHA-256 `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`) was trained on the **NASA Tropical Cyclone Wind Estimation Benchmark Subset** (DrivenData / NASA IMPACT competition).
2. **Sensor Lineage:** The dataset consists of **NOAA GOES-16/17 Advanced Baseline Imager (ABI) Band 13 (10.3 µm clean IR)** and **Himawari-8 Band 13 (10.4 µm)** imagery.
3. **TCIR Dataset Absence:** The authentic published TCIR dataset (Chen et al. 2020, IEEE JSTARS) was **NOT** used for model pretraining.
4. **Synthetic Pilot HDF5:** The repository file `data/interim/tcir_nio_pilot.h5` is a synthetic test fixture generated using `scripts/generate_tcir_pilot.py` with `np.random.seed(42)` and Gaussian radial decay formulas. No model weights were derived from it.
5. **Dataset Manifest & Split Details:**
   - Training storms: 15 (1,619 samples)
   - Validation storms: 5 (467 samples)
   - Test storms: 5 (414 samples)
   - Total images: 2,500
   - License: CC-BY-4.0 Open Benchmark

---

## 2. INSAT Fine-Tuning Audit

### Official Verdict: `INSAT_ZERO_SHOT_ONLY`

### Audit Against 9 Mandatory Criteria
| Criteria | Requirement | Audit Evidence | Status |
|:---|:---|:---|:---:|
| 1 | Pretrained source checkpoint | `satellite_cnn_best.pt` (NOAA GOES trained) | VERIFIED |
| 2 | Genuine INSAT training samples | Zero used for training (4 crops evaluated zero-shot) | **ABSENT** |
| 3 | Source instrument metadata | ISRO INSAT-3DR/3DS TIR-1 (10.8 µm) | VERIFIED |
| 4 | Matched wind labels | Post-event IMD / JTWC best-track data | VERIFIED |
| 5 | Train/Val/Test storm separation | Not applicable (no fine-tuning occurred) | **ABSENT** |
| 6 | Fine-tuning script & config | No fine-tuning script exists in repository | **ABSENT** |
| 7 | Recorded training run | No training log or loss curve exists | **ABSENT** |
| 8 | Fine-tuned checkpoint with distinct hash | No fine-tuned `.pt` file exists | **ABSENT** |
| 9 | Before/After test comparison | Not applicable | **ABSENT** |

### Cross-Sensor Zero-Shot Evaluation Performance ($N = 10$)
The reported weak INSAT metrics represent zero-shot cross-sensor transfer degradation:
- **Eligible Observations:** $N = 10$ maritime fixes (Biparjoy T1-T4, Amphan T1-T4, Remal, Fani)
- **Mean Absolute Error (MAE):** **$23.97\text{ kt}$**
- **Root Mean Square Error (RMSE):** **$31.00\text{ kt}$**
- **Mean Bias Error (MBE):** **$-23.97\text{ kt}$** (Severe systematic underprediction)
- **Pearson Correlation ($r$):** **$0.1504$** (Negligible linear tracking across sensor domain)
- **Exact Category Accuracy:** **$70.0\%$** (Classifier head)
- **Within $\pm 1$ Category Accuracy:** **$90.0\%$**

### Root Causes of Zero-Shot Degradation
1. **Spectral Shift ($\Delta \lambda \approx 0.5\ \mu\text{m}$):** GOES Band 13 centered at $10.3\ \mu\text{m}$ vs INSAT TIR-1 at $10.8\ \mu\text{m}$.
2. **Sensor Calibration Saturation:** INSAT-3DR L1B LUT saturates at $179.86\text{ K}$, clipping deep convective cloud tops.
3. **Spatial Resolution:** GOES ABI ($2\text{ km}$ nadir) vs INSAT-3DR ($4\text{ km}$ nadir) smooths eyewall gradients.
4. **Regression Head Saturation:** Lack of Category 5 samples in training leads continuous wind head to saturate at $75 - 80\text{ kt}$.
