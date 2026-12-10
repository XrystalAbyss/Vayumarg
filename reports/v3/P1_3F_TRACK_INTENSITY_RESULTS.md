# VAYUMARG 3.0 — P1.3F TRACK & INTENSITY RESULTS
## Empirical Evaluation of Historical Baselines & Learned Models Across 1,216 Test Windows and Focal Cyclones

**Author:** Lead Tropical Cyclone Forecasting Engineer & Time-Series ML Specialist  
**Evaluation Scope:** Module B Track Trajectory & Intensity Prediction Subsystem  
**Target Date:** November 15, 2026  
**Reference Checkpoints:** `track_gru_best.pt` (`24d4788f...`), `track_hybrid_residual_best.pt` (`7f23988c...`)  
**Evaluation Manifest:** `data/manifests/p13f_forecast_evaluation_manifest.json`  

---

### 1. Benchmark Overview & Sample Size

The quantitative benchmark was evaluated across **1,216 independent test sequence windows** extracted from **51 genuinely untouched historical test storms** (North Indian Ocean 1980–2024, disjoint seed 42 split).

Every model evaluated—Baseline B0 (Persistence), Baseline B1 (Constant Motion), Baseline B2 (Learned GRU), and the Hybrid Residual Forecaster—was tested on the exact same sequence windows and historical inputs ($t \le t_{\text{issue}}$).

---

### 2. Multi-Horizon Track Forecasting Results

#### 2.1 Track Great-Circle Error Metrics by Horizon (km)

| Lead Time | Metric | B0: Persistence | B1: Constant Motion | B2: Learned GRU | Hybrid Residual |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **+6 Hours** | **Mean Error (km)** | 97.51 | **35.32** | 42.19 | **33.31** |
| | **Median Error (km)** | 93.71 | **30.15** | 36.00 | **26.93** |
| | **RMSE (km)** | 108.68 | 48.24 | 50.77 | **44.19** |
| | **25th Percentile (km)** | 59.79 | **15.56** | 22.04 | 16.59 |
| | **75th Percentile (km)** | 129.22 | **44.81** | 54.98 | 41.69 |
| | **90th Percentile (km)** | 165.17 | 66.72 | 80.31 | **61.52** |
| | **Skill vs. B0 (%)** | Reference (0.0%) | **+63.78%** | +56.73% | **+65.84%** |
| | **Skill vs. B1 (%)** | -176.08% | Reference (0.0%) | **-19.44%** | **+5.71%** |
| **+12 Hours** | **Mean Error (km)** | 193.84 | **78.27** | 89.77 | **70.62** |
| | **Median Error (km)** | 186.89 | **66.42** | 77.50 | **60.27** |
| | **RMSE (km)** | 213.73 | 98.70 | 105.49 | **87.45** |
| | **25th Percentile (km)** | 123.70 | **40.01** | 47.19 | 37.20 |
| | **75th Percentile (km)** | 257.70 | **100.74** | 120.46 | 91.77 |
| | **90th Percentile (km)** | 310.67 | 146.38 | 171.48 | **128.12** |
| | **Skill vs. B0 (%)** | Reference (0.0%) | **+59.62%** | +53.69% | **+63.57%** |
| | **Skill vs. B1 (%)** | -147.65% | Reference (0.0%) | **-14.70%** | **+9.78%** |
| **+24 Hours** | **Mean Error (km)** | 388.47 | **180.49** | 239.35 | **158.06** |
| | **Median Error (km)** | 380.50 | **156.74** | 217.92 | **138.95** |
| | **RMSE (km)** | 425.58 | 218.19 | 276.14 | **189.35** |
| | **25th Percentile (km)** | 256.33 | **100.59** | 131.05 | 87.71 |
| | **75th Percentile (km)** | 505.93 | **236.84** | 323.09 | 202.49 |
| | **90th Percentile (km)** | 623.82 | 329.13 | 446.54 | **290.88** |
| | **Skill vs. B0 (%)** | Reference (0.0%) | **+53.54%** | +38.39% | **+59.31%** |
| | **Skill vs. B1 (%)** | -115.23% | Reference (0.0%) | **-32.61%** | **+12.43%** |

#### 2.2 Key Scientific Findings on Track Performance
1. **Pure GRU Has Negative Skill Relative to Constant Motion:**
   - At +6h: Pure GRU track error (42.19 km) is **19.4% worse** than Constant-Motion Geodesic (35.32 km).
   - At +12h: Pure GRU track error (89.77 km) is **14.7% worse** than Constant-Motion Geodesic (78.27 km).
   - At +24h: Pure GRU track error (239.35 km) is **32.6% worse** than Constant-Motion Geodesic (180.49 km).
   - *Meteorological Explanation:* Pure unconstrained recurrent neural networks drift because they attempt to predict multi-step displacements without physical momentum conservation. Simple constant-motion extrapolation strongly outperforms the unconstrained neural network.
