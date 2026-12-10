# VAYUMARG 4.0 — System Architecture

**Status:** `F1_EVIDENCE_PACKAGE_READY`  
**Frozen Tag / Commit:** `v4.0.0-research-demo-rc1` (`b843ed0c934433ab7e1f7d92715dec6d06d5c967`)

---

## 1. Backend Architecture (FastAPI + PostGIS)

- **API Entrypoint:** [server.py](../../src/vayumarg/api/server.py) serves the FastAPI application and the built React/Vite SPA (`/`), mounting **10 modular routers**:
  - `dataset_router` (`/api/dataset`): summary, sample inspection, channel previews, pixel queries, manifest/CSV exports ([routes_dataset.py](../../src/vayumarg/api/routes_dataset.py)).
  - `datamodule_router` (`/api/datamodule`): serves the 10-subview Data Module, 6 dataset profiles, 9 synchronized model entries, and live `DataResolver` storage badges ([DATA_MODULE_AUDIT.md](../../reports/evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md)).
  - `ml_router` (`/api/ml`): model registry, `satellite_cnn`, `convlstm`, `track_gru`, historical storm lists, and INSAT evaluations ([routes_ml.py](../../src/vayumarg/api/routes_ml.py)).
  - `satellite_v1_router` (`/api/v1/satellite`): crop listings, provenance, labels, channel previews, and colormap legends ([routes_satellite.py](../../src/vayumarg/api/routes_satellite.py)).
  - `health_router`, `storms_router`, `forecast_router`, `satellite_router`, `replay_router`, and `unified_v1_router` (`/v1/health`, `/v1/analysis`, `/v1/forecast`, historical replay).
- **Database:** Dockerized PostgreSQL + PostGIS (`vayumarg-db` / `vayumarg-postgis` from `docker-compose.yml`) bound to `127.0.0.1:5433`, running `PostGIS 3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1` with `1,860` storms (`2,534` aliases, `104,374` track observations) ([POSTGRESQL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/POSTGRESQL_ACCEPTANCE.json), [test_p12e_r_reconciliation.py](../../tests/unit/test_p12e_r_reconciliation.py#L118-L129)). Separate host Windows PostgreSQL on port `5432` is not substituted.

---

## 2. Frontend Architecture (React + Vite + CesiumJS)

- **Screens (`frontend/src/pages/`):**
  - `OverviewScreen.tsx`
  - `AtmosphericAtlasScreen.tsx` & `AtmosphericEarth3DScreen.tsx` (3D globe via [CesiumEarthGlobe.tsx](../../frontend/src/components/CesiumEarthGlobe.tsx) & `TrackMap.tsx`)
  - `ForecastLabScreen.tsx`
  - `SatelliteScreen.tsx` (Satellite Laboratory: supports production `satellite_cnn` and experimental L1C runners; enforces `HTTP 422 INCOMPATIBLE_INPUT` on L1B granules for L1C-only models such as `ExpC`)
  - `HistoricalReplayScreen.tsx` (Historical Replay across storms such as `BIPARJOY`, `REMAL`, `TAUKTAE` with `w0_persistence`, `imd_lgbm`, `imd_compact_gru`)
  - `AIModelLabScreen.tsx`
  - `DatasetExplorerScreen.tsx`
  - `DataModuleScreen.tsx` (**10 subviews:** `overview`, `library` [6 profiles], `models` [9 entries], `sources`, `explorer`, `gallery`, `eda`, `pipeline`, `splits`, `qa`)
  - `MethodologyScreen.tsx`

---

## 3. Causal & Retrospective Protections

- **Retrospective Hindcast Labelling:** `/v1/analysis` and replay endpoints explicitly tag historical evaluations (`RETROSPECTIVE_HINDCAST`), preserving `1-min` vs `3-min` agency conventions without applying the prohibited `0.88` factor ([SCIENTIFIC_CONTRACTS.md](../../docs/SCIENTIFIC_CONTRACTS.md), [M5B_FINAL_REPORT.md](../../reports/evaluation_sprint/M5B/M5B_FINAL_REPORT.md)).
- **Causal Horizons & Inputs:** Module B rejects horizons beyond `+24h` (`+48h`, `+72h`); Module B never depends on Module A outputs; Suite B Earth-fixed coordinates are enforced for nowcast evaluation.

---

## 4. Storage, `DataResolver` & Offline Demo Behavior

- **Three-Tier `DataResolver` ([resolver.py](../../src/vayumarg/data/resolver.py)):**
  1. **Local Core (`C:`):** `8.485 GB` (`8,485,235,714` bytes excl. `.git`), retaining core IBTrACS/IMD tables, all `49` verified checkpoints (or resolved archive checkpoints), `18` lightweight local demo crops (e.g. `ASANI_20220508_0602_L1C_SGP_MULTICHANNEL.h5`), and manifests.
  2. **External Archive (`D:\VAYUMARG_ARCHIVE\`):** Auto-detected via `ARCHIVE_IDENTITY.json` across drive letters (`D`–`Z`) or `VAYUMARG_EXTERNAL_ARCHIVE_ROOT`; stores `2,563` `hf_research` files and `350` restricted `mosdac_raw` files (`EXTERNAL_ARCHIVED` when connected).
  3. **Private Hugging Face (`XrystalAbyss/Vayumarg-Research-Archive`):** Pinned at revision `d53be691a4fffbaaf4a75f4d336162b1dbfa2a24` (`private=True`); restricted MOSDAC prefixes (`RESTRICTED_MOSDAC_PREFIXES`) are strictly blocked from HF upload/fetch (`UNAVAILABLE` when `D:` is disconnected).
- **Offline Demo Behavior:** When `D:` is disconnected, core IBTrACS/IMD replay (`LOCAL_CORE`) and the 18 local Satellite Laboratory demo crops (`ASANI`, `BIPARJOY`, etc.) continue to operate offline without multi-GB downloads ([STORAGE_FINAL_ACCEPTANCE.json](../../reports/evaluation_sprint/E3E_FINAL/STORAGE_FINAL_ACCEPTANCE.json), [DATA_MODULE_AUDIT.md](../../reports/evaluation_sprint/E3E_DATA/DATA_MODULE_AUDIT.md)).
- **Windows Launcher:** `start_vayumarg.ps1` (supports `-ForceRestart`) and `scripts/stop_vayumarg.ps1` manage local startup and clean shutdown ([E3E_FINAL_HANDOFF.md](../../reports/evaluation_sprint/E3E_FINAL/E3E_FINAL_HANDOFF.md)).
