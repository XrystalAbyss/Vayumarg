# Vayumarg 3.0 — P1.2C Pre-Registered Single-Sample Forecast Verification Protocol

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Verification Protocol & Scientific Methodology  
**Subject**: Formal Verification Architecture for Target Observation Evaluation (Milestone P1.2D)  
**Status**: `EVALUATION_PROTOCOL_PRE_REGISTERED`  

---

## 1. Scope & Scientific Honesty Declaration

A single four-frame temporal sequence provides **one** empirical cyclone forecast verification sample ($N=1$).

It must be explicitly stated in all subsequent academic and engineering publications that:
1. One successful or unsuccessful prediction **does not** prove generalizable model skill or statistical significance.
2. Thousands of correlated spatial pixels within a single image patch **must not** be conflated with thousands of independent cyclone forecast cases.
3. Published test-set metrics derived from the NASA training dataset (e.g. MAE $8.6\text{ kt}$, RMSE $11.2\text{ kt}$) must **never** be cited as empirical performance on authentic INSAT observations.
4. The purpose of this single-case verification is to establish the **methodological pipeline and evaluation protocol** under reproducible scientific controls.

---

## 2. Quantitative Verification Metrics

When candidate observation `3RIMG_13JUN2023_0258_L1B_STD_V01R00.h5` is processed into ground-truth target crop $Y_{\text{obs}} \in [0.0, 1.0]^{64 \times 64}$, the following pre-registered metrics will be evaluated:

### 2.1 Image Space Metrics (Spatial Pattern Verification)

Let $M \in \{0, 1\}^{64 \times 64}$ denote the intersection of valid pixel masks ($M = M_{\text{pred}} \cap M_{\text{obs}}$), and $N_M = \sum M_{ij}$.

1. **Mean Squared Error (MSE)**:
   $$\text{MSE}(Y, \hat{Y}) = \frac{1}{N_M} \sum_{i,j} M_{ij} (Y_{ij} - \hat{Y}_{ij})^2$$
2. **Mean Absolute Error (MAE)**:
   $$\text{MAE}(Y, \hat{Y}) = \frac{1}{N_M} \sum_{i,j} M_{ij} |Y_{ij} - \hat{Y}_{ij}|$$
3. **Root Mean Squared Error (RMSE)**:
   $$\text{RMSE}(Y, \hat{Y}) = \sqrt{\text{MSE}(Y, \hat{Y})}$$
4. **Structural Similarity Index Measure (SSIM)**:
   Computed with standard window size $7 \times 7$ and dynamic range $L = 1.0$.
5. **Skill Score Relative to Frame Persistence ($\text{SS}_{\text{pers}}$)**:
   $$\text{SS}_{\text{pers}} = 1 - \frac{\text{MSE}(Y_{\text{obs}}, \hat{Y}_{\text{model}})}{\text{MSE}(Y_{\text{obs}}, Y_{\text{pers}})}$$
   - $\text{SS} > 0$: Model outperforms static persistence.
   - $\text{SS} \le 0$: Model fails to beat persistence.

### 2.2 Intensity Verification Metrics (Scalar Wind Speed)

- **Forecast Issue Time**: `2023-06-13 00:00:00Z`
- **Forecast Verification Time**: `2023-06-13 03:00:00Z` ($\Delta t = 3\text{ hours}$)
- **Target Agency & Convention**: IMD 3-minute sustained wind speed ($w_{\text{obs}} = 85.0\text{ knots}$)
- **Absolute Intensity Error**:
   $$e_{\text{model}} = |\hat{w}_{\text{model}} - w_{\text{obs}}| = |77.69 - 85.0| = 7.31\text{ knots}$$
   $$e_{\text{pers}} = |\hat{w}_{\text{pers}} - w_{\text{obs}}| = |85.00 - 85.0| = 0.00\text{ knots}$$
   $$e_{\text{trend}} = |\hat{w}_{\text{trend}} - w_{\text{obs}}| = |85.00 - 85.0| = 0.00\text{ knots}$$

---

## 3. Protocol Execution Steps for P1.2D

```mermaid
flowchart TD
    A["Acquire Authorized Fourth Granule (MOSDAC gId 11790060)"] --> B["Verify LUT Decompression & SHA-256"]
    B --> C["Extract 201x201 Crop at IMD 03:00 UTC Fix (20.9°N, 66.9°E)"]
    C --> D["Convert to Normalized Grayscale [0, 1] & Resize to 64x64"]
    D --> E["Calculate Pre-Registered Metrics (MSE, MAE, SSIM, Skill Score)"]
    E --> F["Compare ConvLSTM vs Frame Persistence & Advection Baseline"]
    F --> G["Publish Immutable P1.2D Verification Ledger"]
```
