# VAYUMARG 3.0 — G2.4 Complete Model & Checkpoint Inventory

**Audit Date:** November 2026  
**Auditor Role:** Independent ML Research Auditor, PyTorch Checkpoint Forensics Specialist  
**Verification Method:** Cryptographic SHA-256 verification, safe deserialization inspection, parameter and tensor shape audits.  

---

## 1. Executive Summary Table

| Model Identifier | Architecture | Purpose | Checkpoint Path | File Size (Bytes) | SHA-256 Digest | Parameter Count | Training Source |
|:---|:---|:---|:---|:---:|:---:|:---:|:---|
| **`satellite_cnn_best`** | ResNet18-IR-SingleChannel | Satellite single-frame IR intensity estimation & classification | `models/vayumarg/vision/satellite_cnn_best.pt` | 135,432,053 | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | 11,283,420 | NASA Tropical Cyclone Wind Benchmark (NOAA GOES-16/17 clean IR 11 µm) |
| **`satellite_convlstm_best`** | CycloneConvLSTM-32-64 | 3-frame spatiotemporal cloud-top nowcast & intensity | `models/vayumarg/vision/satellite_convlstm_best.pt` | 4,353,804 | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | 360,900 | NASA Tropical Cyclone Sequence Benchmark (GOES IR sequences) |
| **`track_gru_best`** | VayumargTrackGRU | Multi-horizon track & wind prediction (+6h, +12h, +24h) | `models/vayumarg/track_gru_best.pt` | 1,729,622 | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | 141,802 | NOAA IBTrACS v04r01 North Indian Ocean (1980–2024) |
| **`track_hybrid_residual_best`** | VayumargHybridTrackModel | Physics-guided trajectory (Geodesic baseline + Bounded residual) | `models/vayumarg/track_hybrid_residual_best.pt` | 210,882 | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | 50,288 | NOAA IBTrACS v04r01 North Indian Ocean (Kinematic residuals) |

---

## 2. Checkpoint Technical Profiles

