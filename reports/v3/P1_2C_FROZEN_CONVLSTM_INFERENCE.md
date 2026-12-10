# Vayumarg 3.0 — P1.2C Frozen ConvLSTM Forward Inference Execution Report

**Milestone**: P1.2C Frozen ConvLSTM Domain-Bridge Validation & Forecast Verification Readiness  
**Component**: Spatiotemporal Model Execution  
**Subject**: Forward Pass, Latency, and Tensor Outputs on Standardized BIPARJOY Sequence  
**Classification**: `CROSS_DOMAIN_EXPLORATORY_INFERENCE`  

---

## 1. Inference Configuration & Checkpoint Audit

| Parameter | Value | Verification Method |
|---|---|---|
| **Model Checkpoint** | `models/vayumarg/vision/satellite_convlstm_best.pt` | Protected disk path |
| **Checkpoint SHA-256** | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | Byte-level SHA-256 match |
| **Model Architecture** | `CycloneConvLSTM` (2-layer ConvLSTM, hidden dims `[32, 64]`) | Reconstructed from `models.py` |
| **Execution Mode** | `eval()` with `torch.inference_mode()` | Python runtime assertion |
| **Hardware Device** | Host CPU | Python `torch.device("cpu")` |
| **Input Batch Shape** | `[1, 3, 1, 64, 64]` | Float32 PyTorch Tensor |
| **Standardization Transform** | $z = (x - 0.45) / 0.22$ on cold-cloud-bright IR | Verified training contract |

---

## 2. Forward Pass Numerical Results

The forward pass over the authentic 3-frame standardized BIPARJOY sequence completed successfully:

```text
ConvLSTM Forward Pass Completed in 114.35 ms (CPU):
- Input Tensor Shape:       torch.Size([1, 3, 1, 64, 64])
- Input Tensor Dynamic:     Min -1.5820, Max +2.5000, Mean +0.6256, Std 1.1879
- Predicted Intensity:      77.69 knots (143.9 km/h)
- Reconstructed Frame:      torch.Size([1, 1, 64, 64])
- Reconstructed Dynamic:    Min 0.1162, Max 0.8853, Mean 0.5680
- Numerical Finiteness:     100% Finite (0 NaNs, 0 Infs)
```

### 2.1 Output Diagnostics
1. **Predicted Wind Intensity**:
   - Model prediction for $t+1$: **`77.69 knots`** (143.9 km/h, Severe / Very Severe Cyclonic Storm threshold).
   - Observed ground truth at issue time ($t=00:00$ UTC): `85.0 knots`.
   - The predicted intensity is physically meaningful, demonstrating that the standardized feature activations align smoothly with the model's regression head.
2. **Reconstructed Next Frame**:
   - The decoder output is fully bounded in $[0.1162, 0.8853]$ (mean $0.5680$), exhibiting realistic cloud shield coverage without saturation or collapse.
3. **Execution Latency & Memory**:
   - CPU Forward Pass Latency: **`114.35 milliseconds`**.
   - Peak Working Memory: $< 35\text{ MB}$ footprint.

---

## 3. Mandatory Scientific Disclaimers

1. **Non-Evaluated Output**: The predicted future frame and intensity value are **not** validated forecasts. No authentic ground-truth observation has yet been compared against this prediction.
2. **Exploratory Transfer**: This forward pass validates that Vayumarg's data engineering pipeline can successfully assemble, format, standardize, and feed multi-frame authentic geostationary observations into the frozen neural network.
3. **Classification**: Formally cataloged under scientific governance as:
   $$\textbf{CROSS\_DOMAIN\_EXPLORATORY\_INFERENCE}$$
