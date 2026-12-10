# E3A Browser Acceptance Report

**URL Tested:** `http://127.0.0.1:8000/#replay` and `http://127.0.0.1:8000/#satellite-laboratory`  
**Tooling:** Playwright Chromium (`playwright` MCP)  
**Console Errors / Warnings:** `0 errors, 0 warnings` across all visited views and interactions.

## Observed UI & Interactive Checks

1. **Initial Replay Load (`BIPARJOY`, `B3: Geodesic + Hybrid Residual Model`):**
   - Header shows `LINKED` (`Backend Operational (FastAPI + DB)`), `IBTrACS + MOSDAC INSAT`.
   - Timeline jumped cleanly to `T₀: 2023-06-13 00:00 UTC` (`Fix 65 / 113`, `INSAT SCAN`).
   - Satellite panel rendered `BIPARJOY_20230612_2058_MULTICHANNEL.h5`, `Acquisition Time: 2023-06-12 20:58:00+00:00`, `201 × 201 px (804 × 804 km)`, `4 km / pixel`, `Provenance: ISRO MOSDAC Level-1B Imager (Authentic HDF5 Multichannel)`, and `TIR-1 (Physical Kelvin)`.
   - Module A card rendered `EXPERIMENTAL_CROSS_DOMAIN_ESTIMATE`, `Predicted Wind (Native 1-min): 70.1 kt`, `satellite_cnn (ResNet-18)`, and explicit `Cross-Domain Advisory` stating 1-minute sustained wind vs IMD 3-minute sustained wind non-comparability.
   - Module B card rendered `MODEL_PREDICTION`, `Deterministic multi-model comparison (not a calibrated probabilistic ensemble)`, `+6h / +12h / +24h` projections (`21.04°N, 66.77°E`, `21.42°N, 66.63°E`, `22.12°N, 66.32°E`), `Track: Geodesic + Hybrid Residual (B3)`, `Horizon: +24h Max (Causal)`.
   - Screenshot: `reports/evaluation_sprint/E3A/screenshots/01_replay_biparjoy_b3.png`

2. **Retrospective Verification Toggle:**
   - Toggled `Show Retrospective Verification` checkbox (`#replay`).
   - Verified zero console errors and clean UI state.
   - Screenshot: `reports/evaluation_sprint/E3A/screenshots/02_biparjoy_retrospective_verification.png`

3. **Scenario Switch (`REMAL (2024) — PARTIAL (Single-frame satellite)`) & `Satellite Laboratory`:**
   - Switching to `REMAL` updated the replay view cleanly (`Module A inference requires a synchronized satellite overpass. Advance to an overpass fix to trigger deep inference.`).
   - Screenshot: `reports/evaluation_sprint/E3A/screenshots/03_replay_remal.png`
   - Navigating to `#satellite-laboratory` rendered with `0 errors, 0 warnings`.