### 2.1 Satellite CNN (`satellite_cnn_best.pt`)
- **Model Name:** Vayumarg-CNN-ResNet18-IR
- **Purpose:** Predicts 1-minute sustained wind in knots (continuous head) and 6-class intensity grade (classification head) from single-channel thermal infrared satellite crops.
- **Physical Specifications:**
  - File Size: `135,432,053` bytes ($129.16\text{ MiB}$)
  - SHA-256: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`
  - Total Parameters: `11,283,420` (in `model_state_dict`)
  - Checkpoint Timestamp: `2026-11-02 21:33:47Z`
- **Tensors & Preprocessing:**
  - Input Shape: `[Batch, 1, 128, 128]` (single channel)
  - Preprocessing Contract: Brightness temperature in Kelvin $[180\text{ K}, 310\text{ K}]$, linearly inverted to $[0, 255]$ grayscale, resized to $128 \times 128$, normalized with $\mu = 0.45, \sigma = 0.22$.
  - Output Shape: Regression `[Batch, 1]` (scalar knots), Classification `[Batch, 6]` (logits across 6 native intensity bins).
- **Training Lineage:**
  - Script: `scripts/ml/train_satellite_cnn.py`
  - Dataset: NASA Tropical Cyclone Wind Estimation Benchmark Subset (DrivenData / NASA IMPACT).
  - Sensors: NOAA GOES-16/17 ABI Band 13 ($10.3\ \mu\text{m}$) and Himawari-8 Band 13 ($10.4\ \mu\text{m}$).
  - Split: 15 train storms (1,619 samples), 5 val storms (467 samples), 5 test storms (414 samples).
  - Epochs: 15 epochs with AdamW, Cosine Annealing, initial LR $0.001$, weight decay $10^{-4}$.
  - Loss: Multi-task Smooth L1 (Huber, $\beta=1.0$) + $0.2 \times$ Cross-Entropy Loss.
  - Final Recorded Metrics: Test MAE = $10.00\text{ kt}$, RMSE = $14.26\text{ kt}$, Pearson $r = 0.8642$.
  - Inference Entrypoint: `vayumarg.ml.vision.inference.SatelliteInferenceEngine.predict_single_image`

### 2.2 Satellite ConvLSTM (`satellite_convlstm_best.pt`)
- **Model Name:** Vayumarg-ConvLSTM-Spatiotemporal
- **Purpose:** Spatiotemporal nowcasting of cyclone convective cloud canopy (+3h ahead) and future wind intensity from 3 consecutive infrared frames.
- **Physical Specifications:**
  - File Size: `4,353,804` bytes ($4.15\text{ MiB}$)
  - SHA-256: `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d`
  - Total Parameters: `360,900`
  - Checkpoint Timestamp: `2026-11-02 21:37:21Z`
- **Tensors & Preprocessing:**
  - Input Shape: `[Batch, 3, 1, 64, 64]` ($T = 3$ frames)
  - Preprocessing Contract: Sequential infrared frames resized to $64 \times 64$, normalized with $\mu = 0.45, \sigma = 0.22$.
  - Output Shape: Future intensity `[Batch, 1]` (knots), Next frame `[Batch, 1, 64, 64]` (normalized pixel intensities).
- **Training Lineage:**
  - Script: `scripts/ml/train_satellite_convlstm.py`
  - Dataset: NASA Tropical Cyclone Wind Sequence Benchmark (2,425 chronological sequences across 25 storm IDs).
  - Epochs: 12 epochs with AdamW, LR $0.0005$.
  - Final Recorded Metrics: Test Intensity MAE = $17.20\text{ kt}$ (RMSE $23.72\text{ kt}$, Pearson $r = 0.5571$), Next-frame pixel MSE = $0.01084$.
  - Inference Entrypoint: `vayumarg.ml.vision.inference.SatelliteInferenceEngine.predict_sequence`

### 2.3 Track GRU (`track_gru_best.pt`)
- **Model Name:** VayumargTrackGRU
- **Purpose:** Multi-horizon trajectory displacement vector prediction ($+6\text{h}, +12\text{h}, +24\text{h}$) and wind speed forecast from 8 historical 3-hourly fixes.
- **Physical Specifications:**
  - File Size: `1,729,622` bytes ($1.65\text{ MiB}$)
  - SHA-256: `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986`
  - Total Parameters: `141,802`
- **Tensors & Preprocessing:**
  - Input Shape: `[Batch, 8, 10]` (8 steps, 10 features: lat, lon, dx, dy, speed, bearing sin/cos, wind, delta-wind, step index).
  - Output Shape: Displacements `[Batch, 3, 2]` ($dx, dy$ in km for $+6\text{h}, +12\text{h}, +24\text{h}$), Wind `[Batch, 3]` (knots).
- **Training Lineage:**
  - Script: `scripts/ml/train_track_gru.py`
  - Dataset: NOAA IBTrACS v04r01 North Indian Ocean (1980–2024).
  - Split: 331 train storms (8,201 windows), 70 val storms (1,750 windows), 72 test storms (1,216 windows from 51 active storms).
  - Epochs: 25 epochs (best epoch 24, val loss 60.4997) with AdamW and Cosine Annealing.
  - Final Recorded Metrics: Test Mean Track Errors = $+6\text{h}: 42.2\text{ km}$, $+12\text{h}: 89.8\text{ km}$, $+24\text{h}: 239.3\text{ km}$.
  - Inference Entrypoint: `vayumarg.ml.track.inference.TrackInferenceEngine.predict`

### 2.4 Physics-Guided Hybrid Residual (`track_hybrid_residual_best.pt`)
- **Model Name:** VayumargHybridTrackModel
- **Purpose:** Physics-guided trajectory prediction combining great-circle geodesic kinematics with learned, bounded neural residual corrections ($\tanh(x) \cdot \Delta_{\max}$).
- **Physical Specifications:**
  - File Size: `210,882` bytes ($205.94\text{ KiB}$)
  - SHA-256: `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0`
  - Total Parameters: `50,288`
- **Tensors & Preprocessing:**
  - Input Shape: Features `[Batch, 8, 10]`, Geodesic Baseline `[Batch, 3, 2]` ($dx, dy$ in km).
  - Output Shape: Final displacement `[Batch, 3, 2]`, Residuals `[Batch, 3, 2]`, Future wind `[Batch, 3]`.
- **Training Lineage:**
  - Script: `scripts/ml/train_hybrid_track_gru.py`
  - Dataset: NOAA IBTrACS v04r01 North Indian Ocean.
  - Epochs: 15 epochs (best epoch 13, val mean error 74.64 km).
  - Loss: Smooth L1 ($\beta = 5.0$) on displacement residual vectors.
  - Neural Wind Head: Untrained (omitted from loss; in production, wind defaults to GRU/persistence).
  - Final Recorded Metrics: Test Mean Track Errors = $+6\text{h}: 41.3\text{ km}$, $+12\text{h}: 80.6\text{ km}$, $+24\text{h}: 158.1\text{ km}$ ($+59.3\%$ skill over B0, $+12.4\%$ skill over B1 geodesic).
  - Inference Entrypoint: `vayumarg.ml.track.inference.TrackInferenceEngine.predict`
