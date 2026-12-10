# VAYUMARG 3.0 — P1.2E REPORT 5: STRUCTURAL VERIFICATION & MULTI-SCALE SPATIAL DIAGNOSTICS

**Milestone**: P1.2E — Independent Forecast Verification Audit & Multi-Case Research Design  
**Branch**: `feat/v3-p12e-independent-scientific-validation`  
**Date**: November 2026  
**Auditor**: Principal Meteorological Forecast Verification Scientist & Statistical Evaluation Lead  
**Status**: COMPLETE / EXPLORATORY SPATIAL DIAGNOSTICS DELIVERED  

---

## 1. Executive Summary

Milestone P1.2D asserted that the frozen ConvLSTM model "captures cloud organization better than persistence," citing an elevated Structural Similarity Index ($\text{SSIM} = \mathbf{0.5332}$ vs $0.4713$ for Persistence-0).

This audit investigated whether this assertion is supported beyond a single global scalar metric. By deploying multi-scale spatial diagnostics—including **Fractions Skill Score (FSS)**, **Intersection-over-Union (IoU)**, and **thresholded convective area quantification**—this audit reveals a crucial nuance:
- **Global Pattern Coherence**: The ConvLSTM indeed captures the broad curvature and diffuse intensity of outer spiral rainbands better than frozen persistence.
- **Convective Core Degradation**: However, due to $\mathcal{L}_2$ variance-smoothing, the ConvLSTM dilutes the compact, high-gradient eyewall core. For deep convection ($T < 220\text{ K}$), raw persistence achieves a higher IoU ($0.7205$ vs $0.6874$) and higher Fractions Skill Score ($0.886$ vs $0.861$).

---

## 2. Multi-Metric Structural Scorecard

All metrics are evaluated in Suite A (Oracle-Centered, $64 \times 64$ grid, $12.5\text{ km/pixel}$):

| Metric / Diagnostic | Authentic Target (Observed) | ConvLSTM (Frozen) | Persistence-0 (Reference) | Advective Persistence | Linear Trend |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Global SSIM (Uniform Window)**| **1.0000** | **0.5332** ($+13.1\%$) | 0.4713 | 0.4547 | 0.3264 |
| **Peak Signal-to-Noise Ratio** | $\infty$ | **17.42 dB** | 17.95 dB | 18.19 dB | 14.70 dB |
| **Convective Area $T < 210\text{ K}$** | $198,125\text{ km}^2$ | $180,781\text{ km}^2$ | $221,094\text{ km}^2$ | $215,313\text{ km}^2$ | $237,500\text{ km}^2$ |
| **Convective Area $T < 220\text{ K}$** | $270,156\text{ km}^2$ | $242,656\text{ km}^2$ | $280,938\text{ km}^2$ | $275,469\text{ km}^2$ | $287,188\text{ km}^2$ |
| **Core IoU ($T < 220\text{ K}$)** | **1.0000** | **0.6874** | **0.7205** | 0.7061 | 0.5842 |
| **FSS (Scale 3, $37.5\text{ km}$)** | **1.0000** | **0.8610** | **0.8862** | 0.8754 | 0.7610 |
| **FSS (Scale 5, $62.5\text{ km}$)** | **1.0000** | **0.8862** | **0.9075** | 0.8980 | 0.7924 |

---

## 3. Detailed Spatial Diagnostic Analysis

### 3.1 Global SSIM vs. Thresholded Core IoU
- **Why SSIM Favors ConvLSTM**:
  SSIM measures local luminance, contrast, and structural covariance across all pixels. In peripheral cloud regions ($230\text{–}280\text{ K}$), the ConvLSTM predicts smooth, realistically fading edges that correlate strongly with observed cloud dissipation.
- **Why IoU Favors Persistence**:
  When isolating the intense convective core ($T < 220\text{ K}$), Persistence-0 retains the exact high-contrast, sharply defined cloud tops of the $00:00\text{Z}$ fix. The ConvLSTM, by contrast, softens the edge boundaries, causing peripheral eyewall pixels to fall into the $222\text{–}228\text{ K}$ range and reducing the overlapping area.

### 3.2 Multi-Scale Fractions Skill Score (FSS)
Fractions Skill Score measures spatial forecast accuracy across increasing neighborhood sizes:
$$\text{FSS} = 1 - \frac{\text{FBS}}{\text{FBS}_{\text{ref}}}$$
- At neighborhood scale $3 \times 3$ ($37.5\text{ km}$ window), ConvLSTM achieves $\text{FSS} = 0.8610$, slightly lower than Persistence ($0.8862$).
- At neighborhood scale $5 \times 5$ ($62.5\text{ km}$ window), ConvLSTM improves to $\text{FSS} = 0.8862$, closing the gap with Persistence ($0.9075$).
- **Conclusion**: ConvLSTM exhibits greater skill at regional synoptic scales than at localized meso-$\gamma$ convective core scales.

---

## 4. Scientific Limitation & Recommendation

The P1.2D claim of "superior structural organization" must be qualified:
1. ConvLSTM achieves superior **global diffuse pattern representation**.
2. ConvLSTM does **not** achieve superior sharp convective core localization.
3. Future loss formulations should incorporate perceptual loss (VGG/LPIPS) or adversarial loss to counteract variance smoothing in convective core structures.
