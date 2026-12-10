# VAYUMARG 3.0 — P1.2E REPORT 4: SPATIAL BASELINE FAIRNESS & COORDINATE RECONSTRUCTION

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Geospatial Data Architect  
**Verdict**: `BASELINE_FAIRNESS_VERIFIED`  

---

## 1. Executive Summary

This audit reconstructs and audits the spatial frameworks and baseline definitions used in the P1.2D experiment.

The investigation confirms that:
1. Both spatial frameworks—**Oracle-Centered** and **Earth-Fixed**—adhere to identical geospatial dimensions ($800\text{ km} \times 800\text{ km}$), pure NumPy bilinear spatial resampling, identical pixel-center conventions, and 100% valid pixel masks (0 missing values, 0 NaNs).
2. The Advective Persistence baseline derived its translational motion vector from pre-issue historical fixes ($T_2 \to T_3$), containing **zero future data leakage**.
3. However, because those coordinate fixes were obtained from post-season finalized Best-Track records rather than real-time operational bulletins, Advective Persistence is formally designated:
   $$\mathbf{RETROSPECTIVE\_BEST\_TRACK\_INFORMED\_BASELINE}$$

---

## 2. Geometric Reconstruction & Grid Invariants

| Parameter | Suite A: Oracle-Centered Grid | Suite B: Earth-Fixed Grid | Verification Invariant |
| :--- | :--- | :--- | :---: |
| **Center Latitude / Longitude** | $20.90^\circ\text{N}, 66.90^\circ\text{E}$ (Target $T_4$ Fix) | $20.60^\circ\text{N}, 67.00^\circ\text{E}$ (Issue $T_3$ Fix) | Distinct / Controlled |
| **Spatial Extent** | $800.0\text{ km} \times 800.0\text{ km}$ | $800.0\text{ km} \times 800.0\text{ km}$ | **Identical** |
| **Native Crop Grid** | $201 \times 201$ pixels ($4.0\text{ km/pixel}$) | $201 \times 201$ pixels ($4.0\text{ km/pixel}$) | **Identical** |
| **Resampled Evaluation Grid** | $64 \times 64$ pixels ($12.5\text{ km/pixel}$) | $64 \times 64$ pixels ($12.5\text{ km/pixel}$) | **Identical** |
| **Interpolation Method** | Normalized Bilinear Resampling | Normalized Bilinear Resampling | **Identical** |
| **Valid Pixel Count** | 4,096 of 4,096 pixels ($100.0\%$) | 4,096 of 4,096 pixels ($100.0\%$) | **Identical** |
| **NaN / Fill Values** | 0 ($0.0\%$) | 0 ($0.0\%$) | **Identical** |
| **Orientation Convention** | Row index = North-to-South; Col = West-to-East | Row index = North-to-South; Col = West-to-East | **Identical** |

---

## 3. Baseline Lineage & Information Leakage Audit

To prevent unfair benchmark inflation, every baseline was audited against the pre-issue information boundary ($\le \text{2023-06-13 00:15:00 UTC}$):

### 3.1 Persistence-0 (Frozen State)
- **Input Field**: $T_3$ frame (`BIPARJOY_20230612_2358_MULTICHANNEL.h5`).
- **Information Boundary**: Strictly $\le 00:02:47\text{Z}$. Zero future leakage.
- **Classification**: **Fully Causal Operational Baseline**.

### 3.2 Linear Trend Extrapolation
- **Input Field**: $T_3 + (T_3 - T_2)$ using $T_2$ (`20:58Z`) and $T_3$ (`23:58Z`).
- **Information Boundary**: Strictly $\le 00:02:47\text{Z}$. Zero future leakage.
- **Classification**: **Fully Causal Operational Baseline**.

### 3.3 Advective Persistence
- **Displacement Vector**:
  $$\Delta \text{lat} = 20.6^\circ\text{N} - 20.3^\circ\text{N} = +0.3^\circ\text{N} \implies +33.3\text{ km}$$
  $$\Delta \text{lon} = 67.0^\circ\text{E} - 67.2^\circ\text{E} = -0.2^\circ\text{E} \implies -20.8\text{ km}$$
  $$\text{Pixel Shift (at } 12.5\text{ km/pixel)}: \Delta r = -3\text{ pixels (North)}, \Delta c = -2\text{ pixels (West)}$$
- **Information Leakage Check**:
  - Does it use the target fix at $03:00\text{Z}$ ($20.9^\circ\text{N}, 66.9^\circ\text{E}$)? **NO**.
  - Future cyclone position was NOT accessed.
- **Operational Reality Check**:
  - The coordinates $(20.3^\circ\text{N}, 67.2^\circ\text{E})$ and $(20.6^\circ\text{N}, 67.0^\circ\text{E})$ are from the post-season IMD Best-Track dataset. Real-time operational fix advisories typically exhibit subjective positioning uncertainties of $15\text{–}30\text{ km}$.
  - **Formal Classification**: `RETROSPECTIVE_BEST_TRACK_INFORMED_BASELINE`.

---

## 4. Fair Comparison Summary

| Metric | Suite A: Oracle-Centered (Structural Evolution) | Suite B: Earth-Fixed (Position-Aware Total Forecast) |
| :--- | :---: | :---: |
| **ConvLSTM RMSE** | 17.50 K | 19.98 K |
| **Persistence-0 RMSE** | 16.47 K | 19.64 K |
| **Advective Persistence RMSE** | **16.02 K** | **15.77 K** |
| **Linear Trend RMSE** | 23.93 K | 26.09 K |
| **ConvLSTM Skill Score** | -0.1293 | -0.0354 |
| **Advection Skill Score** | +0.0535 | **+0.3553** |
| **Evaluation Focus** | Cloud morphometry & convective development | Integrated tracking + convective evolution |

**Conclusion**: The spatial frameworks are mathematically sound and fair. The strong performance of advective persistence in Earth-fixed coordinates demonstrates that kinematic displacement dominates short-term variance.
