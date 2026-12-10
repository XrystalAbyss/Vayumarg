# VAYUMARG 3.0 — P1.3B AMPHAN TEMPORAL SEQUENCE ASSEMBLY

## 1. Sequence Assembly Contract

To enable mathematically rigorous, unbiased forecast verification of the frozen `satellite_convlstm` checkpoint (`007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d`), the four AMPHAN observations were processed into standardized tensor representations adhering to the original training contracts:

1. **Spatial Resampling**: $201 \times 201$ physical crops ($800\text{ km} \times 800\text{ km}$) downsampled to $64 \times 64$ via bilinear interpolation.
2. **Brightness Temperature Normalization**:
   $$\text{norm01} = \text{clip}\left(\frac{310.0 - T_b}{130.0},\ 0.0,\ 1.0\right)$$
   where cold convective cloud tops approach $1.0$ and warm background ocean approaches $0.0$.
3. **Statistical Standardization**:
   $$x_{\text{std}} = \frac{\text{norm01} - 0.45}{0.22}$$
   matching the exact training dataset distribution parameters.
4. **Input Tensor Geometry**: $[B, T, C, H, W] = [1, 3, 1, 64, 64]$ representing the temporal progression across $T_1$ (1758 UTC), $T_2$ (2058 UTC), and $T_3$ (2358 UTC).
5. **Target Observation Geometry**: $[B, T, C, H, W] = [1, 1, 64, 64]$ representing the authentic ground-truth observation at $T_4$ (0258 UTC).

---

## 2. Assembled Tensors & Cryptographic Digest

| Artifact Role | Array Shape | Dtype | Value Range ($\min, \max, \mu$) | File Path | SHA-256 Digest |
|---|---|---|---|---|---|
| **ConvLSTM Input Sequence** | $[1, 3, 1, 64, 64]$ | float32 | $\min=-1.2611,\ \max=2.5000,\ \mu=1.6160$ | `data/derived/amphan_convlstm_t3_input.npy` | `d035a15b7f1c6bfc66be20d0aa2c1d4d3d62d391c05f059d9378bc5594b3274d` |
| **Oracle Target ($T_4$)** | $[1, 1, 64, 64]$ | float32 | $\min=0.2039,\ \max=1.0000,\ \mu=0.7563$ | `data/derived/amphan_observed_target_t3_gt.npy` | `3f6213008f223916c853bb021174a2db3a74905c6469d24836a3efd832eb07e5` |
| **Earth-Fixed Target ($T_4$)** | $[1, 1, 64, 64]$ | float32 | $\min=0.2039,\ \max=1.0000,\ \mu=0.7580$ | `data/derived/amphan_observed_target_t3_earth_fixed_gt.npy` | `b5ab32edea1e7341194ff09b44400f303fd0b8e707c23f8c00461ed69c37c5a9` |
| **Standardized HDF5 Container** | Compound groups | float32 | Parity with BIPARJOY container | `data/processed/satellite/crops/AMPHAN_20200519_3FRAME_CONVLSTM_STANDARDIZED.h5` | `598b53230384b84cd07f379deff29eb599bb135a2722152163e1c6c6968ddedd` |

---

## 3. Dual Evaluation Framework Readiness

The generation of both Oracle-Centered and Earth-Fixed targets at $T_4$ provides full readiness for dual-framework verification in Milestone P1.3C:
- **Oracle-Centered Structural Verification**: Evaluates internal convection and eyewall evolution independent of center displacement.
- **Earth-Fixed / Position-Aware Verification**: Evaluates spatial cloud pattern advection and stationary coordinate skill against persistence baselines.