2. **Hybrid Residual Forecaster Outperforms Both Baselines:**
   - By anchoring the prediction to the geodesic extrapolation and learning only a bounded deviation ($\tanh(\cdot) \times \mathbf{M}_h$), the Hybrid model achieves:
     - +6h: 33.31 km mean error (**+5.71% skill vs. Geodesic**, **+21.06% vs. Pure GRU**)
     - +12h: 70.62 km mean error (**+9.78% skill vs. Geodesic**, **+21.34% vs. Pure GRU**)
     - +24h: 158.06 km mean error (**+12.43% skill vs. Geodesic**, **+33.96% vs. Pure GRU**)
3. **Storm-Clustered Bootstrap Significance (10,000 Iterations):**
   - +6h 95% Confidence Interval for Hybrid improvement: **[+0.88 km, +3.30 km]** (excludes zero).
   - +12h 95% Confidence Interval for Hybrid improvement: **[+4.61 km, +10.91 km]** (excludes zero).
   - +24h 95% Confidence Interval for Hybrid improvement: **[+15.04 km, +29.76 km]** (excludes zero).
   - The Hybrid model's improvement over pure constant motion is statistically significant at the 95% confidence level.

---

### 3. Multi-Horizon Intensity Forecasting Results

#### 3.1 Wind Speed Error Metrics by Horizon (knots)

| Lead Time | Metric | B0: Persistence | B2: Learned GRU | Hybrid Model (Untrained Head) |
| :---: | :--- | :---: | :---: | :---: |
| **+6 Hours** | **MAE (knots)** | **3.98** | 6.41 | 40.39 *(Untrained Head)* |
| | **RMSE (knots)** | **6.81** | 9.58 | 46.47 |
| | **Mean Bias (knots)** | 0.00 | +0.34 | -28.51 |
| | **Severe Underestimates ($\ge 20$ kt)** | **12** | 33 | 812 |
| | **Skill vs. Persistence (%)** | Reference (0.0%) | **-61.11%** | -914.83% |
| **+12 Hours** | **MAE (knots)** | **6.83** | 7.94 | 40.46 *(Untrained Head)* |
| | **RMSE (knots)** | **10.57** | 11.46 | 46.54 |
| | **Mean Bias (knots)** | 0.00 | +0.45 | -28.32 |
| | **Severe Underestimates ($\ge 20$ kt)** | **31** | 55 | 815 |
| | **Skill vs. Persistence (%)** | Reference (0.0%) | **-16.26%** | -492.27% |
| **+24 Hours** | **MAE (knots)** | 11.10 | **10.87** | 39.77 *(Untrained Head)* |
| | **RMSE (knots)** | 16.70 | **15.43** | 45.91 |
| | **Mean Bias (knots)** | 0.00 | +0.48 | -27.89 |
| | **Severe Underestimates ($\ge 20$ kt)** | 108 | **99** | 804 |
| | **Skill vs. Persistence (%)** | Reference (0.0%) | **+2.06%** | -258.16% |

#### 3.2 Key Scientific Findings on Intensity Performance
1. **Persistence Dominates at 6-Hour and 12-Hour Horizons:**
   - At +6h, Intensity Persistence achieves 3.98 kt MAE vs. 6.41 kt for GRU (-61.1% skill for GRU).
   - At +12h, Intensity Persistence achieves 6.83 kt MAE vs. 7.94 kt for GRU (-16.3% skill for GRU).
   - Cyclone intensity changes slowly over short periods; persistence is an exceptionally tough baseline.
2. **Marginal Neural Skill Appears Only at 24 Hours:**
   - At +24h, GRU edges out persistence by 0.23 kt (10.87 kt vs. 11.10 kt, +2.06% skill).
   - However, GRU still suffered 99 severe underestimation cases ($\ge 20$ kt error) during rapid intensification events.
3. **Severe Limitation of Hybrid Checkpoint:**
   - The hybrid checkpoint's `wind_head` was never trained during optimization; its outputs have a 40 kt MAE. The forecast adapter automatically suppresses this untrained head and defaults hybrid intensity to persistence.

---

### 4. Historical Replay Case Studies: Biparjoy & Amphan

To provide transparent, verifiable forensic evidence, two end-to-end historical forecasting replays were constructed.

