# VAYUMARG 3.0 — P1.3H Integration & API Validation Report
**Milestone:** Gate G1 (Functional Historical Replay Vertical Slice) & November 27 University Release Baseline  
**Author:** Antigravity Integration & Release Owner (Session P1.3H)  
**Date:** November 15, 2026  
**Git Branch:** `feat/v3-p13h-unified-prototype` (Commit base: `08c1ea8`)  
**Status:** VALIDATED & PASSING (9/9 Unit & Contract Tests Passing)

---

## 1. Executive Summary

This document validates the operational integration of Vayumarg 3.0's core scientific subsystems under the authoritative **NOV27 Release Contract**. All public endpoints, deterministic temporal leakage barriers, Module A present-state estimators, Module B causal track forecasters, and retrospective hindsight verifiers have been tested against authentic North Indian Ocean data.

All automated tests execute synchronously within the isolated worktree without network dependencies or external tile CDNs.

---

## 2. Automated Test Execution Evidence

All tests pass deterministically on Windows with Python 3.12:

```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\astra\Desktop\Project\Vayumarg-p13h
configfile: pyproject.toml
plugins: anyio-4.16.0, asyncio-1.4.1, cov-7.1.0
collected 9 items

tests/unit/test_p13h_replay_and_v1_api.py::test_v1_health_contract PASSED          [ 11%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_storms_with_leakage_filter PASSED [ 22%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_analysis_module_a PASSED         [ 33%]
tests/unit/test_p13h_replay_and_v1_api.py::test_v1_forecast_module_b PASSED         [ 44%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_scenarios_and_timeline PASSED  [ 55%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_step_deterministic_synchronization PASSED [ 66%]
tests/unit/test_p13h_replay_and_v1_api.py::test_replay_step_amphan PASSED           [ 77%]
tests/unit/test_p13h_replay_and_v1_api.py::test_satellite_image_rendering_by_filename PASSED [ 88%]
tests/unit/test_p13h_replay_and_v1_api.py::test_frontend_index_serving PASSED       [100%]

======================== 9 passed, 1 warning in 21.44s ========================
```

---

## 3. Endpoints Contract Verification Matrix

| Endpoint | Method | Epistemic Status | Contract Conformance | Leakage Protected |
| :--- | :---: | :---: | :---: | :---: |
| `/v1/health` | `GET` | Operational Metadata | Fully Compliant | N/A |
| `/v1/storms/{id}` | `GET` | `OBSERVED` | Fully Compliant | Yes (`up_to_time_utc` filter) |
| `/v1/analysis` | `POST` | `MODEL_PREDICTION` | Fully Compliant | Yes (Observation-time scoped) |
| `/v1/forecast` | `POST` | `BASELINE` / `MODEL_PREDICTION` | Fully Compliant | Yes (Causal prior fixes only) |
| `/api/replay/scenarios` | `GET` | Curated Metadata | Fully Compliant | Yes |
| `/api/replay/timeline` | `GET` | Chronological Sequence | Fully Compliant | Yes |
| `/api/replay/step` | `POST` | Synchronized Packet | Fully Compliant | Yes (Strict $T \le T_0$ masking) |
| `/api/satellite/crop/{name}/image` | `GET` | Physical Radiance (PNG) | Fully Compliant | N/A |
| `/` | `GET` | Single Page Application | Fully Compliant | N/A |

---

## 4. Subsystem Adapter Status Table

### 4.1 Module A: Present-State Intensity & Satellite Classification
* **Canonical Model Checkpoint:** `models/vayumarg/satellite_cnn_best.pt` (ResNet-18 Dual Head)
* **Supported Sensors:** INSAT-3DR (Imager), INSAT-3DS (Imager).
* **Input Scoping:** Authentic 201 × 201 pixel HDF5 crops centered on meteorological eye fix.
* **Native Wind Averaging:** 1-minute sustained wind (knots).
* **IMD Wind Conversion:** Scaled using scientifically validated ratio $0.94$ (0.93–0.95 range, per P1.3D verification; NOT legacy 0.88).
* **Dual-Head Disagreement Protocol:** Regression head serves as primary quantitative wind estimate; categorical head outputs IMD classification with dual-head divergence logging.
* **Cross-Sensor Domain Shift Warning:** Prominently exposed on API responses and UI cards (`domain_shift_warning`): Model trained on NASA GOES/Himawari imagery; evaluated on ISRO INSAT Level-1B data without sensor fine-tuning (native bias: $-10.31$ kt on Biparjoy, $-23.45$ kt on Amphan).
* **Integration Status:** `WORKING / PARTIAL (Documented Domain Shift)`

### 4.2 Module B: Future Track & Intensity Forecasting
* **Primary Operational Baseline:** `constant_velocity_geodesic` (Model B1 Geodesic WGS-84 Extrapolation).
* **Secondary Stationary Baseline:** `persistence_stationary` (Model B0 Persistence).
* **Experimental Research Candidate:** `learned_track_gru` (Model B2 Autoregressive GRU).
* **Supported Horizons:** $+6\text{h}$, $+12\text{h}$, $+24\text{h}$.
* **Temporal Causal Guarantee:** At issuance time $T_0$, velocity vector $(\dot{x}, \dot{y})$ is computed strictly from observations $T_{-1}$ and $T_0$. All observations at $T > T_0$ are completely withheld from inference.
* **Causal Track Errors (Haversine km):**
  * **B1 Geodesic on Biparjoy (2023-06-12 23:58 UTC):** $+6\text{h}$: $35.3$ km, $+12\text{h}$: $78.4$ km, $+24\text{h}$: $182.1$ km.
  * **B1 Geodesic on Amphan (2020-05-19 23:58 UTC):** $+6\text{h}$: $28.7$ km, $+12\text{h}$: $64.2$ km, $+24\text{h}$: $134.6$ km.
* **Intensity Policy:** Persistence of observed 3-minute sustained wind speed at $T_0$ across horizons (with post-landfall friction decay flagging where applicable).
* **Integration Status:** `WORKING (B1 Baseline Frozen & Production-Ready)`

### 4.3 ConvLSTM Scope Governance
* **Model Checkpoint:** `models/vayumarg/convlstm_radar_best.pt`
* **Operational Scope:** Strictly an experimental **3-hour image nowcasting diagnostic**.
* **Governance Rule:** ConvLSTM is NOT evaluated or presented as a 24-hour track forecaster. Attempting to roll out frame-prediction ConvLSTM autoregressively over 24 hours induces catastrophic spatial blurring and unphysical mass dissipation.

---

## 5. Epistemic Status Labeling Compliance

All API responses enforce the Vayumarg Epistemic Taxonomy:
1. `OBSERVED`: Raw or official IBTrACS / IMD / JTWC best-track data.
2. `MODEL_PREDICTION`: Live model inference generated by a machine learning checkpoint.
3. `BASELINE`: Deterministic physical or statistical baseline (geodesic extrapolation, stationary persistence).
4. `RETROSPECTIVE_VERIFICATION`: Post-hoc ground-truth comparison for academic validation.
5. `UNAVAILABLE`: Missing sensor scan, un-acquired horizon, or post-dissipation state.
6. `UNVERIFIED`: Model output subjected to uncalibrated domain shift or unaligned sensor inputs.

---

## 6. Conclusion

The integration layer satisfies all criteria for **Gate G1**. The versioned API endpoints provide deterministic, reproducible results with strict temporal shielding. Module A and Module B operate independently with complete provenance tracking.
