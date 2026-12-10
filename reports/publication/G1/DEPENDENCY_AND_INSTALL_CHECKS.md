# VAYUMARG 4.0 — Dependency Hygiene & Clean Installation Verification (Gates 4 & 5)

**Candidate Commit:** `eeb662beaa0e85ddf33f6dfadaad28c1bf219094` (`release/v4-github-evaluation`)

---

## 1. Dependency Hygiene Fixes (`pyproject.toml` & `uv.lock`)

Comparing actual runtime imports across `src/vayumarg/` and `tests/` against `pyproject.toml`:
1. **Added missing runtime dependencies:**
   - `pillow>=10.0.0` (imported in `routes_ml.py`, `module_a/service.py`, `satellite/preview.py`, `satellite/visualizer.py`, and required by `start_vayumarg.ps1`)
   - `rich>=13.0.0` (imported directly in `api/cli.py`)
   - `huggingface-hub>=0.24.0` (imported in `data/resolver.py`)
2. **Added missing test & optional ML dependencies:**
   - `httpx>=0.27.0` added to `[project.optional-dependencies]` `dev` and `test` (required by `fastapi.testclient.TestClient`)
   - New optional group `wind = ["lightgbm>=4.0.0", "scikit-learn>=1.4.0"]` for loading experimental `imd_lgbm` `.pkl` checkpoints
3. **Made PyTorch spec portable across CPU CI & local CUDA:**
   - Updated `torch` / `torchvision` constraints in `[project.dependencies]` from hardcoded `+cu124` to `>=2.6.0,<2.7.0` and `>=0.21.0,<0.22.0` while preserving `[tool.uv.sources]` (`pytorch-cu124`).
4. **Lockfile Sync Without Blind Upgrades:**
   - Executed `uv lock --no-upgrade` -> `Resolved 90 packages in 1.77s`, adding `huggingface-hub`, `httpx`, `lightgbm`, `scikit-learn`, and transitive packages while leaving existing pinned core packages (`torch==2.6.0+cu124`, `torchvision==0.21.0+cu124`, `numpy`, `pandas`, `scipy`, `h5py`) unchanged.
   - Executed `uv sync --locked --extra dev --extra wind --dry-run` -> `Resolved 90 packages in 22ms` cleanly.

---

## 2. Clean Isolated & Application Verification Results

- **Clean Frontend (`frontend/`):**
  - `npm ci`: added `81` packages in `56s` (`0` errors)
  - `npx oxlint src`: `Found 27 warnings and 0 errors` (`232ms` on `21` files)
  - `npm run build` (`tsc -b && vite build`): `3682 modules transformed`, built in `4.14s`
- **Isolated Public Clone Export (`clean_clone_eval/`, zero `models/`, zero `data/processed/satellite/`, zero `.env`, `VAYUMARG_EXTERNAL_ARCHIVE_ROOT=C:\__NONEXISTENT__`):**
  - Core unit/docs/leakage suites (`18` files): **`123 passed` in `9.73s`**
  - `test_p13d_scientific_correction.py` (`-k "not test_checkpoints_unmutated and not test_primary_database_untouched"`): **`11 passed, 2 deselected` in `0.10s`**
  - `test_p13f_forecast_causality.py` (`-k "not test_adapter_b2_learned_gru and not test_adapter_hybrid_residual and not test_adapter_unsupported_horizon_rejection"`): **`6 passed, 3 deselected` in `6.55s`**
  - `test_wind_conversion_regression.py` (`-k "test_cnn_transform_resolution_is_128"`): **`1 passed, 3 deselected` in `11.97s`**
  - `test_storage_resolver_and_migration.py` (`-k "not test_offline_demo_assets_resolve_locally"`): **`12 passed, 1 deselected` in `0.24s`**
  - **Missing Model / Data Behavior:** Verified `/api/ml/infer/satellite_cnn` and `/api/ml/infer/convlstm` fail closed returning `status: "MODEL_UNAVAILABLE"`, while `ForecastAdapter` raises explicit `RuntimeError` when local checkpoints are absent.
  - **OpenAPI & Parity Scripts:** `openapi_semantic_diff.py` exited `0`; `verify_scientific_numerical_parity.py` exited `0` with `Layer E1: PUBLIC_MATH_VERIFIED`, `Layer E2: ARCHITECTURE_SMOKE_TEST`, and Layers `E3`/`E4` gracefully marked `SKIPPED (NOT_EXECUTED_PRIVATE_DATA)`.
- **PostGIS Synthetic Integration (`127.0.0.1:5433`, `vayumarg-postgis` Up healthy):**
  - `7` integration/contract suites (`23` tests): **`23 passed` in `12.24s`**.
- **Windows Launcher & Clean Shutdown:**
  - `.\start_vayumarg.ps1 -NoBrowser -Detach` -> `/v1/health` returned `OPERATIONAL`, `version: 4.0.0`, `PostgreSQL 16.4 / PostGIS 3.4.3`, `database_connected: true`, `available_satellite_crops: 18`.
  - `scripts\stop_vayumarg.ps1 -Port 8000` stopped process cleanly with port `8000` released (`0` listeners).
