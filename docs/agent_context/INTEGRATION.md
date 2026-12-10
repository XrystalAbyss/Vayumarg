# Agent Context Pack: Full-Stack Integration & API

**Target Role:** Integration Engineer / API Architect  
**Domain:** FastAPI backend orchestration, frontend contract alignment, DB queries  
**Workstream Boundary:** `feat/v3-p13h-unified-prototype` (Worktree: `../Vayumarg-p13h`)  
**Core Authority:** [../active/SYSTEM_ARCHITECTURE.md](../active/SYSTEM_ARCHITECTURE.md) | [../active/SCIENTIFIC_STATUS.md](../active/SCIENTIFIC_STATUS.md)  

---

## 1. Domain Purpose & Integration Boundaries
Integrates the decoupled Module A and Module B services into a cohesive RESTful API server, exposing clean Pydantic contracts to the React 18 TypeScript dashboard.

---

## 2. Supported Module Capabilities & Endpoints

### 2.1 Module A: Present-State & Nowcasting
- Service: `src/vayumarg/module_a/service.py` (`ModuleAInferenceService`)
- Contracts: `src/vayumarg/module_a/contracts.py` (`ModuleAInferenceResponse`)
- Output: Continuous native 1-minute wind speed (knots) and **6 experimental native 1-minute bins** (Bin 0 to Bin 5).
- Endpoint: `POST /api/v1/module-a/predict`

### 2.2 Module B: Track & Intensity Forecasting
- Service: `src/vayumarg/module_b/forecast_adapter.py` (`ForecastAdapter`)
- Supported Horizons: **+6h, +12h, and +24h** only. Do not expose +48h or +72h horizons in UI controls.
- Models: `B0_PERSISTENCE`, `B1_CONSTANT_MOTION`, `B2_LEARNED_GRU`, `TRACK_HYBRID_RESIDUAL`.
- Intensity: Uses persistence of intensity (hybrid wind head is untrained). Does not output central pressure.
- Endpoint: `POST /api/v1/module-b/forecast`

---

## 3. Strict Integration Invariants
- **Decoupling Invariant:** Module B must never call or condition upon Module A outputs.
- **Agency Attribution:** In track maps, preserve native agency attribution: IMD fixes are 3-minute sustained wind; JTWC/IBTrACS fixes are 1-minute. Do not convert IMD records with the rejected 0.88 factor.
- **TypeScript Parity:** Keep Pydantic models in `src/vayumarg/contracts/export.py` aligned with `frontend/src/types.ts`.

---

## 4. Relevant Tests
- `pytest tests/unit/test_contracts.py -v`
- `pytest tests/unit/test_export_contracts.py -v`
- `pytest tests/unit/test_modular_server_api.py -v`
- `pytest tests/unit/test_module_a_inference.py -v`
- `pytest tests/unit/test_module_b_forecast.py -v`
