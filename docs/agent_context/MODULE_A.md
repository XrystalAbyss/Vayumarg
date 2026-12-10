# Agent Context Pack: Module A (Satellite Nowcasting & Intensity)

**Target Role:** Satellite ML Engineer / Vision Pipeline Maintainer  
**Domain:** Present-state intensity estimation ($T_0$) & 3-hour spatiotemporal nowcasting ($T_b$)  
**Workstream Boundary:** `feat/v3-p13e-module-a-readiness` (Worktree: `../Vayumarg_p13e`)  
**Core Authority:** [../active/SCIENTIFIC_STATUS.md](../active/SCIENTIFIC_STATUS.md) | [../models/MODEL_REGISTRY.md](../models/MODEL_REGISTRY.md)  

---

## 1. Domain Scope & Verified Models

Module A contains two decoupled model pipelines:

1. **Present-State Intensity Classifier (`models/vayumarg/vision/satellite_cnn_best.pt`):**
   - Backbone: Modified ResNet-18 IR Single-Channel (129.16 MB, SHA-256: `2613a63c...`).
   - Training Source: NASA IMPACT / NOAA GOES Clean IR (11 µm) subset (2,500 samples). Not trained on synthetic TCIR pilot.
   - Outputs: Continuous native 1-minute wind (knots) and **6 experimental native 1-minute wind bins** (Bin 0 to Bin 5), **not** 7 IMD categories.
   - Transfer Reality: Zero-shot transfer to INSAT-3DR ($N=10$) has MAE $23.97\text{ kt}$, $r=0.1504$, saturates on Category 4/5 cyclones (e.g. Fani $135\text{ kt}$ predicted as $55.7\text{ kt}$). Dual-head discrepancy on Category 4/5 storms.
2. **Spatiotemporal 3-Hour Nowcaster (`models/vayumarg/vision/satellite_convlstm_best.pt`):**
   - Predicts $T_0+3\text{h}$ brightness temperature field ($64 \times 64$ grid) from 3-frame historical sequence.
   - Evaluated strictly in Suite B (Earth-fixed bounding box anchored at $T_0$). Outperformed by Advective Persistence across both $N=2$ cases.

---

## 2. Strict Scientific Prohibitions
- **Never apply 0.88 conversion factor:** Native 1-minute model predictions are `NOT_DIRECTLY_COMPARABLE` to IMD 3-minute observations.
- **Never use Suite A for operational benchmarks:** Suite A requires future eye coordinates and constitutes an acausal target oracle.
- **Never retrain checkpoints:** Weights are frozen.

---

## 3. Implementation Files & Tests
- Service: `src/vayumarg/module_a/service.py` (`ModuleAInferenceService`)
- Contracts: `src/vayumarg/module_a/contracts.py`
- Tests: `pytest tests/unit/test_module_a_inference.py -v`
