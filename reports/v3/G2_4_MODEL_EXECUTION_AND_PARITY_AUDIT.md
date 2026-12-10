# VAYUMARG 3.0 — G2.4 Model Execution Parity & Negative Fallback Audit

**Audit Date:** 2026-11-15  
**Auditor Role:** Independent ML Research Auditor & Scientific Software Forensics Lead  

---

## 1. Execution Parity Across All Four Checkpoints

All 4 learned PyTorch checkpoints were loaded under safe deserialization and executed across identical inputs:

| Model ID | Checkpoint Path | SHA-256 Digest | Status | Latency | Deterministic Parity |
|:---|:---|:---|:---:|:---:|:---:|
| **`satellite_cnn_best`** | `models/vayumarg/vision/satellite_cnn_best.pt` | `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865` | LOADED | ~50 ms | **EXACT (0.0000 kt diff)** |
| **`satellite_convlstm_best`** | `models/vayumarg/vision/satellite_convlstm_best.pt` | `007aa5233373dbcc108c4b6518201d9092a0150e6751eb6ca0144090a64b680d` | LOADED | ~150 ms | **EXACT (0.0000 pixel MSE)** |
| **`track_gru_best`** | `models/vayumarg/track_gru_best.pt` | `24d4788f8ebe2b02e0e9a8d7c9b7715f6fa20a33cdae1a29c321f7e4e48b6986` | LOADED | ~3 ms | **EXACT (0.0000 km diff)** |
| **`track_hybrid_residual_best`** | `models/vayumarg/track_hybrid_residual_best.pt` | `7f23988c92e86b3c1a2ca170ffe2c53f897ef1d6484ffff2c5a83230258186a0` | LOADED | ~2 ms | **EXACT (0.0000 km diff)** |

---

## 2. Controlled Negative Fallback Testing

1. **Missing Checkpoint Gate:**  
   Instantiating `TrackInferenceEngine(checkpoint_path="non_existent.pt")` sets `is_ready() = False`. Invoking `.predict()` immediately raises `RuntimeError("Track GRU checkpoint not loaded...")`. The system never defaults to fake predictions without disclosure.
2. **API Forensic Checksum Gate (`src/vayumarg/api/routes_ml.py`):**  
   If a checkpoint file is missing on disk, the API returns:
   ```json
   {
     "status": "MODEL_UNAVAILABLE",
     "message": "Checkpoint is missing from disk.",
     "prediction": null
   }
   ```
   If a checkpoint's hash does not match the trusted constant, the API returns:
   ```json
   {
     "status": "UNVERIFIED_DATA",
     "message": "Forensic checksum verification failed. Model weights do not match trusted SHA-256.",
     "expected_sha256": "...",
     "actual_sha256": "...",
     "prediction": null
   }
   ```
3. **Live vs Cached Flagging:**  
   The API endpoints `/api/v1/ml/infer/satellite_cnn` and `/api/v1/ml/infer/track_gru` execute live PyTorch forward passes and return `inference_latency_ms`. Precomputed demonstrations (such as `/api/v1/forecast/track`) return explicitly tagged metadata identifying precomputed offline cache.
