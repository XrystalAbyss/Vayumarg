# VAYUMARG 4.0 — E3C Router Correction Final Report

**FINAL STATUS:** `E3C_ROUTER_ACCEPTED`  
**Date:** 2026-11-30  
**Branch:** `research/v4-scientific-baselines`  
**Base Commit:** `e054a9001bc6faef2aac02063b61ba55ef345349` (preserving E3C on top of `f7d91835dd452830c445e559a5e31103ae684c73`)

---

## 1. Defect Classification (Gate 1)

See [ROUTER_FINDINGS.json](ROUTER_FINDINGS.json):
- `NOT_REPRODUCED`: Markdown escaping in pasted text (`unified_v1.py` in repo is valid Python).
- `ALREADY_PROTECTED_DOWNSTREAM`: `ExperimentalSatelliteRunner` WV/TIR1 Kelvin validation & `INCOMPATIBLE_INPUT` (`experimental_e2.py`).
- `CONFIRMED` & Fixed in `src/vayumarg/api/routers/unified_v1.py`:
  1. `satellite_asset_ref` path traversal / arbitrary filesystem read (`_resolve_approved_crop_path`).
  2. Fabricated `75.0 kt` default and fabricated Super Cyclone category fallback (`502 INVALID_MODEL_OUTPUT`, absent category -> `None`).
  3. `GET /v1/storms/{id}?up_to_time_utc=...` leaking future `end_time_utc`, `max_wind_observed_knots`, and `peak_imd_category` (`summary_scope: CAUSAL_PREFIX` now computed strictly from `obs <= cutoff`).
  4. `POST /v1/forecast` unconditionally exposing `retrospective_verification` (`include_verification: bool = False` default -> `forecast_mode: ISSUANCE_TIME`).
  5. `/v1/health` missing SHA-256 verification for `track_gru` / `track_hybrid_residual` and hardcoded `"OPERATIONAL"` status.
  6. `GET /v1/storms/{id}` hardcoded `has_authentic_satellite_crops=True`.
  7. Unvalidated forecast horizons/timestamps and raw exception text in `500` responses.

---

## 2. Verification & Regression Evidence (Gates 2–7)

- **Unit & API Regression (`tests/unit/test_e3c_router_corrections.py`):** `12 passed` in `45.93s` (path traversal `422`, `NaN`/`Inf`/`bool`/`str`/negative/`>200 kt` `502`, absent category `None`, causal prefix vs full storm, issuance vs retrospective forecast, health SHA-256 & horizon/agency validation).
- **Live Launcher, API & Browser Parity:**
  - `start_vayumarg.ps1` (`7/7` `[PASS]`) -> `/v1/health` (`OPERATIONAL`, `4.0.0`, `track_gru` & `track_hybrid_residual` SHA-256 verified) -> clean `scripts/stop_vayumarg.ps1`.
  - Live `POST /v1/analysis` on `BIPARJOY_20230612_2358_MULTICHANNEL.h5` (`satellite_cnn = 80.3 kt`, `ExpC = 41.1 kt`) and `REMAL_20240526_1802_MULTICHANNEL.h5` (`ExpC = 28.3 kt`) matched Playwright browser `#satellite-laboratory` with `0` console errors.
  - Live `POST /v1/forecast` verified `B3` (`hybrid_residual`), `w0_persistence`, `imd_lgbm`, and `imd_compact_gru`.
- **Checkpoints & Frozen Evidence:** All `42` production, `6` M4B finalist, and `1` M3 baseline checkpoints unchanged; frozen M5A/M5B evidence untouched.

---

## 3. Remaining Scientific Risks

- Demo crops are `L1B_STD` while M4B/M5B `ExpC` was trained/evaluated on `L1C_SGP`, and M5B `>=64 kt` MAE (`23.28 kt`) remains high. `ExpC` remains strictly opt-in (`EXPERIMENTAL_CANDIDATE`).