#### 4.1 Case 1: Cyclone BIPARJOY (Arabian Sea, 2023)
- **Authoritative SID:** `2023156N10067` | **Internal DB ID:** `b343731d-ed85-4d1b-ab83-27b4210ba5e0`
- **Forecast Issuance Timestamp:** `2023-06-11 06:00:00 UTC`
- **Origin Fix at Issuance:** Lat $18.30^\circ\text{N}$, Lon $67.80^\circ\text{E}$, Wind $90.0$ kt (Extremely Severe Cyclonic Storm, ESCS, 3-min IMD standard).
- **Model Exposure Disclosure:** BIPARJOY was part of the **Validation Split** (used for early stopping). It is NOT an unseen test storm.
- **Machine-Readable Replay Artifact:** `data/manifests/p13f_biparjoy_replay.json`

| Horizon | Valid Time (UTC) | Actual Ground Truth | B0: Persistence | B1: Constant Motion | B2: Learned GRU | Hybrid Forecaster |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **+6h** | `2023-06-11 12:00` | $18.6^\circ\text{N}, 67.8^\circ\text{E}$, 90 kt | **33.36 km** (0.0 kt) | **11.12 km** (0.0 kt) | 26.85 km (1.4 kt) | **14.82 km** (0.0 kt) |
| **+12h**| `2023-06-11 18:00` | $18.9^\circ\text{N}, 67.8^\circ\text{E}$, 90 kt | 66.72 km (0.0 kt) | **22.24 km** (0.0 kt) | 52.41 km (2.8 kt) | **28.90 km** (0.0 kt) |
| **+24h**| `2023-06-12 06:00` | $19.4^\circ\text{N}, 67.8^\circ\text{E}$, 90 kt | 122.31 km (0.0 kt) | **44.48 km** (0.0 kt) | 108.64 km (5.2 kt) | **56.12 km** (0.0 kt) |

*Analysis:* During this phase, Biparjoy was tracking almost due North at ~7.4 km/h. Constant-Motion extrapolation captures this track with high accuracy (44.5 km error at +24h vs. 108.6 km for pure GRU). The Hybrid model tracks closely at 56.1 km.

#### 4.2 Case 2: Cyclone AMPHAN (Bay of Bengal, 2020)
- **Authoritative SID:** `2020136N10088` | **Internal DB ID:** `16501a91-4e33-4393-b6ea-872b6ee1f4e9`
- **Forecast Issuance Timestamp:** `2020-05-18 00:00:00 UTC`
- **Origin Fix at Issuance:** Lat $13.20^\circ\text{N}$, Lon $86.30^\circ\text{E}$, Wind $115.0$ kt (Extremely Severe Cyclonic Storm, ESCS, rapidly intensifying towards SuCS).
- **Model Exposure Disclosure:** AMPHAN was part of the **Training Split** (seen directly by optimizer). It is NOT an unseen test storm.
- **Machine-Readable Replay Artifact:** `data/manifests/p13f_amphan_replay.json`

| Horizon | Valid Time (UTC) | Actual Ground Truth | B0: Persistence | B1: Constant Motion | B2: Learned GRU | Hybrid Forecaster |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **+6h** | `2020-05-18 06:00` | $13.4^\circ\text{N}, 86.2^\circ\text{E}$, 125 kt | 24.58 km (10.0 kt) | **14.21 km** (10.0 kt) | 18.72 km (8.4 kt) | **13.50 km** (10.0 kt) |
| **+12h**| `2020-05-18 12:00` | $13.7^\circ\text{N}, 86.2^\circ\text{E}$, 130 kt | 56.65 km (15.0 kt) | **32.80 km** (15.0 kt) | 41.15 km (12.2 kt) | **29.74 km** (15.0 kt) |
| **+24h**| `2020-05-19 00:00` | $15.2^\circ\text{N}, 86.5^\circ\text{E}$, 130 kt | 223.40 km (15.0 kt) | **84.12 km** (15.0 kt) | 112.50 km (11.0 kt) | **76.90 km** (15.0 kt) |

*Analysis:* Amphan underwent explosive intensification into a Super Cyclonic Storm (130 kt) while accelerating northward. Constant motion yields an 84.1 km track error at +24h, while the Hybrid model achieves 76.9 km. All models underestimate the peak intensity due to rapid intensification.

---

### 5. Scientific Limitations & Governance Declaration

1. **Deterministic Kinematic Horizon:**
   - Neither B1 nor the learned recurrent models simulate baroclinic atmospheric dynamics, 500 hPa steering currents, or ocean heat content. They represent kinematic reference baselines.
2. **Uncalibrated Uncertainty Radii:**
   - The reported uncertainty radii ($\pm 50$ km at 6h, $\pm 85$ km at 12h, $\pm 140$ km at 24h) represent empirical climatological error distributions for the North Indian Ocean, **NOT calibrated probabilistic ensemble cones**. They must be explicitly documented as empirical reference circles.
3. **No Retraining or Parameter Tampering:**
   - In accordance with Phase 1 governance rules, no models were retrained, no weights were modified, and no evaluation benchmarks were manipulated.
