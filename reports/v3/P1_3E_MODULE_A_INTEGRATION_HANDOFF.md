# VAYUMARG 3.0 — P1.3E MODULE A INTEGRATION HANDOFF
## Satellite Classification & Current Intensity Estimation Interface

**Date:** 2026-11-15  
**Milestone:** VAYUMARG 3.0 — P1.3E Phase 5 Integration Handoff  
**Author:** Lead Satellite ML Engineer & Tropical Cyclone Verification Lead  
**Branch:** `feat/v3-p13e-module-a-readiness`  
**Base Commit:** `08c1ea8`  
**Target Consumer:** Integration Agent (Owning shared REST/FastAPI endpoints)  

---

## 1. Executive Summary & Integration Contract

Module A delivers a self-contained, typed, and deterministically tested inference engine for present-state cyclone intensity estimation and classification from satellite imagery.

### Quick Reference
- **Package Location**: `src/vayumarg/module_a/`
- **Main Callable**: `vayumarg.module_a.predict_current_intensity(request)`
- **Service Class**: `vayumarg.module_a.ModuleAInferenceService`
- **Request Contract**: `vayumarg.module_a.ModuleAInferenceRequest`
- **Response Contract**: `vayumarg.module_a.ModuleAInferenceResponse`
- **Supported Model Checkpoint**: `models/vayumarg/vision/satellite_cnn_best.pt`
- **Expected SHA-256 Checksum**: `2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865`
- **Unit Test Suite**: `tests/unit/test_module_a_inference.py` (10 tests, 100% passing)

---

## 2. Python API Specification

### 2.1 Imports
```python
from vayumarg.module_a import (
    predict_current_intensity,
    ModuleAInferenceService,
    ModuleAInferenceRequest,
    ModuleAInferenceResponse,
    ModuleAInferenceStatus,
    InputQualityAssessment,
)
```

### 2.2 Functional Invocation (Recommended for REST Handlers)
```python
# Pass either a validated ModuleAInferenceRequest or a raw Python dictionary
response: ModuleAInferenceResponse = predict_current_intensity({
    "storm_id": "BIPARJOY",
    "observation_timestamp_utc": "2023-06-12T23:58:00Z",
    "asset_reference": "data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5",
    "channel": "TIR-1",
    "satellite_name": "INSAT-3DR",
})

if response.status == ModuleAInferenceStatus.SUCCESS:
    print(f"Predicted Native Wind: {response.native_wind_speed_knots} kt")
    print(f"Predicted Category: {response.native_category_name}")
    print(f"IMD Equivalent Range: {response.imd_wind_equivalent_range_knots} kt")
elif response.status == ModuleAInferenceStatus.QUALITY_DEGRADED:
    print(f"Degraded Input ({response.input_quality.quality_notes}): {response.native_wind_speed_knots} kt")
else:
    print(f"Inference Failed ({response.status}): {response.error_message}")
```

### 2.3 Object-Oriented Invocation (Reusable Service Instance)
```python
# Instantiate once at application startup (FastAPI lifespan)
service = ModuleAInferenceService(
    checkpoint_path="models/vayumarg/vision/satellite_cnn_best.pt",
    device="cuda",  # or "cpu", or None for auto-detection
    verify_checksum=True,
)

# Call repeatedly
req = ModuleAInferenceRequest(...)
response = service.run_inference(req)
```

---

## 3. Schema & Data Contracts

### 3.1 Request Schema (`ModuleAInferenceRequest`)

| Field | Type | Required | Default | Description |
|---|---|---|---|---|
| `storm_id` | `str` | **Yes** | — | Storm identifier or name (e.g. `'BIPARJOY'`, `'AMPHAN'`). |
| `observation_timestamp_utc` | `datetime \| str` | **Yes** | — | ISO-8601 UTC observation timestamp. |
| `asset_reference` | `str` | **Yes** | — | Path to `.h5` multichannel crop, directory of crops, or image file. |
| `channel` | `str` | No | `"TIR-1"` | Spectral channel (e.g., `'TIR-1'`, `'TIR1'`, `'IR'`). |
| `model_version` | `str` | No | `"v3.0.0-resnet18-ir"` | Checkpoint version string. |
| `preprocessing_version` | `str` | No | `"v1.0.0-kelvin-norm-128"` | Normalization and resizing pipeline version. |
| `satellite_name` | `str \| None` | No | `None` | Satellite platform (e.g. `'INSAT-3DR'`, `'INSAT-3DS'`). |
| `center_coordinates` | `tuple[float, float] \| None` | No | `None` | `(latitude, longitude)` center if known. |

### 3.2 Response Schema (`ModuleAInferenceResponse`)

