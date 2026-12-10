# Vayumarg 3.0 — P1.2C ConvLSTM Input Contract & Preprocessing Audit

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Machine Learning Pipeline Verification  
**Subject**: Input Transformation Pipeline, Z-Score Standardization, and Contract Audit  
**Status**: `INPUT_CONTRACT_VERIFIED`  

---

## 1. Executive Summary

The frozen spatiotemporal ConvLSTM checkpoint (`satellite_convlstm_best.pt`, SHA-256 `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d`) was trained under a strict two-stage image preprocessing pipeline:
1. **Visual Image Transform**: Grayscale single-channel input image in range $[0, 255]$ converted to tensor $[0.0, 1.0]$ via `torchvision.transforms.ToTensor()`.
2. **Standardization Transform**: Normalized to zero-mean, unit-variance satellite IR domain via `torchvision.transforms.Normalize(mean=[0.45], std=[0.22])`.

This audit investigated the newly saved P1.2B input tensor (`BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5`) against the model's forward signature and training contract. The investigation revealed:
- The P1.2B tensor was stored as an unstandardized pre-transform representation in range $[0.0, 0.69]$ without the trained `(x - 0.45) / 0.22` standardization.
- Furthermore, the P1.2B formula `(T - 200) / 140` had inverted the contrast polarity relative to the NASA training domain (mapping cold storm cloud tops to black and warm sea to white).
- Under the corrected, authentic meteorological mapping `np.clip((310.0 - T) / 130.0, 0.0, 1.0)` followed by standard z-score normalization, the ConvLSTM executes with complete mathematical consistency.

To strictly preserve historical reproducibility without mutating earlier milestones, the original P1.2B tensor is preserved unaltered, and a dedicated, standardized derived artifact (`BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5`, SHA-256 `9369df411900c9c6180b661f04110fc419d544fe6faa479f7dabfa5289789d21`) has been created.

---

## 2. Preprocessing Sequence & Mathematical Specifications

### 2.1 The Two Contract Paths in the Codebase

In the frozen codebase (`src/vayumarg/ml/vision/dataset.py` and `scripts/ml/train_satellite_convlstm.py`), two distinct transforms are defined:

```python
# Input Frame Transform (Applied to past T=3 sequence observations):
self.transform = T.Compose([
    T.Resize((64, 64)),
    T.ToTensor(),                                # uint8 [0, 255] -> float32 [0.0, 1.0]
    T.Normalize(mean=[0.45], std=[0.22]),       # z = (x - 0.45) / 0.22
])

# Target Next-Frame Transform (Applied to future ground-truth reconstruction target):
self.target_transform = T.Compose([
    T.Resize((64, 64)),
    T.ToTensor(),                                # Target frame in [0.0, 1.0]
])
```

The model architecture (`CycloneConvLSTM`) mirrors this duality:
- The input layer `self.cells[0]` expects standardized inputs $z \in [-2.05, +2.50]$.
- The output frame decoder terminates with `nn.Sigmoid()`, producing future reconstructed frames directly in $[0.0, 1.0]$.

### 2.2 Mathematical Mapping Parameters

| Parameter | Value | Definition / Source |
|---|---|---|
| **Raw Input Domain** | INSAT-3DR Imager TIR-1 (10.8 µm) | Physical brightness temperature in Kelvin ($T_b \in [179.86\text{ K}, 296.84\text{ K}]$) |
| **Kelvin-to-Grayscale Mapping** | $\text{clip}\left(\frac{310.0 - T_b}{310.0 - 180.0},\ 0.0,\ 1.0\right)$ | Defined in `src/vayumarg/ml/vision/inference.py` (line 259) |
| **Grayscale Convention** | Cold-Cloud-Bright | $180\text{ K} \rightarrow 1.0$ (White, convective tops); $310\text{ K} \rightarrow 0.0$ (Black, warm ocean) |
| **Spatial Resampling** | Bilinear Interpolation | $201 \times 201 \rightarrow 64 \times 64$ pixels |
| **Input Normalization** | $z = \frac{x - 0.45}{0.22}$ | Exactly once at model-loading / inference time |
| **Standardized Input Range** | Min $-1.5820$, Max $+2.5000$ | Zero-centered, dynamic range covering convective shields |
| **Target Frame Domain** | Image space $[0.0, 1.0]$ | Decoder Sigmoid activation range |
| **Batch Forward Signature** | `[1, 3, 1, 64, 64]` | Shape: `[Batch, Time, Channel, Height, Width]` |

---

## 3. Comparison: Unstandardized P1.2B vs Standardized P1.2C

| Property | Original P1.2B Input Tensor | Corrected Standardized P1.2C Input Tensor |
|---|---|---|
| **Artifact Path** | `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_INPUT.h5` | `data/processed/satellite/crops/BIPARJOY_20230612_3FRAME_CONVLSTM_STANDARDIZED.h5` |
| **SHA-256** | `58112d133f5be2e382f0f3bc18f03e0023aa007496d0f044c3e2f191be9d16f3` | `9369df411900c9c6180b661f04110fc419d544fe6faa479f7dabfa5289789d21` |
| **File Size** | 50,464 bytes | 78,782 bytes |
| **Polarity Convention** | Cold-Cloud-Dark (`(T - 200)/140`) | Cold-Cloud-Bright (`(310 - T)/130`) |
| **Mean Value** | 0.2611 | 0.6256 (standardized z-score mean) |
| **Min / Max Values** | $[0.0000, 0.6899]$ | $[-1.5820, +2.5000]$ |
| **ConvLSTM Wind Prediction** | $99.22\text{ knots}$ (distorted / out-of-distribution) | $77.69\text{ knots}$ (coherent with 85 kt ground truth) |
| **Next-Frame Range** | $[0.3773, 0.5755]$ (narrow / compressed) | $[0.1162, 0.8853]$ (full dynamic range) |

---

## 4. Verification Conclusion

The model input contract is now **fully verified and documented**. Standardizing the authentic INSAT observations via the trained `Normalize(mean=[0.45], std=[0.22])` pipeline resolves the activation shift and yields coherent, physically bounded model activations.