| Field | Type | Description |
|---|---|---|
| `status` | `ModuleAInferenceStatus` | Execution status: `SUCCESS`, `QUALITY_DEGRADED`, `INPUT_INCOMPATIBLE`, `MODEL_UNAVAILABLE`, `INFERENCE_FAILED`. |
| `storm_id` | `str` | Target cyclone name / identifier. |
| `observation_timestamp_utc` | `str` | Formatted UTC observation timestamp. |
| `model_checkpoint_id` | `str` | Canonical model ID (`"satellite_cnn_best"`). |
| `model_checkpoint_sha256` | `str \| None` | Verified SHA-256 cryptographic hash of loaded weights. |
| `model_architecture` | `str` | Architecture descriptor (`"CycloneCNNRegressor (ResNet-18 IR Single-Channel)"`). |
| `source_asset_path` | `str` | Resolved physical path to the satellite file evaluated. |
| `source_domain` | `str` | Source domain string (e.g., `"ISRO_MOSDAC_BIPARJOY_TIR-1"`). |
| `channel_used` | `str` | Specific spectral channel evaluated. |
| `native_wind_speed_knots` | `float \| None` | Continuous predicted maximum sustained wind speed (knots). |
| `native_wind_speed_kmh` | `float \| None` | Continuous predicted wind speed converted to km/h ($1.852 \times \text{kt}$). |
| `native_averaging_period` | `str` | Explicit averaging period: `"1-minute maximum sustained surface wind at 10m elevation (NOAA/JTWC standard)"`. |
| `native_category_index` | `int \| None` | Discrete predicted category index ($0$ to $5$). |
| `native_category_name` | `str \| None` | Discrete predicted category label. |
| `category_probabilities` | `dict[str, float] \| None` | Softmax probabilities across all 6 classes. |
| `imd_category_operational` | `str \| None` | Mapped IMD operational category based on Harper et al. (2010) bounds. |
| `imd_wind_equivalent_range_knots` | `tuple[float, float] \| None` | Marine boundary layer turbulence equivalent range ($[0.93, 0.95] \times V_{\text{native}}$). |
| `imd_mapping_qualification` | `str` | Notice: `"HARPER_2010_MARINE_SPECTRUM_BOUNDED"`. |
| `dual_head_agreement` | `bool \| None` | `True` if continuous wind category matches classifier argmax; `False` if discrepancy exists. |
| `dual_head_discrepancy_note` | `str \| None` | Plain-English explanation when continuous and classification heads diverge. |
| `input_quality` | `InputQualityAssessment` | Nested quality report (`min_kelvin`, `max_kelvin`, `is_clamped_lut_floor`, `is_overland_dissipated`, `missing_pixels_fraction`, `quality_notes`). |
| `inference_latency_ms` | `float \| None` | Wall-clock forward pass latency in milliseconds. |
| `scientific_disclaimer` | `str` | Explicit scientific limitation and academic non-operational disclaimer. |
| `error_message` | `str \| None` | Error details if inference could not complete. |

---

## 4. Concrete Examples

### 4.1 Example Request JSON
```json
{
  "storm_id": "BIPARJOY",
  "observation_timestamp_utc": "2023-06-12T23:58:00Z",
  "asset_reference": "data/processed/satellite/crops/BIPARJOY_20230612_2358_MULTICHANNEL.h5",
  "channel": "TIR-1",
  "satellite_name": "INSAT-3DR"
}
```

### 4.2 Example Success Response JSON
```json
{
  "status": "SUCCESS",
  "storm_id": "BIPARJOY",
  "observation_timestamp_utc": "2023-06-12T23:58:00Z",
  "model_checkpoint_id": "satellite_cnn_best",
  "model_checkpoint_sha256": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
  "model_architecture": "CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
  "source_asset_path": "C:\\Users\\astra\\Desktop\\Project\\Vayumarg_p13e\\data\\processed\\satellite\\crops\\BIPARJOY_20230612_2358_MULTICHANNEL.h5",
  "source_domain": "ISRO_MOSDAC_BIPARJOY_20230612_2358_MULTICHANNEL_TIR-1",
  "channel_used": "TIR-1",
  "native_wind_speed_knots": 80.3,
  "native_wind_speed_kmh": 148.7,
  "native_averaging_period": "1-minute maximum sustained surface wind at 10m elevation (NOAA/JTWC standard)",
  "native_category_index": 5,
  "native_category_name": "Extremely Severe / Super Cyclone (>=90 kt)",
  "category_probabilities": {
    "Tropical Depression (<28 kt)": 0.0004,
    "Deep Depression (28-33 kt)": 0.0007,
    "Cyclonic Storm (34-47 kt)": 0.0097,
    "Severe Cyclonic Storm (48-63 kt)": 0.099,
    "Very Severe Cyclonic Storm (64-89 kt)": 0.3309,
    "Extremely Severe / Super Cyclone (>=90 kt)": 0.5592
  },
  "imd_category_operational": "Very Severe Cyclonic Storm (VSCS, 64-89 kt)",
  "imd_wind_equivalent_range_knots": [
    74.7,
    76.3
  ],
  "imd_mapping_qualification": "HARPER_2010_MARINE_SPECTRUM_BOUNDED",
  "dual_head_agreement": false,
  "dual_head_discrepancy_note": "Dual-head discrepancy: Classification head predicted Extremely Severe / Super Cyclone (>=90 kt) (55.9% confidence), whereas continuous regression head predicted 80.3 kt which implies Very Severe Cyclonic Storm (64-89 kt).",
  "input_quality": {
    "quality_passed": true,
    "min_kelvin": 179.9,
    "max_kelvin": 296.8,
    "mean_kelvin": 231.4,
    "is_clamped_lut_floor": true,
    "is_overland_dissipated": false,
    "missing_pixels_fraction": 0.0,
    "quality_notes": [
      "Radiometric brightness temperature saturated at ISRO LUT lower bound (179.86 K)."
    ]
  },
  "inference_latency_ms": 12.4,
  "scientific_disclaimer": "Model: ResNet-18 trained on NOAA GOES Clean IR Band 13 (10.3 µm) under 1-minute sustained wind standard. Evaluated on ISRO INSAT-3DR/3DS TIR-1 (10.8 µm, Δλ ≈ 0.5 µm). Direct comparison to operational IMD 3-minute bulletins requires turbulence conversion bounds ([0.93, 0.95], Harper et al. 2010). Descriptive academic output only.",
  "error_message": null
}
```

### 4.3 Example Error / Degraded Response JSON
```json
{
  "status": "INPUT_INCOMPATIBLE",
  "storm_id": "BIPARJOY",
  "observation_timestamp_utc": "2023-06-12T23:58:00Z",
  "model_checkpoint_id": "satellite_cnn_best",
  "model_checkpoint_sha256": "2613a63cac762151555531c2b9e5d0f3832976cac2c452d296f42d5e94644865",
  "model_architecture": "CycloneCNNRegressor (ResNet-18 IR Single-Channel)",
  "source_asset_path": "C:\\Users\\astra\\Desktop\\Project\\Vayumarg_p13e\\data\\processed\\satellite\\crops\\BIPARJOY_20230612_2358_MULTICHANNEL.h5",
  "source_domain": "INCOMPATIBLE_CHANNEL_OR_FORMAT",
  "channel_used": "MICROWAVE_89GHZ",
  "native_wind_speed_knots": null,
  "error_message": "Channel 'MICROWAVE_89GHZ' not found in BIPARJOY_20230612_2358_MULTICHANNEL.h5. Available: ['MIR', 'TIR-1', 'TIR-2', 'WV']"
}
```

---

## 5. Artifact & File Dependencies

| Item | Path / Reference | Purpose |
|---|---|---|
| **Service Implementation** | `src/vayumarg/module_a/service.py` | Primary callable inference service implementation. |
| **Contracts** | `src/vayumarg/module_a/contracts.py` | Pydantic request and response schemas. |
| **Model Weights** | `models/vayumarg/vision/satellite_cnn_best.pt` | ResNet-18 trained PyTorch checkpoint ($135.4\text{ MB}$). |
| **Benchmark Manifest** | `data/manifests/p13e_module_a_benchmark_manifest.json` | Complete benchmark metrics across all 11 evaluation cases. |
| **Overlay Artifact 1** | `reports/v3/artifacts/biparjoy_t3_module_a_overlay.png` | Historical Case 1 visual diagnostic overlay ($348\text{ KB}$). |
| **Overlay Artifact 2** | `reports/v3/artifacts/amphan_t3_module_a_overlay.png` | Historical Case 2 visual diagnostic overlay ($290\text{ KB}$). |
| **Unit Test Suite** | `tests/unit/test_module_a_inference.py` | 10 automated unit tests verifying service stability. |

---

## 6. How to Run Automated Verification
From the root of the worktree:
```bash
# Set PYTHONPATH to prioritize local worktree packages
$env:PYTHONPATH = "src;$env:PYTHONPATH"

# Run the 10 Module A unit tests
pytest tests/unit/test_module_a_inference.py -v

# Run the end-to-end benchmark and artifact generator
python scripts/verification/run_p13e_module_a_benchmark.py
```
